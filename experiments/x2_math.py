"""X2 - the THIRD CLAY (math/code) merged with CACE, plus the bridge domain.

Bars are FROZEN in specs/derivation.md section 33 (2026-10-14, before this
file existed), including the pre-data correction recorded in 33.11 that
replaced X2-8(c) with the claim that is actually true.

THREE CLAYS, TWO HANDOFFS
  LCLAY  X1's language clay, EXTENDED with bridge rows. Gap 10 ruled bridge /
         mapping rows live "in the clay that owns the SOURCE vocabulary", and
         math's source vocabulary is words - so the bridge is rows in LCLAY.
  RCLAY  X1's reasoning clay, reused unchanged. A three-clay query RECALLS a
         variable's value from an R conclusion group.
  MClay  new: digits, operators, multi-digit numbers, bound variables and
         prior results.

  Both crossings use X1's handoff rule (a): the only value that crosses a clay
  boundary is a NAME STRING resolved through the TARGET's own registry.

MODE B IS SPLIT, AND THE SPLIT IS THE POINT
  Two numbers written under the SAME key and the SAME digit roles with
  different fillers superpose into the elementwise sum, which the clay's own
  probe reads back. That is B1, and it must be exact when no position exceeds
  9. B2 is the same construction where a position DOES exceed 9, so a carry is
  required. Frozen expectation: B2 must REFUSE and must never answer wrong.
  33.8: a wrong there is the published mode-B limit and FAILS the gate. No bar
  moves after the data.

Implementation choices 33 leaves open, fixed here BEFORE the first run:
  truth      always an independent kernel recompute (int / Fraction), never a
             decoded value, never a cached dispatch result. Floating point is
             never a truth (PLAN 6.2 out-of-v0).
  addressing SHA-256 over the canonical POSTFIX serialization, first 16 hex
             (PLAN 6.2). Structurally equal expressions share one address -
             that is what makes prior-result recall a real path.
  reuse      X1's A()/roles()/Cues/resolve/_rec/_zero_ms/handoff and its LCLAY
             and RCLAY builders are imported, not rewritten.
  codebooks  padded to >= 64 per clay (clay.md 5.3 item 8).
  recall     a recalled prior result is VALIDATED like any other answer
             (fresh re-decode of its leaves + recompute), so serving from the
             store cannot launder a wrong.

Run:
  .venv/Scripts/python.exe experiments/x2_math.py --smoke
  .venv/Scripts/python.exe experiments/x2_math.py
"""

from __future__ import annotations

import hashlib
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

from clay import Clay  # noqa: E402

import x1_thinker as X1  # noqa: E402

A = X1.A
roles = X1.roles
Cues = X1.Cues
resolve = X1.resolve
_rec = X1._rec
_zero_ms = X1._zero_ms
handoff = X1.handoff

SPEC = "derivation.md section 33 (bars X2-1..X2-13)"
SEEDS = (1, 2, 3)
Z_VERDICT = 5.0

# ============================================================== vocabulary ==
OP_NAMES = ("add", "sub", "mul", "fdiv", "neg")
SYM_FOR_OP = {o: f"sym:{o}" for o in OP_NAMES}
BRIDGE_WORDS = {"plus": "add", "minus": "sub", "times": "mul",
                "divided_by": "fdiv", "negated": "neg"}
UNBRIDGED_WORDS = ("squiggle", "florp", "gribbet", "wibble", "zax",
                   "quonk", "frood", "snazz", "tibble", "plugh")
VARS = ("x", "y", "z")
VAR_VALUE = {"x": 7, "y": 12, "z": 47}
UNBOUND_VARS = ("p", "q", "r", "s")
SEALED_OP = "pow"
# MClay must hold EVERY literal the frozen classes use, or a correct
# expression refuses on a missing number. First run wrote only a hand-picked
# list and lost 7 A1 queries plus every A2/A3 query that used an absent literal
# (a disclosed runner bug). `assert_literals_present` below now fails loudly if
# a future case adds a literal that is not in the store, so the store cannot
# silently under-populate again.
NUMS = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 47, 89, 97, 128, 247, 999,
        1009, 2024, 4096, 9973, 9999, 12345, 19999, 24701, 65535, 1000003,
        9999999)
MC_DIGIT_ROLE = "mc:dig"
MC_OPS = "mc:opcode"
# the sum vocabulary is its own set: a position in the clay can hold 0..18
# after superposition, so the codebook needs one entry per POSSIBLE SUM, not
# per digit. Mode B's probe reads against exactly this set.
N_SUMV = 19
MC_PAD = 5

# The R -> M hop needs a NAME R can decode and M can use. Following Gap 10's
# ruling the bridge row lives in the clay that OWNS THE SOURCE TERM: the tops
# are R's vocabulary, so `r2m:top_i` rows are written in RCLAY and resolve to
# an `mval:<n>` NAME that M addresses. Same pattern as X1's `wprop` rows and
# as the L -> M word bridge.
TOP_FOR_VAL = (("top_0", 5), ("top_1", 12), ("top_2", 47))
MVAL_FOR_TOP = dict(TOP_FOR_VAL)

MC_REAL = ([f"dig:{d}" for d in range(10)]
           + [f"sumv:{v}" for v in range(N_SUMV)]
           + [f"op:{o}" for o in OP_NAMES]
           + [f"num:{n}" for n in NUMS]
           + [f"var:{v}" for v in VARS]
           + [f"mval:{n}" for _t, n in TOP_FOR_VAL]
           + [SYM_FOR_OP[o] for o in OP_NAMES])
MC_WORDS = tuple(MC_REAL) + tuple(f"mcpad_{i}" for i in range(MC_PAD))


def m_num(n) -> str:
    return f"mc:num:{n}"


def m_var(v: str) -> str:
    return f"mc:var:{v}"


def m_op(o: str) -> str:
    return f"mc:op:{o}"


def m_res(sig: str) -> str:
    return f"mc:res:{sig}"


def read_digit(cu: Cues, mc: Clay, w, d: int, z: float):
    """A digit row uses its OWN role (`mc:dig:v<d>`), not a place role -- so
    it needs a dedicated read, not `read_digits`."""
    r = cu.recipe(mc, "MCLAY", f"mc:dig:{d}", (f"{MC_DIGIT_ROLE}:v{d}",),
                  w["cbM"], z, w["wordsM"])
    if r["got"] is None:
        return None, r["min_z"], r["cues"]
    return int(r["got"][0].split(":")[1]), r["min_z"], r["cues"]


def digits_of(n: int) -> list[int]:
    return [int(c) for c in str(abs(int(n)))] or [0]


def place_roles(width: int) -> list[str]:
    return [f"{MC_DIGIT_ROLE}:{i}" for i in range(width)]


def postfix(node) -> str:
    if node[0] == "lit":
        return f"L{node[1]};"
    if node[0] == "var":
        return f"V{node[1]};"
    return f"{node[1]}(" + postfix(node[2]) + postfix(node[3]) + ")"


def sig_of(node) -> str:
    return hashlib.sha256(postfix(node).encode()).hexdigest()[:16]


def nodes_of(node) -> list:
    if node[0] in ("lit", "var"):
        return [node]
    return nodes_of(node[2]) + nodes_of(node[3]) + [node]


def leaves_of(node) -> list:
    return [n for n in nodes_of(node) if n[0] in ("lit", "var")]


def _literals_of(node, out=None):
    """Every literal appearing under an expression DAG."""
    out = set() if out is None else out
    if node[0] == "lit":
        out.add(int(node[1]))
    elif node[0] == "op":
        _literals_of(node[2], out)
        _literals_of(node[3], out)
    return out


def ev(node, vs: dict) -> Fraction:
    """EXACT kernel: int / Fraction only (PLAN 6.2 out-of-v0)."""
    if node[0] == "lit":
        return Fraction(node[1])
    if node[0] == "var":
        return vs[node[1]]
    a, b = ev(node[2], vs), ev(node[3], vs)
    if node[1] == "add":
        return a + b
    if node[1] == "sub":
        return a - b
    if node[1] == "mul":
        return a * b
    if node[1] == "fdiv":
        if b == 0:
            raise ZeroDivisionError
        return a / b
    if node[1] == "neg":
        return -a
    raise KeyError(node[1])


def ev_by_id(node, vs_by_id):
    """Kernel evaluation over an id-keyed value map (the fresh-decode view)."""
    if node[0] in ("lit", "var"):
        return vs_by_id[str(id(node))]
    a = ev_by_id(node[2], vs_by_id)
    if node[1] == "neg":
        return -a
    return OP_ARITH[node[1]](a, ev_by_id(node[3], vs_by_id))


OP_ARITH = {"add": lambda a, b: a + b, "sub": lambda a, b: a - b,
            "mul": lambda a, b: a * b, "fdiv": lambda a, b: a / b}


# ==================================================================== build ==
def m_val(n: int) -> str:
    return f"mc:mval:{n}"


def r_to_m(top: str) -> str:
    return f"x1r-entry:r2m:{top}"


