"""X15 -- THE CODING CLAY: program comprehension (HD_MOE CODE_LADDER port).

Pre-registration: derivation.md section 48 (2026-10-15), frozen BEFORE this
file existed; runner named there, absent at freeze. The port of HD_MOE's
CODE_LADDER C0-C4 (tokens, syntax forms, expressions/blocks, executed
environment, line-exact debugging) -- their GOLD SHAPES re-instantiated through
THIS repo's mechanisms, never importing their engine (standing no-shared-code
law).

X14 is the sibling (text -> shapes -> QA over P0's sentences). X15 reuses that
substrate pattern -- clay-backed entries, signature shapes in a session clay,
validate-by-fresh-re-decode, cue-namespace discipline, digest-checked seam -- but
the world is code: tokens bound to KINDs, statement signatures keyed on the
positional kind/word stream, an env register for executed semantics, an EXECUTED
paren counter (not a memorized classification), and a line-by-line debugger over
an 8-class violation taxonomy stored as clay recipes.

Bars (48.3), per seed, z* = 5.0:
  X15-1  wrong 0 across every rung and arm
  X15-2  no partial emission: every non-exact result is a refusal with a
         DECLARED cause (unknown_token / unknown_kind / no_form_match /
         unbound_name / unknown_bug_class / decode), emitted null
  X15-3  G0/G1 exact: kinds + case law + family read on the full frozen tables;
         bad statements name their violation class or refuse -- never a
         silent-legal verdict
  X15-4  G2: balance exact on every frozen stream (executed counter), arity and
         block-attach exact on their tables
  X15-5  G3: literal write/read and copy chains exact; use-before-declare
         refuses 100%; last-wins exact
  X15-6  G4: detect 100%, classify 100% on taught classes, LOCATE line-exact
         >= 90%, clean programs never flagged (0 false positives)
  X15-7  the seam: erase one frozen keyword-table entry -> exactly its dependent
         items refuse, every other item exact; restore -> exact again, digest
         bit-identical (T4)
  X15-8  vacuity 0 false accepts on every probe class; reads > 0; min z vs 5.0;
         cue-namespace violations 0; ms/query published
  X15-9  the KIND-BINDING mutation flips: with the kind filler bypassed (token
         entries written word-form only), the same-word/different-kind probe AND
         the `x = 5` vs `x == 5` separation MUST collapse (wrong or
         silent-legal >= 1) -- kind is load-bearing; with kind on, exact.

DISCLOSURE (48.2's mutation, restated for the record): the kind-off collapse is
the FLIP EVIDENCE 48.2 requires -- counted in the probe's own sandbox and never in
X15-1's verdict tally (X12/X14 published-probe precedent). On a closed, taught
micro-syntax the string-side control arm is expected to score like the clay arm;
that is why control is published per class rather than barred -- the clay arm's
bars are the pipeline's exact-or-refuse discipline, the seam, and the mutation.

WHAT IS IMPORTED (48.1, not reinvented)
  the substrate pattern, verbatim in mechanism: ENTRY-style clay entries whose
  fillers carry the payload under named roles (P0's dictionary write/read), the
  compose-into-a-session-clay path (C3's transient home), validate-by-fresh-
  re-decode (X0/X-driver), every non-exact result a declared-cause refusal with
  emitted null, cue-addressing to named clay addresses (Gap-9 style: only a
  NAME crosses a boundary -- there is no cross-clay handoff here).
  X1 supplies the atom memo (A), roles() and build_codebook's contiguous
  (D, n) scoring basis (handoff law 6).

WHAT IS NEW (48.1's two additions)
  1. a FROZEN micro-tokenizer (string-side, no clay access): whitespace split,
     <= 6 tokens, string literals contain no spaces, empty strings excluded --
     their own scope note adopted verbatim. It SEGMENTS only; every kind used
     by the judgment is READ BACK FROM THE CLAY (48.2's mutation would not
     flip otherwise -- the clay's kind binding must be load-bearing).
  2. the violation taxonomy as clay recipes: 6 line classes (BAD_MISSING_OPERAND,
     BAD_DOUBLE_OP, BAD_KEYWORD_FIRST, BAD_UNCLOSED_STRING, BAD_LVALUE,
     BAD_TRAILING_OP) + 2 block classes (BAD_INDENT, BAD_ORPHAN_INDENT) stored as
     entries; debugging = line-by-line judgment (composition of C1's classes).

FAMILY READ (their CL-2d, adopted): legal forms match by LAW, not by exemplar
row -- structural slots carry the exact word form, open slots accept any open
kind (ID/NUM/STR). BAD_LVALUE is therefore a LAW on each family's lvalue slot
(their amendment supersedes the exemplar rows; their measured novel case
`if "a" == "b" :` must fire it), while the structural classes (MISSING_OPERAND,
TRAILING_OP, DOUBLE_OP, KEYWORD_FIRST) and UNCLOSED_STRING stay exact-pattern,
length-scoped (their CL-2b: truncations are never compared to longer forms).

Run:
  .venv/Scripts/python.exe experiments/x15_coding_clay.py --smoke
  .venv/Scripts/python.exe experiments/x15_coding_clay.py
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import torch  # noqa: E402

import clay as clay_mod  # noqa: E402
from clay import Clay, atom  # noqa: E402

import x1_thinker as X1  # noqa: E402

A = X1.A
roles = X1.roles

# ----------------------------------------------------------------- frozen
SEEDS = (1, 2, 3)
Z_PRIMARY = 5.0
Z_DIAG = (6.5, 4.5)
VACUITY_N = 6
DECLARED_CAUSES = ("unknown_token", "unknown_kind", "no_form_match",
                   "unbound_name", "unknown_bug_class", "decode")
MAX_TOKENS = 6          # 48.4: statements are <= 6 tokens
PAD_POS = 6             # signature shape length

# 48.2 keyword table (their CL-2f: "pass" joins the taught list).
KEYWORDS = ("if", "else", "while", "for", "return", "def", "True", "False",
            "pass")
KINDS = ("KW", "ID", "NUM", "STR", "OP", "PUNC")
OPEN_KINDS = ("ID", "NUM", "STR")
OPS = ("=", "==", "+", "-")
PUNCS = (":", "(", ")", ",")
IDS = ("x", "y", "z", "count", "foo", "total", "n", "i", "If")  # If = CL-3 case law
NUMS = tuple(str(d) for d in range(10))
STRS = ('"a"', '"b"', '"ab"')

# --------------------------------------------------------- signature alphabet
def _w(word: str) -> str:
    return f"W:{word}"


OPEN = "K:OPEN"


def _k(kind: str) -> str:
    return f"K:{kind}"


# Legal form families (their C1 names). Each slot is either the exact structural
# word form or the OPEN-kind vector -- CL-2 / CL-2a re-grounded in the clay.
LEGAL_FAMILIES = [
    ("ASSIGN", 3, (OPEN, _w("="), OPEN)),
    ("RETURN", 2, (_w("return"), OPEN)),
    ("IF_HEAD", 5, (_w("if"), OPEN, _w("=="), OPEN, _w(":"))),
    ("WHILE_HEAD", 5, (_w("while"), OPEN, _w("=="), OPEN, _w(":"))),
    ("CALL", 3, (OPEN, _w("("), _w(")"))),
    ("PASS", 1, (_w("pass"),)),
]

# The family's lvalue slot (their CL-2d: a literal there is BAD_LVALUE, by LAW,
# for any novel open-kind combination).
LVALUE_SLOT = {"ASSIGN": 0, "IF_HEAD": 1, "WHILE_HEAD": 1}
LVALUE_BAN = ("NUM", "STR")   # ID is the only lvalue kind

# Exact-pattern structural violation classes, LENGTH-SCOPED (their CL-2b).
VIOLATION_CLASSES = [
    ("BAD_MISSING_OPERAND", 2, (OPEN, _w("="))),
    ("BAD_TRAILING_OP", 2, (OPEN, _w("+"))),
    ("BAD_KEYWORD_FIRST", 2, (_w("return"), _w("="))),
    ("BAD_DOUBLE_OP", 3, (OPEN, _w("="), _w("="))),
]
BLOCK_CLASSES = ("BAD_INDENT", "BAD_ORPHAN_INDENT")
HEAD_FORMS = ("IF_HEAD", "WHILE_HEAD")

# the two LAWs (their CL-2d supersedes their exemplar rows) and the block pair
LAW_CLASSES = ("BAD_LVALUE", "BAD_UNCLOSED_STRING")
TAUGHT_CLASSES = tuple([c for c, _l, _p in VIOLATION_CLASSES] +
                       list(LAW_CLASSES) + list(BLOCK_CLASSES))

# Every taught structural word form needs a codebook row: a statement's
# signature carries the exact word form of each structural token, and any
# taught keyword/op/punc can appear in a probe (junk included).
SIG_WORDS = sorted(set(OPS) | set(PUNCS) | set(KEYWORDS))


# ------------------------------------------------------------ tokenizer
class Tokenizer:
    """48.1 addition 1: FROZEN rules, string-side only, no clay access.

    SEGMENTATION ONLY. The case law (CL-3) is exact word-form identity: `If` is
    an ID because the keyword table is checked case-sensitively -- but the kind
    the JUDGMENT uses is read back from the clay, never taken from here.
    """

    def __init__(self):
        self.keywords = set(KEYWORDS)
        self.ops = set(OPS)
        self.puncs = set(PUNCS)

    def kind_of(self, tok: str):
        """(kind, detail) -- the tokenizer's CLAIM; the judge verifies it in clay."""
        if tok in self.keywords:
            return "KW", tok
        if tok in self.ops:
            return "OP", tok
        if tok in self.puncs:
            return "PUNC", tok
        if tok.isdigit():
            return "NUM", tok
        if len(tok) >= 2 and tok[0] == '"' and tok[-1] == '"':
            return "STR", tok
        if tok and (tok[0].isalpha() or tok[0] == "_") and \
                all(c.isalnum() or c == "_" for c in tok):
            return "ID", tok
        return "UNKNOWN", tok

    def tokenize(self, line: str):
        """[token] -- whitespace split; an odd quote count is NOT a segmentation
        failure here, it is the BAD_UNCLOSED_STRING law's trigger."""
        return line.split()

    def unclosed_string(self, toks) -> bool:
        return any(t.count('"') % 2 == 1 for t in toks)


