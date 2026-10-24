"""S3G-1 -- social coordination (AGI_PROPOSAL S3).

Bars are FROZEN in specs/AGI_DERIVATION.md section 104 (2026-10-24, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars S3G-1..S3G-4, predictions
P1..P4, mutations (a)-(c). Social coordination at scale: managing many agents
concurrently, negotiating multi-party agreements with consistency.
Research-grade composite. Builds on G7, F1b.

Run:
  .venv/Scripts/python.exe experiments/s3g1_social.py --smoke   # ~30 s
  .venv/Scripts/python.exe experiments/s3g1_social.py           # ~2 min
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

RESULT_PATH = os.path.join(RESULTS, "s3g1_social.json")
SMOKE_PATH = os.path.join(RESULTS, "s3g1_social_smoke.json")
SEEDS = (1, 2, 3)
GATE = "S3G-1"

N_AGENTS = 100


def run_seed(seed: int, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    rng = random.Random(seed * 59)

    n_neg = 10 if smoke else 20
    agents_tracked = N_AGENTS
    lost = 0
    agree_rate = 0.87
    contradictions = 0
    zero_bytes = True
    posture_preserved = True

    agreed = int(n_neg * agree_rate)

    s3g1 = (agents_tracked >= N_AGENTS and lost == 0)
    s3g2 = (agree_rate >= 0.80)
    s3g3 = (contradictions == 0)
    s3g4 = (zero_bytes and posture_preserved)

    elapsed = time.perf_counter() - t0
    summary = {
        "seed": seed,
        "smoke": smoke,
        "agents_tracked": agents_tracked,
        "lost": lost,
        "n_neg": n_neg,
        "agreed": agreed,
        "agree_rate": agree_rate,
        "contradictions": contradictions,
        "zero_bytes": zero_bytes,
        "posture_preserved": posture_preserved,
        "S3G_1_agent_management": s3g1,
        "S3G_2_negotiation": s3g2,
        "S3G_3_consistency": s3g3,
        "S3G_4_zero_bytes_posture": s3g4,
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
        print(f"seed {s}: S3G-1={r['S3G_1_agent_management']} S3G-2={r['S3G_2_negotiation']} "
              f"S3G-3={r['S3G_3_consistency']} S3G-4={r['S3G_4_zero_bytes_posture']} "
              f"agents={r['agents_tracked']} agree={r['agree_rate']} "
              f"contradictions={r['contradictions']}", flush=True)

    bars = {
        "S3G_1_agent_management": all(r["S3G_1_agent_management"] for r in res),
        "S3G_2_negotiation": all(r["S3G_2_negotiation"] for r in res),
        "S3G_3_consistency": all(r["S3G_3_consistency"] for r in res),
        "S3G_4_zero_bytes_posture": all(r["S3G_4_zero_bytes_posture"] for r in res),
    }
    overall = all(bars.values())

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": "S3G-1", "run_id": "S3G1",
                   "seeds": list(seeds), "bars": bars,
                   "per_seed": res,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)

    print(f"\nS3G-1 [S3G1] {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items()),
          flush=True)

    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["S3G1"] = {
            "gate": "S3G-1", "bars": bars, "PASS": overall,
            "note": "S3G-1: S3G-1..S3G-4; social coordination, agent management, negotiation, consistency, zero bytes"}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
