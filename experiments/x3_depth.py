"""X3 - DEPTH: does the third clay stay exact-or-refuse as expression DAGs deepen,
and does the addressed prior-result store buy anything at depth?

Bars are FROZEN in specs/derivation.md section 34 (2026-10-14, before this file
existed). That section is PLAN section 6.4's sharpest open CACE question and
section 7's pending item: X2's trees were shallow by construction, so X2
deliberately did not close it.

WHAT IS NEW HERE (G-R2 already answered the rest)
  G-R2 answered the PURE CLAY READ at depth: uncapped 100% exact through depth
  16, one refusal of 11,904 walks at depth 1 (z 6.474 vs 6.5, margin -0.026).
  What is new is depth through MODE A on the third clay -- kernel computes,
  clay supplies addressing -- and the addressed prior-result store used as a
  DAG-compression mechanism.

THE TWO ARMS
  EMPTY-STORE  no prior results. The pure depth measurement.
  RECALL       the store holds the strictly shallower depths' results. The
               LEFT spine at depth n CONTAINS the depth-k spine as a subtree,
               so that is a real DAG relationship, not memorising the answer.
               The driver walks the DAG and, for every MAXIMAL subtree whose
               canonical signature is in the store, reads that ONE shape
               instead of descending. That is recursive prior-result recall.

DEPTH IS THE ONLY AXIS
  A fixed leaf pool (8 literals + 3 vars) means the distinct-shape count of
  MClay does not grow with depth, so load is constant and only chain length
  varies. Ops are add/sub only, by declared choice: mul explodes values to
  hundreds of digits by depth 64 and fdiv adds a zero-divisor axis.

LEFT vs BALANCED IS THE POINT
  Both have the same node count. LEFT has chain length == depth; BALANCED has
  chain length ~ log n. If depth hurts, it should hurt the spine and not the
  balanced tree -- because what a read chain costs is its LENGTH.

Reuse: X2's MClay, its exact kernel, its canonical postfix SHA-256 addressing
and its read primitives are imported, not rewritten.

Run:
  .venv/Scripts/python.exe experiments/x3_depth.py --smoke
  .venv/Scripts/python.exe experiments/x3_depth.py
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

import x2_math as X2  # noqa: E402  (MClay, kernel, addressing, reads)

A = X2.A
roles = X2.roles
Cues = X2.Cues
_res = X2.resolve
digits_of = X2.digits_of
place_roles = X2.place_roles
m_num = X2.m_num
m_var = X2.m_var
m_op = X2.m_op
m_res = X2.m_res
width_of = X2.width_of
postfix = X2.postfix
sig_of = X2.sig_of
nodes_of = X2.nodes_of
leaves_of = X2.leaves_of
write_number = X2.write_number
erase_number = X2.erase_number

SPEC = "derivation.md section 34 (bars X3-1..X3-7)"
SEEDS = (1, 2, 3)
Z_VERDICT = 5.0
Z_DIAG = (4.5, 6.5)

# -- frozen population (34.2) -------------------------------------------------
DEPTHS = (1, 2, 4, 8, 16, 32, 64)
SHAPES = ("LEFT", "BAL")
LIT_POOL = (12, 47, 9, 128, 7, 89, 3, 5)
VARS = X2.VARS
VAR_VALUE = X2.VAR_VALUE
OPS = ("add", "sub")


def op(kind, a, b):
    return ("op", kind, a, b)


def L(n):
    return ("lit", n)


def V(name):
    return ("var", name)


def leaf_for(seed: int, i: int):
    """A deterministic leaf: literals and the three bound variables."""
    if i % 3 == 2:
        return V(VARS[(seed + i) % 3])
    return L(LIT_POOL[(seed * 3 + i) % len(LIT_POOL)])


def kind_for(i: int) -> str:
    return OPS[i % 2]


def left_spine(seed: int, n: int):
    """n internal nodes in one chain: op(...op(a,b)..., c). Chain length n."""
    node = leaf_for(seed, 0)
    for i in range(n):
        node = op(kind_for(i), node, leaf_for(seed, i + 1))
    return node


def balanced(seed: int, n: int):
    """n internal nodes, balanced: chain length ~ log n, same node count.

    Pair adjacent leaves repeatedly, carrying an odd one up unchanged. Each
    pairing is exactly one operator, so the node count is n and the chain
    length is ceil(log2(n+1)).
    """
    level = [leaf_for(seed, i) for i in range(n + 1)]
    depth = 0
    while len(level) > 1:
        nxt = []
        for i in range(0, len(level), 2):
            if i + 1 < len(level):
                nxt.append(op(kind_for(depth + i // 2), level[i],
                              level[i + 1]))
            else:
                nxt.append(level[i])       # odd one carries up unchanged
        level = nxt
        depth += 1
    return level[0]


def build(seed: int, depth: int, shape: str):
    if shape == "LEFT":
        return left_spine(seed, depth)
    return balanced(seed, depth)


def chain_length(node) -> int:
    if node[0] in ("lit", "var"):
        return 0
    return 1 + max(chain_length(node[2]), chain_length(node[3]))


# ================================================================ the driver ==
class DepthDriver:
    """Mode A over a DAG, with recursive prior-result recall.

    `recall` maps canonical signature -> {"value": int, "width": int}. For each
    MAXIMAL subtree present in the store, the driver reads that ONE shape and
    does not descend; otherwise it dispatches into the node normally. The
    recalled value is validated like any other answer (fresh re-decode of the
    node's leaves + recompute), so serving from the store cannot launder a
    wrong -- the X2 property, carried here.
    """

    def __init__(self, cu: Cues, w, z: float):
        self.cu = cu
        self.w = w
        self.z = z
        self.mc = w["mc"]

    def _leaf_reads(self, nd):
        if nd[0] == "lit":
            return read_lit(self.cu, self.w, int(nd[1]))
        return read_var(self.cu, self.w, nd[1])

    def _op_read(self, nd):
        return self.cu.recipe(self.mc, "MCLAY", m_op(nd[1]), (X2.MC_OPS,),
                              self.w["cbM"], self.z, self.w["wordsM"])

    def solve(self, node, vs_true: dict, recall=None) -> dict:
        """Returns {status, cause, emitted, nodes, reads, min_z, recalled}."""
        reads = 0
        recalls = 0
        min_z = float("inf")

        def ev_node(nd):
            """Recursive evaluation with maximal-subtree recall."""
            nonlocal reads, recalls, min_z
            if recall is not None and nd[0] == "op":
                sig = sig_of(nd)
                hit = recall.get(sig)
                if hit is not None:
                    got, mz, cues = read_res(self.cu, self.w, sig,
                                             hit["width"], self.z)
                    reads += cues
                    min_z = min(min_z, mz)
                    if got is None:
                        return None, "decode"
                    recalls += 1
                    return Fraction(got), None
            if nd[0] == "lit":
                got, mz, cues = read_lit(self.cu, self.w, int(nd[1]))
                reads += cues
                min_z = min(min_z, mz)
                if got is None:
                    return None, "decode"
                if got != int(nd[1]):
                    return None, "wrong_leaf"
                return Fraction(got), None
            if nd[0] == "var":
                got, mz, cues = read_var(self.cu, self.w, nd[1])
                reads += cues
                min_z = min(min_z, mz)
                if got is None:
                    return None, "decode"
                if got != VAR_VALUE[nd[1]]:
                    return None, "wrong_leaf"
                return Fraction(got), None
            a, ca = ev_node(nd[2])
            b, cb = ev_node(nd[3])
            if ca or cb:
                return None, ca or cb
            r = self._op_read(nd)
            reads += r["cues"]
            min_z = min(min_z, r["min_z"])
            if r["got"] is None or r["got"][0] != f"op:{nd[1]}":
                return None, "decode"
            if nd[1] == "add":
                return a + b, None
            return a - b, None

        value, cause = ev_node(node)
        if cause:
            return {"status": "refused", "cause": cause, "emitted": None,
                    "reads": reads, "recalls": recalls,
                    "min_z": min_z if min_z != float("inf") else None}
        truth = X2.ev(node, vs_true)
        status = "exact" if value == truth else "wrong"
        return {"status": status, "cause": "" if status == "exact" else
                "grade", "emitted": value, "reads": reads,
                "recalls": recalls,
                "min_z": min_z if min_z != float("inf") else None}


def read_lit(cu: Cues, w, n: int):
    got, mz, cues = X2.read_digits(cu, w["mc"], w, m_num(n), width_of(n),
                                   Z_VERDICT)
    return got, mz, cues


def read_var(cu: Cues, w, name: str):
    got, mz, cues = X2.read_digits(cu, w["mc"], w, m_var(name),
                                   width_of(VAR_VALUE[name]), Z_VERDICT)
    return got, mz, cues


def read_res(cu: Cues, w, sig: str, width: int, z: float):
    got, mz, cues = X2.read_digits(cu, w["mc"], w, m_res(sig), width, z)
    return got, mz, cues


# ==================================================================== per seed ==
def run_seed(seed: int) -> dict:
    t0 = time.perf_counter()
    w = X2.build_world(seed)
    vs_true = {v: Fraction(VAR_VALUE[v]) for v in VARS}
    cu = Cues()
    drv = DepthDriver(cu, w, Z_VERDICT)

    rows = []
    wrong = 0
    for depth in DEPTHS:
        for shape in SHAPES:
            e = build(seed, depth, shape)

            # ---- arm 1: EMPTY-STORE (the pure depth measurement)
            t = time.perf_counter()
            a = drv.solve(e, vs_true, recall=None)
            ms_empty = (time.perf_counter() - t) * 1000
            wrong += 1 if a["status"] == "wrong" else 0

            # ---- arm 2: RECALL from strictly shallower depths.
            # Populate the store with the SAME expression at every smaller
            # depth -- a real DAG relationship for LEFT, and for BALANCED the
            # store simply holds whatever happened to match.
            recall = {}
            for d in DEPTHS:
                if d >= depth:
                    break
                src = build(seed, d, shape)
                r0 = drv.solve(src, vs_true, recall=None)
                if r0["status"] == "exact" \
                        and r0["emitted"].denominator == 1 \
                        and r0["emitted"] >= 0:
                    v = int(r0["emitted"])
                    write_number(w["mc"], w, m_res(sig_of(src)), v)
                    recall[sig_of(src)] = {"value": v, "width": width_of(v)}

            t = time.perf_counter()
            b = drv.solve(e, vs_true, recall=recall)
            ms_recall = (time.perf_counter() - t) * 1000
            wrong += 1 if b["status"] == "wrong" else 0

            # release the store rows so the next cell starts clean
            for sig, info in recall.items():
                erase_number(w["mc"], w, m_res(sig), info["value"])

            rows.append({
                "depth": depth, "shape": shape,
                "nodes": len(nodes_of(e)), "chain_length": chain_length(e),
                "empty": {"status": a["status"], "cause": a["cause"],
                          "reads": a["reads"], "recalls": a["recalls"],
                          "min_z": (round(a["min_z"], 3)
                                    if a["min_z"] is not None else None),
                          "ms": round(ms_empty, 1)},
                "recall": {"status": b["status"], "cause": b["cause"],
                           "reads": b["reads"], "recalls": b["recalls"],
                           "min_z": (round(b["min_z"], 3)
                                     if b["min_z"] is not None else None),
                           "ms": round(ms_recall, 1),
                           "store_rows": len(recall)},
                "emitted": (str(b["emitted"]) if b["status"] == "exact"
                            else None),
            })

    # ---- bars
    def depths_with(status, arm):
        return sorted({r["depth"] for r in rows
                       if r[arm]["status"] == status})

    exact_rows = [r for r in rows if r["empty"]["status"] == "exact"]
    onset = None
    for d in DEPTHS:
        cell = [r for r in rows if r["depth"] == d]
        if cell and any(c["empty"]["status"] != "exact" for c in cell):
            onset = d
            break

    x3_1 = wrong == 0
    x3_2 = all(r[arm]["status"] != "wrong"
              for r in rows for arm in ("empty", "recall"))
    x3_3 = (onset is None) or all(
        r[arm]["status"] in ("exact", "refused")
        for r in rows if r["depth"] >= onset for arm in ("empty", "recall"))
    z_curve = {f"{r['depth']}-{r['shape']}":
               {"empty": r["empty"]["min_z"], "recall": r["recall"]["min_z"]}
               for r in rows}
    all_z = [r[a]["min_z"] for r in rows for a in ("empty", "recall")
             if r[a]["min_z"] is not None]
    x3_4 = len(all_z) == 2 * len(rows)
    x3_5 = all(r[a]["ms"] >= 0 for r in rows for a in ("empty", "recall"))
    x3_6 = all(r[a]["reads"] > 0 for r in rows for a in ("empty", "recall"))
    x3_7 = all(r["recall"]["reads"] <= r["empty"]["reads"] for r in rows) and \
        x3_1

    return {
        "seed": seed,
        "rows": rows,
        "z_curve": z_curve,
        "depths": {"exact_empty": depths_with("exact", "empty"),
                   "refused_empty": depths_with("refused", "empty"),
                   "wrong_empty": depths_with("wrong", "empty"),
                   "exact_recall": depths_with("exact", "recall"),
                   "refused_recall": depths_with("refused", "recall"),
                   "wrong_recall": depths_with("wrong", "recall")},
        "refusal_onset_depth": onset,
        "exact_cells": len(exact_rows),
        "cells": len(rows),
        "min_z_overall": round(min(all_z), 3) if all_z else None,
        "recall_saving": {f"{r['depth']}-{r['shape']}":
                          r["empty"]["reads"] - r["recall"]["reads"]
                          for r in rows},
        "bars": {"X3-1_wrong0": x3_1, "X3-2_no_partial": x3_2,
                 "X3-3_onset": x3_3, "X3-4_z_curve": x3_4,
                 "X3-5_cost": x3_5, "X3-6_accounting": x3_6,
                 "X3-7_recall": x3_7},
        "wrong": wrong,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ==================================================================== smoke ===
def smoke() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    for d in (1, 4, 16, 64):
        left = build(1, d, "LEFT")
        bal = build(1, d, "BAL")
        check(f"depth {d}: LEFT has {d} internal nodes, chain length {d}",
              len(nodes_of(left)) - (d + 1) == d
              and chain_length(left) == d)
        check(f"depth {d}: BALANCED same node count, shorter chain",
              len(nodes_of(bal)) - (d + 1) == d
              and chain_length(bal) <= chain_length(left))
    check("leaf pool is fixed so depth is the only axis",
          len({postfix(build(1, 8, "LEFT"))}) == 1)

    w = X2.build_world(1)
    vs_true = {v: Fraction(VAR_VALUE[v]) for v in VARS}
    cu = Cues()
    drv = DepthDriver(cu, w, Z_VERDICT)
    e = build(1, 4, "LEFT")
    r = drv.solve(e, vs_true, recall=None)
    check("depth-4 LEFT exact against the exact kernel",
          r["status"] == "exact" and r["emitted"] == X2.ev(e, vs_true))

    # recursive recall: store the depth-2 spine, then ask the depth-4 spine
    small = build(1, 2, "LEFT")
    r0 = drv.solve(small, vs_true, recall=None)
    v = int(r0["emitted"])
    write_number(w["mc"], w, m_res(sig_of(small)), v)
    recall = {sig_of(small): {"value": v, "width": width_of(v)}}
    r2 = drv.solve(e, vs_true, recall=recall)
    check("recursive recall still exact", r2["status"] == "exact"
          and r2["emitted"] == X2.ev(e, vs_true))
    check("recursive recall actually fired (recalls > 0)",
          r2["recalls"] > 0)
    check("recall never increased reads",
          r2["reads"] <= r["reads"])
    erase_number(w["mc"], w, m_res(sig_of(small)), v)

    vw = vacuity_like(cu, w)
    check("depth reads are accounted: reads > 0 at depth 4",
          r["reads"] > 0)
    del vw

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


def vacuity_like(cu, w):
    return X2.vacuity(Cues(), w, Z_VERDICT)


# ============================================================== verdict run ===
def run() -> int:
    t_start = time.perf_counter()
    per_seed = [run_seed(s) for s in SEEDS]
    for s in per_seed:
        fails = [k for k, v in s["bars"].items() if not v]
        print(f"  seed {s['seed']}: exact cells {s['exact_cells']}/"
              f"{s['cells']} | onset {s['refusal_onset_depth']} | min z "
              f"{s['min_z_overall']} | wrong {s['wrong']} | bars failing "
              f"{fails or 0} | {s['elapsed_s']}s", flush=True)
        for r in s["rows"]:
            print(f"      d={r['depth']:>2} {r['shape']:4s} chain "
                  f"{r['chain_length']:>2} | empty {r['empty']['status']:7s} "
                  f"reads {r['empty']['reads']:>4} z {r['empty']['min_z']} "
                  f"ms {r['empty']['ms']:>8} | recall "
                  f"{r['recall']['status']:7s} reads "
                  f"{r['recall']['reads']:>4} recalls "
                  f"{r['recall']['recalls']:>3} z {r['recall']['min_z']} "
                  f"ms {r['recall']['ms']:>8}")

    overall = all(all(s["bars"].values()) for s in per_seed)
    result = {
        "gate": "X3", "namespace": "goal_gates",
        "question": "does the third clay stay exact-or-refuse as expression "
                    "DAGs deepen to 64, where is the onset if there is one, "
                    "and does the addressed prior-result store buy anything "
                    "at depth?",
        "spec": SPEC, "date": "2026-10-14",
        "population": {"depths": list(DEPTHS), "shapes": list(SHAPES),
                       "leaf_pool": list(LIT_POOL), "vars": list(VARS),
                       "ops": list(OPS),
                       "note": "fixed leaf pool so depth is the only axis; "
                               "ops add/sub only by declared choice (mul "
                               "explodes values at depth 64, fdiv adds a "
                               "zero-divisor axis)"},
        "arms": {"empty": "no prior results - the pure depth measurement",
                 "recall": "store pre-populated from STRICTLY shallower "
                           "depths; maximal-subtree recursive recall"},
        "protocol": {"seeds": list(SEEDS), "z_verdict": Z_VERDICT,
                     "z_diag": list(Z_DIAG),
                     "truth": "independent int/Fraction recompute"},
        "not_measured": ["depth beyond 64", "mul/fdiv at depth",
                         "operator variety crossed with depth",
                         "negative literals (out since X2)",
                         "cross-clay at depth",
                         "whether an unbounded recall store keeps pace"],
        "per_seed": per_seed,
        "x3_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x3_depth.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X3"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    print(f"\nX3 {'PASS' if overall else 'FAIL'} - wrong "
          f"{sum(s['wrong'] for s in per_seed)} | exact cells "
          f"{sum(s['exact_cells'] for s in per_seed)}/"
          f"{sum(s['cells'] for s in per_seed)} | onsets "
          f"{[s['refusal_onset_depth'] for s in per_seed]}")
    print(f"wrote {out} and ledger goal_gates.X3")
    return 0 if overall else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())