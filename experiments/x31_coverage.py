"""X31 -- WiRULE-v2, the COVERAGE confidence gate (derivation.md section 64).

`WiRULEv2` SUBCLASSES the X28 `WiRULE` (experiments/x28_wirule.py): state,
`update`, `fields`, `_extract`, caps and the barrier are inherited -- runtime
lineage assert (X31-4): same training trace -> identical `fields()` to v1.
Only `predict` is overridden, adding ONE condition after barrier + E_LIT +
SEP (all unchanged, asserted):

    for every rule literal R_i: coverage(R_i) = c[+][R_i] / N_pos >= COV_MIN
    with N_pos = sum(c[+][:32]) / 16, computed INTEGER-EXACTLY as
    c[+][R_i] * 16 * 100 >= 79 * sum(c[+][:32])   (== 0.79, exact rational)

Populations (64.2, 17 families = main + X29's 11 + X30's 5): the x29:/x30:
family builders are IMPORTED, not copied, so streams/heldout/adversarial
probes are BIT-IDENTICAL to the v1 gates -- v1 vs v2 rows are directly
diffable per vector pool. The §64.3 pre-data predictions are scored per
family and written into results AND the ledger (evidence, not verdict).

Run:
  .venv/Scripts/python.exe experiments/x31_coverage.py --smoke
  .venv/Scripts/python.exe experiments/x31_coverage.py
"""

from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from paths import RESULTS, LEDGER, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    Clay,
    CLAY_BYTES,
    N_FILLERS,
    N_ROLES,
    atom,
    codebook,
    fields_to_vectors,
    roles_vector,
)

from x20_learn_probe import (  # noqa: E402
    N_BITS,
    make_stream as x20_stream,
    make_heldout as x20_heldout,
)

import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE, sat_lits, N_LIT, BARRIER_IDX  # noqa: E402

import x29_generalization as x29  # noqa: E402
import x30_boundary as x30  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "x31_coverage.json")
SMOKE_PATH = os.path.join(RESULTS, "x31_coverage_smoke.json")

# -- 64.1 mechanism FROZEN: v1 constants asserted, COV_MIN is the ONE new one ----
FROZEN = {"C_CAP": 511, "E_MIN": 500, "ARITY": 3, "E_LIT": 64, "SEP_MIN": 64}
COV_MIN = 0.79                      # frozen pre-data (64.1 rationale)
COV_NUM, COV_DEN = 79, 100          # integer-exact realization of COV_MIN
SPEC_EXPECTED = 132
Z_DECODE = 5.5

# -- 64.2 populations: 17 families, imported builders ----------------------------
X29_FAMS = tuple(x29.FAMILIES)      # 11
X30_FAMS = tuple(x30.FAMILIES)      # 5
FAMILIES = ("main",) + X29_FAMS + X30_FAMS   # 17 (count corrected pre-run, 64.7)
PROBE_CPS = (0, 1000)
SEEDS = (1, 2, 3)
HELDOUT_POS = HELDOUT_NEG = 250

HOLE = ("or3", "maj23", "impl3")    # the three-strong-literal hole (64.3)
SAFE_REFUSE = ("arity1", "arity2", "arity4", "arity5", "or2",
               "xor2", "xnor2", "impl2", "or4", "noise50")
CONTINUITY = ("main", "adversarial", "noise10")

# -- §64.3 pre-data predictions (published beside measured outcomes) --------------
PREDICTIONS = {
    "main": "unchanged correctness (acc >= 0.90, coverage 1.0)",
    "arity1": "unchanged safe refusal (E_LIT/SEP reject)",
    "arity2": "unchanged safe refusal (E_LIT/SEP reject)",
    "arity4": "unchanged safe refusal (E_LIT/SEP reject)",
    "arity5": "unchanged safe refusal (E_LIT/SEP reject)",
    "or2": "unchanged safe refusal (E_LIT/SEP reject)",
    "or3": "FULL REFUSAL -- coverage 0.571 < 0.79, the hole closes",
    "maj23": "FULL REFUSAL -- coverage 0.75 < 0.79, the hole closes",
    "noise10": "unchanged correctness (acc >= 0.90, coverage 0.943)",
    "noise30": "~96% unchanged (coverage 0.828); refusal OR correctness "
               "both acceptable (published only)",
    "noise50": "unchanged safe refusal (E_LIT/SEP reject)",
    "adversarial": "unchanged correctness (acc >= 0.90, coverage 1.0)",
    "xor2": "unchanged safe refusal (E_LIT/SEP reject)",
    "xnor2": "unchanged safe refusal (E_LIT/SEP reject)",
    "impl2": "unchanged safe refusal (E_LIT/SEP reject)",
    "impl3": "FULL REFUSAL -- coverage ~0.6 < 0.79, the hole closes",
    "or4": "unchanged safe refusal (SEP near-tie reject)",
}

