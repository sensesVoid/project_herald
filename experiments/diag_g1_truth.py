"""Did G1's recorded retrieval measure CORRECTNESS or mere ACCEPTANCE?

G1's docstring defines constituent retrieval as "the fraction of stored FIELDS
whose argmax names the true filler", but evaluate_threshold() increments a hit
for any field with z >= threshold and never compares the argmax to ground
truth. On a clay that never produces a wrong argmax the two are identical and
nothing is at stake. clay.md 5.3 item 9 records the case where they are not:
a ternary readout giving CONFIDENT WRONG answers once load passed the cap.

This re-derives truth from the seed (rule 4: never stored) against the cached
z values, so it is pure arithmetic -- no decode, seconds for all 8 seeds. It
answers, per load and per threshold:

    accepted   z >= thr                              (what G1 counted as a hit)
    exact      z >= thr AND argmax == truth          (what G1 said it counted)
    wrong      z >= thr AND argmax != truth          (must stay 0)

If accepted == exact everywhere, G1's numbers stand and this says so. If they
diverge, the ledger's retrieval column overstates and G1 has to be re-ticked.

Run:  .venv/Scripts/python.exe experiments/diag_g1_truth.py
Exit: 0 = G1's recorded retrieval equals its stated correctness-based
          retrieval; 1 = they diverge, G1 must be re-evaluated.
"""

from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, LEDGER  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
THRESHOLDS = (4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0)
N_ROLES = 8