def main_addr(name: str) -> str:
    return f"x15-entry:{name}"


def sig_addr(name: str) -> str:
    return f"x15-sig:{name}"


def env_addr(name: str) -> str:
    return f"x15-env:{name}"


# ------------------------------------------------------- clay vocabulary
def build_words():
    """(words, rows, cb_T, index) -- every symbol any probe can read.

    Spellings carry the CL-1 word form, kind:KIND carries the kind vector, and
    W:<word> / K:OPEN are the signature alphabet (CL-2 / CL-2a re-grounded).
    Padded above 64 entries (handoff law: z needs something to standardize on).
    """
    words = list(dict.fromkeys(
        list(KEYWORDS) + list(OPS) + list(PUNCS) + list(IDS) + list(NUMS) +
        list(STRS) +
        [f"kind:{k}" for k in KINDS] + ["kind:OPEN"] +
        [_w(s) for s in SIG_WORDS] + [OPEN] +
        [_k(k) for k in KINDS] +
        [f"pad:{i}" for i in range(16)]))
    index = {w: i for i, w in enumerate(words)}
    rows = torch.stack([A(f"x15:{w}") for w in words]).to(torch.float32)
    return words, rows, rows.T.contiguous(), index


def _words_of(index):
    words = [None] * len(index)
    for w, i in index.items():
        words[i] = w
    return words


_CUE_LOG: list = []


def _log_cue(addr: str) -> None:
    _CUE_LOG.append(addr)


def cue_discipline() -> dict:
    """X15-8: only x15-entry: / x15-sig: / x15-env: may ever be cued."""
    allowed = ("x15-entry:", "x15-sig:", "x15-env:")
    bad = sum(1 for a in _CUE_LOG if not a.startswith(allowed))
    return {"cues": len(_CUE_LOG), "namespace_violations": bad}


# ------------------------------------------------------------ write world
def _kind_key(spelling: str, kind: str) -> str:
    return f"{spelling}|{kind}"


TOKEN_PAIRS = (list(KEYWORDS) + ["If"] + list(OPS) + list(PUNCS) + list(IDS) +
               list(NUMS) + list(STRS))


def token_pairs():
    """The full taught token table as (spelling, kind), incl. the same-word /
    different-kind twin (`for` as KW and as ID -- CL-1's coexistence case)."""
    pairs = []
    for w in KEYWORDS:
        pairs.append((w, "KW"))
    for w in IDS:
        pairs.append((w, "ID"))
    for w in OPS:
        pairs.append((w, "OP"))
    for w in PUNCS:
        pairs.append((w, "PUNC"))
    for w in NUMS:
        pairs.append((w, "NUM"))
    for w in STRS:
        pairs.append((w, "STR"))
    pairs.append(("for", "ID"))     # the twin; the KW row is already above
    return pairs


def write_tokens_clay(c: Clay, words, rows, index, kind_off: bool = False) -> int:
    """One clay entry per (spelling, kind). Fillers are (word-form, kind-vector)
    under roles (x15:tok, x15:kind) -- CL-1's token form. `kind_off` is the
    GATE-RUNNING MUTATION: the kind filler becomes the word filler, so the
    load-bearing kind dimension is gone."""
    roles_tv = roles("x15:tok", "x15:kind")
    n = 0
    for spelling, kind in token_pairs():
        wf = rows[index[spelling]]
        kf = wf if kind_off else rows[index[f"kind:{kind}"]]
        c.write(atom(main_addr(_kind_key(spelling, kind))), roles_tv,
                torch.stack([wf, kf]))
        n += 1
    return n


def write_signatures(c: Clay, words, rows, index) -> int:
    """Every legal-form family and every violation class stored as a POSITIONAL
    recipe entry (their C1 prototypes). Trailing positions are zero; a decode
    uses exactly the class's own length, so CL-2b's length scoping is structural."""
    pad = PAD_POS
    zero = torch.zeros_like(rows[index[OPEN]])
    n = 0
    table = ([(f"form:{name}", ln, slots) for name, ln, slots in LEGAL_FAMILIES]
             + [(f"viol:{cname}", ln, pat)
                for cname, ln, pat in VIOLATION_CLASSES]
             + [(f"viol:{cname}", pad, None) for cname in BLOCK_CLASSES])
    for addr_name, ln, slots in table:
        rvec = roles(*[f"x15:pos{i}" for i in range(pad)])
        fillers = []
        for i in range(pad):
            if slots is not None and i < ln:
                fillers.append(rows[index[slots[i]]])
            else:
                fillers.append(zero)
        c.write(atom(sig_addr(addr_name)), rvec, torch.stack(fillers))
        n += 1
    return n


def read_token(c: Clay, spelling: str, kind: str, words, cb_T, z):
    """CL-1 read: (declared_kind|None, word_read|None, min_z, reads).

    The entry is cued by its own name; the KIND it answers with is the clay's,
    never the tokenizer's claim."""
    _log_cue(main_addr(_kind_key(spelling, kind)))
    r = c.decode(atom(main_addr(_kind_key(spelling, kind))),
                 roles("x15:tok", "x15:kind"), cb_T, z_thr=z, transposed=True)
    # min_z is measured over the roles that ANSWERED: a declined role is the
    # substrate refusing, not a thin read, and its noise z would drag the
    # published minimum below the bar it is meant to be compared against.
    zs = [zz for b, _s, zz in r if b is not None]
    mz = min(zs) if zs else float("inf")
    if not r or r[0][0] is None:
        return None, None, mz, len(r)
    return words[int(r[1][0])], words[int(r[0][0])], mz, len(r)


# ------------------------------------------------- session clay composition
def _pos_roles(ln: int):
    return roles(*[f"x15:pos{i}" for i in range(ln)])


def compose_and_verify(sc: Clay, addr: str, sig, words, rows, index, cb_T, z):
    """COMPOSE the statement's signature into the session clay, read it back
    fresh, verify the readout equals what was written, then return the session
    clay to its digest (C3's transient home -- no line's shape may outlive its
    own judgment). Returns (decoded|None, min_z, reads)."""
    ln = len(sig)
    rvec = _pos_roles(ln)
    fillers = torch.stack([rows[index[s]] for s in sig])
    _log_cue(addr)
    base = sc.digest()
    sc.write(atom(addr), rvec, fillers)
    rep = sc.decode(atom(addr), rvec, cb_T, z_thr=z, transposed=True)
    dec, mz = [], float("inf")
    ok = True
    for best, _score, zz in rep:
        if best is None:
            ok = False
            break
        mz = min(mz, zz)
        dec.append(words[int(best)])
    sc.erase(atom(addr), rvec, fillers)
    restored = sc.digest() == base
    if not ok or tuple(dec) != tuple(sig) or not restored:
        return None, mz, len(rep)
    return tuple(dec), mz, len(rep)


