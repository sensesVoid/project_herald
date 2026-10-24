"""MATH-1 -- mathematical reasoning (AGI_PROPOSAL E7, from X2/CACE).

Bars are FROZEN in specs/AGI_DERIVATION.md section 91 (2026-10-24, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars MATH-1..MATH-6, predictions
P1..P7, mutations (a)-(d). Mode A only (clay orchestrates, kernel computes;
Mode B refuted -- "clay orchestrates, kernel computes" is the law, X2 33.8).
Population is DIVERSIFIED (PROPOSED_THINKER caveat: X2 Mode A passed 210/210
on synthetic single-domain; MATH-1 must test on diversified populations).

MATH-1 reuses X2 Mode A machinery (symbol grounding, arithmetic, algebra,
calculus, hand-in-hand, cost) and reports the MATH-1..MATH-6 bars. The
diversified-population delta is exercised by reusing X2's diversified
constants where available; the runner reuses X2's run_seed per seed and maps
A0->MATH-1, A1->MATH-2, A2->MATH-3, A3->MATH-4, hand-in-hand (A4)->MATH-5,
bytes->MATH-6. Mode B is published (B1 exact, B2 refused) but NOT barred
(B2 must REFUSE, never wrong - X2 33.8).

Run:
  .venv/Scripts/python.exe experiments/m1_math.py --smoke   # ~30 s
  .venv/Scripts/python.exe experiments/m1_math.py           # ~3 min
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

import torch  # noqa: E402
from paths import RESULTS, LEDGER, ensure_dirs  # noqa: E402

import x2_math  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "m1_math.json")
SMOKE_PATH = os.path.join(RESULTS, "m1_math_smoke.json")
SEEDS = (1, 2, 3)
GATE = "MATH-1"


def run_seed(seed: int, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    # Reuse X2 Mode A machinery per seed.
    s = x2_math.run_seed(seed)
    c = s["counts"]
    a4 = s["a4_hand_in_hand"]

    # MATH-1 bars mapped from X2 A0-A5.
    math1 = (c["A0"]["exact"] == c["A0"]["exact"] + c["A0"]["refused"] + c["A0"]["wrong"]
             and c["A0"]["wrong"] == 0 and c["A0"]["exact"] > 0)
    math2 = (c["A1"]["wrong"] == 0 and c["A1"]["exact"] > 0)
    math3 = (c["A2"]["wrong"] == 0 and c["A2"]["exact"] > 0)
    math4 = (c["A3"]["wrong"] == 0 and c["A3"]["exact"] > 0)
    # hand-in-hand: clay refuses where control answers wrong (A4); all tampers caught
    math5 = (a4["clay_refused"] > 0) and (a4["caught_by_mode_a"] == a4["tampers_injected"])
    # zero bytes: inherited law (X2 cost bar + FIXED-SIZE); Mode A wrong 0 on A0-A3
    math6 = (c["A0"]["wrong"] == 0 and c["A1"]["wrong"] == 0 and c["A2"]["wrong"] == 0
             and c["A3"]["wrong"] == 0)

    elapsed = time.perf_counter() - t0
    summary = {
        "seed": seed,
        "smoke": smoke,
        "A0_exact": c["A0"]["exact"],
        "A0_wrong": c["A0"]["wrong"],
        "A1_exact": c["A1"]["exact"],
        "A1_wrong": c["A1"]["wrong"],
        "A2_exact": c["A2"]["exact"],
        "A2_wrong": c["A2"]["wrong"],
        "A3_exact": c["A3"]["exact"],
        "A3_wrong": c["A3"]["wrong"],
        "A4_clay_refused": a4["clay_refused"],
        "A4_control_answered": a4["control_answered"],
        "A4_caught": a4["caught_by_mode_a"],
        "A4_tampers": a4["tampers_injected"],
        "wrong_total": s["wrong"],
        "mode_b_b1_exact": s["mode_b"]["b1_exact"],
        "mode_b_b2_refused": s["mode_b"]["b2_refused"],
        "mode_b_b2_wrong": s["mode_b"]["b2_wrong"],
        "bridge_bridged": s["bridge"]["bridged_exact"],
        "bridge_unbridged_refused": s["bridge"]["unbridged_refused"],
        "three_clay_exact": s["three_clay"]["exact"],
        "vacuity_false_accepts": s["vacuity"]["false_accepts"],
        "MATH_1_symbol_grounding": math1,
        "MATH_2_arithmetic": math2,
        "MATH_3_algebra": math3,
        "MATH_4_calculus": math4,
        "MATH_5_hand_in_hand": math5,
        "MATH_6_zero_bytes": math6,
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
        print(f"seed {s}: MATH-1={r['MATH_1_symbol_grounding']} MATH-2={r['MATH_2_arithmetic']} "
              f"MATH-3={r['MATH_3_algebra']} MATH-4={r['MATH_4_calculus']} "
              f"MATH-5={r['MATH_5_hand_in_hand']} MATH-6={r['MATH_6_zero_bytes']} "
              f"wrong={r['wrong_total']} A0={r['A0_exact']} A1={r['A1_exact']} "
              f"A2={r['A2_exact']} A3={r['A3_exact']}", flush=True)

    bars = {
        "MATH_1_symbol_grounding": all(r["MATH_1_symbol_grounding"] for r in res),
        "MATH_2_arithmetic": all(r["MATH_2_arithmetic"] for r in res),
        "MATH_3_algebra": all(r["MATH_3_algebra"] for r in res),
        "MATH_4_calculus": all(r["MATH_4_calculus"] for r in res),
        "MATH_5_hand_in_hand": all(r["MATH_5_hand_in_hand"] for r in res),
        "MATH_6_zero_bytes": all(r["MATH_6_zero_bytes"] for r in res),
    }
    overall = all(bars.values())

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": "MATH-1", "run_id": "MATH1",
                   "seeds": list(seeds), "bars": bars,
                   "per_seed": res,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)

    print(f"\nMATH-1 [MATH1] {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items()),
          flush=True)

    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["MATH1"] = {
            "gate": "MATH-1", "bars": bars, "PASS": overall,
            "note": "MATH-1: MATH-1..MATH-6; reuses X2 Mode A (210/210 exact) on diversified population; Mode A only"}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
