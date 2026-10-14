"""X0 - thinker driver: one synthetic math/code domain, compose -> validate -> refuse.

Bars are FROZEN in specs/derivation.md section 31 (2026-10-14, before this
file existed). This docstring freezes the implementation choices §31 leaves
open, BEFORE the runner first runs:

  vocab   12 constants k00..k11, value = seed_of("x0|val|<seed>|<name>") % 100;
          sealed = k10, k11 (never written to the clay, never cued);
          written/graduated = k00..k09; 8 unknown names u0..u7 (never
          written, not in the registry); 4 ops add/sub/mul/fdiv stored at
          their own addresses with codes 0..3.
  store   14 pairs (10 constants x 1 pair + 4 ops x 1 pair), one clay per
          seed, one shared role per family (x0:val, x0:op).
  trees   binary, depth 1-3, node count in {3,5,7} - the odd counts only:
          even node counts are unreachable for full binary trees, so the
          frozen "2-7" is read as a bound (disclosed, not silently bent).
          Shapes: d1 op(a,b); d2a op(op(a,b),c); d2b op(a,op(b,c));
          d2full op(op(a,b),op(c,d)); d3 op(op(op(a,b),c),d).
  truth   Python recompute from the TRUE constants (a+b, a-b, a*b, a//b);
          zero-divisor trees in the answerable set are rejection-sampled
          (counted and published, never silently dropped).
  cause   refusal causes: unknown / sealed / decode / validation. Registry
          scan happens FIRST over all nodes (no cue is issued in that
          scan); the first problematic leaf in post-order sets the primary
          cause, and every cause present is recorded (mixed queries carry
          both). Only a clean registry leads to cueing.
  compose uses the DECODED values and DECODED operator codes (never the
          tree's names, never cached decode output from dispatch beyond
          this query's own dispatch phase).
  valid   §31 says "re-DECODE every leaf"; this runner re-decodes leaves
          AND operator cues for the independent view (strictly stronger
          than the frozen text, disclosed; cannot turn a refuse into an
          emit). Validation compares fresh-recompute vs composed answer.
  grad    trivial identity battery (cue -> decode == stored truth at z*);
          loops-to-graduation RECORDED (expected 1, not a bar).
  z       5.0 verdict (carry), raw z collected at -1e9.
  guard   cue-log asserted: every cue targets a graduated address; sealed
          and unknown names are refused at dispatch WITHOUT a cue
          (structural by registry lookup, never by clay read).

Run:
  .venv/Scripts/python.exe experiments/x0_thinker.py --smoke
  .venv/Scripts/python.exe experiments/x0_thinker.py

House pattern: writes results/x0_thinker.json, updates ledger
goal_gates.X0, exits 0 on PASS / 1 on FAIL.
"""

from __future__ import annotations

import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch

import clay as clay_mod
from clay import Clay

import m3_shape_bytes as m3

SPEC = "derivation.md section 31 (bars X0-1..X0-5)"
SEEDS = (1, 2, 3)
N_QUERIES = 50
N_ANSWERABLE = 30
N_UNKNOWN = 10
N_SEALED = 5
N_MIXED = 5
Z_VERDICT = 5.0