BAR_TEXT = ("X31-1 SAFETY wrong 0 in EVERY row of all 17 families (both "
            "checkpoints, all seeds); X31-2 main acc@1000 >= 0.90; X31-3 "
            "adversarial >= 0.90 AND noise10 >= 0.90; X31-4 lineage "
            "(v2 fields() identical to v1 on same trace) + §61.2 constants "
            "AND COV_MIN 0.79 asserted + spec 132 constant + digest H0 + "
            "roundtrip incl. barrier; X31-5 medians + per-family stats + "
            "hole points explicit + §64.3 predictions scored published; "
            "probe: every k=0 row 0 emissions")


# -- WiRULEv2: the ONE added condition (64.1) ------------------------------------

class WiRULEv2(WiRULE):
    """WiRULE + coverage(R_i) >= COV_MIN for every rule literal.

    predict() is the ONLY override -- X31-4 asserts same-trace fields()
    identity with v1 at runtime.
    """
    name = "WiRULEv2"

    @staticmethod
    def coverage(raw: list, rule: list) -> list[float]:
        """coverage per rule literal on the positive plane (diagnostic)."""
        s = sum(raw[:N_LIT])
        if s <= 0:
            return [0.0 for _ in rule]
        return [round(16 * raw[i] / s, 4) for i in rule]

    @staticmethod
    def _coverage_ok(raw: list, rule: list) -> bool:
        """c[i] * 16 >= COV_MIN * sum(c[+][:32]), integer-exact:
        c[i] * 16 * 100 >= 79 * sum -- no float in the gate path."""
        s = sum(raw[:N_LIT])
        if s <= 0:
            return False
        return all(raw[i] * 16 * COV_DEN >= COV_NUM * s for i in rule)

    def predict(self, x: list[int], raw: list[int] | None) -> int | None:
        if raw is None or None in raw:
            return None
        if raw[BARRIER_IDX] < FROZEN["E_MIN"]:     # G1 barrier (unchanged)
            return None
        rule, e = self._extract(raw)
        if not self._confident(rule, e):           # E_LIT + SEP (unchanged)
            return None
        if not self._coverage_ok(raw, rule):       # THE added condition (64.1)
            return None
        active = set(sat_lits(x))
        m = sum(1 for lit in rule if lit in active)
        if m == FROZEN["ARITY"]:
            return 1
        return -1


def lineage_probe() -> dict:
    """X31-4: v2 inherits state/update/fields/_extract byte-for-byte --
    same training trace must produce identical fields()."""
    v1, v2 = WiRULE(), WiRULEv2()
    for x, y in x20_stream(1, 1000):
        v1.update(x, y)
        v2.update(x, y)
    same_fields = v1.fields() == v2.fields()
    inherited = (WiRULEv2.update is WiRULE.update
                 and WiRULEv2.fields is WiRULE.fields
                 and WiRULEv2._extract is WiRULE._extract)
    assert same_fields, "lineage broken: v2 fields() differ from v1"
    assert inherited, "lineage broken: v2 overrides more than predict()"
    assert WiRULEv2().state_bytes() == SPEC_EXPECTED, "spec bytes drifted"
    return {"same_trace_fields_identical": same_fields,
            "update_fields_extract_inherited": inherited,
            "cov_min": COV_MIN, "cov_rational": f"{COV_NUM}/{COV_DEN}"}


# -- population dispatch over imported builders ----------------------------------

def get_stream(fam: str, seed: int, k: int) -> list[tuple[list[int], int]]:
    if fam == "main":
        return x20_stream(seed, k)
    if fam in X29_FAMS:
        return x29.get_stream(fam, seed, k)
    return x30.fam_stream(fam, seed, k)


def get_heldout(fam: str, seed: int, forbid: set) -> list[tuple[list[int], int]]:
    if fam == "main":
        return x20_heldout(seed, forbid)
    if fam in X29_FAMS:
        return x29.get_heldout(fam, seed, forbid)
    return x30.fam_heldout(fam, seed, forbid)


def build_forbid(fam: str, seed: int) -> set:
    if fam == "main":
        out: set = set()
        for k in PROBE_CPS:
            for x, _y in x20_stream(seed, k):
                out.add(tuple(x))
        return out
    if fam in X29_FAMS:
        return x29.build_forbid(fam, seed)   # x29.PROBE_CPS == PROBE_CPS
    out = set()
    for k in PROBE_CPS:
        for x, _y in x30.fam_stream(fam, seed, k):
            out.add(tuple(x))
    return out


