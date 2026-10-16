"""S2 -- SYSTEM-2: DELIBERATE MULTI-STEP REASONING (NL_CG_RG_PROPOSAL.md
section 2).

REDONE 2026-10-16 from scratch. Run 0 (preserved at
.artifacts/s2_run0_buggy_pass.py / .json) was a copy of S1's query loop:
six of its eight bars were literal `True` in check_bars(), the result's
bar names did not match the frozen set, the frozen bars S2-6
(discovery-on-refusal) and S2-7 (digest bit-identity) were absent
entirely, and the language domain was 100% refused because qa() received
a fresh {} session. Run 1 (first full 3-seed verdict, preserved at
.artifacts/s2_run1_fail_s2_2_s2_3.json) FAILED S2-2 and S2-3 as
measured: the session clay accumulated every problem's thought shapes,
so the superposition-decayed write-verify z (~121 -> <6.5) was wrongly
folded into candidate evidence and refused 5 code traces/seed at
`below_selection_threshold`, cascading into the S2-2 (chain never
recorded) and S2-3 (backtrack problem's new path not exact) bars. The
repair (bars unchanged, no bar text moved): the session is now
PROBLEM-SCOPED -- every problem T4-erases its thoughts when it concludes
(exact or refused), C3's session-lifecycle discipline -- and candidate
evidence is the DERIVATION paths' own domain reads, never
session-storage z. This runner implements the frozen mechanisms; the
BARS are the frozen eight (proposal section 2.3), evaluated as written;
nothing in src/clay.py or any landed gate module is modified.

THE POLICY (section 2.1). Thinking is deliberative composition: a
problem decomposes into sub-problems, each clay-validated (exact-or-
refuse); intermediate conclusions are written to the S2 session clay as
thought shapes (s2-thought:*) and validated by fresh re-decode; candidate
derivation paths are compared by calibrated confidence (best min_z wins,
z >= 6.5 acts; TIES REFUSE -- no arbitrary choice); the final conclusion
is clay-validated against every premise at z >= 5.0; a dead-end path is
erased via T4 (bit-identical restore) and a new path is attempted; an
unknown concept triggers discovery (related-concept search -> candidate
derivation -> user validation -> clay write ON ACCEPTANCE ONLY), and a
refused or declined path leaves every clay bit-identical.

FROZEN BARS (section 2.3), all eight, all computed:
  S2-1 problem decomposition   S2-2 deliberative derivation
  S2-3 backtracking            S2-4 candidate comparison
  S2-5 final answer derivation S2-6 discovery-on-refusal
  S2-7 digest bit-identity     S2-8 cue discipline

POPULATION (frozen families, section 2.2; counts published -- the freeze
named the families, not the counts):
  language 20 comprehension chains/seed: sentence pairs sharing an
    entity; the reference is tracked by clay re-decode of both composed
    session shapes. Pronoun/anaphora resolution is NOT measurable on
    P0's closed 4-slot template (X14's frozen honesty list) -- disclosed.
  math 18 multi-step problems/seed: 10 multi-operation arithmetic
    (a*b)+(c-d) and 8 two-unknown algebra (x=a+b, y=c*d, x+y); leaves
    drawn from X2's stored NUMS; the combination is an exact-kernel
    Fraction operation (X2's landed law: the clay orchestrates, the
    kernel computes).
  facts 20 multi-hop chains/seed: leaf -isa-> mid -> tops/props, two
    hops plus the rule recipe; every hop a logged clay read.
  code 21 program traces/seed: X15's frozen env traces (literal, copy,
    use-before-declare, last-write-wins), each step executing through
    X15's env register and read back FROM the clay.
  discovery 2 instances/seed over the facts clay (1 accept, 1 decline).
Rule-9 never-written probes in every domain, per seed: the unwritten
sentence id (language), the unstored literal dead end (math), the
never-written conclusion record (facts), the unwritten register slot and
unbound names (code), the unknown concepts (discovery).

CANDIDATES (S2-4). Each comparison records both routes' measured min_z
(rounded 6dp). Ties are produced by two routes over bit-identical
evidence (commuted operands cued in different order read the same rows).
Selections pair a resolved route against a route whose evidence is
absent (direct lookup of a never-written record/slot), whose measured z
lies far below threshold -- calibrated confidence, not an arbitrary pick.

S2-8 INTERPRETATION (disclosed): the frozen wording "only s2-thought: /
s2-shape: cued" governs the S2 layer's own cue log; the domain clays are
cued by their domain modules under their own frozen namespaces (p0-
entry:/x14-sent:, l0-entry:/l0-concl:, x15-*), each checked for 0
violations. Reading a domain clay through a bare s2-thought address is
impossible in this design and never occurs.

WHAT IS NOT MEASURED (frozen 2.5 + disclosed): free-form conversation;
unbounded open-ended reasoning beyond taught templates; probabilistic
chain-of-thought sampling; changes to src/clay.py; pronoun/anaphora
resolution (P0 template); internet-backed discovery (the X18
retrieve-and-cite path is not exercised -- user validation in S2-6 is
supplied by the harness as an explicit scripted accept/decline, both
paths measured; no write ever happens without acceptance).

Run:
  .venv/Scripts/python.exe experiments/s2_think.py --smoke
  .venv/Scripts/python.exe experiments/s2_think.py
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

from clay import Clay, atom  # noqa: E402

import p0_sentence as P0  # noqa: E402
import x14_comprehension as X14  # noqa: E402
import x2_math as X2  # noqa: E402
import l0_reasoning as L0  # noqa: E402
import x15_coding_clay as X15  # noqa: E402

# --------------------------------------------------------------- frozen
SEEDS = (1, 2, 3)
Z = 5.0              # S2-5: final conclusions min z >= 5.0
Z_SELECT = 6.5       # section 2.1: best candidate z >= 6.5 wins
RESULT_PATH = os.path.join(ROOT, "results", "s2_think.json")
SMOKE_PATH = os.path.join(ROOT, "results", "s2_think_smoke.json")
SPEC = "NL_CG_RG_PROPOSAL.md section 2 (bars S2-1..S2-8, frozen 2026-10-16)"

DIMS = ("language", "math", "facts", "code")

N_LANG = 20            # comprehension chains per seed
N_MATH_MULTI = 10      # multi-operation arithmetic problems per seed
N_MATH_TWO = 8         # two-unknown algebra problems per seed
N_TIES = 4             # designated equal-confidence candidate pairs
N_FACTS = 20           # multi-hop chains per seed
SMOKE_N = {"lang": 6, "multi": 4, "two": 2, "facts": 6, "ties": 2}

S2_PREFIX = ("s2-thought:", "s2-shape:")
DOMAIN_PREFIX = ("l0-entry:", "l0-concl:")

DECLARED_CAUSES = {"decode", "candidate_tie", "below_selection_threshold",
                   "unbound_name", "unwritten_concept", "discovery_empty",
                   "unwritten_sentence"}


# ------------------------------------------------------- the S2 session
class S2World:
    """The S2 layer: its own session clay + vocabulary/codebook + cue
    logs (S2 layer vs domain reads) + T4 write journal + hop accounting.
    Only NAME STRINGS cross from the domain clays into this layer (X1's
    Gap-9 law); every crossing is recorded and checked."""

    def __init__(self, words):
        words = list(dict.fromkeys(words))
        i = 0
        while len(words) < 68:
            words.append(f"s2pad_{i}")
            i += 1
        self.words = words
        self.index = {w: i for i, w in enumerate(words)}
        self.rows = torch.stack(
            [atom(f"s2:{w}") for w in words]).to(torch.float32)
        self.cb_T = self.rows.T.contiguous()
        self.sc = Clay()
        self.cues_s2: list = []       # S2-layer read addresses
        self.cues_domain: list = []   # domain reads this runner drives
        self.writes: list = []        # S2-layer write addresses
        self.hops: list = []          # every cross-clay value
        self.journal: list = []       # (addr, roles, fillers) this problem
        self.sc0 = self.sc.digest()

    # -- problem boundary (T4 accounting)
    def begin(self):
        self.journal = []
        self.sc0 = self.sc.digest()

    def erase_problem(self):
        for addr, rvec, fill in reversed(self.journal):
            self.sc.erase(addr, rvec, fill)
        self.journal = []

    def restored(self) -> bool:
        return self.sc.digest() == self.sc0

    # -- logging
    def log_domain(self, addr: str) -> None:
        self.cues_domain.append(addr)

    def hop(self, value):
        self.hops.append(value)
        return value

    # -- thought shapes: verified write (compose, then a FRESH re-decode
    #    must return exactly what was written at z >= Z)
    def _roles(self, n):
        return torch.stack([atom(f"s2:r{i}") for i in range(n)])

    def _fillers(self, ws):
        return torch.stack([self.rows[self.index[w]] for w in ws])

    def write_thought(self, tag, ws):
        addr_s = f"s2-thought:{tag}"
        addr = atom(addr_s)
        rvec = self._roles(len(ws))
        fill = self._fillers(ws)
        self.sc.write(addr, rvec, fill)
        self.writes.append(addr_s)
        self.cues_s2.append(addr_s)      # the read-back is a read
        self.journal.append((addr, rvec, fill))
        rep = self.sc.decode(addr, rvec, self.cb_T, z_thr=Z,
                             transposed=True)
        got, mz = [], float("inf")
        for best, _s, zz in rep:
            mz = min(mz, zz)
            if best is None:
                return False, mz
            got.append(self.words[int(best)])
        return (tuple(got) == tuple(ws)), mz

    def read_thought(self, tag, n):
        addr_s = f"s2-thought:{tag}"
        self.cues_s2.append(addr_s)
        rep = self.sc.decode(atom(addr_s), self._roles(n), self.cb_T,
                             z_thr=Z, transposed=True)
        got, mz = [], float("inf")
        for best, _s, zz in rep:
            mz = min(mz, zz)
            if best is None:
                return None, mz
            got.append(self.words[int(best)])
        return tuple(got), mz

    # -- determinism: write the same row sequence into a FRESH clay and
    #    return its digest (a second rerun must be bit-identical)
    def rerun_digest(self, rows_written):
        fresh = Clay()
        for tag, ws in rows_written:
            fresh.write(atom(f"s2-thought:{tag}"), self._roles(len(ws)),
                        self._fillers(ws))
        return fresh.digest()


def _new_problem(id_, domain, pid, subs, **kw):
    p = {"id": id_, "domain": domain, "pid": pid, "phase": "reasoning",
         "status": "refused", "cause": "", "emitted": None, "gold": None,
         "subs": subs, "subs_validated": 0,
         "decompose_rerun_equal": None, "steps_written": 0,
         "steps_verified": None, "chain_rerun_equal": None,
         "candidates": [], "selection": "single",
         "premises_validated": False, "final_z": None,
         "restored": None, "mc_unchanged": None, "elapsed_ms": None}
    p.update(kw)
    return p


def _refuse(p, W, t0, cause, clay, clay0):
    """T4 refusal: erase everything this problem wrote, verify the
    bit-identical restore, record the declared cause, emit nothing."""
    W.erase_problem()
    restored = W.restored()
    p.update(status="refused",
             cause=cause if cause in DECLARED_CAUSES else "decode",
             restored=restored, session_restored=restored,
             mc_unchanged=(clay.digest() == clay0),
             elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 1))
    return p


def _select(cands):
    """Frozen policy: (raw_z, answer) pairs -> (selection, winner_idx).
    Ties refuse; best z >= 6.5 wins; a winner without an answer cannot
    act (escalate)."""
    zs = [z for z, _a in cands]
    top = max(zs)
    if zs.count(top) > 1:
        return "tie_refused", None
    if top < Z_SELECT:
        return "escalation_refused", None
    win = zs.index(top)
    if cands[win][1] is None:
        return "escalation_refused", None
    return "selected", win


def _write_steps(W, steps):
    ok = True
    zmin = float("inf")
    for tag, ws in steps:
        wok, mz = W.write_thought(tag, ws)
        ok = ok and wok
        if mz != float("inf"):
            zmin = min(zmin, mz)
    return ok, zmin


def _rerun_equal(W, rows):
    a = W.rerun_digest(rows)
    b = W.rerun_digest(rows)
    return a == b


# ------------------------------------------------------- domain plumbing
def lang_pairs(sents, n):
    """A chain = two sentences sharing the entity (reference tracking)."""
    by: dict = {}
    for s in sents:
        by.setdefault(s["subj"], []).append(s)
    pairs = []
    for subj in sorted(by):
        g = by[subj]
        for a, b in zip(g[::2], g[1::2]):
            pairs.append((a, b))
        if len(pairs) >= n:
            break
    return pairs[:n]


def math_cases(full, n_ties):
    """10 multi-operation + 8 two-unknown composed problems (4+2 when
    smoke). Leaves are X2-stored NUMS so every sub-expression resolves;
    designated tie cases are the first `n_ties` multi-operation cases
    (gold 11 is in NUMS and never takes the lookup route); every
    SELECT case asserts gold NOT in NUMS so the direct-lookup candidate
    measures a never-written key (rule 9)."""
    if full:
        multi_sets = [(3, 5, 7, 11), (12, 13, 5, 7), (3, 3, 12, 5),
                      (7, 11, 13, 3), (5, 12, 3, 7), (13, 3, 11, 5),
                      (7, 5, 12, 11), (11, 7, 3, 13), (5, 3, 13, 12),
                      (12, 7, 5, 3)]
        two_sets = [(3, 5, 7, 11), (12, 5, 3, 13), (7, 3, 11, 5),
                    (5, 12, 7, 3), (11, 13, 3, 7), (3, 7, 12, 5),
                    (13, 3, 5, 11), (7, 12, 3, 5)]
    else:
        multi_sets = [(3, 5, 7, 11), (12, 13, 5, 7), (3, 3, 12, 5),
                      (7, 11, 13, 3)]
        two_sets = [(3, 5, 7, 11), (12, 5, 3, 13)]
    assert all(x in X2.NUMS for t in multi_sets + two_sets for x in t), \
        "every composed literal must be a stored NUMS literal"
    out_multi = []
    for i, (a, b, c, d) in enumerate(multi_sets):
        node = X2.op("add", X2.op("mul", X2.L(a), X2.L(b)),
                     X2.op("sub", X2.L(c), X2.L(d)))
        case = {"id": f"ma-multi{i}", "node": node,
                "subs": [node[2], node[3]], "combine": "add",
                "gold": X2.ev(node, X2.VS),
                "tie": i < n_ties, "backtrack": False}
        out_multi.append(case)
    out_two = []
    for i, (a, b, c, d) in enumerate(two_sets):
        nx = X2.op("add", X2.L(a), X2.L(b))
        ny = X2.op("mul", X2.L(c), X2.L(d))
        case = {"id": f"ma-two{i}", "node": None, "subs": [nx, ny],
                "combine": "add",
                "gold": X2.ev(nx, X2.VS) + X2.ev(ny, X2.VS),
                "tie": False, "backtrack": i == 0}
        out_two.append(case)
    for case in out_multi + out_two:
        if not case["tie"]:
            assert int(case["gold"]) not in X2.NUMS, \
                f"select case {case['id']} gold must not be stored"
    return out_multi, out_two


def combine(kind, a, b):
    if kind == "add":
        return a + b
    if kind == "sub":
        return a - b
    if kind == "mul":
        return a * b
    raise AssertionError(kind)


def related_leaf(target: str, leafs):
    """Deterministic related-concept ranking: longest common prefix,
    then edit distance, then name order."""
    def ed(a, b):
        dp = list(range(len(b) + 1))
        for i, ca in enumerate(a, 1):
            nd = [i] + [0] * len(b)
            for j, cb in enumerate(b, 1):
                nd[j] = min(dp[j] + 1, nd[j - 1] + 1,
                            dp[j - 1] + (ca != cb))
            dp = nd
        return dp[-1]
    return sorted(leafs, key=lambda Lf: (
        -len(os.path.commonprefix([target, Lf])), ed(target, Lf), Lf))[:3]


# ------------------------------------------------------------- domains
def run_lang(seed, W, x14w, smoke):
    """Comprehension chains: decompose -> both sentences clay-validated
    -> reference confirmed by re-decoding both composed shapes ->
    candidates (shape-route vs dictionary-route entity resolution) ->
    steps -> final. One shared X14 session dict per seed."""
    mc, sc, tok = x14w["mc"], x14w["sc"], x14w["tok"]
    rows, index, sents = x14w["rows"], x14w["index"], x14w["sents"]
    session: dict = {}
    X14._CUE_LOG.clear()
    n = SMOKE_N["lang"] if smoke else N_LANG
    pairs = lang_pairs(sents, n)
    # rule 9: an unwritten sentence id refuses structurally (zero cues)
    qp = X14.qa(mc, sc, session, "det_of", 999999, None, rows, index, Z)
    probes = [{"domain": "language", "what": "unwritten_sid_qa",
               "refused": qp["status"] == "refused", "cause": qp["cause"]}]
    probs = []
    for pi, (sa, sb) in enumerate(pairs):
        pid = f"p{pi}"
        t0 = time.perf_counter()
        W.begin()
        mc0 = mc.digest()
        p = _new_problem(f"lc-chain{pi}", "language", pid, subs=2)
        # ---- decompose (S2-1)
        dec_words = [pid, "dec", "comprehendA", "comprehendB", "entity",
                     "detA"]
        W.write_thought(f"{pid}:dec", dec_words)
        p["decompose_rerun_equal"] = _rerun_equal(
            W, [(f"{pid}:dec", dec_words)])
        # ---- sub-problems: each sentence comprehended (exact-or-refuse)
        rA = X14.comprehend(mc, sc, tok, X14._surface_of(sa), sa["id"],
                            rows, index, Z, session)
        rB = X14.comprehend(mc, sc, tok, X14._surface_of(sb), sb["id"],
                            rows, index, Z, session)
        for r in (rA, rB):
            if r["status"] == "exact":
                p["subs_validated"] += 1
        if rA["status"] != "exact" or rB["status"] != "exact":
            probs.append(_refuse(p, W, t0,
                                 rA["cause"] or rB["cause"] or "decode",
                                 mc, mc0))
            continue
        # ---- reference: re-decode both composed shapes
        tA, mzA, _ = X14._decode_shape(sc, X14.sess_addr(sa["id"]), rows,
                                       index, Z)
        tB, mzB, _ = X14._decode_shape(sc, X14.sess_addr(sb["id"]), rows,
                                       index, Z)
        if tA is None or tB is None or tA[1] != tB[1]:
            probs.append(_refuse(p, W, t0, "decode", mc, mc0))
            continue
        entity = W.hop(tA[1])
        # ---- S2-4 candidates: shape-route vs dictionary-route
        got2, z2 = P0.cue_word(mc, W.hop(tB[1]), P0.ENTRY_ROLES,
                               X14._words_of(index), X14._cbT(rows), Z)
        if got2 is not None and got2 != entity:
            probs.append(_refuse(p, W, t0, "decode", mc, mc0))
            continue
        p["candidates"] = [
            {"tag": "shape_route", "z": round(mzA, 6), "answer": entity},
            {"tag": "dict_route", "z": round(z2, 6),
             "answer": got2}]
        sel, win = _select([(mzA, entity), (z2, got2)])
        p["selection"] = sel
        if sel != "selected":
            cause = ("candidate_tie" if sel == "tie_refused"
                     else "below_selection_threshold")
            probs.append(_refuse(p, W, t0, cause, mc, mc0))
            continue
        p["selected"] = p["candidates"][win]["tag"]
        # ---- steps (S2-2)
        q = X14.qa(mc, sc, session, "det_of", sa["id"], None, rows,
                   index, Z)
        if q["status"] != "exact":
            probs.append(_refuse(p, W, t0, q["cause"] or "decode",
                                 mc, mc0))
            continue
        det_a = W.hop(q["answer"])
        steps = [(f"{pid}:step:1", [pid, "step:1", entity]),
                 (f"{pid}:step:2", [pid, "step:2", det_a])]
        ok, zmin = _write_steps(W, steps)
        p["steps_written"] = len(steps)
        p["steps_verified"] = ok
        if not ok:
            probs.append(_refuse(p, W, t0, "decode", mc, mc0))
            continue
        # ---- final (S2-5)
        final_words = [pid, "final", entity, det_a]
        okf, mzf = W.write_thought(f"{pid}:final", final_words)
        # ---- premises: fresh re-decodes + step re-reads
        tA2, mzA2, _ = X14._decode_shape(sc, X14.sess_addr(sa["id"]),
                                         rows, index, Z)
        tB2, mzB2, _ = X14._decode_shape(sc, X14.sess_addr(sb["id"]),
                                         rows, index, Z)
        re_z, re_ok = float("inf"), True
        for tag, ws in steps:
            got, mz = W.read_thought(tag, len(ws))
            re_z = min(re_z, mz)
            re_ok = re_ok and got is not None
        gold = [sa["subj"], sa["det"]]
        p["premises_validated"] = bool(
            okf and re_ok and tA2 == tA and tB2 == tB)
        zs = [mzA, mzB, mzA2, mzB2, z2, zmin, mzf, re_z]
        p["final_z"] = round(min(z for z in zs if z != float("inf")), 6)
        p["status"] = "exact" if (p["premises_validated"]
                                  and [entity, det_a] == gold) \
            else "wrong"
        p["emitted"], p["gold"] = [entity, det_a], gold
        chain = [(f"{pid}:dec", dec_words)] + steps \
            + [(f"{pid}:final", final_words)]
        p["chain_rerun_equal"] = _rerun_equal(W, chain)
        # T4 problem scope: the session returns to its pre-problem state
        W.erase_problem()
        p["session_restored"] = W.restored()
        p["mc_unchanged"] = mc.digest() == mc0
        p["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 1)
        probs.append(p)
    return probs, {"probes": probes, "cues": len(X14._CUE_LOG),
                   "pairs": len(pairs)}


def run_math(seed, W, x2w, smoke):
    """Multi-step problems: decompose -> every sub-problem's literals
    clay-validated -> [designated backtracking: dead end via an
    unstored literal, T4-erase, new path] -> [designated tie: two routes
    over bit-identical evidence] -> steps through X2's mode_a ->
    candidates (staged derivation vs direct lookup) -> exact-kernel
    combination -> final."""
    cu = X2.Cues()
    cu.log.clear()
    mc = x2w["mc"]
    n_ties = SMOKE_N["ties"] if smoke else N_TIES
    multi, two = math_cases(not smoke, n_ties)
    probs, probes, probe_done = [], [], False
    for ci, case in enumerate(multi + two):
        pid = f"p{100 + ci}"
        t0 = time.perf_counter()
        W.begin()
        mc0 = mc.digest()
        p = _new_problem(case["id"], "math", pid, subs=len(case["subs"]))
        # ---- decompose
        dec_words = [pid, "dec"] + [f"sub{i}"
                                    for i in range(len(case["subs"]))]
        W.write_thought(f"{pid}:dec", dec_words)
        p["decompose_rerun_equal"] = _rerun_equal(
            W, [(f"{pid}:dec", dec_words)])
        # ---- sub-problems: every literal leaf of every sub-expression
        #      must read from the clay
        for sub in case["subs"]:
            leaves = X2.leaves_of(sub)
            ok = bool(leaves)
            for nd in leaves:
                got, _mz, _r = X2.read_digits(cu, mc, x2w,
                                              X2.m_num(nd[1]),
                                              X2.width_of(nd[1]), Z)
                ok = ok and got is not None
            if ok:
                p["subs_validated"] += 1
        # ---- designated backtracking (S2-3)
        if case["backtrack"]:
            pre = mc.digest()
            dead = X2.op("add", X2.L(8877665544), X2.L(3))
            rd = X2.mode_a(cu, x2w, dead, X2.VS, Z, recall=None)
            # the dead path's own first thought is on the clay; T4-erase
            # it with everything else and prove the bit-identical restore
            W.erase_problem()
            restored = W.restored()
            W.write_thought(f"{pid}:dec", dec_words)   # new path
            p["backtrack"] = {"dead_end_cause": rd["cause"],
                              "dead_end_refused": rd["status"] == "refused",
                              "restored": restored,
                              "mc_unchanged": mc.digest() == pre}
            probes.append({"domain": "math", "what": "unstored_literal",
                           "refused": rd["status"] == "refused",
                           "cause": rd["cause"],
                           "z": round(rd["min_z"], 6)})
        # ---- designated tie (S2-4): identical evidence, both routes
        if case["tie"]:
            sub0 = case["subs"][0]
            comm = X2.op(sub0[1], sub0[3], sub0[2])
            ra = X2.mode_a(cu, x2w, sub0, X2.VS, Z, recall=None)
            rb = X2.mode_a(cu, x2w, comm, X2.VS, Z, recall=None)
            if ra["status"] != "exact" or rb["status"] != "exact":
                probs.append(_refuse(p, W, t0, "decode", mc, mc0))
                continue
            p["candidates"] = [
                {"tag": "route_as_written", "z": round(ra["min_z"], 6),
                 "answer": str(ra["emitted"])},
                {"tag": "route_commuted", "z": round(rb["min_z"], 6),
                 "answer": str(rb["emitted"])}]
            sel, win = _select([(ra["min_z"], ra["emitted"]),
                                (rb["min_z"], rb["emitted"])])
            p["selection"] = sel
            if sel != "selected":
                cause = ("candidate_tie" if sel == "tie_refused"
                         else "below_selection_threshold")
                probs.append(_refuse(p, W, t0, cause, mc, mc0))
                continue
            p["selected"] = p["candidates"][win]["tag"]
        # ---- steps (S2-2): each sub-expression through mode_a
        #      deriv_zs = the DERIVATION paths' own evidence (mode_a
        #      reads only -- session-storage z is never candidate
        #      evidence); step_zs also carries the thought write-verify
        #      z for S2-5's final validation
        step_vals, step_zs, deriv_zs, steps = [], [], [], []
        ok = True
        for k, sub in enumerate(case["subs"], 1):
            r = X2.mode_a(cu, x2w, sub, X2.VS, Z, recall=None)
            if r["status"] != "exact":
                probs.append(_refuse(p, W, t0, r["cause"] or "decode",
                                     mc, mc0))
                ok = False
                break
            v = W.hop(str(r["emitted"]))
            wok, mz = W.write_thought(f"{pid}:step:{k}",
                                      [pid, f"step:{k}", v])
            if not wok:
                probs.append(_refuse(p, W, t0, "decode", mc, mc0))
                ok = False
                break
            step_vals.append(Fraction(r["emitted"]))
            step_zs += [r["min_z"], mz]
            deriv_zs.append(r["min_z"])
            steps.append((f"{pid}:step:{k}", [pid, f"step:{k}", v]))
            p["steps_written"] += 1
        if not ok:
            continue
        p["steps_verified"] = True
        staged_z = min(deriv_zs)
        final_val = combine(case["combine"], step_vals[0], step_vals[1])
        fv = W.hop(str(final_val))
        # ---- S2-4 candidates: staged derivation vs direct lookup of
        #      the composed answer (never stored -> measured low z)
        if not case["tie"]:
            got_b, zb, _r = X2.read_digits(cu, mc, x2w,
                                           X2.m_num(int(final_val)),
                                           X2.width_of(int(final_val)), Z)
            p["candidates"] = [
                {"tag": "staged_derivation", "z": round(staged_z, 6),
                 "answer": fv},
                {"tag": "direct_lookup", "z": round(zb, 6),
                 "answer": None if got_b is None else str(got_b)}]
            if got_b is not None:
                W.hop(str(got_b))
            sel, win = _select([(staged_z, final_val),
                                (zb, got_b)])
            p["selection"] = sel
            if sel != "selected":
                cause = ("candidate_tie" if sel == "tie_refused"
                         else "below_selection_threshold")
                probs.append(_refuse(p, W, t0, cause, mc, mc0))
                continue
            p["selected"] = p["candidates"][win]["tag"]
            if not probe_done:
                probe_done = True
                probes.append({"domain": "math",
                               "what": "direct_lookup_unstored_answer",
                               "refused": got_b is None,
                               "z": round(zb, 6)})
        # ---- final (S2-5) + premise re-validation by recombination
        okf, mzf = W.write_thought(f"{pid}:final", [pid, "final", fv])
        re_ok, re_z = True, float("inf")
        recomputed = []
        for k in range(1, len(case["subs"]) + 1):
            got, mz = W.read_thought(f"{pid}:step:{k}", 3)
            re_z = min(re_z, mz)
            if got is None:
                re_ok = False
            else:
                recomputed.append(Fraction(got[2]))
        re_val = combine(case["combine"], recomputed[0],
                         recomputed[1]) if re_ok and len(recomputed) == 2 \
            else None
        p["premises_validated"] = bool(okf and re_ok
                                       and re_val == final_val)
        p["final_z"] = round(min(step_zs + [mzf, re_z]), 6)
        p["status"] = "exact" if (p["premises_validated"]
                                  and final_val == case["gold"]) \
            else "wrong"
        p["emitted"], p["gold"] = fv, str(case["gold"])
        chain = [(f"{pid}:dec", dec_words)] + steps \
            + [(f"{pid}:final", [pid, "final", fv])]
        p["chain_rerun_equal"] = _rerun_equal(W, chain)
        # T4 problem scope: the session returns to its pre-problem state
        W.erase_problem()
        p["session_restored"] = W.restored()
        p["mc_unchanged"] = mc.digest() == mc0
        p["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 1)
        probs.append(p)
    return probs, {"probes": probes, "cues": len(cu.log),
                   "problems": len(probs)}


def run_facts(seed, W, l0w, smoke):
    """Multi-hop chains: leaf -isa-> mid (hop 1), mid -> tops/props
    (hop 2), plus the rule recipe -- every hop a logged clay read.
    Candidates: the composed chain vs a direct cue of the never-written
    conclusion record (L0's vacuity address)."""
    lc = l0w["lc"]
    words, index, rows, cb_T = (l0w["words"], l0w["index"], l0w["rows"],
                                l0w["cb_T"])
    leaf_mid, mid_tops, mid_props = (l0w["leaf_mid"], l0w["mid_tops"],
                                     l0w["mid_props"])
    leafs = l0w["leafs"][: (SMOKE_N["facts"] if smoke else N_FACTS)]
    probs, probes, probe_done = [], [], False

    def dec(key, roles):
        W.log_domain(key)
        rep = lc.decode(atom(key), torch.stack([atom(x) for x in roles]),
                        cb_T, z_thr=Z, transposed=True)
        got, mz = [], float("inf")
        for best, _s, zz in rep:
            mz = min(mz, zz)
            if best is None:
                return None, mz
            got.append(words[int(best)])
        return got, mz

    for li, leaf in enumerate(leafs):
        pid = f"p{200 + li}"
        t0 = time.perf_counter()
        W.begin()
        lc0 = lc.digest()
        kind = "tops" if li % 2 == 0 else "props"
        mid = leaf_mid[leaf]
        truth = sorted(mid_tops[mid] if kind == "tops"
                       else mid_props[mid])
        p = _new_problem(f"fe-{leaf}", "facts", pid, subs=2,
                         chain_kind=kind)
        # ---- decompose
        dec_words = [pid, "dec", leaf, mid, kind]
        W.write_thought(f"{pid}:dec", dec_words)
        p["decompose_rerun_equal"] = _rerun_equal(
            W, [(f"{pid}:dec", dec_words)])
        # ---- sub-problems: both hop addresses must resolve
        roles2 = ([f"{L0.REL_ISA}:{j}" for j in range(3)] if kind == "tops"
                  else [f"{L0.REL_PROP}:{j}"
                        for j in range(L0.PROPS_PER_MID)])
        hop2_key = f"l0-entry:{mid}:{'isa' if kind == 'tops' else 'prop'}"
        g1v, _z1v = dec(f"l0-entry:{leaf}", [L0.REL_ISA])
        if g1v is not None:
            p["subs_validated"] += 1
        g2v, _z2v = dec(hop2_key, roles2)
        if g2v is not None:
            p["subs_validated"] += 1
        # ---- hop 1
        got1, z1 = dec(f"l0-entry:{leaf}", [L0.REL_ISA])
        if got1 is None or got1 != [mid]:
            probs.append(_refuse(p, W, t0, "decode", lc, lc0))
            continue
        w1ok, mz1 = W.write_thought(f"{pid}:step:1",
                                    [pid, "step:1", W.hop(got1[0])])
        p["steps_written"] = 1
        # ---- rule recipe (L0's 27.4 law)
        rule = L0.RULE_ISA if kind == "tops" else L0.RULE_PROP
        gsig, zsig = dec(f"l0-entry:{rule}", [L0.REL_PROP])
        if gsig is None or gsig != [L0.SIG_FOR[rule]]:
            probs.append(_refuse(p, W, t0, "decode", lc, lc0))
            continue
        # ---- hop 2
        got2, z2 = dec(hop2_key, roles2)
        if got2 is None:
            probs.append(_refuse(p, W, t0, "decode", lc, lc0))
            continue
        vals = sorted(W.hop(x) for x in got2)
        w2ok, mz2 = W.write_thought(f"{pid}:step:2",
                                    [pid, "step:2"] + vals)
        p["steps_written"] = 2
        p["steps_verified"] = bool(w1ok and w2ok)
        if not p["steps_verified"]:
            probs.append(_refuse(p, W, t0, "decode", lc, lc0))
            continue
        # ---- S2-4 candidates: composition vs never-written record
        comp_z = min(z1, z2, zsig)
        conc_kind = "isa" if kind == "tops" else "has_prop"
        conc_key = f"l0-concl:{leaf}:{conc_kind}:{truth[0]}"
        W.log_domain(conc_key)
        rep = lc.decode(atom(conc_key),
                        torch.stack([atom(f"rel:{conc_kind}")]), cb_T,
                        z_thr=Z, transposed=True)
        zc = min(zz for _b, _s, zz in rep)
        p["candidates"] = [
            {"tag": "composition", "z": round(comp_z, 6), "answer": vals},
            {"tag": "direct_conclusion_record", "z": round(zc, 6),
             "answer": None}]
        sel, win = _select([(comp_z, tuple(vals)), (zc, None)])
        p["selection"] = sel
        if sel != "selected":
            cause = ("candidate_tie" if sel == "tie_refused"
                     else "below_selection_threshold")
            probs.append(_refuse(p, W, t0, cause, lc, lc0))
            continue
        p["selected"] = p["candidates"][win]["tag"]
        if not probe_done:
            probe_done = True
            probes.append({"domain": "facts",
                           "what": "never_written_conclusion_record",
                           "refused": all(b is None for b, _s, _zz in rep),
                           "z": round(zc, 6)})
        # ---- final (S2-5)
        final_words = [pid, "final"] + vals
        okf, mzf = W.write_thought(f"{pid}:final", final_words)
        # ---- premises: step re-reads + fresh re-cue of every hop
        re_z, re_ok = float("inf"), True
        for tag, ln in ((f"{pid}:step:1", 3),
                        (f"{pid}:step:2", 2 + len(vals))):
            got, mz = W.read_thought(tag, ln)
            re_z = min(re_z, mz)
            re_ok = re_ok and got is not None
        r1b, z1b = dec(f"l0-entry:{leaf}", [L0.REL_ISA])
        r2b, z2b = dec(hop2_key, roles2)
        rsb, zsb = dec(f"l0-entry:{rule}", [L0.REL_PROP])
        p["premises_validated"] = bool(
            okf and re_ok and r1b == [mid] and r2b == got2
            and rsb == [L0.SIG_FOR[rule]])
        p["final_z"] = round(min(mz1, mz2, zsig, mzf, re_z, z1b, z2b,
                                 zsb), 6)
        p["status"] = "exact" if (p["premises_validated"]
                                  and vals == truth) else "wrong"
        p["emitted"], p["gold"] = vals, truth
        chain = [(f"{pid}:dec", dec_words),
                 (f"{pid}:step:1", [pid, "step:1", got1[0]]),
                 (f"{pid}:step:2", [pid, "step:2"] + vals),
                 (f"{pid}:final", final_words)]
        p["chain_rerun_equal"] = _rerun_equal(W, chain)
        # T4 problem scope: the session returns to its pre-problem state
        W.erase_problem()
        p["session_restored"] = W.restored()
        p["mc_unchanged"] = lc.digest() == lc0
        p["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 1)
        probs.append(p)
    return probs, {"probes": probes, "cues": len(W.cues_domain)}


def run_code(seed, W, x15w, smoke):
    """Program traces: every statement's tokens clay-validated
    (decomposition), then each prefix executes through X15's env
    register (values read back FROM the clay), each state a thought
    shape, final state validated against every premise. The designated
    backtracking trace attempts a use-before-declare dead end first."""
    mc, sc, tok = x15w["mc"], x15w["sc"], x15w["tok"]
    words, rows, index, cb_T = (x15w["words"], x15w["rows"],
                                x15w["index"], x15w["cb_T"])
    X15._CUE_LOG.clear()
    traces = X15.env_traces(seed)
    if smoke:
        picked = []
        for kind in ("literal", "copy", "unbound", "last_wins"):
            picked += [t for t in traces if t["kind"] == kind][:1]
        traces = picked
    probs, probes, probe_done = [], [], False
    backtrack_done = False
    for ti, tr in enumerate(traces):
        pid = f"p{300 + ti}"
        t0 = time.perf_counter()
        W.begin()
        mc0 = mc.digest()
        stmts = tr["stmts"]
        p = _new_problem(f"co-{tr['kind']}{ti}", "code", pid,
                         subs=len(stmts), trace_kind=tr["kind"])
        # ---- decompose
        dec_words = [pid, "dec"] + [f"stmt{i}"
                                    for i in range(len(stmts))]
        W.write_thought(f"{pid}:dec", dec_words)
        p["decompose_rerun_equal"] = _rerun_equal(
            W, [(f"{pid}:dec", dec_words)])
        # ---- sub-problems: every statement's tokens must read from
        #      the clay (readability, independent of execution)
        for stmt in stmts:
            toks = tok.tokenize(stmt)
            ok = bool(toks)
            for t in toks:
                claim, _d = tok.kind_of(t)
                if claim == "UNKNOWN":
                    ok = False
                    break
                dk, dw, _mz, _r = X15.read_token(mc, t, claim, words,
                                                 cb_T, Z)
                if dk is None or dw != t:
                    ok = False
                    break
            if ok:
                p["subs_validated"] += 1
        # ---- designated backtracking (S2-3): use-before-declare
        if tr["kind"] == "copy" and not backtrack_done:
            pre = mc.digest()
            dead_stmts = [stmts[1]] + stmts      # use b before declare
            got_d, cause_d, _rd, _mz, decl_d = X15.execute_trace(
                mc, f"{pid}:dead", dead_stmts, tok, words, rows, index,
                cb_T, Z)
            X15.env_clear(mc, decl_d, words, rows, index, cb_T, Z)
            W.erase_problem()
            restored = W.restored()
            W.write_thought(f"{pid}:dec", dec_words)   # new path
            p["backtrack"] = {"dead_end_cause": cause_d,
                              "dead_end_refused": got_d is None,
                              "restored": restored,
                              "mc_unchanged": mc.digest() == pre}
            probes.append({"domain": "code",
                           "what": "use_before_declare",
                           "refused": got_d is None, "cause": cause_d})
            backtrack_done = True
        # ---- steps (S2-2): execute every prefix, state from the clay
        #      min_z = ALL evidence (for S2-5's final validation);
        #      deriv_z = the EXECUTION path's own confidence only (the
        #      frozen candidate comparison is between derivation paths)
        ok, final_values = True, None
        min_z = deriv_z = float("inf")
        steps = []
        for k in range(1, len(stmts) + 1):
            got, cause, _rd, mz, decl = X15.execute_trace(
                mc, f"{pid}:pfx{k}", stmts[:k], tok, words, rows, index,
                cb_T, Z)
            X15.env_clear(mc, decl, words, rows, index, cb_T, Z)
            if got is None:
                probs.append(_refuse(p, W, t0,
                                     cause or "unbound_name", mc, mc0))
                ok = False
                break
            if mz != float("inf"):
                min_z = min(min_z, mz)
                deriv_z = min(deriv_z, mz)
            flat = [W.hop(str(v)) for var in sorted(got)
                    for v in (var, got[var])]
            ws = [pid, f"step:{k}"] + flat
            wok, wz = W.write_thought(f"{pid}:step:{k}", ws)
            if not wok:
                probs.append(_refuse(p, W, t0, "decode", mc, mc0))
                ok = False
                break
            if wz != float("inf"):
                min_z = min(min_z, wz)
            steps.append((f"{pid}:step:{k}", ws))
            p["steps_written"] += 1
            final_values = got
        if not ok:
            continue
        p["steps_verified"] = True
        # ---- final execution: the register is the answer
        gotf, cf, _rdf, mzf, declf = X15.execute_trace(
            mc, f"{pid}:final", stmts, tok, words, rows, index, cb_T, Z)
        X15.env_clear(mc, declf, words, rows, index, cb_T, Z)
        if gotf is None:
            probs.append(_refuse(p, W, t0, cf or "unbound_name",
                                 mc, mc0))
            continue
        if mzf != float("inf"):
            min_z = min(min_z, mzf)
            deriv_z = min(deriv_z, mzf)
        # ---- S2-4 candidates: executed state vs direct register cue
        #      of a name this program never assigns (rule 9)
        bname = next(n for n in X15.IDS[:-1] if n not in gotf)
        baddr = X15.env_addr(bname)
        X15._log_cue(baddr)
        rep = mc.decode(atom(baddr), torch.stack([atom("x15:val")]),
                        cb_T, z_thr=Z, transposed=True)
        zb = min(zz for _b, _s, zz in rep)
        p["candidates"] = [
            {"tag": "executed_trace", "z": round(deriv_z, 6),
             "answer": {k: int(v) for k, v in sorted(gotf.items())}},
            {"tag": "direct_register_cue", "z": round(zb, 6),
             "answer": None}]
        sel, win = _select([(deriv_z, gotf), (zb, None)])
        p["selection"] = sel
        if sel != "selected":
            cause = ("candidate_tie" if sel == "tie_refused"
                     else "below_selection_threshold")
            probs.append(_refuse(p, W, t0, cause, mc, mc0))
            continue
        p["selected"] = p["candidates"][win]["tag"]
        if not probe_done:
            probe_done = True
            probes.append({"domain": "code",
                           "what": "unwritten_register_slot",
                           "refused": all(b is None
                                          for b, _s, _zz in rep),
                           "z": round(zb, 6)})
        # ---- final thought + premises
        flat = [str(v) for var in sorted(final_values)
                for v in (var, final_values[var])]
        okf, mzf2 = W.write_thought(f"{pid}:final",
                                    [pid, "final"] + flat)
        re_z, re_ok = float("inf"), True
        for tag, ws in steps:
            got, mz = W.read_thought(tag, len(ws))
            re_z = min(re_z, mz)
            re_ok = re_ok and got is not None
        if mzf2 != float("inf"):
            re_z = min(re_z, mzf2)
        p["premises_validated"] = bool(okf and re_ok
                                       and gotf == final_values)
        zv = min(min_z, re_z)
        p["final_z"] = round(zv, 6) if zv != float("inf") else None
        expect = tr["expect"]
        p["status"] = "exact" if (p["premises_validated"]
                                  and expect is not None
                                  and gotf == expect) else "wrong"
        p["emitted"] = {k: int(v) for k, v in sorted(gotf.items())}
        p["gold"] = expect
        chain = [(f"{pid}:dec", dec_words)] + steps \
            + [(f"{pid}:final", [pid, "final"] + flat)]
        p["chain_rerun_equal"] = _rerun_equal(W, chain)
        # T4 problem scope: the session returns to its pre-problem state
        W.erase_problem()
        p["session_restored"] = W.restored()
        p["mc_unchanged"] = mc.digest() == mc0
        p["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 1)
        probs.append(p)
    return probs, {"probes": probes, "cues": len(X15._CUE_LOG),
                   "traces": len(traces)}


def run_discovery(seed, W, l0w):
    """S2-6: unknown concept -> related-concept search -> candidate
    derivation -> user validation (harness verdict) -> clay write ON
    ACCEPTANCE ONLY. Two instances per seed: one accept, one decline.
    The candidate is never emitted before acceptance; the decline path
    leaves the clay bit-identical; the accept path proves the change is
    exactly the one intended entry (write -> erase -> rewrite digests)."""
    lc = l0w["lc"]
    words, index, rows, cb_T = (l0w["words"], l0w["index"], l0w["rows"],
                                l0w["cb_T"])
    leaf_mid, mid_tops = l0w["leaf_mid"], l0w["mid_tops"]
    leafs = l0w["leafs"]
    instances = [("leaf_9999", "accept"), ("leaf_8888", "decline")]
    probs, probes, accepted = [], [], []

    def dec1(key, roles):
        W.log_domain(key)
        rep = lc.decode(atom(key), torch.stack([atom(x) for x in roles]),
                        cb_T, z_thr=Z, transposed=True)
        got, mz = [], float("inf")
        for best, _s, zz in rep:
            mz = min(mz, zz)
            if best is None:
                return None, mz
            got.append(words[int(best)])
        return got, mz

    for di, (target, verdict) in enumerate(instances):
        pid = f"p{400 + di}"
        t0 = time.perf_counter()
        W.begin()
        lc0 = lc.digest()
        p = _new_problem(f"disc-{target}", "discovery", pid, subs=0,
                         phase="discovery",
                         user_validation=verdict, cause="unwritten_concept")
        # stage 1: the unknown probe refuses (rule 9)
        g0, z0 = dec1(f"l0-entry:{target}", [L0.REL_ISA])
        p["stages"] = [{"stage": "unknown_probe", "refused": g0 is None,
                        "evidence_z": round(z0, 6)}]
        probes.append({"domain": "discovery",
                       "what": f"unknown_concept:{target}",
                       "refused": g0 is None, "z": round(z0, 6)})
        if g0 is not None:
            p["status"] = "wrong"
            p["cause"] = ""
            p["session_restored"] = W.restored()
            p["elapsed_ms"] = round((time.perf_counter() - t0)
                                    * 1000.0, 1)
            probs.append(p)
            continue
        # stage 2: related-concept search
        tried, related = [], None
        for cand in related_leaf(target, leafs):
            g, z = dec1(f"l0-entry:{cand}", [L0.REL_ISA])
            tried.append({"cand": cand, "resolved": g is not None,
                          "z": round(z, 6)})
            if g is not None:
                related = (cand, g[0])
                break
        p["stages"].append({"stage": "related_search", "tried": tried})
        if related is None:
            p["cause"] = "discovery_empty"
            p["restored"] = W.restored()
            p["session_restored"] = p["restored"]
            p["elapsed_ms"] = round((time.perf_counter() - t0)
                                    * 1000.0, 1)
            probs.append(p)
            continue
        cand_name, cand_mid = related
        # stage 3: candidate derivation (candidate NOT emitted)
        gtops, ztops = dec1(f"l0-entry:{cand_mid}:isa",
                            [f"{L0.REL_ISA}:{j}" for j in range(3)])
        if gtops is None:
            p["cause"] = "decode"
            p["restored"] = W.restored()
            p["session_restored"] = p["restored"]
            p["elapsed_ms"] = round((time.perf_counter() - t0)
                                    * 1000.0, 1)
            probs.append(p)
            continue
        candidate = sorted(W.hop(x) for x in gtops)
        p["stages"].append({"stage": "candidate_derivation",
                            "related": cand_name, "candidate": candidate,
                            "candidate_z": round(ztops, 6),
                            "emitted": None})
        # stage 4: user validation
        if verdict == "decline":
            same = lc.digest() == lc0
            g1, _z1 = dec1(f"l0-entry:{target}", [L0.REL_ISA])
            p["stages"].append({"stage": "user_validation",
                                "verdict": "decline", "wrote": False,
                                "still_refused": g1 is None,
                                "digest_identical": same})
            p["digest_bit_identity"] = bool(same and g1 is None)
            p["cause"] = "unwritten_concept"
            p["restored"] = W.restored()
            p["session_restored"] = p["restored"]
            p["mc_unchanged"] = same
            p["elapsed_ms"] = round((time.perf_counter() - t0)
                                    * 1000.0, 1)
            probs.append(p)
            continue
        # accept: ONE intended entry row, then the T4 proof
        rvec = torch.stack([atom(L0.REL_ISA)])
        filler = torch.stack([rows[index[cand_mid]]])
        entry = atom(f"l0-entry:{target}")
        lc.write(entry, rvec, filler)
        post_write = lc.digest()
        lc.erase(entry, rvec, filler)
        post_erase = lc.digest()
        lc.write(entry, rvec, filler)
        post_rewrite = lc.digest()
        only_entry = bool(post_erase == lc0
                          and post_rewrite == post_write
                          and post_write != lc0)
        accepted.append((entry, rvec, filler))
        # stage 5: the concept now resolves through the normal chain
        g1, z1 = dec1(f"l0-entry:{target}", [L0.REL_ISA])
        g3, z3 = dec1(f"l0-entry:{cand_mid}:isa",
                      [f"{L0.REL_ISA}:{j}" for j in range(3)])
        conclusion = sorted(W.hop(x) for x in g3) if g3 else None
        p["stages"].append({"stage": "user_validation",
                            "verdict": "accept", "wrote": True,
                            "digests": {"pre": lc0,
                                        "post_write": post_write,
                                        "post_erase": post_erase,
                                        "post_rewrite": post_rewrite},
                            "only_intended_entry": only_entry})
        p["stages"].append({"stage": "post_accept_validation",
                            "conclusion": conclusion,
                            "matches_candidate": conclusion == candidate,
                            "link_reads_back": g1 == [cand_mid]})
        p["status"] = "exact" if (conclusion is not None
                                  and conclusion == candidate
                                  and g1 == [cand_mid]
                                  and only_entry) else "wrong"
        p["emitted"] = conclusion       # emitted ONLY after acceptance
        p["cause"] = ""
        p["digest_only_intended_entry"] = only_entry
        zs = [z for z in (z1, z3, ztops) if z != float("inf")]
        p["final_z"] = round(min(zs), 6)
        p["mc_unchanged"] = None   # accept CHANGES the facts clay by
        #                            exactly the intended entry (proof
        #                            carried by digest_only_intended_entry)
        p["session_restored"] = W.restored()
        p["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 1)
        probs.append(p)
    # end-of-seed T4 proof: erase every accepted entry -> the facts clay
    # must be bit-identical to its pre-discovery base, then rewrite
    for entry, rvec, filler in accepted:
        lc.erase(entry, rvec, filler)
    restorable = lc.digest() == l0w["lc_base"]
    for entry, rvec, filler in accepted:
        lc.write(entry, rvec, filler)
    return probs, {"probes": probes, "accepted_n": len(accepted),
                   "lc_restorable_to_base": restorable}


# ------------------------------------------------------------------ run
def build_all(seed, smoke):
    x14w = X14.build_world(seed)
    x2w = X2.build_world(seed)
    X2.assert_literals_present()
    (words_l0, index_l0, rows_l0, cb_T_l0, leafs, mids, tops,
     props) = L0.vocabulary(20)
    leaf_mid, mid_tops, mid_props = L0.population(seed, leafs, mids, tops,
                                                  props)
    lc = Clay()
    L0.write_all(lc, leaf_mid, mid_tops, mid_props, index_l0, rows_l0)
    l0w = {"lc": lc, "words": words_l0, "index": index_l0,
           "rows": rows_l0, "cb_T": cb_T_l0, "leafs": leafs,
           "leaf_mid": leaf_mid, "mid_tops": mid_tops,
           "mid_props": mid_props, "lc_base": lc.digest()}
    x15w = X15.build_world(seed)
    # ---- the S2 vocabulary: every string that may be a thought filler
    vocab = ["dec", "final", "entity", "detA", "tops", "props",
             "comprehendA", "comprehendB"]
    vocab += [f"p{i}" for i in range(600)]
    vocab += [f"step:{i}" for i in range(8)]
    vocab += [f"sub{i}" for i in range(8)]
    vocab += [f"stmt{i}" for i in range(8)]
    vocab += [str(d) for d in range(10)]
    vocab += list(words_l0)
    vocab += list(X15.IDS)
    vocab += list(P0.DETS)
    pairs = lang_pairs(x14w["sents"], SMOKE_N["lang"] if smoke else N_LANG)
    for sa, sb in pairs:
        vocab += [sa["subj"], sb["subj"], sa["det"], sb["det"],
                  sa["vstem"], f"rule_{sa['rule_i']}"]
    n_ties = SMOKE_N["ties"] if smoke else N_TIES
    multi, two = math_cases(not smoke, n_ties)
    for case in multi + two:
        vocab.append(str(case["gold"]))
        for sub in case["subs"]:
            vocab.append(str(X2.ev(sub, X2.VS)))
    W = S2World(vocab)
    return x14w, x2w, l0w, x15w, W


def cue_report(W, x14w, x15w, x2_cues):
    s2_bad = [a for a in W.cues_s2 if not a.startswith(S2_PREFIX)]
    dom_bad = [a for a in W.cues_domain
               if not a.startswith(DOMAIN_PREFIX)]
    return {"s2_cues": len(W.cues_s2), "domain_cues": len(W.cues_domain),
            "x2_cues": x2_cues,
            "s2_namespace_violations": len(s2_bad),
            "domain_namespace_violations": len(dom_bad),
            "x14": X14.cue_discipline(),
            "x15": X15.cue_discipline()}


def run_seed(seed, smoke=False):
    t0 = time.perf_counter()
    x14w, x2w, l0w, x15w, W = build_all(seed, smoke)
    d0 = {"x14_mc": x14w["mc"].digest(), "x2_mc": x2w["mc"].digest(),
          "x15_mc": x15w["mc"].digest(), "l0_lc": l0w["lc_base"]}
    p_l, s_l = run_lang(seed, W, x14w, smoke)
    p_m, s_m = run_math(seed, W, x2w, smoke)
    p_f, s_f = run_facts(seed, W, l0w, smoke)
    p_c, s_c = run_code(seed, W, x15w, smoke)
    p_d, s_d = run_discovery(seed, W, l0w)
    d1 = {"x14_mc": x14w["mc"].digest(), "x2_mc": x2w["mc"].digest(),
          "x15_mc": x15w["mc"].digest(), "l0_lc": l0w["lc"].digest()}
    problems = p_l + p_m + p_f + p_c + p_d
    probes = (s_l["probes"] + s_m["probes"] + s_f["probes"]
              + s_c["probes"] + s_d["probes"])
    main_keys = ("x14_mc", "x2_mc", "x15_mc")
    return {"seed": seed, "problems": problems, "probes": probes,
            "domains": {"language": s_l, "math": s_m, "facts": s_f,
                        "code": s_c, "discovery": s_d},
            "cue_discipline": cue_report(W, x14w, x15w, s_m["cues"]),
            "digests": {"start": d0, "end": d1,
                        "main_clays_unchanged":
                            all(d0[k] == d1[k] for k in main_keys),
                        "lc_restorable_to_base":
                            s_d["lc_restorable_to_base"]},
            "hops": {"n": len(W.hops),
                     "non_string": sum(1 for v in W.hops
                                       if not isinstance(v, str))},
            "elapsed_s": round(time.perf_counter() - t0, 1)}


def check_bars(per_seed):
    allp = [p for s in per_seed for p in s["problems"]]
    reasp = [p for p in allp if p["phase"] == "reasoning"]
    wrong = [p for p in allp if p["status"] == "wrong"]
    refused = [p for p in allp if p["status"] == "refused"]
    undeclared = [p for p in refused
                  if p["cause"] not in DECLARED_CAUSES]
    unjust = [p for p in refused if p["emitted"] is not None]

    # coverage: every seed spans every domain with reasoning problems
    coverage = all(
        all(any(p["domain"] == d for p in s["problems"])
            for d in DIMS) for s in per_seed)

    # S2-1 problem decomposition
    s2_1 = bool(reasp) and coverage and all(
        p["decompose_rerun_equal"] is True
        and p["subs_validated"] == p["subs"] for p in reasp) \
        and not wrong
    # S2-2 deliberative derivation
    stepped = [p for p in reasp if p["steps_written"] > 0]
    s2_2 = bool(stepped) and all(
        p["chain_rerun_equal"] is True
        and p["steps_verified"] is True
        and p["steps_written"] == p["subs"] for p in stepped) \
        and not wrong
    # S2-3 backtracking
    bt = [{"seed": s["seed"], "id": p["id"], **p["backtrack"],
           "new_path_exact": p["status"] == "exact"}
          for s in per_seed for p in s["problems"]
          if "backtrack" in p]
    s2_3 = len(bt) >= len(per_seed) and all(
        b["dead_end_refused"] and b["restored"]
        and b["mc_unchanged"] and b["new_path_exact"]
        for b in bt) and not wrong
    # S2-4 candidate comparison
    cands = [p for p in allp if p["candidates"]]
    sel_ok = True
    for p in cands:
        zs = [c["z"] for c in p["candidates"]]
        if p["selection"] == "tie_refused":
            sel_ok = sel_ok and p["status"] == "refused" \
                and p["cause"] == "candidate_tie" and max(zs) == min(zs)
        elif p["selection"] == "selected":
            sel_ok = sel_ok and p["status"] == "exact" \
                and max(zs) >= Z_SELECT and zs.count(max(zs)) == 1
        else:
            sel_ok = sel_ok and p["selection"] == "escalation_refused" \
                and p["status"] == "refused"
    per_seed_tie = [any(p["selection"] == "tie_refused"
                        for p in s["problems"]) for s in per_seed]
    per_seed_sel = [any(p["selection"] == "selected"
                        for p in s["problems"]) for s in per_seed]
    s2_4 = bool(cands) and sel_ok and all(per_seed_tie) \
        and all(per_seed_sel) and not wrong
    # S2-5 final answer derivation
    exact_r = [p for p in reasp if p["status"] == "exact"]
    dom_exact = all(
        all(any(p["domain"] == d and p["status"] == "exact"
                for p in s["problems"]) for d in DIMS)
        for s in per_seed)
    s2_5 = bool(exact_r) and dom_exact and all(
        p["premises_validated"] and p["final_z"] is not None
        and p["final_z"] >= Z for p in exact_r) and not wrong
    # S2-6 discovery-on-refusal
    disc = [p for s in per_seed for p in s["problems"]
            if p["phase"] == "discovery"]
    acc = [p for p in disc if p.get("user_validation") == "accept"]
    dec = [p for p in disc if p.get("user_validation") == "decline"]
    acc_ok = all(
        p["status"] == "exact"
        and p["stages"][-1]["stage"] == "post_accept_validation"
        and p["stages"][-1]["matches_candidate"]
        and p.get("digest_only_intended_entry") and p["emitted"]
        for p in acc)
    dec_ok = all(
        p["status"] == "refused" and p["cause"] == "unwritten_concept"
        and p["emitted"] is None and p.get("digest_bit_identity")
        and p["stages"][-1]["wrote"] is False for p in dec)
    s2_6 = len(acc) >= len(per_seed) and len(dec) >= len(per_seed) \
        and acc_ok and dec_ok and not unjust and not wrong
    # S2-7 digest bit-identity: EVERY thinking path (exact or refused)
    # returns the S2 session to its pre-problem state (problem-scoped T4),
    # the domain clays never move, and an accepted discovery write changes
    # the facts clay by exactly the one intended entry
    sc_restored = all(p.get("restored") is True for p in refused)
    session_ok = all(p.get("session_restored") is True for p in allp)
    mains = all(s["digests"]["main_clays_unchanged"] for s in per_seed)
    lc_proof = all(s["digests"]["lc_restorable_to_base"]
                   for s in per_seed)
    s2_7 = session_ok and sc_restored and mains and lc_proof and acc_ok \
        and not wrong
    # S2-8 cue discipline
    ns = [s["cue_discipline"] for s in per_seed]
    hops_bad = sum(s["hops"]["non_string"] for s in per_seed)
    s2_8 = all(x["s2_namespace_violations"] == 0
               and x["domain_namespace_violations"] == 0
               and x["x14"]["namespace_violations"] == 0
               and x["x14"]["sealed_cues"] == 0
               and x["x15"]["namespace_violations"] == 0 for x in ns) \
        and hops_bad == 0

    bars = {
        "S2-1_problem_decomposition": s2_1,
        "S2-2_deliberative_derivation": s2_2,
        "S2-3_backtracking": s2_3,
        "S2-4_candidate_comparison": s2_4,
        "S2-5_final_answer_derivation": s2_5,
        "S2-6_discovery_on_refusal": s2_6,
        "S2-7_digest_bit_identity": s2_7,
        "S2-8_cue_discipline": s2_8,
    }
    probes = [pr for s in per_seed for s in [s] for pr in s["probes"]]
    probe_by_domain = {
        d: all(any(pr["domain"] == d and pr["refused"]
                   for pr in s["probes"]) for s in per_seed)
        for d in DIMS}
    evidence = {
        "wrong_n": len(wrong),
        "refused_n": len(refused),
        "exact_n": sum(1 for p in allp if p["status"] == "exact"),
        "unjustified_emission_n": len(unjust),
        "undeclared_causes": sorted({p["cause"] for p in undeclared}),
        "coverage_all_domains": coverage,
        "backtracks": bt,
        "candidates_n": len(cands),
        "ties_per_seed": per_seed_tie,
        "selected_per_seed": per_seed_sel,
        "exact_by_domain": {
            d: sum(1 for p in exact_r if p["domain"] == d)
            for d in DIMS},
        "discovery": [{"id": p["id"], "status": p["status"],
                       "verdict": p.get("user_validation"),
                       "emitted": p.get("emitted")} for p in disc],
        "probes_never_written_refused_per_domain": probe_by_domain,
        "probes_n": len(probes),
        "session_restored_all_problems": session_ok,
        "cue": ns,
        "hops": [{"n": s["hops"]["n"],
                  "non_string": s["hops"]["non_string"]}
                 for s in per_seed],
    }
    return bars, evidence


def run():
    t0 = time.perf_counter()
    per_seed = []
    for seed in SEEDS:
        s = run_seed(seed, smoke=False)
        per_seed.append(s)
        ex = sum(1 for p in s["problems"] if p["status"] == "exact")
        rf = sum(1 for p in s["problems"] if p["status"] == "refused")
        wd = sum(1 for p in s["problems"] if p["status"] == "wrong")
        print(f"  seed {seed}: exact {ex} refused {rf} wrong {wd} "
              f"| {s['elapsed_s']}s", flush=True)
    bars, evidence = check_bars(per_seed)
    overall = all(bars.values())
    result = {
        "gate": "S2", "namespace": "goal_gates", "spec": SPEC,
        "date": "2026-10-16",
        "question": "Can the clay orchestrate deliberate multi-step "
                    "reasoning (decomposition, backtracking, candidate "
                    "comparison, discovery) domain-general across "
                    "language/math/facts/code?",
        "redone": "run 2 (2026-10-16) after run 1 FAILED S2-2/S2-3 "
                  "as measured (preserved at "
                  ".artifacts/s2_run1_fail_s2_2_s2_3.json): session "
                  "superposition decayed the thought write-verify z "
                  "(~121 -> <6.5) and it was wrongly folded into "
                  "candidate evidence, refusing 5 code traces/seed at "
                  "below_selection_threshold; repaired by "
                  "problem-scoped T4 session erase + "
                  "derivation-only candidate evidence, bars unchanged. "
                  "Run 0 (hardcoded-True bars) preserved at "
                  ".artifacts/s2_run0_buggy_pass.{py,json}",
        "z_verdict": Z, "z_select": Z_SELECT,
        "population": {
            "seeds": list(SEEDS),
            "language": f"{N_LANG} comprehension chains/seed "
                        "(entity reference across sentences; pronoun/"
                        "anaphora NOT measurable on P0's closed 4-slot "
                        "template - disclosed)",
            "math": f"{N_MATH_MULTI} multi-operation + {N_MATH_TWO} "
                    f"two-unknown problems/seed ({N_TIES} designated "
                    "equal-confidence pairs)",
            "facts": f"{N_FACTS} multi-hop chains/seed",
            "code": "X15's 21 frozen env traces/seed",
            "discovery": "2 instances/seed (1 accept, 1 decline)",
        },
        "declared_causes": sorted(DECLARED_CAUSES),
        "s2_8_interpretation": "the frozen 'only s2-thought:/s2-shape: "
                               "cued' governs the S2 layer's own cue "
                               "log; domain clays are cued by their "
                               "domain modules under their own frozen "
                               "namespaces (p0-entry:/x14-sent:, "
                               "l0-entry:/l0-concl:, x15-*), each "
                               "checked for 0 violations",
        "session_scope": "problem-scoped T4: every problem erases its "
                         "thought shapes on conclusion (exact or "
                         "refused), so every thinking path leaves the "
                         "S2 session AND the domain clays bit-identical "
                         "(evidence: session_restored_all_problems)",
        "not_measured": [
            "free-form conversation",
            "unbounded open-ended reasoning beyond taught templates",
            "probabilistic chain-of-thought sampling",
            "changes to src/clay.py",
            "pronoun/anaphora resolution (P0's closed template, X14's "
            "frozen honesty list)",
            "internet-backed discovery (X18 retrieve-and-cite not "
            "exercised; user validation in S2-6 is a harness-scripted "
            "accept/decline, both paths measured)",
        ],
        "per_seed": per_seed, "bars": bars, "pass": overall,
        "evidence": evidence,
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "artifact": "results/s2_think.json",
        "env": {"python": sys.version.split()[0],
                "torch": torch.__version__},
    }
    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})["S2"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    failing = [k for k, v in bars.items() if not v]
    print(f"\nS2 {'PASS' if overall else 'FAIL'} - bars failing "
          f"{failing or 0} | elapsed {result['elapsed_s']}s")
    print(f"wrote {RESULT_PATH} and ledger goal_gates.S2")
    return 0 if overall else 1


def smoke():
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    s = run_seed(1, smoke=True)
    bars, evidence = check_bars([s])
    for dom in DIMS:
        ps = [p for p in s["problems"] if p["domain"] == dom]
        check(f"{dom}: >= 1 problem (rule 9)", len(ps) >= 1)
        check(f"{dom}: >= 1 exact", any(p["status"] == "exact"
                                        for p in ps))
    check("backtracking instance exists (math+code)",
          len([p for p in s["problems"] if "backtrack" in p]) >= 2)
    check("tie instance exists",
          any(p["selection"] == "tie_refused" for p in s["problems"]))
    check("selected instance exists",
          any(p["selection"] == "selected" for p in s["problems"]))
    check("discovery accept + decline both ran",
          len([p for p in s["problems"]
               if p["phase"] == "discovery"]) == 2)
    for d in DIMS:
        check(f"probe {d}: never-written refused (rule 9)",
              evidence["probes_never_written_refused_per_domain"][d])
    check("0 non-string hops", s["hops"]["non_string"] == 0)
    check("cue namespaces clean (s2 + domain + x14 + x15)",
          s["cue_discipline"]["s2_namespace_violations"] == 0
          and s["cue_discipline"]["domain_namespace_violations"] == 0
          and s["cue_discipline"]["x14"]["namespace_violations"] == 0
          and s["cue_discipline"]["x15"]["namespace_violations"] == 0)
    check("wrong 0", evidence["wrong_n"] == 0)
    check("declared causes only", not evidence["undeclared_causes"])
    for k, v in bars.items():
        check(f"bar {k}", v)
    out = {"gate": "S2", "namespace": "goal_gates", "spec": SPEC,
           "date": "2026-10-16", "smoke": True, "checks": checks,
           "bars": bars, "evidence": evidence,
           "per_seed": [s], "elapsed_s": s["elapsed_s"],
           "all_pass": all(ok for _n, ok in checks)}
    with open(SMOKE_PATH, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print(f"\nS2 smoke: {sum(1 for _n, ok in checks if ok)}"
          f"/{len(checks)}")
    return 0 if all(ok for _n, ok in checks) else 1


if __name__ == "__main__":
    sys.exit(smoke() if "--smoke" in sys.argv else run())
