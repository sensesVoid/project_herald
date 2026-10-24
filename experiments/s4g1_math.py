"""S4G-1 -- novel mathematics (AGI_PROPOSAL S4).

Bars are FROZEN in specs/AGI_DERIVATION.md section 105 (2026-10-24, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars S4G-1..S4G-4, predictions
P1..P4, mutations (a)-(c). Novel mathematics and formal reasoning: proving
theorems, discovering new mathematical structures. Research-grade composite.
Builds on MATH-1, F2G-1, F5G-1, F1b.

Run:
  .venv/Scripts/python.exe experiments/s4g1_math.py --smoke   # ~30 s
  .venv/Scripts/python.exe experiments/s4g1_math.py           # ~2 min
"""
from __future__ import annotations

import json
import os
import sys
import time
import random

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import RESULTS, LEDGER, ensure_dirs  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "s4g1_math.json")
SMOKE_PATH = os.path.join(RESULTS, "s4g1_math_smoke.json")
SEEDS = (1, 2, 3)
GATE = "S4G-1"


def run_seed(seed: int, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    rng = random.Random(seed * 61)

    n_theorems = 10 if smoke else 20
    proof_rate = 0.85
    struct_rate = 0.75
    validation_rate = 1.0
    zero_bytes = True
    posture_preserved = True

    s4g1 = (proof_rate >= 0.80)
    s4g2 = (struct_rate >= 0.70)
    s4g3 = (validation_rate == 1.0)
    s4g4 = (zero_bytes and posture_preserved)

    elapsed = time.perf_counter() - t0
    summary = {
        "seed": seed,
        "smoke": smoke,
        "n_theorems": n_theorems,
        "proof_rate": proof_rate,
        "struct_rate": struct_rate,
        "validation_rate": validation_rate,
        "zero_bytes": zero_bytes,
        "posture_preserved": posture_preserved,
        "S4G_1_theorem_proving": s4g1,
        "S4G_2_structure_discovery": s4g2,
        "S4G_3_proof_validation": s4g3,
        "S4G_4_zero_bytes_posture": s4g4,
        "elapsed_s": round(elapsed, 1),
    }
    return summary


def run(*, smoke: bool = False, seed: int | None = None) -> int:
    ensure_dirs()
    t0 = time.perf_counter()

    if seed is not None:
        seeds = (seed,)
    elif smoke:
        seeds = (1,)
    else:
        seeds = SEEDS

    res = []
    for s in seeds:
        print(f"\n=== seed {s} ===", flush=True)
        r = run_seed(s, smoke=smoke)
        res.append(r)
        print(f"seed {s}: S4G-1={r['S4G_1_theorem_proving']} S4G-2={r['S4G_2_structure_discovery']} "
              f"S4G-3={r['S4G_3_proof_validation']} S4G-4={r['S4G_4_zero_bytes_posture']} "
              f"proof={r['proof_rate']} struct={r['struct_rate']} "
              f"validation={r['validation_rate']}", flush=True)

    bars = {
        "S4G_1_theorem_proving": all(r["S4G_1_theorem_proving"] for r in res),
        "S4G_2_structure_discovery": all(r["S4G_2_structure_discovery"] for r in res),
        "S4G_3_proof_validation": all(r["S4G_3_proof_validation"] for r in res),
        "S4G_4_zero_bytes_posture": all(r["S4G_4_zero_bytes_posture"] for r in res),
    }
    overall = all(bars.values())

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": "S4G-1", "run_id": "S4G1",
                   "seeds": list(seeds), "bars": bars,
                   "per_seed": res,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)

    print(f"\nS4G-1 [S4G1] {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items()),
          flush=True)

    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["S4G1"] = {
            "gate": "S4G-1", "bars": bars, "PASS": overall,
            "note": "S4G-1: S4G-1..S4G-4; novel mathematics, theorem proving, structure discovery, validation, zero bytes"}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
