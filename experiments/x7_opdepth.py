"""X7 - DEPTH x OPERATOR: mul with the frozen width representation, fdiv with
its zero-divisor axis, both crossed with the depth axis.

Bars are FROZEN in specs/derivation.md section 40 (2026-10-15, before this
file existed), including two pre-runner amendments logged in 40.8 (the WALL
pool revision and the X7-5 recall-reads demotion), both caught by pure design
analysis before any clay was touched.

ARMS (40.3)
  MUL-CAP   mul-only spines, literals (3,5,7,9): worst case 9^65 = 63 digits,
            every result fits W = 64 -> capability through depth 64.
  MUL-WALL  mul-only spines, heavy pool (999, 9973, 24701, 1000003, 9999999)
            + vars: onsets land inside the ladder among STORE TARGETS, so the
            width refusal fires (analytic onsets 16/32/16 per seed).
  FDIV      fdiv/sub alternating spines, X3's full pool + vars: exact
            rationals, negative intermediates, integral-only store at depth.
  ZD        fdiv(base, sub(B, B)) with one shared literal B: 24 dedicated
            zero-divisor instances (rule 9).

THE WIDTH RULE (40.2): W = 64 digits binds the STORE only. `store_result`
refuses wider values with cause `width` before any clay write; answers emit
exact at any width as kernel-side int/Fraction.

Reuse: X2's MClay/kernel/addressing/reads, X3's builders and two store arms,
X4's sign representation transplanted to the `m_res` address (sign row
REQUIRED for a stored negative -- cause `missing_sign`).

Run:
  .venv/Scripts/python.exe experiments/x7_opdepth.py --smoke
  .venv/Scripts/python.exe experiments/x7_opdepth.py
"""

from __future__ import annotations

import json
import os
import sys
import time
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

import x2_math as X2  # noqa: E402
import x4_signed as X4  # noqa: E402  (SIGN_NEG / MC_SIGN -- imported, not reinvented)

A = X2.A
roles = X2.roles
Cues = X2.Cues
place_roles = X2.place_roles
m_num = X2.m_num
m_var = X2.m_var
m_op = X2.m_op
m_res = X2.m_res
width_of = X2.width_of
digits_of = X2.digits_of
postfix = X2.postfix
sig_of = X2.sig_of
nodes_of = X2.nodes_of
write_number = X2.write_number
erase_number = X2.erase_number

SPEC = "derivation.md section 40 (bars X7-1..X7-9)"
SEEDS = (1, 2, 3)
Z_VERDICT = 5.0
Z_DIAG = (4.5, 6.5)

# -- frozen population (40.3) -------------------------------------------------
DEPTHS = (1, 2, 4, 8, 16, 32, 64)
SHAPES = ("LEFT", "BAL")
ZD_DEPTHS = (1, 4, 16, 64)
ARMS = ("MUL_CAP", "MUL_WALL", "FDIV")
W_MAX = 64
CAP_POOL = (3, 5, 7, 9)
WALL_POOL = (999, 9973, 24701, 1000003, 9999999)   # amended 40.8, pre-runner
FDIV_POOL = (12, 47, 9, 128, 7, 89, 3, 5)           # X3's full pool
VARS = X2.VARS
VAR_VALUE = X2.VAR_VALUE
FDIV_OPS = ("fdiv", "sub")
SIGN_NEG = X4.SIGN_NEG
MC_SIGN = X4.MC_SIGN
DECLARED_CAUSES = {"decode", "wrong_leaf", "zero_divisor", "missing_sign"}

# analytic expectations from 40.8 (pre-runner; published for comparison)
ANALYTIC = {"cap_max_width": 49,
            "wall_onsets": {"1": 16, "2": 32, "3": 16},
            "wall_expected_width_skips": 14,
            "fdiv_natural_zd": 0, "zd_raising": "24/24"}

# ================================================================ builders ==
def op(kind, a, b):
    return ("op", kind, a, b)


def L(n):
    return ("lit", n)


def V(name):
    return ("var", name)


