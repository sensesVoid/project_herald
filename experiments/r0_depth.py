"""R0 - Depth, the derivation gate (clay.md section 6.1).

The bar text is pre-registered in specs/clay.md section 6.1 and frozen in
specs/derivation.md section 8 (2026-10-09, BEFORE this file existed; the
clay.md section 6.1 pointer names derivation.md as the amendment home).
This docstring freezes the implementation choices those documents leave
open, BEFORE the runner first runs:

  bars    PASS <=>
            every queried concept at every depth d in {1,2,4,8} is exact,
            AND break-link leaves 100% of dependents refused with
            wrong == 0, AND restore returns every dependent to exact with
            M byte-identical to the pre-break digest.
          R0.restore (derivation.md section 3's D0 line) is reported as
          its own PASS/FAIL and is NOT folded into R0.pass - clay.md 6.1
          owns R0.pass, derivation.md owns the restore line.
          wrong == 0 everywhere, any wrong at any depth = FAIL as measured.

  mech    layer-2 recipe store, derivation.md section 2:
            store(concept, op, target) = one pair = one clay write
              key    = atom(f"key:{name}")     ADDRESS namespace (gr2 law)
              roles  = [atom(f"rel:{op}")]     op in {isa, part_of, causes}
              filler = rows[idx[target]]       union-codebook row vector
            evocation = decode all of a node's pairs, recurse into every
            concept target, stop at primitive leaves. Refusal is
            structural: any refusing pair refuses the node, and any
            refused child refuses its parent (derivation.md section 2,
            "a chain never returns a partially-supported answer").
          ADDRESS NAMESPACE, inherited from gr2's measured 2-cycle: the
          write key is a key-atom while a concept's CODEBOOK ROW is
          atom(name) itself. Sharing one namespace makes activating a node
          read back its predecessor at unit strength and oscillate. So
          rows are atom(name), keys are atom(f"key:{name}"), and a
          concept's filler is its own row - never its key atom.
          Concepts are addressed by name, regenerated from SHA-256, never
          stored (derivation.md section 2), which is also why encoding.md
          11.4's 1-byte/256-handle cap does NOT bind this gate
          (derivation.md 8.1, disclosed).

  exactness
          Verdict is computed offline from collected (winner, z) pairs:
            z <  Z  -> this pair REFUSES   (below bar, never a wrong)
            z >= Z and winner != truth -> this pair is WRONG
            z >= Z and winner == truth -> recurse into the target
          Node rank = max over its pairs and recursed children, with
          wrong > refused > exact (rule 2: a wrong is worse than a
          refusal). A primitive row (f:N) is a leaf and is exact.
          This is collect-once / evaluate-offline (T3's pattern): decode
          runs once per node at z_thr = -1e9 so nothing is filtered, and
          the frozen bar plus the diagnostics are read off the same
          numbers. No second decode, no threshold inside the loop.

  z       verdict at Z = 5.0, intra-representation carry (derivation.md
          8.1, user choice 2026-10-09): same ternary probe / union
          codebook / dot-D representation G-R1, G-R4 and G-R5 calibrated
          at 5.0, so TRAINING section 5's bar-per-representation law
          permits the carry. Z = 6.5 (layer-1 headline) and Z = 4.5
          (G-R8's hop-z) are published as DIAGNOSTICS ONLY, never as the
          verdict - derivation.md 8.3.

  graph   per (seed, depth), deterministic from
          rng = default_rng(clay._seed_of(f"r0|{seed}|{d}")):
            levels 1..d-1 : POOL = 8 concepts each, OPS_STRUCTURE
                            level 1 targets 2 distinct primitives,
                            level k targets 2 distinct level k-1 nodes
            level d       : N_QUERIED = 200 queried concepts, 2 distinct
                            targets in the level d-1 pool (or 2
                            primitives when d == 1)
            distractors   : N_DISTRACTOR = 40 unrelated nodes,
                            OPS_DISTRACTOR, primitive targets only, never
                            in the depth structure
          Both targets sit at level k-1, so depth is exactly d along
          EVERY path (never a short path through a primitive), and a
          cold resolution touches 2**d - 1 nodes. That fan-out is a
          property of PAIRS = 2 recipes; the run memoizes, so every
          unique node is decoded once per phase and both the true ms/hop
          and the cold hops-to-answer are published.

  break   "one link one level below the queried set" (derivation.md 8.3):
            d >= 2 : pool[d-1][0], pair 0 (isa)
            d == 1 : queried[0], pair 0 - one level below the queried set
                     is a primitive, which holds no link to erase.
                     Dependent count is therefore 1 at d = 1 (nothing
                     references a level-1 queried node). DISCLOSED: that
                     single instance is weak evidence, published as the
                     measured count rather than hidden.
          Dependents = every node whose recipe reaches the broken node
          (reverse reachability), including itself. After erase all are
          re-probed for real - erasing changes crosstalk, so non-dependent
          nodes are re-measured too, not assumed unchanged.

  pop     full population, never sampled: all 200 queried concepts are
          resolved at every depth on 3 seeds (1, 2, 3). Pool, distractor
          and break-phase verdicts are published as diagnostics.
          Disclosed: exact/refused/wrong are not a max-of-noise
          statistic, so the 8+ seed law does not bite.

  storage published per depth: concepts written, pairs written, codebook
          rows, against T3/D-81's flat reference of 800 pairs. Any
          refusal from capacity is recorded as measured - never trimmed.

  device  CPU (clay.py torch path). Atoms generated on CPU only (E1
          digest law: CUDA RNG must never touch an atom).

Run:
  .venv/Scripts/python.exe experiments/r0_depth.py --smoke    # ~30 s
  .venv/Scripts/python.exe experiments/r0_depth.py            # ~6-10 min

House pattern: main() writes results/r0_depth.json, updates the ledger
under goal_gates.R0, prints, exits 0 on PASS / 1 on FAIL.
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


D = clay.D
PRIM_ROWS = 1024                 # union-codebook primitives f:0..f:1023
POOL = 8                         # concepts per intermediate level
N_QUERIED = 200                  # clay.md 6.1: "200 concepts"
N_DISTRACTOR = 40                # derivation.md 3 D0's distractor count
PAIRS = 2                        # frozen pairs per recipe (8.3 construction)
OPS_STRUCTURE = ("isa", "part_of")
OPS_DISTRACTOR = ("causes", "isa")
DEPTHS = (1, 2, 4, 8)
SEEDS = (1, 2, 3)
Z_PRIMARY = 5.0                  # derivation.md 8.1 - the verdict bar
Z_DIAG = (6.5, 4.5)              # diagnostics only, never the verdict
Z_COLLECT = -1e9                 # collect every winner/z, filter offline
FLAT_PAIRS_REF = 800             # T3 / D-81 flat reference, published

RANK = {"exact": 0, "refused": 1, "wrong": 2}
INV = {0: "exact", 1: "refused", 2: "wrong"}


# ------------------------------------------------------------------- atoms
_ATOMS: dict = {}


def atom(name: str) -> torch.Tensor:
    """Memoized clay.atom. Keys and relation atoms only (see _trim_atoms)."""
    a = _ATOMS.get(name)
    if a is None:
        a = clay.atom(name)
        _ATOMS[name] = a
    return a


def key_atom(name: str) -> torch.Tensor:
    """Write/read address - its own namespace, never a codebook row.

    Bind is symmetric: a shared namespace lets a node read back its own
    predecessor at unit strength (gr2 measured the 2-cycle in smoke).
    """
    return atom(f"key:{name}")


def rel_atom(op: str) -> torch.Tensor:
    return atom(f"rel:{op}")


def _trim_atoms() -> None:
    """Drop codebook-row atoms once rows hold them (~350 MB per phase).

    Keeps key: and rel: atoms, which every write and probe reuses.
    """
    for k in [k for k in _ATOMS if not (k.startswith("key:")
                                        or k.startswith("rel:"))]:
        del _ATOMS[k]


# ------------------------------------------------------------------- graph
def build_graph(seed: int, depth: int) -> dict:
    """Deterministic recipe DAG for one (seed, depth). See docstring."""
    rng = np.random.default_rng(clay._seed_of(f"r0|{seed}|{depth}"))
    nodes: dict = {}
    pool: dict = {}

    for k in range(1, depth):
        names = [f"r0-s{seed}-L{k}-{i}" for i in range(POOL)]
        pool[k] = names
        for nm in names:
            if k == 1:
                pick = rng.choice(PRIM_ROWS, size=PAIRS, replace=False)
                targets = tuple(f"f:{int(t)}" for t in pick)
            else:
                prev = pool[k - 1]
                pick = rng.choice(POOL, size=PAIRS, replace=False)
                targets = tuple(prev[int(i)] for i in pick)
            nodes[nm] = {"ops": OPS_STRUCTURE, "targets": targets, "level": k}

    queried = [f"r0-s{seed}-Q-{i}" for i in range(N_QUERIED)]
    for nm in queried:
        if depth == 1:
            pick = rng.choice(PRIM_ROWS, size=PAIRS, replace=False)
            targets = tuple(f"f:{int(t)}" for t in pick)
        else:
            prev = pool[depth - 1]
            pick = rng.choice(POOL, size=PAIRS, replace=False)
            targets = tuple(prev[int(i)] for i in pick)
        nodes[nm] = {"ops": OPS_STRUCTURE, "targets": targets, "level": depth}

    distractors = [f"r0-s{seed}-X-{i}" for i in range(N_DISTRACTOR)]
    for nm in distractors:
        pick = rng.choice(PRIM_ROWS, size=PAIRS, replace=False)
        nodes[nm] = {"ops": OPS_DISTRACTOR,
                     "targets": tuple(f"f:{int(t)}" for t in pick),
                     "level": -1}

    return {"nodes": nodes, "pool": pool, "queried": queried,
            "distractors": distractors, "order": sorted(nodes),
            "seed": seed, "depth": depth}


# ---------------------------------------------------------------- codebook
def build_codebook(order: list) -> tuple:
    """((D, n) float32 transposed, row_names, row_index, rows (n, D)).

    f: primitives occupy [0, PRIM_ROWS), concept slots follow - the union
    codebook clay.md 6 requires (a correct concept answer can only refuse
    otherwise). Always >= 64 entries (5.3 item 8).
    """
    names = [f"f:{i}" for i in range(PRIM_ROWS)] + list(order)
    rows = torch.stack([atom(n) for n in names]).to(torch.float32)
    cb = rows.T.contiguous()
    index = {n: i for i, n in enumerate(names)}
    _trim_atoms()
    return cb, names, index, rows


# ------------------------------------------------------------------ writes
def _pair_tensors(info: dict, index: dict, rows: torch.Tensor):
    roles = torch.stack([rel_atom(op) for op in info["ops"]])
    fillers = torch.stack([rows[index[t]] for t in info["targets"]])
    return roles, fillers


def write_all(c, graph: dict, index: dict, rows: torch.Tensor) -> None:
    for nm in graph["order"]:
        info = graph["nodes"][nm]
        roles, fillers = _pair_tensors(info, index, rows)
        c.write(key_atom(nm), roles, fillers)


def write_pair(c, graph: dict, index: dict, rows: torch.Tensor,
               nm: str, i: int) -> None:
    info = graph["nodes"][nm]
    roles, fillers = _pair_tensors(info, index, rows)
    c.write(key_atom(nm), roles[i:i + 1], fillers[i:i + 1])


def erase_pair(c, graph: dict, index: dict, rows: torch.Tensor,
               nm: str, i: int) -> None:
    info = graph["nodes"][nm]
    roles, fillers = _pair_tensors(info, index, rows)
    c.erase(key_atom(nm), roles[i:i + 1], fillers[i:i + 1])


# ------------------------------------------------------------------ probe
def probe_all(c, graph: dict, cb: torch.Tensor) -> tuple:
    """Every node's (winner, z) per pair, decoded once at Z_COLLECT.

    Returns (outcomes, calls, seconds). Nothing is filtered here: the bar
    is applied offline so one collection serves every threshold.
    """
    outcomes: dict = {}
    seconds, calls = 0.0, 0
    for nm in graph["order"]:
        info = graph["nodes"][nm]
        roles = torch.stack([rel_atom(op) for op in info["ops"]])
        t0 = time.perf_counter()
        verdicts = c.decode(key_atom(nm), roles, cb, z_thr=Z_COLLECT,
                            transposed=True)
        seconds += time.perf_counter() - t0
        outcomes[nm] = [(int(j), float(z)) for (j, _score, z) in verdicts]
        calls += 1
    return outcomes, calls, seconds


# -------------------------------------------------------------- evaluate
def evaluate(outcomes: dict, graph: dict, index: dict, z: float) -> dict:
    """name -> exact|refused|wrong for every node, at threshold z."""
    memo: dict = {}
    visiting: set = set()

    def ev(nm: str) -> str:
        v = memo.get(nm)
        if v is not None:
            return v
        info = graph["nodes"].get(nm)
        if info is None:               # primitive row: a leaf, exact
            memo[nm] = "exact"
            return "exact"
        if nm in visiting:             # cycle guard; the DAG is acyclic
            return "refused"
        visiting.add(nm)
        rank = 0
        for i, (best, zz) in enumerate(outcomes[nm]):
            if zz < z:                 # below bar: refuses, never wrong
                rank = max(rank, 1)
                continue
            if best != index[info["targets"][i]]:
                rank = max(rank, 2)    # accepted but wrong
                continue
            rank = max(rank, RANK[ev(info["targets"][i])])
        visiting.discard(nm)
        memo[nm] = INV[rank]
        return memo[nm]

    return {nm: ev(nm) for nm in graph["order"]}


def tally(verdicts: dict, names: list) -> dict:
    out = {"exact": 0, "refused": 0, "wrong": 0, "instance": 0}
    for n in names:
        out[verdicts[n]] += 1
        out["instance"] += 1
    return out


# ------------------------------------------------------------- break link
def break_target(graph: dict, depth: int) -> str:
    """One link one level below the queried set (derivation.md 8.3)."""
    if depth >= 2:
        return graph["pool"][depth - 1][0]
    return graph["queried"][0]


def dependents_of(broken: str, graph: dict) -> set:
    """Every node whose recipe reaches `broken`, including itself."""
    rev: dict = {}
    for nm, info in graph["nodes"].items():
        for t in info["targets"]:
            rev.setdefault(t, []).append(nm)
    seen = {broken}
    stack = [broken]
    while stack:
        n = stack.pop()
        for src in rev.get(n, ()):
            if src not in seen:
                seen.add(src)
                stack.append(src)
    return seen


# -------------------------------------------------------------------- run
def run() -> dict:
    ensure_dirs()
    t0 = time.time()
    print("== R0: depth gate (derivation.md section 8.3) ==", flush=True)

    env = {
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "torch": torch.__version__,
        "device": "cpu",
        "atoms_generated_on": "cpu (E1 digest law)",
    }

    per_seed = []
    pooled = {str(d): {str(z): {"exact": 0, "refused": 0, "wrong": 0,
                                "instance": 0}
                       for z in (Z_PRIMARY,) + Z_DIAG}
              for d in DEPTHS}
    break_pooled = {str(d): {"dependent": 0, "refused": 0, "wrong": 0,
                             "non_dependent": 0, "non_dep_exact": 0,
                             "non_dep_wrong": 0}
                    for d in DEPTHS}
    restore_fail = []
    hop_seconds_total = 0.0
    hop_calls_total = 0

    for seed in SEEDS:
        seed_out = {"seed": seed, "depths": {}}
        for depth in DEPTHS:
            graph = build_graph(seed, depth)
            cb, row_names, index, rows = build_codebook(graph["order"])
            c = clay.Clay()
            write_all(c, graph, index, rows)
            digest_main = c.digest()
            n_nodes = len(graph["order"])
            n_pairs = n_nodes * PAIRS

            # --- main phase: collect once, evaluate at every threshold
            outcomes, calls, seconds = probe_all(c, graph, cb)
            hop_seconds_total += seconds
            hop_calls_total += calls
            verdicts = {z: evaluate(outcomes, graph, index, z)
                        for z in (Z_PRIMARY,) + Z_DIAG}

            for z in (Z_PRIMARY,) + Z_DIAG:
                t = tally(verdicts[z], graph["queried"])
                for k in ("exact", "refused", "wrong", "instance"):
                    pooled[str(depth)][str(z)][k] += t[k]

            # --- break phase: erase one real link, re-probe everything
            broken = break_target(graph, depth)
            erase_pair(c, graph, index, rows, broken, 0)
            deps = dependents_of(broken, graph)
            deps_q = sorted(deps & set(graph["queried"]))
            non_q = sorted(set(graph["queried"]) - deps)

            outcomes_b, calls_b, seconds_b = probe_all(c, graph, cb)
            hop_seconds_total += seconds_b
            hop_calls_total += calls_b
            vb = evaluate(outcomes_b, graph, index, Z_PRIMARY)

            bp = break_pooled[str(depth)]
            bp["dependent"] += len(deps_q)
            bp["refused"] += sum(1 for n in deps_q if vb[n] == "refused")
            bp["wrong"] += sum(1 for n in deps_q if vb[n] == "wrong")
            bp["non_dependent"] += len(non_q)
            bp["non_dep_exact"] += sum(1 for n in non_q if vb[n] == "exact")
            bp["non_dep_wrong"] += sum(1 for n in non_q if vb[n] == "wrong")

            # --- restore: the -1 arm of the erase, digest must return
            write_pair(c, graph, index, rows, broken, 0)
            digest_restored = c.digest()
            restored_ok = digest_restored == digest_main
            outcomes_r, calls_r, seconds_r = probe_all(c, graph, cb)
            hop_seconds_total += seconds_r
            hop_calls_total += calls_r
            vr = evaluate(outcomes_r, graph, index, Z_PRIMARY)
            t_restore = tally(vr, graph["queried"])
            if not restored_ok or t_restore["exact"] != len(graph["queried"]):
                restore_fail.append(
                    {"seed": seed, "depth": depth, "digest_match": restored_ok,
                     "queried_exact": t_restore["exact"],
                     "queried_wrong": t_restore["wrong"]})

            seed_out["depths"][str(depth)] = {
                "storage": {"nodes": n_nodes, "pairs": n_pairs,
                            "queried": len(graph["queried"]),
                            "pool_concepts": sum(len(v)
                                                 for v in graph["pool"].values()),
                            "distractors": len(graph["distractors"]),
                            "codebook_rows": len(row_names),
                            "flat_pairs_reference": FLAT_PAIRS_REF},
                "verdicts": {str(z): tally(verdicts[z], graph["queried"])
                             for z in (Z_PRIMARY,) + Z_DIAG},
                "diagnostics_all_nodes": {str(z): tally(verdicts[z],
                                                        graph["order"])
                                          for z in (Z_PRIMARY,) + Z_DIAG},
                "cold_resolution": {"hops": 2 ** depth - 1,
                                    "ms_per_hop": round(seconds / calls, 3)
                                    if calls else 0.0},
                "break": {"node": broken, "pair": 0,
                          "dependents_in_queried": len(deps_q),
                          "dependents_refused": sum(1 for n in deps_q
                                                    if vb[n] == "refused"),
                          "dependents_wrong": sum(1 for n in deps_q
                                                  if vb[n] == "wrong"),
                          "non_dependents": len(non_q),
                          "non_dependents_exact": sum(1 for n in non_q
                                                      if vb[n] == "exact"),
                          "non_dependents_wrong": sum(1 for n in non_q
                                                      if vb[n] == "wrong"),
                          "phase_calls": calls_b,
                          "phase_ms_per_hop": round(seconds_b / calls_b, 3)
                          if calls_b else 0.0},
                "restore": {"digest_match": restored_ok,
                            "queried_exact": t_restore["exact"],
                            "queried_wrong": t_restore["wrong"],
                            "queried_refused": t_restore["refused"]},
            }
            del cb, rows, c
            print(f"   seed {seed} depth {depth}: "
                  f"{n_nodes} concepts / {n_pairs} pairs | z5 exact "
                  f"{tally(verdicts[Z_PRIMARY], graph['queried'])['exact']}"
                  f"/{len(graph['queried'])} | break deps {len(deps_q)} | "
                  f"restore {'ok' if restored_ok else 'MISMATCH'}",
                  flush=True)
        per_seed.append(seed_out)

    ms_per_hop = (hop_seconds_total / hop_calls_total * 1000.0
                  if hop_calls_total else 0.0)

    exact_all = all(pooled[str(d)][str(Z_PRIMARY)]["wrong"] == 0
                    and pooled[str(d)][str(Z_PRIMARY)]["exact"]
                    == pooled[str(d)][str(Z_PRIMARY)]["instance"]
                    for d in DEPTHS)
    break_ok = all(bp["dependent"] > 0
                   and bp["refused"] == bp["dependent"]
                   and bp["wrong"] == 0
                   and bp["non_dep_wrong"] == 0
                   for bp in break_pooled.values())
    wrong_zero = (all(pooled[str(d)][str(z)]["wrong"] == 0
                      for d in DEPTHS for z in (Z_PRIMARY,) + Z_DIAG)
                  and all(bp["wrong"] == 0 and bp["non_dep_wrong"] == 0
                          for bp in break_pooled.values())
                  and all(t["queried_wrong"] == 0 for t in restore_fail)
                  and all(sd["depths"][str(dd)]["restore"]["queried_wrong"] == 0
                          for sd in per_seed for dd in DEPTHS))
    restore_ok = not restore_fail

    checks = {
        "exact_all_depths_at_z5": exact_all,
        "break_dependents_refused_wrong_zero": break_ok,
        "wrong_zero_everywhere": wrong_zero,
        "restore_digest_and_exact": restore_ok,
    }
    result = {
        "gate": "R0",
        "spec": ("specs/clay.md section 6.1 (bar, verbatim) via "
                 "specs/derivation.md section 8.3 (frozen 2026-10-09, "
                 "before this runner existed)"),
        "bars": {"exact_at_every_depth": True,
                 "break_dependents": "100% refused",
                 "wrong": 0,
                 "z_verdict": Z_PRIMARY,
                 "z_diagnostics": list(Z_DIAG),
                 "record": "ms per hop (clay.md's ~37 ms/level is a "
                           "CPU-era reference, not a bar)"},
        "protocol": {"depths": list(DEPTHS), "seeds": list(SEEDS),
                     "queried_per_depth": N_QUERIED, "pool_per_level": POOL,
                     "distractors": N_DISTRACTOR, "pairs_per_recipe": PAIRS,
                     "ops_structure": list(OPS_STRUCTURE),
                     "ops_distractor": list(OPS_DISTRACTOR),
                     "primitives": PRIM_ROWS,
                     "population": "full, never sampled"},
        "env": env,
        "storage": {"pairs_by_depth": {str(d): pooled[str(d)][str(Z_PRIMARY)]
                                       and (N_QUERIED
                                            + POOL * max(d - 1, 0)
                                            + N_DISTRACTOR) * PAIRS
                                       for d in DEPTHS},
                    "flat_pairs_reference": FLAT_PAIRS_REF},
        "per_seed": per_seed,
        "pooled": {str(d): {str(z): pooled[str(d)][str(z)]
                            for z in (Z_PRIMARY,) + Z_DIAG}
                   for d in DEPTHS},
        "break_link": break_pooled,
        "restore_failures": restore_fail,
        "timing": {"decode_calls": hop_calls_total,
                   "decode_seconds": round(hop_seconds_total, 3),
                   "ms_per_hop": round(ms_per_hop, 3),
                   "cold_hops_by_depth": {str(d): 2 ** d - 1
                                          for d in DEPTHS}},
        "checks": checks,
        "PASS": all(checks.values()),
        "elapsed_s": round(time.time() - t0, 1),
    }
    return result


# ------------------------------------------------------------------ print
def _print(r: dict) -> None:
    print(f"\n=== {r['gate']} ===")
    print(f"z verdict {r['bars']['z_verdict']} "
          f"(diagnostics {r['bars']['z_diagnostics']})")
    print(f"{'depth':>6} {'exact':>7} {'refused':>8} {'wrong':>6} "
          f"{'instance':>9}   (z=5.0, pooled 3 seeds)")
    for d in r["protocol"]["depths"]:
        t = r["pooled"][str(d)][str(r["bars"]["z_verdict"])]
        print(f"{d:>6} {t['exact']:>7} {t['refused']:>8} {t['wrong']:>6} "
              f"{t['instance']:>9}")
    print("\ndiagnostics (published, never the verdict):")
    for z in r["bars"]["z_diagnostics"]:
        line = []
        for d in r["protocol"]["depths"]:
            t = r["pooled"][str(d)][str(z)]
            line.append(f"d{d}:{t['exact']}/{t['instance']}"
                        f" w{t['wrong']}")
        print(f"  z={z}: " + "  ".join(line))
    print("\nbreak-link:")
    for d in r["protocol"]["depths"]:
        b = r["break_link"][str(d)]
        print(f"  depth {d}: dependents {b['dependent']} "
              f"refused {b['refused']} wrong {b['wrong']} | "
              f"non-dependents {b['non_dependent']} exact "
              f"{b['non_dep_exact']} wrong {b['non_dep_wrong']}")
    print(f"\ntiming: {r['timing']['decode_calls']} decodes, "
          f"{r['timing']['ms_per_hop']} ms/hop "
          f"(cold hops by depth {r['timing']['cold_hops_by_depth']})")
    print("\nchecks:")
    for k, v in r["checks"].items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}")
    print(f"\nRESULT: {'PASS' if r['PASS'] else 'FAIL'}  "
          f"({r['elapsed_s']} s)")


# ------------------------------------------------------------------ smoke
def smoke() -> bool:
    print("--- smoke: r0_depth plumbing ---")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        mark = "PASS" if cond else "FAIL"
        print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
        ok = ok and bool(cond)
        return bool(cond)

    a1, a2 = atom("x-smoke"), clay.atom("x-smoke")
    check("atom cache identical to clay.atom", bool((a1 == a2).all()))

    check("key namespace differs from row namespace",
          key_atom("r0-s1-Q-0") is not atom("r0-s1-Q-0"))

    g = build_graph(1, 2)
    check("graph: 200 queried + 8 pool + 40 distractors",
          len(g["queried"]) == N_QUERIED and len(g["pool"][1]) == POOL
          and len(g["distractors"]) == N_DISTRACTOR
          and len(g["order"]) == N_QUERIED + POOL + N_DISTRACTOR,
          str(len(g["order"])))

    # depth is exactly d on every path (both targets one level down)
    ok_paths = all(
        g["nodes"][t]["level"] == g["nodes"][n]["level"] - 1
        for n, info in g["nodes"].items() if info["level"] > 0
        for t in info["targets"] if t in g["nodes"])
    check("both targets sit one level down (depth unambiguous)", ok_paths)

    check("queried d=2 reach level 1", all(
        g["nodes"][t]["level"] == 1 for q in g["queried"]
        for t in g["nodes"][q]["targets"]))

    cb, names, index, rows = build_codebook(g["order"])
    check("codebook shape (D, n)", cb.shape == (D, PRIM_ROWS + len(g["order"])),
          str(tuple(cb.shape)))
    check("row order primitives then concepts",
          names[0] == "f:0" and names[PRIM_ROWS] == g["order"][0])
    check("codebook >= 64 entries (5.3 item 8)", len(names) >= 64)

    c = clay.Clay()
    write_all(c, g, index, rows)
    d_main = c.digest()
    check("writes keep counters inside int16",
          int(c.M.abs().max()) <= 32767, str(int(c.M.abs().max())))

    outcomes, calls, secs = probe_all(c, g, cb)
    check("probe returns a winner for every pair",
          calls == len(g["order"])
          and all(len(v) == PAIRS for v in outcomes.values()))

    v50 = evaluate(outcomes, g, index, Z_PRIMARY)
    t = tally(v50, g["queried"])
    check("main phase exact at z=5.0 (fresh clay, low load)",
          t["exact"] == N_QUERIED and t["wrong"] == 0, str(t))

    # collect-once: a stricter bar can only refuse more, never wrong more
    v65 = evaluate(outcomes, g, index, 6.5)
    t65 = tally(v65, g["queried"])
    check("z=6.5 diagnostic never reports a wrong the 5.0 bar missed",
          t65["wrong"] <= t["wrong"], str(t65))

    # break link one level below the queried set
    broken = break_target(g, 2)
    check("break target is pool[1][0] at d=2", broken == g["pool"][1][0])
    erase_pair(c, g, index, rows, broken, 0)
    deps = dependents_of(broken, g)
    deps_q = deps & set(g["queried"])
    check("break has dependents among queried", len(deps_q) > 0,
          str(len(deps_q)))

    ob, cb_calls, _ = probe_all(c, g, cb)
    vb = evaluate(ob, g, index, Z_PRIMARY)
    check("all dependents refuse after a real erase",
          all(vb[n] == "refused" for n in deps_q))
    non_q = set(g["queried"]) - deps
    check("non-dependents stay exact with 0 wrong",
          all(vb[n] == "exact" for n in non_q),
          str(sum(1 for n in non_q if vb[n] != "exact")))

    write_pair(c, g, index, rows, broken, 0)
    check("restore returns M byte-identical", c.digest() == d_main)
    or_, _, _ = probe_all(c, g, cb)
    vr = evaluate(or_, g, index, Z_PRIMARY)
    tr = tally(vr, g["queried"])
    check("restore returns every queried concept exact",
          tr["exact"] == N_QUERIED and tr["wrong"] == 0, str(tr))

    # tally partitions
    check("tally partitions instances",
          t["exact"] + t["refused"] + t["wrong"] == t["instance"])

    # printer survives a FAIL-shaped synthetic result
    synth = {"gate": "R0", "bars": {"z_verdict": 5.0, "z_diagnostics": [6.5]},
             "protocol": {"depths": [1, 2]},
             "pooled": {"1": {"5.0": {"exact": 1, "refused": 1, "wrong": 1,
                                      "instance": 3},
                              "6.5": {"exact": 0, "refused": 3, "wrong": 0,
                                      "instance": 3},
                              "4.5": {"exact": 1, "refused": 1, "wrong": 1,
                                      "instance": 3}},
                        "2": {"5.0": {"exact": 1, "refused": 1, "wrong": 1,
                                      "instance": 3},
                              "6.5": {"exact": 0, "refused": 3, "wrong": 0,
                                      "instance": 3},
                              "4.5": {"exact": 1, "refused": 1, "wrong": 1,
                                      "instance": 3}}},
             "break_link": {"1": {"dependent": 1, "refused": 1, "wrong": 0,
                                  "non_dependent": 2, "non_dep_exact": 2,
                                  "non_dep_wrong": 0},
                            "2": {"dependent": 1, "refused": 1, "wrong": 0,
                                  "non_dependent": 2, "non_dep_exact": 2,
                                  "non_dep_wrong": 0}},
             "timing": {"decode_calls": 1, "ms_per_hop": 1.0,
                        "cold_hops_by_depth": {"1": 1, "2": 3}},
             "checks": {"exact_all_depths_at_z5": False},
             "PASS": False, "elapsed_s": 0.0}
    try:
        _print(synth)
        check("printer survives FAIL-shaped input", True)
    except Exception as exc:                                  # noqa: BLE001
        check("printer survives FAIL-shaped input", False, repr(exc))
    return ok


def main() -> int:
    result = run()
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    ledger.setdefault("goal_gates", {})["R0"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(os.path.join(RESULTS, "r0_depth.json"), "w",
              encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    _print(result)
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())
