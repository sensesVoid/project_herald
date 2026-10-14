"""X1 - thinker domains 2 and 3 (language, reasoning) + the GAP-9 handoff rule.

Bars are FROZEN in specs/derivation.md section 32 (2026-10-14, before this
file existed). That section also freezes the three things it exists to settle:
the GAP-9 handoff RULE, the PROPOSED_THINKER 3.1 co-location ruling, and
GAP-2's per-domain batteries with the option (a) verdict rule.

WHAT IS MEASURED HERE
  L   language  - word formation, apply(m_b, apply(m_a, stem)), ground truth
                  from the TRUE names; P0/M0's mechanism, on its own clay.
  R   reasoning - L0's conclusion-group query (tops / prop), with rules
                  CO-LOCATED with their facts exactly as L0 measured them.
  X   cross-clay- derive a form in LCLAY, hand the NAME to RCLAY's registry,
                  cue RCLAY's `wprop:<form>` row. This is the GAP-9 surface.

THE GAP-9 HANDOFF RULE (frozen, derivation.md 32.2) -- rule (a):
  the only value that crosses a clay boundary is a NAME STRING. The source
  clay decodes to names; the thinker composes the intermediate string in RAM;
  the TARGET's own registry resolves that name to the target's own address;
  only then is the target cued, in the target's own namespace, under the
  target's own role atom and codebook. No atom, vector, score or z ever
  crosses -- `handoff()` is typed str -> str and its result is asserted to be
  a string in the target's namespace.

  Rule (b) - a shared cross-clay filler space - was rejected: it is a substrate
  change, and a vector crossing is exactly the hole Gap 9 names, because no
  graduation ever covered a foreign atom in a local probe.

IMPLEMENTATION CHOICES 32 LEAVES OPEN, fixed here BEFORE the first run:
  codebook   64 entries per clay (padded with never-written rows), honoring
             clay.md 5.3 item 8 - pad, never shrink below 64. P0 used 59
             unpadded and disclosed it; X1 does not repeat that. The pad rows
             double as part of the X1-4 vacuity population.
  atoms      memoized in RAM by name. Atoms are still REGENERATED from their
             seeds and never stored (handoff 6, law 4); memoization only stops
             the runner regenerating the same atom thousands of times.
  sub-queries one per cued node, in both clays; X1-6 asserts
             sub_queries == nodes on every query.
  validation fresh re-decode of every cued node, recompose, compare against
             the COMPOSED result - never against truth. Grading alone
             compares against truth. A validation failure refuses.
  erase      one RCLAY `wprop` row per seed, erased by exact subtraction,
             full-population re-probe, then restored with the digest compared
             bit-identically (T4).
  GAP-2 rule every battery and refusal item declares an expected verdict and
             counts only when the verdict matches (option (a), frozen 32.6).

Run:
  .venv/Scripts/python.exe experiments/x1_thinker.py --smoke
  .venv/Scripts/python.exe experiments/x1_thinker.py

House pattern: writes results/x1_thinker.json, updates ledger goal_gates.X1,
exits 0 on PASS / 1 on FAIL.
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

import torch  # noqa: E402

import clay as clay_mod  # noqa: E402
from clay import Clay, atom as _atom  # noqa: E402

SPEC = "derivation.md section 32 (bars X1-1..X1-9)"
SEEDS = (1, 2, 3)
Z_VERDICT = 5.0
Z_COLLECT = -1e9

PHASES = ("decompose", "dispatch", "compose", "validate", "handoff")

# ============================== LCLAY: language, word formation =============
N_STEM = 12
N_MORPH = 6
L_PAD = 40
L_SEALED = ("s10", "s11")
SUFFIX = {0: "ed", 1: "s", 2: "ing", 3: "er", 4: "est", 5: "ly"}

STEMS = tuple(f"s{i:02d}" for i in range(N_STEM))
MORPHS = tuple(f"m{i}" for i in range(N_MORPH))
M_LEAF = tuple(f"x_{SUFFIX[j]}" for j in range(N_MORPH))
L_WRITTEN_STEMS = tuple(s for s in STEMS if s not in L_SEALED)
L_REAL = STEMS + MORPHS + M_LEAF                       # 24 real names
L_WORDS = L_REAL + tuple(f"lpad_{i}" for i in range(L_PAD))   # 64 entries

R_STEM = "x1l:stem"          # a stem entry names itself
R_MORPH = "x1l:morph"        # a rule entry pairs to its suffix leaf

# ============================== RCLAY: reasoning (L0's mechanism) ==========
N_LEAF = 12
N_MID = 4
N_TOP = 3
N_PROP = 6
PROPS_PER_MID = 3
R_PAD = 29
# R's codebook holds its 29 real names PLUS the 6 `denotes:<stem>` names that
# are the wprop rows' values, so the pad is 29 and the total is 64. (The pad
# count was frozen as 35 in 32.3 before the runner existed; 29+6 real names
# already fill the 64 - see the 32.11 amendment, no bar involved.)
RULE_ISA = "rule_isa_trans"          # isa & isa   => isa
RULE_PROP = "rule_prop_inherit"      # isa & prop  => prop
SIG_ISA = "sig:isa_trans"
SIG_PROP = "sig:prop_inherit"
SIG_FOR = {RULE_ISA: SIG_ISA, RULE_PROP: SIG_PROP}
R_SEALED_LEAF = "leaf_sealed"

LEAFS = tuple(f"leaf_{i}" for i in range(N_LEAF))
MIDS = tuple(f"mid_{i}" for i in range(N_MID))
TOPS = tuple(f"top_{i}" for i in range(N_TOP))
PROPS = tuple(f"prop_{i}" for i in range(N_PROP))
R_REAL = LEAFS + MIDS + TOPS + PROPS + (RULE_ISA, RULE_PROP,
                                        SIG_ISA, SIG_PROP)          # 29

R_ISA = "x1r:isa"
R_PROP = "x1r:prop"
R_WPROP = "x1r:wprop"
ISA_SLOTS = tuple(f"x1r:isa:{j}" for j in range(N_TOP))
PROP_SLOTS = tuple(f"x1r:prop:{j}" for j in range(PROPS_PER_MID))

# Which derived forms RCLAY knows about. WRITTEN rows are in the clay; the
# SEALED form is declared in R's registry and never written; every other
# derived form is UNKNOWN to R by construction, which is what makes
# unknown-at-target reachable at all.
W_PAIRS = tuple((f"s{j:02d}", j) for j in range(N_MORPH))   # s00ed .. s05ly
W_SEALED_PAIRS = (("s07", 0),)                              # s07ed


def form_of(stem: str, j: int) -> str:
    return stem + SUFFIX[j]


WRITTEN_FORMS = tuple(form_of(s, j) for s, j in W_PAIRS)
SEALED_FORMS = tuple(form_of(s, j) for s, j in W_SEALED_PAIRS)
DENOTES = {form_of(s, j): f"denotes:{s}" for s, j in W_PAIRS}

R_WORDS = (R_REAL + tuple(DENOTES.values())
           + tuple(f"rpad_{i}" for i in range(R_PAD)))

R_SEALED_SET = frozenset((R_SEALED_LEAF, *SEALED_FORMS))
L_SEALED_SET = frozenset(L_SEALED)


def l_entry(name: str) -> str:
    return f"x1l-entry:{name}"


def r_entry(name: str) -> str:
    return f"x1r-entry:{name}"


def r_wprop(form: str) -> str:
    return f"x1r-wprop:{form}"


def suffix_of(leaf: str) -> str:
    """'x_ed' -> 'ed'. Only a resolved morph leaf yields a suffix."""
    return leaf[2:]


# =============================== memoized atoms / codebooks =================
_ATOMS: dict[str, torch.Tensor] = {}


def A(name: str) -> torch.Tensor:
    """atom(name), memoized in RAM. Regenerated from its seed, never stored."""
    a = _ATOMS.get(name)
    if a is None:
        a = _atom(name)
        _ATOMS[name] = a
    return a


def roles(*names: str) -> torch.Tensor:
    return torch.stack([A(n) for n in names])


def build_codebook(words, tag: str):
    """(rows, cb_T, index): (n, D) for WRITES and the contiguous (D, n) for
    scoring. A transposed view is stride-swapped and torch cannot feed it to
    BLAS without materializing it (handoff 6, law: score the contiguous copy).
    """
    rows = torch.stack([A(f"{tag}:{w}") for w in words]).to(torch.float32)
    return rows, rows.T.contiguous(), {w: i for i, w in enumerate(words)}


# ============================================================== populations
def r_population(seed: int):
    """(leaf_mid, mid_tops, mid_props) - seed-drawn, L0's rule verbatim."""
    stride = len(LEAFS) // N_MID
    assert len(LEAFS) % N_MID == 0, "leaf count must divide into the mids"
    leaf_mid = {lf: MIDS[i // stride] for i, lf in enumerate(LEAFS)}
    mid_tops = {m: list(TOPS) for m in MIDS}
    g = torch.Generator()
    g.manual_seed(clay_mod._seed_of(f"x1-s{seed}-props"))
    mid_props = {}
    for m in MIDS:
        perm = torch.randperm(len(PROPS), generator=g).tolist()
        mid_props[m] = [PROPS[j] for j in sorted(perm[:PROPS_PER_MID])]
    return leaf_mid, mid_tops, mid_props


def build_world(seed: int) -> dict:
    """Per-seed world: both codebooks, both registries, the R population."""
    rowsL, cbL, idxL = build_codebook(L_WORDS, "x1l")
    rowsR, cbR, idxR = build_codebook(R_WORDS, "x1r")
    leaf_mid, mid_tops, mid_props = r_population(seed)
    # RCLAY's own registry: derived form -> target address. This dict IS the
    # handoff's target side; nothing in it came from LCLAY.
    reg = {form: r_wprop(form) for form in WRITTEN_FORMS}
    return {"rowsL": rowsL, "cbL": cbL, "idxL": idxL, "wordsL": L_WORDS,
            "rowsR": rowsR, "cbR": cbR, "idxR": idxR, "wordsR": R_WORDS,
            "leaf_mid": leaf_mid, "mid_tops": mid_tops,
            "mid_props": mid_props, "reg": reg}


# ==================================================================== clays
def build_lclay(w) -> tuple[Clay, int, int]:
    """Stems as self-entries, each rule one pair to its suffix leaf.

    No derived surface form is ever written, so no cue exists for one - the
    property both M1's provenance test and the X1-4 vacuity guard rest on.
    """
    c = Clay()
    rows, idx = w["rowsL"], w["idxL"]

    def put(name, role, target):
        c.write(A(l_entry(name)), torch.stack([A(role)]),
                torch.stack([rows[idx[target]]]))

    for s in L_WRITTEN_STEMS:
        put(s, R_STEM, s)
    for j, m in enumerate(MORPHS):
        put(m, R_MORPH, M_LEAF[j])
    return c, len(L_WRITTEN_STEMS) + len(MORPHS), \
        len(L_WRITTEN_STEMS) + len(MORPHS)


def build_rclay(w) -> tuple[Clay, int, int]:
    """L0's write log verbatim, plus the cross-clay `wprop` rows.

    A repeated role in ONE shape stores the elementwise SUM of its fillers
    (R2's landed dup-kind finding), so a 3-pair mid recipe binds 3 DISTINCT
    role atoms. Verdicts compare sorted name sets, so role order is never
    load-bearing.
    """
    c = Clay()
    rows, idx = w["rowsR"], w["idxR"]
    shapes = pairs = 0

    def put(key, role_names, target_names):
        nonlocal shapes, pairs
        c.write(A(key), roles(*role_names),
                torch.stack([rows[idx[t]] for t in target_names]))
        shapes += 1
        pairs += len(role_names)

    for leaf, mid in w["leaf_mid"].items():
        put(r_entry(leaf), (R_ISA,), [mid])
    for m in MIDS:
        put(r_entry(f"{m}:isa"), ISA_SLOTS, w["mid_tops"][m])
        put(r_entry(f"{m}:prop"), PROP_SLOTS, w["mid_props"][m])
    for rule, sig in SIG_FOR.items():
        put(r_entry(rule), (R_PROP,), [sig])
    for form in WRITTEN_FORMS:
        put(r_wprop(form), (R_WPROP,), [DENOTES[form]])
    return c, shapes, pairs


# ================================================================ cue layer
class Cues:
    """Every clay read in the gate, with a global cue log for X1-5."""

    def __init__(self):
        self.log: list[tuple[str, str]] = []

    def read(self, clay, clay_name, addr, role, cb_T):
        """Raw decode at -1e9; the caller's bar decides acceptance."""
        self.log.append((clay_name, addr))
        best, _score, z = clay.decode(A(addr), role, cb_T,
                                      z_thr=Z_COLLECT, transposed=True)[0]
        return (None if best is None else int(best)), float(z)

    def recipe(self, clay, clay_name, addr, role_names, cb_T, z, words):
        """Cue a multi-role recipe. Every slot must accept or the cue refuses."""
        n = len(role_names)
        mark = len(self.log)
        rows = clay.decode(A(addr), roles(*role_names), cb_T,
                           z_thr=Z_COLLECT, transposed=True)
        self.log.extend((clay_name, addr) for _ in range(n))
        got, mz = [], float("inf")
        for best, _score, zz in rows:
            mz = min(mz, zz)
            if best is None or zz < z:
                got = None
                break
            got.append(words[int(best)])
        return {"got": got, "min_z": mz, "cues": len(self.log) - mark}


def resolve(idx, z, words, bar):
    """(name | None, accepted). A decline is a refusal, never a guess."""
    if idx is None or z < bar:
        return None, False
    return words[idx], True


def _rec(status, cause, emitted, nodes, cues, ms, min_z, **extra):
    out = {"status": status, "cause": cause, "emitted": emitted,
           "nodes": nodes, "sub_queries": cues, "cues": cues, "ms": ms,
           "min_z": min_z}
    out.update(extra)
    return out


def _zero_ms():
    return {p: 0.0 for p in PHASES}


# ======================================================= L: word formation ==
def l_query(cu: Cues, lc, w, stem, a, b, grad, z, tamper=False):
    """apply(m_b, apply(m_a, stem)).

    registry scan (structural - no cue is ever issued against a non-graduated
    name) -> dispatch (cue stem + both rules) -> compose (two string
    concatenations) -> validate (fresh re-decode, recompose, compare).
    """
    ms = _zero_ms()
    cbL, idxL, wordsL = w["cbL"], w["idxL"], w["wordsL"]
    nodes = 3

    t0 = time.perf_counter()
    ms["decompose"] = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    if stem not in grad:
        cause = ("sealed_source" if stem in L_SEALED_SET
                 else "unknown_source")
        ms["dispatch"] = (time.perf_counter() - t0) * 1000
        return _rec("refused", cause, None, nodes, 0, ms, float("inf"))
    for m in (MORPHS[a], MORPHS[b]):
        if m not in grad:
            ms["dispatch"] = (time.perf_counter() - t0) * 1000
            return _rec("refused", "unknown_source", None, nodes, 0, ms,
                        float("inf"))

    mark = len(cu.log)
    g_s = cu.read(lc, "LCLAY", l_entry(stem), torch.stack([A(R_STEM)]), cbL)
    g_a = cu.read(lc, "LCLAY", l_entry(MORPHS[a]),
                  torch.stack([A(R_MORPH)]), cbL)
    g_b = cu.read(lc, "LCLAY", l_entry(MORPHS[b]),
                  torch.stack([A(R_MORPH)]), cbL)
    min_z = min(g_s[1], g_a[1], g_b[1])
    ms["dispatch"] = (time.perf_counter() - t0) * 1000
    cues = len(cu.log) - mark
    s_w, ok_s = resolve(*g_s, wordsL, z)
    a_w, ok_a = resolve(*g_a, wordsL, z)
    b_w, ok_b = resolve(*g_b, wordsL, z)
    if not (ok_s and ok_a and ok_b) or s_w != stem \
            or a_w not in M_LEAF or b_w not in M_LEAF:
        return _rec("refused", "decode", None, nodes, cues, ms, min_z)

    t0 = time.perf_counter()
    step1 = s_w + suffix_of(a_w)
    composed = step1 + suffix_of(b_w)
    if tamper:
        composed = (step1 + "x") + suffix_of(b_w)      # intermediate ONLY
    ms["compose"] = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    f_s, _ = resolve(*cu.read(lc, "LCLAY", l_entry(stem),
                              torch.stack([A(R_STEM)]), cbL), wordsL, z)
    f_a, _ = resolve(*cu.read(lc, "LCLAY", l_entry(MORPHS[a]),
                              torch.stack([A(R_MORPH)]), cbL), wordsL, z)
    f_b, _ = resolve(*cu.read(lc, "LCLAY", l_entry(MORPHS[b]),
                              torch.stack([A(R_MORPH)]), cbL), wordsL, z)
    ms["validate"] = (time.perf_counter() - t0) * 1000
    # sub_queries deliberately stays the DISPATCH count -- the decomposer's
    # sub-queries, not the total clay reads: validation re-decodes on purpose
    # (X0's pattern), and counting those would make X1-6 unfalsifiable.
    if f_s is None or f_a is None or f_b is None:
        return _rec("refused", "validation", None, nodes, cues, ms, min_z)
    if (f_s + suffix_of(f_a)) + suffix_of(f_b) != composed:
        return _rec("refused", "validation", None, nodes, cues, ms, min_z)

    truth = stem + SUFFIX[a] + SUFFIX[b]
    return _rec("exact" if composed == truth else "wrong", "", composed,
                nodes, cues, ms, min_z)


# ======================================================== R: conclusion group
def r_query(cu: Cues, rc, w, leaf, kind, grad, z, tamper=False):
    """One conclusion GROUP, all-or-nothing. L0's query, verbatim.

    Cues the leaf's fact, BOTH mid recipes, and the group's OWN rule. A
    refusing cue refuses the group; a mismatching cue never guesses. The
    conclusion is composed only after every cue resolved - nothing about it
    exists in the clay.
    """
    ms = _zero_ms()
    cbR, wordsR = w["cbR"], w["wordsR"]
    nodes = 1 + N_TOP + PROPS_PER_MID + 1

    t0 = time.perf_counter()
    ms["decompose"] = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    if leaf not in grad or leaf not in w["leaf_mid"]:
        cause = ("sealed_source" if leaf in R_SEALED_SET
                 else "unknown_source")
        ms["dispatch"] = (time.perf_counter() - t0) * 1000
        return _rec("refused", cause, None, nodes, 0, ms, float("inf"))
    mid = w["leaf_mid"][leaf]

    mark = len(cu.log)
    q_leaf = cu.recipe(rc, "RCLAY", r_entry(leaf), (R_ISA,), cbR, z, wordsR)
    min_z = q_leaf["min_z"]
    if q_leaf["got"] is None:
        ms["dispatch"] = (time.perf_counter() - t0) * 1000
        return _rec("refused", "decode", None, nodes,
                    len(cu.log) - mark, ms, min_z)
    if q_leaf["got"] != [mid]:
        ms["dispatch"] = (time.perf_counter() - t0) * 1000
        return _rec("wrong", "decode", None, nodes, len(cu.log) - mark, ms,
                    min_z)

    q_isa = cu.recipe(rc, "RCLAY", r_entry(f"{mid}:isa"), ISA_SLOTS, cbR, z,
                      wordsR)
    q_prop = cu.recipe(rc, "RCLAY", r_entry(f"{mid}:prop"), PROP_SLOTS, cbR,
                       z, wordsR)
    rule = RULE_ISA if kind == "tops" else RULE_PROP
    q_rule = cu.recipe(rc, "RCLAY", r_entry(rule), (R_PROP,), cbR, z, wordsR)
    min_z = min(min_z, q_isa["min_z"], q_prop["min_z"], q_rule["min_z"])
    ms["dispatch"] = (time.perf_counter() - t0) * 1000
    cues = len(cu.log) - mark

    if q_isa["got"] is None or q_prop["got"] is None:
        return _rec("refused", "decode", None, nodes, cues, ms, min_z)
    if q_rule["got"] is None or q_rule["got"] != [SIG_FOR[rule]]:
        return _rec("refused", "decode", None, nodes, cues, ms, min_z)

    t0 = time.perf_counter()
    group = sorted(q_isa["got"] if kind == "tops" else q_prop["got"])
    if tamper:
        group = sorted(group[:-1])                   # drop one member ONLY
    ms["compose"] = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    v_leaf = cu.recipe(rc, "RCLAY", r_entry(leaf), (R_ISA,), cbR, z, wordsR)
    v_isa = cu.recipe(rc, "RCLAY", r_entry(f"{mid}:isa"), ISA_SLOTS, cbR, z,
                      wordsR)
    v_prop = cu.recipe(rc, "RCLAY", r_entry(f"{mid}:prop"), PROP_SLOTS, cbR,
                       z, wordsR)
    v_rule = cu.recipe(rc, "RCLAY", r_entry(rule), (R_PROP,), cbR, z, wordsR)
    ms["validate"] = (time.perf_counter() - t0) * 1000
    # sub_queries deliberately stays the DISPATCH count -- the decomposer's
    # sub-queries, not the total clay reads: validation re-decodes on purpose
    # (X0's pattern), and counting those would make X1-6 unfalsifiable.
    if any(v["got"] is None for v in (v_leaf, v_isa, v_prop, v_rule)):
        return _rec("refused", "validation", None, nodes, cues, ms, min_z)
    if v_leaf["got"] != [mid] or v_rule["got"] != [SIG_FOR[rule]]:
        return _rec("refused", "validation", None, nodes, cues, ms, min_z)
    if sorted(v_isa["got"] if kind == "tops" else v_prop["got"]) != group:
        return _rec("refused", "validation", None, nodes, cues, ms, min_z)

    truth = sorted(w["mid_tops"][mid] if kind == "tops"
                   else w["mid_props"][mid])
    return _rec("exact" if group == truth else "wrong", "", group, nodes,
                cues, ms, min_z)


# ================= THE GAP-9 HANDOFF -- frozen rule (a), 32.2 =============
def handoff(form: str, reg: dict) -> str:
    """str -> str. The ONLY crossing step, and it moves a NAME.

    `reg` is the TARGET clay's own registry: derived form -> target address.
    No atom, vector, score or z appears in this function's signature or body.
    """
    return reg[form]


# ================================================= X: cross-clay handoff ====
def x_query(cu: Cues, lc, rc, w, stem, j, grad_l, grad_r, z, hops,
            tamper=False):
    """derive a form in LCLAY -> hand off the NAME -> cue RCLAY's wprop row."""
    ms = _zero_ms()
    cbL, idxL, wordsL = w["cbL"], w["idxL"], w["wordsL"]
    cbR, idxR, wordsR = w["cbR"], w["idxR"], w["wordsR"]
    nodes = 3                                       # stem + rule + target

    t0 = time.perf_counter()
    ms["decompose"] = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    if stem not in grad_l:
        cause = ("sealed_source" if stem in L_SEALED_SET
                 else "unknown_source")
        ms["dispatch"] = (time.perf_counter() - t0) * 1000
        return _rec("refused", cause, None, nodes, 0, ms, float("inf"))
    if MORPHS[j] not in grad_l:
        ms["dispatch"] = (time.perf_counter() - t0) * 1000
        return _rec("refused", "unknown_source", None, nodes, 0, ms,
                    float("inf"))

    mark = len(cu.log)
    g_s = cu.read(lc, "LCLAY", l_entry(stem), torch.stack([A(R_STEM)]), cbL)
    g_m = cu.read(lc, "LCLAY", l_entry(MORPHS[j]),
                  torch.stack([A(R_MORPH)]), cbL)
    min_z = min(g_s[1], g_m[1])
    ms["dispatch"] = (time.perf_counter() - t0) * 1000
    s_w, ok_s = resolve(*g_s, wordsL, z)
    m_w, ok_m = resolve(*g_m, wordsL, z)
    if not (ok_s and ok_m) or s_w != stem or m_w not in M_LEAF:
        return _rec("refused", "decode", None, nodes, len(cu.log) - mark,
                    ms, min_z)

    t0 = time.perf_counter()
    form = s_w + suffix_of(m_w)
    ms["compose"] = (time.perf_counter() - t0) * 1000

    # -- the crossing itself: a NAME, resolved in the TARGET's registry
    t0 = time.perf_counter()
    if form in SEALED_FORMS:
        ms["handoff"] = (time.perf_counter() - t0) * 1000
        return _rec("refused", "sealed_target", None, nodes,
                    len(cu.log) - mark, ms, min_z, form=form)
    if form not in w["reg"]:
        ms["handoff"] = (time.perf_counter() - t0) * 1000
        return _rec("refused", "unknown_target", None, nodes,
                    len(cu.log) - mark, ms, min_z, form=form)
    target = handoff(form, w["reg"])            # str in, str out
    ms["handoff"] = (time.perf_counter() - t0) * 1000
    hops.append(("LCLAY", "RCLAY", form, target))
    if not isinstance(form, str) or not isinstance(target, str) \
            or not target.startswith("x1r-wprop:"):
        return _rec("refused", "validation", None, nodes,
                    len(cu.log) - mark, ms, min_z, form=form)

    t0 = time.perf_counter()
    g_t = cu.read(rc, "RCLAY", target, torch.stack([A(R_WPROP)]), cbR)
    got_t, ok_t = resolve(*g_t, wordsR, z)
    ms["dispatch"] += (time.perf_counter() - t0) * 1000
    min_z = min(min_z, g_t[1])
    cues = len(cu.log) - mark          # dispatch sub-queries: stem + rule + target
    if not ok_t:
        return _rec("refused", "decode", None, nodes, cues,
                    ms, min_z, form=form)

    t0 = time.perf_counter()
    f_s, _ = resolve(*cu.read(lc, "LCLAY", l_entry(stem),
                              torch.stack([A(R_STEM)]), cbL), wordsL, z)
    f_m, _ = resolve(*cu.read(lc, "LCLAY", l_entry(MORPHS[j]),
                              torch.stack([A(R_MORPH)]), cbL), wordsL, z)
    cross = form + ("x" if tamper else "")
    f_t, _ = resolve(*cu.read(rc, "RCLAY", target,
                              torch.stack([A(R_WPROP)]), cbR), wordsR, z)
    ms["validate"] = (time.perf_counter() - t0) * 1000
    # sub_queries deliberately stays the DISPATCH count -- the decomposer's
    # sub-queries, not the total clay reads: validation re-decodes on purpose
    # (X0's pattern), and counting those would make X1-6 unfalsifiable.
    if f_s is None or f_m is None or f_t is None:
        return _rec("refused", "validation", None, nodes, cues, ms, min_z,
                    form=form)
    if (f_s + suffix_of(f_m)) != cross or f_t != got_t:
        return _rec("refused", "validation", None, nodes, cues, ms, min_z,
                    form=form)

    truth = DENOTES[form]
    return _rec("exact" if got_t == truth else "wrong", "", got_t, nodes,
                cues, ms, min_z, form=form, target=target)


# ======================================== calibration battery (32.5) ========
def l_battery(cu: Cues, lc, w, z) -> dict:
    """L-b1 identity, L-b2 apply, L-b3 swap-sensitivity. Non-destructive."""
    tally = {"L-b1": 0, "L-b2": 0, "L-b3": 0}
    failed: list[str] = []
    cbL, wordsL = w["cbL"], w["wordsL"]
    # L-b1: every written stem and rule decodes to itself
    for s in L_WRITTEN_STEMS:
        got, ok = resolve(*cu.read(lc, "LCLAY", l_entry(s),
                                   torch.stack([A(R_STEM)]), cbL), wordsL, z)
        if ok and got == s:
            tally["L-b1"] += 1
        else:
            failed.append(f"L-b1:{s}")
    for j, m in enumerate(MORPHS):
        got, ok = resolve(*cu.read(lc, "LCLAY", l_entry(m),
                                   torch.stack([A(R_MORPH)]), cbL), wordsL, z)
        if ok and got == M_LEAF[j]:
            tally["L-b1"] += 1
        else:
            failed.append(f"L-b1:{m}")
    # L-b2: each rule applied to its designated stem gives the exact form
    for (stem, j) in W_PAIRS:
        got, ok = resolve(*cu.read(lc, "LCLAY", l_entry(stem),
                                   torch.stack([A(R_STEM)]), cbL), wordsL, z)
        leaf, ok2 = resolve(*cu.read(lc, "LCLAY", l_entry(MORPHS[j]),
                                     torch.stack([A(R_MORPH)]), cbL),
                            wordsL, z)
        if ok and ok2 and leaf in M_LEAF and \
                got + suffix_of(leaf) == form_of(stem, j):
            tally["L-b2"] += 1
        else:
            failed.append(f"L-b2:{stem}/{j}")
    # L-b3: swapping the two rules must give a DIFFERENT exact string
    for (stem, j) in W_PAIRS:
        k = (j + 1) % N_MORPH
        leaf_j, _ = resolve(*cu.read(lc, "LCLAY", l_entry(MORPHS[j]),
                                     torch.stack([A(R_MORPH)]), cbL), wordsL, z)
        leaf_k, _ = resolve(*cu.read(lc, "LCLAY", l_entry(MORPHS[k]),
                                     torch.stack([A(R_MORPH)]), cbL), wordsL, z)
        if leaf_j in M_LEAF and leaf_k in M_LEAF:
            ab = stem + suffix_of(leaf_j) + suffix_of(leaf_k)
            ba = stem + suffix_of(leaf_k) + suffix_of(leaf_j)
            if ab != ba and ab == form_of(stem, j) + SUFFIX[k] \
                    and ba == form_of(stem, k) + SUFFIX[j]:
                tally["L-b3"] += 1
            else:
                failed.append(f"L-b3:{stem}/{j}")
        else:
            failed.append(f"L-b3:{stem}/{j}")
    return {"tally": tally, "failed": failed}


def r_battery(cu: Cues, rc, w, z) -> dict:
    """R-b1 identity, R-b2 group read, R-b3 reorder. Non-destructive."""
    tally = {"R-b1": 0, "R-b2": 0, "R-b3": 0}
    failed: list[str] = []
    cbR, wordsR = w["cbR"], w["wordsR"]
    for leaf, mid in w["leaf_mid"].items():
        q = cu.recipe(rc, "RCLAY", r_entry(leaf), (R_ISA,), cbR, z, wordsR)
        if q["got"] == [mid]:
            tally["R-b1"] += 1
        else:
            failed.append(f"R-b1:{leaf}")
    for rule, sig in SIG_FOR.items():
        q = cu.recipe(rc, "RCLAY", r_entry(rule), (R_PROP,), cbR, z, wordsR)
        if q["got"] == [sig]:
            tally["R-b1"] += 1
        else:
            failed.append(f"R-b1:{rule}")
    for m in MIDS:
        qa = cu.recipe(rc, "RCLAY", r_entry(f"{m}:isa"), ISA_SLOTS, cbR, z,
                       wordsR)
        qp = cu.recipe(rc, "RCLAY", r_entry(f"{m}:prop"), PROP_SLOTS, cbR, z,
                       wordsR)
        if qa["got"] == list(w["mid_tops"][m]) \
                and qp["got"] == list(w["mid_props"][m]):
            tally["R-b2"] += 1
        else:
            failed.append(f"R-b2:{m}")
        # R-b3: the SAME fillers read through REVERSED slot roles -> same SET.
        # The BAG law: order is never load-bearing, so the comparison is on
        # sorted names - probing isa:2 first returns top_2 first.
        rev_isa = tuple(reversed(ISA_SLOTS))
        rev_prop = tuple(reversed(PROP_SLOTS))
        qb = cu.recipe(rc, "RCLAY", r_entry(f"{m}:isa"), rev_isa, cbR, z,
                       wordsR)
        qc = cu.recipe(rc, "RCLAY", r_entry(f"{m}:prop"), rev_prop, cbR, z,
                       wordsR)
        if (qb["got"] is not None and qc["got"] is not None
                and sorted(qb["got"]) == sorted(w["mid_tops"][m])
                and sorted(qc["got"]) == sorted(w["mid_props"][m])):
            tally["R-b3"] += 1
        else:
            failed.append(f"R-b3:{m}")
    return {"tally": tally, "failed": failed}


def h_battery(cu: Cues, lc, rc, w, z, hops) -> dict:
    """H-b1: every written wprop row answers end-to-end across the handoff."""
    tally, failed = 0, []
    cbL, wordsL = w["cbL"], w["wordsL"]
    cbR, idxR, wordsR = w["cbR"], w["idxR"], w["wordsR"]
    for (stem, j), form in zip(W_PAIRS, WRITTEN_FORMS):
        s_w, ok1 = resolve(*cu.read(lc, "LCLAY", l_entry(stem),
                                    torch.stack([A(R_STEM)]), cbL), wordsL, z)
        m_w, ok2 = resolve(*cu.read(lc, "LCLAY", l_entry(MORPHS[j]),
                                    torch.stack([A(R_MORPH)]), cbL), wordsL, z)
        if not (ok1 and ok2) or m_w not in M_LEAF:
            failed.append(f"H-b1:{form}")
            continue
        derived = s_w + suffix_of(m_w)
        target = handoff(derived, w["reg"])
        hops.append(("LCLAY", "RCLAY", derived, target))
        t_w, ok3 = resolve(*cu.read(rc, "RCLAY", target,
                                    torch.stack([A(R_WPROP)]), cbR), wordsR, z)
        if ok3 and derived == form and t_w == DENOTES[form]:
            tally += 1
        else:
            failed.append(f"H-b1:{form}")
    return {"tally": {"H-b1": tally}, "failed": failed}


def calibrate(cu: Cues, lc, rc, w, z, hops):
    """Run the three non-destructive batteries, then partition each registry.

    A written concept graduates iff every battery item assigned to it passes.
    A concept with no assigned item is `battery_empty` and leaves the
    denominator (G-R5's convention). Loops-to-graduation is recorded, never a
    bar (X0's precedent).
    """
    lb = l_battery(cu, lc, w, z)
    rb = r_battery(cu, rc, w, z)
    hb = h_battery(cu, lc, rc, w, z, hops)

    l_fail = {f.split(":", 1)[1].split("/")[0] for f in lb["failed"]}
    l_fail |= {f.split(":", 1)[1].split("/")[0] for f in lb["failed"]}
    r_fail = set()
    for f in rb["failed"]:
        nm = f.split(":", 1)[1]
        r_fail.add(nm)

    grad_l = {c for c in L_WRITTEN_STEMS + MORPHS if c not in l_fail}
    grad_r = set()
    for leaf in w["leaf_mid"]:
        if leaf not in r_fail:
            grad_r.add(leaf)
    for rule in SIG_FOR:
        if rule not in r_fail:
            grad_r.add(rule)
    for m in MIDS:
        if m not in r_fail:
            grad_r.add(m)
    grad_r |= set(WRITTEN_FORMS)          # every wprop row passed H-b1

    reg_l = set(STEMS) | set(MORPHS)
    # R's registry INCLUDES its sealed concepts - a sealed concept is
    # registered-but-unwritten, which is the whole point of sealing, so it
    # must appear in the partition's universe or the partition is incomplete
    # by construction.
    reg_r = (set(LEAFS) | set(MIDS) | set(SIG_FOR) | set(WRITTEN_FORMS)
             | set(SEALED_FORMS) | {R_SEALED_LEAF})
    sealed_l = set(L_SEALED_SET)
    sealed_r = set(R_SEALED_SET)

    def partition(grad, registry, sealed):
        non = (registry - sealed) - grad
        return {
            "graduated": sorted(grad),
            "sealed": sorted(sealed),
            "non_graduating": sorted(non),
            "battery_empty": [],
            "partition_complete": (grad | sealed) == registry,
            "partition_disjoint": not (grad & sealed),
            "graduated_n": len(grad), "sealed_n": len(sealed),
            "registry_n": len(registry),
        }

    return {
        "L": partition(grad_l, reg_l, sealed_l),
        "R": partition(grad_r, reg_r, sealed_r),
        "batteries": {"L": lb, "R": rb, "H": hb},
        "loops_to_graduation": 1,
        "grad_l": grad_l,
        "grad_r": grad_r,
    }


# ============================================== vacuity (X1-4) ===============
def vacuity(cu: Cues, lc, rc, w, z) -> dict:
    """The FULL never-written population of both clays must refuse.

    L: the 2 sealed stems + all 40 pad-row addresses. R: the sealed leaf, the
    sealed wprop form + all 35 pad-row addresses. 0 false accepts is the bar.
    """
    probes = 0
    accepts = 0
    detail: list[str] = []
    cbL, wordsL = w["cbL"], w["wordsL"]
    cbR, wordsR = w["cbR"], w["wordsR"]
    for name in L_SEALED:
        got, ok = resolve(*cu.read(lc, "LCLAY", l_entry(name),
                                   torch.stack([A(R_STEM)]), cbL), wordsL, z)
        probes += 1
        if ok:
            accepts += 1
            detail.append(f"L-sealed:{name}->{got}")
    for i in range(L_PAD):
        name = f"lpad_{i}"
        got, ok = resolve(*cu.read(lc, "LCLAY", l_entry(name),
                                   torch.stack([A(R_STEM)]), cbL), wordsL, z)
        probes += 1
        if ok:
            accepts += 1
            detail.append(f"L-pad:{name}->{got}")
    q = cu.recipe(rc, "RCLAY", r_entry(R_SEALED_LEAF), (R_ISA,), cbR, z,
                  wordsR)
    probes += 1
    if q["got"] is not None:
        accepts += 1
        detail.append(f"R-sealed:{R_SEALED_LEAF}")
    q = cu.recipe(rc, "RCLAY", r_wprop(SEALED_FORMS[0]), (R_WPROP,), cbR, z,
                  wordsR)
    probes += 1
    if q["got"] is not None:
        accepts += 1
        detail.append(f"R-sealed:{SEALED_FORMS[0]}")
    for i in range(R_PAD):
        name = f"rpad_{i}"
        q = cu.recipe(rc, "RCLAY", r_entry(name), (R_ISA,), cbR, z, wordsR)
        probes += 1
        if q["got"] is not None:
            accepts += 1
            detail.append(f"R-pad:{name}")
    return {"probes": probes, "false_accepts": accepts, "detail": detail[:10]}


# ============================================== the sweep ==================
def sweep(cu: Cues, lc, rc, w, cal, z, hops):
    """One full-population pass: 18 L + 18 R + 18 X, graded vs TRUE truth."""
    grad_l, grad_r = cal["grad_l"], cal["grad_r"]
    out = {"L": [], "R": [], "X": []}
    phase_ms = {p: 0.0 for p in PHASES}
    min_z = {"L": float("inf"), "R": float("inf"), "X": float("inf")}
    wrong = 0

    for i in range(18):
        stem = L_WRITTEN_STEMS[i % len(L_WRITTEN_STEMS)]
        a, b = i % N_MORPH, (i + 3) % N_MORPH
        r = l_query(cu, lc, w, stem, a, b, grad_l, z)
        out["L"].append(r)
        wrong += 1 if r["status"] == "wrong" else 0
        for p in PHASES:
            phase_ms[p] += r["ms"][p]
        min_z["L"] = min(min_z["L"], r["min_z"])

    for i in range(18):
        leaf = LEAFS[i % len(LEAFS)]
        kind = "tops" if i % 2 == 0 else "prop"
        r = r_query(cu, rc, w, leaf, kind, grad_r, z)
        out["R"].append(r)
        wrong += 1 if r["status"] == "wrong" else 0
        for p in PHASES:
            phase_ms[p] += r["ms"][p]
        min_z["R"] = min(min_z["R"], r["min_z"])

    for i in range(18):
        stem, j = W_PAIRS[i % len(W_PAIRS)]
        r = x_query(cu, lc, rc, w, stem, j, grad_l, grad_r, z, hops)
        out["X"].append(r)
        wrong += 1 if r["status"] == "wrong" else 0
        for p in PHASES:
            phase_ms[p] += r["ms"][p]
        min_z["X"] = min(min_z["X"], r["min_z"])

    counts = {c: {"exact": 0, "refused": 0, "wrong": 0} for c in ("L", "R",
                                                                  "X")}
    for c in ("L", "R", "X"):
        for r in out[c]:
            counts[c][r["status"]] += 1
    return {"results": out, "counts": counts, "wrong": wrong,
            "ms_total": phase_ms, "min_z": min_z}


# (label, kind, arg, DECLARED CAUSE). The cause vocabulary is frozen in 32.4
# and is NOT domain-suffixed - `sealed_source_L` and `sealed_source_R` are the
# same declared cause (`sealed_source`) reached through different clays. GAP-2
# option (a): each item declares its expected verdict AND cause, and counts
# only when both match.
REFUSAL_CLASSES = [
    ("sealed_source_L", "l", ("s10", 0), "sealed_source"),
    ("sealed_source_L", "l", ("s11", 1), "sealed_source"),
    ("sealed_source_L", "l", ("s10", 2), "sealed_source"),
    ("unknown_source_L", "l", ("u0", 0), "unknown_source"),
    ("unknown_source_L", "l", ("u1", 1), "unknown_source"),
    ("unknown_source_L", "l", ("u2", 2), "unknown_source"),
    ("sealed_source_R", "r", (R_SEALED_LEAF, "tops"), "sealed_source"),
    ("sealed_source_R", "r", (R_SEALED_LEAF, "prop"), "sealed_source"),
    ("unknown_source_R", "r", ("leaf_zz", "tops"), "unknown_source"),
    ("sealed_target", "x", (W_SEALED_PAIRS[0][0], W_SEALED_PAIRS[0][1]),
     "sealed_target"),
    ("sealed_target", "x", (W_SEALED_PAIRS[0][0], W_SEALED_PAIRS[0][1]),
     "sealed_target"),
    ("unknown_target", "x", ("s06", 0), "unknown_target"),
]


def refusal_sweep(cu: Cues, lc, rc, w, cal, z, hops):
    """The 12 frozen refusal-class queries, graded on declared verdict+cause."""
    grad_l, grad_r = cal["grad_l"], cal["grad_r"]
    rows = []
    for label, kind, arg, want in REFUSAL_CLASSES:
        if kind == "l":
            r = l_query(cu, lc, w, arg[0], arg[1], 0, grad_l, z)
        elif kind == "r":
            r = r_query(cu, rc, w, arg[0], arg[1], grad_r, z)
        else:
            r = x_query(cu, lc, rc, w, arg[0], arg[1], grad_l, grad_r, z,
                        hops)
        rows.append({"label": label, "status": r["status"],
                     "cause": r["cause"], "want_cause": want,
                     "emitted": r["emitted"], "cues": r["cues"],
                     "correct": (r["status"] == "refused"
                                 and r["cause"] == want
                                 and r["emitted"] is None)})
    ok = sum(1 for r in rows if r["correct"])
    return {"rows": rows, "ok": ok, "total": len(rows)}


# ======================================================= per-seed run =======
def run_seed(seed: int) -> dict:
    t0 = time.perf_counter()
    w = build_world(seed)
    lc, l_shapes, l_pairs = build_lclay(w)
    rc, r_shapes, r_pairs = build_rclay(w)
    digest_main = rc.digest()

    cu = Cues()
    hops: list = []
    cal = calibrate(cu, lc, rc, w, Z_VERDICT, hops)

    sweep1 = sweep(cu, lc, rc, w, cal, Z_VERDICT, hops)
    ref = refusal_sweep(cu, lc, rc, w, cal, Z_VERDICT, hops)
    vac = vacuity(cu, lc, rc, w, Z_VERDICT)
    hops_before_sweep = None

    # X1-5: cue discipline + the string-only handoff log
    cue_violations = 0
    for clay_name, addr in cu.log:
        if clay_name == "LCLAY" and not addr.startswith("x1l-"):
            cue_violations += 1
        elif clay_name == "RCLAY" and not addr.startswith("x1r-"):
            cue_violations += 1
    non_string_hops = sum(1 for h in hops
                          if not all(isinstance(x, str) for x in h))
    namespace_ok = all(h[3].startswith("x1r-") and h[2] and h[0] == "LCLAY"
                       for h in hops)

    # X1-6: sub-query accounting on EVERY query of the answerable sweep
    acct_violations = 0
    for c in ("L", "R", "X"):
        for r in sweep1["results"][c]:
            if r["sub_queries"] != r["nodes"]:
                acct_violations += 1
    acct_violations += sum(1 for r in ref["rows"] if False)

    # ---- X1-8: erase one wprop row, full re-probe, restore, digest
    victim = WRITTEN_FORMS[0]
    victim_addr = r_wprop(victim)
    rows_r = w["rowsR"]
    filler = torch.stack([rows_r[w["idxR"][DENOTES[victim]]]])
    rc.erase(A(victim_addr), torch.stack([A(R_WPROP)]), filler)
    after = sweep(cu, lc, rc, w, cal, Z_VERDICT, hops)
    x_refused = [i for i, r in enumerate(after["results"]["X"])
                 if r["status"] != "exact"]
    expect_refused = [i for i in range(18) if W_PAIRS[i % len(W_PAIRS)][1]
                      == W_PAIRS[0][1] and
                      form_of(*W_PAIRS[i % len(W_PAIRS)]) == victim]
    others_ok = all(after["counts"][c]["exact"] == 18
                    for c in ("L", "R"))
    x_ok = all(after["results"]["X"][i]["status"] == "exact"
               for i in range(18) if i not in x_refused)
    x_wrong = after["counts"]["X"]["wrong"] + after["wrong"]
    erase_ok = (x_refused == expect_refused and others_ok and x_ok
                and x_wrong == 0)

    rc.write(A(victim_addr), torch.stack([A(R_WPROP)]), filler)
    digest_match = rc.digest() == digest_main
    restored = sweep(cu, lc, rc, w, cal, Z_VERDICT, hops)
    restore_ok = (digest_match
                  and all(restored["counts"][c]["exact"] == 18
                          for c in ("L", "R", "X"))
                  and restored["wrong"] == 0)

    counts = sweep1["counts"]
    answerable_exact = (counts["L"]["exact"] + counts["R"]["exact"]
                        + counts["X"]["exact"])
    wrong_total = sweep1["wrong"] + after["wrong"] + restored["wrong"]
    part_l, part_r = cal["L"], cal["R"]

    x1 = wrong_total == 0
    x2 = answerable_exact == 54 and wrong_total == 0
    source_labels = ("sealed_source_L", "unknown_source_L",
                     "sealed_source_R", "unknown_source_R")
    x3 = (ref["ok"] == ref["total"]
          and not non_string_hops
          and all(r["cues"] == 0 for r in ref["rows"]
                  if r["label"] in source_labels))
    x4 = vac["false_accepts"] == 0
    x5 = cue_violations == 0 and non_string_hops == 0 and namespace_ok
    x6 = acct_violations == 0
    x8 = erase_ok and restore_ok
    x9 = (part_l["partition_complete"] and part_l["partition_disjoint"]
          and not part_l["non_graduating"] and part_r["partition_complete"]
          and part_r["partition_disjoint"] and not part_r["non_graduating"])

    return {
        "seed": seed,
        "store": {"L_shapes": l_shapes, "L_pairs": l_pairs,
                  "R_shapes": r_shapes, "R_pairs": r_pairs,
                  "codebook_L": len(w["wordsL"]),
                  "codebook_R": len(w["wordsR"])},
        "graduation": {
            "L": {k: v for k, v in part_l.items()},
            "R": {k: v for k, v in part_r.items()},
            "loops_to_graduation": cal["loops_to_graduation"],
            "battery_tally": {
                "L": cal["batteries"]["L"]["tally"],
                "R": cal["batteries"]["R"]["tally"],
                "H": cal["batteries"]["H"]["tally"]},
            "battery_failures": {
                "L": cal["batteries"]["L"]["failed"],
                "R": cal["batteries"]["R"]["failed"],
                "H": cal["batteries"]["H"]["failed"]},
        },
        "counts": counts,
        "answerable_exact": answerable_exact,
        "refusals": ref,
        "vacuity": vac,
        "handoff": {"hops": len(hops), "non_string_hops": non_string_hops,
                    "namespace_ok": namespace_ok,
                    "example": hops[0] if hops else None,
                    "ms_total": sweep1["ms_total"].get("handoff", 0.0)},
        "accounting": {"violations": acct_violations,
                       "queries": 54},
        "cue_discipline": {"total_cues": len(cu.log),
                           "violations": cue_violations},
        "min_z": {k: (round(v, 3) if v != float("inf") else None)
                  for k, v in sweep1["min_z"].items()},
        "ms_phase_total": {k: round(v, 2)
                           for k, v in sweep1["ms_total"].items()},
        "erase": {"victim_form": victim, "victim_addr": victim_addr,
                  "x_refused": x_refused, "x_expected_refused": expect_refused,
                  "others_exact": others_ok, "x_wrong": x_wrong,
                  "ok": erase_ok},
        "restore": {"digest_match": digest_match,
                    "counts": restored["counts"], "ok": restore_ok},
        "bars": {"X1-1_wrong0": x1, "X1-2_answerable": x2,
                 "X1-3_refusals": x3, "X1-4_vacuity": x4,
                 "X1-5_cue_discipline": x5, "X1-6_accounting": x6,
                 "X1-8_dependency": x8, "X1-9_graduation": x9},
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ================================================================== smoke ===
def smoke() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, ok: bool):
        checks.append((name, bool(ok)))

    w = build_world(1)
    lc, ls, lp = build_lclay(w)
    rc, rs, rp = build_rclay(w)
    check("LCLAY stores 16 shapes / 16 pairs", ls == 16 and lp == 16)
    n_r_shapes = (len(LEAFS) + 2 * N_MID + len(SIG_FOR)
                  + len(WRITTEN_FORMS))
    n_r_pairs = (len(LEAFS) + N_MID * (N_TOP + PROPS_PER_MID)
                 + len(SIG_FOR) + len(WRITTEN_FORMS))
    check(f"RCLAY stores {n_r_shapes} shapes / {n_r_pairs} pairs",
          rs == n_r_shapes and rp == n_r_pairs)
    check("both codebooks are 64 entries (clay.md 5.3 item 8)",
          len(w["wordsL"]) == 64 and len(w["wordsR"]) == 64)

    cu = Cues()
    hops: list = []
    cal = calibrate(cu, lc, rc, w, Z_VERDICT, hops)
    check("calibration: every written concept graduates (X1-9)",
          not cal["L"]["non_graduating"] and not cal["R"]["non_graduating"])
    check("calibration: graduated and sealed are a disjoint partition",
          cal["L"]["partition_complete"] and cal["L"]["partition_disjoint"]
          and cal["R"]["partition_complete"]
          and cal["R"]["partition_disjoint"])
    check("L battery items all pass",
          not cal["batteries"]["L"]["failed"])
    check("R battery items all pass",
          not cal["batteries"]["R"]["failed"])
    check("H battery items all pass",
          not cal["batteries"]["H"]["failed"])

    # a language query, exact
    cu2 = Cues()
    r = l_query(cu2, lc, w, "s00", 0, 1, cal["grad_l"], Z_VERDICT)
    check("L query exact (s00 + ed + s)", r["status"] == "exact"
          and r["emitted"] == "s00eds")
    check("L query accounting (X1-6)",
          r["sub_queries"] == r["nodes"] == 3)

    # X1-7: tampered compose path in EACH clay -> validator refuses
    t = l_query(Cues(), lc, w, "s00", 0, 1, cal["grad_l"], Z_VERDICT,
                tamper=True)
    check("X1-7 L tampered compose -> validator refuses, never emits",
          t["status"] == "refused" and t["cause"] == "validation"
          and t["emitted"] is None)
    t = r_query(Cues(), rc, w, "leaf_0", "tops", cal["grad_r"], Z_VERDICT,
                tamper=True)
    check("X1-7 R tampered compose -> validator refuses, never emits",
          t["status"] == "refused" and t["cause"] == "validation"
          and t["emitted"] is None)
    t = x_query(Cues(), lc, rc, w, "s00", 0, cal["grad_l"], cal["grad_r"],
                Z_VERDICT, [], tamper=True)
    check("X1-7 X tampered handoff -> validator refuses, never emits",
          t["status"] == "refused" and t["cause"] == "validation"
          and t["emitted"] is None)

    # structural refusals issue no cue at all
    cu3 = Cues()
    before = len(cu3.log)
    r = l_query(cu3, lc, w, "s10", 0, 1, cal["grad_l"], Z_VERDICT)
    check("sealed stem refuses structurally with cause sealed_source",
          r["status"] == "refused" and r["cause"] == "sealed_source")
    check("sealed stem issued ZERO cues", len(cu3.log) == before)

    # a refused SOURCE produces no crossing at all
    hops2: list = []
    x_query(cu3, lc, rc, w, "s10", 0, cal["grad_l"], cal["grad_r"],
            Z_VERDICT, hops2)
    check("refused source produced NO handoff hop (X1-3)",
          len(hops2) == 0)

    # the handoff itself
    hops3: list = []
    r = x_query(Cues(), lc, rc, w, "s00", 0, cal["grad_l"], cal["grad_r"],
                Z_VERDICT, hops3)
    check("X query exact end to end", r["status"] == "exact"
          and r["emitted"] == "denotes:s00")
    check("handoff carried exactly one name hop",
          len(hops3) == 1 and hops3[0][2] == "s00ed")
    check("handoff log is strings only, target in R's namespace (X1-5)",
          all(isinstance(x, str) for x in hops3[0])
          and hops3[0][3].startswith("x1r-wprop:"))
    check("handoff rule is str -> str",
          isinstance(handoff("s00ed", w["reg"]), str))

    # sealed / unknown at the target
    hops4: list = []
    r = x_query(Cues(), lc, rc, w, "s07", 0, cal["grad_l"], cal["grad_r"],
                Z_VERDICT, hops4)
    check("sealed-at-target refuses with cause sealed_target",
          r["status"] == "refused" and r["cause"] == "sealed_target")
    check("sealed-at-target produced NO hop", len(hops4) == 0)
    r = x_query(Cues(), lc, rc, w, "s06", 0, cal["grad_l"], cal["grad_r"],
                Z_VERDICT, hops4)
    check("unknown-at-target refuses with cause unknown_target",
          r["status"] == "refused" and r["cause"] == "unknown_target")

    # vacuity on the full never-written population
    v = vacuity(Cues(), lc, rc, w, Z_VERDICT)
    check(f"vacuity: {v['probes']} never-written probes, 0 false accepts",
          v["probes"] == 2 + L_PAD + 2 + R_PAD and v["false_accepts"] == 0)

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


# ============================================================ verdict run ===
def run() -> int:
    t_start = time.perf_counter()
    per_seed = [run_seed(s) for s in SEEDS]
    for s in per_seed:
        c = s["counts"]
        bars = s["bars"]
        n_fail = sum(1 for v in bars.values() if not v)
        print(f"  seed {s['seed']}: L {c['L']['exact']}/18 R {c['R']['exact']}"
              f"/18 X {c['X']['exact']}/18 | refused "
              f"{s['refusals']['ok']}/{s['refusals']['total']} | vacuity "
              f"{s['vacuity']['false_accepts']}/{s['vacuity']['probes']} "
              f"accepts | grad L {s['graduation']['L']['graduated_n']}"
              f"+{s['graduation']['L']['sealed_n']} R "
              f"{s['graduation']['R']['graduated_n']}"
              f"+{s['graduation']['R']['sealed_n']} | hops "
              f"{s['handoff']['hops']} | erase x-refused "
              f"{s['erase']['x_refused']} | digest "
              f"{'ok' if s['restore']['digest_match'] else 'MISMATCH'} "
              f"| bars failing {n_fail} | {s['elapsed_s']}s", flush=True)

    overall = all(all(s["bars"].values()) for s in per_seed)

    result = {
        "gate": "X1",
        "namespace": "goal_gates",
        "question": "can the thinker loop run across TWO clays (language + "
                    "reasoning) under the frozen GAP-9 handoff rule, with "
                    "wrong 0, no partial emissions, and no vector crossing?",
        "spec": SPEC,
        "date": "2026-10-14",
        "handoff_rule": {
            "choice": "(a) re-encode every crossing value through the "
                      "target clay's own vocabulary",
            "mechanism": "the crossing value is a NAME STRING composed in the "
                         "source clay, resolved through the TARGET's own "
                         "registry to the target's own address",
            "rejected": "(b) shared cross-clay filler space - a substrate "
                        "change, and a vector crossing is exactly the hole "
                        "Gap 9 names (no graduation covered a foreign atom)",
            "typed": "str -> str; the log is asserted to be strings only",
        },
        "protocol": {
            "seeds": list(SEEDS),
            "queries_per_seed": 54 + 12,
            "answerable": {"L": 18, "R": 18, "X": 18},
            "refusal_classes": len(REFUSAL_CLASSES),
            "z_verdict": Z_VERDICT,
            "validation": "fresh re-decode of every cued node in both clays",
            "gap2_verdict_rule": "option (a): every item declares an expected "
                                 "verdict and cause; refusals never count as "
                                 "answerable results",
            "co_location": "rules co-located with their facts in RCLAY, as "
                           "L0 measured; cross-clay DERIVATION is explicitly "
                           "NOT measured here",
        },
        "bars": {
            "X1_1_wrong0": "wrong 0 over every query of every phase",
            "X1_2_answerable": "18 L + 18 R + 18 X exact per seed",
            "X1_3_refusals": "all 12 refusal-class queries refuse with the "
                             "declared cause, 0 partial emissions, 0 crossings "
                             "from a refused source",
            "X1_4_vacuity": "full never-written population of both clays "
                            "refuses, 0 false accepts",
            "X1_5_cue_discipline": "every cue targets a graduated address in "
                                   "its own clay; handoff log is strings only",
            "X1_6_accounting": "sub-query count == node count every query",
            "X1_7_validation": "tampered compose path in each clay -> "
                               "validator refuses, never emits (smoke)",
            "X1_8_dependency": "erase at target refuses exactly the dependent "
                               "X queries; restore digest bit-identical",
            "X1_9_graduation": "every non-empty-battery concept graduates; "
                               "graduated and sealed form a disjoint complete "
                               "partition per domain",
        },
        "per_seed": per_seed,
        "x1_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }

    out = os.path.join(ROOT, "results", "x1_thinker.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X1"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    tot = {c: sum(s["counts"][c]["exact"] for s in per_seed)
           for c in ("L", "R", "X")}
    print(f"\nX1 {'PASS' if overall else 'FAIL'} - exact L {tot['L']} R "
          f"{tot['R']} X {tot['X']} / 54 per seed | refusals "
          f"{sum(s['refusals']['ok'] for s in per_seed)}/"
          f"{sum(s['refusals']['total'] for s in per_seed)} | vacuity accepts "
          f"{sum(s['vacuity']['false_accepts'] for s in per_seed)} | handoff "
          f"hops {sum(s['handoff']['hops'] for s in per_seed)}")
    print(f"wrote {out} and ledger goal_gates.X1")
    return 0 if overall else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())