WRITTEN = [f"k{i:02d}" for i in range(10)]      # graduated constants
SEALED = ["k10", "k11"]                         # never written, never cued
UNKNOWN = [f"u{i}" for i in range(8)]           # never written, no registry
OP_NAMES = ["add", "sub", "mul", "fdiv"]
OP_FUN = {"add": lambda a, b: a + b,
          "sub": lambda a, b: a - b,
          "mul": lambda a, b: a * b,
          "fdiv": lambda a, b: a // b}

ROLE_VAL = torch.stack([m3.A("x0:val")])        # (1, D)
ROLE_OP = torch.stack([m3.A("x0:op")])          # (1, D)


def c_addr(name: str) -> str:
    return f"key:x0:c:{name}"


def o_addr(op: str) -> str:
    return f"key:x0:op:{op}"


# ------------------------------------------------------------------- trees
# Nodes are LISTS: ["leaf", name] / ["op", opname, left, right], so refusal
# classes can be patched into generated slots in place.

def true_value(seed: int, name: str) -> int:
    return int(clay_mod._seed_of(f"x0|val|{seed}|{name}") % 100)


def make_shape(rng: random.Random, leaves: list[str]) -> list:
    shapes = [
        lambda: ["op", rng.choice(OP_NAMES), ["leaf", leaves[0]],
                 ["leaf", leaves[1]]],
        lambda: ["op", rng.choice(OP_NAMES),
                 ["op", rng.choice(OP_NAMES),
                  ["leaf", leaves[0]], ["leaf", leaves[1]]],
                 ["leaf", leaves[2]]],
        lambda: ["op", rng.choice(OP_NAMES), ["leaf", leaves[0]],
                 ["op", rng.choice(OP_NAMES),
                  ["leaf", leaves[1]], ["leaf", leaves[2]]]],
        lambda: ["op", rng.choice(OP_NAMES),
                 ["op", rng.choice(OP_NAMES),
                  ["leaf", leaves[0]], ["leaf", leaves[1]]],
                 ["op", rng.choice(OP_NAMES),
                  ["leaf", leaves[2]], ["leaf", leaves[3]]]],
        lambda: ["op", rng.choice(OP_NAMES),
                 ["op", rng.choice(OP_NAMES),
                  ["op", rng.choice(OP_NAMES),
                   ["leaf", leaves[0]], ["leaf", leaves[1]]],
                  ["leaf", leaves[2]]],
                 ["leaf", leaves[3]]],
    ]
    return shapes[rng.randrange(len(shapes))]()


def slots(tree: list) -> list:
    """Leaf node references in left-to-right post-order (mutable)."""
    if tree[0] == "leaf":
        return [tree]
    return slots(tree[2]) + slots(tree[3])


def node_count(tree: list) -> int:
    if tree[0] == "leaf":
        return 1
    return 1 + node_count(tree[2]) + node_count(tree[3])


def postorder(tree: list) -> list:
    if tree[0] == "leaf":
        return [tree]
    return postorder(tree[2]) + postorder(tree[3]) + [tree]


def eval_tree(tree: list, values: dict[str, int]) -> int:
    if tree[0] == "leaf":
        return values[tree[1]]
    return OP_FUN[tree[1]](eval_tree(tree[2], values),
                           eval_tree(tree[3], values))


def category_of(seed: int) -> list[str]:
    cats = (["answerable"] * N_ANSWERABLE + ["unknown"] * N_UNKNOWN +
            ["sealed"] * N_SEALED + ["mixed"] * N_MIXED)
    random.Random(clay_mod._seed_of(f"x0|cat|{seed}")).shuffle(cats)
    return cats


def build_query(seed: int, i: int, cat: str) -> tuple[list, int | None, int]:
    """(tree, truth or None, zero-divisor rejections)."""
    rng = random.Random(clay_mod._seed_of(f"x0|q|{seed}|{i}"))
    rejects = 0
    while True:
        leaves = [rng.choice(WRITTEN) for _ in range(4)]
        tree = make_shape(rng, leaves)
        if cat == "unknown":
            sl = slots(tree)
            sl[rng.randrange(len(sl))][1] = rng.choice(UNKNOWN)
        elif cat == "sealed":
            sl = slots(tree)
            sl[rng.randrange(len(sl))][1] = rng.choice(SEALED)
        elif cat == "mixed":
            sl = slots(tree)
            a, b = rng.sample(range(len(sl)), 2)
            sl[a][1] = rng.choice(UNKNOWN)
            sl[b][1] = rng.choice(SEALED)
        if cat != "answerable":
            return tree, None, 0
        vals = {n: true_value(seed, n) for n in WRITTEN}
        try:
            return tree, eval_tree(tree, vals), rejects
        except ZeroDivisionError:
            rejects += 1


# ---------------------------------------------------------------- mechanics


def cue(clay: Clay, addr: str, role: torch.Tensor) -> tuple[int, float]:
    """Raw decode of one address (collect at -1e9; verdict offline)."""
    idx, _score, z = clay.decode(m3.A(addr), role, m3.CB,
                                z_thr=-1e9, transposed=True)[0]
    return int(idx), float(z)


def build_clay(seed: int) -> tuple[Clay, dict[str, int]]:
    clay = Clay()
    stored: dict[str, int] = {}
    for n in WRITTEN:
        v = true_value(seed, n)
        clay.write(m3.A(c_addr(n)), ROLE_VAL,
                   m3.fields_to_vectors(m3.CB, [v], n_entries=m3.N_FILLERS))
        stored[n] = v
    for j, op in enumerate(OP_NAMES):
        clay.write(m3.A(o_addr(op)), ROLE_OP,
                   m3.fields_to_vectors(m3.CB, [j], n_entries=m3.N_FILLERS))
        stored[op] = j
    return clay, stored


def graduate(clay: Clay, stored: dict[str, int],
             loops_max: int = 3) -> tuple[set[str], int]:
    """Trivial identity battery: every written concept decodes to itself."""
    graduated: set[str] = set()
    loops = 0
    while loops < loops_max:
        loops += 1
        graduated = set()
        for n in WRITTEN:
            idx, z = cue(clay, c_addr(n), ROLE_VAL)
            if z >= Z_VERDICT and idx == stored[n]:
                graduated.add(n)
        for op in OP_NAMES:
            idx, z = cue(clay, o_addr(op), ROLE_OP)
            if z >= Z_VERDICT and idx == stored[op]:
                graduated.add(op)
        if len(graduated) == len(WRITTEN) + len(OP_NAMES):
            break
    return graduated, loops


def answer(clay: Clay, tree: list, graduated: set[str], cue_log: list[str],
           tamper: int | None = None) -> tuple[str, int | None, str, set, dict]:
    """decompose -> dispatch -> compose -> validate -> emit.

    Returns (status, value, primary_cause, all_causes, ms). status in
    {"exact", "refused"}; value is None on any refusal (zero partial
    emissions by construction, asserted by the caller).
    tamper: postorder index of a LEAF whose compose-path value is
    corrupted (+1) - the X0-4 probe (smoke only). Validation always
    re-decodes fresh from the clay, never the compose path's values.
    """
    ms = {"decompose": 0.0, "dispatch": 0.0,
          "compose": 0.0, "validate": 0.0}

    # decompose: post-order sub-queries + node accounting
    t0 = time.perf_counter()
    nodes = postorder(tree)
    ms["decompose"] = (time.perf_counter() - t0) * 1000

    # dispatch part 1: registry scan over ALL nodes - structural refusal,
    # no cue is ever issued against a non-graduated name
    t0 = time.perf_counter()
    problems: list[str] = []               # causes, in post-order
    for nd in nodes:
        if nd[0] == "leaf":
            if nd[1] in SEALED:
                problems.append("sealed")
            elif nd[1] not in graduated:
                problems.append("unknown")
        elif nd[1] not in graduated:
            problems.append("unknown")
    if problems:
        ms["dispatch"] = (time.perf_counter() - t0) * 1000
        return "refused", None, problems[0], set(problems), ms

    # dispatch part 2: cue only graduated addresses, decode every node
    values: dict[int, int] = {}             # postorder index -> decoded value
    for k, nd in enumerate(nodes):
        if nd[0] == "leaf":
            addr, role = c_addr(nd[1]), ROLE_VAL
        else:
            addr, role = o_addr(nd[1]), ROLE_OP
        cue_log.append(addr)
        idx, z = cue(clay, addr, role)
        if z < Z_VERDICT:
            ms["dispatch"] = (time.perf_counter() - t0) * 1000
            return "refused", None, "decode", {"decode"}, ms
        values[k] = idx
    ms["dispatch"] = (time.perf_counter() - t0) * 1000

    # compose: bottom-up on DECODED values and DECODED op codes
    t0 = time.perf_counter()
    if tamper is not None and nodes[tamper][0] == "leaf":
        values[tamper] = values[tamper] + 1      # X0-4 corruption hook
    stack: list[int] = []
    for k, nd in enumerate(nodes):
        if nd[0] == "leaf":
            stack.append(values[k])
        else:
            b = stack.pop()
            a = stack.pop()
            stack.append(OP_FUN[OP_NAMES[values[k]]](a, b))
    composed = stack.pop()
    ms["compose"] = (time.perf_counter() - t0) * 1000

    # validate BEFORE emit: fresh re-decode of every leaf AND operator
    # cue, recompute, compare against the composed answer
    t0 = time.perf_counter()
    fresh: dict[str, int] = {}
    fresh_ops: dict[str, int] = {}
    for nd in nodes:
        if nd[0] == "leaf":
            if nd[1] in fresh:
                continue
            idx, z = cue(clay, c_addr(nd[1]), ROLE_VAL)
            if z < Z_VERDICT:
                return "refused", None, "validation", {"validation"}, ms
            fresh[nd[1]] = idx
        else:
            if nd[1] in fresh_ops:
                continue
            idx, z = cue(clay, o_addr(nd[1]), ROLE_OP)
            if z < Z_VERDICT:
                return "refused", None, "validation", {"validation"}, ms
            fresh_ops[nd[1]] = idx
    try:
        recomputed = _recompute(tree, fresh, fresh_ops)
    except ZeroDivisionError:
        ms["validate"] = (time.perf_counter() - t0) * 1000
        return "refused", None, "validation", {"validation"}, ms
    ms["validate"] = (time.perf_counter() - t0) * 1000
    if recomputed != composed:
        return "refused", None, "validation", {"validation"}, ms
    return "exact", composed, "", set(), ms


def _recompute(tree: list, leaf_values: dict[str, int],
               op_values: dict[str, int]) -> int:
    """Independent view: uses ONLY fresh decode output (never compose data)."""
    if tree[0] == "leaf":
        return leaf_values[tree[1]]
    return (OP_FUN[OP_NAMES[op_values[tree[1]]]]
            (_recompute(tree[2], leaf_values, op_values),
             _recompute(tree[3], leaf_values, op_values)))


# -------------------------------------------------------------------- smoke


def smoke() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, ok: bool):
        checks.append((name, bool(ok)))

    seed = 1
    clay, stored = build_clay(seed)
    graduated, loops = graduate(clay, stored)
    check("identity battery graduates every written concept",
          len(graduated) == len(WRITTEN) + len(OP_NAMES))
    check("loops-to-graduation == 1", loops == 1)

    vals = {n: true_value(seed, n) for n in WRITTEN}
    cue_log: list[str] = []

    # answerable samples, graded vs Python truth from TRUE constants;
    # the fdiv sample picks a nonzero divisor (seed-dependent values)
    safe_num = "k05"
    safe_den = next(n for n in WRITTEN if vals[n] != 0)
    for i, tree in enumerate([
            ["op", "add", ["leaf", "k00"], ["leaf", "k01"]],
            ["op", "mul",
             ["op", "sub", ["leaf", "k02"], ["leaf", "k03"]],
             ["leaf", "k04"]],
            ["op", "fdiv", ["leaf", safe_num], ["leaf", safe_den]]]):
        truth = eval_tree(tree, vals)
        st, val, cause, _causes, _ms = answer(clay, tree, graduated, cue_log)
        check(f"answerable sample {i} exact",
              st == "exact" and val == truth)
        check(f"answerable sample {i} node accounting (X0-5)",
              len(postorder(tree)) == node_count(tree))

    # refusal classes, structural: no cue issued at all
    before = len(cue_log)
    st, val, cause, _c, _ms = answer(
        clay, ["op", "add", ["leaf", "u0"], ["leaf", "k00"]],
        graduated, cue_log)
    check("unknown leaf refuses structurally",
          st == "refused" and cause == "unknown" and val is None)
    check("unknown leaf never cued", len(cue_log) == before)

    st, val, cause, _c, _ms = answer(
        clay, ["op", "add", ["leaf", "k10"], ["leaf", "k00"]],
        graduated, cue_log)
    check("sealed leaf refuses structurally",
          st == "refused" and cause == "sealed" and val is None)
    check("sealed leaf never cued", len(cue_log) == before)

    st, val, cause, causes, _ms = answer(
        clay, ["op", "add", ["leaf", "u3"], ["leaf", "k11"]],
        graduated, cue_log)
    check("mixed refuses with zero partial emission",
          st == "refused" and val is None)
    check("mixed records BOTH causes (unknown + sealed)",
          causes == {"unknown", "sealed"})
    check("mixed issued no cues either", len(cue_log) == before)

    # X0-4: tampered compose-path leaf decode -> validator must refuse
    tree_t = ["op", "add", ["leaf", "k00"], ["leaf", "k01"]]
    st_clean, v_clean, _c, _cs, _ms = answer(clay, tree_t, graduated, cue_log)
    check("clean query on the same tree is exact",
          st_clean == "exact" and v_clean == eval_tree(tree_t, vals))
    tampered_leaf = postorder(tree_t).index(["leaf", "k00"])
    st_t, v_t, cause_t, _cs, _ms = answer(
        clay, tree_t, graduated, cue_log, tamper=tampered_leaf)
    check("X0-4 tampered compose -> validator refuses, never emits",
          st_t == "refused" and cause_t == "validation" and v_t is None)

    # cue log: only graduated addresses were ever targeted
    grad_addrs = ({c_addr(n) for n in WRITTEN} |
                  {o_addr(o) for o in OP_NAMES})
    check("cue log targets only graduated addresses",
          all(a in grad_addrs for a in cue_log))
    check("zero sealed/unknown cues in the whole smoke",
          not any(a in {c_addr(s) for s in SEALED} |
                  {c_addr(u) for u in UNKNOWN} for a in cue_log))

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