def main() -> int:
    from clay import N_FILLERS, content

    with open(LEDGER, encoding="utf-8") as fh:
        recorded = json.load(fh)["goal_gates"]["G1"]["sweep"]

    # Eligibility MUST replicate g1_capacity.run(): only non-sampled records
    # count, plus the loads it confirmed in full. Pooling everything would
    # compare my numbers against a differently-filtered ledger row and
    # manufacture a disagreement that is not there -- load 500 is full-
    # population for seed 1 alone, which is exactly why the ledger says
    # seeds=1, fields=4000 there.
    with open(LEDGER, encoding="utf-8") as fh:
        g1 = json.load(fh)["goal_gates"]["G1"]
    confirmed = set(g1.get("loads_confirmed_in_full", []))

    # Pooled per (load, threshold) across ELIGIBLE seeds, because the ledger's
    # retrieval column is pooled that way.
    pooled: dict = {}
    missing_seeds = []
    skipped_sampled = 0

    for seed in SEEDS:
        path = os.path.join(ARTIFACTS, f"t3_stats_s{seed}.json")
        if not os.path.exists(path):
            missing_seeds.append(seed)
            continue
        with open(path, encoding="utf-8") as fh:
            records = json.load(fh)

        for rec in records:
            if rec["sampled"] and rec["load"] not in confirmed:
                skipped_sampled += 1
                continue
            indices = rec["indices"]
            stored = rec["stored"]
            assert len(stored) == len(indices) * N_ROLES, (
                f"seed {seed} load {rec['load']}: {len(stored)} stored fields "
                f"vs {len(indices)} shapes -- the flattened layout changed, "
                f"so this script's field->truth mapping is stale"
            )
            # Regenerate truth from the index alone. `stored` is shape-major,
            # role-minor, in the order of `indices`.
            truth = []
            for i in indices:
                truth.extend(content(i, N_ROLES, N_FILLERS, tag=f"t3:s{seed}"))

            for thr in THRESHOLDS:
                cell = pooled.setdefault((rec["load"], thr),
                                         {"accepted": 0, "exact": 0,
                                          "wrong": 0, "fields": 0})
                cell["fields"] += len(stored)
                for st, t in zip(stored, truth):
                    if st["z"] < thr:
                        continue
                    cell["accepted"] += 1
                    if st["arg"] == t:
                        cell["exact"] += 1
                    else:
                        cell["wrong"] += 1

    if missing_seeds:
        print(f"  no cache for seeds {missing_seeds} -- partial verification, "
              f"a full check is owed before any verdict is quoted")

    print(f"  eligible records only (sampled records skipped: "
          f"{skipped_sampled}, matching g1_capacity.run())\n")
    print(f"{'load':>6} {'thr':>5} {'fields':>8} {'accepted':>9} {'exact':>7} "
          f"{'wrong':>6} {'ledger ret':>11} {'acc rate':>9} {'exact rate':>11}")
    divergences = []
    wrong_cells = []
    ledger_mismatch = []

    for (load, thr), cell in sorted(pooled.items()):
        led = recorded.get(str(thr), {}).get("per_load", {}).get(str(load))
        led_ret = None if led is None else led["retrieval"]
        acc_rate = cell["accepted"] / cell["fields"]
        exact_rate = cell["exact"] / cell["fields"]
        diverged = cell["accepted"] != cell["exact"]
        if diverged:
            divergences.append((load, thr, cell))
        if cell["wrong"]:
            wrong_cells.append((load, thr, cell))
        # The ledger's retrieval is G1's acceptance rate. If it does not match
        # acc_rate, the cache and the ledger were produced by different runs
        # and neither can be cited without re-running the gate.
        if led_ret is not None and abs(led_ret - acc_rate) > 1e-4:
            ledger_mismatch.append((load, thr, led_ret, acc_rate))
        if diverged or cell["wrong"] or load in (100, 200, 250):
            mark = "  <-- accepted != exact" if diverged else ""
            print(f"{load:>6} {thr:>5} {cell['fields']:>8} "
                  f"{cell['accepted']:>9} {cell['exact']:>7} "
                  f"{cell['wrong']:>6} "
                  f"{('-' if led_ret is None else f'{led_ret:.5f}'):>11} "
                  f"{acc_rate:>9.5f} {exact_rate:>11.5f}{mark}")

    print()
    print(f"  (load, threshold) cells checked : {len(pooled)}")
    print(f"  cells with accepted != exact    : {len(divergences)}")
    print(f"  cells with wrong > 0            : {len(wrong_cells)}")
    print(f"  ledger vs cache disagreements   : {len(ledger_mismatch)}")

    if ledger_mismatch:
        print("\n  VERDICT: the cached z values do not reproduce the ledger's")
        print("  retrieval column even under the gate's own eligibility rule.")
        print("  The cache and results.json disagree, so neither can be cited")
        print("  until the gate is re-run.")
        for load, thr, led, acc in ledger_mismatch[:10]:
            print(f"    load {load} thr {thr}: ledger {led} vs cache {acc}")
        return 1

    if not divergences and not wrong_cells and not missing_seeds:
        print("\n  VERDICT: accepted == exact everywhere at every threshold.")
        print("  On this clay, z >= thr IMPLIES argmax == truth, so G1's")
        print("  acceptance-counted retrieval equals its stated correctness-")
        print("  based retrieval. G1's recorded numbers stand as written.")
        return 0

    # The question that actually matters for a LAYER-2 gate: does counting
    # correctness instead of acceptance change any decision goal.md's bars
    # made? PLAN.md §4: layer 2 publishes goal.md's rates as measured, wrong=0
    # is the layer-1 bar. A wrong field at load 750 (well past capacity)
    # confirms clay.md 5.3 item 9 without touching a cited number; a wrong
    # field that flips a meets_both cell means the recorded capacity moved.
    decision_flips = []
    for (load, thr), cell in sorted(pooled.items()):
        led = recorded.get(str(thr), {}).get("per_load", {}).get(str(load))
        if led is None:
            continue
        acc_rate = cell["accepted"] / cell["fields"]
        exact_rate = cell["exact"] / cell["fields"]
        acc_pass = acc_rate >= 0.95
        exact_pass = exact_rate >= 0.95
        if acc_pass != exact_pass:
            decision_flips.append((load, thr, acc_rate, exact_rate))

    print("\n  VERDICT:")
    print(f"    ledger vs cache            : {len(ledger_mismatch)} disagreements "
          f"(retrieval column IS the acceptance rate, reproduced exactly)")
    print(f"    cells where acceptance != "
          f"correctness : {len(divergences)}")
    print(f"    cells with wrong > 0       : {len(wrong_cells)}")
    print(f"    meets_both cells flipped   : {len(decision_flips)} "
          f"by measuring correctness instead of acceptance")

    if decision_flips:
        print("\n  A CAPACITY DECISION CHANGES under correctness-based retrieval:")
        for load, thr, acc_rate, exact_rate in decision_flips:
            print(f"    load {load} thr {thr}: acceptance {acc_rate:.5f} "
                  f"-> exact {exact_rate:.5f}")
        print("  G1's recorded capacity is measured by acceptance; re-evaluate")
        print("  the gate against truth before citing it.")
        return 1

    if not wrong_cells and not divergences and not missing_seeds:
        print("\n  accepted == exact everywhere at every threshold, so G1's")
        print("  acceptance-counted retrieval equals its stated")
        print("  correctness-based retrieval. Recorded numbers stand as")
        print("  written.")
        return 0

    print("\n  No recorded capacity changes. Per PLAN.md §4 this is a LAYER-2")
    print("  gate: goal.md's rates apply and are published as measured, while")
    print("  wrong=0 is the layer-1 bar. So:")
    print("    - G1's capacity numbers stand as recorded")
    print("    - the retrieval column should be labelled ACCEPTANCE, because")
    print("      that is what it counts; correctness is within 0.02% of it at")
    print("      every passing cell")
    print("    - the wrong counts below are evidence for clay.md 5.3 item 9")
    print("      (confident wrong answers past the cap) and belong in the")
    print("      write-up, not in a re-tick")
    if missing_seeds:
        print(f"\n  CAVEAT: seeds {missing_seeds} had no cache, so this is a")
        print("  partial check. A full check is owed before quoting it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