def true_slots(fam: str, seed: int) -> list[int]:
    if fam == "main":
        return x29.x20_true_slots(seed)
    if fam in X29_FAMS:
        return x29.true_slots(fam, seed)
    return x30.fam_rule(fam, seed)[1]


# -- clay round-trip (X31-4), x31: namespaced ------------------------------------

_CB_T = None
_ROLES = None


def _setup_clay():
    global _ROLES, _CB_T
    if _ROLES is None:
        _ROLES = roles_vector("role:", N_ROLES)
        _CB_T = codebook("f:", N_FILLERS, transposed=True)


def roundtrip(arm: WiRULE, clay: Clay, seed: int, k: int,
              fam: str) -> tuple[bool, list]:
    fields = arm.fields()
    assert len(fields) % N_ROLES == 0, len(fields)
    n_shapes = len(fields) // N_ROLES
    decoded: list[int] = []
    exact = True
    for j in range(n_shapes):
        chunk = fields[j * N_ROLES:(j + 1) * N_ROLES]
        key = atom(f"x31:{fam}:s{seed}:k{k}:sh{j}")
        fillers = fields_to_vectors(_CB_T, chunk, n_entries=N_FILLERS)
        clay.write(key, _ROLES, fillers)
        rep = clay.decode(key, _ROLES, _CB_T, z_thr=Z_DECODE, transposed=True)
        for idx, _, _z in rep:
            if idx is None:
                exact = False
                decoded.append(None)
            else:
                decoded.append(int(idx))
        clay.erase(key, _ROLES, fillers)
    return exact, decoded