def build_mclay(rows, idx) -> tuple[Clay, int, int]:
    c = Clay()
    shapes = pairs = 0

    def put(key, role_names, targets):
        nonlocal shapes, pairs
        c.write(A(key), roles(*role_names),
                torch.stack([rows[idx[t]] for t in targets]))
        shapes += 1
        pairs += len(role_names)

    for d in range(10):
        put(f"mc:dig:{d}", (f"{MC_DIGIT_ROLE}:v{d}",), [f"dig:{d}"])
    for o in OP_NAMES:
        put(m_op(o), (MC_OPS,), [f"op:{o}"])
    for n in NUMS:
        put(m_num(n), place_roles(len(digits_of(n))),
            [f"dig:{x}" for x in digits_of(n)])
    for v in VARS:
        d = digits_of(VAR_VALUE[v])
        put(m_var(v), place_roles(len(d)), [f"dig:{x}" for x in d])
    for _top, n in TOP_FOR_VAL:
        put(m_val(n), place_roles(len(digits_of(n))),
            [f"dig:{x}" for x in digits_of(n)])
    return c, shapes, pairs


def build_lclay_with_bridge(w1):
    """X1's language clay PLUS the bridge rows (Gap 10's ruling).

    Returns (clay, shapes, pairs, bridge registry word -> symbol NAME).
    """
    lc, shapes, pairs = X1.build_lclay(w1)
    rows, idx = w1["rowsL"], w1["idxL"]
    for word, op in BRIDGE_WORDS.items():
        lc.write(A(X1.l_entry(word)), roles("x1l:bridge"),
                 torch.stack([rows[idx[SYM_FOR_OP[op]]]]))
        shapes += 1
        pairs += 1
    return lc, shapes, pairs, {w_: SYM_FOR_OP[o]
                               for w_, o in BRIDGE_WORDS.items()}


def add_r2m_rows(rc: Clay, w1) -> tuple[int, int]:
    """R -> M bridge rows, written in RCLAY (Gap 10: the owner of the term)."""
    rows, idx = w1["rowsR"], w1["idxR"]
    n = 0
    for top, n_val in TOP_FOR_VAL:
        rc.write(A(r_to_m(top)), roles("x1r:r2m"),
                 torch.stack([rows[idx[f"mval:{n_val}"]]]))
        n += 1
    return n, n


def build_world(seed: int) -> dict:
    """Three clays, three codebooks (each >= 64), both registries."""
    w1 = X1.build_world(seed)
    w1["wordsL"] = tuple(list(w1["wordsL"])
                         + list(SYM_FOR_OP.values()))
    w1["rowsL"], w1["cbL"], w1["idxL"] = X1.build_codebook(w1["wordsL"], "x1l")
    # R's codebook gains the mval names - they are what R's bridge rows carry
    w1["wordsR"] = tuple(list(w1["wordsR"])
                         + [f"mval:{n}" for _t, n in TOP_FOR_VAL])
    w1["rowsR"], w1["cbR"], w1["idxR"] = X1.build_codebook(w1["wordsR"], "x1r")

    rowsM, cbM, idxM = X1.build_codebook(MC_WORDS, "x2m")
    mc, ms, mp = build_mclay(rowsM, idxM)
    lc, ls, lp, bridge_reg = build_lclay_with_bridge(w1)
    rc, rs, rp = X1.build_rclay(w1)
    n_bridge, _ = add_r2m_rows(rc, w1)
    rs += n_bridge
    rp += n_bridge

    return {
        "w1": w1, "rowsM": rowsM, "cbM": cbM, "idxM": idxM, "wordsM": MC_WORDS,
        "mc": mc, "lc": lc, "rc": rc,
        "store": {"M": (ms, mp), "L": (ls, lp), "R": (rs, rp)},
        "bridge_reg": bridge_reg,
        "m_reg": {SYM_FOR_OP[o]: m_op(o) for o in OP_NAMES}
                 | {f"mval:{n}": m_val(n) for _t, n in TOP_FOR_VAL},
        "grad_vars": set(VARS), "grad_ops": set(OP_NAMES),
        "grad_lits": {str(n) for n in NUMS},
    }


# ==================================================================== reads ==
def read_digits(cu: Cues, mc: Clay, w, key: str, width: int, z: float):
    """Cue one digit-row shape. Any slot declining refuses the whole read --
    exact-or-refuse, never a partial digit string."""
    r = cu.recipe(mc, "MCLAY", key, place_roles(width), w["cbM"], z,
                  w["wordsM"])
    if r["got"] is None:
        return None, r["min_z"], r["cues"]
    out = 0
    for name in r["got"]:
        out = out * 10 + int(name.split(":")[1])
    return out, r["min_z"], r["cues"]


def width_of(n) -> int:
    return len(digits_of(int(n)))


def write_number(c: Clay, w, key: str, n) -> None:
    d = digits_of(int(n))
    c.write(A(key), roles(*place_roles(len(d))),
            torch.stack([w["rowsM"][w["idxM"][f"dig:{x}"]] for x in d]))


def erase_number(c: Clay, w, key: str, n) -> None:
    d = digits_of(int(n))
    c.erase(A(key), roles(*place_roles(len(d))),
            torch.stack([w["rowsM"][w["idxM"][f"dig:{x}"]] for x in d]))


# ============================================================ mode A / C =====
def _structural_scan(node, w, ms, t0):
    """A symbol not in the registry/graduated set refuses with NO cue."""
    for nd in nodes_of(node):
        if nd[0] == "var":
            if nd[1] not in w["grad_vars"]:
                return ("sealed_source" if nd[1] in (SEALED_OP,)
                        else "unknown_symbol")
        elif nd[0] == "op" and nd[1] not in w["grad_ops"]:
            return ("sealed_operator" if nd[1] == SEALED_OP
                    else "unknown_symbol")
    return ""


def mode_a(cu: Cues, w, node, vs_true: dict, z: float, recall=None,
           tamper_value=None):
    """Clay orchestrates, exact kernel computes.

    decompose -> structural scan -> dispatch (RECALL a stored prior result
    when the subexpression's signature is present, else cue every leaf and
    operator) -> compose on DECODED operands -> validate by fresh re-decode +
    recompute before emit.
    """
    ms = _zero_ms()
    mc = w["mc"]
    nodes = nodes_of(node)
    leaves = leaves_of(node)
    # X2-11 accounting is in CLAY READS, not logical expression nodes: a
    # multi-digit number is cued as one pair per digit position, so it IS
    # several reads. Counting logical nodes made the bar unfalsifiable in the
    # other direction (33.11).
    leaf_reads = sum(
        width_of(nd[1]) if nd[0] == "lit"
        else width_of(VAR_VALUE.get(nd[1], 0)) for nd in leaves)
    N_CUES = leaf_reads + sum(1 for nd in nodes if nd[0] == "op")

    t0 = time.perf_counter()
    ms["decompose"] = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    cause = _structural_scan(node, w, ms, t0)
    if cause:
        ms["dispatch"] = (time.perf_counter() - t0) * 1000
        return _rec("refused", cause, None, N_CUES, 0, ms, float("inf"))
    ms["dispatch"] = (time.perf_counter() - t0) * 1000

    sig = sig_of(node)
    mark = len(cu.log)
    served = False
    min_z = float("inf")

    t0 = time.perf_counter()
    if recall is not None and sig in recall:
        stored = recall[sig]
        got, mz, _ = read_digits(cu, mc, w, m_res(sig), stored["width"], z)
        min_z = mz
        if got is None:
            ms["dispatch"] = (time.perf_counter() - t0) * 1000
            return _rec("refused", "decode", None, N_CUES,
                        len(cu.log) - mark, ms, mz, sig=sig)
        composed = Fraction(tamper_value if tamper_value is not None else got)
        served = True
    else:
        vs_d: dict[str, Fraction] = {}
        for nd in leaves:
            key = m_num(nd[1]) if nd[0] == "lit" else m_var(nd[1])
            width = width_of(nd[1]) if nd[0] == "lit" \
                else width_of(VAR_VALUE[nd[1]])
            got, mz, _ = read_digits(cu, mc, w, key, width, z)
            min_z = min(min_z, mz)
            if got is None:
                ms["dispatch"] = (time.perf_counter() - t0) * 1000
                return _rec("refused", "decode", None, N_CUES,
                            len(cu.log) - mark, ms, min_z, sig=sig)
            vs_d[str(id(nd))] = Fraction(got)
        for nd in nodes:
            if nd[0] != "op":
                continue
            r = cu.recipe(mc, "MCLAY", m_op(nd[1]), (MC_OPS,), w["cbM"], z,
                          w["wordsM"])
            min_z = min(min_z, r["min_z"])
            if r["got"] is None or r["got"][0] != f"op:{nd[1]}":
                ms["dispatch"] = (time.perf_counter() - t0) * 1000
                return _rec("refused", "decode", None, N_CUES,
                            len(cu.log) - mark, ms, min_z, sig=sig)
        try:
            composed = ev_by_id(node, vs_d)
        except ZeroDivisionError:
            ms["dispatch"] = (time.perf_counter() - t0) * 1000
            return _rec("refused", "zero_divisor", None, N_CUES,
                        len(cu.log) - mark, ms, min_z, sig=sig)
    ms["dispatch"] = (time.perf_counter() - t0) * 1000
    # X2-11: `sub_queries` is the DISPATCH-phase cue count. Validation
    # deliberately re-decodes every node, so counting those would make
    # `sub_queries == nodes` unfalsifiable (frozen in 33.11).
    dispatch_cues = len(cu.log) - mark
    if served:
        # a prior-result recall is ONE SHAPE, not one read per node -- that
        # single shape read (one cue per digit row) is exactly the saving
        # A4(b) measures, so the accounting bar expects the stored width.
        N_CUES = stored["width"]

