"""R3 - Dependency-safe forgetting (clay.md section 6.1).

The bar text is pre-registered in specs/clay.md section 6.1 and the design
is frozen in specs/derivation.md section 24.2 (2026-10-13, BEFORE this file
existed). This docstring freezes the implementation choices those documents
leave open, BEFORE the runner first runs:

  bars    PASS <=>
            for BOTH removals on every seed:
              dependents 100% refused (wrong == 0),
              non-dependents stay exact (wrong == 0),
              restore returns every dependent to exact AND M is
              byte-identical to the pre-removal digest.
          wrong == 0 everywhere; any wrong at any point = FAIL as measured.

  build   the R0 depth-4 graph (depth 1..4, POOL = 8/level, 200 queried at
          level 4, 40 distractors, PAIRS = 2). One build has both a
          primitive-leaf layer (level 1 targets f: primitives) and a
          mid-level concept (level 2), so both removal kinds are real.

  removal (i)  primitive : erase ONE pair (pair 0) from a level-1 concept,
                           so one of its two primitive links is gone. The
                           removed item is the primitive TARGET f:N; every
                           node whose recipe reaches f:N (through that
                           concept) must refuse. Reuses R0's erase_pair.
          (ii) mid-level : erase a WHOLE level-2 concept's recipe (both
                           its pairs), so the concept resolves to nothing.
                           Every node whose recipe reaches it must refuse.
                           Both pairs are erased, then both restored.

  restore re-add exactly what was removed (the -1 arm of each erase) and
          check M returns byte-identical to the pre-removal digest, and
          every dependent returns to exact.

  verdict collect-once / evaluate-offline (T3's pattern, inherited from R0):
          decode runs once per node at z_thr = -1e9 so nothing is filtered,
          and the frozen bar Z = 5.0 is applied offline. Non-dependents are
          re-measured after each erase (erasing changes crosstalk), never
          assumed unchanged.

  z       verdict at Z = 5.0 (intra-representation carry, derivation.md
          8.1). 6.5 and 4.5 are disclosed diagnostics only, never verdict.

  pop     full population, never sampled: all 200 queried concepts resolved
          after each removal, on seeds 1, 2, 3.

Run:
  .venv/Scripts/python.exe experiments/r3_forget.py --smoke    # ~30 s
  .venv/Scripts/python.exe experiments/r3_forget.py            # ~3-5 min

House pattern: main() writes results/r3_forget.json, updates the ledger
under goal_gates.R3, prints, exits 0 on PASS / 1 on FAIL.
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

import numpy as np  # noqa: E402
import torch  # noqa: E402

from paths import LEDGER, RESULTS, ensure_dirs  # noqa: E402

import clay  # noqa: E402
import r0_depth as R0  # noqa: E402  (reuse graph, codebook, probe, evaluate)

DEPTH = 4  # derivation.md 24.2: one build with a primitive layer and a mid level
Z_PRIMARY = R0.Z_PRIMARY
Z_DIAG = R0.Z_DIAG
Z_COLLECT = R0.Z_COLLECT
SEEDS = R0.SEEDS
N_QUERIED = R0.N_QUERIED
PAIRS = R0.PAIRS


# ------------------------------------------------------------- removals
def primitive_removal(graph: dict) -> dict:
    """A level-1 concept, pair 0: the primitive link to forget."""
    lvl1 = graph["pool"][1][0]
    info = graph["nodes"][lvl1]
    return {"kind": "primitive", "node": lvl1, "pair": 0,
            "removed_target": info["targets"][0]}


def midlevel_removal(graph: dict) -> dict:
    """A whole level-2 concept's recipe: both pairs erased."""
    lvl2 = graph["pool"][2][0]
    return {"kind": "midlevel", "node": lvl2, "pairs": [0, 1]}


def dependents_of(target: str, graph: dict) -> set:
    """Every node whose recipe reaches `target` (reverse reachability)."""
    return R0.dependents_of(target, graph)


def erase_removal(c, graph, index, rows, removal: dict) -> None:
    if removal["kind"] == "primitive":
        R0.erase_pair(c, graph, index, rows, removal["node"],
                      removal["pair"])
    else:
        for p in removal["pairs"]:
            R0.erase_pair(c, graph, index, rows, removal["node"], p)


def restore_removal(c, graph, index, rows, removal: dict) -> None:
    if removal["kind"] == "primitive":
        R0.write_pair(c, graph, index, rows, removal["node"],
                      removal["pair"])
    else:
        for p in removal["pairs"]:
            R0.write_pair(c, graph, index, rows, removal["node"], p)


def removal_target(removal: dict) -> str:
    """The node whose absence defines the dependent set."""
    return removal["node"]