# ------------------------------------------------------------ comprehension
def judge_line(mc: Clay, sc: Clay, addr: str, line: str, tok: Tokenizer, words,
               rows, index, cb_T, z, prev=None, indent=None):
    """Judge ONE line. Returns dict(status, cause, reads, min_z, emitted, kinds).

    `mc` holds the token entries (every kind the judgment uses is READ from it);
    `sc` is the session clay the signature is composed into and erased from.
    prev: None (no context) or dict(head=bool, indent=int) of the previous line
    -- the block classes are judged from the clay-read verdict of the line above.
    `indent` is supplied by the program path (which carries indentation as
    structure); a bare statement derives it from its own leading whitespace.
    """
    out = {"status": "refused", "cause": "", "reads": 0, "min_z": None,
           "emitted": None, "kinds": []}
    toks = tok.tokenize(line)
    if not toks:
        out["status"] = "clean"
        return out
    if len(toks) > MAX_TOKENS:                 # 48.4 scope note
        out["cause"] = "no_form_match"
        return out

    # -- block classes (their C2 block law), judged before the line itself
    indent = (len(line) - len(line.lstrip())) if indent is None else indent
    prev_indent = prev["indent"] if prev else 0
    if prev is not None:
        if prev["head"]:
            if indent <= prev_indent:
                out["status"] = "viol:BAD_INDENT"
                out["emitted"] = out["status"]
                return out
        elif indent > prev_indent or indent > 1:
            out["status"] = "viol:BAD_ORPHAN_INDENT"
            out["emitted"] = out["status"]
            return out

    # -- CL-1 reads: every kind comes from the clay, zero cues when the
    #    tokenizer cannot even name a kind for the token (X1's sealed law)
    kinds, reads, mzs = [], 0, []
    unclosed = False
    for t in toks:
        if tok.unclosed_string([t]):
            # the BAD_UNCLOSED_STRING law's trigger: the line's string literal
            # never closes. The token is not a taught word, so it is not read;
            # the law fires on the token stream itself after the other reads.
            unclosed = True
            continue
        claim, _detail = tok.kind_of(t)
        if claim == "UNKNOWN":
            out["cause"] = "unknown_token"
            out["reads"] = reads
            out["min_z"] = min(mzs) if mzs else None
            return out
        dk, dw, mz, r = read_token(mc, t, claim, words, cb_T, z)
        reads += r
        if mz != float("inf"):
            mzs.append(mz)
        if dk is None:
            out["cause"] = "unknown_token"
            out["reads"] = reads
            out["min_z"] = min(mzs) if mzs else None
            return out
        if dw != t:
            out["cause"] = "decode"
            out["reads"] = reads
            out["min_z"] = min(mzs) if mzs else None
            return out
        kind = dk.split(":")[-1]
        if kind not in KINDS:
            out["cause"] = "unknown_kind"
            out["reads"] = reads
            out["min_z"] = min(mzs) if mzs else None
            return out
        kinds.append(kind)
    out["kinds"] = kinds
    out["reads"] = reads
    out["min_z"] = min(mzs) if mzs else None

    # -- the string-literal law, ahead of any family match (their C1 class)
    if unclosed:
        out["status"] = "viol:BAD_UNCLOSED_STRING"
        out["emitted"] = out["status"]
        return out

    sig = tuple(OPEN if k in OPEN_KINDS else _w(t)
                for k, t in zip(kinds, toks))

    # -- CL-2 exact-or-refuse: compose, re-decode, verify
    dec, mz, r = compose_and_verify(sc, addr, sig, words, rows, index, cb_T, z)
    out["reads"] += r
    if mz != float("inf"):
        out["min_z"] = mz if out["min_z"] is None else min(out["min_z"], mz)
    if dec is None:
        out["cause"] = "decode"
        return out

    # -- the family read (their CL-2d: structural exact, open any open kind)
    for name, fln, slots in LEGAL_FAMILIES:
        if fln != len(sig) or tuple(slots) != dec:
            continue
        slot = LVALUE_SLOT.get(name)
        if slot is not None and kinds[slot] in LVALUE_BAN:
            out["status"] = f"viol:BAD_LVALUE"
            out["emitted"] = out["status"]
            return out
        out["status"] = f"form:{name}"
        out["emitted"] = out["status"]
        return out

    # -- exact-pattern violation classes, length-scoped (their CL-2b)
    for cname, cln, pat in VIOLATION_CLASSES:
        if cln == len(sig) and tuple(pat) == dec:
            out["status"] = f"viol:{cname}"
            out["emitted"] = out["status"]
            return out

    out["cause"] = "no_form_match"
    return out


def judge_program(mc: Clay, sc: Clay, pid: str, lines, tok: Tokenizer, words,
                  rows, index, cb_T, z):
    """Their C4: a program is judged line by line. `lines` is [(indent, text)];
    returns the per-line verdict list (the transient program shapes are erased
    as they are judged, so the session clay never accumulates)."""
    verdicts = []
    prev = None
    for i, (ind, text) in enumerate(lines):
        addr = sig_addr(f"prog:{pid}:line:{i}")
        v = judge_line(mc, sc, addr, text.strip(), tok, words, rows, index,
                       cb_T, z, prev, indent=ind)
        verdicts.append(v)
        if v["status"].startswith("form:"):
            prev = {"head": v["status"][5:] in HEAD_FORMS, "indent": ind}
        else:
            prev = None
    return verdicts


def verdict_of(lines):
    """(status, class, line_index) for a judged program -- the C4 verdict.

    A refusal ANYWHERE in the program dominates: their honesty law says an
    unreadable line is an UNKNOWN failure mode, so naming a bug class for the
    rest of the program would be a verdict the clay did not earn."""
    for v in lines:
        if v["status"] == "refused":
            return "refused", v["cause"], None
    for i, v in enumerate(lines):
        if v["status"].startswith("viol:"):
            return "bug", v["status"][5:], i
    return "clean", None, None


# ------------------------------------------------------------ env register
def env_write(c: Clay, name: str, val: int, words, rows, index, cb_T, z):
    """CL-4 assignment write: env[name] = the literal (single-digit 0..9).
    LAST-WRITE-WINS is an exact subtraction of the slot's CURRENT contents, and
    the current contents are read at the verdict z so an unwritten slot declines
    (never erases noise)."""
    addr = env_addr(name)
    _log_cue(addr)
    prior, _mz, reads = env_read(c, name, words, cb_T, z)
    if prior is not None:
        c.erase(atom(addr), roles("x15:val"), torch.stack([rows[index[prior]]]))
    c.write(atom(addr), roles("x15:val"), torch.stack([rows[index[str(val)]]]))
    return reads + 1


def env_read(c: Clay, name: str, words, cb_T, z):
    """CL-4 read: a name with no slot REFUSES structurally -- use-before-declare
    is a verdict, never a guess."""
    addr = env_addr(name)
    _log_cue(addr)
    r = c.decode(atom(addr), roles("x15:val"), cb_T, z_thr=z, transposed=True)
    zs = [zz for b, _s, zz in r if b is not None]
    mz = min(zs) if zs else float("inf")
    if not r or r[0][0] is None:
        return None, mz, len(r)
    return words[int(r[0][0])], mz, len(r)


def _num_val(word):
    if word is None:
        return None
    return int(word) if word.isdigit() else None


def env_clear(mc: Clay, names, words, rows, index, cb_T, z):
    """Return the register to empty by exact subtraction (CL-4's register is
    transient state, like X2's driver-side variables). Each trace is therefore
    independent, which is what makes use-before-declare MEAN use-before-declare
    -- and it keeps the main clay's digest honest across the whole rung."""
    for name in names:
        got, _mz, _r = env_read(mc, name, words, cb_T, z)
        if got is not None:
            mc.erase(atom(env_addr(name)), roles("x15:val"),
                     torch.stack([rows[index[got]]]))


def execute_trace(mc: Clay, pid: str, stmts, tok: Tokenizer, words, rows, index,
                  cb_T, z):
    """Their CL-4 executed semantics: ASSIGN/COPY is ONE syntactic family, and
    the RHS KIND is the semantic fact -- a literal writes, an identifier
    EXECUTES read-then-write. Returns (values|None, cause, reads, min_z).

    `values` is read back FROM THE CLAY after every step, so the trace's answer
    is the register's, not a driver's shadow copy.
    """
    env: dict = {}
    reads = 0
    mzs = []
    for line in stmts:
        toks = tok.tokenize(line)
        kinds = []
        for t in toks:
            claim, _d = tok.kind_of(t)
            dk, _dw, mz, r = read_token(mc, t, claim, words, cb_T, z)
            reads += r
            if mz != float("inf"):
                mzs.append(mz)
            if dk is None:
                return (None, "unknown_token", reads,
                        (min(mzs) if mzs else None), sorted(env))
            k = dk.split(":")[-1]
            if k not in KINDS:
                return (None, "unknown_kind", reads,
                        (min(mzs) if mzs else None), sorted(env))
            kinds.append(k)
        sig = tuple(OPEN if k in OPEN_KINDS else _w(t)
                    for k, t in zip(kinds, toks))
        matched = None
        for name, fln, slots in LEGAL_FAMILIES:
            if fln == len(sig) and tuple(slots) == sig:
                matched = name
                break
        # CL-2e: ASSIGN/COPY are ONE syntactic family; only that family carries
        # env semantics. Anything else in a trace is out of the env rung's scope
        # (48.4 -- no scoping/type errors here).
        if matched != "ASSIGN" or kinds[0] != "ID":
            return (None, "no_form_match", reads, (min(mzs) if mzs else None),
                    sorted(env))
        subject, rhs, rk = toks[0], toks[2], kinds[2]
        if rk == "NUM":
            val = int(rhs)
        elif rk == "ID":
            got, mz, r = env_read(mc, rhs, words, cb_T, z)
            reads += r
            if mz != float("inf"):
                mzs.append(mz)
            if got is None:
                return (None, "unbound_name", reads, (min(mzs) if mzs else None),
                        sorted(env))
            val = _num_val(got)
            if val is None:
                return (None, "decode", reads, (min(mzs) if mzs else None),
                        sorted(env))
        else:
            return (None, "no_form_match", reads, (min(mzs) if mzs else None),
                    sorted(env))
        reads += env_write(mc, subject, val, words, rows, index, cb_T, z)
        env[subject] = val
    # read every name back OUT of the clay -- the register is the answer
    out = {}
    for name in sorted(env):
        got, mz, r = env_read(mc, name, words, cb_T, z)
        reads += r
        if mz != float("inf"):
            mzs.append(mz)
        if got is None:
            return (None, "unbound_name", reads, (min(mzs) if mzs else None),
                    sorted(env))
        out[name] = _num_val(got)
    return out, None, reads, (min(mzs) if mzs else None), sorted(env)


