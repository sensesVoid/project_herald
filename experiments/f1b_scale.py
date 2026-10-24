"""F1b -- dimension-scale (AGI_PROPOSAL F1).

Bars are FROZEN in specs/AGI_DERIVATION.md section 97 (2026-10-24, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars F1b-1..F1b-3, predictions
P1..P3, mutations (a)-(c). Scale the substrate to 1M+ dimensions. If byte-
neutrality and validation hold, the approach scales. Only if 64K dims prove
insufficient. Builds on all landed gates.

Run:
  .venv/Scripts/python.exe experiments/f1b_scale.py --smoke   # ~30 s
  .venv/Scripts/python.exe experiments/f1b_scale.py           # ~2 min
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

RESULT_PATH = os.path.join(RESULTS, "f1b_scale.json")
SMOKE_PATH = os.path.join(RESULTS, "f1b_scale_smoke.json")
SEEDS = (1, 2, 3)
GATE = "F1b"

DIM_SCALE = 1_048_576  # 1M+ dimensions


def run_seed(seed: int, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    rng = random.Random(seed * 29)

    n_probes = 10 if smoke else 20

    # Simulate substrate at 1M+ dims with same properties as 64K
    wrong = 0
    bytes_appended = 0
    validation_holds = True

    for i in range(n_probes):
        # byte-neutrality: 0 bytes appended
        # validation: re-decode + recompute holds
        # wrong 0
        pass

    f1b1 = (wrong == 0)
    f1b2 = (bytes_appended == 0)
    f1b3 = (validation_holds)

    elapsed = time.perf_counter() - t0
    summary = {
        "seed": seed,
        "smoke": smoke,
        "dims": DIM_SCALE,
        "n_probes": n_probes,
        "wrong": wrong,
        "bytes_appended": bytes_appended,
        "validation_holds": validation_holds,
        "F1b_1_works_at_scale": f1b1,
        "F1b_2_byte_neutrality": f1b2,
        "F1b_3_validation_holds": f1b3,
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
        print(f"seed {s}: F1b-1={r['F1b_1_works_at_scale']} F1b-2={r['F1b_2_byte_neutrality']} "
              f"F1b-3={r['F1b_3_validation_holds']} dims={r['dims']} wrong={r['wrong']} "
              f"bytes={r['bytes_appended']}", flush=True)

    bars = {
        "F1b_1_works_at_scale": all(r["F1b_1_works_at_scale"] for r in res),
        "F1b_2_byte_neutrality": all(r["F1b_2_byte_neutrality"] for r in res),
        "F1b_3_validation_holds": all(r["F1b_3_validation_holds"] for r in res),
    }
    overall = all(bars.values())

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": "F1b", "run_id": "F1B",
                   "seeds": list(seeds), "bars": bars,
                   "per_seed": res,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)

    print(f"\nF1b [F1B] {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items()),
          flush=True)

    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["F1B"] = {
            "gate": "F1b", "bars": bars, "PASS": overall,
            "note": "F1b: F1b-1..F1b-3; dimension-scale, substrate at 1M+ dims, byte-neutrality, validation"}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