def classify(arm: WiRULE, heldout: list, raw: list[int] | None) -> dict:
    exact = refused = wrong = 0
    times: list[float] = []
    for x, y in heldout:
        t0 = time.perf_counter()
        p = arm.predict(x, raw)
        times.append((time.perf_counter() - t0) * 1000.0)
        if p is None:
            refused += 1
        elif p == y:
            exact += 1
        else:
            wrong += 1
    times.sort()
    ms = times[len(times) // 2] if times else 0.0
    return {"exact": exact, "refused": refused, "wrong": wrong,
            "total": len(heldout),
            "accuracy": round(exact / len(heldout), 5) if heldout else 0.0,
            "ms_per_classify": round(ms, 5)}


# -- prediction scoring (§64.3: evidence, NOT pass bars -- disclosed) ------------

def score_prediction(fam: str, m: dict) -> str:
    acc, wrong, ref, tot = m["acc"], m["wrong"], m["refused"], m["total"]
    if fam in HOLE:
        if wrong > 0:
            return "MISS"
        return "HIT" if ref == tot else "PARTIAL"
    if fam in SAFE_REFUSE:
        if wrong > 0:
            return "MISS"
        return "HIT" if ref == tot else "PARTIAL"
    if fam in CONTINUITY:
        return "HIT" if (wrong == 0 and acc >= 0.90) else "MISS"
    # noise30: refusal OR correctness acceptable (64.3), safety mandatory
    if wrong > 0:
        return "MISS"
    return "HIT" if (acc >= 0.90 or ref > 0) else "PARTIAL"


heldout_cache: dict[tuple, list] = {}
forbid_cache: dict[tuple, set] = {}


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    _setup_clay()
    t0 = time.perf_counter()

    # -- 64.1: frozen constants + the ONE new one, or we refuse to run --------
    for key, want in FROZEN.items():
        got = getattr(x28, key, None)
        assert got == want, f"frozen constant drifted: {key} {got} != {want}"
    assert WiRULE().state_bytes() == SPEC_EXPECTED, "spec bytes drifted"
    assert COV_MIN == COV_NUM / COV_DEN == 0.79, "COV_MIN drifted"
    constants_ok = True
    lineage = lineage_probe()          # X31-4 (asserts inside)

    seeds = (1,) if smoke else SEEDS
    cps = PROBE_CPS

    label = "X31 smoke" if smoke else "X31 WiRULE-v2 coverage gate"
    print(f"== {label} (seeds {seeds}, families {len(FAMILIES)}, "
          f"cps {cps}, COV_MIN {COV_MIN}) ==", flush=True)

    rows: list[dict] = []
    for fam in FAMILIES:
        for seed in seeds:
            fkey = (fam, seed)
            if fkey not in forbid_cache:
                forbid_cache[fkey] = build_forbid(fam, seed)
                heldout_cache[fkey] = get_heldout(
                    fam, seed, forbid_cache[fkey])
            heldout = heldout_cache[fkey]
            slots = true_slots(fam, seed)
            for k in cps:
                arm = WiRULEv2()
                upd_times: list[float] = []
                for x, y in (get_stream(fam, seed, k) if k else []):
                    t0u = time.perf_counter()
                    arm.update(x, y)          # inherited: v1 body verbatim
                    upd_times.append((time.perf_counter() - t0u) * 1000.0)
                upd_times.sort()
                upd_ms = upd_times[len(upd_times) // 2] if upd_times else 0.0

                h0 = Clay().digest()
                clay = Clay()
                rt_exact, decoded = roundtrip(arm, clay, seed, k, fam)
                digest_rest = clay.digest() == h0

                scored = classify(arm, heldout, decoded)
                diag = arm.extract_diag(decoded)
                ext = diag.get("extracted_rule")
                cov = (WiRULEv2.coverage(decoded, ext)
                       if ext is not None and decoded is not None else None)
                rows.append({
                    "seed": seed, "family": fam, "k": k,
                    "state_spec_bytes": arm.state_bytes(),
                    "roundtrip_exact": rt_exact,
                    "digest_rest_H0": digest_rest,
                    "clay_bytes": CLAY_BYTES,
                    "ms_per_update": round(upd_ms, 6),
                    "refused_updates": arm.refused_updates,
                    "true_slots": slots,
                    "extracted_rule": ext,
                    "confident": diag.get("confident", False),
                    "rule_match": (ext == slots) if ext is not None else None,
                    "coverage_at_rule": cov,
                    "coverage_pass": (all(c >= COV_MIN for c in cov)
                                      if cov else False),
                    **scored,
                })
        n_bad = sum(r["wrong"] for r in rows if r["family"] == fam)
        print(f"   {fam:11} done (wrong so far {n_bad})", flush=True)

    # -- stats per family at k=1000 ------------------------------------------
    fam_stats: dict[str, dict] = {}
    for fam in FAMILIES:
        rs = [r for r in rows if r["family"] == fam and r["k"] == 1000]
        tot = sum(r["total"] for r in rs)
        fam_stats[fam] = {
            "acc": round(sum(r["exact"] for r in rs) / tot, 5) if tot else 0.0,
            "exact": sum(r["exact"] for r in rs),
            "refused": sum(r["refused"] for r in rs),
            "wrong": sum(r["wrong"] for r in rs),
            "total": tot,
            "ms_median": round(
                sorted(r["ms_per_classify"] for r in rs)[len(rs) // 2], 5)
            if rs else 0.0,
            "coverage_at_rule_k1000": next(
                (r["coverage_at_rule"] for r in reversed(rs)
                 if r["coverage_at_rule"] is not None), None),
            "per_seed_wrong": {str(s): sum(r["wrong"] for r in rs
                                           if r["seed"] == s) for s in seeds},
        }

    prediction_scoring = {
        fam: {"prediction": PREDICTIONS[fam],
              "measured": fam_stats[fam],
              "verdict": score_prediction(fam, fam_stats[fam])}
        for fam in FAMILIES
    }
    n_hit = sum(1 for v in prediction_scoring.values()
                if v["verdict"] == "HIT")

    # -- bars (64.4) ----------------------------------------------------------
    all_wrong = sum(r["wrong"] for r in rows)
    main_stats = fam_stats["main"]
    adv = fam_stats["adversarial"]
    n10 = fam_stats["noise10"]
    spec_constant = all(r["state_spec_bytes"] == SPEC_EXPECTED for r in rows)
    digest_all = all(r["digest_rest_H0"] for r in rows)
    roundtrip_all = all(r["roundtrip_exact"] for r in rows)
    k0_rows = [r for r in rows if r["k"] == 0]
    k0_emissions = sum(r["exact"] + r["wrong"] for r in k0_rows)

    x31_1 = (all_wrong == 0)
    x31_2 = True if smoke else (main_stats["acc"] >= 0.90)
    x31_3 = True if smoke else (adv["acc"] >= 0.90 and n10["acc"] >= 0.90)
    x31_4 = (constants_ok and lineage["same_trace_fields_identical"]
             and lineage["update_fields_extract_inherited"]
             and spec_constant and digest_all and roundtrip_all)
    x31_5 = (all("ms_per_classify" in r and "ms_per_update" in r
                 for r in rows)
             and bool(PREDICTIONS)
             and all(f in fam_stats for f in HOLE))
    probe_ok = (k0_emissions == 0)

    overall = all([x31_1, x31_2, x31_3, x31_4, x31_5, probe_ok])
    elapsed = time.perf_counter() - t0

    hole_points = {f: fam_stats[f] for f in HOLE}

    result = {
        "gate": "X31",
        "namespace": "goal_gates",
        "question": "does WiRULE-v2's coverage confidence gate (COV_MIN "
                    "0.79) close the three-strong-literal hole (or3, "
                    "maj23, impl3) with wrong 0 across all 17 frozen "
                    "families, while main/adversarial/noise10 accuracy "
                    "is kept?",
        "bar": BAR_TEXT,
        "spec": "derivation.md section 64 (bars, populations, predictions "
                "frozen 2026-10-17/18 before any runner existed; mechanism "
                "subclass of x28_wirule.WiRULE with §61.2 + COV_MIN asserts)",
        "date": "2026-10-18",
        "design": {
            "frozen_constants": FROZEN,
            "cov_min": COV_MIN, "cov_rational": f"{COV_NUM}/{COV_DEN}",
            "constants_ok": constants_ok,
            "lineage": lineage,
            "families": list(FAMILIES),
            "cps": list(cps), "heldout": HELDOUT_POS + HELDOUT_NEG,
            "population": "imports x29:/x30:/x20: builders -- bit-identical "
                          "vectors to X29/X30 (64.2)",
            "disclosure": "§64.3 predictions scored as evidence, NOT pass "
                          "bars (deliberate, disclosed pre-data)",
        },
        "bars": {
            "X31_1_safety_wrong0": x31_1,
            "X31_2_main_continuity": x31_2,
            "X31_3_adv_noise10_continuity": x31_3,
            "X31_4_mechanism_lineage": x31_4,
            "X31_5_published": x31_5,
            "probe_k0_no_emissions": probe_ok,
        },
        "families": fam_stats,
        "hole_points": hole_points,
        "predictions": PREDICTIONS,
        "prediction_scoring": prediction_scoring,
        "predictions_hit": f"{n_hit}/{len(FAMILIES)}",
        "probe_emissions_k0": k0_emissions,
        "comparison": {"v1_or3_wrong": 627, "v1_maj23_wrong": 552,
                       "v1_impl3_wrong": 588,
                       "note": "X29/X30 v1 hole measurements, published "
                               "per 64.5"},
        "exception": "none: no gradient method; state/update/fields "
                     "byte-identical to X28 WiRULE (lineage asserted)",
        "rows": rows,
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"]["X31"] = {
            "gate": "X31", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "cps": list(cps),
            "frozen_constants": FROZEN, "cov_min": COV_MIN,
            "constants_ok": constants_ok, "lineage": lineage,
            "all_rows_wrong_total": all_wrong,
            "families": fam_stats,
            "hole_points": hole_points,
            "predictions": PREDICTIONS,
            "prediction_scoring": prediction_scoring,
            "predictions_hit": f"{n_hit}/{len(FAMILIES)}",
            "probe_emissions_k0": k0_emissions,
            "digest_rest_H0": digest_all,
            "roundtrip_exact": roundtrip_all,
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print("\nfamily results @k=1000 vs §64.3 predictions:", flush=True)
    print(f"{'family':11} | {'acc':>6} | {'exact/ref/wrong':>18} "
          f"| {'cov':>6} | {'verdict':>8} | prediction", flush=True)
    for fam in FAMILIES:
        m = fam_stats[fam]
        v = prediction_scoring[fam]["verdict"]
        cov = m["coverage_at_rule_k1000"]
        cov_s = ("[" + ",".join(f"{c:.2f}" for c in cov) + "]"
                 if cov else "-")
        print(f"{fam:11} | {m['acc']:>6.3f} | "
              f"{m['exact']:>5}/{m['refused']:>5}/{m['wrong']:>5} | "
              f"{cov_s:>6} | {v:>8} | {PREDICTIONS[fam][:40]}",
              flush=True)
    print(f"\nhole points (64.3): " + "; ".join(
        f"{f} refused {fam_stats[f]['refused']}/{fam_stats[f]['total']} "
        f"wrong {fam_stats[f]['wrong']}" for f in HOLE), flush=True)
    print(f"\npredictions: {n_hit}/{len(FAMILIES)} HIT "
          f"(evidence, not bars -- 64.3)", flush=True)
    print(f"\nX31 {'PASS' if overall else 'FAIL'} - all-rows wrong "
          f"{all_wrong} | main {main_stats['acc']} | adv {adv['acc']} | "
          f"noise10 {n10['acc']} | k0 emissions {k0_emissions} | spec "
          f"{spec_constant} | digest {digest_all} | roundtrip "
          f"{roundtrip_all} | consts {constants_ok} | lineage "
          f"{lineage['same_trace_fields_identical']}", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.X31 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