# ------------------------------------------------- executed paren counter
def paren_balance(toks, tok: Tokenizer):
    """CL-5 EXECUTED counter over the token stream: `(` raises, `)` lowers. A
    stream is balanced iff the counter never dips negative and ends at zero.
    Step-by-step rule application, never a memorized classification.
    Returns (balanced, min_count, final)."""
    cnt = 0
    mn = 0
    for t in toks:
        k, _ = tok.kind_of(t)
        if k == "PUNC" and t == "(":
            cnt += 1
        elif k == "PUNC" and t == ")":
            cnt -= 1
            mn = min(mn, cnt)
    return (mn >= 0 and cnt == 0), mn, cnt


def arity_ok(toks, tok: Tokenizer):
    """A binary OP needs an operand on both sides in the kind stream (their C2
    arity law). Returns (ok, reason)."""
    kinds = [tok.kind_of(t)[0] for t in toks]
    operand = set(OPEN_KINDS) | {"KW"}
    for i, t in enumerate(toks):
        if tok.kind_of(t)[0] == "OP":
            left = i > 0 and kinds[i - 1] in operand
            right = i < len(toks) - 1 and kinds[i + 1] in operand
            if not (left and right):
                return False, f"binary op {t!r} missing operand"
    return True, ""


# ============================================================== populations
def balance_streams(seed: int, n: int = 120):
    """>=100 frozen nested/malformed streams, labelled BY CONSTRUCTION (never by
    the implementation's own verdict): well-nested is balanced by construction;
    a dropped close leaves a surplus; a surplus close dips the counter."""
    rng = np.random.default_rng(clay_mod._seed_of(f"x15|{seed}|balance"))
    out = []
    for i in range(n):
        depth = int(rng.integers(0, 5))
        mode = int(rng.integers(0, 3))
        core = ["x", "5", "+"] if i % 3 else ["y"]
        if mode == 0:
            stream = ["("] * depth + core + [")"] * depth
            expect = True
        elif mode == 1:
            stream = ["("] * (depth + 1) + core + [")"] * depth
            expect = False
        else:
            extra = int(rng.integers(1, 3))
            stream = ["("] * depth + core + [")"] * (depth + extra)
            expect = False
        out.append({"id": i, "stream": stream, "expect": expect})
    return out


def arity_table(seed: int):
    """The arity law on its frozen table (expected verdict by construction)."""
    rng = np.random.default_rng(clay_mod._seed_of(f"x15|{seed}|arity"))
    ids = list(IDS[:-1])
    out = []
    for _ in range(6):
        a = (ids[int(rng.integers(0, len(ids)))] if rng.random() < 0.5
             else NUMS[int(rng.integers(0, 10))])
        b = (ids[int(rng.integers(0, len(ids)))] if rng.random() < 0.5
             else NUMS[int(rng.integers(0, 10))])
        out.append({"stream": [a, "=", b], "expect": True})
        out.append({"stream": [a, "+", b], "expect": True})
    out += [
        {"stream": ["x", "+"], "expect": False},
        {"stream": ["+", "x"], "expect": False},
        {"stream": ["x", "=", "+", "y"], "expect": False},
        {"stream": ["x", "+", "+", "y"], "expect": False},
        {"stream": ["x", "="], "expect": False},
        {"stream": ["=", "x"], "expect": False},
    ]
    return out


def legal_population(seed: int):
    """Every legal family, instantiated with NOVEL open-kind combinations (the
    family read is by law -- there is no exemplar row to memorise)."""
    rng = np.random.default_rng(clay_mod._seed_of(f"x15|{seed}|legal"))
    pool = list(IDS[:-1]) + list(NUMS) + list(STRS)
    ids = list(IDS[:-1])
    out = []
    for _ in range(8):
        subj = ids[int(rng.integers(0, len(ids)))]
        rhs = pool[int(rng.integers(0, len(pool)))]
        out.append(("ASSIGN", f"{subj} = {rhs}"))
    for _ in range(6):
        out.append(("RETURN", f"return {pool[int(rng.integers(0, len(pool)))]}"))
    for head in ("if", "while"):
        for _ in range(6):
            # the head's lvalue slot holds an IDENTIFIER (their CL-2d law: a
            # literal there is BAD_LVALUE); the right operand is any open kind
            a = ids[int(rng.integers(0, len(ids)))]
            b = pool[int(rng.integers(0, len(pool)))]
            out.append((f"{head.upper()}_HEAD", f"{head} {a} == {b} :"))
    for _ in range(6):
        fn = ids[int(rng.integers(0, len(ids)))]
        out.append(("CALL", f"{fn} ( )"))
    for _ in range(4):
        out.append(("PASS", "pass"))
    return out


def violation_population(seed: int):
    """All six LINE classes with novel open-kind combinations. BAD_LVALUE and
    BAD_UNCLOSED_STRING are the two LAWS (their CL-2d); the other four are
    exact-pattern, length-scoped classes (their CL-2b)."""
    rng = np.random.default_rng(clay_mod._seed_of(f"x15|{seed}|viol"))
    ids = list(IDS[:-1])
    lits = list(NUMS) + list(STRS)
    out = []
    for _ in range(6):
        out.append(("BAD_MISSING_OPERAND",
                    f"{ids[int(rng.integers(0, len(ids)))]} ="))
        out.append(("BAD_TRAILING_OP",
                    f"{ids[int(rng.integers(0, len(ids)))]} +"))
        out.append(("BAD_KEYWORD_FIRST", "return ="))
        out.append(("BAD_DOUBLE_OP",
                    f"{ids[int(rng.integers(0, len(ids)))]} = ="))
        lit = lits[int(rng.integers(0, len(lits)))]
        tgt = pool_rhs(rng, ids)
        out.append(("BAD_LVALUE", f"{lit} = {tgt}"))
        tgt2 = pool_rhs(rng, ids)
        out.append(("BAD_UNCLOSED_STRING",
                    f"{ids[int(rng.integers(0, len(ids)))]} = \"{tgt2}"))
    # BAD_LVALUE also on a HEAD's condition slot (their measured novel case)
    for _ in range(4):
        lit = STRS[int(rng.integers(0, len(STRS)))]
        out.append(("BAD_LVALUE",
                    f"if {lit} == {pool_rhs(rng, ids)} :"))
    return out


def pool_rhs(rng, ids):
    if rng.random() < 0.5:
        return ids[int(rng.integers(0, len(ids)))]
    return NUMS[int(rng.integers(0, 10))]


def junk_population(seed: int):
    """Junk must refuse (their CL-2: junk patterns never inherit a legal form)
    and an unknown token must refuse at dispatch with ZERO cues."""
    return [
        ("no_form_match", "x y z"),            # [ID ID ID] never inherits ASSIGN
        ("no_form_match", "5 5 5"),
        ("no_form_match", "if x :"),           # head form not taught at len 3
        ("no_form_match", "x = = ="),
        ("no_form_match", "( )"),
        ("no_form_match", "else"),
        ("no_form_match", "x , y"),
        ("unknown_token", "zzq = 5"),          # never-written spelling
        ("unknown_token", "x = zzq"),
        ("unknown_token", "return 9lives"),
        ("no_form_match", "True x"),
        ("no_form_match", "x - - y"),
    ]


def block_attach_table(seed: int):
    """Their C2 block law on its frozen table: (prev, cur_indent) -> expected.
    The head's body must be indented one level; an indented line with no head
    above it is an orphan; an unindented line right after a head is BAD_INDENT."""
    return [
        ("clean", ("if x == y :", "    pass"), 1),
        ("clean", ("while x == 0 :", "    x = 5"), 1),
        ("BAD_INDENT", ("if x == y :", "x = 5"), 0),
        ("BAD_INDENT", ("while x == 0 :", "pass"), 0),
        ("BAD_ORPHAN_INDENT", ("x = 5", "    pass"), 1),
        ("BAD_ORPHAN_INDENT", ("pass", "    x = 5"), 1),
        ("BAD_ORPHAN_INDENT", ("return y", "    foo ( )"), 1),
    ]


