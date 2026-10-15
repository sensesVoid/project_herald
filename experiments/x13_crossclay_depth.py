"""X13 - CROSS-CLAY AT DEPTH: the depth ladder under the frozen GAP-9
handoff rule. Does exact-or-refuse hold at depth when reads must CROSS a
clay boundary, and does the spine saving survive the hop cost?

Bars are FROZEN in specs/derivation.md section 46 (2026-10-15, before this
file existed; one pre-runner amendment in 46.7: F2's store population is
X3's policy verbatim so LOCAL-RECALL IS X3's arm). PLAN section 7's open
row; named out in the honesty lists of X3, X8, X10, X11 and X12.

FAMILIES (46.2) -- both on X3's cells {16, 32, 64} x {LEFT, BAL}
  F1  leaf/value crossings: every leaf read goes
      R recipe `x13v:<value>` -> decode the `mval:<value>` NAME ->
      `handoff(name, m_reg)` -> read the digits in M. Operators stay
      M-side (L->M operator bridging at depth is declared out, 46.5).
  F2  the prior-result store crosses: a recall hit resolves
      R recipe `x13res:<sig>` -> decode `mres:<sig>` -> handoff ->
      M's `mc:res:<sig>` read (X3's read_res).

FOUR ARMS PER CELL (46.2)
  DIRECT          X3's driver, no store                 -- ANCHOR to X3
  CROSSED         X13 driver, leaves cross, no store
  LOCAL-RECALL    X3's driver + X3's store policy       -- ANCHOR to X3
  CROSSED-RECALL  X13 driver, direct leaves, hits resolve through R

WHAT IS IMPORTED (46.1, not reinvented)
  X1: the handoff rule (a) -- only a NAME crosses,
      handoff(str, target_reg) -> str, resolved in the target's own
      registry; the string-tuple hop log.
  X2: the three-clay world (L/R/M codebooks >= 64, R's `r2m` bridge
      rows, `m_reg`), the crossing shape of run_three_clay, MClay
      reads, canonical addressing, the exact kernel.
  X3: the ladder, DepthDriver, leaf pool, populate policy verbatim
      (skip non-integral/negative, counts published), ledger rows as
      the ANCHOR.

WHAT IS NEW -- the only three additions 46.1 declares
  1. the `x13v:` leaf-value bridge set (8 rows in RCLAY) + m_reg
     extension `mval:<value> -> mc:num:<value>` (5/12/47 keep X2's
     m_val mapping); R's codebook gains the mval/mres names it lacks;
  2. the `x13res:` store bridge rows (written with each stored result,
     erased with it) + m_reg extension `mres:<sig> -> mc:res:<sig>`;
  3. the crossing-bypass smoke mutation: crossing off must make CROSSED
     reads == DIRECT reads (the crossing is what the crossed arm pays
     for); non-flipping = the gate does not run.

Run:
  .venv/Scripts/python.exe experiments/x13_crossclay_depth.py --smoke
  .venv/Scripts/python.exe experiments/x13_crossclay_depth.py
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

import x2_math as X2  # noqa: E402  (world, m_reg shape, reads, kernel)
import x3_depth as X3  # noqa: E402  (ladder, driver, populate policy)

A = X2.A
roles = X2.roles
Cues = X2.Cues
handoff = X2.handoff
read_digits = X2.read_digits
width_of = X2.width_of
write_number = X2.write_number
erase_number = X2.erase_number
m_num = X2.m_num
m_val = X2.m_val
m_op = X2.m_op
m_res = X2.m_res
sig_of = X3.sig_of
build = X3.build
DepthDriver = X3.DepthDriver
read_lit = X3.read_lit
read_var = X3.read_var
VAR_VALUE = X3.VAR_VALUE
Z_VERDICT = X3.Z_VERDICT
Z_DIAG = X3.Z_DIAG

X1 = X2.X1
SYM_FOR_OP = X2.SYM_FOR_OP
OP_NAMES = X2.OP_NAMES
MC_WORDS = X2.MC_WORDS
TOP_FOR_VAL = X2.TOP_FOR_VAL

SPEC = "derivation.md section 46 (bars X13-1..X13-9)"
SEEDS = (1, 2, 3)
DEPTHS = (16, 32, 64)
SHAPES = ("LEFT", "BAL")
CLAIM_CELL = (64, "LEFT")

# -- frozen population (46.1) -------------------------------------------------
# X3's leaf pool: LIT_POOL (8 values) + VAR_VALUE {7, 12, 47}
POOL_VALUES = tuple(sorted({int(x) for x in X3.LIT_POOL} |
                           {VAR_VALUE[v] for v in X3.VARS}))
SEAM_VALUE = 128          # F1's frozen seam value (must occur: rule 9)
VACUITY_N = 6
DECLARED_CAUSES = {"decode", "wrong_leaf", "bridge_read", "unknown_target",
                   "missing_sign", "wrong_sign"}
R2M = "x1r:r2m"           # the role X2's bridge rows already use


def x13v_key(v: int) -> str:
    return f"x13v:{v}"


def x13res_key(sig: str) -> str:
    return f"x13res:{sig}"


# ====================================================== the world (46.1) ====
def store_sigs(seed: int) -> list:
    """Every mres name F2 needs, known BEFORE the build (deterministic
    builders): X3's populate populates each cell from X3's FULL shallower
    ladder (1, 2, 4, 8, 16, 32), so every one of those sigs can land in a
    store at some cell, in either shape. The count is published in the
    artifact."""
    out = []
    for shape in SHAPES:
        for d in X3.DEPTHS:
            if d >= max(DEPTHS):
                break
            out.append(sig_of(build(seed, d, shape)))
    return sorted(set(out))


def build_world_x13(seed: int) -> dict:
    """X2's build_world composition with R's codebook extended by the
    names F1/F2 need (mval for the pool, mres for the store set) BEFORE
    R's clay is built, plus X13's bridge rows and m_reg."""
    w1 = X1.build_world(seed)
    w1["wordsL"] = tuple(list(w1["wordsL"]) + list(SYM_FOR_OP.values()))
    w1["rowsL"], w1["cbL"], w1["idxL"] = X1.build_codebook(w1["wordsL"],
                                                            "x1l")
    need = ([f"mval:{n}" for _t, n in TOP_FOR_VAL]
            + [f"mval:{v}" for v in POOL_VALUES]
            + [f"mres:{s}" for s in store_sigs(seed)])
    wordsR = list(w1["wordsR"])
    for n in need:
        if n not in wordsR:
            wordsR.append(n)
    w1["wordsR"] = tuple(wordsR)
    w1["rowsR"], w1["cbR"], w1["idxR"] = X1.build_codebook(w1["wordsR"],
                                                            "x1r")

    rowsM, cbM, idxM = X1.build_codebook(MC_WORDS, "x2m")
    mc, ms, mp = X2.build_mclay(rowsM, idxM)
    lc, ls, lp, bridge_reg = X2.build_lclay_with_bridge(w1)
    rc, rs, rp = X1.build_rclay(w1)
    X2.add_r2m_rows(rc, w1)
    rs += 3
    rp += 3

    # X13's leaf-value bridge rows (F1)
    for v in POOL_VALUES:
        rc.write(A(x13v_key(v)), roles(R2M),
                 torch.stack([w1["rowsR"][w1["idxR"][f"mval:{v}"]]]))
        rs += 1
        rp += 1

    m_reg = ({SYM_FOR_OP[o]: m_op(o) for o in OP_NAMES}
             | {f"mval:{n}": m_val(n) for _t, n in TOP_FOR_VAL}
             | {f"mval:{v}": m_num(v) for v in POOL_VALUES
                if v not in {_t for _t, _n in TOP_FOR_VAL}}
             | {f"mres:{s}": m_res(s) for s in store_sigs(seed)})

    return {
        "w1": w1, "rowsM": rowsM, "cbM": cbM, "idxM": idxM,
        "wordsM": MC_WORDS, "mc": mc, "lc": lc, "rc": rc,
        "store": {"M": (ms, mp), "L": (ls, lp), "R": (rs, rp)},
        "bridge_reg": bridge_reg, "m_reg": m_reg,
        "grad_vars": set(X3.VARS), "grad_ops": set(OP_NAMES),
        "grad_lits": {str(n) for n in X2.NUMS},
    }


# ======================================================== the driver ========
class CrossDriver(DepthDriver):
    """X3's DepthDriver.solve shape with two declared switches:
    `cross_leaves` (F1) and `cross_recall` (F2). Hops are logged as
    (source, target, name, address) string tuples (46.7)."""

    def __init__(self, cu, w, z: float):
        super().__init__(cu, w, z)
        self.w1 = w["w1"]
        self.rc = w["rc"]
        self.m_reg = w["m_reg"]
        self.hops: list = []

    def _crossed_leaf(self, nd, reads):
        """R bridge row -> NAME -> handoff -> M digit read. Returns
        (value | None, cause)."""
        expected = int(nd[1]) if nd[0] == "lit" else VAR_VALUE[nd[1]]
        r = self.cu.recipe(self.rc, "RCLAY", x13v_key(expected), (R2M,),
                           self.w1["cbR"], self.z, self.w1["wordsR"])
        reads += r["cues"]
        if r["got"] is None:
            return None, "bridge_read", reads
        name = r["got"][0]
        if name != f"mval:{expected}":
            return None, "wrong_leaf", reads
        if name not in self.m_reg:
            return None, "unknown_target", reads
        target = handoff(name, self.m_reg)
        self.hops.append(("RCLAY", "MCLAY", name, target))
        got, mz, cues = read_digits(self.cu, self.w["mc"], self.w, target,
                                    width_of(expected), Z_VERDICT)
        reads += cues
        if got is None:
            return None, "decode", reads
        if got != expected:
            return None, "wrong_leaf", reads
        return got, "", reads

    def solve(self, node, vs_true: dict, recall=None,
              cross_leaves: bool = False,
              cross_recall: bool = False) -> dict:
        reads = 0
        recalls = 0
        min_z = float("inf")
        self.hops = []

        def ev_node(nd):
            nonlocal reads, recalls, min_z
            if recall is not None and cross_recall and nd[0] == "op":
                sig = sig_of(nd)
                hit = recall.get(sig)
                if hit is not None:
                    # F2: resolve through R's res bridge, then read in M
                    r = self.cu.recipe(self.rc, "RCLAY", x13res_key(sig),
                                       (R2M,), self.w1["cbR"], self.z,
                                       self.w1["wordsR"])
                    reads += r["cues"]
                    if r["got"] is None:
                        return None, "bridge_read"
                    name = r["got"][0]
                    if name != f"mres:{sig}":
                        return None, "wrong_leaf"
                    if name not in self.m_reg:
                        return None, "unknown_target"
                    target = handoff(name, self.m_reg)
                    self.hops.append(("RCLAY", "MCLAY", name, target))
                    got, mz, cues = read_digits(self.cu, self.w["mc"],
                                                self.w, target,
                                                hit["width"], self.z)
                    reads += cues
                    min_z = min(min_z, mz)
                    if got is None:
                        return None, "decode"
                    recalls += 1
                    return Fraction(got), None
            if nd[0] == "lit" or nd[0] == "var":
                if cross_leaves:
                    val, cause, reads = self._crossed_leaf(nd, reads)
                    if val is None:
                        return None, cause
                    return Fraction(val), None
                if nd[0] == "lit":
                    got, mz, cues = read_lit(self.cu, self.w,
                                             int(nd[1]))
                else:
                    got, mz, cues = read_var(self.cu, self.w, nd[1])
                reads += cues
                min_z = min(min_z, mz)
                if got is None:
                    return None, "decode"
                exp = int(nd[1]) if nd[0] == "lit" else VAR_VALUE[nd[1]]
                if got != exp:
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
        hops = list(self.hops)
        if cause:
            return {"status": "refused", "cause": cause, "emitted": None,
                    "reads": reads, "recalls": recalls, "hops": hops,
                    "min_z": min_z if min_z != float("inf") else None}
        truth = X2.ev(node, vs_true)
        status = "exact" if value == truth else "wrong"
        return {"status": status, "cause": "" if status == "exact" else
                "grade", "emitted": value, "reads": reads,
                "recalls": recalls, "hops": hops,
                "min_z": min_z if min_z != float("inf") else None}


# ============================================================ store (46.2) ==
def populate_store(drv3, w, vs_true, seed, depth, shape, stats) -> dict:
    """X3's populate policy verbatim: strictly-shallower same-shape
    results, skip non-integral/negative (counts published); each stored
    row gets an R res-bridge row written with it."""
    recall = {}
    rc = w["rc"]
    rowsR, idxR = w["w1"]["rowsR"], w["w1"]["idxR"]
    for d2 in X3.DEPTHS:  # X3's ladder verbatim, not the gate's: the
        if d2 >= depth:   # anchor REQUIRES X3's own source set per cell
            break
        src = build(seed, d2, shape)
        r0 = drv3.solve(src, vs_true, recall=None)
        stats["solves"] += 1
        if r0["status"] != "exact":
            stats["skips"][r0["cause"] or r0["status"]] = \
                stats["skips"].get(r0["cause"] or r0["status"], 0) + 1
            continue
        if r0["emitted"].denominator != 1:
            stats["skips"]["non_integral"] = \
                stats["skips"].get("non_integral", 0) + 1
            continue
        if r0["emitted"] < 0:
            stats["skips"]["negative"] = \
                stats["skips"].get("negative", 0) + 1
            continue
        v = int(r0["emitted"])
        sig = sig_of(src)
        write_number(w["mc"], w, m_res(sig), v)
        rc.write(A(x13res_key(sig)), roles(R2M),
                 torch.stack([rowsR[idxR[f"mres:{sig}"]]]))
        recall[sig] = {"value": v, "width": width_of(v)}
    return recall


def erase_store(w, recall):
    rc = w["rc"]
    rowsR, idxR = w["w1"]["rowsR"], w["w1"]["idxR"]
    for sig, info in recall.items():
        erase_number(w["mc"], w, m_res(sig), info["value"])
        rc.erase(A(x13res_key(sig)), roles(R2M),
                 torch.stack([rowsR[idxR[f"mres:{sig}"]]]))


def _new_stats() -> dict:
    return {"solves": 0, "skips": {}}


# ================================================================== probes ===
def leaf_count(node, value: int) -> int:
    if node[0] in ("lit", "var"):
        exp = int(node[1]) if node[0] == "lit" else VAR_VALUE[node[1]]
        return 1 if exp == value else 0
    return leaf_count(node[2], value) + leaf_count(node[3], value)


def _r_row_vec(w, name: str):
    return torch.stack([w["w1"]["rowsR"][w["w1"]["idxR"][name]]])


def seam_f1(w, cu, drv13, vs_true, seed) -> dict:
    """Erase SEAM_VALUE's bridge row, run CROSSED on every cell, restore.
    Exactly the queries containing that value must refuse bridge_read."""
    rc = w["rc"]
    baseR = rc.digest()
    rc.erase(A(x13v_key(SEAM_VALUE)), roles(R2M),
             _r_row_vec(w, f"mval:{SEAM_VALUE}"))
    cells = []
    for depth in DEPTHS:
        for shape in SHAPES:
            e = build(seed, depth, shape)
            r = drv13.solve(e, vs_true, recall=None, cross_leaves=True)
            expected = leaf_count(e, SEAM_VALUE)
            cells.append({"depth": depth, "shape": shape,
                          "expected_refusals": expected,
                          "status": r["status"], "cause": r["cause"],
                          "reads": r["reads"]})
    rc.write(A(x13v_key(SEAM_VALUE)), roles(R2M),
             _r_row_vec(w, f"mval:{SEAM_VALUE}"))
    restored = rc.digest() == baseR
    ok = all((c["expected_refusals"] > 0 and c["status"] == "refused"
              and c["cause"] == "bridge_read")
             or (c["expected_refusals"] == 0 and c["status"] == "exact")
             for c in cells)
    return {"cells": cells, "pattern_ok": ok, "digest_restored": restored,
            "instances": sum(c["expected_refusals"] for c in cells)}


def seam_f2(w, cu, drv13, vs_true, seed, recall) -> dict:
    """Both directions at (64, LEFT): R bridge erased -> bridge_read; M row
    erased -> decode; restore -> exact; both digests bit-identical."""
    rc, mc = w["rc"], w["mc"]
    e = build(seed, *CLAIM_CELL)
    baseR, baseM = rc.digest(), mc.digest()
    out = {"store_rows": len(recall)}
    if not recall:
        out["skipped"] = "empty store (rule-9 published)"
        return out
    # The flow recalls the MAXIMAL stored subtree: for the claim shape
    # (LEFT) that is the deepest stored source -- a real DAG prefix of the
    # spine (X3's own comment). Erase THAT sig; erasing any other would
    # just let the flow serve a different hit and prove nothing.
    srcs = [(d2, sig_of(build(seed, d2, CLAIM_CELL[1])))
            for d2 in X3.DEPTHS if d2 < CLAIM_CELL[0]]
    stored = [(d2, sg) for d2, sg in srcs if sg in recall]
    sig = max(stored)[1]
    info = recall[sig]

    # (a) R bridge erased, M row intact
    rc.erase(A(x13res_key(sig)), roles(R2M), _r_row_vec(w, f"mres:{sig}"))
    r = drv13.solve(e, vs_true, recall=recall, cross_recall=True)
    out["a_refused_bridge"] = (r["status"] == "refused"
                               and r["cause"] == "bridge_read")
    out["a_emitted_null"] = r["emitted"] is None
    rc.write(A(x13res_key(sig)), roles(R2M), _r_row_vec(w, f"mres:{sig}"))

    # (b) M row erased, R bridge intact
    erase_number(mc, w, m_res(sig), info["value"])
    r = drv13.solve(e, vs_true, recall=recall, cross_recall=True)
    out["b_refused_decode"] = (r["status"] == "refused"
                               and r["cause"] == "decode")
    out["b_emitted_null"] = r["emitted"] is None
    write_number(mc, w, m_res(sig), info["value"])

    # restore -> exact again
    r = drv13.solve(e, vs_true, recall=recall, cross_recall=True)
    out["restored_exact"] = r["status"] == "exact"
    out["digest_R_restored"] = rc.digest() == baseR
    out["digest_M_restored"] = mc.digest() == baseM
    return out


def vacuity_probe(w, cu) -> dict:
    """Unwritten bridge keys refuse; unmapped target names refuse."""
    r1, z1 = [], []
    for i in range(VACUITY_N):
        r = cu.recipe(w["rc"], "RCLAY", x13v_key(9900 + i), (R2M,),
                      w["w1"]["cbR"], Z_VERDICT, w["w1"]["wordsR"])
        r1.append(r["got"] is None)
        z1.append(round(r["min_z"], 3) if r["min_z"] is not None else None)
    unmapped = [f"mval:{9900 + i}" for i in range(VACUITY_N)]
    unknown = sum(1 for n in unmapped if n not in w["m_reg"])
    return {"keys_probed": VACUITY_N,
            "keys_refused": sum(1 for x in r1 if x),
            "keys_false_accepts": sum(1 for x in r1 if not x),
            "key_z": [min(x for x in z1 if x is not None),
                      max(x for x in z1 if x is not None)] if any(z1)
            else None,
            "unmapped_refused": unknown, "unmapped_total": len(unmapped)}


# ================================================================ per seed ===
def _rec(r, ms) -> dict:
    return {"status": r["status"], "cause": r["cause"],
            "reads": r["reads"], "recalls": r["recalls"],
            "hops": len(r.get("hops", ())),
            "min_z": round(r["min_z"], 3) if r["min_z"] is not None else None,
            "ms": round(ms, 1),
            "emitted": str(r["emitted"]) if r["status"] == "exact" else None}


def run_seed(seed: int, z: float = Z_VERDICT,
             with_seams: bool = True) -> dict:
    t0 = time.perf_counter()
    w = build_world_x13(seed)
    vs_true = {v: Fraction(VAR_VALUE[v]) for v in X3.VARS}
    cu = Cues()
    drv3 = DepthDriver(cu, w, z)
    drv13 = CrossDriver(cu, w, z)
    baseM, baseR = w["mc"].digest(), w["rc"].digest()

    rows = []
    store_skips = {}
    for depth in DEPTHS:
        for shape in SHAPES:
            e = build(seed, depth, shape)

            t = time.perf_counter()
            a = drv3.solve(e, vs_true, recall=None)
            ms_direct = (time.perf_counter() - t) * 1000

            t = time.perf_counter()
            b = drv13.solve(e, vs_true, recall=None, cross_leaves=True)
            ms_crossed = (time.perf_counter() - t) * 1000

            stats = _new_stats()
            recall = populate_store(drv3, w, vs_true, seed, depth, shape,
                                    stats)
            for k, v in stats["skips"].items():
                store_skips[k] = store_skips.get(k, 0) + v

            t = time.perf_counter()
            c = drv3.solve(e, vs_true, recall=recall)
            ms_local = (time.perf_counter() - t) * 1000

            t = time.perf_counter()
            d = drv13.solve(e, vs_true, recall=recall, cross_recall=True)
            ms_crossed_r = (time.perf_counter() - t) * 1000

            # hop-integrity: every hop is a 4-tuple of strings
            hop_ok = all(isinstance(h, tuple) and len(h) == 4
                         and all(isinstance(x, str) for x in h)
                         for h in b.get("hops", ()) + d.get("hops", ()))
            # F1 structural expectation: hops == leaf count on crossed
            n_leaves = sum(1 for _ in _iter_leaves(e))
            hops_ok = (len(b["hops"]) == n_leaves if b["status"] == "exact"
                       else True)

            erase_store(w, recall)
            dig_ok = (w["mc"].digest() == baseM
                      and w["rc"].digest() == baseR)

            rows.append({
                "depth": depth, "shape": shape,
                "nodes": len(X3.nodes_of(e)), "leaves": n_leaves,
                "direct": _rec(a, ms_direct),
                "crossed": _rec(b, ms_crossed),
                "local_recall": {**_rec(c, ms_local),
                                 "store_rows": len(recall),
                                 "populate_solves": stats["solves"]},
                "crossed_recall": _rec(d, ms_crossed_r),
                "hop_tuples_ok": hop_ok, "hop_count_ok": hops_ok,
                "digest_restored": dig_ok,
            })

    seams = {}
    if with_seams:
        seams["f1"] = seam_f1(w, cu, drv13, vs_true, seed)
        # F2 seam at the claim cell needs a repopulated store
        stats = _new_stats()
        recall = populate_store(drv3, w, vs_true, seed, *CLAIM_CELL, stats)
        seams["f2"] = seam_f2(w, cu, drv13, vs_true, seed, recall)
        erase_store(w, recall)
        seams["digest_final"] = (w["mc"].digest() == baseM
                                 and w["rc"].digest() == baseR)

    vac = vacuity_probe(w, cu)

    bad_cues = [(c, ad) for (c, ad) in cu.log
                if not ((c == "MCLAY" and str(ad).startswith("mc:"))
                        or (c == "RCLAY"
                            and not str(ad).startswith("mc:")))]

    all_recs = [r[k] for r in rows
                for k in ("direct", "crossed", "local_recall",
                          "crossed_recall")]
    wrong = sum(1 for r in all_recs if r["status"] == "wrong")
    partial = [r for r in all_recs
               if r["status"] != "exact"
               and (r["status"] != "refused"
                    or r["cause"] not in DECLARED_CAUSES
                    or r.get("emitted") is not None)]
    zs = [r["min_z"] for r in all_recs if r.get("min_z") is not None]
    ms_all = [r["ms"] for r in all_recs]

    return {
        "seed": seed, "z": z, "rows": rows,
        "seams": seams, "vacuity": vac,
        "store_skips": store_skips,
        "wrong": wrong, "partial_emissions": len(partial),
        "zero_read_queries": sum(1 for r in all_recs
                                 if r.get("reads") is not None
                                 and r["reads"] <= 0),
        "namespace_violations": len(bad_cues),
        "hop_tuple_violations": sum(1 for r in rows
                                    if not r["hop_tuples_ok"]),
        "hop_count_violations": sum(1 for r in rows
                                    if not r["hop_count_ok"]),
        "min_z_overall": round(min(zs), 3) if zs else None,
        "ms_per_query_median": round(statistics.median(ms_all), 2)
        if ms_all else None,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


def _iter_leaves(node):
    if node[0] in ("lit", "var"):
        yield node
        return
    yield from _iter_leaves(node[2])
    yield from _iter_leaves(node[3])


# ==================================================================== anchor =
def load_x3_rows() -> dict:
    p = os.path.join(ROOT, "results", "x3_depth.json")
    r = json.load(open(p, encoding="utf-8"))
    out = {}
    for s in r["per_seed"]:
        for row in s["rows"]:
            out[(s["seed"], row["depth"], row["shape"])] = row
    return out


def anchor_check(seed: int, rows: list, x3rows: dict) -> dict:
    """X13-8: DIRECT vs X3's empty, LOCAL-RECALL vs X3's recall rows."""
    out = {}
    ok_all = True
    for row in rows:
        key = f"{row['depth']}-{row['shape']}"
        ref = x3rows.get((seed, row["depth"], row["shape"]))
        if ref is None:
            out[key] = {"matched": False, "reason": "no X3 row"}
            ok_all = False
            continue
        d_ok = all(row["direct"][k] == ref["empty"][k]
                   for k in ("status", "cause", "reads", "recalls",
                             "min_z"))
        l_ok = all(row["local_recall"][k] == ref["recall"][k]
                   for k in ("status", "cause", "reads", "recalls",
                             "min_z"))
        out[key] = {"direct": d_ok, "local_recall": l_ok,
                    "min_z_direct": row["direct"]["min_z"],
                    "min_z_x3": ref["empty"]["min_z"]}
        ok_all = ok_all and d_ok and l_ok
    return {"matched": ok_all, "cells": out}


# ==================================================================== bars ===
def compute_bars(s: dict, anchor: dict) -> dict:
    x131 = s["wrong"] == 0
    x132 = s["partial_emissions"] == 0

    # X13-3 capability: crossed arms exact everywhere; crossed-recall hits
    crossed_exact = all(r["crossed"]["status"] == "exact"
                        for r in s["rows"])
    local_exact = all(r["crossed_recall"]["status"] == "exact"
                      for r in s["rows"])
    hits = all(r["crossed_recall"]["recalls"] >= 1 for r in s["rows"]
               if r["depth"] >= 32 and r["shape"] == "LEFT")
    x133 = crossed_exact and local_exact and hits

    # X13-4 claim: crossed-recall wall ms < direct at (64, LEFT)
    cell = next(r for r in s["rows"]
                if (r["depth"], r["shape"]) == CLAIM_CELL)
    claim = cell["crossed_recall"]["ms"] < cell["direct"]["ms"]

    # X13-5 / X13-6 seam safety
    f1 = s["seams"].get("f1", {})
    x135 = bool(f1) and f1["pattern_ok"] and f1["digest_restored"] \
        and f1["instances"] >= 1
    f2 = s["seams"].get("f2", {})
    if "skipped" in f2:
        x136 = False
    else:
        x136 = all(f2.get(k) for k in ("a_refused_bridge", "a_emitted_null",
                                       "b_refused_decode", "b_emitted_null",
                                       "restored_exact", "digest_R_restored",
                                       "digest_M_restored"))
    x136 = x136 and s["seams"].get("digest_final", False)

    x137 = (s["zero_read_queries"] == 0
            and s["min_z_overall"] is not None
            and s["namespace_violations"] == 0
            and s["hop_tuple_violations"] == 0
            and s["hop_count_violations"] == 0)

    x138 = anchor["matched"]

    v = s["vacuity"]
    x139 = (v["keys_refused"] == v["keys_probed"]
            and v["keys_false_accepts"] == 0
            and v["unmapped_refused"] == v["unmapped_total"])

    return {
        "X13-1_wrong0": x131,
        "X13-2_no_partial": x132,
        "X13-3_crossed_capability": x133,
        "X13-4_claim_bar_per_seed": claim,
        "X13-5_f1_seam": x135,
        "X13-6_f2_seam": x136,
        "X13-7_discipline": x137,
        "X13-8_anchor": x138,
        "X13-9_vacuity": x139,
    }


# ============================================================== verdict run ==
def run() -> int:
    t_start = time.perf_counter()
    x3rows = load_x3_rows()
    per_seed = []
    for seed in SEEDS:
        s = run_seed(seed)
        s["anchor"] = anchor_check(seed, s["rows"], x3rows)
        s["bars"] = compute_bars(s, s["anchor"])
        diag = {}
        for dz in Z_DIAG:
            d = run_seed(seed, z=dz, with_seams=False)
            diag[str(dz)] = {
                "wrong": d["wrong"],
                "crossed_exact": sum(1 for r in d["rows"]
                                     if r["crossed"]["status"] == "exact"),
                "claim_ms": next(r["crossed_recall"]["ms"]
                                 for r in d["rows"]
                                 if (r["depth"], r["shape"]) == CLAIM_CELL),
                "min_z": d["min_z_overall"]}
        s["diagnostics"] = diag
        per_seed.append(s)

    bars = {k: all(s["bars"][k] for s in per_seed)
            for k in per_seed[0]["bars"] if k != "X13-4_claim_bar_per_seed"}
    bars["X13-4_claim_bar"] = any(s["bars"]["X13-4_claim_bar_per_seed"]
                                  for s in per_seed)
    overall = all(bars.values())

    result = {
        "gate": "X13", "namespace": "goal_gates",
        "question": "does exact-or-refuse hold at depth when reads cross a "
                    "clay boundary under the frozen GAP-9 handoff rule, "
                    "and does the spine saving survive the hop cost?",
        "spec": SPEC, "date": "2026-10-15",
        "population": {"depths": list(DEPTHS), "shapes": list(SHAPES),
                       "pool_values": list(POOL_VALUES),
                       "seam_value": SEAM_VALUE,
                       "store_sigs_per_seed": len(store_sigs(SEEDS[0])),
                       "seeds": list(SEEDS)},
        "protocol": {"seeds": list(SEEDS), "z_verdict": Z_VERDICT,
                     "z_diag": list(Z_DIAG),
                     "arms": ["DIRECT (anchor)", "CROSSED (F1 leaves)",
                              "LOCAL-RECALL (anchor)",
                              "CROSSED-RECALL (F2 hits)"],
                     "claim_cell": list(CLAIM_CELL),
                     "store_policy": "X3's populate verbatim (46.7 "
                                     "pre-runner amendment)"},
        "not_measured": [
            "cross-clay derivation (a separate PLAN §7 row)",
            "L->M operator bridging at depth (values cross only)",
            "eviction, churn, store pacing; only the R->M hop type",
            "operators beyond add/sub; values beyond depth 64",
            "mode B stays refuted; no gradient/scheduling/routing claims",
        ],
        "per_seed": per_seed,
        "bars": bars,
        "x13_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x13_crossclay_depth.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X13"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    # prints AFTER both writes: a formatting bug must never cost the run
    for s in per_seed:
        fails = [k for k, v in s["bars"].items() if not v]
        cell = next(r for r in s["rows"]
                    if (r["depth"], r["shape"]) == CLAIM_CELL)
        print(f"  seed {s['seed']}: wrong {s['wrong']} | claim cell ms "
              f"direct {cell['direct']['ms']} vs crossed-recall "
              f"{cell['crossed_recall']['ms']} (reads "
              f"{cell['direct']['reads']} -> {cell['crossed_recall']['reads']}, "
              f"hits {cell['crossed_recall']['recalls']}) | anchor "
              f"{s['anchor']['matched']} | min z {s['min_z_overall']} | "
              f"bars failing {fails or 0} | {s['elapsed_s']}s", flush=True)
    failing = [k for k, v in bars.items() if not v]
    print(f"\nX13 {'PASS' if overall else 'FAIL'} - bars failing "
          f"{failing or 0} | elapsed {result['elapsed_s']}s")
    print(f"wrote {out} and ledger goal_gates.X13")
    return 0 if overall else 1


# ==================================================================== smoke ==
def smoke() -> int:
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    seed = 1
    w = build_world_x13(seed)
    vs_true = {v: Fraction(VAR_VALUE[v]) for v in X3.VARS}
    cu = Cues()
    drv3 = DepthDriver(cu, w, Z_VERDICT)
    drv13 = CrossDriver(cu, w, Z_VERDICT)
    baseM, baseR = w["mc"].digest(), w["rc"].digest()

    check("pool bridge rows present in R codebook",
          all(f"mval:{v}" in w["w1"]["wordsR"] for v in POOL_VALUES))
    check("mres names present in R codebook",
          all(f"mres:{s}" in w["w1"]["wordsR"] for s in store_sigs(seed)))
    check("m_reg covers pool + store names",
          all(f"mval:{v}" in w["m_reg"] for v in POOL_VALUES)
          and all(f"mres:{s}" in w["m_reg"] for s in store_sigs(seed)))

    # tiny population: depth 8 LEFT (store from 4? ladder here = (4, 8))
    smoke_ladder = (4, 8)
    e = build(seed, 8, "LEFT")
    a = drv3.solve(e, vs_true, recall=None)
    b = drv13.solve(e, vs_true, recall=None, cross_leaves=True)
    check("direct exact", a["status"] == "exact")
    check("crossed exact", b["status"] == "exact")
    check("crossed emitted == direct emitted",
          b["emitted"] == a["emitted"])
    check("crossed hops == leaf count",
          len(b["hops"]) == sum(1 for _ in _iter_leaves(e)))
    check("hop tuples all strings",
          all(isinstance(h, tuple) and len(h) == 4
              and all(isinstance(x, str) for x in h) for h in b["hops"]))

    # ---- MUTATION (46.4, gate-running): bypass crossing -> reads equal
    off = drv13.solve(e, vs_true, recall=None, cross_leaves=False)
    check("MUTATION flip: bypass reads == direct reads",
          off["reads"] == a["reads"])
    check("MUTATION flip: crossing-on reads > direct reads",
          b["reads"] > a["reads"])

    # store flow with the smoke ladder {4, 8}: populate from depth 4
    stats = _new_stats()
    src = build(seed, 4, "LEFT")
    r0 = drv3.solve(src, vs_true, recall=None)
    recall = {}
    if r0["status"] == "exact" and r0["emitted"].denominator == 1 \
            and r0["emitted"] >= 0:
        v = int(r0["emitted"])
        sig = sig_of(src)
        write_number(w["mc"], w, m_res(sig), v)
        w["rc"].write(A(x13res_key(sig)), roles(R2M),
                      torch.stack([w["w1"]["rowsR"]
                                   [w["w1"]["idxR"][f"mres:{sig}"]]]))
        recall[sig] = {"value": v, "width": width_of(v)}
    check("smoke store has a row", len(recall) >= 1)
    if recall:
        c = drv3.solve(e, vs_true, recall=recall)
        d = drv13.solve(e, vs_true, recall=recall, cross_recall=True)
        check("local-recall exact with hit", c["status"] == "exact"
              and c["recalls"] >= 1)
        check("crossed-recall exact with hit",
              d["status"] == "exact" and d["recalls"] >= 1)
        check("crossed-recall resolves through R (hop logged)",
              len(d["hops"]) == d["recalls"])
        # F2 seam, both directions
        seam = seam_f2(w, cu, drv13, vs_true, seed, recall)
        check("F2 seam a: bridge_read refusal",
              seam.get("a_refused_bridge") and seam.get("a_emitted_null"))
        check("F2 seam b: decode refusal",
              seam.get("b_refused_decode") and seam.get("b_emitted_null"))
        check("F2 seam restored exact", seam.get("restored_exact"))
        check("F2 seam digests restored",
              seam.get("digest_R_restored") and seam.get("digest_M_restored"))
        erase_store(w, recall)
    check("digests restored after store flow",
          w["mc"].digest() == baseM and w["rc"].digest() == baseR)

    # F1 seam battery
    s1 = seam_f1(w, cu, drv13, vs_true, seed)
    check("F1 seam pattern ok", s1["pattern_ok"])
    check("F1 seam has instances", s1["instances"] >= 1)
    check("F1 seam digest restored", s1["digest_restored"])

    # vacuity
    vac = vacuity_probe(w, cu)
    check("vacuity keys refused", vac["keys_refused"] == vac["keys_probed"])
    check("vacuity 0 false accepts", vac["keys_false_accepts"] == 0)
    check("unmapped names refused",
          vac["unmapped_refused"] == vac["unmapped_total"])

    ok = all(c[1] for c in checks)
    result = {
        "gate": "X13", "mode": "smoke", "spec": SPEC,
        "checks": [{"name": n, "ok": v} for n, v in checks],
        "total": len(checks), "passed": sum(1 for _n, v in checks if v),
        "smoke_pass": ok,
        "mutation": {"bypass_reads": off["reads"],
                     "direct_reads": a["reads"],
                     "crossing_on_reads": b["reads"]},
        "vacuity": vac, "f1_seam": s1,
    }
    out = os.path.join(ROOT, "results", "x13_crossclay_depth_smoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    for n, v in checks:
        print(f"  [{'PASS' if v else 'FAIL'}] {n}")
    print(f"\nX13 smoke: {result['passed']}/{result['total']}")
    return 0 if ok else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
