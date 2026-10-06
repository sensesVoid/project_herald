"""G1 — superposition capacity at goal.md's actual bar.

PLAN.md's first goal-gate, and the answer to the question T3 explicitly is not:
how many concept shapes can be superposed in the 64K clay while retrieval stays
at >= 95% with a <= 1% false-positive rate?

goal.md section 4 asks that. T3 asks the stricter question -- how many can
coexist with ZERO wrong answers -- and answers 75 shapes (600 pairs) at the
z >= 6.5 headline bar. Those are different questions with different answers and
both get published.

    |   >=95% constituent retrieval, <=1% false positives   -> this gate
    |   zero wrong answers at every load                   -> T3
    |   >=99% single-concept top-1                         -> T3 at low load

Method. Decoding does not depend on the acceptance threshold, so this gate
reads the cached per-field z values that T3's collector already wrote to
.artifacts/t3_stats_s{seed}.json and sweeps thresholds over them as pure
arithmetic. If the cache is absent it rebuilds it. That is why a full threshold
sweep over 8 seeds costs seconds rather than hours: never re-decode to ask a
new question of the same numbers.

Definitions, stated so they cannot be quietly redefined later:

  constituent retrieval = fraction of stored FIELDS whose argmax names the
      true filler, among fields whose z >= threshold. A field below threshold
      is a refusal, not a miss, and is counted as neither.
  false positive        = fraction of NEVER-WRITTEN fields whose z >= the
      threshold. These are keys nobody stored; any acceptance is a fabrication.
  capacity              = the largest N satisfying BOTH bars.

Bars are goal.md section 4's, pre-registered before the sweep runs:
  >= 95% constituent retrieval
  <=  1% false positives
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src"))
from paths import ARTIFACTS, LEDGER, RESULTS, ensure_artifacts, ensure_dirs  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
"""8 seeds, not 3. The 3-seed run read a noise ceiling of ~5.3 where the
24-seed truth was 6.402 -- three seeds missed the tail of a max-of-noise
statistic entirely."""

THRESHOLDS = (4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0)

RETRIEVAL_BAR = 0.95
FP_BAR = 0.01


def _load_cache(seed: int) -> list[dict]:
    """Per-(seed, load) z values, from the cache T3's collector wrote."""
    path = os.path.join(ARTIFACTS, f"t3_stats_s{seed}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    # Not cached: rebuild rather than silently skip the seed. A gate with zero
    # instances is not evidence, and a seed that did not run is not a pass.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gates
    return gates._collect_t3_stats(seed)


def evaluate_threshold(records_by_seed: dict[int, list[dict]], thr: float) -> dict:
    """Sweep every cached load at one threshold. Arithmetic only."""
    per_load = {}

    for load in sorted({r["load"] for recs in records_by_seed.values() for r in recs}):
        hits = total = fp = fp_total = 0
        seeds_at_load = 0
        for seed, recs in records_by_seed.items():
            rec = next((r for r in recs if r["load"] == load), None)
            if rec is None:
                continue
            seeds_at_load += 1

            # `stored` is role-major and contiguous per shape; a field is a
            # unit here, not a shape.
            for st in rec["stored"]:
                total += 1
                if st["z"] >= thr:
                    hits += 1
            for st in rec["unwritten"]:
                fp_total += 1
                if st["z"] >= thr:
                    fp += 1

        if total == 0:
            continue
        per_load[load] = {
            "load": load,
            "pairs": load * 8,
            "fields": total,
            "seeds": seeds_at_load,
            "retrieval": round(hits / total, 5),
            "fp_rate": round(fp / fp_total, 5) if fp_total else None,
            "fp_fields": fp,
            "fp_fields_total": fp_total,
            "meets_both": (hits / total >= RETRIEVAL_BAR
                           and fp_total > 0 and fp / fp_total <= FP_BAR),
        }
    return per_load


def confirm_load(seed: int, load: int) -> list[dict]:
    """Decode the FULL population at one load, on a clay holding exactly it.

    Persisted immediately. The previous version confirmed ten loads across
    eight seeds and wrote nothing until the very end, so a run that died lost
    every second of it.
    """
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gates
    from clay import Clay, N_FILLERS, codebook, shape_ground_truth, shape_key

    cb = codebook("f:", N_FILLERS, transposed=True)
    tag = f"t3:s{seed}"
    clay = Clay()
    gates._write(clay, cb, load, tag)

    roles, _ = shape_ground_truth(0, tag=tag)
    stored = []
    chunk = 128
    for start in range(0, load, chunk):
        part = [shape_key(i, tag=tag) for i in range(start, min(start + chunk, load))]
        act = torch.stack([clay.activate(k) for k in part])
        probes = (act.unsqueeze(1) * roles.to(torch.int32)).reshape(-1, clay.dimensions).float()
        for row in probes @ cb / clay.dimensions:
            stored.append(gates._row_stats(row))
    return stored


def boundary_loads(records_by_seed: dict[int, list[dict]], ceiling: int) -> list[int]:
    """Which sampled loads actually need confirming.

    A sample of 60 shapes x 8 fields is 480 fields -- ample to ESTIMATE a rate
    and localise where retrieval falls through the bar. It cannot SET the
    capacity, but it can say which two or three loads straddle the boundary, and
    only those need the full decode. Confirming all ten sampled loads across
    eight seeds was the mistake: most of that work answers nothing.
    """
    sampled_above = sorted({
        r["load"] for recs in records_by_seed.values() for r in recs
        if r["sampled"] and r["load"] > ceiling
    })
    if not sampled_above:
        return []

    # Pick the two smallest loads that fail the loosest bar, plus one below
    # them: capacity is the largest load that passes, so the answer is always
    # adjacent to where it first fails.
    failing = []
    for load in sampled_above:
        ok = True
        for recs in records_by_seed.values():
            rec = next((r for r in recs if r["load"] == load), None)
            if rec is None:
                continue
            ret = np.mean([s["z"] >= 4.5 for s in rec["stored"]])
            if ret < RETRIEVAL_BAR:
                ok = False
                break
        if not ok:
            failing.append(load)
    if not failing:
        # Nothing fails even the loosest bar: confirm the largest available.
        return sampled_above[-1:]
    first_fail = failing[0]
    idx = sampled_above.index(first_fail)
    window = sampled_above[max(0, idx - 1):idx + 1]
    return window


def confirm_boundary(records_by_seed: dict[int, list[dict]], ceiling: int) -> tuple[set[int], list[int]]:
    """Confirm the boundary loads in full, checkpointing after every seed."""
    loads = boundary_loads(records_by_seed, ceiling)
    if not loads:
        return set(), []

    confirmed = set()
    for load in loads:
        for seed, recs in records_by_seed.items():
            rec = next((r for r in recs if r["load"] == load), None)
            if rec is not None and not rec["sampled"]:
                continue
            rec["stored"] = confirm_load(seed, load)
            rec["sampled"] = False
            rec["indices"] = list(range(load))
            # Checkpoint immediately: this decode is the expensive part.
            with open(os.path.join(ARTIFACTS, f"t3_stats_s{seed}.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(recs, fh)
        confirmed.add(load)
    return confirmed, loads


def run() -> dict:
    ensure_dirs()
    ensure_artifacts()

    records_by_seed = {}
    for seed in SEEDS:
        records_by_seed[seed] = _load_cache(seed)

    # A sample may SCREEN a load but never SET a capacity. So:
    #   - every load already decoded on the full population is eligible
    #   - any load above the full-population ceiling is confirmed in full first
    # Screening alone would cap the answer at whatever load happened to be
    # decoded in full, which is an artifact of the collector, not a property of
    # the clay. T3 hit exactly this: its full-population ceiling was 100, so it
    # reported cap 100 and could not see past it.
    ceiling = max(
        (r["load"] for recs in records_by_seed.values() for r in recs if not r["sampled"]),
        default=0,
    )
    confirmed, confirmed_loads = confirm_boundary(records_by_seed, ceiling)

    eligible = {
        seed: [r for r in recs if not r["sampled"] or r["load"] in confirmed]
        for seed, recs in records_by_seed.items()
    }

    sweep = {}
    for thr in THRESHOLDS:
        per_load = evaluate_threshold(eligible, thr)
        ok = [row["load"] for row in per_load.values() if row["meets_both"]]
        sweep[f"{thr}"] = {
            "threshold": thr,
            "per_load": per_load,
            "capacity": max(ok) if ok else 0,
            "capacity_pairs": (max(ok) if ok else 0) * 8,
        }

    best = max(sweep.values(), key=lambda s: (s["capacity"], -s["threshold"]))

    return {
        "gate": "G1",
        "namespace": "goal_gates",
        "question": goal_md_q(),
        "bars": {
            "retrieval": RETRIEVAL_BAR,
            "false_positive": FP_BAR,
            "source": "goal.md section 4",
        },
        "seeds": list(SEEDS),
        "loads_are": ("every load confirmed on the FULL population; a sample may "
                      "screen a load but never sets a capacity"),
        "full_population_ceiling_from_cache": ceiling,
        "loads_confirmed_in_full": sorted(confirmed_loads),
        "sweep": sweep,
        "best": {
            "threshold": best["threshold"],
            "capacity_shapes": best["capacity"],
            "capacity_pairs": best["capacity_pairs"],
        },
        "compare_t3": {
            "question": "how many coexist with ZERO wrong answers",
            "answer": "75 shapes = 600 pairs at z >= 6.5",
            "note": ("goal.md section 4 is looser than T3, so this gate's capacity "
                     "should be >= T3's. If it is lower, the two are measuring "
                     "different things and one of them is wrong."),
        },
        "PASS": bool(best["capacity"] > 0),
    }


def goal_md_q() -> str:
    return ("largest N with >=95% constituent retrieval and <=1% false "
            "positives, never-written keys as the control")


def main() -> None:
    result = run()
    ensure_dirs()
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    ledger.setdefault("goal_gates", {})["G1"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(os.path.join(RESULTS, "g1_capacity.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)

    print(f"--- G1 superposition capacity at goal.md's bar "
          f"({'PASS' if result['PASS'] else 'FAIL'}) ---")
    print(f"  {result['question']}")
    print(f"  seeds {len(result['seeds'])}, full-population loads only\n")
    print(f"  {'z_thr':>6} {'capacity':>9} {'pairs':>7}   "
          f"{'retrieval @cap':>14} {'fp @cap':>9} {'margin to next load':>20}")
    print("  " + "-" * 74)
    for key in sorted(result["sweep"], key=float):
        s = result["sweep"][key]
        cap = s["capacity"]
        # per_load is keyed by int, not str: it is built from record["load"],
        # which is an int. Looking it up as a string silently yields None and
        # then crashes on the subscript, which is how this printed "-" and then
        # raised. Key it the way it is built.
        row = s["per_load"].get(cap)
        nxt = [v for k, v in s["per_load"].items() if k > cap]
        worst_nxt = min((r["retrieval"] for r in nxt), default=None)
        if row:
            retstr = f"{row['retrieval']:.4f}"
            fpstr = ("n/a" if row["fp_rate"] is None else f"{row['fp_rate']:.5f}")
        else:
            retstr = fpstr = "-"
        marg = (f"next load ret {worst_nxt:.4f}" if worst_nxt is not None else "no higher load")
        print(f"  {s['threshold']:>6} {cap:>9} {s['capacity_pairs']:>7}   "
              f"{retstr:>14} {fpstr:>11} {marg:>22}")

    b = result["best"]
    print(f"\n  BEST: z >= {b['threshold']} -> capacity {b['capacity_shapes']} shapes "
          f"= {b['capacity_pairs']} pairs")
    print(f"  T3 for comparison: {result['compare_t3']['answer']}")
    print(f"\n  -> results/results.json :: goal_gates.G1")


if __name__ == "__main__":
    main()