def env_traces(seed: int):
    """Their C3: literal write->read, copy chains, use-before-declare (REFUSE),
    reassignment last-wins. Expected values computed by an independent dict
    trace -- never by reading the register the runner just wrote."""
    rng = np.random.default_rng(clay_mod._seed_of(f"x15|{seed}|env"))
    ids = list(IDS[:-1])
    out = []
    for _ in range(5):                      # literal write -> read
        a = ids[int(rng.integers(0, len(ids)))]
        v = NUMS[int(rng.integers(0, 10))]
        out.append({"kind": "literal", "stmts": [f"{a} = {v}"], "expect": {a: int(v)}})
    for _ in range(6):                      # copy chains
        a, b, c = (ids[int(rng.integers(0, len(ids)))] for _ in range(3))
        v = NUMS[int(rng.integers(0, 10))]
        out.append({"kind": "copy",
                    "stmts": [f"{a} = {v}", f"{b} = {a}", f"{c} = {b}"],
                    "expect": {a: int(v), b: int(v), c: int(v)}})
    for _ in range(5):                      # use-before-declare -> REFUSE
        a, b = (ids[int(rng.integers(0, len(ids)))] for _ in range(2))
        out.append({"kind": "unbound", "stmts": [f"{b} = {a}"],
                    "expect": None, "cause": "unbound_name"})
    for _ in range(5):                      # reassignment, last-write-wins
        a = ids[int(rng.integers(0, len(ids)))]
        v1, v2 = (NUMS[int(rng.integers(0, 10))] for _ in range(2))
        out.append({"kind": "last_wins",
                    "stmts": [f"{a} = {v1}", f"{a} = {v2}"],
                    "expect": {a: int(v2)}})
    return out


CLEAN_PROGRAM = [(0, "x = 5"), (0, "y = x"), (0, "foo ( )"), (0, "return y")]
BLOCK_PROGRAM = [(0, "if x == 0 :"), (1, "pass"), (0, "return x")]
WHILE_PROGRAM = [(0, "while n == 0 :"), (1, "z = 1"), (0, "return z")]

LINE_BUG = {
    "BAD_MISSING_OPERAND": "y =",
    "BAD_TRAILING_OP": "y +",
    "BAD_KEYWORD_FIRST": "return =",
    "BAD_DOUBLE_OP": "y = =",
    "BAD_LVALUE": "5 = y",
    "BAD_UNCLOSED_STRING": "y = \"a",
}


def debug_programs(seed: int):
    """Their C4: single-bug programs over the 8 classes plus CLEAN programs.
    The bug line index is frozen at construction, so LOCATE is checkable."""
    rng = np.random.default_rng(clay_mod._seed_of(f"x15|{seed}|debug"))
    skeletons = [CLEAN_PROGRAM, BLOCK_PROGRAM, WHILE_PROGRAM]
    out = []
    for cname, template in LINE_BUG.items():
        for _ in range(4):
            skel = skeletons[int(rng.integers(0, len(skeletons)))]
            lines = list(skel)
            idx = 1 if skel is BLOCK_PROGRAM or skel is WHILE_PROGRAM else 0
            lines[idx] = (1, template)
            out.append({"id": len(out), "lines": lines, "bug": cname,
                        "bug_line": idx})
    for _ in range(6):                      # BAD_INDENT: head body not indented
        skel = [BLOCK_PROGRAM, WHILE_PROGRAM][int(rng.integers(0, 2))]
        lines = list(skel)
        lines[1] = (0, skel[1][1])
        out.append({"id": len(out), "lines": lines, "bug": "BAD_INDENT",
                    "bug_line": 1})
    for _ in range(6):                      # BAD_ORPHAN_INDENT: no head above
        lines = [(0, "x = 5"), (1, "pass")]
        out.append({"id": len(out), "lines": lines,
                    "bug": "BAD_ORPHAN_INDENT", "bug_line": 1})
    for skel in (CLEAN_PROGRAM, BLOCK_PROGRAM, WHILE_PROGRAM):
        out.append({"id": len(out), "lines": list(skel), "bug": None,
                    "bug_line": None})
    return out


# ============================================================== the world
def build_world(seed: int, kind_off: bool = False):
    words, rows, cb_T, index = build_words()
    mc = Clay()
    sc = Clay()
    tok = Tokenizer()
    n_tok = write_tokens_clay(mc, words, rows, index, kind_off=kind_off)
    n_sig = write_signatures(mc, words, rows, index)
    return {"words": words, "rows": rows, "cb_T": cb_T, "index": index,
            "mc": mc, "sc": sc, "tok": tok, "n_tokens": n_tok,
            "n_signatures": n_sig, "seed": seed, "kind_off": kind_off}


def store_selfcheck(w):
    """The store checks itself: every taught signature recipe reads back its own
    pattern at its own length (P0's dictionary self-check, same role here)."""
    words, rows, cb_T, index = w["words"], w["rows"], w["cb_T"], w["index"]
    ok = 0
    total = 0
    for name, ln, slots in LEGAL_FAMILIES:
        dec, _mz, _r = compose_and_verify(w["sc"], sig_addr(f"form:{name}"),
                                         slots, words, rows, index, cb_T,
                                         Z_PRIMARY)
        total += 1
        ok += 1 if dec == tuple(slots) else 0
    for cname, ln, pat in VIOLATION_CLASSES:
        dec, _mz, _r = compose_and_verify(w["sc"], sig_addr(f"viol:{cname}"),
                                         pat, words, rows, index, cb_T,
                                         Z_PRIMARY)
        total += 1
        ok += 1 if dec == tuple(pat) else 0
    return {"checked": total, "exact": ok}


# ================================================================== probes
SEAM_KEYWORD = "if"     # frozen seam target: a keyword present in both G1 and G4


def seam_items(seed: int):
    """The frozen item set the seam is measured on: every G1 statement and
    every G4 program, so the dependent set spans lines AND blocks."""
    items = []
    for i, (_n, text) in enumerate(legal_population(seed)):
        items.append({"id": f"L{i}", "kind": "stmt", "texts": [text]})
    for i, (_c, text) in enumerate(violation_population(seed)):
        items.append({"id": f"V{i}", "kind": "stmt", "texts": [text]})
    for i, (_c, text) in enumerate(junk_population(seed)):
        items.append({"id": f"J{i}", "kind": "stmt", "texts": [text]})
    for p in debug_programs(seed):
        items.append({"id": f"P{p['id']}", "kind": "prog",
                      "lines": p["lines"],
                      "texts": [t for _i, t in p["lines"]]})
    return items


def _seam_status(mc, sc, it, tok, words, rows, cb_T, index, z, phase):
    if it["kind"] == "stmt":
        v = judge_line(mc, sc, sig_addr(f"seam:{phase}:stmt:{it['id']}"),
                       it["texts"][0], tok, words, rows, index, cb_T, z)
        return v["status"]
    vs = judge_program(mc, sc, f"seam:{phase}:{it['id']}", it["lines"], tok,
                       words, rows, index, cb_T, z)
    return verdict_of(vs)[0]


def seam_probe(w, items, z) -> dict:
    """48.2's seam: erase ONE frozen keyword-table entry. Exactly the statements
    and programs containing that keyword must refuse; every other item must be
    UNCHANGED (byte-for-byte the same verdict it gave before the erase); restore
    -> every item exact again and the main digest bit-identical (T4).

    The erase strips the whole entry, so every dependent item -- any statement
    or program whose token stream carries the keyword in ANY slot -- must
    refuse. Statuses are captured BEFORE the erase, so 'unchanged' is measured
    against the item's own prior verdict, not against a re-derived expectation.
    Each judgment composes into the session clay and erases back to its digest,
    so no verification write can accumulate past the erase."""
    mc, sc, tok = w["mc"], w["sc"], w["tok"]
    words, rows, cb_T, index = w["words"], w["rows"], w["cb_T"], w["index"]
    key = _kind_key(SEAM_KEYWORD, "KW")
    dependents = sorted(i["id"] for i in items
                        if SEAM_KEYWORD in " ".join(i["texts"]))
    base = mc.digest()
    sc_base = sc.digest()

    before = {it["id"]: _seam_status(mc, sc, it, tok, words, rows, cb_T, index,
                                      z, "before")
              for it in items}

    roles_tv = roles("x15:tok", "x15:kind")
    mc.erase(atom(main_addr(key)), roles_tv,
             torch.stack([rows[index[SEAM_KEYWORD]], rows[index["kind:KW"]]]))

    after = {it["id"]: _seam_status(mc, sc, it, tok, words, rows, cb_T, index,
                                    z, "after")
             for it in items}
    refused = sorted(i for i, v in after.items() if v == "refused")
    non_dep_changed = sorted(i for i, v in after.items()
                             if i not in dependents and v != before[i])
    # a dependent must REFUSE after the erase; items that already refused before
    # it (junk lines) are not evidence of the seam, so the liveness signal is
    # the count of dependents that were ANSWERING before and refuse now
    flipped = sorted(i for i in dependents
                     if before[i] != "refused" and after[i] == "refused")
    dependents_held = all(after[i] == "refused" for i in dependents)
    ok = dependents_held and not non_dep_changed

    mc.write(atom(main_addr(key)), roles_tv,
             torch.stack([rows[index[SEAM_KEYWORD]], rows[index["kind:KW"]]]))
    digest_match = mc.digest() == base
    restored = {it["id"]: _seam_status(mc, sc, it, tok, words, rows, cb_T,
                                       index, z, "restored")
                for it in items}
    return {"keyword": SEAM_KEYWORD, "n_items": len(items),
            "dependents": dependents, "n_dependents": len(dependents),
            "refused_after_erase": refused,
            "n_answered_before_now_refused": len(flipped),
            "dependents_held": bool(dependents_held),
            "non_dependent_changed": non_dep_changed,
            "pattern_ok": bool(ok),
            "digest_restored": bool(digest_match),
            "sc_digest_restored": sc.digest() == sc_base,
            "restored_all_exact": bool(all(restored[i] == before[i]
                                           for i in before))}


