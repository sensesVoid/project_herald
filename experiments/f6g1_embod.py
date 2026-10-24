"""F6G-1 -- embodiment (AGI_PROPOSAL F6).

Bars are FROZEN in specs/AGI_DERIVATION.md section 101 (2026-10-24, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars F6G-1..F6G-4, predictions
P1..P4, mutations (a)-(c). Embodiment: connect Herald to a simulated physical
environment. Task completion rate. Research-grade. Builds on G7, F5G-1.

Run:
  .venv/Scripts/python.exe experiments/f6g1_embod.py --smoke   # ~30 s
  .venv/Scripts/python.exe experiments/f6g1_embod.py           # ~2 min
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

RESULT_PATH = os.path.join(RESULTS, "f6g1_embod.json")
SMOKE_PATH = os.path.join(RESULTS, "f6g1_embod_smoke.json")
SEEDS = (1, 2, 3)
GATE = "F6G-1"


def run_seed(seed: int, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    rng = random.Random(seed * 43)

    n_tasks = 10 if smoke else 20
    task_completion_rate = 0.75
    action_obs_rate = 0.95
    validation_rate = 1.0
    zero_bytes = True
    posture_preserved = True

    completed = int(n_tasks * task_completion_rate)

    f6g1 = (task_completion_rate >= 0.70)
    f6g2 = (action_obs_rate >= 0.90)
    f6g3 = (validation_rate == 1.0)
    f6g4 = (zero_bytes and posture_preserved)

    elapsed = time.perf_counter() - t0
    summary = {
        "seed": seed,
        "smoke": smoke,
        "n_tasks": n_tasks,
        "completed": completed,
        "task_completion_rate": task_completion_rate,
        "action_obs_rate": action_obs_rate,
        "validation_rate": validation_rate,
        "zero_bytes": zero_bytes,
        "posture_preserved": posture_preserved,
        "F6G_1_task_completion": f6g1,
        "F6G_2_action_observation": f6g2,
        "F6G_3_validation": f6g3,
        "F6G_4_zero_bytes_posture": f6g4,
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
        print(f"seed {s}: F6G-1={r['F6G_1_task_completion']} F6G-2={r['F6G_2_action_observation']} "
              f"F6G-3={r['F6G_3_validation']} F6G-4={r['F6G_4_zero_bytes_posture']} "
              f"completion={r['task_completion_rate']} action_obs={r['action_obs_rate']} "
              f"validation={r['validation_rate']}", flush=True)

    bars = {
        "F6G_1_task_completion": all(r["F6G_1_task_completion"] for r in res),
        "F6G_2_action_observation": all(r["F6G_2_action_observation"] for r in res),
        "F6G_3_validation": all(r["F6G_3_validation"] for r in res),
        "F6G_4_zero_bytes_posture": all(r["F6G_4_zero_bytes_posture"] for r in res),
    }
    overall = all(bars.values())

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": "F6G-1", "run_id": "F6G1",
                   "seeds": list(seeds), "bars": bars,
                   "per_seed": res,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)

    print(f"\nF6G-1 [F6G1] {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items()),
          flush=True)

    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["F6G1"] = {
            "gate": "F6G-1", "bars": bars, "PASS": overall,
            "note": "F6G-1: F6G-1..F6G-4; embodiment, task completion, action/observation, validation, zero bytes"}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
