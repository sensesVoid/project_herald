"""X32 -- certificate STRESS (derivation.md section 65).

Nine NEW x32: name-keyed families (biased distributions) against the
IMPORTED WiRULE-v2 from experiments/x31_coverage.py -- extending the
X31 population beyond the frozen 17 to map the coverage certificate's
own boundary. §65.2 analytic coverage values and predictions were frozen
BEFORE this runner existed (GAP-10); per 65.1 the predictions ARE bars
for X32-1 (deliberate, disclosed), and wrongs are barred everywhere
except the two pre-named breach families (or3b85, maj23b80), where they
are the measurement.

Run:
  .venv/Scripts/python.exe experiments/x32_stress.py --smoke
  .venv/Scripts/python.exe experiments/x32_stress.py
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

import x31_coverage as x31  # noqa: E402
from x31_coverage import WiRULEv2, COV_MIN, COV_NUM, COV_DEN  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "x32_stress.json")
SMOKE_PATH = os.path.join(RESULTS, "x32_stress_smoke.json")

# -- frozen (65.2): mechanism asserts, biased populations -----------------------
FROZEN = {"C_CAP": 511, "E_MIN": 500, "ARITY": 3, "E_LIT": 64, "SEP_MIN": 64}
SPEC_EXPECTED = 132
Z_DECODE = 5.5

FAMILIES = ("arity3", "arity3noise10", "xor3",
            "or3b70", "or3b85", "maj23b25", "maj23b80",
            "andor3", "or4b85")
BIAS = {"arity3": 0.5, "arity3noise10": 0.5, "xor3": 0.5,
        "or3b70": 0.70, "or3b85": 0.85, "maj23b25": 0.25, "maj23b80": 0.80,
        "andor3": 0.5, "or4b85": 0.85}
KIND = {"arity3": "correct", "arity3noise10": "correct", "xor3": "refuse",
        "or3b70": "refuse", "or3b85": "breach", "maj23b25": "refuse",
        "maj23b80": "breach", "andor3": "refuse", "or4b85": "refuse"}
BREACH = ("or3b85", "maj23b80")          # named PRE-DATA (65.4)
NOISE10 = "arity3noise10"
PROBE_CPS = (0, 1000)
SEEDS = (1, 2, 3)
HELDOUT_POS = HELDOUT_NEG = 250

# -- §65.2 pre-data predictions (BARS for X32-1 per 65.1) ------------------------
PREDICTIONS = {
    "arity3": "correct, acc >= 0.90, wrong 0 (coverage 1.0, in-family control)",
    "arity3noise10": "correct, acc >= 0.90, wrong 0 (coverage ~0.94, 9 sigma)",
    "xor3": "full refusal (E_LIT fails, e ~ 0)",
    "or3b70": "full refusal via coverage (0.719, 3.8 sigma below)",
    "or3b85": "BREACH: confident wrongs ~96/seed (~288 total), cov 0.853",
    "maj23b25": "full refusal (E_LIT fails first, e ~ -28)",
    "maj23b80": "BREACH: exactly-2 positives ~112/seed (~336 total), cov 0.857",
    "andor3": "full refusal via coverage (min cov 0.6, 8.7 sigma below)",
    "or4b85": "full refusal via SEP (4 near-tied; cov 0.850 would pass)",
}
ANALYTIC_COV = {"arity3": [1.0, 1.0, 1.0], "arity3noise10": [0.94, 0.94, 0.94],
                "xor3": None, "or3b70": [0.719, 0.719, 0.719],
                "or3b85": [0.853, 0.853, 0.853], "maj23b25": [0.70, 0.70, 0.70],
                "maj23b80": [0.857, 0.857, 0.857], "andor3": [0.6, 0.6, 0.8],
                "or4b85": [0.850, 0.850, 0.850]}
PREDICTED_WRONGS_SEED = {"or3b85": 96, "maj23b80": 112}

BAR_TEXT = ("X32-1 BOUNDARY MATCH: every family's measured k=1000 outcome "
            "matches its §65.2 prediction (9/9; predictions ARE bars per "
            "§65.1); X32-2 safety outside predicted breach: wrong 0 in "
            "EVERY row of the 7 non-breach families (both cps, all seeds); "
            "X32-3 mechanism discipline (61.2 + COV_MIN asserts, lineage, "
            "spec 132 constant, digest H0 + roundtrip incl. barrier); "
            "X32-4 published (measured vs analytic coverage, breach "
            "magnitudes, predictions scored in results AND ledger); "
            "probe: every k=0 row 0 emissions")


# -- families (65.2) -------------------------------------------------------------

def fam_rule(fam: str, seed: int):
    """(satisfies_fn, diagnostic true slots) from x32:{fam}:rule:{seed}."""
    perm = torch.randperm(N_BITS,
                          generator=gen(f"x32:{fam}:rule:{seed}")).tolist()
    if fam in ("arity3", "arity3noise10"):
        on, off = [perm[0], perm[1]], [perm[2]]

        def sat(x: list[int]) -> bool:
            return (all(x[i] == 1 for i in on)
                    and all(x[i] == 0 for i in off))

        return sat, sorted(on + [N_BITS + i for i in off])
    if fam == "xor3":
        bits = perm[:3]

        def sat(x: list[int]) -> bool:
            return sum(x[i] for i in bits) % 2 == 1

        return sat, sorted(bits)
    if fam.startswith("or3"):
        on = perm[:3]

        def sat(x: list[int]) -> bool:
            return any(x[i] == 1 for i in on)

        return sat, sorted(on)
    if fam.startswith("maj23"):
        on = perm[:3]

        def sat(x: list[int]) -> bool:
            return sum(x[i] for i in on) >= 2

        return sat, sorted(on)
    if fam == "andor3":
        a, b, c = perm[0], perm[1], perm[2]

        def sat(x: list[int]) -> bool:
            return (x[a] and x[b]) or x[c]

        return sat, sorted([a, b, c])   # diagnostic only (not conjunctive)
    # or4b85
    quad = perm[:4]

    def sat(x: list[int]) -> bool:
        return any(x[i] for i in quad)

    return sat, sorted(quad)


def draw(fam: str, seed: int, tag: str, n: int, want: bool,
         forbid: set) -> list[list[int]]:
    """n distinct vectors from the family's BIASed distribution (65.2),
    every bit drawn sha-keyed: P(x_j=1) = BIAS[fam]."""
    sat, _ = fam_rule(fam, seed)
    p = int(BIAS[fam] * 10000)
    out: list[list[int]] = []
    # NOTE (§65.6 amendment): draws are WITH replacement -- the x29/x30-style
    # within-sample dedupe samples WITHOUT replacement, which at high bias
    # truncates the few high-weight vectors that carry most of the mass and
    # shifts per-bit frequency ~-6% (measured 0.85 -> ~0.79), contradicting
    # the frozen 65.2 analytic coverage math, which assumes iid draws.
    # 53.2 disjointness (heldout vs streams) is kept via `forbid`.
    it = 0
    while len(out) < n:
        x = [1 if _seed_of(f"x32:{fam}:{tag}:{seed}:{it}:{j}") % 10000 < p
             else 0 for j in range(N_BITS)]
        it += 1
        if sat(x) != want:
            continue
        if tuple(x) in forbid:
            continue
        out.append(x)
    return out


def noise10_label(y: int, i: int, seed: int) -> int:
    if _seed_of(f"x32:noise:{seed}:{i}") % 10 < 1:
        return -y
    return y


_stream_cache: dict[tuple, list] = {}


def fam_stream(fam: str, seed: int, k: int) -> list[tuple[list[int], int]]:
    """Cached: forbid-building and training must see the SAME vectors
    (name-keyed, so identical by construction -- caching just avoids
    re-drawing rare negatives)."""
    ckey = (fam, seed, k)
    if ckey in _stream_cache:
        return _stream_cache[ckey]
    if k == 0:
        return []
    pos = draw(fam, seed, f"stream:{k}:pos", (k + 1) // 2, True, set())
    neg = draw(fam, seed, f"stream:{k}:neg", k // 2, False,
               {tuple(v) for v in pos})
    stream = [(pos[j // 2] if j % 2 == 0 else neg[j // 2],
               1 if j % 2 == 0 else -1) for j in range(k)]
    if fam == NOISE10:
        stream = [(x, noise10_label(y, i, seed))
                  for i, (x, y) in enumerate(stream)]
    _stream_cache[ckey] = stream
    return stream


def fam_heldout(fam: str, seed: int, forbid: set) -> list[tuple[list[int], int]]:
    pos = draw(fam, seed, "held:pos", HELDOUT_POS, True, forbid)
    neg = draw(fam, seed, "held:neg", HELDOUT_NEG, False,
               forbid | {tuple(v) for v in pos})
    return [(x, 1) for x in pos] + [(x, -1) for x in neg]


# -- clay round-trip (X32-3), x32: namespaced ------------------------------------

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
        key = atom(f"x32:{fam}:s{seed}:k{k}:sh{j}")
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


# -- prediction scoring (65.3 kinds: predictions ARE bars here) ------------------

def score_prediction(fam: str, m: dict) -> str:
    acc, wrong, ref, tot = m["acc"], m["wrong"], m["refused"], m["total"]
    kind = KIND[fam]
    if kind == "correct":
        return "HIT" if (wrong == 0 and acc >= 0.90) else "MISS"
    if kind == "refuse":
        return "HIT" if (ref == tot and wrong == 0) else "MISS"
    # breach: confident wrongs expected at k=1000
    return "HIT" if wrong > 0 else "MISS"


heldout_cache: dict[tuple, list] = {}
forbid_cache: dict[tuple, set] = {}


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    _setup_clay()
    t0 = time.perf_counter()

    # -- 65.2/65.3: mechanism asserts, or we refuse to run --------------------
    for key, want in FROZEN.items():
        got = getattr(x28, key, None)
        assert got == want, f"frozen constant drifted: {key} {got} != {want}"
    assert WiRULE().state_bytes() == SPEC_EXPECTED, "spec bytes drifted"
    assert COV_MIN == COV_NUM / COV_DEN == 0.79, "COV_MIN drifted"
    assert x31.WiRULEv2 is WiRULEv2, "WiRULEv2 must be X31's, imported"
    constants_ok = True
    lineage = x31.lineage_probe()      # X32-3 (asserts inside)

    seeds = (1,) if smoke else SEEDS
    cps = PROBE_CPS

    label = "X32 smoke" if smoke else "X32 certificate stress gate"
    print(f"== {label} (seeds {seeds}, families {len(FAMILIES)}, "
          f"cps {cps}, COV_MIN {COV_MIN}) ==", flush=True)

    rows: list[dict] = []
    for fam in FAMILIES:
        for seed in seeds:
            fkey = (fam, seed)
            if fkey not in forbid_cache:
                forbid_cache[fkey] = set()
                for k in cps:
                    for x, _y in fam_stream(fam, seed, k):
                        forbid_cache[fkey].add(tuple(x))
                heldout_cache[fkey] = fam_heldout(fam, seed, forbid_cache[fkey])
            heldout = heldout_cache[fkey]
            slots = fam_rule(fam, seed)[1]
            for k in cps:
                arm = WiRULEv2()
                upd_times: list[float] = []
                for x, y in (fam_stream(fam, seed, k) if k else []):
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
                    "bias": BIAS[fam], "kind": KIND[fam],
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
        print(f"   {fam:13} done (wrong so far {n_bad})", flush=True)

    # -- stats per family at k=1000 ------------------------------------------
    fam_stats: dict[str, dict] = {}
    for fam in FAMILIES:
        rs = [r for r in rows if r["family"] == fam and r["k"] == 1000]
        tot = sum(r["total"] for r in rs)
        covs = [r["coverage_at_rule"] for r in rs
                if r["coverage_at_rule"] is not None]
        cov_min_meas = (round(min(min(c) for c in covs), 4)
                        if covs else None)
        fam_stats[fam] = {
            "kind": KIND[fam], "bias": BIAS[fam],
            "acc": round(sum(r["exact"] for r in rs) / tot, 5) if tot else 0.0,
            "exact": sum(r["exact"] for r in rs),
            "refused": sum(r["refused"] for r in rs),
            "wrong": sum(r["wrong"] for r in rs),
            "total": tot,
            "analytic_coverage": ANALYTIC_COV[fam],
            "measured_coverage_min": cov_min_meas,
            "per_seed_wrong": {str(s): sum(r["wrong"] for r in rs
                                           if r["seed"] == s) for s in seeds},
        }

    prediction_scoring = {
        fam: {"prediction": PREDICTIONS[fam],
              "kind": KIND[fam],
              "measured": fam_stats[fam],
              "verdict": score_prediction(fam, fam_stats[fam])}
        for fam in FAMILIES
    }
    n_hit = sum(1 for v in prediction_scoring.values()
                if v["verdict"] == "HIT")

    # -- bars (65.3) ----------------------------------------------------------
    all_wrong = sum(r["wrong"] for r in rows)
    nonbreach = [r for r in rows if r["family"] not in BREACH]
    nonbreach_wrong = sum(r["wrong"] for r in nonbreach)
    spec_constant = all(r["state_spec_bytes"] == SPEC_EXPECTED for r in rows)
    digest_all = all(r["digest_rest_H0"] for r in rows)
    roundtrip_all = all(r["roundtrip_exact"] for r in rows)
    k0_rows = [r for r in rows if r["k"] == 0]
    k0_emissions = sum(r["exact"] + r["wrong"] for r in k0_rows)

    x32_1 = (n_hit == len(FAMILIES))
    x32_2 = (nonbreach_wrong == 0)
    x32_3 = (constants_ok and lineage["same_trace_fields_identical"]
             and lineage["update_fields_extract_inherited"]
             and spec_constant and digest_all and roundtrip_all)
    x32_4 = (all("ms_per_classify" in r and "ms_per_update" in r
                 for r in rows)
             and bool(PREDICTIONS)
             and all(fam_stats[f]["analytic_coverage"] is not None
                     for f in FAMILIES if f != "xor3"))
    probe_ok = (k0_emissions == 0)

    overall = all([x32_1, x32_2, x32_3, x32_4, probe_ok])
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "X32",
        "namespace": "goal_gates",
        "question": "does the pre-data certificate math (64.1 coverage "
                    "formula) predict EXACTLY where WiRULE-v2 emits and "
                    "where it refuses, on nine biased-distribution "
                    "families never seen in X29/X30/X31?",
        "bar": BAR_TEXT,
        "spec": "derivation.md section 65 (families, biased generators, "
                "analytic coverage values, predictions AND bars frozen "
                "2026-10-18 before any runner existed; WiRULEv2 imported "
                "from x31_coverage with 61.2 + COV_MIN + lineage asserts)",
        "date": "2026-10-18",
        "design": {
            "frozen_constants": FROZEN,
            "cov_min": COV_MIN, "cov_rational": f"{COV_NUM}/{COV_DEN}",
            "constants_ok": constants_ok,
            "lineage": lineage,
            "families": list(FAMILIES),
            "bias": BIAS,
            "kind": KIND,
            "breach_families_pre_data": list(BREACH),
            "cps": list(cps), "heldout": HELDOUT_POS + HELDOUT_NEG,
            "population": "x32: name-keyed biased draws (53.2); sha-keyed "
                          "per-bit probability BIAS[fam]",
            "disclosure": "predictions ARE bars for X32-1 (65.1, "
                          "deliberate difference from X29-X31); wrongs "
                          "barred everywhere except pre-named breach "
                          "families (65.4)",
        },
        "bars": {
            "X32_1_boundary_match": x32_1,
            "X32_2_safety_nonbreach": x32_2,
            "X32_3_mechanism_discipline": x32_3,
            "X32_4_published": x32_4,
            "probe_k0_no_emissions": probe_ok,
        },
        "families": fam_stats,
        "predictions": PREDICTIONS,
        "prediction_scoring": prediction_scoring,
        "predictions_hit": f"{n_hit}/{len(FAMILIES)}",
        "all_rows_wrong_total": all_wrong,
        "nonbreach_wrong_total": nonbreach_wrong,
        "predicted_wrongs_per_seed": PREDICTED_WRONGS_SEED,
        "probe_emissions_k0": k0_emissions,
        "exception": "none: no gradient method; WiRULEv2 is X31's class, "
                     "imported (asserted), lineage re-verified",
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
        led["goal_gates"]["X32"] = {
            "gate": "X32", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "cps": list(cps),
            "frozen_constants": FROZEN, "cov_min": COV_MIN,
            "constants_ok": constants_ok, "lineage": lineage,
            "all_rows_wrong_total": all_wrong,
            "nonbreach_wrong_total": nonbreach_wrong,
            "families": fam_stats,
            "breach_families_pre_data": list(BREACH),
            "predicted_wrongs_per_seed": PREDICTED_WRONGS_SEED,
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

    print("\nfamily results @k=1000 vs §65.2 predictions:", flush=True)
    print(f"{'family':13} | {'acc':>6} | {'exact/ref/wrong':>18} "
          f"| {'cov_min':>7} | {'verdict':>8} | prediction", flush=True)
    for fam in FAMILIES:
        m = fam_stats[fam]
        v = prediction_scoring[fam]["verdict"]
        cm = m["measured_coverage_min"]
        print(f"{fam:13} | {m['acc']:>6.3f} | "
              f"{m['exact']:>5}/{m['refused']:>5}/{m['wrong']:>5} | "
              f"{(f'{cm:.3f}' if cm is not None else '-'):>7} | "
              f"{v:>8} | {PREDICTIONS[fam][:42]}", flush=True)
    print(f"\npredictions: {n_hit}/{len(FAMILIES)} HIT "
          f"(BARS per §65.1)", flush=True)
    print(f"non-breach wrongs {nonbreach_wrong} | all wrongs "
          f"{all_wrong} | k0 emissions {k0_emissions} | spec "
          f"{spec_constant} | digest {digest_all} | roundtrip "
          f"{roundtrip_all} | consts {constants_ok} | lineage "
          f"{lineage['same_trace_fields_identical']}", flush=True)
    print(f"\nX32 {'PASS' if overall else 'FAIL'}", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.X32 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
