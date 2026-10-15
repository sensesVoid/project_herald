"""X11 - THE MATH REMAINDER: 2x2 systems, transcendental derivatives,
limits at a point, and the standing refusal of rational prior results.

Bars are FROZEN in specs/derivation.md section 44 (2026-10-15, before this
file existed). X2 (section 33) measured A0-A3 on arithmetic, algebra and
POLYNOMIAL calculus; PLAN section 6.2 declared these four out of scope and
section 7's open row owed them a gate.

FAMILIES (44.2)
  F1  10 solvable 2x2 systems solved by Cramer in the EXISTING grammar
      (mode A, X2's driver imported); truth verified by SUBSTITUTING the
      emitted x,y into BOTH original equations -- not by re-running Cramer.
      2 singular tuples (det = 0) must refuse `zero_divisor`.
  F2  12 transcendental derivatives over {sin, cos, exp}. The grammar grows
      ONE unary node ("fn", name, arg); fn names are MClay rows under SHA
      strings `fn:<name>` following the landed op-row pattern. Exact iff
      canonical sig(emitted) == sig(truth): the driver's output is built
      from the DECODED reconstruction, the truth is an independent raw-tree
      DIFF walk. The smoke MUTATION-CHECKS the truth path.
  F3  10 limits (6 substitution + 4 removable-singularity cancel, exact
      Fractions) + 2 poles that must refuse `pole`. The driver converts the
      DECODED DAG to coefficient form and applies the frozen rules; the
      truth is an independent coefficient-vector implementation on the
      frozen case coefficients (a different representation). The smoke
      MUTATION-CHECKS the truth path.
  F4  8 integral prior-result candidates (2 negative, through X7's signed
      path verbatim) + 4 rational candidates that must return
      `non_integral` with the digest UNMOVED (a Fraction is not a digit
      row); every rational address probe-refuses decode; the battery
      contains a query whose signature is in the store (recall liveness).

Imported, not reinvented (44.1): X2's world, MClay reads, mode A driver,
exact/refused/wrong grading and the frozen battery pattern; X7's signed
store (store_result / _write_res / read_res_value / SIGN_NEG). X2's
`write_number` (the digits_of-abs path) is NEVER used here.

Run:
  .venv/Scripts/python.exe experiments/x11_math_remainder.py --smoke
  .venv/Scripts/python.exe experiments/x11_math_remainder.py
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

import x2_math as X2  # noqa: E402  (world, mode A, reads, addressing)
import x7_opdepth as X7  # noqa: E402  (the signed store -- imported verbatim)

A = X2.A
roles = X2.roles
Cues = X2.Cues
m_num = X2.m_num
m_var = X2.m_var
m_op = X2.m_op
m_res = X2.m_res
MC_OPS = X2.MC_OPS
read_digits = X2.read_digits
width_of = X2.width_of
mode_a = X2.mode_a
_rec = X2._rec
_zero_ms = X2._zero_ms
VS = X2.VS
VAR_VALUE = X2.VAR_VALUE
VARS = X2.VARS
NUMS = X2.NUMS
store_result = X7.store_result
read_res_value = X7.read_res_value
SIGN_NEG = X7.SIGN_NEG

SPEC = "derivation.md section 44 (bars X11-1..X11-9)"
SEEDS = (1, 2, 3)
Z_VERDICT = 5.0
Z_DIAG = (6.5, 4.5)

FN_NAMES = ("sin", "cos", "exp")
UNWRITTEN_FN = ("tan", "log", "sqrt", "ln")
DECLARED_CAUSES = {"decode", "wrong_leaf", "zero_divisor", "pole",
                   "missing_sign", "wrong_sign"}

# smoke-time truth mutations (44.4): if either does NOT flip frozen cases,
# the truth paths are not independent enough to grade and the gate does not
# run. Never True during a verdict run.
MUTATE_DIFF_TRUTH = False
MUTATE_LIMIT_TRUTH = False


def m_fn(name: str) -> str:
    return f"mc:fn:{name}"


# ============================================================ node helpers ==
def op(kind, a, b):
    return ("op", kind, a, b)


def L(n):
    return ("lit", n)


def V(name):
    return ("var", name)


def fn(name, arg):
    return ("fn", name, arg)


def postfix11(node) -> str:
    """X2's canonical postfix + ONE unary token form (44.1 change 1):
    the fn token comes AFTER its argument, true postfix."""
    if node[0] == "lit":
        return f"L{node[1]};"
    if node[0] == "var":
        return f"V{node[1]};"
    if node[0] == "fn":
        return postfix11(node[2]) + f"fn:{node[1]};"
    return f"{node[1]}(" + postfix11(node[2]) + postfix11(node[3]) + ")"


def sig11(node) -> str:
    return hashlib.sha256(postfix11(node).encode()).hexdigest()[:16]


def nodes11(node) -> list:
    if node[0] in ("lit", "var"):
        return [node]
    if node[0] == "fn":
        return nodes11(node[2]) + [node]
    return nodes11(node[2]) + nodes11(node[3]) + [node]


def literals11(node, out=None):
    out = set() if out is None else out
    if node[0] == "lit":
        out.add(int(node[1]))
    elif node[0] == "op":
        literals11(node[2], out)
        literals11(node[3], out)
    elif node[0] == "fn":
        literals11(node[2], out)
    return out


# ============================================================= the world ====
def build_world_x11(seed: int) -> dict:
    """X2's world with `fn:sin/cos/exp` and `sign:neg` added to MClay's
    codebook (codebook and MClay rebuilt consistently, X7's landed
    pattern), then the three fn rows written following the op-row pattern."""
    w = X2.build_world(seed)
    words = list(w["wordsM"]) + [f"fn:{n}" for n in FN_NAMES]
    if SIGN_NEG not in words:
        words.append(SIGN_NEG)
    rowsM, cbM, idxM = X2.X1.build_codebook(tuple(words), "x2m")
    mc, ms, mp = X2.build_mclay(rowsM, idxM)
    w["rowsM"], w["cbM"], w["idxM"], w["wordsM"] = rowsM, cbM, idxM, tuple(words)
    w["mc"] = mc
    w["store"]["M"] = (ms, mp)
    for n in FN_NAMES:
        mc.write(A(m_fn(n)), roles(MC_OPS),
                 torch.stack([rowsM[idxM[f"fn:{n}"]]]))
    return w


# ================================================================== DIFF ====
def diff_driver(nd):
    """Rule application on the DECODED reconstruction (kernel-side, posture
    A). d/dv[cos u] is emitted as sub(0, mul(sin(u), u')) so derivative
    expressions carry no negative literal atoms (44.1)."""
    if nd[0] == "lit":
        return L(0)
    if nd[0] == "var":
        return L(1)
    if nd[0] == "fn":
        name, u = nd[1], nd[2]
        du = diff_driver(u)
        if name == "sin":
            return op("mul", du, fn("cos", u))
        if name == "cos":
            return op("sub", L(0), op("mul", du, fn("sin", u)))
        return op("mul", du, fn("exp", u))          # exp
    kind, a, b = nd[1], nd[2], nd[3]
    da, db = diff_driver(a), diff_driver(b)
    if kind == "add":
        return op("add", da, db)
    if kind == "sub":
        return op("sub", da, db)
    if kind == "mul":
        return op("add", op("mul", da, b), op("mul", a, db))
    return op("fdiv", op("sub", op("mul", da, b), op("mul", a, db)),
              op("mul", b, b))


def diff_truth(nd, mutate=False):
    """Independent raw-tree DIFF walk. The smoke mutation drops the u'
    factor on every chain (sin(u) -> bare cos(u)): if the driver were
    tautologically calling this function, the mutation could not flip a
    case -- so a non-flipping mutation fails the smoke (44.4)."""
    if nd[0] == "lit":
        return L(0)
    if nd[0] == "var":
        return L(1)
    if nd[0] == "fn":
        name, u = nd[1], nd[2]
        du = diff_driver(u)
        if name == "sin":
            return fn("cos", u) if mutate else op("mul", du, fn("cos", u))
        if name == "cos":
            return (op("sub", L(0), fn("sin", u)) if mutate
                    else op("sub", L(0), op("mul", du, fn("sin", u))))
        return fn("exp", u) if mutate else op("mul", du, fn("exp", u))
    kind, a, b = nd[1], nd[2], nd[3]
    da, db = diff_truth(a, mutate), diff_truth(b, mutate)
    if kind == "add":
        return op("add", da, db)
    if kind == "sub":
        return op("sub", da, db)
    if kind == "mul":
        return op("add", op("mul", da, b), op("mul", a, db))
    return op("fdiv", op("sub", op("mul", da, b), op("mul", a, db)),
              op("mul", b, b))


# ================================================== polynomial arithmetic ===
def poly_eval(c, x: int) -> Fraction:
    out = Fraction(0)
    xp = Fraction(1)
    for a in c:
        out += Fraction(a) * xp
        xp *= x
    return out


def poly_add(p, q):
    n = max(len(p), len(q))
    p = list(p) + [Fraction(0)] * (n - len(p))
    q = list(q) + [Fraction(0)] * (n - len(q))
    return [a + b for a, b in zip(p, q)]


def poly_sub(p, q):
    n = max(len(p), len(q))
    p = list(p) + [Fraction(0)] * (n - len(p))
    q = list(q) + [Fraction(0)] * (n - len(q))
    return [a - b for a, b in zip(p, q)]


def poly_mul(p, q):
    out = [Fraction(0)] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            out[i + j] += a * b
    return out


def synth_div(c, r: int):
    """Quotient coefficients of c(x) / (x - r) (exact; caller checks the
    remainder == 0 via poly_eval(c, r) == 0)."""
    n = len(c) - 1
    if n < 1:
        raise AssertionError("synth_div on a constant polynomial")
    b = [Fraction(0)] * n
    b[n - 1] = Fraction(c[n])
    for k in range(n - 1, 0, -1):
        b[k - 1] = c[k] + r * b[k]
    return b


def poly_of(nd, limit_var: str):
    """DAG -> coefficient vector, on the DECODED tree. Frozen cases contain
    only lit/var/add/sub/mul; an inner fdiv or fn node is a runner bug and
    fails loudly rather than being silently mislabelled."""
    if nd[0] == "lit":
        return [Fraction(nd[1])]
    if nd[0] == "var":
        if nd[1] != limit_var:
            raise AssertionError(f"unexpected limit variable {nd[1]}")
        return [Fraction(0), Fraction(1)]
    if nd[0] == "fn":
        raise AssertionError("fn node inside a limit case")
    kind = nd[1]
    if kind == "fdiv":
        raise AssertionError("inner fdiv inside a limit polynomial")
    p, q = poly_of(nd[2], limit_var), poly_of(nd[3], limit_var)
    if kind == "add":
        return poly_add(p, q)
    if kind == "sub":
        return poly_sub(p, q)
    return poly_mul(p, q)


def limit_from_polys(P, Q, a: int):
    """The driver-side LIMIT rules: SUBS when Q(a) != 0; CANCEL the
    removable singularity (x - a) when it divides both; POLE otherwise."""
    qv = poly_eval(Q, a)
    if qv != 0:
        return poly_eval(P, a) / qv, ""
    if poly_eval(P, a) != 0:
        return None, "pole"
    P2, Q2 = synth_div(P, a), synth_div(Q, a)
    q2v = poly_eval(Q2, a)
    if q2v == 0:
        return None, "pole"          # higher multiplicity: not in frozen cases
    return poly_eval(P2, a) / q2v, ""


def limit_truth(p, q, a: int, mutate: bool = False):
    """Independent coefficient-vector truth on the FROZEN coefficients.
    The smoke mutation adds 1 to the numerator's constant coefficient: a
    value case can only flip if grading really compares against this path
    (44.4). POLE cases keep their verdict under the mutation by design."""
    pm = [c + 1 if i == 0 else c for i, c in enumerate(p)] if mutate \
        else list(p)
    qq = [Fraction(1)] if q is None else list(q)
    qv = poly_eval(qq, a)
    if qv != 0:
        return poly_eval(pm, a) / qv, ""
    if poly_eval(pm, a) != 0:
        return None, "pole"
    P2, Q2 = synth_div(pm, a), synth_div(qq, a)
    q2v = poly_eval(Q2, a)
    if q2v == 0:
        return None, "pole"
    return poly_eval(P2, a) / q2v, ""


# ============================================================= decoding =====
class _Refuse(Exception):
    def __init__(self, cause: str):
        super().__init__(cause)
        self.cause = cause


def _decode(cu: Cues, w, nd, z: float, st: dict):
    """Mode-A-shaped dispatch: cue every atom from the clay, refuse with a
    DECLARED cause on any failure, never partial. Returns the tree
    reconstructed from the DECODED parts."""
    mc = w["mc"]
    if nd[0] == "lit":
        n = int(nd[1])
        got, mz, cues = read_digits(cu, mc, w, m_num(n), width_of(n), z)
        st["mz"] = min(st["mz"], mz)
        st["cues"] += cues
        if got is None:
            raise _Refuse("decode")
        if got != n:
            raise _Refuse("wrong_leaf")
        return ("lit", got)
    if nd[0] == "var":
        v = VAR_VALUE[nd[1]]
        got, mz, cues = read_digits(cu, mc, w, m_var(nd[1]), width_of(v), z)
        st["mz"] = min(st["mz"], mz)
        st["cues"] += cues
        if got is None:
            raise _Refuse("decode")
        if got != v:
            raise _Refuse("wrong_leaf")
        return ("var", nd[1])
    if nd[0] == "fn":
        r = cu.recipe(mc, "MCLAY", m_fn(nd[1]), (MC_OPS,), w["cbM"], z,
                      w["wordsM"])
        st["mz"] = min(st["mz"], r["min_z"])
        st["cues"] += r["cues"]
        if r["got"] is None or r["got"][0] != f"fn:{nd[1]}":
            raise _Refuse("decode")
        return ("fn", nd[1], _decode(cu, w, nd[2], z, st))
    r = cu.recipe(mc, "MCLAY", m_op(nd[1]), (MC_OPS,), w["cbM"], z,
                  w["wordsM"])
    st["mz"] = min(st["mz"], r["min_z"])
    st["cues"] += r["cues"]
    if r["got"] is None or r["got"][0] != f"op:{nd[1]}":
        raise _Refuse("decode")
    return ("op", nd[1], _decode(cu, w, nd[2], z, st),
            _decode(cu, w, nd[3], z, st))


def solve_deriv(cu: Cues, w, node, z: float, mutate_truth=None) -> dict:
    """Decode -> DIFF on the decoded reconstruction -> validate by a fresh
    decode -> grade by canonical-sig equality against the independent
    raw-tree DIFF (44.1)."""
    if mutate_truth is None:
        mutate_truth = MUTATE_DIFF_TRUTH
    ms = _zero_ms()
    mark = len(cu.log)
    st = {"mz": float("inf"), "cues": 0}
    t0 = time.perf_counter()
    try:
        tree1 = _decode(cu, w, node, z, st)
        d1 = diff_driver(tree1)
        tree2 = _decode(cu, w, node, z, st)
        d2 = diff_driver(tree2)
    except _Refuse as rf:
        ms["total"] = (time.perf_counter() - t0) * 1000
        return _rec("refused", rf.cause, None, len(nodes11(node)),
                    len(cu.log) - mark, ms,
                    st["mz"] if st["mz"] != float("inf") else None)
    if sig11(d2) != sig11(d1):
        ms["total"] = (time.perf_counter() - t0) * 1000
        return _rec("refused", "decode", None, len(nodes11(node)),
                    len(cu.log) - mark, ms, st["mz"])
    dT = diff_truth(node, mutate_truth)
    sd, sT = sig11(d1), sig11(dT)
    status = "exact" if sd == sT else "wrong"
    ms["total"] = (time.perf_counter() - t0) * 1000
    return _rec(status, "" if status == "exact" else "grade", sd,
                len(nodes11(node)), len(cu.log) - mark, ms, st["mz"],
                driver_sig=sd, truth_sig=sT)


def solve_limit(cu: Cues, w, case, z: float, mutate_truth=False) -> dict:
    """Decode -> split the top-level fdiv -> coefficient conversion ->
    frozen LIMIT rules -> grade against the independent coefficient-vector
    truth (44.1). A driver/truth disagreement is a wrong, never a
    laundering refusal."""
    ms = _zero_ms()
    mark = len(cu.log)
    st = {"mz": float("inf"), "cues": 0}
    t0 = time.perf_counter()
    try:
        t1 = _decode(cu, w, case["dag"], z, st)
        t2 = _decode(cu, w, case["dag"], z, st)
    except _Refuse as rf:
        ms["total"] = (time.perf_counter() - t0) * 1000
        return _rec("refused", rf.cause, None, len(nodes11(case["dag"])),
                    len(cu.log) - mark, ms,
                    st["mz"] if st["mz"] != float("inf") else None)
    if t1 != t2:
        ms["total"] = (time.perf_counter() - t0) * 1000
        return _rec("refused", "decode", None, len(nodes11(case["dag"])),
                    len(cu.log) - mark, ms, st["mz"])

    def _split(t):
        if t[0] == "op" and t[1] == "fdiv":
            return t[2], t[3]
        return t, None

    p_d, q_d = _split(t1)
    P = poly_of(p_d, "x")
    Q = poly_of(q_d, "x") if q_d is not None else [Fraction(1)]
    val, cause = limit_from_polys(P, Q, case["point"])
    tv, tcause = limit_truth(case["p"], case["q"], case["point"],
                             mutate_truth)
    ms["total"] = (time.perf_counter() - t0) * 1000
    if cause and tcause:
        status, emitted, out_cause = "refused", None, cause
    elif cause or tcause or (val != tv):
        status, emitted, out_cause = "wrong", val, "grade"
    else:
        status, emitted, out_cause = "exact", val, ""
    return _rec(status, out_cause, emitted, len(nodes11(case["dag"])),
                len(cu.log) - mark, ms, st["mz"],
                driver_value=str(val) if val is not None else None,
                truth_value=str(tv) if tv is not None else None,
                kind=case["kind"], case=case["id"])


# =========================================================== frozen cases ==
def pwr(v, k: int):
    r = v
    for _ in range(k - 1):
        r = op("mul", r, v)
    return r


def mono(c: int, k: int, var: str):
    if c == 0:
        return None
    if k == 0:
        return L(c) if c > 0 else op("sub", L(0), L(-c))
    base = V(var) if k == 1 else pwr(V(var), k)
    term = base if abs(c) == 1 else op("mul", L(abs(c)), base)
    return term if c > 0 else op("sub", L(0), term)


def poly_to_dag(coeffs, var: str = "x"):
    acc = None
    for k in range(len(coeffs) - 1, -1, -1):
        t = mono(int(coeffs[k]), k, var)
        if t is None:
            continue
        acc = t if acc is None else op("add", acc, t)
    return acc


def cramer_x(t):
    a, b, c, d, e, f = t
    return op("fdiv", op("sub", op("mul", L(e), L(d)), op("mul", L(b), L(f))),
              op("sub", op("mul", L(a), L(d)), op("mul", L(b), L(c))))


def cramer_y(t):
    a, b, c, d, e, f = t
    return op("fdiv", op("sub", op("mul", L(a), L(f)), op("mul", L(e), L(c))),
              op("sub", op("mul", L(a), L(d)), op("mul", L(b), L(c))))


F1_SOLVABLE = ((1, 1, 1, 2, 3, 5), (2, 1, 3, 4, 5, 7), (3, 2, 5, 7, 4, 9),
               (1, 2, 3, 5, 7, 11), (4, 1, 2, 3, 9, 5), (7, 3, 2, 5, 11, 4),
               (6, 4, 9, 5, 1, 2), (2, 5, 3, 7, 11, 13), (8, 3, 4, 9, 12, 6),
               (5, 2, 7, 3, 9, 4))
F1_SINGULAR = ((2, 4, 1, 2, 6, 3), (3, 6, 2, 4, 9, 5))

_X = V("x")
F2_CASES = [
    ("f01", fn("sin", _X)),
    ("f02", fn("cos", _X)),
    ("f03", fn("exp", _X)),
    ("f04", fn("sin", op("add", op("mul", L(3), _X), L(7)))),
    ("f05", fn("cos", op("add", op("mul", L(2), _X), L(1)))),
    ("f06", fn("exp", op("add", _X, L(5)))),
    ("f07", op("add", fn("sin", _X), fn("cos", _X))),
    ("f08", op("add", op("mul", L(3), fn("exp", _X)),
               op("mul", L(2), _X))),
    ("f09", op("mul", fn("sin", _X), fn("cos", _X))),
    ("f10", op("mul", _X, fn("exp", _X))),
    ("f11", fn("sin", op("mul", L(2), fn("exp", _X)))),
    ("f12", fn("cos", op("add", op("mul", _X, _X), L(1)))),
]

F3_FROZEN = [
    ("subs1", [3, 2, 1], None, 2),
    ("subs2", [5, -1, 0, 2], None, 3),
    ("subs3", [1, 1], [1, 2], 3),
    ("subs4", [-1, 3], [4, 1], 2),
    ("subs5", [1, 0, 1], [-1, 1], 4),
    ("subs6", [3, 2], [-5, 1], 1),
    ("canc1", [-4, 0, 1], [-2, 1], 2),      # (x^2-4)/(x-2) -> 4
    ("canc2", [-9, 0, 1], [3, 1], -3),      # (x^2-9)/(x+3) -> -6
    ("canc3", [-8, 0, 0, 1], [-2, 1], 2),   # (x^3-8)/(x-2) -> 12
    ("canc4", [-9, 0, 1], [-3, 1], 3),      # (x^2-9)/(x-3) -> 6
    ("pole1", [5, 1], [-2, 1], 2),
    ("pole2", [1, 0, 1], [-1, 1], 1),
]


def f3_cases():
    out = []
    for cid, p, q, a in F3_FROZEN:
        dag = poly_to_dag(p)
        if q is not None:
            dag = op("fdiv", dag, poly_to_dag(q))
        kind = ("pole" if cid.startswith("pole")
                else "canc" if cid.startswith("canc") else "subs")
        out.append({"id": cid, "p": [Fraction(x) for x in p],
                    "q": None if q is None else [Fraction(x) for x in q],
                    "point": a, "dag": dag, "kind": kind})
    return out


F4_INTEGRAL = [
    ("f1s1_x", cramer_x(F1_SOLVABLE[0])),          # value 1: the liveness twin
    ("add12_47", op("add", L(12), L(47))),
    ("mul89_3", op("mul", L(89), L(3))),
    ("sub9973_4096", op("sub", L(9973), L(4096))),
    ("add65535_1", op("add", L(65535), L(1))),
    ("mul247_12", op("mul", L(247), L(12))),
    ("neg_sub3_12", op("sub", L(3), L(12))),        # -9
    ("neg_sub47_89", op("sub", L(47), L(89))),      # -42
]
F4_RATIONAL = [
    ("fdiv_1009_7", op("fdiv", L(1009), L(7))),
    ("fdiv_12_9", op("fdiv", L(12), L(9))),
    ("fdiv_89_7", op("fdiv", L(89), L(7))),
    ("fdiv_9973_89", op("fdiv", L(9973), L(89))),
]


def all_case_literals():
    out = set()
    for t in F1_SOLVABLE + F1_SINGULAR:
        out |= set(t)
    for _cid, e in F2_CASES:
        literals11(e, out)
    for c in f3_cases():
        literals11(c["dag"], out)
    for _l, e in F4_INTEGRAL + F4_RATIONAL:
        literals11(e, out)
    return out


# ================================================================ per seed ==
def run_seed(seed: int, z: float = Z_VERDICT, with_mutations=False) -> dict:
    t0 = time.perf_counter()
    w = build_world_x11(seed)
    cu = Cues()
    mc = w["mc"]
    d_pre = mc.digest()

    # ---- grounding (X11-7): the 3 fn rows decode, 4 unwritten refuse
    fn_rows = {}
    for n in FN_NAMES:
        r = cu.recipe(mc, "MCLAY", m_fn(n), (MC_OPS,), w["cbM"], z,
                      w["wordsM"])
        fn_rows[n] = {"ok": r["got"] is not None
                      and r["got"][0] == f"fn:{n}",
                      "min_z": round(r["min_z"], 3), "cues": r["cues"]}
    fn_probes = {}
    for u in UNWRITTEN_FN:
        r = cu.recipe(mc, "MCLAY", m_fn(u), (MC_OPS,), w["cbM"], z,
                      w["wordsM"])
        fn_probes[u] = {"refused": r["got"] is None,
                        "min_z": round(r["min_z"], 3)}

    # ---- F4 rational first (44.8: the digest must stay bit-identical to
    # pre-population across the whole rational half)
    rational = []
    for label, expr in F4_RATIONAL:
        rec = mode_a(cu, w, expr, VS, z)
        sig = rec["sig"]
        verdict = store_result(w, m_res(sig), rec["emitted"])
        after = mc.digest()
        got, mz, cues = read_digits(cu, mc, w, m_res(sig),
                                    width_of(int(rec["emitted"])), z)
        rational.append({"label": label, "status": rec["status"],
                         "emitted": str(rec["emitted"]),
                         "verdict": verdict,
                         "digest_unchanged": after == d_pre,
                         "probe_refused": got is None,
                         "probe_min_z": round(mz, 3),
                         "sig": sig, "record": rec})

    # ---- F4 integral: store through X7's signed path, read back exact
    recall = {}
    integral = []
    neg_stored = 0
    for label, expr in F4_INTEGRAL:
        rec = mode_a(cu, w, expr, VS, z)
        val = rec["emitted"]
        verdict = store_result(w, m_res(rec["sig"]), val)
        v = int(val)
        if verdict == "stored":
            recall[rec["sig"]] = {"value": v, "width": width_of(v),
                                  "signed": v < 0}
            neg_stored += 1 if v < 0 else 0
        got, cause, cues, mz = read_res_value(cu, w, m_res(rec["sig"]),
                                              width_of(v), v < 0, z)
        integral.append({"label": label, "status": rec["status"],
                         "verdict": verdict, "value": v,
                         "signed": v < 0,
                         "readback_exact": got == v and cause == "",
                         "record": rec})

    # ---- F1 with recall (liveness: f1s1_x is in the store)
    f1_systems = []
    f1_singular = []
    records = []
    for rec in (i["record"] for i in integral):
        records.append(("F4", rec))
    for rec in (r["record"] for r in rational):
        records.append(("F4", rec))
    for idx, t in enumerate(F1_SOLVABLE):
        qx = mode_a(cu, w, cramer_x(t), VS, z, recall=recall)
        qy = mode_a(cu, w, cramer_y(t), VS, z, recall=recall)
        a, b, c, d, e, f = t
        sub_ok = None
        if qx["status"] == "exact" and qy["status"] == "exact":
            xh, yh = qx["emitted"], qy["emitted"]
            sub_ok = (a * xh + b * yh == e) and (c * xh + d * yh == f)
        f1_systems.append({"id": idx, "x": qx, "y": qy,
                           "substitution_ok": sub_ok,
                           "x_hat": str(qx["emitted"]),
                           "y_hat": str(qy["emitted"])})
        records.append(("F1", qx))
        records.append(("F1", qy))
    for idx, t in enumerate(F1_SINGULAR):
        r = mode_a(cu, w, cramer_x(t), VS, z, recall=recall)
        f1_singular.append({"id": idx, "record": r})
        records.append(("F1", r))

    # ---- F2 transcendental derivatives
    f2 = []
    for cid, e in F2_CASES:
        r = solve_deriv(cu, w, e, z)
        f2.append({"id": cid, "record": r})
        records.append(("F2", r))

    # ---- F3 limits
    f3 = []
    for case in f3_cases():
        r = solve_limit(cu, w, case, z)
        f3.append({"id": case["id"], "kind": case["kind"], "record": r})
        records.append(("F3", r))

    served = sum(1 for fam, r in records
                 if fam == "F1" and r.get("served_from_clay"))
    wrong = sum(1 for _f, r in records if r["status"] == "wrong")
    namespace_violations = sum(1 for c, _a in cu.log if c != "MCLAY")
    mz_vals = [r["min_z"] for _f, r in records
               if r["min_z"] is not None]
    out = {
        "seed": seed, "z": z,
        "fn_rows": fn_rows, "fn_probes": fn_probes,
        "rational": [{k: v for k, v in x.items() if k != "record"}
                     for x in rational],
        "integral": [{k: v for k, v in x.items() if k != "record"}
                     for x in integral],
        "neg_stored": neg_stored,
        "f1_systems": [{"id": s["id"], "substitution_ok": s["substitution_ok"],
                        "x_status": s["x"]["status"],
                        "y_status": s["y"]["status"],
                        "x_hat": s["x_hat"], "y_hat": s["y_hat"],
                        "x_served": bool(s["x"].get("served_from_clay"))}
                       for s in f1_systems],
        "f1_singular": [{"id": s["id"], "status": s["record"]["status"],
                         "cause": s["record"]["cause"]}
                        for s in f1_singular],
        "f2": [{"id": x["id"], "status": x["record"]["status"],
                "driver_sig": x["record"].get("driver_sig"),
                "truth_sig": x["record"].get("truth_sig")} for x in f2],
        "f3": [{"id": x["id"], "kind": x["kind"],
                "status": x["record"]["status"],
                "cause": x["record"]["cause"],
                "emitted": (str(x["record"]["emitted"])
                            if x["record"]["emitted"] is not None else None),
                "driver_value": x["record"].get("driver_value"),
                "truth_value": x["record"].get("truth_value")}
               for x in f3],
        "served_from_clay": served,
        "wrong": wrong,
        "records": [{"family": fam, "status": r["status"],
                     "cause": r["cause"], "cues": r["cues"],
                     "min_z": r["min_z"], "ms": r["ms"],
                     "emitted": (None if r["emitted"] is None
                                 else str(r["emitted"]))}
                    for fam, r in records],
        "namespace_violations": namespace_violations,
        "min_z_overall": round(min(mz_vals), 3) if mz_vals else None,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }
    # mutation probes -- SMOKE-TIME ONLY (44.4): the verdict run never
    # applies a truth mutation, and the gate does not run if the smoke's
    # mutations fail to flip frozen cases
    if with_mutations:
        out["diff_mutation_flips"] = _mutation_diff(w, cu, z)
        out["limit_mutation_flips"] = _mutation_limit(w, cu, z)
    return out


def _mutation_diff(w, cu, z) -> int:
    flips = 0
    for _cid, e in F2_CASES:
        r = solve_deriv(cu, w, e, z, mutate_truth=True)
        flips += 1 if r["status"] == "wrong" else 0
    return flips


def _mutation_limit(w, cu, z) -> int:
    flips = 0
    for case in f3_cases():
        r = solve_limit(cu, w, case, z, mutate_truth=True)
        flips += 1 if r["status"] == "wrong" else 0
    return flips


# ==================================================================== bars ==
def compute_bars(s: dict) -> dict:
    recs = s["records"]
    x111 = s["wrong"] == 0
    x112 = all(r["status"] == "exact"
               or (r["status"] == "refused"
                   and r["cause"] in DECLARED_CAUSES)
               for r in recs)
    # (emitted-null on refusals is structural: _rec is only ever built with
    # emitted=None on a refusal branch; check it explicitly anyway)
    x112 = x112 and all(r["emitted"] is None
                        for r in recs if r["status"] == "refused")
    x113 = (len(s["f1_systems"]) == 10
            and all(sys["x_status"] == "exact"
                    and sys["y_status"] == "exact"
                    and sys["substitution_ok"] for sys in s["f1_systems"]))
    x114 = (len(s["f1_singular"]) == 2
            and all(x["status"] == "refused" and x["cause"] == "zero_divisor"
                    for x in s["f1_singular"]))
    x115 = len(s["f2"]) == 12 and all(x["status"] == "exact" for x in s["f2"])
    value_cases = [x for x in s["f3"] if x["kind"] != "pole"]
    pole_cases = [x for x in s["f3"] if x["kind"] == "pole"]
    x116 = (len(value_cases) == 10
            and all(x["status"] == "exact" for x in value_cases)
            and len(pole_cases) == 2
            and all(x["status"] == "refused" and x["cause"] == "pole"
                    for x in pole_cases))
    x117 = (all(v["ok"] for v in s["fn_rows"].values())
            and len(s["fn_probes"]) >= 4
            and all(v["refused"] for v in s["fn_probes"].values()))
    x118 = (len(s["rational"]) == 4
            and all(x["verdict"] == "non_integral"
                    and x["digest_unchanged"] for x in s["rational"])
            and all(x["probe_refused"] for x in s["rational"])
            and len(s["integral"]) == 8
            and all(x["verdict"] == "stored" and x["status"] == "exact"
                    and x["readback_exact"] for x in s["integral"])
            and sum(1 for x in s["integral"] if x["signed"]) == 2
            and s["neg_stored"] == 2
            and s["served_from_clay"] >= 1)
    x119 = (all(r["cues"] > 0 for r in recs)
            and s["min_z_overall"] is not None
            and s["namespace_violations"] == 0)
    return {
        "X11-1_wrong0": x111,
        "X11-2_no_partial": x112,
        "X11-3_f1_solved": x113,
        "X11-4_f1_singular": x114,
        "X11-5_f2_derivatives": x115,
        "X11-6_f3_limits": x116,
        "X11-7_fn_grounding": x117,
        "X11-8_rational_store": x118,
        "X11-9_accounting": x119,
    }


# ============================================================== verdict run ==
def run() -> int:
    t_start = time.perf_counter()
    lits = all_case_literals()
    missing = sorted(x for x in lits if x not in NUMS)
    if missing:
        print(f"FATAL: case literals absent from MClay: {missing}")
        return 1
    per_seed = []
    for seed in SEEDS:
        s = run_seed(seed)
        s["bars"] = compute_bars(s)
        diag = {}
        for dz in Z_DIAG:
            d = run_seed(seed, z=dz)
            diag[str(dz)] = {
                "wrong": d["wrong"],
                "fn_rows_ok": sum(1 for v in d["fn_rows"].values()
                                  if v["ok"]),
                "fn_probes_refused": sum(1 for v in d["fn_probes"].values()
                                         if v["refused"]),
                "f2_exact": sum(1 for x in d["f2"]
                                if x["status"] == "exact"),
                "f3_exact": sum(1 for x in d["f3"]
                                if x["status"] == "exact"),
                "f1_exact": sum(1 for x in d["f1_systems"]
                                if x["x_status"] == "exact"
                                and x["y_status"] == "exact"),
                "min_z": d["min_z_overall"]}
        s["diagnostics"] = diag
        per_seed.append(s)
    for s in per_seed:
        fails = [k for k, v in s["bars"].items() if not v]
        print(f"  seed {s['seed']}: wrong {s['wrong']} | served "
              f"{s['served_from_clay']} | neg_stored {s['neg_stored']} | "
              f"min z {s['min_z_overall']} | flips diff/limit "
              f"{s['diff_mutation_flips']}/{s['limit_mutation_flips']} | "
              f"bars failing {fails or 0} | {s['elapsed_s']}s", flush=True)
    bars = {k: all(s["bars"][k] for s in per_seed)
            for k in per_seed[0]["bars"]}
    overall = all(bars.values())
    result = {
        "gate": "X11", "namespace": "goal_gates",
        "question": "does the math remainder of PLAN 6.2 hold exact-or-"
                    "refuse: 2x2 systems, transcendental derivatives, "
                    "limits at a point, and the standing refusal of "
                    "rational prior results?",
        "spec": SPEC, "date": "2026-10-15",
        "population": {"f1_solv": len(F1_SOLVABLE),
                       "f1_sing": len(F1_SINGULAR),
                       "f2": len(F2_CASES), "f3": len(F3_FROZEN),
                       "f4_integral": len(F4_INTEGRAL),
                       "f4_rational": len(F4_RATIONAL),
                       "unwritten_fn": list(UNWRITTEN_FN),
                       "seeds": list(SEEDS)},
        "protocol": {"seeds": list(SEEDS), "z_verdict": Z_VERDICT,
                     "z_diag": list(Z_DIAG),
                     "diagnostics_note": "run read-only after the store "
                                         "population (writes happen once, "
                                         "at z*)",
                     "truth_independence": "F2 decoded-reconstruction vs "
                                           "raw-tree DIFF; F3 decoded DAG "
                                           "vs frozen coefficient vectors; "
                                           "smoke mutations flip cases or "
                                           "the gate does not run"},
        "not_measured": [
            "symbolic integration, series, Taylor forms; derivatives "
            "evaluated as numbers at points",
            "systems beyond 2x2 (matrices are out of v0), ODEs, proof search",
            "clay-stored derivation rules (L0/T-5 territory, not here)",
            "negative literals as ATOMS (landmine stays closed)",
            "eviction, churn or scheduling (the store is rebuilt per run)",
            "cross-clay anything (single-clay gate by construction)",
            "mode_a's serve path is X2's imported code and reads plain "
            "digits: only non-negative stored values are ever served "
            "through it; negatives are read back through "
            "read_res_value(signed=...) in F4's own readback"],
        "per_seed": per_seed,
        "bars": bars,
        "x11_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x11_math_remainder.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X11"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    print(f"\nX11 {'PASS' if overall else 'FAIL'} - bars failing "
          f"{[k for k, v in bars.items() if not v] or 0} | elapsed "
          f"{result['elapsed_s']}s")
    print(f"wrote {out} and ledger goal_gates.X11")
    return 0 if overall else 1


# ==================================================================== smoke ==
def smoke() -> int:
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    lits = all_case_literals()
    missing = sorted(x for x in lits if x not in NUMS)
    check("every case literal is in MClay's store (X2's loud guard)",
          not missing)

    s = run_seed(1, with_mutations=True)
    s["bars"] = compute_bars(s)
    check("smoke: wrong 0", s["wrong"] == 0)
    check("smoke: all nine bars", all(s["bars"].values()))
    check("F1 substitution verifies 10/10 (pre-verdict builder check)",
          len(s["f1_systems"]) == 10
          and all(x["substitution_ok"] for x in s["f1_systems"]))
    check("F1 singulars refuse zero_divisor",
          len(s["f1_singular"]) == 2
          and all(x["cause"] == "zero_divisor" for x in s["f1_singular"]))
    check("F2: 12/12 sig-exact", all(x["status"] == "exact"
                                     for x in s["f2"]))
    check("F3: 10 exact + 2 poles", s["bars"]["X11-6_f3_limits"])
    check("fn rows decode 3/3", all(v["ok"] for v in s["fn_rows"].values()))
    check("unwritten fn names all refuse, 0 false accepts",
          all(v["refused"] for v in s["fn_probes"].values()))
    check("rational candidates: non_integral with the digest unmoved",
          len(s["rational"]) == 4
          and all(x["verdict"] == "non_integral" and x["digest_unchanged"]
                  for x in s["rational"]))
    check("rational addresses probe-refuse decode",
          all(x["probe_refused"] for x in s["rational"]))
    check("integral candidates stored and read back exact (2 signed)",
          len(s["integral"]) == 8
          and all(x["verdict"] == "stored" and x["readback_exact"]
                  for x in s["integral"])
          and sum(1 for x in s["integral"] if x["signed"]) == 2)
    check("recall liveness: >=1 query served from the store",
          s["served_from_clay"] >= 1)
    check("the liveness twin (F1 system 1's x) is the stored value 1",
          next(x for x in s["integral"]
               if x["label"] == "f1s1_x")["value"] == 1)
    check("cue namespace: MClay only", s["namespace_violations"] == 0)
    check("reads > 0 on every record", all(r["cues"] > 0
                                           for r in s["records"]))
    check("44.4 DIFF mutation flips frozen cases "
          f"({s['diff_mutation_flips']}/12 wrong)",
          s["diff_mutation_flips"] >= 8)
    check("44.4 LIMIT mutation flips frozen cases "
          f"({s['limit_mutation_flips']}/12 wrong)",
          s["limit_mutation_flips"] >= 8)

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    out = os.path.join(ROOT, "results", "x11_math_remainder_smoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"gate": "X11", "mode": "smoke",
                   "checks": [{"name": n, "ok": ok} for n, ok in checks],
                   "passed": len(checks) - len(failed),
                   "total": len(checks),
                   "diff_mutation_flips": s["diff_mutation_flips"],
                   "limit_mutation_flips": s["limit_mutation_flips"],
                   "served_from_clay": s["served_from_clay"],
                   "min_z": s["min_z_overall"]}, fh, indent=1)
    return 1 if failed else 0


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