def vacuity_probe(w, z) -> dict:
    """48.2's vacuity: N never-written tokens, N unwritten form names, N unmapped
    kinds -> 0 false accepts; the probe z is published (K1's tail disclosed)."""
    mc, sc, tok = w["mc"], w["sc"], w["tok"]
    words, cb_T = w["words"], w["cb_T"]
    # never-written token spellings (their claim is refused at the verdict z),
    # and then the SAME address read with the bar dropped -- publishing what z a
    # never-written address actually answers with, so the refusal is a measured
    # gap rather than an unfalsifiable one (K1's tail, disclosed not barred).
    tok_ref, tok_z = 0, []
    for i in range(VACUITY_N):
        spelling = f"zzq{i}"
        dk, _dw, _mz, _r = read_token(mc, spelling, "ID", words, cb_T, z)
        if dk is None:
            tok_ref += 1
            dk0, _dw0, mz0, _r0 = read_token(mc, spelling, "ID", words, cb_T, 0.0)
            if mz0 != float("inf"):
                tok_z.append(round(mz0, 3))
    # unwritten form-name recipes (read on the session clay, where a line's
    # signature would live if it had ever been composed)
    form_ref = 0
    for name in ("NEVER_A", "NEVER_B", "NEVER_C", "NEVER_D", "NEVER_E",
                 "NEVER_F"):
        addr = sig_addr(f"form:{name}")
        _log_cue(addr)
        rep = sc.decode(atom(addr), _pos_roles(2), cb_T, z_thr=z,
                        transposed=True)
        if all(b is None for b, _s, _z in rep):
            form_ref += 1
    # unmapped kinds: a taught spelling cued under a kind that was never taught
    kind_ref = 0
    for spelling in IDS[:3]:
        dk, _dw, _mz, _r = read_token(mc, spelling, "FROB", words, cb_T, z)
        kind_ref += 1 if dk is None else 0
    # dispatch-level law: a token the tokenizer cannot even NAME refuses with
    # ZERO cues (X1's sealed law, measured here rather than assumed). The probe
    # line puts the unnameable token FIRST, so the count is the refusal's own
    # cost and not the cost of the tokens ahead of it.
    cues_before = len(_CUE_LOG)
    v = judge_line(mc, sc, sig_addr("vac:dispatch"), "9lives = 5", tok, words,
                   w["rows"], w["index"], cb_T, z)
    dispatch_cues = len(_CUE_LOG) - cues_before
    return {"never_written_tokens": VACUITY_N, "never_written_refused": tok_ref,
            "unwritten_forms": VACUITY_N, "unwritten_forms_refused": form_ref,
            "unmapped_kinds": 3, "unmapped_kinds_refused": kind_ref,
            "probe_z": [min(tok_z), max(tok_z)] if tok_z else None,
            "dispatch_probe": {"cause": v["cause"], "status": v["status"],
                               "cues": dispatch_cues},
            "false_accepts": (VACUITY_N - tok_ref) + (VACUITY_N - form_ref)}


def kind_off_probe(w, z) -> dict:
    """48.2's GATE-RUNNING mutation, run in its OWN world (the probe's wrongs
    are sandbox-counted, never in X15-1's tally -- X12/X14 published-probe
    precedent). With the kind binding bypassed (token entries written word-form
    only, no kind filler):
      - the same-word/different-kind probe (`for` KW vs ID) MUST collapse --
        the kind role now answers with the WORD, so the two readings are
        indistinguishable and the declared kind is WRONG;
      - the `x = 5` vs `x == 5` separation MUST collapse -- with the kind read
        gone the open/structural decision has no kind to rest on, so `x = 5`
        either stops being ASSIGN (assign_lost) or `x == 5` becomes silently
        legal (silent_legal). Either counts as the collapse.
    With kind binding ON (the control arm) both must be exact."""
    mc, sc, tok = w["mc"], w["sc"], w["tok"]
    words, rows, cb_T, index = w["words"], w["rows"], w["cb_T"], w["index"]

    # same-word/different-kind: both `for` rows must read back their own kind
    same_word = {}
    for kind in ("KW", "ID"):
        dk, _dw, _mz, _r = read_token(mc, "for", kind, words, cb_T, z)
        same_word[kind] = dk
    sep_ok = (same_word["KW"] == "kind:KW" and same_word["ID"] == "kind:ID")

    a_v = judge_line(mc, sc, sig_addr("probe:assign"), "x = 5", tok, words,
                     rows, index, cb_T, z)
    b_v = judge_line(mc, sc, sig_addr("probe:xeqeq"), "x == 5", tok, words,
                     rows, index, cb_T, z)
    silent_legal = 1 if b_v["status"].startswith("form:") else 0
    wrong = 0 if sep_ok else 1
    assign_lost = 1 if not a_v["status"].startswith("form:ASSIGN") else 0
    return {"same_word_sep_exact": bool(sep_ok),
            "same_word_reads": {"KW": same_word["KW"], "ID": same_word["ID"]},
            "assign_status": a_v["status"], "assign_cause": a_v["cause"],
            "xeqeq_status": b_v["status"], "xeqeq_cause": b_v["cause"],
            "wrong": wrong, "silent_legal": silent_legal,
            "assign_lost": assign_lost,
            "collapse": wrong + silent_legal + assign_lost}


def run_probes(seed: int, w, items, z: float, smoke: bool) -> dict:
    """The three frozen probes, on the SAME world the seed judged (the seam is
    digest-checked in place; vacuity is read-only; the kind-off mutation builds
    its own sandbox world so the verdict clay is never touched)."""
    out = {"seam": seam_probe(w, items, z), "vacuity": vacuity_probe(w, z)}
    kw = kind_off_probe(w, z)                      # control arm: kind ON
    wo = build_world(seed, kind_off=True)          # mutation sandbox
    ko = kind_off_probe(wo, z)                     # kind OFF
    out["mutation"] = {"control_kind_on": kw, "kind_off": ko,
                       "flip": bool(kw["collapse"] == 0 and ko["collapse"] >= 1),
                       "control_clean": bool(kw["wrong"] == 0
                                             and kw["silent_legal"] == 0
                                             and kw["assign_lost"] == 0)}
    return out


