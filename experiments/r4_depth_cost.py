"""R4 - Cost of depth (clay.md section 6.1).

The bar text is pre-registered in specs/clay.md section 6.1 and the design
is frozen in specs/derivation.md section 24.3 (2026-10-13, BEFORE this file
existed). This docstring freezes the implementation choices those documents
leave open, BEFORE the runner first runs:

  bars    PASS <=> wrong == 0 at every depth, load and seed.
          Latency (ms/query, ms/hop) and refusal rate are REPORTED, not
          barred - clay.md calls the ~37 ms/level a CPU reference, not a
          bar. Any wrong at any (depth, load, seed) = FAIL as measured.

  build   R0's recipe DAG scaled to the queried load: POOL = 8/level,
          PAIRS = 2, 40 distractors, depths 1..8 (the FULL integer ladder -
          the cost curve, unlike R0's depth-existence {1,2,4,8}); the
          queried population at the deepest level is N = 200 (50% of the
          R1 cap) and N = 400 (100%). R1's cap at p=2 was 400 (1024
          measured, seeds 1/2/3), so 50%/100% = 200/400.

  timing  total wall time for the full evocation pass (every queried
          concept decoded + every recursive hop resolved), from probe_all's
          per-decode timing; published as ms per query and per hop. Cold
          hops-to-answer = 2^d - 1. The ~37 ms/level reference is disclosed.

  refusal refused / total queried, at z* = 5.0, per (depth, load, seed).
          A refusal is a legitimate load-wall outcome (R4 24.4), reported
          never trimmed; only a wrong answer fails the gate.

  verdict collect-once / evaluate-offline (T3 pattern, inherited from R0);
          z* = 5.0 is the verdict, 6.5/4.5 are disclosed diagnostics only.

  pop     full population, never sampled: every queried concept resolved at
          every depth, on seeds 1, 2, 3.

Run:
  .venv/Scripts/python.exe experiments/r4_depth_cost.py --smoke    # ~40 s
  .venv/Scripts/python.exe experiments/r4_depth_cost.py            # ~8-14 min

House pattern: main() writes results/r4_depth_cost.json, updates the ledger
under goal_gates.R4, prints, exits 0 on PASS / 1 on FAIL.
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
import r0_depth as R0  # noqa: E402  (reuse codebook, probe_all, evaluate, tally)

DEPTHS = (1, 2, 3, 4, 5, 6, 7, 8)
LOADS = (200, 400)              # 50% / 100% of R1's p=2 cap = 400
SEEDS = (1, 2, 3)
POOL = R0.POOL
PAIRS = R0.PAIRS
N_DISTRACTOR = R0.N_DISTRACTOR
OPS_STRUCTURE = R0.OPS_STRUCTURE
OPS_DISTRACTOR = R0.OPS_DISTRACTOR
PRIM_ROWS = R0.PRIM_ROWS
Z_PRIMARY = R0.Z_PRIMARY
Z_DIAG = R0.Z_DIAG
Z_COLLECT = R0.Z_COLLECT


# ------------------------------------------------------------- build
def build_graph(seed: int, depth: int, n_queried: int) -> dict:
    """R0's recipe DAG, queried population scaled to n_queried."""
    rng = np.random.default_rng(
        clay._seed_of(f"r4|{seed}|{depth}|{n_queried}"))
    nodes: dict = {}
    pool: dict = {}

    for k in range(1, depth):
        names = [f"r4-s{seed}-L{k}-{i}" for i in range(POOL)]
        pool[k] = names
        for nm in names:
            if k == 1:
                pick = rng.choice(PRIM_ROWS, size=PAIRS, replace=False)
                targets = tuple(f"f:{int(t)}" for t in pick)
            else:
                prev = pool[k - 1]
                pick = rng.choice(POOL, size=PAIRS, replace=False)
                targets = tuple(prev[int(i)] for i in pick)
            nodes[nm] = {"ops": OPS_STRUCTURE, "targets": targets,
                         "level": k}

    queried = [f"r4-s{seed}-Q-{i}" for i in range(n_queried)]
    for nm in queried:
        if depth == 1:
            pick = rng.choice(PRIM_ROWS, size=PAIRS, replace=False)
            targets = tuple(f"f:{int(t)}" for t in pick)
        else:
            prev = pool[depth - 1]
            pick = rng.choice(POOL, size=PAIRS, replace=False)
            targets = tuple(prev[int(i)] for i in pick)
        nodes[nm] = {"ops": OPS_STRUCTURE, "targets": targets,
                     "level": depth}

    distractors = [f"r4-s{seed}-X-{i}" for i in range(N_DISTRACTOR)]
    for nm in distractors:
        pick = rng.choice(PRIM_ROWS, size=PAIRS, replace=False)
        nodes[nm] = {"ops": OPS_DISTRACTOR,
                     "targets": tuple(f"f:{int(t)}" for t in pick),
                     "level": -1}

    return {"nodes": nodes, "pool": pool, "queried": queried,
            "distractors": distractors, "order": sorted(nodes),
            "seed": seed, "depth": depth}