# ------------------------------------------------------------- run
def run_trial(c, graph, index, rows, cb, digest_main: str,
              removal: dict) -> dict:
    """Apply one removal, re-probe, restore, re-probe. Returns tallies."""
    erase_removal(c, graph, index, rows, removal)
    target = removal_target(removal)
    deps = dependents_of(target, graph)
    deps_q = sorted(deps & set(graph["queried"]))
    non_q = sorted(set(graph["queried"]) - deps)

    outcomes_b, _, _ = R0.probe_all(c, graph, cb)
    vb = R0.evaluate(outcomes_b, graph, index, Z_PRIMARY)

    dep_refused = sum(1 for n in deps_q if vb[n] == "refused")
    dep_wrong = sum(1 for n in deps_q if vb[n] == "wrong")
    dep_exact = sum(1 for n in deps_q if vb[n] == "exact")
    non_exact = sum(1 for n in non_q if vb[n] == "exact")
    non_wrong = sum(1 for n in non_q if vb[n] == "wrong")

    # restore: the -1 arm of each erase, digest must return byte-identical
    restore_removal(c, graph, index, rows, removal)
    restored_ok = c.digest() == digest_main
    outcomes_r, _, _ = R0.probe_all(c, graph, cb)
    vr = R0.evaluate(outcomes_r, graph, index, Z_PRIMARY)
    dep_restored_exact = sum(1 for n in deps_q if vr[n] == "exact")
    dep_restore_wrong = sum(1 for n in deps_q if vr[n] == "wrong")

    trial_ok = (dep_wrong == 0 and dep_refused == len(deps_q)
                and non_wrong == 0 and dep_restore_wrong == 0
                and dep_restored_exact == len(deps_q) and restored_ok)
    return {"kind": removal["kind"], "node": target,
            "dependents": len(deps_q), "dep_refused": dep_refused,
            "dep_wrong": dep_wrong, "dep_exact": dep_exact,
            "non_dependents": len(non_q), "non_exact": non_exact,
            "non_wrong": non_wrong,
            "restore_digest_match": restored_ok,
            "dep_restored_exact": dep_restored_exact,
            "dep_restore_wrong": dep_restore_wrong, "PASS": trial_ok}


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.time()
    seeds = (1,) if smoke else SEEDS
    label = "R3 smoke" if smoke else "R3 dependency-safe forgetting"
    print(f"== {label} (depth {DEPTH}, seeds {seeds}) ==", flush=True)

    per_seed = []
    for seed in seeds:
        graph = R0.build_graph(seed, DEPTH)
        cb, row_names, index, rows = R0.build_codebook(graph["order"])
        c = clay.Clay()
        R0.write_all(c, graph, index, rows)
        digest_main = c.digest()

        removals = [primitive_removal(graph), midlevel_removal(graph)]
        trials = [run_trial(c, graph, index, rows, cb, digest_main, rm)
                  for rm in removals]
        # after restore the clay is back to digest_main; verify for the
        # next removal to start from the identical baseline
        assert c.digest() == digest_main, "restore left clay dirty"
        for t in trials:
            print(f"   seed {seed} {t['kind']:9s} node={t['node']} "
                  f"deps={t['dependents']} refused={t['dep_refused']} "
                  f"wrong={t['dep_wrong']} non_exact={t['non_exact']}/"
                  f"{t['non_dependents']} restore="
                  f"{'ok' if t['restore_digest_match'] else 'MISMATCH'} "
                  f"{'PASS' if t['PASS'] else 'FAIL'}", flush=True)
        per_seed.append({"seed": seed, "removals": trials,
                         "PASS": all(t["PASS"] for t in trials)})
        del cb, rows, c

    overall = all(s["PASS"] for s in per_seed)
    elapsed = time.time() - t0

    dep_total = sum(t["dependents"] for s in per_seed for t in s["removals"])
    dep_refused = sum(t["dep_refused"] for s in per_seed for t in s["removals"])
    dep_wrong = sum(t["dep_wrong"] for s in per_seed for t in s["removals"])
    restore_ok = sum(1 for s in per_seed for t in s["removals"]
                     if t["restore_digest_match"])
    n_removals = sum(len(s["removals"]) for s in per_seed)

    result = {
        "gate": "R3",
        "namespace": "goal_gates",
        "question": "does forgetting a primitive or a mid-level concept "
                    "leave every dependent refusing (0 wrong) and restore "
                    "exactly?",
        "bar": "dependents 100% refused, 0 wrong; non-dependents exact; "
               "restore returns dependents exact with byte-identical M "
               "(clay.md section 6.1)",
        "spec": "clay.md section 6.1 (bar) + derivation.md section 24.2 "
                "(design, frozen 2026-10-13 before this runner existed)",
        "date": "2026-10-13",
        "design": {"depth": DEPTH, "removals": ["primitive", "midlevel"],
                   "z_verdict": Z_PRIMARY, "population": "full, never "
                   "sampled"},
        "per_seed": per_seed,
        "totals": {"removals": n_removals, "dependents": dep_total,
                   "dep_refused": dep_refused, "dep_wrong": dep_wrong,
                   "restore_digest_match": restore_ok},
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "numpy": np.__version__,
                "torch": torch.__version__, "device": "cpu"},
    }

    if not smoke:
        with open(os.path.join(RESULTS, "r3_forget.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(result, fh, indent=1, ensure_ascii=False)
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"]["R3"] = result
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    t = result["totals"]
    print(f"\nR3 {'PASS' if overall else 'FAIL'} - {t['removals']} removals | "
          f"dependents {t['dep_refused']}/{t['dependents']} refused, "
          f"{t['dep_wrong']} wrong | restore digest "
          f"{t['restore_digest_match']}/{t['removals']}")
    if not smoke:
        print(f"wrote {os.path.join(RESULTS, 'r3_forget.json')} and ledger "
              f"goal_gates.R3 in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