# =========================================================== per-seed run
def run_seed(seed: int, z: float = Z_PRIMARY, smoke: bool = False) -> dict:
    t0 = time.perf_counter()
    w = build_world(seed)
    mc, sc, tok = w["mc"], w["sc"], w["tok"]
    words, rows, index, cb_T = w["words"], w["rows"], w["index"], w["cb_T"]
    _CUE_LOG.clear()
    mc_base = mc.digest()
    sc_base = sc.digest()

    n = 4 if smoke else None
    legal = legal_population(seed)
    viol = violation_population(seed)
    junk = junk_population(seed)
    if smoke:
        legal, viol, junk = legal[:n], viol[:n], junk[:n]

    out = {"seed": seed, "z": z, "smoke": smoke,
           "store": {"n_tokens": w["n_tokens"],
                     "n_signatures": w["n_signatures"],
                     "selfcheck": store_selfcheck(w)}}

    # ---- G0: kinds + case law + same-word separation --------------------
    g0, reads0, zs0 = [], 0, []
    t = time.perf_counter()
    for spelling, kind in token_pairs():
        dk, dw, mz, r = read_token(mc, spelling, kind, words, cb_T, z)
        reads0 += r
        if mz != float("inf"):
            zs0.append(mz)
        exact = (dk == f"kind:{kind}" and dw == spelling)
        g0.append({"spelling": spelling, "kind": kind,
                   "declared": dk, "word": dw, "exact": bool(exact)})
    g0_ms = (time.perf_counter() - t) * 1000.0
    # the case law, both directions, as its own probes
    case = []
    for spelling, want_kind, why in (("If", "ID", "CL-3 `If` is an identifier"),
                                     ("if", "KW", "CL-3 `if` is the keyword")):
        claim, _d = tok.kind_of(spelling)
        dk, _dw, _mz, _r = read_token(mc, spelling, claim, words, cb_T, z)
        case.append({"spelling": spelling, "why": why,
                     "declared": dk, "exact": bool(dk == f"kind:{want_kind}")})
    out["g0"] = {"items": g0, "case": case, "reads": reads0,
                 "exact": sum(1 for it in g0 if it["exact"]),
                 "total": len(g0),
                 "case_exact": sum(1 for it in case if it["exact"]),
                 "ms": round(g0_ms, 2)}

    # ---- G1: legal families + violation classes + junk ------------------
    g1, reads1, zs1 = [], 0, []

    def judge(text, tag):
        nonlocal reads1
        v = judge_line(mc, sc, sig_addr(f"stmt:{tag}"), text, tok, words,
                       rows, index, cb_T, z)
        reads1 += v["reads"]
        if v["min_z"] is not None:
            zs1.append(v["min_z"])
        return v

    t = time.perf_counter()
    for i, (name, text) in enumerate(legal):
        v = judge(text, f"L{i}")
        g1.append({"cls": "legal", "expect": f"form:{name}", "text": text,
                   "status": v["status"], "cause": v["cause"],
                   "exact": bool(v["status"] == f"form:{name}")})
    for i, (cname, text) in enumerate(viol):
        v = judge(text, f"V{i}")
        g1.append({"cls": "violation", "expect": f"viol:{cname}", "text": text,
                   "status": v["status"], "cause": v["cause"],
                   "exact": bool(v["status"] == f"viol:{cname}")})
    for i, (cause, text) in enumerate(junk):
        v = judge(text, f"J{i}")
        g1.append({"cls": "junk", "expect": f"refused:{cause}", "text": text,
                   "status": v["status"], "cause": v["cause"],
                   "exact": bool(v["status"] == "refused"
                                 and v["cause"] == cause)})
    g1_ms = (time.perf_counter() - t) * 1000.0
    out["g1"] = {"items": g1, "reads": reads1,
                 "exact": sum(1 for it in g1 if it["exact"]),
                 "total": len(g1), "ms": round(g1_ms, 2)}

    # ---- G2: executed balance + arity + block attach ---------------------
    bal = balance_streams(seed, 12 if smoke else 120)
    bal_exact = 0
    for b in bal:
        got, _mn, _fin = paren_balance(b["stream"], tok)
        bal_exact += 1 if got == b["expect"] else 0
    ar = arity_table(seed)
    if smoke:
        ar = ar[:6]
    ar_exact = 0
    for a in ar:
        ok, _reason = arity_ok(a["stream"], tok)
        ar_exact += 1 if ok == a["expect"] else 0
    ba = block_attach_table(seed)
    if smoke:
        ba = ba[:3]
    ba_exact = 0
    ba_items = []
    for j, (expect, (prev, cur), cur_ind) in enumerate(ba):
        lines = [(0, prev), (cur_ind, cur)]
        vs = judge_program(mc, sc, f"ba:{j}", lines, tok, words, rows, index,
                           cb_T, z)
        got = "clean"
        for v in vs:
            if v["status"].startswith("viol:"):
                got = v["status"][5:]
                break
            if v["status"] == "refused":
                got = "refused"
                break
        ba_exact += 1 if got == expect else 0
        ba_items.append({"expect": expect, "got": got,
                        "lines": [p for _i, p in lines]})
    out["g2"] = {"balance_streams": len(bal), "balance_exact": bal_exact,
                 "arity_items": len(ar), "arity_exact": ar_exact,
                 "block_items": len(ba), "block_exact": ba_exact,
                 "block_detail": ba_items}

    # ---- G3: executed env traces ----------------------------------------
    traces = env_traces(seed)
    if smoke:
        traces = traces[:4]
    g3, reads3, zs3 = [], 0, []
    t3 = time.perf_counter()
    for i, tr in enumerate(traces):
        got, cause, r, mz, declared = execute_trace(
            mc, f"env:{i}", tr["stmts"], tok, words, rows, index, cb_T, z)
        reads3 += r
        if mz is not None:
            zs3.append(mz)
        env_clear(mc, declared, words, rows, index, cb_T, z)
        if tr["expect"] is None:
            exact = (got is None and cause == tr["cause"])
        else:
            exact = (got == tr["expect"] and cause is None)
        g3.append({"kind": tr["kind"], "stmts": tr["stmts"], "expect": tr["expect"],
                   "got": got, "cause": cause, "exact": bool(exact)})
    g3_ms = (time.perf_counter() - t3) * 1000.0
    out["g3"] = {"items": g3, "reads": reads3, "ms": round(g3_ms, 2),
                 "exact": sum(1 for it in g3 if it["exact"]), "total": len(g3)}

    # ---- G4: line-exact debugging ---------------------------------------
    progs = debug_programs(seed)
    if smoke:
        progs = progs[:4]
    g4, reads4, zs4 = [], 0, []
    t = time.perf_counter()
    for p in progs:
        t0p = time.perf_counter()
        vs = judge_program(mc, sc, f"dbg:{p['id']}", p["lines"], tok, words,
                           rows, index, cb_T, z)
        for v in vs:
            reads4 += v["reads"]
            if v["min_z"] is not None:
                zs4.append(v["min_z"])
        st, cls, loc = verdict_of(vs)
        if p["bug"] is None:
            clean_ok = (st == "clean")
            g4.append({"id": p["id"], "bug": None, "verdict": st,
                       "class": cls, "line": loc,
                       "clean_ok": bool(clean_ok),
                       "detect": not clean_ok, "classify": not clean_ok,
                       "locate": not clean_ok})
        else:
            detect = (st == "bug")
            classify = (st == "bug" and cls == p["bug"])
            locate = (st == "bug" and loc == p["bug_line"])
            g4.append({"id": p["id"], "bug": p["bug"], "verdict": st,
                       "class": cls, "line": loc,
                       "detect": bool(detect), "classify": bool(classify),
                       "locate": bool(locate)})
    g4_ms = (time.perf_counter() - t) * 1000.0
    bugged = [it for it in g4 if it["bug"] is not None]
    out["g4"] = {"items": g4, "reads": reads4,
                 "n_bugged": len(bugged),
                 "n_clean": len(g4) - len(bugged),
                 "detect_rate": (sum(1 for it in g4 if it["detect"])
                                 / max(1, len(bugged))),
                 "classify_rate": (sum(1 for it in g4 if it["classify"])
                                   / max(1, len(bugged))),
                 "locate_rate": (sum(1 for it in g4 if it["locate"])
                                 / max(1, len(bugged))),
                 "clean_fp": sum(1 for it in g4 if it["bug"] is None
                                 and not it["clean_ok"]),
                 "ms": round(g4_ms, 2)}

    # ---- tallies ---------------------------------------------------------
    wrong = 0
    for r in out["g0"]["items"]:
        wrong += 0 if r["exact"] else (1 if r["declared"] not in
                                       (None, f"kind:{r['kind']}") else 0)
    for r in out["g1"]["items"]:
        if r["status"] != "refused" and not r["exact"]:
            wrong += 1
    out["wrong"] = wrong
    out["min_z"] = round(min(zs0 + zs1 + zs3 + zs4), 3) if (zs0 + zs1 + zs3 +
                                                             zs4) else None
    out["reads_total"] = (reads0 + reads1 + reads3 + reads4)
    out["main_digest_unchanged"] = mc.digest() == mc_base
    out["session_digest_unchanged"] = sc.digest() == sc_base
    out["cue_discipline"] = cue_discipline()
    out["median_ms"] = round(statistics.median(
        [out["g0"]["ms"], out["g1"]["ms"]]), 2)

    # ---- probes (seam / vacuity / kind-off mutation) --------------------
    if not smoke:
        items = seam_items(seed)
        out["seam_n_items"] = len(items)
        out.update(run_probes(seed, w, items, z, smoke))

    out["elapsed_s"] = round(time.perf_counter() - t0, 1)
    return out, w