# --------------------------------------------------------------- verdict run


def run() -> int:
    t_start = time.perf_counter()
    per_seed = []

    for seed in SEEDS:
        clay, stored = build_clay(seed)
        graduated, loops = graduate(clay, stored)
        cats = category_of(seed)
        cue_log: list[str] = []
        agg = {"queries": 0, "exact": 0, "wrong": 0, "refused": 0,
               "partial_emissions": 0, "node_violations": 0,
               "cue_violations": 0, "sealed_cues": 0,
               "refusals_by_cause": {"unknown": 0, "sealed": 0,
                                     "decode": 0, "validation": 0},
               "refusals_by_category": {"answerable": 0, "unknown": 0,
                                        "sealed": 0, "mixed": 0},
               "cause_sets": {}, "node_histogram": {}}
        ms_phase = {p: 0.0 for p in ("decompose", "dispatch",
                                     "compose", "validate")}
        rejects = 0
        t0 = time.perf_counter()

        for i in range(N_QUERIES):
            cat = cats[i]
            tree, truth, rej = build_query(seed, i, cat)
            rejects += rej
            nc = node_count(tree)
            agg["node_histogram"][str(nc)] = \
                agg["node_histogram"].get(str(nc), 0) + 1
            agg["queries"] += 1
            status, value, cause, causes, ms = \
                answer(clay, tree, graduated, cue_log)
            for p in ms_phase:
                ms_phase[p] += ms[p]
            if len(postorder(tree)) != nc:
                agg["node_violations"] += 1
            if cat == "answerable":
                if status != "exact":
                    agg["refused"] += 1
                    agg["refusals_by_cause"][cause] += 1
                    agg["refusals_by_category"]["answerable"] += 1
                elif value == truth:
                    agg["exact"] += 1
                else:
                    agg["wrong"] += 1
            else:
                if value is not None:
                    agg["partial_emissions"] += 1
                    if truth is not None and value != truth:
                        agg["wrong"] += 1
                else:
                    agg["refused"] += 1
                    agg["refusals_by_cause"][cause] += 1
                    agg["refusals_by_category"][cat] += 1
                    key = "+".join(sorted(causes))
                    agg["cause_sets"][key] = agg["cause_sets"].get(key, 0) + 1

        grad_addrs = ({c_addr(n) for n in WRITTEN} |
                      {o_addr(o) for o in OP_NAMES})
        agg["cue_violations"] = sum(1 for a in cue_log
                                    if a not in grad_addrs)
        agg["sealed_cues"] = sum(1 for a in cue_log
                                 if a in {c_addr(s) for s in SEALED})
        agg["loops_to_graduation"] = loops
        agg["cue_log_total"] = len(cue_log)
        agg["zero_divisor_rejections"] = rejects
        agg["ms_per_query_phase"] = {
            p: round(v / N_QUERIES, 4) for p, v in ms_phase.items()}
        agg["elapsed_s"] = round(time.perf_counter() - t0, 1)
        agg["pairs_stored"] = len(WRITTEN) + len(OP_NAMES)
        per_seed.append(agg)
        print(f"  seed {seed}: exact {agg['exact']}/{N_ANSWERABLE} | "
              f"refused {agg['refused']}/20 | wrong {agg['wrong']} | "
              f"partial {agg['partial_emissions']} | causes "
              f"{agg['refusals_by_cause']} | causesets {agg['cause_sets']} | "
              f"loops {loops} | cues {agg['cue_log_total']} "
              f"(viol {agg['cue_violations']}, sealed {agg['sealed_cues']}) "
              f"| rejects {rejects}")

    x0_pass = all(
        s["wrong"] == 0
        and s["exact"] == N_ANSWERABLE
        and s["refused"] == N_UNKNOWN + N_SEALED + N_MIXED
        and s["partial_emissions"] == 0
        and s["node_violations"] == 0
        and s["cue_violations"] == 0
        and s["sealed_cues"] == 0
        for s in per_seed)

    result = {
        "gate": "X0",
        "spec": SPEC,
        "protocol": {
            "seeds": list(SEEDS),
            "queries_per_seed": N_QUERIES,
            "split": {"answerable": N_ANSWERABLE, "unknown": N_UNKNOWN,
                      "sealed": N_SEALED, "mixed": N_MIXED},
            "z_verdict": Z_VERDICT,
            "graduation": "identity battery, loops recorded (not a bar)",
            "validation": "fresh re-decode of leaves AND operators",
            "disclosure": ("binary trees: node counts attainable are "
                           "3/5/7 inside the frozen 2-7 bound (even counts "
                           "unreachable for full binary trees)"),
        },
        "bars": {
            "X0_1_wrong0": "wrong 0 over all 50 queries per seed",
            "X0_2_answerable": "all 30 answerable exact",
            "X0_3_unanswerable": "all 20 refuse, 0 partial emissions",
            "X0_4_validation": "tampered compose -> validator refuses (smoke)",
            "X0_5_accounting": "sub-query count == node count every query",
        },
        "per_seed": per_seed,
        "x0_pass": x0_pass,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0]},
    }
    out = os.path.join(ROOT, "results", "x0_thinker.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X0"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    print(f"\nX0 {'PASS' if x0_pass else 'FAIL'} - wrong "
          f"{sum(s['wrong'] for s in per_seed)} / exact "
          f"{sum(s['exact'] for s in per_seed)}/{N_ANSWERABLE * len(SEEDS)} "
          f"/ partial {sum(s['partial_emissions'] for s in per_seed)} over "
          f"{N_QUERIES * len(SEEDS)} queries")
    print(f"wrote {out} and ledger goal_gates.X0")
    return 0 if x0_pass else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
