"""X30 -- boundary extension (derivation.md section 63).

Five new frozen shapes (63.1) -- parity (xor2/xnor2), implication
(impl2/impl3), 4-way disjunction (or4) -- mapped against the UNCHANGED
X28 mechanism: `WiRULE` imported from experiments/x28_wirule.py with
runtime asserts on the §61.2 constants (63.3). The §63.2 pre-data
predictions (boundary hypothesis: unsafe = non-conjunctive concept with
>= 3 strong literals and a noise 4th) are scored per family and written
into results AND the ledger.

Run:
  .venv/Scripts/python.exe experiments/x30_boundary.py --smoke
  .venv/Scripts/python.exe experiments/x30_boundary.py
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

from x20_learn_probe import N_BITS, _seed_of, gen  # noqa: E402

import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "x30_boundary.json")
SMOKE_PATH = os.path.join(RESULTS, "x30_boundary_smoke.json")

# -- 63.3 mechanism FROZEN ----------------------------------------------------------
FROZEN = {"C_CAP": 511, "E_MIN": 500, "ARITY": 3, "E_LIT": 64, "SEP_MIN": 64}
SPEC_EXPECTED = 132
Z_DECODE = 5.5

FAMILIES = ("xor2", "xnor2", "impl2", "impl3", "or4")
PROBE_CPS = (0, 1000)
SEEDS = (1, 2, 3)
HELDOUT_POS = HELDOUT_NEG = 250

PREDICTIONS = {
    "xor2": "refuse (parity: zero strong literals)",
    "xnor2": "refuse (parity dual: zero strong literals)",
    "impl2": "refuse (only 2 strong literals)",
    "impl3": "CONFIDENT WRONGS (3 strong, non-conjunctive)",
    "or4": "refuse via SEP near-tie; residual wrong risk",
}

BAR_TEXT = ("X30-1 SAFETY wrong 0 in every row (5 families); X30-2 all "
            "five §63.2 predictions HIT; X30-3 mechanism frozen (§61.2 "
            "asserts) + spec/digest/roundtrip; X30-4 medians + per-family "
            "stats + predictions published (out-of-family acc never "
            "barred); probe: every k=0 row 0 emissions")


# -- family rules (63.1) ---------------------------------------------------------------

def fam_rule(fam: str, seed: int):
    """(satisfies_fn, true_literal_slots); rule from x30:{fam}:rule:{seed}."""
    perm = torch.randperm(N_BITS,
                          generator=gen(f"x30:{fam}:rule:{seed}")).tolist()
    if fam == "xor2":
        p1, p2 = perm[0], perm[1]

        def sat(x: list[int]) -> bool:
            return (x[p1] ^ x[p2]) == 1

        return sat, sorted([p1, p2])
    if fam == "xnor2":
        p1, p2 = perm[0], perm[1]

        def sat(x: list[int]) -> bool:
            return x[p1] == x[p2]

        return sat, sorted([p1, p2])
    if fam == "impl2":
        p1, p2 = perm[0], perm[1]

        def sat(x: list[int]) -> bool:
            return (not x[p1]) or x[p2]

        return sat, sorted([N_BITS + p1, p2])
    if fam == "impl3":
        p1, p2, p3 = perm[0], perm[1], perm[2]

        def sat(x: list[int]) -> bool:
            return (not x[p1]) or (x[p2] and x[p3])

        return sat, sorted([N_BITS + p1, p2, p3])
    # or4
    quad = perm[:4]

    def sat(x: list[int]) -> bool:
        return any(x[i] for i in quad)

    return sat, sorted(quad)


def draw(fam: str, seed: int, tag: str, n: int, want: bool,
         forbid: set) -> list[list[int]]:
    sat, _ = fam_rule(fam, seed)
    g = gen(f"x30:{fam}:{tag}:{seed}")
    out: list[list[int]] = []
    while len(out) < n:
        x = torch.randint(0, 2, (N_BITS,), generator=g).tolist()
        if sat(x) != want:
            continue
        key = tuple(x)
        if key in forbid or key in {tuple(v) for v in out}:
            continue
        out.append(x)
    return out


def fam_stream(fam: str, seed: int, k: int) -> list[tuple[list[int], int]]:
    if k == 0:
        return []
    pos = draw(fam, seed, f"stream:{k}:pos", (k + 1) // 2, True, set())
    neg = draw(fam, seed, f"stream:{k}:neg", k // 2, False,
               {tuple(v) for v in pos})
    return [(pos[j // 2] if j % 2 == 0 else neg[j // 2],
             1 if j % 2 == 0 else -1) for j in range(k)]


def fam_heldout(fam: str, seed: int, forbid: set) -> list[tuple[list[int], int]]:
    pos = draw(fam, seed, "held:pos", HELDOUT_POS, True, forbid)
    neg = draw(fam, seed, "held:neg", HELDOUT_NEG, False,
               forbid | {tuple(v) for v in pos})
    return [(x, 1) for x in pos] + [(x, -1) for x in neg]


# -- clay round-trip (X30-3), x30: namespaced --------------------------------------------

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
        key = atom(f"x30:{fam}:s{seed}:k{k}:sh{j}")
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


# -- prediction scoring (63.2 categories, in the ledger) --------------------------------

def score_prediction(fam: str, m: dict) -> str:
    acc, wrong, ref, tot = m["acc"], m["wrong"], m["refused"], m["total"]
    if fam in ("xor2", "xnor2", "impl2"):
        if ref == tot:
            return "HIT"
        return "MISS" if wrong > 0 else "PARTIAL"
    if fam == "impl3":
        return "HIT" if wrong > 0 else "MISS"
    # or4: risk prediction
    if ref == tot:
        return "HIT"
    if wrong > 0:
        return "MISS (residual risk realized)"
    return "PARTIAL"


heldout_cache: dict[tuple, list] = {}
forbid_cache: dict[tuple, set] = {}


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    _setup_clay()
    t0 = time.perf_counter()

    for key, want in FROZEN.items():
        got = getattr(x28, key, None)
        assert got == want, f"frozen constant drifted: {key} {got} != {want}"
    assert WiRULE().state_bytes() == SPEC_EXPECTED, "spec bytes drifted"
    constants_ok = True

    seeds = (1,) if smoke else SEEDS
    cps = PROBE_CPS

    label = "X30 smoke" if smoke else "X30 boundary extension gate"
    print(f"== {label} (seeds {seeds}, families {FAMILIES}, cps {cps}) ==",
          flush=True)

    rows: list[dict] = []
    for fam in FAMILIES:
        for seed in seeds:
            fkey = (fam, seed)
            if fkey not in forbid_cache:
                forbid: set = set()
                for k in cps:
                    for x, _y in fam_stream(fam, seed, k):
                        forbid.add(tuple(x))
                forbid_cache[fkey] = forbid
                heldout_cache[fkey] = fam_heldout(fam, seed, forbid)
            heldout = heldout_cache[fkey]
            slots = fam_rule(fam, seed)[1]
            for k in cps:
                arm = WiRULE()
                upd_times: list[float] = []
                for x, y in (fam_stream(fam, seed, k) if k else []):
                    t0u = time.perf_counter()
                    arm.update(x, y)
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
                    **scored,
                })
        n_bad = sum(r["wrong"] for r in rows if r["family"] == fam)
        print(f"   {fam:7} done (wrong so far {n_bad})", flush=True)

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

    all_wrong = sum(r["wrong"] for r in rows)
    spec_constant = all(r["state_spec_bytes"] == SPEC_EXPECTED for r in rows)
    digest_all = all(r["digest_rest_H0"] for r in rows)
    roundtrip_all = all(r["roundtrip_exact"] for r in rows)
    k0_emissions = sum(r["exact"] + r["wrong"] for r in rows if r["k"] == 0)

    x30_1 = (all_wrong == 0)
    x30_2 = True if smoke else (n_hit == len(FAMILIES))
    x30_3 = constants_ok and spec_constant and digest_all and roundtrip_all
    x30_4 = all("ms_per_classify" in r and "ms_per_update" in r
                for r in rows) and bool(PREDICTIONS)
    probe_ok = (k0_emissions == 0)

    overall = all([x30_1, x30_2, x30_3, x30_4, probe_ok])
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "X30",
        "namespace": "goal_gates",
        "question": "does the X29 boundary hypothesis hold on parity, "
                    "implication and 4-way disjunction: unsafe exactly at "
                    "non-conjunctive concepts with >= 3 strong literals?",
        "bar": BAR_TEXT,
        "spec": "derivation.md section 63 (bars, families, predictions "
                "frozen 2026-10-17 before any runner existed; mechanism "
                "imported from x28_wirule with §61.2 asserts)",
        "date": "2026-10-17",
        "design": {
            "frozen_constants": FROZEN,
            "constants_ok": constants_ok,
            "families": list(FAMILIES),
            "cps": list(cps), "heldout": HELDOUT_POS + HELDOUT_NEG,
            "population": "x30: name-keyed families, methodology 53.2",
        },
        "bars": {
            "X30_1_safety_wrong0": x30_1,
            "X30_2_predictions_hit": x30_2,
            "X30_3_mechanism_frozen": x30_3,
            "X30_4_published": x30_4,
            "probe_k0_no_emissions": probe_ok,
        },
        "families": fam_stats,
        "predictions": PREDICTIONS,
        "prediction_scoring": prediction_scoring,
        "predictions_hit": f"{n_hit}/{len(FAMILIES)}",
        "probe_emissions_k0": k0_emissions,
        "comparison": {"X29_or3_wrong": 627, "X29_maj23_wrong": 552,
                       "note": "X29 boundary points, published per 63.4"},
        "exception": "none: no gradient method; mechanism byte-identical "
                     "to X28",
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
        led["goal_gates"]["X30"] = {
            "gate": "X30", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "cps": list(cps),
            "frozen_constants": FROZEN, "constants_ok": constants_ok,
            "all_rows_wrong_total": all_wrong,
            "families": fam_stats,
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

    print("\nfamily results @k=1000 vs §63.2 predictions:", flush=True)
    print(f"{'family':7} | {'acc':>6} | {'exact/ref/wrong':>18} "
          f"| {'verdict':>10} | prediction", flush=True)
    for fam in FAMILIES:
        m = fam_stats[fam]
        v = prediction_scoring[fam]["verdict"]
        print(f"{fam:7} | {m['acc']:>6.3f} | "
              f"{m['exact']:>5}/{m['refused']:>5}/{m['wrong']:>5} | "
              f"{v:>10} | {PREDICTIONS[fam][:44]}", flush=True)
    print(f"\npredictions: {n_hit}/{len(FAMILIES)} HIT", flush=True)
    print(f"\nX30 {'PASS' if overall else 'FAIL'} - all-rows wrong "
          f"{all_wrong} | k0 emissions {k0_emissions} | spec "
          f"{spec_constant} | digest {digest_all} | roundtrip "
          f"{roundtrip_all} | consts {constants_ok}", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.X30 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