# ==================================================================== bars
def compute_bars(s: dict) -> dict:
    g0, g1, g2, g3, g4 = s["g0"], s["g1"], s["g2"], s["g3"], s["g4"]
    seam, vac = s.get("seam", {}), s.get("vacuity", {})
    mut = s.get("mutation", {})
    # X15-2: no partial emission. An item either ANSWERS (a form/violation
    # verdict, with no cause attached) or REFUSES with a DECLARED cause --
    # a verdict carrying an undeclared cause, or a refusal carrying none, is
    # the partial emission this bar forbids.
    def answered(it):
        return it["status"].startswith(("form:", "viol:")) and not it["cause"]

    declared = all(answered(it) or it["cause"] in DECLARED_CAUSES
                   for it in g1["items"]) and all(
        it["declared"] == f"kind:{it['kind']}" or it["declared"] is None
        for it in g0["items"])
    debug_declared = all(it["class"] is None
                         or it["class"] in TAUGHT_CLASSES
                         or it["class"] in DECLARED_CAUSES
                         for it in g4["items"])
    bugged = [it for it in g4["items"] if it["bug"] is not None]
    return {
        "X15-1_wrong0": s["wrong"] == 0,
        "X15-2_declared": bool(declared and debug_declared),
        "X15-3_g0_g1_exact": (g0["exact"] == g0["total"]
                              and g0["case_exact"] == len(g0["case"])
                              and g1["exact"] == g1["total"]
                              and s["store"]["selfcheck"]["exact"]
                              == s["store"]["selfcheck"]["checked"]),
        "X15-4_g2": (g2["balance_exact"] == g2["balance_streams"]
                     and g2["arity_exact"] == g2["arity_items"]
                     and g2["block_exact"] == g2["block_items"]),
        "X15-5_g3": g3["exact"] == g3["total"],
        "X15-6_g4": (all(it["detect"] for it in bugged)
                     and all(it["classify"] for it in bugged)
                     and sum(1 for it in bugged if it["locate"])
                     / max(1, len(bugged)) >= 0.90
                     and g4["clean_fp"] == 0),
        "X15-7_seam": bool(seam) and seam.get("pattern_ok", False)
                      and seam.get("digest_restored", False)
                      and seam.get("restored_all_exact", False)
                      and seam.get("n_dependents", 0) >= 1,
        "X15-8_vacuity": bool(vac) and vac["false_accepts"] == 0
                         and vac["never_written_refused"]
                         == vac["never_written_tokens"]
                         and vac["unwritten_forms_refused"]
                         == vac["unwritten_forms"]
                         and vac["unmapped_kinds_refused"] == vac["unmapped_kinds"]
                         and vac["dispatch_probe"]["cues"] == 0
                         and vac["dispatch_probe"]["status"] == "refused"
                         and s["reads_total"] > 0
                         and s["min_z"] is not None and s["min_z"] >= Z_PRIMARY
                         and s["cue_discipline"]["namespace_violations"] == 0
                         and s["main_digest_unchanged"],
        "X15-9_mutation": bool(mut) and mut.get("flip", False)
                          and mut.get("control_clean", False),
    }


# ===================================================================== run
def run() -> int:
    t0 = time.perf_counter()
    per_seed = []
    for seed in SEEDS:
        s, _w = run_seed(seed)
        s["bars"] = compute_bars(s)
        diag = {}
        for dz in Z_DIAG:
            d, _dw = run_seed(seed, z=dz, smoke=True)
            diag[str(dz)] = {"wrong": d["wrong"], "g0_exact": d["g0"]["exact"],
                             "g0_total": d["g0"]["total"],
                             "g1_exact": d["g1"]["exact"],
                             "g1_total": d["g1"]["total"], "min_z": d["min_z"]}
        s["diagnostics"] = diag
        per_seed.append(s)

    bars = {k: all(s["bars"][k] for s in per_seed) for k in per_seed[0]["bars"]}
    overall = all(bars.values())
    result = {
        "gate": "X15", "namespace": "goal_gates",
        "question": "can the coding clay run end-to-end - source text to "
                    "clay-read token kinds, a composed statement signature, an "
                    "exact-or-refuse form/violation verdict, an executed env "
                    "trace and a line-exact bug verdict - with the kind binding "
                    "load-bearing?",
        "spec": "derivation.md section 48", "date": "2026-10-15",
        "population": {"keywords": list(KEYWORDS), "kinds": list(KINDS),
                       "identifiers": list(IDS), "literals": list(NUMS),
                       "strings": list(STRS), "legal_families":
                       [n for n, _l, _s in LEGAL_FAMILIES],
                       "violation_classes":
                       [c for c, _l, _p in VIOLATION_CLASSES]
                       + list(BLOCK_CLASSES), "balance_streams": 120,
                       "seeds": list(SEEDS)},
        "protocol": {"seeds": list(SEEDS), "z_verdict": Z_PRIMARY,
                     "z_diag": list(Z_DIAG),
                     "arms": ["CLAY (cued kind reads + composed signature)",
                              "KIND-OFF (gate-running mutation sandbox)"],
                     "mutation": "kind filler bypassed; the same-word/"
                                 "different-kind probe and the x=5 vs x==5 "
                                 "separation must collapse; kind-on control "
                                 "must stay exact"},
        "not_measured": [
            "precedence, scoping, functions with parameters",
            "multi-bug programs (single-bug in scope)",
            "multi-digit arithmetic (delegates to MCLAY / X2)",
            "empty strings, string literals containing spaces",
            "real Python: micro-syntax only (<= 6 tokens, one indent level)",
            "writing or EXECUTING programs (comprehension and judgment only)",
            "learning the taxonomy (forms and classes are taught recipes)",
            "benchmark suites (BENCHMARK.md timing law)",
        ],
        "per_seed": per_seed, "bars": bars, "x15_pass": overall,
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x15_coding_clay.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger_path = os.path.join(ROOT, "results", "results.json")
    with open(ledger_path, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X15"] = result
    # the ledger keeps the file's existing ASCII-escaped convention (default
    # ensure_ascii), so this write touches the X15 key and nothing else
    with open(ledger_path, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    # prints AFTER both writes (X11's lesson)
    for s in per_seed:
        fails = [k for k, v in s["bars"].items() if not v]
        print(f"  seed {s['seed']}: wrong {s['wrong']} | G0 {s['g0']['exact']}"
              f"/{s['g0']['total']} G1 {s['g1']['exact']}/{s['g1']['total']} "
              f"G2 {s['g2']['balance_exact']}/{s['g2']['balance_streams']} "
              f"G3 {s['g3']['exact']}/{s['g3']['total']} | G4 detect "
              f"{s['g4']['detect_rate']:.3f} locate "
              f"{s['g4']['locate_rate']:.3f} fp {s['g4']['clean_fp']} | min z "
              f"{s['min_z']} | seam {len(s['seam']['dependents'])} | "
              f"mutation collapse {s['mutation']['kind_off']['collapse']} | "
              f"bars failing {fails or 0} | {s['elapsed_s']}s", flush=True)
    failing = [k for k, v in bars.items() if not v]
    print(f"\nX15 {'PASS' if overall else 'FAIL'} - bars failing {failing or 0}"
          f" | elapsed {result['elapsed_s']}s")
    print(f"wrote {out} and ledger goal_gates.X15")
    return 0 if overall else 1


# =================================================================== smoke
def smoke() -> int:
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    s, w = run_seed(1, smoke=True)
    check("store self-check exact",
          s["store"]["selfcheck"]["exact"] == s["store"]["selfcheck"]["checked"])
    check("G0 kinds exact", s["g0"]["exact"] == s["g0"]["total"])
    check("case law both directions", s["g0"]["case_exact"] == len(s["g0"]["case"]))
    check("G1 exact", s["g1"]["exact"] == s["g1"]["total"])
    check("G2 balance exact",
          s["g2"]["balance_exact"] == s["g2"]["balance_streams"])
    check("G2 arity exact", s["g2"]["arity_exact"] == s["g2"]["arity_items"])
    check("G2 block attach exact",
          s["g2"]["block_exact"] == s["g2"]["block_items"])
    check("G3 env exact", s["g3"]["exact"] == s["g3"]["total"])
    check("G4 detect 100%", all(it["detect"] for it in s["g4"]["items"]
                                if it["bug"] is not None))
    check("G4 classify 100%", all(it["classify"] for it in s["g4"]["items"]
                                  if it["bug"] is not None))
    check("wrong 0", s["wrong"] == 0)
    check("main clay untouched", s["main_digest_unchanged"])
    check("session clay returned", s["session_digest_unchanged"])
    check("cue namespace violations 0",
          s["cue_discipline"]["namespace_violations"] == 0)
    vac = vacuity_probe(w, Z_PRIMARY)
    check("vacuity 0 false accepts", vac["false_accepts"] == 0)
    check("dispatch-level refusal costs ZERO cues",
          vac["dispatch_probe"]["cues"] == 0
          and vac["dispatch_probe"]["status"] == "refused")
    check("vacuity probe z published (never-written answers below bar)",
          vac["probe_z"] is not None and max(vac["probe_z"]) < Z_PRIMARY)

    # the gate-running mutation must FLIP before any verdict data
    kw = kind_off_probe(w, Z_PRIMARY)
    wo = build_world(1, kind_off=True)
    ko = kind_off_probe(wo, Z_PRIMARY)
    check("MUTATION control clean (kind on: sep exact, ASSIGN held)",
          kw["wrong"] == 0 and kw["silent_legal"] == 0 and kw["assign_lost"] == 0)
    check("MUTATION flip: kind off collapses (>= 1)",
          ko["collapse"] >= 1)
    check("MUTATION flip: same-word separation collapsed",
          ko["wrong"] >= 1)
    check("MUTATION flip: x=5 vs x==5 separation collapsed",
          ko["silent_legal"] >= 1 or ko["assign_lost"] >= 1)

    bars = compute_bars(run_seed(1)[0])
    for k, v in bars.items():
        check(f"bar {k}", v)

    out = os.path.join(ROOT, "results", "x15_coding_clay_smoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"seed": 1, "checks": checks,
                   "mutation": {"kind_on": kw, "kind_off": ko},
                   "all_pass": all(ok for _n, ok in checks)}, fh, indent=1)
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print(f"\nX15 smoke: {sum(1 for _n, ok in checks if ok)}/{len(checks)}")
    return 0 if all(ok for _n, ok in checks) else 1


if __name__ == "__main__":
    sys.exit(smoke() if "--smoke" in sys.argv else run())