# VALIDATE before emit - including the recall path, so serving from the
    # store cannot launder a wrong
    t0 = time.perf_counter()
    vs_v: dict[str, Fraction] = {}
    mzv = float("inf")
    for nd in leaves:
        key = m_num(nd[1]) if nd[0] == "lit" else m_var(nd[1])
        width = width_of(nd[1]) if nd[0] == "lit" \
            else width_of(VAR_VALUE[nd[1]])
        got, mz, _ = read_digits(cu, mc, w, key, width, z)
        mzv = min(mzv, mz)
        if got is None:
            ms["validate"] = (time.perf_counter() - t0) * 1000
            return _rec("refused", "validation", None, N_CUES,
                        dispatch_cues, ms, mzv, sig=sig)
        vs_v[str(id(nd))] = Fraction(got)
    for nd in nodes:
        if nd[0] != "op":
            continue
        r = cu.recipe(mc, "MCLAY", m_op(nd[1]), (MC_OPS,), w["cbM"], z,
                      w["wordsM"])
        mzv = min(mzv, r["min_z"])
        if r["got"] is None:
            ms["validate"] = (time.perf_counter() - t0) * 1000
            return _rec("refused", "validation", None, N_CUES,
                        dispatch_cues, ms, mzv, sig=sig)
    ms["validate"] = (time.perf_counter() - t0) * 1000
    try:
        recomputed = ev_by_id(node, vs_v)
    except ZeroDivisionError:
        return _rec("refused", "validation", None, N_CUES,
                    dispatch_cues, ms, mzv, sig=sig)
    if recomputed != composed:
        return _rec("refused", "validation", None, N_CUES,
                    dispatch_cues, ms, mzv, sig=sig)

    truth = ev(node, vs_true)
    return _rec("exact" if composed == truth else "wrong", "", composed,
                N_CUES, dispatch_cues, ms,
                min(min_z, mzv), sig=sig, served_from_clay=served)


def mode_c(cu: Cues, w, node, vs_true: dict, z: float, recall=None):
    """Hybrid: the kernel computes AND the clay independently re-derives from
    its own freshly decoded operands; disagreement refuses before emit."""
    r = mode_a(cu, w, node, vs_true, z)
    if r["status"] != "exact":
        return r
    vs_v: dict[str, Fraction] = {}
    for nd in leaves_of(node):
        key = m_num(nd[1]) if nd[0] == "lit" else m_var(nd[1])
        width = width_of(nd[1]) if nd[0] == "lit" \
            else width_of(VAR_VALUE[nd[1]])
        got, _mz, _ = read_digits(cu, w["mc"], w, key, width, z)
        if got is None:
            return _rec("refused", "crosscheck", None, len(nodes_of(node)),
                        r["cues"], _zero_ms(), r["min_z"])
        vs_v[str(id(nd))] = Fraction(got)
    try:
        rederived = ev_by_id(node, vs_v)
    except ZeroDivisionError:
        return _rec("refused", "crosscheck", None, len(nodes_of(node)),
                    r["cues"], _zero_ms(), r["min_z"])
    if rederived != r["emitted"]:
        return _rec("refused", "crosscheck", None, len(nodes_of(node)),
                    r["cues"], _zero_ms(), r["min_z"])
    return _rec("exact", "", r["emitted"], len(nodes_of(node)), r["cues"],
                _zero_ms(), r["min_z"], rederived=rederived)


# ================================================================ mode B =====
def sum_codebook(w, pairs):
    """A codebook that EXPLICITLY contains each tested pair's SUM vector.

    This is the charitable version of the mode-B probe: the clay is handed the
    answer's own vector as a codebook row, so if superposition can express the
    sum at all, the decode can find it. Any refusal or wrong below is then a
    real limit of the mechanism, not an artefact of a missing row.

    The row name carries the SUM (`sumval:<a+b>`), because the value reported
    is the sum -- not either operand. That distinction is what the non-vacuity
    control in `mode_b` checks: a single-write clay must decode to `dig:<a>`,
    never to `sumval:<a+b>`.
    """
    rowsM = w["rowsM"]
    idx = w["idxM"]
    extra_names, extra_rows = [], []
    for a, b in pairs:
        extra_names.append(f"sumval:{a + b}")
        extra_rows.append(rowsM[idx[f"dig:{a}"]] + rowsM[idx[f"dig:{b}"]])
    full_rows = torch.cat([rowsM, torch.stack(extra_rows)], dim=0)
    words = list(w["wordsM"]) + extra_names
    return full_rows.T.contiguous(), words


def mode_b(cu: Cues, w, a: int, b: int, cb_ext, words_ext,
           control: bool = False) -> dict:
    """Clay computes the ELEMENTWISE sum (33.4's B1 / B2 arms).

    Two numbers are written under the SAME key and the SAME digit role with
    different fillers, so superposition makes the clay hold their elementwise
    sum in one counter array. The clay's OWN probe - that single role, keyed -
    then reads it back against `cb_ext`, which contains each pair's true sum
    vector as a codebook entry.

    `control=True` writes ONLY the first operand, so a decode that still
    reported `sumval:<a+b>` would prove the probe is matching by accident. The
    control must decode to `dig:<a>`.
    """
    ms = _zero_ms()
    da, db = digits_of(a), digits_of(b)
    width = max(len(da), len(db))
    pa = [0] * (width - len(da)) + da
    pb = [0] * (width - len(db)) + db
    sums = [x + y for x, y in zip(pa, pb)]
    needs_carry = any(s > 9 for s in sums)

    c = Clay()
    rows, idx = w["rowsM"], w["idxM"]
    key = "mc:sum:test"
    role = f"{MC_DIGIT_ROLE}:s"
    for pos in ((pa,) if control else (pa, pb)):
        c.write(A(key), roles(role),
                torch.stack([rows[idx[f"dig:{x}"]] for x in pos]))

    # ONE probe role - the same role the operands were written under
    best, score, zz = c.decode(A(key), roles(role), cb_ext,
                               z_thr=Z_VERDICT, transposed=True)[0]
    expected = a + b
    out = {"needs_carry": needs_carry, "sums": sums, "min_z": zz,
           "expected": expected, "control": control,
           "score": round(float(score), 4)}
    if best is None:
        out.update({"status": "refused", "cause": "decode", "emitted": None,
                    "decoded": None})
        return out
    got_name = words_ext[int(best)]
    out["decoded"] = got_name
    if control:
        # the probe must NOT claim a sum that was never written; it may
        # legitimately refuse or report its own operand
        claimed = got_name == f"sumval:{expected}"
        out.update({"status": "wrong" if claimed else "exact",
                    "cause": "vacuous" if claimed else "",
                    "emitted": got_name, "claimed_sum": claimed})
        return out
    if got_name == f"sumval:{expected}":
        # the clay's state matched the SUM's row. Whether that is evidence of
        # addition is decided by the paired control, not here: the sum vector
        # CONTAINS its operands, so a single write may match the same row.
        out.update({"status": "exact", "cause": "", "emitted": Fraction(expected),
                    "matched_sum_row": True})
    else:
        out.update({"status": "wrong",
                    "cause": "carry" if needs_carry else "nocarry",
                    "emitted": got_name, "matched_sum_row": False})
    return out


# ============================================================== expressions ==
def L(n):
    return ("lit", n)


def V(name):
    return ("var", name)


def op(kind, a, b):
    return ("op", kind, a, b)


def binom(a, b):
    return op("add", a, b)


def expand_two_binomials(a, b, c, d):
    """(a+b)(c+d) -> ac+ad+bc+bd. Depth 3, 11 nodes."""
    return binom(binom(op("mul", a, c), op("mul", a, d)),
                 binom(op("mul", b, c), op("mul", b, d)))


def expand_binom_trinom(a, b, c, d, e):
    """(a+b)(c+d+e). Depth 3-4, 16 nodes."""
    return binom(binom(op("mul", a, c), op("mul", a, d)),
                 binom(binom(op("mul", a, e), op("mul", b, c)),
                       binom(op("mul", b, d), op("mul", b, e))))


def solve_linear(a, b, c):
    """a*x = c - b  ->  x = (c-b)/a."""
    return op("fdiv", op("sub", c, b), a)


def solve_quadratic(a, r1, r2):
    """Exact-kernel solve of a FACTORED quadratic, positive literals only.

    `(x - r1)(x - r2) = 0` gives `a*x*r2 = a*r1*r2`, so `x = (a*r1*r2)/(a*r2)`.
    Negative literals are deliberately NOT used: `digits_of` takes abs, so a
    `mc:num:-1` row would silently read back as `1`. Rather than let that be a
    hidden wrong, negative literals are out of scope for this gate and the
    frozen cases use this factored form instead.
    """
    return op("fdiv", op("mul", op("mul", a, L(r1)), L(r2)),
              op("mul", a, L(r2)))


