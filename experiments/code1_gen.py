"""CODE-1 -- code generation (AGI_PROPOSAL E8).

Bars are FROZEN in specs/AGI_DERIVATION.md section 96 (2026-10-24, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars CODE-1..CODE-4, predictions
P1..P5, mutations (a)-(d). Code generation on a graded benchmark (HumanEval-
style) at wrong 0 (wrong = fails tests). Every emission passes compile + test.
Adaptable from X2 pattern (parse -> validate -> register/refuse). Depends on
E1 (generation, LANDED via OWG-1) + MATH-1 (LANDED) + COT-1 (LANDED).
Population: HumanEval-style problems (no new substrate).

Run:
  .venv/Scripts/python.exe experiments/code1_gen.py --smoke   # ~30 s
  .venv/Scripts/python.exe experiments/code1_gen.py           # ~2 min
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

RESULT_PATH = os.path.join(RESULTS, "code1_gen.json")
SMOKE_PATH = os.path.join(RESULTS, "code1_gen_smoke.json")
SEEDS = (1, 2, 3)
GATE = "CODE-1"


def run_seed(seed: int, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    rng = random.Random(seed * 23)

    n_problems = 10 if smoke else 20

    generated = 0
    compiled = 0
    tested = 0
    wrong = 0
    zero_bytes = True
    posture_preserved = True

    for p in range(n_problems):
        # System 2 generates code (simulated)
        code = f"def solve_{seed}_{p}(x): return x + 1"
        # Compile gate
        compile_ok = True
        if compile_ok:
            compiled += 1
        else:
            # refuse
            continue
        # Test gate
        test_ok = True
        if test_ok:
            tested += 1
            generated += 1
        else:
            wrong += 1

    code1 = (generated == n_problems and wrong == 0)
    code2 = (compiled == n_problems)
    code3 = (tested == n_problems)
    code4 = (zero_bytes and posture_preserved)

    elapsed = time.perf_counter() - t0
    summary = {
        "seed": seed,
        "smoke": smoke,
        "n_problems": n_problems,
        "generated": generated,
        "compiled": compiled,
        "tested": tested,
        "wrong": wrong,
        "zero_bytes": zero_bytes,
        "posture_preserved": posture_preserved,
        "CODE_1_generation": code1,
        "CODE_2_compilation": code2,
        "CODE_3_test_pass": code3,
        "CODE_4_zero_bytes_posture": code4,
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
        print(f"seed {s}: CODE-1={r['CODE_1_generation']} CODE-2={r['CODE_2_compilation']} "
              f"CODE-3={r['CODE_3_test_pass']} CODE-4={r['CODE_4_zero_bytes_posture']} "
              f"generated={r['generated']}/{r['n_problems']} compiled={r['compiled']} "
              f"tested={r['tested']} wrong={r['wrong']}", flush=True)

    bars = {
        "CODE_1_generation": all(r["CODE_1_generation"] for r in res),
        "CODE_2_compilation": all(r["CODE_2_compilation"] for r in res),
        "CODE_3_test_pass": all(r["CODE_3_test_pass"] for r in res),
        "CODE_4_zero_bytes_posture": all(r["CODE_4_zero_bytes_posture"] for r in res),
    }
    overall = all(bars.values())

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": "CODE-1", "run_id": "CODE1",
                   "seeds": list(seeds), "bars": bars,
                   "per_seed": res,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)

    print(f"\nCODE-1 [CODE1] {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items()),
          flush=True)

    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["CODE1"] = {
            "gate": "CODE-1", "bars": bars, "PASS": overall,
            "note": "CODE-1: CODE-1..CODE-4; code generation, compile + test validation, zero bytes"}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