def leaf_for(arm: str, seed: int, i: int):
    if arm == "MUL_CAP":
        return L(CAP_POOL[(seed * 3 + i) % len(CAP_POOL)])
    pool = WALL_POOL if arm == "MUL_WALL" else FDIV_POOL
    if i % 3 == 2:
        return V(VARS[(seed + i) % 3])
    return L(pool[(seed * 3 + i) % len(pool)])


def kind_for(arm: str, i: int) -> str:
    if arm == "FDIV":
        return FDIV_OPS[i % 2]
    return "mul"


def left_spine(arm: str, seed: int, n: int):
    node = leaf_for(arm, seed, 0)
    for i in range(n):
        node = op(kind_for(arm, i), node, leaf_for(arm, seed, i + 1))
    return node


def balanced(arm: str, seed: int, n: int):
    """X3's builder, parameterised by arm: n internal nodes, chain ~ log n."""
    level = [leaf_for(arm, seed, i) for i in range(n + 1)]
    depth = 0
    while len(level) > 1:
        nxt = []
        for i in range(0, len(level), 2):
            if i + 1 < len(level):
                nxt.append(op(kind_for(arm, depth + i // 2), level[i],
                              level[i + 1]))
            else:
                nxt.append(level[i])
        level = nxt
        depth += 1
    return level[0]


def build(arm: str, seed: int, depth: int, shape: str):
    if shape == "LEFT":
        return left_spine(arm, seed, depth)
    return balanced(arm, seed, depth)


def build_zd(seed: int, depth: int, shape: str):
    """40.3's dedicated zero-divisor graft: fdiv(base, sub(B, B)), one shared
    literal object, so the denominator is structurally 0."""
    base = build("FDIV", seed, depth, shape)
    b = L(FDIV_POOL[seed % len(FDIV_POOL)])
    return op("fdiv", base, op("sub", b, b))


def chain_length(node) -> int:
    if node[0] in ("lit", "var"):
        return 0
    return 1 + max(chain_length(node[2]), chain_length(node[3]))


# ==================================================== the store (40.2 rule) ==
def store_result(w, key: str, value) -> str:
    """The frozen width/integral gate for prior-result writes.

    Returns "stored" | "width" | "non_integral". Refusals happen BEFORE any
    clay write -- the clay cannot move on a refused store.
    """
    f = Fraction(value)
    if f.denominator != 1:
        return "non_integral"
    n = int(f)
    if width_of(n) > W_MAX:
        return "width"
    _write_res(w, key, n)
    return "stored"


def _write_res(w, key: str, n: int) -> None:
    c = w["mc"]
    d = digits_of(n)
    c.write(A(key), roles(*place_roles(len(d))),
            torch.stack([w["rowsM"][w["idxM"][f"dig:{x}"]] for x in d]))
    if n < 0:
        c.write(A(key), roles(MC_SIGN),
                torch.stack([w["rowsM"][w["idxM"][SIGN_NEG]]]))


def erase_res(w, key: str, n: int) -> None:
    c = w["mc"]
    d = digits_of(n)
    c.erase(A(key), roles(*place_roles(len(d))),
            torch.stack([w["rowsM"][w["idxM"][f"dig:{x}"]] for x in d]))
    if int(n) < 0:
        c.erase(A(key), roles(MC_SIGN),
                torch.stack([w["rowsM"][w["idxM"][SIGN_NEG]]]))


def read_res_value(cu: Cues, w, key: str, width: int, signed: bool, z: float):
    """(value | None, cause, reads, min_z). Load-bearing clause: a signed
    (negative) stored value REQUIRES its sign pair at the m_res address --
    X4's rule transplanted to the recall store. Never returns the magnitude
    of a negative whose sign pair is missing."""
    got, mz, cues = X2.read_digits(cu, w["mc"], w, key, width, z)
    if got is None:
        return None, "decode", cues, mz
    if not signed:
        return got, "", cues, mz
    s = cu.recipe(w["mc"], "MCLAY", key, (MC_SIGN,), w["cbM"], z, w["wordsM"])
    cues += s["cues"]
    mz = min(mz, s["min_z"])
    if s["got"] is None:
        return None, "missing_sign", cues, mz
    if s["got"][0] != SIGN_NEG:
        return None, "wrong_sign", cues, mz
    return -got, "", cues, mz


# =========================================================== the world =======
def build_world_x7(seed: int) -> dict:
    """X2's three-clay world with `sign:neg` added to MClay's codebook (needed
    for signed m_res rows), codebook and MClay rebuilt consistently."""
    w = X2.build_world(seed)
    words = list(w["wordsM"])
    if SIGN_NEG not in words:
        words.append(SIGN_NEG)
    rowsM, cbM, idxM = X2.X1.build_codebook(tuple(words), "x2m")
    mc, ms, mp = X2.build_mclay(rowsM, idxM)
    w["rowsM"], w["cbM"], w["idxM"], w["wordsM"] = rowsM, cbM, idxM, tuple(words)
    w["mc"] = mc
    w["store"]["M"] = (ms, mp)
    return w


# ============================================================== probes =======
def boundary_probe(w) -> dict:
    """X7-4's boundary control: 64 digits stores (digest MOVES), 65 digits is
    refused with cause `width` (digest UNCHANGED), erase restores."""
    mc = w["mc"]
    key = m_res("x7-boundary")
    d0 = mc.digest()
    c64 = store_result(w, key, 10 ** (W_MAX - 1))       # exactly 64 digits
    d1 = mc.digest()
    c65 = store_result(w, key, 10 ** W_MAX)             # 65 digits
    d2 = mc.digest()
    erase_res(w, key, 10 ** (W_MAX - 1))
    d3 = mc.digest()
    return {"at_64": c64, "at_65": c65,
            "digest_moved": d1 != d0, "refused_unchanged": d2 == d1,
            "erase_restored": d3 == d0}


def negative_probe(w, cu: Cues) -> dict:
    """X7-8's constructed negative instance (rule 9): store -4711 under
    m_res, read exact, erase ONLY the sign pair -> must refuse
    `missing_sign` (never the magnitude), restore sign -> exact again,
    final erase -> baseline digest."""
    mc = w["mc"]
    key = m_res("x7-neg-probe")
    v = -4711
    wd = width_of(v)
    d0 = mc.digest()
    c1 = store_result(w, key, v)
    g1, cause1, _, _ = read_res_value(cu, w, key, wd, True, Z_VERDICT)
    mc.erase(A(key), roles(MC_SIGN),
             torch.stack([w["rowsM"][w["idxM"][SIGN_NEG]]]))
    g2, cause2, _, _ = read_res_value(cu, w, key, wd, True, Z_VERDICT)
    mc.write(A(key), roles(MC_SIGN),
             torch.stack([w["rowsM"][w["idxM"][SIGN_NEG]]]))
    g3, cause3, _, _ = read_res_value(cu, w, key, wd, True, Z_VERDICT)
    erase_res(w, key, v)
    d4 = mc.digest()
    return {"store": c1, "read_exact": g1 == v and cause1 == "",
            "missing_sign_refused": g2 is None and cause2 == "missing_sign",
            "magnitude_never_returned": g2 != abs(v),
            "restored_exact": g3 == v and cause3 == "",
            "erase_restored": d4 == d0}


# ================================================================ the driver ==
class OpDriver:
    """X3's DepthDriver with the operator axis opened: mul, fdiv (exact
    Fraction), and the `zero_divisor` refusal. Recall path reads stored
    values through `read_res_value`, so a negative stored value requires
    its sign pair at the m_res address."""

    def __init__(self, cu: Cues, w, z: float):
        self.cu = cu
        self.w = w
        self.z = z
        self.mc = w["mc"]

    def _leaf_reads(self, nd):
        if nd[0] == "lit":
            got, mz, cues = X2.read_digits(self.cu, self.mc, self.w,
                                           m_num(int(nd[1])),
                                           width_of(int(nd[1])), Z_VERDICT)
            return got, mz, cues
        got, mz, cues = X2.read_digits(self.cu, self.mc, self.w,
                                       m_var(nd[1]),
                                       width_of(VAR_VALUE[nd[1]]), Z_VERDICT)
        return got, mz, cues

    def _op_read(self, nd):
        return self.cu.recipe(self.mc, "MCLAY", m_op(nd[1]), (X2.MC_OPS,),
                              self.w["cbM"], self.z, self.w["wordsM"])

    def solve(self, node, vs_true: dict, recall=None) -> dict:
        """{status, cause, emitted, reads, recalls, min_z}."""
        reads = 0
        recalls = 0
        min_z = float("inf")

        def ev_node(nd):
            nonlocal reads, recalls, min_z
            if recall is not None and nd[0] == "op":
                sig = sig_of(nd)
                hit = recall.get(sig)
                if hit is not None:
                    got, cause, cues, mz = read_res_value(
                        self.cu, self.w, m_res(sig), hit["width"],
                        hit["value"] < 0, self.z)
                    reads += cues
                    min_z = min(min_z, mz)
                    if got is None:
                        return None, cause
                    recalls += 1
                    return Fraction(got), None
            if nd[0] == "lit":
                got, mz, cues = self._leaf_reads(nd)
                reads += cues
                min_z = min(min_z, mz)
                if got is None:
                    return None, "decode"
                if got != int(nd[1]):
                    return None, "wrong_leaf"
                return Fraction(got), None
            if nd[0] == "var":
                got, mz, cues = self._leaf_reads(nd)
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
            k = nd[1]
            if k == "add":
                return a + b, None
            if k == "sub":
                return a - b, None
            if k == "mul":
                return a * b, None
            if k == "fdiv":
                if b == 0:
                    return None, "zero_divisor"
                return a / b, None
            if k == "neg":
                return -a, None
            return None, "decode"          # unknown opcode cannot decode anyway

        value, cause = ev_node(node)
        if cause:
            return {"status": "refused", "cause": cause, "emitted": None,
                    "reads": reads, "recalls": recalls,
                    "min_z": min_z if min_z != float("inf") else None}
        truth = X2.ev(node, vs_true)
        status = "exact" if value == truth else "wrong"
        return {"status": status, "cause": "" if status == "exact" else "grade",
                "emitted": value, "reads": reads, "recalls": recalls,
                "min_z": min_z if min_z != float("inf") else None}


# ==================================================================== per seed ==
def build_cell(arm: str, seed: int, depth: int, shape: str):
    if arm == "ZD":
        return build_zd(seed, depth, shape)
    return build(arm, seed, depth, shape)


def _cell(r: dict, ms: float) -> dict:
    return {"status": r["status"], "cause": r["cause"],
            "reads": r["reads"], "recalls": r["recalls"],
            "min_z": round(r["min_z"], 3) if r["min_z"] is not None else None,
            "ms": round(ms, 1),
            "emitted": (None if r["status"] == "refused" or r["emitted"] is None
                        else str(r["emitted"]))}


def run_seed(seed: int) -> dict:
    t0 = time.perf_counter()
    w = build_world_x7(seed)
    vs_true = {v: Fraction(VAR_VALUE[v]) for v in VARS}
    cu = Cues()
    drv = OpDriver(cu, w, Z_VERDICT)

    # X7-4's boundary control runs on the pristine world, then restores it.
    boundary = boundary_probe(w)

    cells: list[dict] = []
    store_log: list[dict] = []
    stored_widths: list[int] = []
    wrong = 0

    arm_specs = (("MUL_CAP", DEPTHS), ("MUL_WALL", DEPTHS),
                 ("FDIV", DEPTHS), ("ZD", ZD_DEPTHS))
    for arm, depths in arm_specs:
        for depth in depths:
            for shape in SHAPES:
                e = build_cell(arm, seed, depth, shape)

                # ---- arm 1: EMPTY-STORE
                t = time.perf_counter()
                a = drv.solve(e, vs_true, recall=None)
                ms_empty = (time.perf_counter() - t) * 1000
                wrong += 1 if a["status"] == "wrong" else 0

                # ---- arm 2: RECALL from strictly shallower depths of the
                #      SAME arm and shape (X3's DAG relationship).
                recall = {}
                for d in depths:
                    if d >= depth:
                        break
                    src = build_cell(arm, seed, d, shape)
                    r0 = drv.solve(src, vs_true, recall=None)
                    entry = {"arm": arm, "cell": depth, "shape": shape,
                             "target": d}
                    if r0["status"] != "exact":
                        entry["cause"] = "not_exact"
                        store_log.append(entry)
                        continue
                    f0 = Fraction(r0["emitted"])
                    entry["neg"] = f0 < 0
                    cause = store_result(w, m_res(sig_of(src)), f0)
                    entry["cause"] = cause
                    store_log.append(entry)
                    if cause == "stored":
                        v = int(f0)
                        assert width_of(v) <= W_MAX, "40.2 invariant broken"
                        recall[sig_of(src)] = {"value": v, "width": width_of(v)}
                        stored_widths.append(width_of(v))

                t = time.perf_counter()
                b = drv.solve(e, vs_true, recall=recall)
                ms_recall = (time.perf_counter() - t) * 1000
                wrong += 1 if b["status"] == "wrong" else 0

                # release the store rows so the next cell starts clean
                for sig, info in recall.items():
                    erase_res(w, m_res(sig), info["value"])

                cells.append({
                    "arm": arm, "depth": depth, "shape": shape,
                    "nodes": len(nodes_of(e)), "chain_length": chain_length(e),
                    "empty": _cell(a, ms_empty),
                    "recall": {**_cell(b, ms_recall),
                               "store_rows": len(recall)},
                })

    # ---- probes (both restore the baseline digest)
    negprobe = negative_probe(w, cu)

    # ---- X7-9: fresh never-written prior-result probes (24 per seed)
    fresh_ok = 0
    for i in range(24):
        got, _mz, _cues = X2.read_digits(cu, w["mc"], w,
                                         m_res(f"x7-fresh-{seed}-{i}"), 6,
                                         Z_VERDICT)
        if got is None:
            fresh_ok += 1
    vac = X2.vacuity(Cues(), w, Z_VERDICT)
    bad_cues = [(c, ad) for (c, ad) in cu.log
                if c != "MCLAY" or not ad.startswith("mc:")]

    bars, extras = compute_bars(cells, store_log, stored_widths, boundary,
                                negprobe, vac, fresh_ok, bad_cues, wrong, seed)
    all_z = [c[k]["min_z"] for c in cells for k in ("empty", "recall")
             if c[k]["min_z"] is not None]
    return {
        "seed": seed, "cells": cells, "store_log": store_log,
        "store_counts": _count_causes(store_log),
        "stored_widths_max": max(stored_widths) if stored_widths else None,
        "boundary": boundary, "negprobe": negprobe,
        "vacuity": vac, "fresh_probes": {"refused": fresh_ok, "total": 24},
        "bad_cues": bad_cues[:8], "bad_cue_count": len(bad_cues),
        "min_z_overall": round(min(all_z), 3) if all_z else None,
        "wrong": wrong, "bars": bars, **extras,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


def _count_causes(store_log) -> dict:
    out: dict = {}
    for e in store_log:
        out[e["cause"]] = out.get(e["cause"], 0) + 1
    return out


# ==================================================================== bars =====
def compute_bars(cells, store_log, stored_widths, boundary, negprobe, vac,
                 fresh_ok, bad_cues, wrong, seed):
    """X7-1..X7-9 (frozen 40.4). Returns (bars, extras)."""

    def both(c):
        return (c["empty"], c["recall"])

    # X7-2: every non-exact is a refusal with a DECLARED cause, null emitted
    x72 = all(
        (r["status"] == "exact" and r["cause"] == "")
        or (r["status"] == "refused" and r["cause"] in DECLARED_CAUSES
            and r["emitted"] is None)
        for c in cells for r in both(c))

    # X7-3: MUL-CAP capability through depth 64 inside the cap
    cap = [c for c in cells if c["arm"] == "MUL_CAP"]
    cap_width = [e for e in store_log
                 if e["arm"] == "MUL_CAP" and e["cause"] == "width"]
    x73 = (len(cap) == 14
           and all(r["status"] == "exact" for c in cap for r in both(c))
           and not cap_width
           and all(c["recall"]["reads"] <= c["empty"]["reads"] for c in cap))

    # X7-4: width wall -- boundary control, wall-arm causes, onsets, rule 9
    wall_w = [e for e in store_log
              if e["arm"] == "MUL_WALL" and e["cause"] == "width"]
    wall_causes = {e["cause"] for e in store_log if e["arm"] == "MUL_WALL"}
    onsets = {}
    for shape in SHAPES:
        ts = [e["target"] for e in wall_w if e["shape"] == shape]
        onsets[shape] = min(ts) if ts else None
    x74 = (boundary["at_64"] == "stored" and boundary["at_65"] == "width"
           and boundary["digest_moved"] and boundary["refused_unchanged"]
           and boundary["erase_restored"]
           and wall_causes <= {"stored", "width"}
           and all(onsets[s] is not None for s in SHAPES)
           and len(wall_w) >= 1)

    # X7-5: the fallback is lossless -- every WALL query exact, both arms
    wall = [c for c in cells if c["arm"] == "MUL_WALL"]
    x75 = (len(wall) == 14
           and all(r["status"] == "exact" for c in wall for r in both(c)))

    # X7-6: all 24 dedicated ZD instances refuse zero_divisor, both arms
    zd = [c for c in cells if c["arm"] == "ZD"]
    x76 = (len(zd) == 8
           and all(r["status"] == "refused" and r["cause"] == "zero_divisor"
                   and r["emitted"] is None for c in zd for r in both(c)))

    # X7-7: FDIV non-ZD cells exact; natural ZD (if any) refused as ZD
    fdiv = [c for c in cells if c["arm"] == "FDIV"]
    nat_ids = {id(c) for c in fdiv
               if any(r["cause"] == "zero_divisor" for r in both(c))}
    x77 = (len(fdiv) == 14
           and all(r["status"] == "exact" for c in fdiv
                   if id(c) not in nat_ids for r in both(c))
           and all(r["status"] == "refused" and r["cause"] == "zero_divisor"
                   for c in fdiv if id(c) in nat_ids for r in both(c)))

    # X7-8: store discipline + the constructed negative probe
    neg_stored = [e for e in store_log if e.get("neg")
                  and e["cause"] == "stored"]
    neg_query = 0
    for c in fdiv:
        for r in both(c):
            if r["status"] == "exact" and r["emitted"] is not None:
                fv = Fraction(r["emitted"])
                if fv.denominator == 1 and fv < 0:
                    neg_query += 1
    x78 = (boundary["at_64"] == "stored" and boundary["at_65"] == "width"
           and boundary["digest_moved"] and boundary["refused_unchanged"]
           and boundary["erase_restored"]
           and max(stored_widths, default=0) <= W_MAX
           and negprobe["store"] == "stored" and negprobe["read_exact"]
           and negprobe["missing_sign_refused"]
           and negprobe["magnitude_never_returned"]
           and negprobe["restored_exact"] and negprobe["erase_restored"])

    # X7-9: cue discipline, reads > 0, two vacuity populations
    reads_ok = all(c[k]["reads"] > 0
                   for c in cells for k in ("empty", "recall"))
    x79 = (not bad_cues and vac["false_accepts"] == 0
           and fresh_ok == 24 and reads_ok)

    bars = {
        "X7-1_wrong0": wrong == 0,
        "X7-2_declared_causes": x72,
        "X7-3_cap_exact": x73,
        "X7-4_width_wall": x74,
        "X7-5_fallback_lossless": x75,
        "X7-6_zero_divisor": x76,
        "X7-7_fdiv_exact": x77,
        "X7-8_store_discipline": x78,
        "X7-9_discipline_vacuity": x79,
    }
    expected_onset = ANALYTIC["wall_onsets"][str(seed)]
    extras = {
        "onsets": onsets,
        "onset_matches_analytic": (onsets["LEFT"] == expected_onset
                                   and onsets["BAL"] == expected_onset),
        "width_skips": len(wall_w),
        "width_skip_targets": sorted({e["target"] for e in wall_w}),
        "fdiv_natural_zd": len(nat_ids),
        "fdiv_neg_integral_query": neg_query,
        "neg_stored_attempts": len(neg_stored),
        "arm_cell_counts": {a: sum(1 for c in cells if c["arm"] == a)
                            for a in ("MUL_CAP", "MUL_WALL", "FDIV", "ZD")},
    }
    return bars, extras


# ============================================================== verdict run ===
def run() -> int:
    t_start = time.perf_counter()
    per_seed = [run_seed(s) for s in SEEDS]
    for s in per_seed:
        fails = [k for k, v in s["bars"].items() if not v]
        print(f"  seed {s['seed']}: wrong {s['wrong']} | min z "
              f"{s['min_z_overall']} | onsets {s['onsets']} (analytic match "
              f"{s['onset_matches_analytic']}) | width skips {s['width_skips']} "
              f"| stores {s['store_counts']} | bars failing {fails or 0} | "
              f"{s['elapsed_s']}s", flush=True)

    overall = all(all(s["bars"].values()) for s in per_seed)
    result = {
        "gate": "X7", "namespace": "goal_gates",
        "question": "does the third clay stay exact-or-refuse when the "
                    "operator axis is crossed with depth -- mul under the "
                    "frozen 64-digit store-width representation, and fdiv "
                    "with its zero-divisor axis?",
        "spec": SPEC, "date": "2026-10-15",
        "population": {
            "depths": list(DEPTHS), "shapes": list(SHAPES),
            "zd_depths": list(ZD_DEPTHS), "seeds": list(SEEDS),
            "arms": {
                "MUL_CAP": {"ops": ["mul"], "pool": list(CAP_POOL), "vars": [],
                            "note": "literals only; worst case 9^65 = 63 digits"},
                "MUL_WALL": {"ops": ["mul"], "pool": list(WALL_POOL),
                             "vars": list(VARS),
                             "note": "revised pool per 40.8 so the wall fires "
                                     "among store targets"},
                "FDIV": {"ops": list(FDIV_OPS), "pool": list(FDIV_POOL),
                         "vars": list(VARS)},
                "ZD": {"graft": "fdiv(base, sub(B, B)) with one shared "
                                "literal object", "instances": 24},
            },
        },
        "width_rule": {"W": W_MAX,
                       "binds": "the store only; emission is kernel-side "
                                "int/Fraction at any width",
                       "causes": ["width", "non_integral"],
                       "signed_store": "integral negatives carry an mc:sign "
                                       "pair at the m_res address; the read "
                                       "REQUIRES it (missing_sign)"},
        "store_arms": {
            "empty": "no prior results - the pure depth x operator measurement",
            "recall": "strictly shallower depths of the SAME arm and shape; "
                      "skips logged with cause (not_exact / non_integral / "
                      "width), a skip is never a query refusal",
        },
        "protocol": {"seeds": list(SEEDS), "z_verdict": Z_VERDICT,
                     "z_diag": list(Z_DIAG),
                     "truth": "independent int/Fraction recompute (X2.ev)"},
        "not_measured": [
            "rational prior results (a Fraction is still not a digit row)",
            "depth beyond 64", "cross-clay at depth",
            "neg/add/sub as spine operators in the mul arms",
            "mode B (stays refuted)", "MUL-CAP with X3's variables "
            "(excluded by the width arithmetic, disclosed 40.3)",
        ],
        "pre_runner_analytic": ANALYTIC,
        "per_seed": per_seed,
        "x7_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x7_opdepth.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X7"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    total_wrong = sum(s["wrong"] for s in per_seed)
    total_width = sum(s["width_skips"] for s in per_seed)
    print(f"\nX7 {'PASS' if overall else 'FAIL'} - wrong {total_wrong} | "
          f"width skips {total_width} (analytic "
          f"{ANALYTIC['wall_expected_width_skips']}) | onsets "
          f"{[s['onsets'] for s in per_seed]} | elapsed {result['elapsed_s']}s")
    print(f"wrote {out} and ledger goal_gates.X7")
    return 0 if overall else 1


# ==================================================================== smoke ===
def smoke() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    vs = {v: Fraction(VAR_VALUE[v]) for v in VARS}

    # -- analytic anchors from 40.8 (pure design arithmetic, no gate data)
    v64 = X2.ev(build("MUL_CAP", 1, 64, "LEFT"), vs)
    check("CAP depth-64 width == 49 (40.8 anchor)",
          v64.denominator == 1 and width_of(v64) == 49)
    v16 = X2.ev(build("MUL_WALL", 3, 16, "LEFT"), vs)
    check("WALL seed-3 depth-16 breaches W (40.8 anchor)", width_of(v16) > W_MAX)

    def raises(node):
        try:
            X2.ev(node, vs)
            return False
        except ZeroDivisionError:
            return True

    check("all 24 ZD grafts raise ZeroDivisionError",
          all(raises(build_zd(s, d, sh)) for s in SEEDS
              for d in ZD_DEPTHS for sh in SHAPES))

    # -- the store gate (40.2) on a fresh world
    w = build_world_x7(1)
    b = boundary_probe(w)
    check("64-digit stores, 65-digit refused with `width`, digests hold",
          b["at_64"] == "stored" and b["at_65"] == "width"
          and b["digest_moved"] and b["refused_unchanged"]
          and b["erase_restored"])
    check("a Fraction never stores (integral-only rule)",
          store_result(w, m_res("x7-smoke-frac"), Fraction(1, 2))
          == "non_integral")

    cu = Cues()
    drv = OpDriver(cu, w, Z_VERDICT)

    # -- capability cell exact, recall round trip
    e = build("MUL_CAP", 1, 4, "LEFT")
    r = drv.solve(e, vs, recall=None)
    check("CAP depth-4 LEFT exact against the exact kernel",
          r["status"] == "exact" and r["emitted"] == X2.ev(e, vs))
    small = build("MUL_CAP", 1, 2, "LEFT")
    r0 = drv.solve(small, vs, recall=None)
    key = m_res(sig_of(small))
    v2 = int(Fraction(r0["emitted"]))
    check("store_result stores the CAP sub-result",
          store_result(w, key, Fraction(r0["emitted"])) == "stored")
    recall = {sig_of(small): {"value": v2, "width": width_of(v2)}}
    r2 = drv.solve(e, vs, recall=recall)
    check("recursive recall exact, fired, and never increased reads",
          r2["status"] == "exact" and r2["recalls"] > 0
          and r2["reads"] <= r["reads"])
    erase_res(w, key, v2)

    # -- zero-divisor through the driver
    rz = drv.solve(build_zd(1, 1, "LEFT"), vs, recall=None)
    check("ZD refuses with cause zero_divisor, null emitted",
          rz["status"] == "refused" and rz["cause"] == "zero_divisor"
          and rz["emitted"] is None)

    # -- FDIV capability cell
    fe = build("FDIV", 1, 4, "LEFT")
    rf = drv.solve(fe, vs, recall=None)
    check("FDIV depth-4 LEFT exact",
          rf["status"] == "exact" and rf["emitted"] == X2.ev(fe, vs))

    # -- the constructed negative probe (40.4 X7-8)
    np_ = negative_probe(w, cu)
    check("negative probe: store, exact read, missing_sign refusal, "
          "restore, digest",
          np_["store"] == "stored" and np_["read_exact"]
          and np_["missing_sign_refused"] and np_["magnitude_never_returned"]
          and np_["restored_exact"] and np_["erase_restored"])

    # -- discipline spot checks
    bad = [(c, ad) for (c, ad) in cu.log
           if c != "MCLAY" or not ad.startswith("mc:")]
    check("cue discipline in the smoke log", not bad)
    fresh = X2.read_digits(cu, w["mc"], w, m_res("x7-smoke-fresh"), 6,
                           Z_VERDICT)
    check("never-written prior-result key refuses", fresh[0] is None)

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    out = os.path.join(ROOT, "results", "x7_opdepth_smoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"gate": "X7", "mode": "smoke",
                   "checks": [{"name": n, "ok": ok} for n, ok in checks],
                   "passed": len(checks) - len(failed),
                   "total": len(checks)}, fh, indent=1)
    return 1 if failed else 0


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