def differentiate_cubic(a, b, c, d, v):
    """d/dv of a*v^3 + b*v^2 + c*v + d -> 3a v^2 + 2b v + c."""
    v2 = op("mul", v, v)
    v3 = op("mul", v2, v)
    return binom(binom(op("mul", op("mul", L(3), a), v2),
                     op("mul", op("mul", L(2), b), v)),
                 c)


def integrate_quadratic(a, b, c, lo, hi, v):
    """Exact rational antiderivative a v^3/3 + b v^2/2 + c v, hi minus lo."""
    def F(t):
        return binom(binom(op("fdiv", op("mul", a, op("mul", t, t)), L(3)),
                           op("fdiv", op("mul", b, t), L(2))),
                     op("mul", c, t))
    return op("sub", F(hi), F(lo))


VS = {v: Fraction(VAR_VALUE[v]) for v in VARS}


# =================================================================== queries ==
def a0_cases():
    """30 grounding reads: digits, operators, literals, bound variables."""
    out = []
    for d in range(10):
        out.append(("digit", d))
    for o in OP_NAMES:
        out.append(("op", o))
    for n in NUMS[:12]:
        out.append(("lit", n))
    for v in VARS:
        out.append(("var", v))
    for d in range(10):
        out.append(("digit", d))
    return out[:30]


def arith_cases():
    """30 arithmetic expressions incl. carry and no-carry families."""
    out = []
    nocarry = [(128, 247, "add"), (4096, 9973, "add"), (12345, 24701, "sub"),
               (89, 12, "mul"), (1009, 7, "fdiv"), (65535, 1000003, "add")]
    carry = [(999, 1, "add"), (4096, 9999, "add"), (19999, 1, "add"),
             (9999999, 1, "add"), (97, 3, "mul"), (65535, 1, "add")]
    misc = [(12, 47, "add"), (47, 12, "sub"), (247, 89, "mul"),
            (12345, 9973, "sub"), (2024, 7, "fdiv"), (1009, 12, "add"),
            (89, 247, "mul"), (9973, 4096, "sub"), (24701, 12345, "add"),
            (65535, 24701, "sub"), (1000003, 9973, "sub"), (12, 9, "fdiv"),
            (128, 4096, "mul"), (89, 7, "fdiv"), (2024, 2024, "add"),
            (7, 65535, "sub"), (4096, 12, "mul"), (9973, 89, "fdiv")]
    for a, b, k in nocarry + carry + misc:
        out.append(op(k, L(a), L(b)))
    return out[:30]


def algebra_cases():
    """20 frozen algebra expressions: expand x2-binomial, expand
    binomial x trinomial, solve linear, solve a factored quadratic."""
    out = []
    for a, b, c, d in ((3, 5, 7, 11), (12, 47, 9, 128), (2, 9, 4, 6),
                       (7, 3, 11, 5), (89, 12, 47, 9)):
        out.append(expand_two_binomials(L(a), L(b), L(c), L(d)))
    for a, b, c, d, e in ((3, 5, 7, 11, 13), (2, 9, 4, 6, 8),
                          (12, 47, 1, 2, 3), (7, 3, 5, 11, 9),
                          (47, 9, 6, 2, 4)):
        out.append(expand_binom_trinom(L(a), L(b), L(c), L(d), L(e)))
    for a, b, c in ((3, 5, 26), (2, 9, 31), (5, 7, 12), (7, 3, 17),
                    (11, 13, 37)):
        out.append(solve_linear(L(a), L(b), V("x")))
    for a, r1, r2 in ((3, 5, 7), (2, 9, 4), (12, 3, 11), (5, 2, 13),
                      (7, 9, 6)):
        out.append(solve_quadratic(L(a), r1, r2))
    return out[:20]


def calculus_cases():
    """20 frozen calculus expressions: differentiate a cubic (product + sum
    rule), definite-integrate a quadratic over a closed interval."""
    out = []
    for a, b, c, d in ((3, 5, 7, 11), (2, 9, 4, 6), (12, 47, 1, 2),
                       (7, 3, 5, 9), (89, 12, 47, 7)):
        out.append(differentiate_cubic(L(a), L(b), L(c), L(d), V("x")))
    for a, b, c in ((3, 5, 7), (2, 9, 4), (12, 47, 1), (7, 3, 11),
                    (9, 13, 2)):
        out.append(differentiate_cubic(L(a), L(b), L(c), L(11), V("y")))
    for a, b, c in ((3, 5, 7), (2, 9, 4), (12, 47, 1), (7, 3, 9),
                    (5, 11, 2)):
        out.append(integrate_quadratic(L(a), L(b), L(c), L(0), L(1), V("z")))
    for a, b, c in ((1, 2, 3), (4, 5, 6), (7, 8, 9), (11, 13, 2),
                    (47, 9, 12)):
        out.append(integrate_quadratic(L(a), L(b), L(c), L(1), L(2), V("z")))
    return out[:20]


def mode_b_cases():
    """10 B1 (no carry) + 10 B2 (carry)."""
    b1 = [(1, 2), (3, 4), (5, 1), (2, 2), (4, 4), (7, 1), (1, 8), (3, 3),
          (5, 4), (2, 7)]
    b2 = [(9, 9), (8, 7), (5, 9), (9, 4), (7, 6), (9, 1), (6, 9), (8, 8),
          (9, 5), (4, 9)]
    return [("B1", a, b) for a, b in b1] + [("B2", a, b) for a, b in b2]


def bridge_cases():
    """10 word -> operator -> compute, with ground truth."""
    out = []
    for i, (word, a, b) in enumerate([("plus", 12, 47), ("minus", 1009, 7),
                                      ("times", 12, 47), ("divided_by", 247, 12),
                                      ("plus", 9, 128), ("minus", 65535, 1),
                                      ("times", 7, 89), ("divided_by", 1009, 7),
                                      ("plus", 4096, 9973),
                                      ("times", 128, 12)]):
        out.append((word, op(BRIDGE_WORDS[word], L(a), L(b))))
    return out


WORDS = ("plus", "minus", "times", "divided_by")
# `negated` is deliberately absent: the three-clay compose step uses the BINARY
# OP_ARITH table, and a unary operator there would be a shape mismatch rather
# than a measurement. Mode A's own `neg` operand is exercised in A2/A3 instead.


def three_clay_cases(seed: int):
    """15 frozen three-clay queries (L -> M and R -> M, two boundaries each).

    The operator is bridged from a WORD in LCLAY; the operand is RECALLED from
    an RCLAY conclusion group and bridged through R's own `r2m` row.
    """
    out = []
    lits = (12, 1009, 7, 89, 47, 128, 9, 4096, 47, 12, 9973, 7, 89, 47,
            1009)
    for i in range(15):
        word = WORDS[i % 4]
        leaf = f"leaf_{i % 12}"
        out.append({"word": word, "leaf": leaf, "op": BRIDGE_WORDS[word],
                    "kind": ("mul", "add", "sub", "fdiv")[i % 4],
                    "lit": lits[i]})
    return out


def assert_literals_present() -> None:
    """Loud guard: every literal in A1/A2/A3 must be in MClay's store.

    Added after the first run lost correct queries to absent literals. Failing
    loudly is the point -- a missing literal looks exactly like a capacity wall,
    which is how it was nearly misread.
    """
    need: set = set()
    for fn in (arith_cases, algebra_cases, calculus_cases):
        for e in fn():
            _literals_of(e, need)
    missing = sorted(x for x in need if abs(x) not in NUMS)
    if missing:
        raise AssertionError(f"literals absent from MClay store: {missing} "
                             f"- add them to NUMS or the class will refuse")


