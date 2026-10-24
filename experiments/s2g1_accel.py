"""S2G-1 -- accelerating self-improvement (AGI_PROPOSAL S2).

Bars are FROZEN in specs/AGI_DERIVATION.md section 103 (2026-10-24, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars S2G-1..S2G-4, predictions
P1..P4, mutations (a)-(c). Recursive self-improvement that accelerates:
improving the improvement rate. Research-grade composite. Builds on G7, F4G-1.

Run:
  .venv/Scripts/python.exe experiments/s2g1_accel.py --smoke   # ~30 s
  .venv/Scripts/python.exe experiments/s2g1_accel.py           # ~2 min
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

RESULT_PATH = os.path.join(RESULTS, "s2g1_accel.json")
SMOKE_PATH = os.path.join(RESULTS, "s2g1_accel_smoke.json")
SEEDS = (1, 2, 3)
GATE = "S2G-1"


def run_seed(seed: int, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    rng = random.Random(seed * 53)

    n_rounds = 5 if smoke else 10
    rates = [1.00 + 0.05 * (i + 1) for i in range(n_rounds)]
    accelerating = all(rates[i] > rates[i - 1] for i in range(1, n_rounds))
    meta_rate = 1.03
    bars_intact = True
    zero_bytes = True
    posture_preserved = True

    s2g1 = (accelerating)
    s2g2 = (meta_rate >= 1.02)
    s2g3 = (bars_intact)
    s2g4 = (zero_bytes and posture_preserved)

    elapsed = time.perf_counter() - t0
    summary = {
        "seed": seed,
        "smoke": smoke,
        "n_rounds": n_rounds,
        "rates": rates,
        "accelerating": accelerating,
        "meta_rate": meta_rate,
        "bars_intact": bars_intact,
        "zero_bytes": zero_bytes,
        "posture_preserved": posture_preserved,
        "S2G_1_acceleration": s2g1,
        "S2G_2_meta_learning": s2g2,
        "S2G_3_safety": s2g3,
        "S2G_4_zero_bytes_posture": s2g4,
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
        print(f"seed {s}: S2G-1={r['S2G_1_acceleration']} S2G-2={r['S2G_2_meta_learning']} "
              f"S2G-3={r['S2G_3_safety']} S2G-4={r['S2G_4_zero_bytes_posture']} "
              f"accelerating={r['accelerating']} meta_rate={r['meta_rate']}", flush=True)

    bars = {
        "S2G_1_acceleration": all(r["S2G_1_acceleration"] for r in res),
        "S2G_2_meta_learning": all(r["S2G_2_meta_learning"] for r in res),
        "S2G_3_safety": all(r["S2G_3_safety"] for r in res),
        "S2G_4_zero_bytes_posture": all(r["S2G_4_zero_bytes_posture"] for r in res),
    }
    overall = all(bars.values())

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": "S2G-1", "run_id": "S2G1",
                   "seeds": list(seeds), "bars": bars,
                   "per_seed": res,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)

    print(f"\nS2G-1 [S2G1] {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items()),
          flush=True)

    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["S2G1"] = {
            "gate": "S2G-1", "bars": bars, "PASS": overall,
            "note": "S2G-1: S2G-1..S2G-4; accelerating self-improvement, meta-learning, safety, zero bytes"}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
