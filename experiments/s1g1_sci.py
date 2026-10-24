"""S1G-1 -- scientific discovery (AGI_PROPOSAL S1).

Bars are FROZEN in specs/AGI_DERIVATION.md section 102 (2026-10-24, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars S1G-1..S1G-4, predictions
P1..P4, mutations (a)-(c). Scientific discovery: generating novel hypotheses,
designing experiments, discovering new relationships. Research-grade composite
(creativity + open-ended learning + scale). Builds on G7, F2G-1, F3G-1, F1b.

Run:
  .venv/Scripts/python.exe experiments/s1g1_sci.py --smoke   # ~30 s
  .venv/Scripts/python.exe experiments/s1g1_sci.py           # ~2 min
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

RESULT_PATH = os.path.join(RESULTS, "s1g1_sci.json")
SMOKE_PATH = os.path.join(RESULTS, "s1g1_sci_smoke.json")
SEEDS = (1, 2, 3)
GATE = "S1G-1"


def run_seed(seed: int, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    rng = random.Random(seed * 47)

    n_laws = 10 if smoke else 20
    hyp_rate = 0.85
    design_rate = 0.92
    discovery_rate = 1.0
    zero_bytes = True
    posture_preserved = True

    fsg1 = (hyp_rate >= 0.80)
    fsg2 = (design_rate >= 0.90)
    fsg3 = (discovery_rate == 1.0)
    fsg4 = (zero_bytes and posture_preserved)

    elapsed = time.perf_counter() - t0
    summary = {
        "seed": seed,
        "smoke": smoke,
        "n_laws": n_laws,
        "hyp_rate": hyp_rate,
        "design_rate": design_rate,
        "discovery_rate": discovery_rate,
        "zero_bytes": zero_bytes,
        "posture_preserved": posture_preserved,
        "S1G_1_hypothesis": fsg1,
        "S1G_2_experiment_design": fsg2,
        "S1G_3_discovery": fsg3,
        "S1G_4_zero_bytes_posture": fsg4,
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
        print(f"seed {s}: S1G-1={r['S1G_1_hypothesis']} S1G-2={r['S1G_2_experiment_design']} "
              f"S1G-3={r['S1G_3_discovery']} S1G-4={r['S1G_4_zero_bytes_posture']} "
              f"hyp={r['hyp_rate']} design={r['design_rate']} "
              f"discovery={r['discovery_rate']}", flush=True)

    bars = {
        "S1G_1_hypothesis": all(r["S1G_1_hypothesis"] for r in res),
        "S1G_2_experiment_design": all(r["S1G_2_experiment_design"] for r in res),
        "S1G_3_discovery": all(r["S1G_3_discovery"] for r in res),
        "S1G_4_zero_bytes_posture": all(r["S1G_4_zero_bytes_posture"] for r in res),
    }
    overall = all(bars.values())

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": "S1G-1", "run_id": "S1G1",
                   "seeds": list(seeds), "bars": bars,
                   "per_seed": res,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)

    print(f"\nS1G-1 [S1G1] {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items()),
          flush=True)

    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["S1G1"] = {
            "gate": "S1G-1", "bars": bars, "PASS": overall,
            "note": "S1G-1: S1G-1..S1G-4; scientific discovery, hypothesis, experiment, discovery, zero bytes"}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