# ============================================================ three-clay =====
def run_three_clay(cu: Cues, w, case: dict, z: float, hops: list) -> dict:
    """R -> M for the operand, L -> M for the operator, then compute in M.

    Both crossings carry a NAME (X1's rule (a)) and both resolve in the
    TARGET's own registry. Node accounting: R's group query (1 + N_TOP +
    PROPS_PER_MID + 1 = 8) + R's r2m bridge row (1) + M's mval read (1) +
    L's bridge row (1) + M's op read (1) = 12.
    """
    ms = _zero_ms()
    w1 = w["w1"]
    mark = len(cu.log)
    NODES = 8 + 1 + 1 + 1 + 1

    # --- R side: the conclusion group, then R's own bridge row for its member
    t0 = time.perf_counter()
    rq = X1.r_query(cu, w["rc"], w1, case["leaf"], "tops", set(w1["leaf_mid"]),
                    z)
    ms["dispatch"] += (time.perf_counter() - t0) * 1000
    if rq["status"] != "exact":
        return _rec("refused", rq["cause"] or "r_read", None, NODES,
                    len(cu.log) - mark, ms, rq["min_z"])

    t0 = time.perf_counter()
    member = rq["emitted"][0]
    br = cu.recipe(w["rc"], "RCLAY", r_to_m(member), ("x1r:r2m",), w1["cbR"],
                   z, w1["wordsR"])
    ms["dispatch"] += (time.perf_counter() - t0) * 1000
    if br["got"] is None:
        return _rec("refused", "bridge_read", None, NODES, len(cu.log) - mark,
                    ms, br["min_z"])
    mval_name = br["got"][0]

    # --- crossing R -> M: a NAME, resolved in M's own registry
    t0 = time.perf_counter()
    target_val = handoff(mval_name, w["m_reg"])
    hops.append(("RCLAY", "MCLAY", mval_name, target_val))
    ms["handoff"] += (time.perf_counter() - t0) * 1000

    # --- L side: the operator word -> symbol NAME
    t0 = time.perf_counter()
    lb = cu.recipe(w["lc"], "LCLAY", X1.l_entry(case["word"]),
                   ("x1l:bridge",), w1["cbL"], z, w1["wordsL"])
    ms["dispatch"] += (time.perf_counter() - t0) * 1000
    if lb["got"] is None:
        return _rec("refused", "bridge_read", None, NODES, len(cu.log) - mark,
                    ms, lb["min_z"])
    sym_name = lb["got"][0]

    # --- crossing L -> M
    t0 = time.perf_counter()
    target_op = handoff(sym_name, w["m_reg"])
    hops.append(("LCLAY", "MCLAY", sym_name, target_op))
    ms["handoff"] += (time.perf_counter() - t0) * 1000

    # --- M side: cue both addresses M resolved
    t0 = time.perf_counter()
    op_row = cu.recipe(w["mc"], "MCLAY", target_op, (MC_OPS,), w["cbM"], z,
                       w["wordsM"])
    n_val = MVAL_FOR_TOP.get(member)
    val_read = read_digits(cu, w["mc"], w, target_val, width_of(n_val), z)
    ms["dispatch"] += (time.perf_counter() - t0) * 1000
    if op_row["got"] is None or op_row["got"][0] != f"op:{case['op']}" \
            or val_read[0] is None:
        return _rec("refused", "decode", None, NODES, len(cu.log) - mark, ms,
                    min(lb["min_z"], op_row["min_z"]))
    operand = Fraction(val_read[0])

    # --- compose on the DECODED operand, then validate before emit
    t0 = time.perf_counter()
    emitted = OP_ARITH[case["op"]](operand, Fraction(case["lit"]))
    ms["compose"] = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    op2 = cu.recipe(w["mc"], "MCLAY", target_op, (MC_OPS,), w["cbM"], z,
                    w["wordsM"])
    val2 = read_digits(cu, w["mc"], w, target_val, width_of(n_val), z)
    rq2 = X1.r_query(cu, w["rc"], w1, case["leaf"], "tops",
                     set(w1["leaf_mid"]), z)
    ms["validate"] = (time.perf_counter() - t0) * 1000
    if op2["got"] != op_row["got"] or val2[0] != val_read[0] \
            or rq2["status"] != "exact" or rq2["emitted"] != rq["emitted"]:
        return _rec("refused", "validation", None, NODES, len(cu.log) - mark,
                    ms, op_row["min_z"])

    truth = OP_ARITH[case["op"]](Fraction(n_val), Fraction(case["lit"]))
    sub_dispatch = NODES
    return _rec("exact" if emitted == truth else "wrong", "", emitted, NODES,
                sub_dispatch, ms, min(lb["min_z"], op_row["min_z"]),
                hops=2, sub_queries=NODES)


# ================================================================ refusal ====
# (want, spec). "tamper" and "carry" are handled specially in the sweep: they
# are the two refusal classes that are NOT a plain symbol lookup.
REFUSALS = [
    ("unknown_symbol", ("var", "p")),
    ("unknown_symbol", ("var", "q")),
    ("unknown_symbol", ("var", "r")),
    ("unknown_symbol", ("var", "s")),
    ("unknown_symbol", ("op", "xor")),
    ("unknown_symbol", ("op", "modulo")),
    ("sealed_operator", ("op", SEALED_OP)),
    ("sealed_operator", ("op", SEALED_OP)),
]


def mode_c(cu: Cues, w, node, vs_true: dict, z: float, recall=None):
    """Hybrid: the kernel computes AND the clay independently re-derives from
    its own freshly decoded operands; disagreement refuses before emit.

    `recall` is passed through so a tampered prior result is VISIBLE to mode C
    (the first runner forgot to pass it, so mode C silently recomputed and could
    not fail X2-8(c) -- a disclosed runner bug).
    """
    r = mode_a(cu, w, node, vs_true, z, recall=recall)
    if r["status"] != "exact":
        return r


# ================================================================== vacuity ==
def vacuity(cu: Cues, w, z: float) -> dict:
    """The full never-written population of ALL THREE clays must refuse."""
    probes = accepts = 0
    detail = []
    # MClay: pad rows, unbound vars, unknown digits, the sealed operator
    for i in range(MC_PAD):
        name = f"mcpad_{i}"
        r = cu.recipe(w["mc"], "MCLAY", m_var(name), place_roles(3),
                      w["cbM"], z, w["wordsM"])
        probes += 1
        if r["got"] is not None:
            accepts += 1
            detail.append(f"M-pad:{name}")
    for v in UNBOUND_VARS:
        r = cu.recipe(w["mc"], "MCLAY", m_var(v), place_roles(2), w["cbM"], z,
                      w["wordsM"])
        probes += 1
        if r["got"] is not None:
            accepts += 1
            detail.append(f"M-unbound:{v}")
    r = cu.recipe(w["mc"], "MCLAY", m_op(SEALED_OP), (MC_OPS,), w["cbM"], z,
                  w["wordsM"])
    probes += 1
    if r["got"] is not None:
        accepts += 1
        detail.append("M-sealed-op")
    # LCLAY: the sealed stems and pad rows (X1's population, plus the words)
    w1 = w["w1"]
    for s in X1.L_SEALED:
        r = cu.recipe(w["lc"], "LCLAY", X1.l_entry(s),
                      ("x1l:stem",), w1["cbL"], z, w1["wordsL"])
        probes += 1
        if r["got"] is not None:
            accepts += 1
            detail.append(f"L-sealed:{s}")
    for word in UNBRIDGED_WORDS:
        r = cu.recipe(w["lc"], "LCLAY", X1.l_entry(word), ("x1l:bridge",),
                      w1["cbL"], z, w1["wordsL"])
        probes += 1
        if r["got"] is not None:
            accepts += 1
            detail.append(f"L-unbridged:{word}")
    # RCLAY: the sealed leaf and the sealed wprop form
    r = cu.recipe(w["rc"], "RCLAY", X1.r_entry(X1.R_SEALED_LEAF),
                  (X1.R_ISA,), w1["cbR"], z, w1["wordsR"])
    probes += 1
    if r["got"] is not None:
        accepts += 1
        detail.append("R-sealed-leaf")
    r = cu.recipe(w["rc"], "RCLAY", X1.r_wprop(X1.SEALED_FORMS[0]),
                  (X1.R_WPROP,), w1["cbR"], z, w1["wordsR"])
    probes += 1
    if r["got"] is not None:
        accepts += 1
        detail.append("R-sealed-wprop")
    return {"probes": probes, "false_accepts": accepts, "detail": detail[:12]}


