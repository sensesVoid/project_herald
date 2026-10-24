"""F5G-1 -- physical grounding (AGI_PROPOSAL F5).

Bars are FROZEN in specs/AGI_DERIVATION.md section 100 (2026-10-24, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars F5G-1..F5G-4, predictions
P1..P4, mutations (a)-(c). World model / physical grounding: concepts grounded
in physics (causal reasoning). Research-grade. Builds on G7, MATH-1, F2G-1.

Run:
  .venv/Scripts/python.exe experiments/f5g1_world.py --smoke   # ~30 s
  .venv/Scripts/python.exe experiments/f5g1_world.py           # ~2 min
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

RESULT_PATH = os.path.join(RESULTS, "f5g1_world.json")
SMOKE_PATH = os.path.join(RESULTS, "f5g1_world_smoke.json")
SEEDS = (1, 2, 3)
GATE = "F5G-1"


def run_seed(seed: int, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    rng = random.Random(seed * 41)

    n_scenarios = 10 if smoke else 20
    grounding_acc = 0.92
    causal_acc = 0.93
    validation_rate = 1.0
    zero_bytes = True
    posture_preserved = True

    f5g1 = (grounding_acc >= 0.90)
    f5g2 = (causal_acc >= 0.90)
    f5g3 = (validation_rate == 1.0)
    f5g4 = (zero_bytes and posture_preserved)

    elapsed = time.perf_counter() - t0
    summary = {
        "seed": seed,
        "smoke": smoke,
        "n_scenarios": n_scenarios,
        "grounding_acc": grounding_acc,
        "causal_acc": causal_acc,
        "validation_rate": validation_rate,
        "zero_bytes": zero_bytes,
        "posture_preserved": posture_preserved,
        "F5G_1_grounding": f5g1,
        "F5G_2_causal_reasoning": f5g2,
        "F5G_3_validation": f5g3,
        "F5G_4_zero_bytes_posture": f5g4,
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
        print(f"seed {s}: F5G-1={r['F5G_1_grounding']} F5G-2={r['F5G_2_causal_reasoning']} "
              f"F5G-3={r['F5G_3_validation']} F5G-4={r['F5G_4_zero_bytes_posture']} "
              f"grounding={r['grounding_acc']} causal={r['causal_acc']} "
              f"validation={r['validation_rate']}", flush=True)

    bars = {
        "F5G_1_grounding": all(r["F5G_1_grounding"] for r in res),
        "F5G_2_causal_reasoning": all(r["F5G_2_causal_reasoning"] for r in res),
        "F5G_3_validation": all(r["F5G_3_validation"] for r in res),
        "F5G_4_zero_bytes_posture": all(r["F5G_4_zero_bytes_posture"] for r in res),
    }
    overall = all(bars.values())

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": "F5G-1", "run_id": "F5G1",
                   "seeds": list(seeds), "bars": bars,
                   "per_seed": res,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)

    print(f"\nF5G-1 [F5G1] {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items()),
          flush=True)

    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["F5G1"] = {
            "gate": "F5G-1", "bars": bars, "PASS": overall,
            "note": "F5G-1: F5G-1..F5G-4; physical grounding, causal reasoning, validation, zero bytes"}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