# ------------------------------------------------------------- run
def run_cell(seed: int, depth: int, n_queried: int) -> dict:
    graph = build_graph(seed, depth, n_queried)
    cb, row_names, index, rows = R0.build_codebook(graph["order"])
    c = clay.Clay()
    R0.write_all(c, graph, index, rows)
    n_nodes = len(graph["order"])

    t0 = time.perf_counter()
    outcomes, calls, seconds = R0.probe_all(c, graph, cb)
    wall = time.perf_counter() - t0
    verdicts = R0.evaluate(outcomes, graph, index, Z_PRIMARY)
    tallies = {str(z): R0.tally(
        R0.evaluate(outcomes, graph, index, z), graph["queried"])
        for z in (Z_PRIMARY,) + Z_DIAG}

    t5 = tallies[str(Z_PRIMARY)]
    n_q = len(graph["queried"])
    res = {
        "depth": depth, "load": n_queried, "seed": seed,
        "nodes": n_nodes, "pairs": n_nodes * PAIRS,
        "queried": n_q, "codebook_rows": len(row_names),
        "exact": t5["exact"], "refused": t5["refused"], "wrong": t5["wrong"],
        "refusal_rate": round(t5["refused"] / n_q, 5) if n_q else 0.0,
        "wall_s": round(wall, 3),
        "ms_per_query": round(wall / n_q * 1000.0, 3) if n_q else 0.0,
        "ms_per_hop": round(seconds / calls * 1000.0, 3) if calls else 0.0,
        "decode_calls": calls,
        "cold_hops": 2 ** depth - 1,
        "diagnostics": {z: tallies[z] for z in (str(z) for z in Z_DIAG)},
    }
    del cb, rows, c
    return res


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.time()
    seeds = (1,) if smoke else SEEDS
    depths = (1, 2, 3) if smoke else DEPTHS
    loads = (200,) if smoke else LOADS
    label = "R4 smoke" if smoke else "R4 cost of depth"
    print(f"== {label} (depths {depths}, loads {loads}, seeds {seeds}) ==",
          flush=True)

    cells = []
    for seed in seeds:
        for load in loads:
            for depth in depths:
                cell = run_cell(seed, depth, load)
                cells.append(cell)
                print(f"   seed {seed} load {load} d{depth}: "
                      f"exact {cell['exact']}/{cell['queried']} "
                      f"refused {cell['refused']} wrong {cell['wrong']} "
                      f"{cell['ms_per_query']} ms/q "
                      f"{cell['ms_per_hop']} ms/hop", flush=True)

    wrong_total = sum(c["wrong"] for c in cells)
    overall = wrong_total == 0
    elapsed = time.time() - t0

    # aggregate the per-(load,depth) medians across seeds for the report
    curve = {}
    for load in loads:
        curve[str(load)] = {}
        for depth in depths:
            sub = [c for c in cells if c["load"] == load
                   and c["depth"] == depth]
            curve[str(load)][str(depth)] = {
                "ms_per_query_median": round(
                    float(np.median([c["ms_per_query"] for c in sub])), 3),
                "ms_per_hop_median": round(
                    float(np.median([c["ms_per_hop"] for c in sub])), 3),
                "refusal_rate_median": round(
                    float(np.median([c["refusal_rate"] for c in sub])), 5),
                "wrong_total": sum(c["wrong"] for c in sub),
                "exact_total": sum(c["exact"] for c in sub),
                "queried_total": sum(c["queried"] for c in sub),
            }

    result = {
        "gate": "R4",
        "namespace": "goal_gates",
        "question": "how do recall latency and refusal rate scale with "
                    "recipe depth at 50% and 100% of the R1 cap?",
        "bar": "wrong == 0 at every depth, load and seed; latency and "
               "refusal rate reported (clay.md section 6.1)",
        "spec": "clay.md section 6.1 (bar) + derivation.md section 24.3 "
                "(design, frozen 2026-10-13 before this runner existed)",
        "date": "2026-10-13",
        "design": {"depths": list(depths), "loads": list(loads),
                   "r1_cap_reference": 400, "pool": POOL, "pairs": PAIRS,
                   "distractors": N_DISTRACTOR, "z_verdict": Z_PRIMARY,
                   "population": "full, never sampled"},
        "cells": cells,
        "curve": curve,
        "totals": {"cells": len(cells), "wrong": wrong_total,
                   "decode_calls": sum(c["decode_calls"] for c in cells),
                   "cold_hops_by_depth": {str(d): 2 ** d - 1
                                          for d in depths}},
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "numpy": np.__version__,
                "torch": torch.__version__, "device": "cpu"},
    }

    if not smoke:
        with open(os.path.join(RESULTS, "r4_depth_cost.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(result, fh, indent=1, ensure_ascii=False)
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"]["R4"] = result
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nR4 {'PASS' if overall else 'FAIL'} - {len(cells)} cells, "
          f"wrong {wrong_total} | ms/query and refusal rate in curve")
    if not smoke:
        print(f"wrote {os.path.join(RESULTS, 'r4_depth_cost.json')} and "
              f"ledger goal_gates.R4 in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