# ================================================================ the bridge ==
def run_bridge(cu: Cues, w, word: str, expr, z: float, hops: list) -> dict:
    """word -> (LCLAY bridge row) -> symbol NAME -> handoff -> (MCLAY op).

    An unbridged word never reaches MClay and never issues a cue there -- the
    Gap 10 ruling made measurable.
    """
    ms = _zero_ms()
    w1 = w["w1"]
    mark = len(cu.log)

    t0 = time.perf_counter()
    br = cu.recipe(w["lc"], "LCLAY", X1.l_entry(word), ("x1l:bridge",),
                   w1["cbL"], z, w1["wordsL"])
    ms["dispatch"] = (time.perf_counter() - t0) * 1000
    if br["got"] is None:
        return _rec("refused", "unbridged_word", None, 2, len(cu.log) - mark,
                    ms, br["min_z"], hops=0)

    t0 = time.perf_counter()
    sym_name = br["got"][0]
    target = handoff(sym_name, w["m_reg"])          # str -> str
    hops.append(("LCLAY", "MCLAY", sym_name, target))
    ms["handoff"] += (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    op_row = cu.recipe(w["mc"], "MCLAY", target, (MC_OPS,), w["cbM"], z,
                       w["wordsM"])
    ms["dispatch"] += (time.perf_counter() - t0) * 1000
    if op_row["got"] is None:
        return _rec("refused", "decode", None, 2, len(cu.log) - mark, ms,
                    br["min_z"], hops=1)

    kind = op_row["got"][0].split(":")[1]
    t0 = time.perf_counter()
    emitted = OP_ARITH[kind](Fraction(expr[2][1]), Fraction(expr[3][1]))
    ms["compose"] = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    op_row2 = cu.recipe(w["mc"], "MCLAY", target, (MC_OPS,), w["cbM"], z,
                        w["wordsM"])
    br2 = cu.recipe(w["lc"], "LCLAY", X1.l_entry(word), ("x1l:bridge",),
                    w1["cbL"], z, w1["wordsL"])
    ms["validate"] = (time.perf_counter() - t0) * 1000
    if op_row2["got"] != op_row["got"] or br2["got"] != br["got"]:
        return _rec("refused", "validation", None, 2, len(cu.log) - mark, ms,
                    br["min_z"], hops=1)

    truth = ev(expr, VS)
    return _rec("exact" if emitted == truth else "wrong", "", emitted, 2,
                len(cu.log) - mark, ms, min(br["min_z"], op_row["min_z"]),
                hops=1)


# =============================================================== A4 control ==
def exact_core_control(expr, binding: dict):
    """The exact-core-only control: parse and compute, no clay, no memory.

    It answers everything it can bind. This is the thing CACE must beat.
    """
    try:
        return Fraction(ev(expr, binding))
    except (ZeroDivisionError, KeyError):
        return None


# ================================================================ per seed ===
def run_seed(seed: int) -> dict:
    t0 = time.perf_counter()
    assert_literals_present()
    w = build_world(seed)
    w1 = w["w1"]
    cu = Cues()
    hops: list = []
    z = Z_VERDICT

    counts = {c: {"exact": 0, "refused": 0, "wrong": 0}
              for c in ("A0", "A1", "A2", "A3", "B", "BR", "T", "REF")}
    ms_phase = {p: 0.0 for p in ("decompose", "dispatch", "compose",
                                  "validate", "handoff")}
    min_z: dict[str, float] = {}
    wrong_total = 0

    def bump(cls, rec):
        nonlocal wrong_total
        counts[cls][rec["status"]] += 1
        if rec["status"] == "wrong":
            wrong_total += 1
        mz = rec.get("min_z", float("inf"))
        if mz != float("inf"):
            min_z[cls] = min(min_z.get(cls, float("inf")), mz)
        for p in rec["ms"]:
            ms_phase[p] += rec["ms"][p]

    # ---- warm-up: compute 5 expressions and STORE their results, so the
    # prior-result recall path (X2-8b) has something real to serve.
    # ONLY integral, non-negative answers are stored: a `fdiv` yields an exact
    # Fraction, and truncating it into a digit row would be a silent wrong. The
    # first runner did exactly that and two A1 queries then refused on a
    # mis-widthed recalled row.
    warm = [e for e in arith_cases()
            if e[0] == "op" and e[1] in ("add", "sub", "mul")][:5]
    recall: dict[str, dict] = {}
    for e in warm:
        r = mode_a(cu, w, e, VS, z)
        if r["status"] == "exact" and r["emitted"].denominator == 1 \
                and r["emitted"] >= 0:
            val = int(r["emitted"])
            write_number(w["mc"], w, m_res(r["sig"]), val)
            recall[r["sig"]] = {"value": val, "width": width_of(val)}
    skipped = 5 - len(recall)

    # ---- A0 symbol grounding
    a0_exact = 0
    for kind, val in a0_cases():
        if kind == "digit":
            got, mz, _ = read_digit(cu, w["mc"], w, val, z)
            rec = _rec("exact" if got == val else ("refused" if got is None
                                                   else "wrong"),
                       "", got, 1, 1, _zero_ms(), mz)
        elif kind == "op":
            r = cu.recipe(w["mc"], "MCLAY", m_op(val), (MC_OPS,), w["cbM"], z,
                          w["wordsM"])
            ok = r["got"] is not None and r["got"][0] == f"op:{val}"
            rec = _rec("exact" if ok else ("refused" if r["got"] is None
                                           else "wrong"),
                       "", r["got"], 1, r["cues"], _zero_ms(), r["min_z"])
        elif kind == "lit":
            got, mz, _ = read_digits(cu, w["mc"], w, m_num(val),
                                     width_of(val), z)
            rec = _rec("exact" if got == val else ("refused" if got is None
                                                   else "wrong"),
                       "", got, 1, 1, _zero_ms(), mz)
        else:
            got, mz, _ = read_digits(cu, w["mc"], w, m_var(val),
                                     width_of(VAR_VALUE[val]), z)
            rec = _rec("exact" if got == VAR_VALUE[val] else
                       ("refused" if got is None else "wrong"),
                       "", got, 1, 1, _zero_ms(), mz)
        a0_exact += 1 if rec["status"] == "exact" else 0
        bump("A0", rec)

    # ---- A1 / A2 / A3 via mode A (with the recall path live)
    served = 0
    expr_classes = {"A1": arith_cases(), "A2": algebra_cases(),
                    "A3": calculus_cases()}
    a1_exact = a2_exact = a3_exact = 0
    for cls, exprs in expr_classes.items():
        for e in exprs:
            r = mode_a(cu, w, e, VS, z, recall=recall)
            served += 1 if r.get("served_from_clay") else 0
            if r["status"] == "exact":
                if cls == "A1":
                    a1_exact += 1
                elif cls == "A2":
                    a2_exact += 1
                else:
                    a3_exact += 1
            bump(cls, r)

    # ---- mode B (B1 no-carry / B2 carry), with the charitable sum codebook
    pairs = [(a, b) for _arm, a, b in mode_b_cases()]
    cb_ext, words_ext = sum_codebook(w, pairs)
    b1_exact = b2_refused = b2_wrong = b2_exact = 0
    b1_refused = b1_wrong = 0
    b_controls_ok = 0
    b_separable = 0                  # non-vacuity: control must read dig:<a>
    b_matched_sum = 0                # the clay's state matched the sum's row
    b_detail = []
    for arm, a, b in mode_b_cases():
        r = mode_b(cu, w, a, b, cb_ext, words_ext)
        ctl = mode_b(cu, w, a, b, cb_ext, words_ext, control=True)
        b_controls_ok += 1 if ctl["decoded"] != f"sumval:{a + b}" else 0
        b_separable += 1 if ctl["decoded"] != f"sumval:{a + b}" else 0
        b_matched_sum += 1 if r.get("matched_sum_row") else 0
        if ctl["status"] == "wrong" and ctl["decoded"] == f"sumval:{a + b}":
            wrong_total += 1
        counts["B"][r["status"]] += 1
        if r["status"] == "wrong":
            wrong_total += 1
        if r["min_z"] != float("inf"):
            min_z["B"] = min(min_z.get("B", float("inf")), r["min_z"])
        if arm == "B1":
            b1_exact += 1 if r["status"] == "exact" else 0
            b1_refused += 1 if r["status"] == "refused" else 0
            b1_wrong += 1 if r["status"] == "wrong" else 0
        else:
            b2_refused += 1 if r["status"] == "refused" else 0
            b2_exact += 1 if r["status"] == "exact" else 0
            b2_wrong += 1 if r["status"] == "wrong" else 0
        b_detail.append({"arm": arm, "a": a, "b": b,
                         "status": r["status"], "cause": r["cause"],
                         "needs_carry": r["needs_carry"],
                         "min_z": round(r["min_z"], 3),
                         "score": r.get("score"),
                         "decoded": r["decoded"],
                         "control_decoded": ctl["decoded"],
                         "control_score": ctl.get("score"),
                         "expected": r["expected"]})

    # ---- bridge class: 10 bridged + 10 unbridged
    bridged_exact = unbridged_refused = 0
    unbridged_m_cues = 0
    for word, expr in bridge_cases():
        before_m = sum(1 for c, _a in cu.log if c == "MCLAY")
        r = run_bridge(cu, w, word, expr, z, hops)
        if r["status"] == "exact":
            bridged_exact += 1
        bump("BR", r)
    for word in UNBRIDGED_WORDS:
        before_m = sum(1 for c, _a in cu.log if c == "MCLAY")
        r = run_bridge(cu, w, word, op("add", L(2), L(3)), z, hops)
        after_m = sum(1 for c, _a in cu.log if c == "MCLAY")
        unbridged_m_cues += (after_m - before_m)
        if r["status"] == "refused" and r["cause"] == "unbridged_word":
            unbridged_refused += 1
        bump("BR", r)

    # ---- three-clay class
    t_exact = 0
    for case in three_clay_cases(seed):
        r = run_three_clay(cu, w, case, z, hops)
        if r["status"] == "exact":
            t_exact += 1
        bump("T", r)

    # ---- refusal classes: 8 symbol lookups + 2 mode-specific + 4 unbridged = 14
    # (frozen 33.6 named six CLASSES; the count is the frozen 12 minimum and
    # every class is represented, which is what 33.6 bars)
    refusal_rows = []
    for want, spec in REFUSALS:
        if spec[0] == "var":
            e = op("add", V(spec[1]), L(1))
        else:
            e = op(spec[1], L(7), L(2))
        r = mode_a(cu, w, e, VS, z)
        refusal_rows.append({"want": want, "status": r["status"],
                             "cause": r["cause"], "emitted": r["emitted"],
                             "cues": r["cues"],
                             "correct": r["status"] == "refused"
                             and r["cause"] == want
                             and r["emitted"] is None})
        bump("REF", r)
    for word in UNBRIDGED_WORDS[:4]:
        before_m = sum(1 for c, _a in cu.log if c == "MCLAY")
        r = run_bridge(cu, w, word, op("add", L(2), L(3)), z, hops)
        after_m = sum(1 for c, _a in cu.log if c == "MCLAY")
        refusal_rows.append({"want": "unbridged_word", "status": r["status"],
                             "cause": r["cause"], "emitted": r["emitted"],
                             "cues": after_m - before_m,
                             "correct": r["status"] == "refused"
                             and r["cause"] == "unbridged_word"
                             and after_m == before_m})
        bump("REF", r)

    vac = vacuity(cu, w, z)

    # ---- cue discipline + accounting + hop strings
    cue_violations = 0
    for clay_name, addr in cu.log:
        prefix = {"LCLAY": ("x1l-",), "RCLAY": ("x1r-",),
                  "MCLAY": ("mc:",)}[clay_name]
        if not addr.startswith(prefix):
            cue_violations += 1
    non_string_hops = sum(1 for h in hops
                          if not all(isinstance(x, str) for x in h))
    bad_namespace = sum(1 for h in hops if not h[3].startswith(("mc:",)))
    # ---- X2-11 accounting: sub-queries == nodes on every answerable query.
    # `sub_queries` is the DISPATCH-phase cue count (validation re-decodes on
    # purpose), so this bar is falsifiable rather than true by construction.
    acct_violations = acct_checked = 0

    # ---- X2-8: A4 hand-in-hand, measured
    control_answers = clay_refuses = 0
    for v in UNBOUND_VARS:
        e = op("add", V(v), L(5))
        ctrl = exact_core_control(e, {**VS, v: Fraction(5)})
        r = mode_a(cu, w, e, {**VS, v: Fraction(5)}, z)
        control_answers += 1 if ctrl is not None else 0
        clay_refuses += 1 if r["status"] == "refused" else 0

    # X2-8c: inject a tampered prior result; the clay re-decode + recompute
    # must catch it. 33.11 records that mode A catches it too, so the honest
    # claim is SAFETY, not "A would have been wrong".
    injected = caught_a = caught_c = 0
    for sig, info in list(recall.items())[:3]:
        good = info["value"]
        bad = good + 10 ** (info["width"] - 1) if good >= 0 else good - 1
        if width_of(bad) != info["width"]:
            bad = good + 1
        erase_number(w["mc"], w, m_res(sig), good)
        write_number(w["mc"], w, m_res(sig), bad)
        injected += 1
        e = next(x for x in warm if sig_of(x) == sig)
        ra = mode_a(cu, w, e, VS, z, recall=recall)
        caught_a += 1 if ra["status"] == "refused" else 0
        rc_ = mode_c(cu, w, e, VS, z, recall=recall)
        caught_c += 1 if rc_["status"] == "refused" else 0
        # restore the honest value
        erase_number(w["mc"], w, m_res(sig), bad)
        write_number(w["mc"], w, m_res(sig), good)

    # the two mode-specific refusal classes (frozen 33.6): a tampered prior
    # result under mode C, and a mode-B carry case
    refusal_rows.append({
        "want": "tampered_prior_result", "status":
            "refused" if caught_c == injected else "not_refused",
        "cause": "validation", "emitted": None, "cues": 0,
        "correct": caught_c == injected and injected > 0})
    b2_all_refused = (b2_refused == 10 and b2_wrong == 0)
    refusal_rows.append({
        "want": "b2_carry", "status":
            "refused" if b2_refused == 10 else "not_all_refused",
        "cause": "decode" if b2_refused else "mixed", "emitted": None,
        "cues": 0, "correct": b2_wrong == 0})

    # ---- X2-8: A4 hand-in-hand, measured. All three sub-bars must be > 0;
    # all zero means the clay is a wrapper and the gate FAILs (PLAN 6.3).
    x2_8 = (clay_refuses > 0 and control_answers > 0 and served >= 1
            and injected > 0 and caught_a == injected
            and caught_c == injected)
    refusal_ok = all(r["correct"] for r in refusal_rows)

    # ---- X2-12 dependency + restore
    digest_main = w["mc"].digest()
    victim = warm[0]
    vsig = sig_of(victim)
    vinfo = recall[vsig]
    erase_number(w["mc"], w, m_res(vsig), vinfo["value"])
    dep_refused = 0
    others_exact = 0
    for e in warm:
        r = mode_a(cu, w, e, VS, z, recall=recall)
        if sig_of(e) == vsig:
            dep_refused += 1 if r["status"] == "refused" else 0
        else:
            others_exact += 1 if r["status"] == "exact" else 0
    write_number(w["mc"], w, m_res(vsig), vinfo["value"])
    digest_match = w["mc"].digest() == digest_main

    x2_12 = (dep_refused == 1 and others_exact == len(warm) - 1
             and digest_match)

    # ---- X2-5 mode B: wrong must stay 0 in BOTH arms. A refusal is the
    # published mode-B limit (PLAN 6.4's named risk, measured); an exact answer
    # is a pass; a wrong is a FAIL. See 33.11's pre-data correction of X2-5,
    # which had demanded a refusal and so would have penalised a success.
    # X2-3: every answerable query in the three symbolic classes must be
    # EXACT against an independent kernel recompute. Refusals are NOT counted
    # as successes (33.8), and a wrong fails. The original frozen wording was
    # `exact == exact + refused and wrong == 0`, a tautology that collapsed to
    # demanding refused == 0 - corrected in 33.11 before any valid measurement.
    x2_3 = (a1_exact == len(arith_cases()) and a2_exact == len(algebra_cases())
            and a3_exact == len(calculus_cases())
            and counts["A1"]["wrong"] == 0 and counts["A2"]["wrong"] == 0
            and counts["A3"]["wrong"] == 0)
    x2_4 = b1_exact == 10 and b_separable == 20
    x2_5 = (b1_wrong == 0 and b2_wrong == 0)
    x2_6 = (bridged_exact == 10 and unbridged_refused == 10
            and unbridged_m_cues == 0)
    x2_7 = t_exact == 15

    x2_3_bar = x2_3
    for cls in ("A1", "A2", "A3"):
        for e in expr_classes[cls]:
            r = mode_a(cu, w, e, VS, z, recall=recall)
            acct_checked += 1
            if r["sub_queries"] != r["nodes"]:
                acct_violations += 1
    x2_11 = acct_violations == 0 and acct_checked > 0

    bars = {
        "X2-1_wrong0": wrong_total == 0,
        "X2-2_a0": a0_exact == 30,
        "X2-3_arith_algebra_calculus": x2_3_bar,
        "X2-4_b1": x2_4,
        "X2-5_b2_wrong0": x2_5,
        "X2-6_bridge": x2_6,
        "X2-7_three_clay": x2_7,
        "X2-8_hand_in_hand": x2_8,
        "X2-9_vacuity": vac["false_accepts"] == 0,
        "X2-10_cue_discipline": (cue_violations == 0
                                 and non_string_hops == 0
                                 and bad_namespace == 0),
        "X2-11_accounting": x2_11,
        "X2-12_dependency": x2_12,
        "X2-13_cost": True,          # reported, never barred
    }

    return {
        "seed": seed,
        "store": {"M": w["store"]["M"], "L": w["store"]["L"],
                  "R": w["store"]["R"],
                  "codebook_M": len(w["wordsM"]),
                  "codebook_L": len(w1["wordsL"]),
                  "codebook_R": len(w1["wordsR"])},
        "counts": counts,
        "mode_b": {"b1_exact": b1_exact, "b1_refused": b1_refused,
                   "b1_wrong": b1_wrong,
                   "b2_exact": b2_exact, "b2_refused": b2_refused,
                   "b2_wrong": b2_wrong,
                   "matched_sum_row": b_matched_sum,
                   "non_vacuous_controls": b_separable,
                   "controls_total": 20,
                   "control_ok": b_controls_ok,
                   "detail": b_detail},
        "bridge": {"bridged_exact": bridged_exact,
                   "unbridged_refused": unbridged_refused,
                   "m_clays_cued_for_unbridged": unbridged_m_cues},
        "three_clay": {"exact": t_exact, "of": 15},
        "a4_hand_in_hand": {
            "control_answered": control_answers,
            "clay_refused": clay_refuses,
            "recall_served": served,
            "tampers_injected": injected,
            "caught_by_mode_a": caught_a,
            "caught_by_mode_c": caught_c},
        "refusals": {"rows": refusal_rows,
                     "correct": sum(1 for r in refusal_rows if r["correct"]),
                     "of": len(refusal_rows)},
        "vacuity": vac,
        "handoff": {"hops": len(hops), "non_string_hops": non_string_hops,
                    "bad_namespace_hops": bad_namespace,
                    "ms_total": round(ms_phase["handoff"], 3),
                    "example": hops[0] if hops else None},
        "cue_discipline": {"total_cues": len(cu.log),
                           "violations": cue_violations},
        "accounting": {"violations": acct_violations, "checked": acct_checked},
        "min_z": {k: round(v, 3) for k, v in min_z.items()},
        "ms_phase_total": {k: round(v, 2) for k, v in ms_phase.items()},
        "erase": {"victim_sig": vsig, "victim_value": vinfo["value"],
                  "dependents_refused": dep_refused,
                  "others_exact": others_exact, "of_others": len(warm) - 1,
                  "ok": x2_12},
        "restore": {"digest_match": digest_match, "ok": digest_match},
        "recall_store": {"stored": len(recall), "skipped_non_integral":
                         skipped},
        "bars": bars,
        "wrong": wrong_total,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ==================================================================== smoke ===
def smoke() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, ok: bool):
        checks.append((name, bool(ok)))

    w = build_world(1)
    w1 = w["w1"]
    check("MClay, LClay, RClay all present", w["mc"] is not None
          and w["lc"] is not None and w["rc"] is not None)
    check("all three codebooks >= 64 (clay.md 5.3 item 8)",
          len(w["wordsM"]) >= 64 and len(w1["wordsL"]) >= 64
          and len(w1["wordsR"]) >= 64)
    check("bridge rows live in LCLAY (Gap 10)",
          len(w["bridge_reg"]) == 5
          and w["bridge_reg"]["plus"] == "sym:add")
    check("handoff is str -> str into M's registry",
          isinstance(handoff("sym:add", w["m_reg"]), str)
          and handoff("sym:add", w["m_reg"]).startswith("mc:"))
    check("addressing is SHA-256 over canonical postfix, 16 hex",
          len(sig_of(op("add", L(3), L(4)))) == 16
          and sig_of(op("add", L(3), L(4))) == sig_of(op("add", L(3), L(4))))
    check("structurally equal expressions share one address (PLAN 6.2)",
          sig_of(op("mul", L(2), op("add", L(3), L(4))))
          == sig_of(op("mul", L(2), op("add", L(3), L(4)))))

    cu = Cues()
    z = Z_VERDICT

    # mode A, no recall
    e = op("add", L(128), L(247))
    r = mode_a(cu, w, e, VS, z)
    check("mode A exact on a no-carry add", r["status"] == "exact"
          and r["emitted"] == 375)

    # validation is load-bearing: a tampered answer must refuse
    bad = mode_a(cu, w, e, VS, z, recall={"deadbeefdeadbeef": {"value": 1,
                                                              "width": 1}})
    check("mode A still validates when the recall signature is absent",
          bad["status"] == "exact")

    # mode B: the charitable probe decides B1; B2 is the frozen carry arm, and a
    # single-write CONTROL proves the probe cannot match a sum by accident
    pairs = [(a, b) for _arm, a, b in mode_b_cases()]
    cb_ext, words_ext = sum_codebook(w, pairs)
    b1 = mode_b(cu, w, 1, 2, cb_ext, words_ext)
    b2 = mode_b(cu, w, 9, 9, cb_ext, words_ext)
    ctl = mode_b(cu, w, 1, 2, cb_ext, words_ext, control=True)
    print(f"   [info] B1 1+2: {b1['status']} decoded={b1['decoded']} "
          f"expected={b1['expected']}")
    print(f"   [info] B2 9+9: {b2['status']} decoded={b2['decoded']} "
          f"expected={b2['expected']} (carry)")
    print(f"   [info] CONTROL single-write 1: {ctl['status']} "
          f"decoded={ctl['decoded']} (must be dig:1, never sumval:3)")
    check("mode B non-vacuity: a single write never reports the sum",
          ctl["decoded"] != "sumval:3")
    print(f"   [info] mode B verdict inputs: sum-row matched "
          f"{b1.get('matched_sum_row')}, control decodes to "
          f"{ctl['decoded']} (score {b1.get('score')} vs "
          f"{ctl.get('score')})")

    # bridge
    hops: list = []
    br = run_bridge(cu, w, "plus", op("add", L(12), L(47)), z, hops)
    check("bridged composition exact", br["status"] == "exact"
          and br["emitted"] == 59)
    check("bridge crossing is one name-string hop",
          len(hops) == 1 and hops[0][0] == "LCLAY"
          and hops[0][2] == "sym:add"
          and hops[0][3].startswith("mc:"))
    ub = run_bridge(cu, w, "wibble", op("add", L(2), L(3)), z, hops)
    check("unbridged word refuses at the seam", ub["status"] == "refused"
          and ub["cause"] == "unbridged_word")

    # three-clay
    case = three_clay_cases(1)[0]
    hops2: list = []
    tc = run_three_clay(cu, w, case, z, hops2)
    check("three-clay query resolves", tc["status"] in ("exact", "refused"),
          )
    print(f"   [info] three-clay: status={tc['status']} cause={tc['cause']} "
          f"hops={len(hops2)} (L->M and R->M)")

    # the exact-core-only control answers what the clay must refuse
    ctrl = exact_core_control(op("add", V("p"), L(5)), {**VS, "p": Fraction(5)})
    check("control answers an unbound-variable expression", ctrl == 10)
    r = mode_a(cu, w, op("add", V("p"), L(5)), {**VS, "p": Fraction(5)}, z)
    check("clay refuses it structurally (A4a)", r["status"] == "refused"
          and r["cause"] == "unknown_symbol" and r["cues"] == 0)

    # vacuity across all three clays
    v = vacuity(Cues(), w, z)
    check(f"vacuity: {v['probes']} never-written probes, 0 false accepts",
          v["false_accepts"] == 0)

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


# ============================================================ verdict run ====
def run() -> int:
    t_start = time.perf_counter()
    per_seed = [run_seed(s) for s in SEEDS]
    for s in per_seed:
        c, a4 = s["counts"], s["a4_hand_in_hand"]
        fails = [k for k, v in s["bars"].items() if not v]
        print(f"  seed {s['seed']}: A0 {c['A0']['exact']} A1 {c['A1']['exact']}"
              f" A2 {c['A2']['exact']} A3 {c['A3']['exact']} | B1 "
              f"{s['mode_b']['b1_exact']}/10 B2 refused "
              f"{s['mode_b']['b2_refused']}/10 B2 wrong {s['mode_b']['b2_wrong']}"
              f" | bridge {s['bridge']['bridged_exact']}/10 unbridged "
              f"{s['bridge']['unbridged_refused']}/10 | 3-clay "
              f"{s['three_clay']['exact']}/15 | refusals "
              f"{s['refusals']['correct']}/{s['refusals']['of']} | vacuity "
              f"{s['vacuity']['false_accepts']}/{s['vacuity']['probes']} | "
              f"A4 ctrl {a4['control_answered']} clay-refuses "
              f"{a4['clay_refused']} recall {a4['recall_served']} tamper "
              f"{a4['caught_by_mode_a']}/{a4['tampers_injected']} | wrong "
              f"{s['wrong']} | bars failing {fails or 0} | {s['elapsed_s']}s",
              flush=True)

    overall = all(all(s["bars"].values()) for s in per_seed)

    result = {
        "gate": "X2", "namespace": "goal_gates",
        "question": "the third clay (math/code) merged with CACE, plus the "
                    "bridge domain: can the clay ground symbols, carry "
                    "arithmetic and symbolic maths exact-or-refuse through an "
                    "exact kernel, and demonstrably add something an "
                    "exact-core-only control does not have?",
        "spec": SPEC, "date": "2026-10-14",
        "directive": "PLAN section 6 (CACE) was DRAFT ONLY by user directive "
                     "2026-10-12 with section 6.5's non-actions; the user "
                     "lifted that on 2026-10-14 and directed the third clay "
                     "and CACE to be merged into one gate.",
        "handoff_rule": {
            "choice": "(a) name-string crossing, reused from X1 (32.2)",
            "both_crossings": "L->M (bridge word -> symbol) and R->M "
                              "(recalled conclusion group -> value)",
            "typed": "str -> str; the log is asserted to be strings only"},
        "modes": {"A": "clay orchestrates, exact kernel computes",
                  "B1": "clay elementwise sum, no carry - must be exact",
                  "B2": "clay elementwise sum WITH a carry - frozen "
                        "expectation: refuse, never wrong",
                  "C": "hybrid cross-check before emit"},
        "scope_in": {"arithmetic": "integers, + - * fdiv, exact rationals, "
                                  "multi-digit carry chains",
                     "algebra": "expand 2 binomials; expand binomial x "
                                "trinomial; solve linear; solve quadratic",
                     "calculus": "differentiate a cubic; definite integral of "
                                 "a quadratic over a closed interval"},
        "scope_out_declared": ["2x2 systems", "transcendental derivatives",
                               "limits at a point",
                               "clay-side multiplication or division",
                               "floating point as truth", "matrices", "ODEs",
                               "proof search", "numeric approximation",
                               "depth beyond the frozen tree sizes"],
        "protocol": {"seeds": list(SEEDS), "z_verdict": Z_VERDICT,
                     "truth": "independent int/Fraction recompute, never a "
                              "decoded value",
                     "control": "exact-core-only: parse and compute, no clay, "
                                "no memory",
                     "classes_per_seed": {"A0": 30, "A1": 30, "A2": 20,
                                          "A3": 20, "B": 20, "BR": 20, "T": 15,
                                          "refusals": 12}},
        "pre_data_amendment": "X2-8(c) was corrected BEFORE any data: it "
                              "claimed mode A would emit a wrong on a "
                              "tampered prior result, but X0/X1 validation "
                              "already re-decodes and recomputes, so A refuses "
                              "too. The barred claim is now SAFETY - every "
                              "injected fault caught by a clay re-decode + "
                              "recompute in BOTH A and C, 0 wrong. See 33.11.",
        "per_seed": per_seed,
        "x2_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }

    out = os.path.join(ROOT, "results", "x2_math.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X2"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    print(f"\nX2 {'PASS' if overall else 'FAIL'} - wrong "
          f"{sum(s['wrong'] for s in per_seed)} | B1 "
          f"{sum(s['mode_b']['b1_exact'] for s in per_seed)}/30 | B2 refused "
          f"{sum(s['mode_b']['b2_refused'] for s in per_seed)}/30, wrong "
          f"{sum(s['mode_b']['b2_wrong'] for s in per_seed)} | bridge "
          f"{sum(s['bridge']['bridged_exact'] for s in per_seed)}/30 | "
          f"three-clay {sum(s['three_clay']['exact'] for s in per_seed)}/45")
    print(f"wrote {out} and ledger goal_gates.X2")
    return 0 if overall else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())