"""diag_x32_bias -- PIN THE EXACT BIAS CROSSINGS (X32's bracket refined).

X32 (derivation.md 65.7) bracketed the certificate boundary: for the or3
shape the crossing sits between p=0.70 (refuses) and p=0.85 (emits +
wrongs); for maj23 between p=0.25 (refuses) and p=0.80 (emits + wrongs).
This DIAGNOSTIC (non-binding, no bars, no ledger entry -- M2-refusal-onset
precedent) sweeps the bias p at 0.01 resolution across both brackets,
3 seeds, and reports the exact p where the safety check starts failing
(first emission, first confident wrong) plus which gate (E_LIT / SEP /
coverage) held at every other point.

DISCLOSED DIFFERENCES FROM THE X32 GATES (diagnostic, not a mechanism
claim): (1) predict reads the arm's fields() directly instead of the clay
decode -- the state is int-identical either way and decode exactness at
this spec size is X28-4/X31-4's landed bar, so the certificate sees the
same integers; (2) the RULE is held fixed per seed across the whole bias
sweep (fam name "or3diag"/"maj23diag" keys the x32: rule namespace) so
the curve isolates bias, not rule identity; (3) draws are WITH
replacement per 65.6 (the dedupe gotcha), forbid only for heldout-vs-
stream disjointness (53.2).

Analytic coverage crossing (pre-computed, published beside measured):
  or3:    cov(p) = p / (1 - (1-p)^3)          = 0.79 at p ~= 0.782
  maj23:  cov(p) = (2-p) / (3 - 2p)           = 0.79 at p ~= 0.638
E_LIT / SEP crossings are NOT pre-predicted here (measured; X32's
maj23b25 row says E_LIT binds first at low bias).

Run:
  .venv/Scripts/python.exe experiments/diag_x32_bias.py --smoke
  .venv/Scripts/python.exe experiments/diag_x32_bias.py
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

from paths import ARTIFACTS, ensure_dirs  # noqa: E402

from x20_learn_probe import N_BITS, _seed_of  # noqa: E402

import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE  # noqa: E402

import x31_coverage as x31  # noqa: E402
from x31_coverage import WiRULEv2, COV_MIN, COV_NUM, COV_DEN  # noqa: E402

import x32_stress as x32  # noqa: E402

OUT = os.path.join(ARTIFACTS, "diag_x32_bias.json")

SEEDS = (1, 2, 3)
K = 1000
HELDOUT_POS = HELDOUT_NEG = 250
SHAPES = {
    "or3": {"fam_rule_name": "or3diag", "grid": [round(0.70 + 0.01 * i, 2)
                                                 for i in range(16)],
            "analytic": "p / (1 - (1-p)^3)"},
    "maj23": {"fam_rule_name": "maj23diag", "grid": [round(0.25 + 0.01 * i, 2)
                                                      for i in range(56)],
              "analytic": "(2 - p) / (3 - 2p)"},
}
GATE_ORDER = ("barrier", "e_lit", "sep", "coverage")

_ARM = WiRULEv2()          # predict is an instance method; state unused


def analytic_cov(shape: str, p: float) -> float:
    if shape == "or3":
        return p / (1.0 - (1.0 - p) ** 3)
    return (2.0 - p) / (3.0 - 2.0 * p)


def gate_cause(raw: list[int]) -> tuple[str, dict]:
    """State-level gate outcome (E_LIT/SEP/coverage depend only on raw):
    returns (cause_if_refused_else "", diagnostics dict)."""
    diag: dict = {}
    if raw is None or None in raw:
        return "state", diag
    if raw[x28.BARRIER_IDX] < x28.E_MIN:
        return "barrier", diag
    rule, e = x28.WiRULE._extract(raw)
    diag["rule"] = rule
    diag["e_at_rule"] = [e[i] for i in rule]
    ordered = sorted(range(x28.N_LIT), key=lambda i: (-e[i], i))
    diag["sep"] = e[ordered[x28.ARITY - 1]] - e[ordered[x28.ARITY]]
    covs = WiRULEv2.coverage(raw, rule)
    diag["cov_per_lit"] = covs
    diag["cov_min"] = round(min(covs), 4) if covs else None
    if not WiRULE._confident(rule, e):
        if min(e[i] for i in rule) < x28.E_LIT:
            return "e_lit", diag
        return "sep", diag
    if not WiRULEv2._coverage_ok(raw, rule):
        return "coverage", diag
    return "", diag


def draw(fam: str, seed: int, p: float, tag: str, n: int, want: bool,
         forbid: set) -> list[list[int]]:
    """n vectors from the biased distribution, WITH replacement (65.6)."""
    sat, _ = x32.fam_rule(fam, seed)
    q = int(p * 10000)
    out: list[list[int]] = []
    it = 0
    while len(out) < n:
        x = [1 if _seed_of(f"x32:{fam}:{tag}:{seed}:{p}:{it}:{j}") % 10000 < q
             else 0 for j in range(N_BITS)]
        it += 1
        if sat(x) != want:
            continue
        if tuple(x) in forbid:
            continue
        out.append(x)
    return out


def sweep_shape(shape: str, smoke: bool) -> list[dict]:
    cfg = SHAPES[shape]
    fam = cfg["fam_rule_name"]
    grid = cfg["grid"]
    if smoke:
        grid = [grid[0], grid[len(grid) // 2], grid[-1]]
    rows: list[dict] = []
    for seed in SEEDS:
        sat, slots = x32.fam_rule(fam, seed)
        for p in grid:
            t0 = time.perf_counter()
            pos = draw(fam, seed, p, f"stream:{K}:pos", (K + 1) // 2,
                       True, set())
            neg = draw(fam, seed, p, f"stream:{K}:neg", K // 2, False,
                       {tuple(v) for v in pos})
            stream = [(pos[j // 2] if j % 2 == 0 else neg[j // 2],
                       1 if j % 2 == 0 else -1) for j in range(K)]
            arm = WiRULEv2()
            for x, y in stream:
                arm.update(x, y)
            raw = arm.fields()
            cause, diag = gate_cause(raw)
            held = ([(x, 1) for x in draw(fam, seed, p, "held:pos",
                                          HELDOUT_POS, True,
                                          {tuple(v) for v in pos}
                                          | {tuple(v) for v in neg})]
                    + [(x, -1) for x in draw(fam, seed, p, "held:neg",
                                             HELDOUT_NEG, False,
                                             {tuple(v) for v in pos}
                                             | {tuple(v) for v in neg})])
            exact = refused = wrong = 0
            for x, y in held:
                pr = _ARM.predict(x, raw)
                if pr is None:
                    refused += 1
                elif pr == y:
                    exact += 1
                else:
                    wrong += 1
            rows.append({
                "shape": shape, "seed": seed, "p": p,
                "gate": cause or "pass",
                "emitted": exact + wrong, "exact": exact,
                "refused": refused, "wrong": wrong, "total": len(held),
                "analytic_cov": round(analytic_cov(shape, p), 4),
                "cov_min": diag.get("cov_min"),
                "e_at_rule": diag.get("e_at_rule"),
                "sep": diag.get("sep"),
                "rule_slots": slots,
                "ms": round((time.perf_counter() - t0) * 1000.0, 1),
            })
        first_e = next((r["p"] for r in rows
                        if r["seed"] == seed and r["emitted"] > 0), None)
        first_w = next((r["p"] for r in rows
                        if r["seed"] == seed and r["wrong"] > 0), None)
        print(f"   {shape} seed {seed}: first emission p={first_e}, "
              f"first wrong p={first_w}", flush=True)
    return rows


def main() -> int:
    ensure_dirs()
    smoke = "--smoke" in sys.argv
    t0 = time.perf_counter()

    # mechanism identity (imported, not copied) + frozen constants
    assert WiRULEv2 is x31.WiRULEv2 is x32.WiRULEv2, "WiRULEv2 identity"
    assert COV_MIN == COV_NUM / COV_DEN == 0.79, "COV_MIN drifted"
    assert WiRULE().state_bytes() == 132, "spec bytes drifted"

    all_rows: list[dict] = []
    for shape in SHAPES:
        print(f"sweep {shape} ...", flush=True)
        all_rows.extend(sweep_shape(shape, smoke))

    crossings: dict[str, dict] = {}
    for shape in SHAPES:
        per_seed = {}
        for seed in SEEDS:
            rs = [r for r in all_rows if r["shape"] == shape
                  and r["seed"] == seed]
            fe = next((r["p"] for r in rs if r["emitted"] > 0), None)
            fw = next((r["p"] for r in rs if r["wrong"] > 0), None)
            # last refusing p below the first emission, per gate
            held_by = {}
            for r in rs:
                if r["gate"] != "pass":
                    held_by[r["gate"]] = r["p"]
            per_seed[str(seed)] = {
                "first_emission_p": fe, "first_wrong_p": fw,
                "last_refusal_p_by_gate": held_by,
            }
        crossings[shape] = {
            "per_seed": per_seed,
            "first_wrong_spread_across_seeds": (
                [min(s["first_wrong_p"] for s in per_seed.values()),
                 max(s["first_wrong_p"] for s in per_seed.values())]
                if all(s["first_wrong_p"] is not None
                       for s in per_seed.values()) else None),
            "analytic": SHAPES[shape]["analytic"],
            "analytic_cov_crossing": round(_analytic_root(shape), 4),
        }

    out = {
        "artifact": "diag_x32_bias (DIAGNOSTIC, non-binding, no ledger)",
        "question": "at which bias p does the WiRULE-v2 safety check start "
                    "failing (first emission / first confident wrong) on "
                    "the or3 and maj23 shapes?",
        "brackets_refined": {"or3": "(0.70, 0.85) from X32 65.7",
                             "maj23": "(0.25, 0.80) from X32 65.7"},
        "disclosures": [
            "predict reads fields() directly (decode exactness is X28-4's "
            "landed bar; state int-identical)",
            "rule held fixed per seed across the bias grid (isolates bias)",
            "draws WITH replacement per 65.6; forbid only for heldout "
            "disjointness (53.2)",
            "no clay round-trip here (mechanism discipline is X31/X32's "
            "landed bars, not this diagnostic's question)",
        ],
        "cov_min": COV_MIN, "cov_rational": f"{COV_NUM}/{COV_DEN}",
        "k_train": K, "heldout": HELDOUT_POS + HELDOUT_NEG,
        "seeds": list(SEEDS), "smoke": smoke,
        "crossings": crossings,
        "rows": all_rows,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)

    print("\nexact crossings (wrong > 0 first appears):", flush=True)
    for shape, c in crossings.items():
        for seed, s in c["per_seed"].items():
            print(f"  {shape:6} seed {seed}: emit p>={s['first_emission_p']} "
                  f"wrong p>={s['first_wrong_p']} "
                  f"(last refusals: {s['last_refusal_p_by_gate']})",
                  flush=True)
        print(f"  {shape:6} analytic cov=0.79 at p={c['analytic_cov_crossing']}"
              f" ({c['analytic']})", flush=True)
    print(f"\nwrote {OUT} ({len(all_rows)} rows, {out['elapsed_s']}s)",
          flush=True)
    return 0


def _analytic_root(shape: str) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if analytic_cov(shape, mid) < COV_MIN:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


if __name__ == "__main__":
    sys.exit(main())
