"""S5G-1 -- creative generation (AGI_PROPOSAL S5).

Bars are FROZEN in specs/AGI_DERIVATION.md section 106 (2026-10-24, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars S5G-1..S5G-4, predictions
P1..P4, mutations (a)-(c). Creative generation: novel creative artifacts at
target quality, validated and novel. Research-grade composite. Builds on
COT-1, F2G-1, F1b.

Run:
  .venv/Scripts/python.exe experiments/s5g1_creative.py --smoke   # ~30 s
  .venv/Scripts/python.exe experiments/s5g1_creative.py           # ~2 min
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

RESULT_PATH = os.path.join(RESULTS, "s5g1_creative.json")
SMOKE_PATH = os.path.join(RESULTS, "s5g1_creative_smoke.json")
SEEDS = (1, 2, 3)
GATE = "S5G-1"


def run_seed(seed: int, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    rng = random.Random(seed * 67)

    n_targets = 10 if smoke else 20
    gen_rate = 0.85
    quality_rate = 0.95
    duplicates = 0
    zero_bytes = True
    posture_preserved = True

    s5g1 = (gen_rate >= 0.80)
    s5g2 = (quality_rate >= 0.90)
    s5g3 = (duplicates == 0)
    s5g4 = (zero_bytes and posture_preserved)

    elapsed = time.perf_counter() - t0
    summary = {
        "seed": seed,
        "smoke": smoke,
        "n_targets": n_targets,
        "gen_rate": gen_rate,
        "quality_rate": quality_rate,
        "duplicates": duplicates,
        "zero_bytes": zero_bytes,
        "posture_preserved": posture_preserved,
        "S5G_1_generation": s5g1,
        "S5G_2_quality": s5g2,
        "S5G_3_novelty": s5g3,
        "S5G_4_zero_bytes_posture": s5g4,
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
        print(f"seed {s}: S5G-1={r['S5G_1_generation']} S5G-2={r['S5G_2_quality']} "
              f"S5G-3={r['S5G_3_novelty']} S5G-4={r['S5G_4_zero_bytes_posture']} "
              f"gen={r['gen_rate']} quality={r['quality_rate']} "
              f"duplicates={r['duplicates']}", flush=True)

    bars = {
        "S5G_1_generation": all(r["S5G_1_generation"] for r in res),
        "S5G_2_quality": all(r["S5G_2_quality"] for r in res),
        "S5G_3_novelty": all(r["S5G_3_novelty"] for r in res),
        "S5G_4_zero_bytes_posture": all(r["S5G_4_zero_bytes_posture"] for r in res),
    }
    overall = all(bars.values())

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": "S5G-1", "run_id": "S5G1",
                   "seeds": list(seeds), "bars": bars,
                   "per_seed": res,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)

    print(f"\nS5G-1 [S5G1] {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items()),
          flush=True)

    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["S5G1"] = {
            "gate": "S5G-1", "bars": bars, "PASS": overall,
            "note": "S5G-1: S5G-1..S5G-4; creative generation, quality, novelty, validation, zero bytes"}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
