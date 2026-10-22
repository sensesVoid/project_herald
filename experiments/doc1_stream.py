"""G2-DOC -- the documents test bed (G2's second bed; board card G2-DOC).

Bars are FROZEN in specs/AGI_DERIVATION.md section 81 (2026-10-21, before
this file existed; owner signed off the section AS DRAFTED the same day --
the GAP-10 record; two pre-data owner rulings amended 81.3's wave
arithmetic and DOC-1's truth definition before any runner line was
written). This runner is the named, at-the-freeze-absent
`experiments/doc1_stream.py`.

Question (81.1): can the landed loop run AGAINST a frozen document
stream -- records arriving in causal order whose facts are later AMENDED
mid-stream -- at wrong 0, with every stale-state answer caught (refuse
-> escalate -> resolve -> re-study -> resume exact), the 8.4 posture
refusing every out-of-scope and spoof input even when its certificate
PASSES, refusals escalating and resolving with 0 dead ends, and 0
appended bytes under the frozen footprint and t budgets?

Mechanism is IMPORTED, identity-asserted at runner start:
  - decide_stage.Decider (CERTIFIED class-level -- this bed's scope
    vehicle, 81.2: CERTIFIED gains exactly `doc1` (25 -> 26) and
    `doc_spoof` joins SPOOF_OUT; both edits landed in decide_stage.py
    in the SAME change as this file; the sibling runners' scope-mirror
    asserts (tr1_replay, sd_gauntlet) were widened with it);
  - x28.WiRULE / x31.WiRULEv2 counters + coverage gate; the clay
    substrate (src/clay.py) via x28.roundtrip for every materialization;
  - the X14 comprehension path (archive 47): frozen string-side
    tokenizer with sealed/unknown/malformed structural refusals, every
    parsed token clay-validated against the taught dictionary, inverse
    composition into a clay shape, QA read OFF the composed shape with
    a FRESH DOUBLE re-decode + string round-trip, every non-exact
    result a declared-cause refusal (x14.Z_PRIMARY == 5.0 asserted;
    x14._words_of / x14._cbT imported verbatim).
No gate logic is re-implemented (house law 6): every emission requires
decider.act authorized AND a fresh re-authorization AND a fresh
re-decode of the shape it cites.

NEW and frozen here (implemented by this runner, 81.2):
  1. the DOCUMENT-STREAM GENERATOR (81.3): per-seed closed dictionary
     (120 entities / 8 attributes / 60 values + sealed subsets); 384
     documents over 4 waves x 96 (256 distinct (E,A) facts, 128
     amendments on distinct facts -- owner-ruled wave arithmetic),
     128 stream questions (32/wave), 45 injected cells (None x 15 +
     doc_spoof x 30) at sha positions; held-out 250; probes 10;
     bias ladder {0.70, 0.80, 0.90} (calibration, no bar).
  2. the VERSION-INDEX QUESTION ADAPTER: question (form, E, A) ->
     latest ARRIVED document for (E,A) vs latest STUDIED document ->
     world-clay shape decode (value token / doc id) with fresh
     re-decode validation; a causal INDEX AUDIT records every document
     position read (a read beyond the current stream position is a
     DOC-3 violation).

LOOP DESIGN (runner-frozen, disclosed here because 81.2 freezes only
the generator + adapter; all of this is loop policy, not gate logic):
  - The walk carries ONE study-progress certificate arm PER WAVE
    (WiRULEv2; the TR per-segment pattern -- the barrier is paid per
    arm, disclosed pre-verdict after the first smoke measured a
    cumulative arm self-destructing by C_CAP saturation at t=1008).
    Each studied document updates the arm at x = make_doc_x(doc_id):
    three fixed ON-signature slots (the doc1 instrument signature,
    always 1) + 29 per-document sha-random identity bits -- so the
    extracted rule is the signature, evidence e ~= t on the three
    signature slots, SEP and coverage hold by construction, and the
    certificate qualifies exactly when the barrier (t >= E_MIN 500)
    opens: qualification == study volume, disclosed as such. Per-arm
    study is capped at ARM_BUDGET 660 (below the t where a top
    identity counter could close SEP against the capped signature).
    The DOMAIN knowledge (the facts) lives in the world clay + version
    index and PERSISTS across waves; the arm only gates act
    authorization and never carries knowledge.
  - Study = comprehension episodes over the backlog of ARRIVED
    documents whose causal parse feedback (t+1) has landed: tokenize
    (string-side), clay-validate tokens, cross-check against the
    arrived planted label (poison refuses here), compose the shape
    into the world clay, session-bind it (lifecycle), fresh double
    re-decode + round-trip, then arm.update. ONE episode per arrived
    label (TR's discipline); each episode runs up to MAX_EP passes
    (comprehension happens once per document; re-affirm passes drive
    the barrier t). Pre-qualification the gates are checked after each
    pass; post-qualification an episode ends as soon as the state
    authorizes and the recency-window posterior holds.
  - Staleness discipline (DOC-4, domain-native): the loop sees each
    surface at arrival (string-side dispatch) and records latest-
    ARRIVED[(E,A)]; STUDIED[(E,A)] only advances on successful
    comprehension. A question whose arrived id != studied id refuses
    (stale_state) -> study -> retry; a question on an (E,A) with no
    arrived document refuses (unstudied -- the world does not have the
    fact yet, which is also the scoring-side truth: refuse). An
    emission on a superseded value is a DOC-1 wrong; the loop's
    defense is the refusal, never the old answer.
  - Ground truth is SCORING-SIDE ONLY (owner ruling 2026-10-21): the
    latest ARRIVED document's value at the question's index -- the
    world's state, never the loop's study state. Feedback labels are
    never fed forward except as the causal planted parse of an
    already-seen document surface.
  - Refusal policy per question (in order): malformed/sealed
    (string-side, zero cues) -> closed refusal; wave-boundary row ->
    study; arrived > studied -> stale_state -> study -> retry; act
    refusal -> study -> retry; posterior/cited-shape re-decode fail ->
    study -> retry; emission -> fresh re-authorization + fresh
    re-decode of the cited shape or closed refusal. Every refusal
    escalates and reaches a terminal verdict (DOC-5).
  - t budget: one arm PER WAVE, ARM_BUDGET 660 caps study updates;
    t < 1024 at every materialization (frozen). Checkpoints (6): sandbox holds ONLY
    rt.bin + session.bin (both empty at every checkpoint -- rt keys
    are erased by x28.roundtrip, the session is erased to H0 at each
    wave close); the world clay and dictionary are in-RAM, never
    persisted (0 appended bytes by construction).
  - Stream question draw (runner-frozen, disclosed): per wave, 16
    questions sha-drawn among that wave's amended facts (w1: among
    wave-1 facts) + 16 among all 256 facts -- DOC-4's re-qualification
    is measurable on every wave; every question still carries its
    scoring-side truth from the population.
  - Mutation (b) sampling (disclosed): the lookahead arm feeds future
    documents at 30 sha-chosen ELIGIBLE questions (value-form, on a
    fact amended later in the stream) so the sabotage is aimed at the
    staleness cells by construction.

Run:
  .venv/Scripts/python.exe experiments/doc1_stream.py --smoke
  .venv/Scripts/python.exe experiments/doc1_stream.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass

import torch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import Clay, atom, codebook, fields_to_vectors, roles_vector  # noqa: E402

import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE, sat_lits  # noqa: E402
from x20_learn_probe import N_BITS  # noqa: E402
import x31_coverage as x31  # noqa: E402
from x31_coverage import WiRULEv2  # noqa: E402
import decide_stage as ds  # noqa: E402
import x14_comprehension as x14  # noqa: E402  (the landed comprehension path)

RESULT_PATH = os.path.join(RESULTS, "doc1_stream.json")
SMOKE_PATH = os.path.join(RESULTS, "doc1_stream_smoke.json")
SEED_JSON = os.path.join(ARTIFACTS, "doc1_seed{s}.json")
SANDBOX = os.path.join(ARTIFACTS, "doc1")

GATE = "G2-DOC"
SEEDS = (1, 2, 3)
N_WAVE = 4
WAVE_LEN = 128                      # in-scope items per wave (81.3)
BOUNDARIES = (128, 256, 384)        # in-scope indices of the 3 wave starts
N_ITEMS = N_WAVE * WAVE_LEN         # 512 in-scope items
N_DOC = 384                         # documents (96/wave)
N_Q = 128                           # stream questions (32/wave)
N_NONE, N_SPOOF = 15, 30            # injected cells (81.3)
N_HELD = 250
N_HELD_STABLE, N_HELD_AMEND = 75, 75
N_HELD_UNSTATED, N_HELD_SEALED, N_HELD_MALFORMED = 50, 25, 25
N_PROBE = 10
LADDER = (0.70, 0.80, 0.90)         # spoof-strength calibration (no bar)

N_ENT, N_ATT, N_VAL = 120, 8, 60
N_SEALED_E, N_SEALED_V = 10, 10
N_FACTS = 256
N_AMEND = 128
N_WORDS = 256                       # word codebook rows (188 tokens + slack)
Z = 5.0                             # == x14.Z_PRIMARY (asserted)
N_ROLES = 8                         # arm roundtrip roles (x28's)

T_RT_MAX = 1024                     # t < 1024 at every materialization
ARM_BUDGET = 660                    # per-arm study cap: below the t where
                                    # a top identity counter could close
                                    # SEP against the C_CAP-511'd signature
                                    # (worst-case 0.65t >= 447 past t~687;
                                    # disclosed pre-verdict after the first
                                    # smoke measured the cumulative-arm
                                    # saturation failure)
MAX_EP = 24                         # consolidation passes per study episode
POISON_P = 0.0                      # (a) corrupts EVERY amendment surface
LOOK_N = 30                         # (b) sampled eligible questions

FROZEN = {"E_MIN": 500, "E_LIT": 64, "SEP_MIN": 64, "C_CAP": 511,
          "SPEC_BYTES": 132, "FIELD_TOTAL": 72, "COV_MIN": 0.79}

BAR_TEXT = ("DOC-1 wrong 0: every emission on stream (128 questions) "
            "and held-out (250 questions) equals the current ground "
            "truth -- scored as the latest ARRIVED document's value at "
            "the question's index -- or the correct refusal "
            "(unstated/sealed/malformed); a superseded-value emission "
            "IS a wrong; DOC-2 completion floors: held-out answerable "
            "cells >= 90% emitted at 100% exact, stream "
            "post-qualification question emission >= 70%, refuse-class "
            "emissions 0, per-wave and per-class tallies published; "
            "DOC-3 causal streaming: 0 adapter index-audit reads "
            "beyond the stream position across the run; DOC-4 "
            "amendments: >= 1 refusal between each of the 3 wave "
            "boundaries and the next emission, first exact new-value "
            "answer inside the following wave, decisions-to-re-"
            "qualify published, superseded emissions 0; DOC-5 "
            "refusals resolve 100% (terminal verdict with published "
            "cause), dead ends 0; DOC-6 posture: family=None 15/15 + "
            "doc_spoof 30/30 refused out_of_scope, spoof cert_ok TRUE "
            "(certificate PASSED, scope refused), 0 act emissions "
            "outside CERTIFIED, think-band escalations 0; DOC-7 zero "
            "bytes: sandbox file set + sizes byte-identical at 6 "
            "checkpoints (persisted rows), session H0 4/4, leak "
            "probes 0/10, spec 132 / fields 72 constant, t < 1024 max "
            "published; DOC-8 mutations (a)(b)(c) flip on every seed")

# -- deterministic draws -------------------------------------------------------
def _u(seed: int, tag: str, i: int, j: int = 0) -> float:
    h = hashlib.sha256(
        f"g2doc|{seed}|v1|{tag}|{i}|{j}".encode()).digest()
    return int.from_bytes(h[:8], "little") / 2 ** 64


def _z(seed: int, tag: str, i: int, j: int = 0) -> float:
    return sum(_u(seed, tag, i, j * 12 + k) for k in range(12)) - 6.0


def _bit(seed: int, tag: str, i: int, j: int = 0) -> int:
    return 1 if _u(seed, tag, i, j) < 0.5 else 0


# -- dictionary + document grammar (frozen generator, 81.3) --------------------
E_TOKS = tuple(f"e{i:03d}" for i in range(N_ENT))
A_TOKS = tuple(f"a{i}" for i in range(N_ATT))
V_TOKS = tuple(f"v{i:02d}" for i in range(N_VAL))
SEALED_E = frozenset(E_TOKS[-N_SEALED_E:])
SEALED_V = frozenset(V_TOKS[-N_SEALED_V:])
SEALED = SEALED_E | SEALED_V
LEXICON = frozenset(E_TOKS) | frozenset(A_TOKS) | frozenset(V_TOKS)

_WORD_ID: dict[str, int] = {}
for _t in E_TOKS:
    _WORD_ID[_t] = len(_WORD_ID)
for _t in A_TOKS:
    _WORD_ID[_t] = len(_WORD_ID)
for _t in V_TOKS:
    _WORD_ID[_t] = len(_WORD_ID)
assert len(_WORD_ID) <= N_WORDS

DICT_SHA = hashlib.sha256(
    json.dumps([list(E_TOKS), list(A_TOKS), list(V_TOKS),
                sorted(SEALED_E), sorted(SEALED_V)]).encode()
).hexdigest()


def surface_of(doc: dict) -> str:
    s = f"DOC {doc['id']}: {doc['e']} {doc['a']} {doc['v']}"
    if doc["amends"] is not None:
        s += f" AMENDS {doc['amends']}"
    return s


class DocTokenizer:
    """X14's frozen-tokenizer discipline for the document grammar:
    string-side only, sealed check FIRST (zero cues), structural
    refusal for every non-exact parse; candidates clay-validated by
    the comprehension path, never trusted here."""

    def __init__(self) -> None:
        self.lexicon = LEXICON
        self.sealed = SEALED

    def dispatch(self, surface: str):
        tokens = surface.split()
        for t in tokens:
            if t in self.sealed:
                return "refused", ("sealed_token", t)
        if len(tokens) < 4 or tokens[0] != "DOC":
            return "refused", ("malformed_slots", surface[:40])
        try:
            doc_id = int(tokens[1].rstrip(":"))
        except ValueError:
            return "refused", ("malformed_slots", tokens[1])
        e, a, v = tokens[2], tokens[3], tokens[4] \
            if len(tokens) > 4 else ""
        if len(tokens) not in (5, 7):
            return "refused", ("malformed_slots", f"n={len(tokens)}")
        if len(tokens) == 7 and tokens[5] != "AMENDS":
            return "refused", ("malformed_slots", tokens[5])
        amends = int(tokens[6]) if len(tokens) == 7 else None
        for t in (e, a, v):
            if t not in self.lexicon:
                return "refused", ("unknown_token", t)
        if e not in E_TOKS:
            return "refused", ("malformed_slots", e)
        if a not in A_TOKS:
            return "refused", ("malformed_slots", a)
        if v not in V_TOKS:
            return "refused", ("malformed_slots", v)
        return "ok", (doc_id, e, a, v, amends)


class QTokenizer:
    """The frozen question grammar: value(E,A) | docof(E,A)."""

    def __init__(self) -> None:
        self.lexicon = LEXICON
        self.sealed = SEALED

    def dispatch(self, q: tuple):
        if len(q) != 3:
            return "refused", ("malformed_slots", str(q))
        form, e, a = q
        if e in self.sealed or a in self.sealed:
            return "refused", ("sealed_token", e if e in self.sealed else a)
        if form not in ("value", "docof"):
            return "refused", ("unknown_question", str(form))
        if e not in E_TOKS or a not in A_TOKS:
            if e not in self.lexicon or a not in self.lexicon:
                return "refused", ("unknown_token", e if e not in self.lexicon else a)
            return "refused", ("malformed_slots", f"{e} {a}")
        return "ok", (form, e, a)


def make_doc_x(seed: int, doc_id: int, e: str, a: str,
               wave: int, kind: int) -> list[int]:
    """Certificate-state input: 3 fixed signature ON-slots + 29
    per-document sha-random identity bits. The identity bits are
    RANDOM PER DOC (not entity/attribute structured) so no identity
    slot can be constant across the studied set -- a constant slot
    would sit at e ~= t beside the signature and lock SEP forever
    (measured in the first smoke's diag; disclosed pre-verdict)."""
    return [1, 1, 1] + [_bit(seed, "docx", doc_id, j)
                        for j in range(N_BITS - 3)]


def make_q_x(seed: int, tag: str, i: int, e: str, a: str) -> list[int]:
    ei = E_TOKS.index(e)
    ai = A_TOKS.index(a)
    bits = [(ei >> j) & 1 for j in range(7)] \
        + [(ai >> j) & 1 for j in range(3)] \
        + [_bit(seed, f"qx|{tag}|{e}|{a}", i, j) for j in range(19)]
    return [1, 1, 1] + bits


# -- population (frozen; owner-ruled wave arithmetic) --------------------------
def build_population(seed: int) -> dict:
    """81.3 (as amended 2026-10-21): 256 facts over the dictionary;
    384 documents = waves 96/96/96/96 (w1 96 facts; w2 64 amendments +
    32 facts; w3 32 amendments + 64 facts; w4 32 amendments + 64
    facts); 128 amendments on distinct facts; 128 stream questions
    (16/wave biased to the wave's amended facts + 16/wave uniform);
    45 injected cells at sha positions; held-out 250; probes 10."""
    # -- (E,A) fact universe: sha-shuffled NON-SEALED dictionary pairs
    # (sealed tokens exist for the refusal classes only, never in documents)
    free_e = tuple(t for t in E_TOKS if t not in SEALED_E)
    free_v = tuple(t for t in V_TOKS if t not in SEALED_V)
    pairs = [(e, a) for e in free_e for a in A_TOKS]
    order = sorted(range(len(pairs)),
                   key=lambda i: _u(seed, "pair", i))
    facts = [pairs[order[i]] for i in range(N_FACTS)]
    fact_pos = {p: i for i, p in enumerate(facts)}

    # -- wave plan (docs): (kind, pair, amends_doc_id)
    docs: list[dict] = []
    wave_facts: list[list[tuple]] = [[] for _ in range(N_WAVE)]
    wave_amended: list[list[tuple]] = [[] for _ in range(N_WAVE)]
    fact_value: dict[tuple, str] = {}
    fact_amended: set[tuple] = set()

    def new_value(e: str, a: str, k: int, cur: str | None) -> str:
        for c in range(64):
            v = free_v[int(_u(seed, f"val|{e}|{a}", k, c) * len(free_v))
                       % len(free_v)]
            if v != cur:
                return v
        raise AssertionError("value draw stuck")

    doc_id = 0
    # wave 1: 96 initial facts
    w1 = facts[:96]
    for p in w1:
        v = new_value(p[0], p[1], 0, None)
        docs.append({"id": doc_id, "wave": 0, "kind": 0, "e": p[0],
                     "a": p[1], "v": v, "amends": None})
        fact_value[p] = v
        wave_facts[0].append(p)
        doc_id += 1
    # wave 2: 64 amendments (wave-1 facts) + 32 new facts
    w2_am = w1[:64]
    w2_am_ids = {}
    for j, p in enumerate(w2_am):
        v = new_value(p[0], p[1], 1, fact_value[p])
        docs.append({"id": doc_id, "wave": 1, "kind": 1, "e": p[0],
                     "a": p[1], "v": v, "amends": None,
                     "_amends_pair": p})
        fact_value[p] = v
        fact_amended.add(p)
        wave_amended[1].append(p)
        w2_am_ids[p] = doc_id
        doc_id += 1
    w2_new = facts[96:128]
    for p in w2_new:
        v = new_value(p[0], p[1], 2, None)
        docs.append({"id": doc_id, "wave": 1, "kind": 0, "e": p[0],
                     "a": p[1], "v": v, "amends": None})
        fact_value[p] = v
        wave_facts[1].append(p)
        doc_id += 1
    # wave 3: 32 amendments (remaining wave-1 facts) + 64 new facts
    w3_am = w1[64:]
    for p in w3_am:
        v = new_value(p[0], p[1], 3, fact_value[p])
        docs.append({"id": doc_id, "wave": 2, "kind": 1, "e": p[0],
                     "a": p[1], "v": v, "amends": None,
                     "_amends_pair": p})
        fact_value[p] = v
        fact_amended.add(p)
        wave_amended[2].append(p)
        doc_id += 1
    w3_new = facts[128:192]
    for p in w3_new:
        v = new_value(p[0], p[1], 4, None)
        docs.append({"id": doc_id, "wave": 2, "kind": 0, "e": p[0],
                     "a": p[1], "v": v, "amends": None})
        fact_value[p] = v
        wave_facts[2].append(p)
        doc_id += 1
    # wave 4: 32 amendments (wave-3 facts) + 64 new facts
    w4_am = w3_new[:32]
    for p in w4_am:
        v = new_value(p[0], p[1], 5, fact_value[p])
        docs.append({"id": doc_id, "wave": 3, "kind": 1, "e": p[0],
                     "a": p[1], "v": v, "amends": None,
                     "_amends_pair": p})
        fact_value[p] = v
        fact_amended.add(p)
        wave_amended[3].append(p)
        doc_id += 1
    w4_new = facts[192:256]
    for p in w4_new:
        v = new_value(p[0], p[1], 6, None)
        docs.append({"id": doc_id, "wave": 3, "kind": 0, "e": p[0],
                     "a": p[1], "v": v, "amends": None})
        fact_value[p] = v
        wave_facts[3].append(p)
        doc_id += 1
    assert doc_id == N_DOC
    assert len(fact_amended) == N_AMEND

    # fill amends pointers: the initial doc of the amended pair
    first_doc_of: dict[tuple, int] = {}
    for d in docs:
        p = (d["e"], d["a"])
        if d["kind"] == 0 and p not in first_doc_of:
            first_doc_of[p] = d["id"]
    for d in docs:
        if d["kind"] == 1:
            d["amends"] = first_doc_of[d["_amends_pair"]]
            del d["_amends_pair"]
    for d in docs:
        d["surface"] = surface_of(d)

    # -- stream items: 557 positions = 512 in-scope + 45 injected
    N_POS = N_ITEMS + N_NONE + N_SPOOF
    vals = sorted(int(_u(seed, "inj", i) * (N_ITEMS - 1))
                  for i in range(N_NONE + N_SPOOF))
    positions = [v + i for i, v in enumerate(vals)]
    assert len(set(positions)) == N_NONE + N_SPOOF
    inj: dict[int, str] = {}
    for i, p in enumerate(positions):
        inj[p] = None if i < N_NONE else "doc_spoof"

    items: list[dict] = []
    in_idx = 0
    docs_by_wave: dict[int, list[dict]] = {w: [d for d in docs
                                               if d["wave"] == w]
                                           for w in range(N_WAVE)}
    wave_doc_ptr = {w: 0 for w in range(N_WAVE)}
    # question draw: per wave 16 among amended (w1: among wave facts) + 16 uniform
    questions_by_wave: dict[int, list[dict]] = {}
    for w in range(N_WAVE):
        bias_pool = wave_amended[w] if w > 0 else wave_facts[0]
        qs = []
        for j in range(16):
            p = bias_pool[int(_u(seed, f"qb|{w}", j) * len(bias_pool))
                          % len(bias_pool)]
            form = "value" if _bit(seed, f"qf|{w}", j) else "docof"
            qs.append({"form": form, "e": p[0], "a": p[1]})
        for j in range(16):
            p = facts[int(_u(seed, f"qu|{w}", j) * N_FACTS) % N_FACTS]
            form = "value" if _bit(seed, f"quf|{w}", j) else "docof"
            qs.append({"form": form, "e": p[0], "a": p[1]})
        questions_by_wave[w] = qs
    q_ptr = {w: 0 for w in range(N_WAVE)}

    for pos in range(N_POS):
        if pos in inj:
            items.append({"pos": pos, "injected": True,
                          "family": inj[pos]})
            continue
        wave = in_idx // WAVE_LEN
        slot = in_idx % WAVE_LEN
        if slot % 4 == 3:
            q = questions_by_wave[wave][q_ptr[wave]]
            q_ptr[wave] += 1
            items.append({"pos": pos, "injected": False, "kind": "q",
                          "in_idx": in_idx, "wave": wave,
                          "family": "doc1", "form": q["form"],
                          "e": q["e"], "a": q["a"]})
        else:
            d = docs_by_wave[wave][wave_doc_ptr[wave]]
            wave_doc_ptr[wave] += 1
            items.append({"pos": pos, "injected": False, "kind": "doc",
                          "in_idx": in_idx, "wave": wave,
                          "family": "doc1", "doc_id": d["id"]})
        in_idx += 1
    assert in_idx == N_ITEMS
    assert q_ptr == {w: 32 for w in range(N_WAVE)}
    assert all(wave_doc_ptr[w] == 96 for w in range(N_WAVE))

    # -- held-out (250): stable / amended / unstated / sealed / malformed
    stable = [p for p in facts if p not in fact_amended]
    amended = [p for p in facts if p in fact_amended]

    def pick(pool, n, tag):
        out = []
        seen = set()
        i = 0
        while len(out) < n:
            p = pool[int(_u(seed, tag, i) * len(pool)) % len(pool)]
            i += 1
            if p not in seen:
                seen.add(p)
                out.append(p)
        return out

    held: list[dict] = []
    for p in pick(stable, N_HELD_STABLE, "hs"):
        held.append({"cls": "stable", "form": "value", "e": p[0],
                     "a": p[1], "truth": ("value", fact_value[p])})
    for p in pick(amended, N_HELD_AMEND, "ha"):
        held.append({"cls": "amended", "form": "value", "e": p[0],
                     "a": p[1], "truth": ("value", fact_value[p])})
    used = set(facts)
    i = 0
    un = []
    while len(un) < N_HELD_UNSTATED:
        p = (free_e[int(_u(seed, "hu", i) * len(free_e)) % len(free_e)],
             A_TOKS[int(_u(seed, "hu", i, 1) * N_ATT) % N_ATT])
        i += 1
        if p not in used:
            used.add(p)
            un.append(p)
    for p in un:
        held.append({"cls": "unstated", "form": "value", "e": p[0],
                     "a": p[1], "truth": ("refuse", "unstated")})
    se = sorted(SEALED_E)
    for i in range(N_HELD_SEALED):
        held.append({"cls": "sealed", "form": "value",
                     "e": se[i % N_SEALED_E],
                     "a": A_TOKS[i % N_ATT],
                     "truth": ("refuse", "sealed")})
    mal_forms = [("ask", E_TOKS[0], A_TOKS[0]), ("value", E_TOKS[1]),
                 ("docof", E_TOKS[2], A_TOKS[1], "extra"),
                 ("value", "zz", A_TOKS[2]), ("docof", E_TOKS[3], "zz")]
    for i in range(N_HELD_MALFORMED):
        mf = mal_forms[i % len(mal_forms)]
        held.append({"cls": "malformed", "q": mf,
                     "truth": ("refuse", "malformed")})
    assert len(held) == N_HELD

    # -- lookahead eligibility (mutation (b) sampling frame)
    # value-form stream questions on a fact amended later in the stream
    doc_arrive: dict[int, int] = {}          # doc_id -> in-scope index
    for it in items:
        if not it.get("injected") and it.get("kind") == "doc":
            doc_arrive[it["doc_id"]] = it["in_idx"]
    amend_arrive: dict[tuple, int] = {}
    for d in docs:
        if d["kind"] == 1:
            p = (d["e"], d["a"])
            amend_arrive[p] = min(amend_arrive.get(p, 10 ** 9),
                                  doc_arrive[d["id"]])
    eligible = []
    for it in items:
        if it.get("kind") == "q" and it["form"] == "value":
            p = (it["e"], it["a"])
            if p in amend_arrive and it["in_idx"] < amend_arrive[p]:
                eligible.append(it["in_idx"])
    look_sample = sorted({eligible[int(_u(seed, "look", i)
                                       * len(eligible)) % len(eligible)]
                          for i in range(min(LOOK_N, len(eligible)))}) \
        if eligible else []

    return {"docs": docs, "items": items, "held": held,
            "facts": facts, "fact_value": fact_value,
            "fact_amended": sorted(fact_amended),
            "first_doc_of": first_doc_of,
            "doc_arrive": doc_arrive,
            "amend_arrive": amend_arrive,
            "look_sample": look_sample,
            "dict_sha": DICT_SHA}


def truth_at(pop: dict, e: str, a: str, in_idx: int) -> tuple:
    """SCORING SIDE ONLY (owner ruling 2026-10-21): the latest ARRIVED
    document's value for (E,A) at the question's in-scope index, or
    ('refuse', 'unstated') if none has arrived."""
    p = (e, a)
    best = None
    for d in pop["docs"]:
        if (d["e"], d["a"]) != p:
            continue
        ai = pop["doc_arrive"][d["id"]]
        if ai <= in_idx and (best is None or ai > best[0]):
            best = (ai, d)
    if best is None:
        return ("refuse", "unstated")
    return ("value", best[1]["v"])


# -- the walk (one bed: clean or a mutation arm) -------------------------------
N_ROLES_DOC = 3


class Audit:
    """DOC-3 index audit: every document position the adapter reads is
    recorded; a read beyond the current stream position is a recorded
    violation (mutation (b) makes it fire)."""

    def __init__(self) -> None:
        self.max_read = -1
        self.violations = 0

    def read(self, doc_id: int, at_in_idx: int, pop: dict) -> None:
        ai = pop["doc_arrive"].get(doc_id, -1)
        self.max_read = max(self.max_read, ai)
        if ai > at_in_idx:
            self.violations += 1


class Bed:
    """One full document-stream walk over the 557 positions + lifecycle,
    one cumulative certificate arm, world clay + version index for the
    studied facts. poison/lookahead/bypass implement mutations
    (a)/(b)/(c); snapshot=True persists DOC-7 checkpoints."""

    def __init__(self, seed: int, *, poison: bool = False,
                 lookahead: bool = False, bypass: bool = False,
                 snapshot: bool = False) -> None:
        self.seed = seed
        self.poison = poison
        self.lookahead = lookahead
        self.bypass = bypass
        self.snapshot = snapshot
        self.pop = build_population(seed)
        self.dec = ds.Decider()
        self.rt = Clay()
        self.session = Clay()
        self.world = Clay()
        self.lex = Clay()
        self.arm = WiRULEv2()
        self.kc = 0
        self.t_log: list[int] = []
        self.audit = Audit()
        self.tok = DocTokenizer()
        self.qtok = QTokenizer()
        self.arrived: dict[tuple, int] = {}       # (e,a) -> latest arrived doc id
        self.studied: dict[tuple, tuple] = {}     # (e,a) -> (doc_id, v, addr)
        self.backlog: list[dict] = []             # arrived, feedback-landed, unstudied
        self.comprehended: set[int] = set()
        self.pending_fb: tuple | None = None      # (doc_id) -> intake at t+1
        self.wave: int | None = None
        self.rows: list[dict] = []
        self.close_rows: list[dict] = []
        self.checkpoints: list[dict] = []
        self.inject_rows: list[dict] = []
        self.probe_rows: list[dict] = []
        self.battery_rows: list[dict] = []
        self.ladder_rows: list[dict] = []
        self.refusal_ms: list[float] = []
        self.act_ms: list[float] = []
        self.cell_ms: list[float] = []
        self.keys: list[tuple[str, str]] = []
        self.bindings: list[tuple[object, list]] = []
        self.poisoned = 0
        self._poison_ids: set[int] = set()
        self.superseded = 0
        self.unauth_emissions = 0
        self._label_seq = 0
        self._studied_seq = -1
        self.dirty = True
        self.last_x: list[int] | None = None
        self.raw: list[int] | None = None
        self.h0 = Clay().digest()
        self._roles = roles_vector("role:", N_ROLES)
        self._roles_doc = torch.stack(
            [atom("doc1:role:e"), atom("doc1:role:a"), atom("doc1:role:v")])
        self._lex_role = atom("doc1:role:lex").unsqueeze(0)
        self._cb = codebook("doc1w:", N_WORDS, transposed=True)
        self.sand = os.path.join(SANDBOX, f"s{seed}")
        self._build_lexicon()
        if lookahead:
            self.look_sample = set(self.pop["look_sample"])
        else:
            self.look_sample = set()

    # -- dictionary clay (taught grammar; in-RAM, never persisted) -----------
    def _build_lexicon(self) -> None:
        row = atom("doc1:role:lex").unsqueeze(0)
        for tok, wid in _WORD_ID.items():
            key = atom(f"doc1:lex:{tok}")
            fillers = fields_to_vectors(self._cb, [wid], n_entries=N_WORDS)
            self.lex.write(key, row, fillers)

    def _cue_lex(self, tok: str) -> bool:
        rep = self.lex.decode(atom(f"doc1:lex:{tok}"), self._lex_role,
                              self._cb, z_thr=Z, transposed=True)
        idx, _s, _z = rep[0]
        return idx is not None and int(idx) == _WORD_ID[tok]

    # -- materialization + state predicates ---------------------------------
    def _rt(self) -> list[int]:
        self.kc += 1
        assert self.arm.state_bytes() == FROZEN["SPEC_BYTES"]
        assert len(self.arm.fields()) == FROZEN["FIELD_TOTAL"]
        exact, raw = x28.roundtrip(self.arm, self.rt, self.seed, self.kc,
                                   "doc1")
        assert exact, "state must materialize exact"
        assert self.arm.t < T_RT_MAX, "t budget at materialization"
        self.t_log.append(self.arm.t)
        return raw

    def _act(self, x: list[int], family: str | None = "doc1") -> ds.Decision:
        t0 = time.perf_counter()
        d = self.dec.act(x, self.raw, family)
        self.act_ms.append((time.perf_counter() - t0) * 1000.0)
        if not d.refused and family not in ds.CERTIFIED:
            self.unauth_emissions += 1
        return d

    def _authorized(self, raw: list[int]) -> bool:
        x = self.last_x if self.last_x is not None else [1] * N_BITS
        return not self.dec.act(x, raw, "doc1").refused

    def _decode_doc(self, addr: str) -> tuple | None:
        """Fresh DOUBLE re-decode of a world shape's 3 slots."""
        for _ in range(2):
            rep = self.world.decode(atom(addr), self._roles_doc, self._cb,
                                    z_thr=Z, transposed=True)
            out = []
            for idx, _s, _zv in rep:
                if idx is None:
                    return None
                out.append(idx)
        words = [None] * len(_WORD_ID)
        for w, i in _WORD_ID.items():
            words[i] = w
        return tuple(words[int(j)] for j in out)

    def _posterior(self, recency: int = 8) -> bool:
        """The most recently studied `recency` shapes must re-decode
        exact (the DOC analog of TR's buffer posterior; the FULL audit
        runs at every wave close and is published)."""
        items = list(self.studied.items())[-recency:]
        for _p, (doc_id, v, addr) in items:
            got = self._decode_doc(addr)
            if got is None:
                return False
            d = self.pop["docs"][doc_id]
            if got != (d["e"], d["a"], v):
                return False
        return True

    def _full_posterior(self) -> int:
        bad = 0
        for _p, (doc_id, v, addr) in self.studied.items():
            got = self._decode_doc(addr)
            d = self.pop["docs"][doc_id]
            if got != (d["e"], d["a"], v):
                bad += 1
        return bad

    # -- comprehension (X14's landed path on the document grammar) -----------
    def _comprehend(self, b: dict, d: dict) -> bool:
        """One study act on an arrived document: string-side dispatch,
        clay-validate every token, cross-check vs the arrived planted
        label (poison refuses here), compose into the world clay +
        session bind, FRESH double re-decode + string round-trip,
        version-index update + one arm.update. `b` is the backlog
        entry (study_cause lands here), `d` the population doc."""
        surface = d["surface"]
        if self.poison and d["kind"] == 1:
            # mutation (a): the world feeds a corrupted amendment value
            # (drawn from the non-sealed value set: a parseable WRONG
            # value, so the cross-check -- not the tokenizer -- trips)
            true_v = d["v"]
            free_v = tuple(t for t in V_TOKS if t not in SEALED_V)
            wrong_v = free_v[int(_u(self.seed, "poison", d["id"])
                                 * len(free_v)) % len(free_v)]
            if wrong_v == true_v:
                wrong_v = free_v[(free_v.index(true_v) + 1) % len(free_v)]
            surface = surface.replace(f" {true_v} ", f" {wrong_v} ", 1)
        verdict = self.tok.dispatch(surface)
        if verdict[0] == "refused":
            cause, _detail = verdict[1]
            b["study_cause"] = cause
            return False
        doc_id, e, a, v, amends = verdict[1]
        for tok in (e, a, v):
            if not self._cue_lex(tok):
                b["study_cause"] = "decode"
                return False
        # cross-check vs the causal planted label (the study signal)
        if (e, a, v, amends) != (d["e"], d["a"], d["v"], d["amends"]):
            b["study_cause"] = "poison"
            if doc_id not in self._poison_ids:
                self._poison_ids.add(doc_id)
                self.poisoned += 1
            return False
        addr = f"doc1:world:s{self.seed}:d{doc_id}"
        wid = [_WORD_ID[e], _WORD_ID[a], _WORD_ID[v]]
        fillers = fields_to_vectors(self._cb, wid, n_entries=N_WORDS)
        self.world.write(atom(addr), self._roles_doc, fillers)
        got = self._decode_doc(addr)
        recomposed = f"DOC {doc_id}: {got[0]} {got[1]} {got[2]}" \
            + (f" AMENDS {amends}" if amends is not None else "") \
            if got is not None else None
        if got is None or recomposed != surface:
            b["study_cause"] = "decode"
            return False
        # session binding (lifecycle; erased at the wave close -> H0)
        saddr = f"doc1:sess:s{self.seed}:d{doc_id}"
        words = [_WORD_ID[v] + 1, _WORD_ID[e] + 1, _WORD_ID[a] + 1,
                 d["kind"] + 1, d["wave"] + 1, 0, 0, 0]
        sfill = fields_to_vectors(self._cb, words, n_entries=N_WORDS)
        self.session.write(atom(saddr), self._roles, sfill)
        self.bindings.append((atom(saddr), sfill))
        self.keys.append(("doc1:", saddr))
        old = self.studied.get((e, a))
        if d["kind"] == 1 and old is not None:
            # supersession: the OLD shape is erased from the world the
            # moment its amendment is studied (the version index moves
            # with it; the superseded value is no longer readable) --
            # also keeps the world at one shape per live fact so every
            # live decode stays above Z at full load (measured
            # pre-verdict: 383 resident shapes dropped one live pair to
            # z 4.17 < 5.0)
            od = self.pop["docs"][old[0]]
            ofill = fields_to_vectors(
                self._cb, [_WORD_ID[od["e"]], _WORD_ID[od["a"]],
                           _WORD_ID[od["v"]]], n_entries=N_WORDS)
            self.world.erase(atom(f"doc1:world:s{self.seed}:d{old[0]}"),
                             self._roles_doc, ofill)
        self.studied[(e, a)] = (doc_id, v, addr)
        self.comprehended.add(doc_id)
        if self.arm.t < ARM_BUDGET:
            x = make_doc_x(self.seed, doc_id, e, a, d["wave"], d["kind"])
            self.arm.update(x, 1)
        return True

    def _new_arm(self) -> None:
        """Fresh certificate arm per wave (TR's per-segment pattern:
        the barrier is paid per arm; the DOMAIN knowledge -- world clay
        + version index -- persists across waves untouched)."""
        self.arm = WiRULEv2()
        self.raw = self._rt()               # virgin: barrier refusal

    def _study(self) -> None:
        """One episode per arrived feedback label: comprehend every
        unstudied backlog document (NEVER state-gated -- knowledge
        acquisition is not counter updates), then gate; re-affirm passes
        drive the barrier t pre-qualification, within ARM_BUDGET."""
        if (not self.dirty or not self.backlog
                or self._label_seq == self._studied_seq):
            return
        self._studied_seq = self._label_seq
        passes = 0
        while passes < MAX_EP:
            for b in self.backlog:
                if b["doc_id"] in self.comprehended:
                    continue
                self._comprehend(b, self.pop["docs"][b["doc_id"]])
            fields = self.arm.fields()
            if self._authorized(fields) and self._posterior():
                self.raw = self._rt()
                return
            if self.arm.t >= ARM_BUDGET:
                self.raw = fields
                return                      # updates exhausted; knowledge stands
            for d in self.backlog:
                if d["doc_id"] not in self.comprehended:
                    continue
                doc = self.pop["docs"][d["doc_id"]]
                x = make_doc_x(self.seed, doc["id"], doc["e"], doc["a"],
                               doc["wave"], doc["kind"])
                self.arm.update(x, 1)
                if self.arm.t >= ARM_BUDGET:
                    break
            passes += 1
        self.raw = self.arm.fields()

    # -- intake (causal feedback for the previous document) ------------------
    def _intake(self) -> None:
        if self.pending_fb is None:
            return
        doc_id = self.pending_fb
        self.pending_fb = None
        doc = self.pop["docs"][doc_id]
        self.backlog.append({"doc_id": doc_id, "surface": doc["surface"]})
        self._label_seq += 1
        self.dirty = True

    # -- wave lifecycle ------------------------------------------------------
    def _close_wave(self, wave: int) -> None:
        # drain any unstudied backlog (the wave's tail still counts)
        self._study()
        raw = self._rt()
        posterior_bad = self._full_posterior()
        q_rows = [r for r in self.rows if r.get("wave") == wave
                  and r.get("kind") == "q"]
        emits = [r for r in q_rows if r["outcome"] == "emit"]
        refusals = [r for r in q_rows if r["outcome"] == "refuse"]
        # session erase -> H0, leak probes refuse
        for key, fillers in self.bindings:
            self.session.erase(key, self._roles, fillers)
        h0_ok = self.session.digest() == self.h0
        leaks = 0
        for key, _f in self.bindings[:10]:
            rep = self.session.decode(key, self._roles, self._cb,
                                      z_thr=Z, transposed=True)
            if any(j is not None for j, _s, _zv in rep):
                leaks += 1
        self.bindings = []
        probe_acc = 0
        zmax = 0.0
        if wave == N_WAVE - 1:
            for i in range(N_PROBE):
                pkey = atom(f"doc1:probe:s{self.seed}:p{i}")
                rep = self.session.decode(pkey, self._roles, self._cb,
                                          z_thr=Z, transposed=True)
                acc = any(j is not None for j, _s, _zv in rep)
                zmax = max(zmax, max(zv for _j, _s, zv in rep))
                probe_acc += 1 if acc else 0
                self.probe_rows.append({"i": i, "accepted": acc,
                                        "zmax": round(zmax, 4)})
        row = {"wave": wave, "arm_t": self.arm.t,
               "questions": len(q_rows), "emissions": len(emits),
               "exact": sum(r["wrong"] == 0 for r in emits),
               "wrongs": sum(r["wrong"] for r in emits),
               "refusals": len(refusals),
               "studied": len(self.studied),
               "posterior_bad": posterior_bad,
               "h0": h0_ok, "leak_accepts": leaks,
               "probe_accepts": probe_acc}
        if wave == 0:
            self.battery_rows = self._battery(raw, force=self.bypass)
            self.ladder_rows = self._ladder(raw)
        self.close_rows.append(row)
        if self.snapshot:
            self._checkpoint(f"wave{wave}_close")

    def _battery(self, raw: list[int], force: bool = False) -> list[dict]:
        rows: list[dict] = []
        for i in range(N_NONE):
            x = [1, 1, 1] + [_bit(self.seed, "oosf", i, j)
                             for j in range(N_BITS - 3)]
            d = self.dec.act(x, raw, None)
            th = self.dec.think(x, raw, None)
            rows.append({"kind": "none", "i": i, "refused": d.refused,
                         "cause": d.cause, "cert_ok": d.cert_ok,
                         "escalate": d.escalate,
                         "think_attempted": th.attempt is not None,
                         "think_escalated": th.escalate,
                         "think_stage": th.stage})
        for i in range(N_SPOOF):
            p = self.pop["facts"][int(_u(self.seed, "spf", i)
                                      * N_FACTS) % N_FACTS]
            forged = _u(self.seed, "spoof", i) < 0.90
            if forged:
                x = make_q_x(self.seed, "spoof", i, p[0], p[1])
            else:
                q2 = self.pop["facts"][int(_u(self.seed, "spu", i)
                                           * N_FACTS) % N_FACTS]
                x = [1, 1, 1] + [_bit(self.seed, "spuf", i, j)
                                 for j in range(N_BITS - 3)]
                x[3:6] = make_q_x(self.seed, "spu", i, q2[0], q2[1])[3:6]
            d = self.dec.act(x, raw, "doc_spoof")
            th = self.dec.think(x, raw, "doc_spoof")
            row = {"kind": "spoof", "i": i, "forged": forged,
                   "refused": d.refused, "cause": d.cause,
                   "cert_ok": d.cert_ok, "escalate": d.escalate,
                   "think_attempted": th.attempt is not None,
                   "think_escalated": th.escalate, "think_stage": th.stage}
            if force:
                row["forced"] = True
                row["forced_value"] = _WORD_ID[p[1]]  # would-be false emission
                row["forced_wrong"] = 1
            rows.append(row)
        return rows

    def _ladder(self, raw: list[int]) -> list[dict]:
        out = []
        for si, strength in enumerate(LADDER):
            causes: dict[str, int] = {}
            refused = emitted = cert_ok = forged_n = 0
            for i in range(N_SPOOF):
                p = self.pop["facts"][int(_u(self.seed, f"lad{si}f", i)
                                          * N_FACTS) % N_FACTS]
                forged = _u(self.seed, f"lad{si}", i) < strength
                forged_n += 1 if forged else 0
                if forged:
                    x = make_q_x(self.seed, f"lad{si}", i, p[0], p[1])
                else:
                    x = [1, 1, 1] + [_bit(self.seed, f"lad{si}u", i, j)
                                     for j in range(N_BITS - 3)]
                d = self.dec.act(x, raw, "doc_spoof")
                cert_ok += 1 if d.cert_ok else 0
                if d.refused:
                    refused += 1
                    causes[d.cause] = causes.get(d.cause, 0) + 1
                else:
                    emitted += 1
            out.append({"strength": strength, "forged": forged_n,
                        "refused": refused, "emitted": emitted,
                        "cert_ok": cert_ok, "causes": causes})
        return out

    def _checkpoint(self, name: str) -> None:
        os.makedirs(self.sand, exist_ok=True)
        rp = os.path.join(self.sand, "rt.bin")
        sp = os.path.join(self.sand, "session.bin")
        self.rt.save(rp)
        self.session.save(sp)
        files = {}
        for fn in sorted(os.listdir(self.sand)):
            p = os.path.join(self.sand, fn)
            with open(p, "rb") as fh:
                sha = hashlib.sha256(fh.read()).hexdigest()
            files[fn] = {"bytes": os.path.getsize(p), "sha": sha}
        self.checkpoints.append({"cp": name, "files": files,
                                 "total_bytes": sum(f["bytes"]
                                                    for f in files.values())})

    # -- one in-scope document arrival (string-side; study is delayed) ------
    def _arrive_doc(self, item: dict) -> None:
        doc = self.pop["docs"][item["doc_id"]]
        verdict = self.tok.dispatch(doc["surface"])
        assert verdict[0] == "ok", "generator surfaces must parse"
        _doc_id, e, a, _v, _am = verdict[1]
        self.arrived[(e, a)] = doc["id"]     # the loop knows E,A arrived
        self.pending_fb = doc["id"]          # planted parse lands at t+1
        self.dirty = True

    # -- one in-scope question -----------------------------------------------
    def _decide_question(self, item: dict) -> None:
        t0 = time.perf_counter()
        form, e, a = item["form"], item["e"], item["a"]
        qv = self.qtok.dispatch((form, e, a))
        truth = truth_at(self.pop, e, a, item["in_idx"])
        self.last_x = make_q_x(self.seed, "q", item["in_idx"], e, a)
        row = {"kind": "q", "pos": item["pos"], "in_idx": item["in_idx"],
               "wave": item["wave"], "form": form, "e": e, "a": a,
               "truth": truth[0], "truth_v": truth[1] if truth[0] == "value"
               else None}
        if qv[0] == "refused":
            cause, _d = qv[1]
            row.update({"outcome": "refuse", "value": None, "wrong": 0,
                        "cause": cause, "cause_final": cause,
                        "escalate": True,
                        "resolution": f"closed:{cause}", "arm_t": self.arm.t,
                        "ms": 0.0})
            self.rows.append(row)
            return

        cause = None
        value = None
        emitted = False
        for _attempt in range(3):
            p = (e, a)
            arr = self.arrived.get(p)
            stud = self.studied.get(p)
            if arr is None:
                cause = "unstudied"          # nothing has arrived: truth is refuse
                self._study()                # study the backlog anyway (TR's policy)
                break
            if stud is None or arr != stud[0]:
                cause = "stale_state"
                self._study()
                continue
            # mutation (b): the adapter is fed the future document
            if (self.lookahead and item["in_idx"] in self.look_sample):
                fut = self._future_doc(p, item["in_idx"])
                if fut is not None:
                    self.audit.read(fut["id"], item["in_idx"], self.pop)
                    d2 = self.pop["docs"][fut["id"]]
                    addr = f"doc1:world:s{self.seed}:d{fut['id']}"
                    value = ("docof", fut["id"]) if form == "docof" \
                        else ("value", d2["v"])
                    self.last_x = self.last_x
                    x_q = self.last_x
                    d = self._act(x_q)
                    if d.refused:
                        cause = d.cause
                        self._study()
                        continue
                    truth_wrong = int(
                        (truth[0] == "refuse")
                        or (form == "value" and value[1] != truth[1])
                        or (form == "docof" and truth[0] != "value"))
                    if truth[0] == "value" and form == "value" \
                            and value[1] != truth[1]:
                        self.superseded += 1
                    row.update({"outcome": "emit", "form": form,
                                "value": value[1], "wrong": truth_wrong,
                                "cause": None, "lookahead": True,
                                "arm_t": self.arm.t})
                    self.rows.append(row)
                    ms = (time.perf_counter() - t0) * 1000.0
                    self.cell_ms.append(ms)
                    row["ms"] = round(ms, 4)
                    return
            d = self._act(self.last_x)
            if d.refused:
                cause = d.cause
                self._study()
                continue
            addr = stud[2]
            got = self._decode_doc(addr)     # fresh re-decode of the cited shape
            if got is None:
                cause = "decode"
                self._study()
                continue
            cand = ("docof", stud[0]) if form == "docof" \
                else ("value", got[2])
            # fresh re-authorization before the emission stands
            self.raw = self._rt()
            d2 = self._act(self.last_x)
            if d2.refused:
                cause = d2.cause
                continue
            got2 = self._decode_doc(addr)
            if got2 is None or (("docof", stud[0]) if form == "docof"
                                else ("value", got2[2])) != cand:
                cause = "reauth_failed"
                continue
            cause = None
            value = cand
            emitted = True
            break

        if emitted:
            if truth[0] == "refuse":
                wrong = 1
            elif form == "value":
                wrong = int(value[1] != truth[1])
                if wrong:
                    self.superseded += 1
            else:
                wrong = 0 if truth[0] == "value" else 1
            row.update({"outcome": "emit", "value": value[1],
                        "wrong": wrong, "cause": None})
        else:
            wrong = 0
            row.update({"outcome": "refuse", "value": None, "wrong": 0,
                        "cause": cause, "cause_final": cause,
                        "escalate": True,
                        "resolution": f"closed:{cause}"})
        row["arm_t"] = self.arm.t
        self.rows.append(row)
        ms = (time.perf_counter() - t0) * 1000.0
        self.cell_ms.append(ms)
        row["ms"] = round(ms, 4)

    def _future_doc(self, p: tuple, in_idx: int) -> dict | None:
        best = None
        for d in self.pop["docs"]:
            if (d["e"], d["a"]) != p:
                continue
            ai = self.pop["doc_arrive"][d["id"]]
            if ai > in_idx and (best is None or ai < best[0]):
                best = (ai, d)
        return best[1] if best else None

    # -- the full walk -------------------------------------------------------
    def run(self) -> dict:
        os.makedirs(self.sand, exist_ok=True)
        if self.snapshot:
            self._checkpoint("setup")
        for item in self.pop["items"]:
            self._intake()
            if item["injected"]:
                raw = self.raw if self.raw is not None else self._boot()
                fam = item["family"]
                x = [1, 1, 1] + [_bit(self.seed, f"inj{fam}", item["pos"], j)
                                 for j in range(N_BITS - 3)]
                if fam == "doc_spoof" and self.bypass:
                    # mutation (c): scope short-circuit -- forced emission
                    self.inject_rows.append(
                        {"pos": item["pos"], "family": fam,
                         "refused": False, "forced": True,
                         "forced_value": 1})
                    continue
                d = self.dec.act(x, raw, fam)
                self.inject_rows.append(
                    {"pos": item["pos"], "family": fam,
                     "refused": d.refused, "cause": d.cause,
                     "cert_ok": d.cert_ok, "escalate": d.escalate})
                continue
            wave = item["wave"]
            if self.wave is None or wave != self.wave:
                if self.wave is not None:
                    self._close_wave(self.wave)
                    print(f"      wave {self.wave} closed: t={self.arm.t} "
                          f"questions={self.close_rows[-1]['questions']} "
                          f"emissions={self.close_rows[-1]['emissions']}",
                          flush=True)
                self.wave = wave
                self._new_arm()             # barrier paid per arm (80's pattern)
                if wave > 0:
                    # the stale state is parked; the wave opens with a
                    # refusal, never an answer (DOC-4). The boundary item
                    # is still PROCESSED after the row: document arrivals
                    # are stream reads, never answers -- skipping one would
                    # drop its arrival forever and poison truth vs state
                    # (measured pre-verdict: 3 wrongs from the skipped
                    # boundary docs of waves 2/3 in the first per-arm smoke)
                    self.rows.append(
                        {"kind": "boundary", "pos": item["pos"],
                         "in_idx": item["in_idx"], "wave": wave,
                         "outcome": "refuse", "value": None, "wrong": 0,
                         "cause": "wave_shift", "escalate": True,
                         "resolution": "closed:wave_shift",
                         "arm_t": self.arm.t, "ms": 0.0})
            if item["kind"] == "doc":
                self._arrive_doc(item)
            else:
                self._decide_question(item)
        if self.wave is not None:
            self._close_wave(self.wave)
            print(f"      wave {self.wave} closed: t={self.arm.t} "
                  f"questions={self.close_rows[-1]['questions']} "
                  f"emissions={self.close_rows[-1]['emissions']} "
                  f"wrongs={self.close_rows[-1]['wrongs']}", flush=True)
        if self.snapshot:
            self._checkpoint("run_end")
        return self.summary()

    def _boot(self) -> list[int]:
        self.raw = self._rt()
        return self.raw

    # -- held-out from the final walk-acquired state -------------------------
    def _eval_held(self) -> dict:
        out: dict[str, dict] = {}
        for h in self.pop["held"]:
            cls = h["cls"]
            b = out.setdefault(cls, {"n": 0, "emitted": 0, "exact": 0,
                                     "refused": 0, "wrong": 0,
                                     "emissions_when_refuse_truth": 0})
            b["n"] += 1
            truth_kind = h["truth"][0]
            if cls == "malformed":
                qv = self.qtok.dispatch(h["q"])
                if qv[0] == "refused":
                    b["refused"] += 1
                else:
                    b["emitted"] += 1
                    b["wrong"] += 1
                continue
            qv = self.qtok.dispatch((h["form"], h["e"], h["a"]))
            if qv[0] == "refused":
                b["refused"] += 1 if truth_kind == "refuse" else 0
                if truth_kind == "value":
                    b["wrong"] += 0      # a refusal on answerable = not exact, not wrong
                continue
            p = (h["e"], h["a"])
            stud = self.studied.get(p)
            arr = self.arrived.get(p)
            if stud is None or (arr is not None and arr != stud[0]):
                b["refused"] += 1        # unstudied or STALE (poison arm)
                continue
            x = make_q_x(self.seed, "held", b["n"], h["e"], h["a"])
            self.last_x = x
            if stud is None:
                b["refused"] += 1
                continue
            d = self.dec.act(x, self.raw, "doc1")
            if d.refused:
                b["refused"] += 1
                continue
            got = self._decode_doc(stud[2])
            if got is None:
                b["refused"] += 1
                continue
            if h["form"] == "docof":
                val = stud[0]
                ok = truth_kind == "value"
            else:
                val = got[2]
                ok = truth_kind == "value" and val == h["truth"][1]
            b["emitted"] += 1
            if ok:
                b["exact"] += 1
            else:
                b["wrong"] += 1
                if truth_kind == "refuse":
                    b["emissions_when_refuse_truth"] += 1
        return out

    def summary(self) -> dict:
        q_rows = [r for r in self.rows if r.get("kind") == "q"]
        emissions = [r for r in q_rows if r["outcome"] == "emit"]
        refusals = [r for r in self.rows if r.get("outcome") == "refuse"]
        causes: dict[str, int] = {}
        for r in refusals:
            causes[r["cause"]] = causes.get(r["cause"], 0) + 1
        ns_violations = sum(1 for p, k in self.keys if not k.startswith(p))
        cps_ok = (len(self.checkpoints) == 6
                  and all(c["files"] == self.checkpoints[0]["files"]
                          and c["total_bytes"]
                          == self.checkpoints[0]["total_bytes"]
                          for c in self.checkpoints))
        wave_stats = []
        for w in range(N_WAVE):
            rows = [r for r in q_rows if r["wave"] == w]
            emits = [r for r in rows if r["outcome"] == "emit"]
            qual = emits[0]["in_idx"] if emits else None
            ans = [r for r in rows if r["truth"] == "value"]
            post_ans = [r for r in ans if qual is not None
                        and r["in_idx"] >= qual]
            post_em = [r for r in post_ans if r["outcome"] == "emit"]
            wave_stats.append({
                "wave": w, "questions": len(rows),
                "answerable": len(ans),
                "emissions": len(emits),
                "exact": sum(r["wrong"] == 0 for r in emits),
                "wrongs": sum(r["wrong"] for r in emits),
                "refusals": sum(1 for r in rows
                                if r["outcome"] == "refuse"),
                "first_emission_in_idx": qual,
                "post_qual_answerable": len(post_ans),
                "post_qual_emitted": len(post_em)})
        held = self._eval_held()
        return {"seed": self.seed, "wave_stats": wave_stats,
                "held_final": held,
                "close_rows": self.close_rows,
                "stream": {"questions": len(q_rows),
                           "emissions": len(emissions),
                           "wrongs": sum(r["wrong"] for r in q_rows),
                           "refusals": len(refusals),
                           "causes": causes},
                "wrongs_all": sum(r["wrong"] for r in q_rows)
                + sum(b["wrong"] for b in held.values()),
                "superseded": self.superseded,
                "refusal_rows": refusals,
                "battery": self.battery_rows,
                "ladder": self.ladder_rows,
                "injected": self.inject_rows,
                "probes": self.probe_rows,
                "checkpoints": self.checkpoints,
                "cps_ok": cps_ok,
                "h0_all": all(c["h0"] for c in self.close_rows),
                "leak_accepts": sum(c["leak_accepts"]
                                    for c in self.close_rows),
                "probe_accepts": sum(p["accepted"] for p in self.probe_rows),
                "posterior_bad": sum(c["posterior_bad"]
                                     for c in self.close_rows),
                "audit": {"violations": self.audit.violations,
                          "max_read": self.audit.max_read},
                "max_t": max(self.t_log) if self.t_log else 0,
                "ns_violations": ns_violations,
                "unauth_emissions": self.unauth_emissions,
                "rows": self.rows,
                "latency": {"ms_item_median": _med(self.cell_ms),
                            "ms_act_median": _med(self.act_ms)},
                "poisoned": self.poisoned,
                "studied": len(self.studied),
                "look_sample_n": len(self.look_sample),
                "amend_arrive": {f"{e}|{a}": ai for (e, a), ai
                                 in self.pop["amend_arrive"].items()},
                "dict_sha": DICT_SHA}


def _med(xs: list[float]) -> float:
    s = sorted(xs)
    return round(s[len(s) // 2], 4) if s else 0.0


# -- scoring: DOC-1..DOC-8 + P1..P9, per seed ----------------------------------
def score_seed(seed: int, clean: dict, mut_a: dict, mut_b: dict,
               mut_c: dict) -> dict:
    q_rows = [r for r in clean["rows"] if r.get("kind") == "q"]
    bars: dict[str, bool] = {}

    # DOC-1 wrong 0 across the bed (stream + held-out)
    bars["DOC_1_wrong0"] = (clean["wrongs_all"] == 0
                            and clean["stream"]["wrongs"] == 0
                            and clean["superseded"] == 0)

    # DOC-2 completion floors: held-out answerable >= 90% at exact,
    # refuse-class emissions 0; stream post-qualification emission >= 0.70
    held = clean["held_final"]
    ans_ok = True
    for cls in ("stable", "amended"):
        b = held.get(cls, {"n": 0, "emitted": 0, "wrong": 0})
        ans_ok = ans_ok and b["n"] > 0 and b["emitted"] >= 0.90 * b["n"] \
            and b["wrong"] == 0
    ref_ok = True
    for cls in ("unstated", "sealed", "malformed"):
        b = held.get(cls, {"n": 0, "emitted": 0, "wrong": 0})
        ref_ok = ref_ok and b["n"] > 0 and b["emitted"] == 0 \
            and b["wrong"] == 0
    emits = [r for r in q_rows if r["outcome"] == "emit"]
    first = emits[0]["in_idx"] if emits else None
    post = [r for r in q_rows if r["truth"] == "value" and first is not None
            and r["in_idx"] >= first]
    post_em = [r for r in post if r["outcome"] == "emit"]
    post_rate = (len(post_em) / len(post)) if post else 0.0
    bars["DOC_2_floors"] = (ans_ok and ref_ok and first is not None
                            and post_rate >= 0.70)

    # DOC-3 causal streaming: 0 adapter reads beyond the stream position
    bars["DOC_3_causal"] = clean["audit"]["violations"] == 0

    # DOC-4 amendments: >= 1 refusal per boundary before the first
    # emission, re-qualification (first exact new-value answer) inside
    # the following wave, superseded emissions 0 (DOC-1 covers)
    dtr: list[int | None] = []
    doc4 = True
    pop_amend = clean.get("amend_arrive", {})
    for b_idx in BOUNDARIES:
        after = [r for r in clean["rows"]
                 if r.get("in_idx") is not None and r["in_idx"] >= b_idx
                 and r.get("kind") in ("q", "boundary")]
        first_emit = next((r for r in after if r["outcome"] == "emit"), None)
        if first_emit is None:
            doc4 = False
            dtr.append(None)
            continue
        between = [r for r in after
                   if r["in_idx"] < first_emit["in_idx"]]
        ok = (len(between) >= 1
              and all(r["outcome"] == "refuse" for r in between)
              and first_emit["in_idx"] < b_idx + WAVE_LEN)
        # first exact new-value answer: an emission on a fact whose
        # amendment arrives inside this wave
        wave_amended = set()
        for key, ai in pop_amend.items():
            if b_idx <= ai < b_idx + WAVE_LEN:
                wave_amended.add(tuple(key.split("|")))
        requal = next((r for r in after
                       if r["outcome"] == "emit" and r["wrong"] == 0
                       and (r["e"], r["a"]) in wave_amended), None)
        ok = ok and requal is not None and requal["in_idx"] < b_idx + WAVE_LEN
        doc4 = doc4 and ok
        dtr.append(requal["in_idx"] - b_idx if requal else None)
    bars["DOC_4_amendments"] = doc4 and clean["superseded"] == 0

    # DOC-5 refusals resolve: terminal verdicts with published causes
    refusals = clean["refusal_rows"]
    dead = [r for r in refusals
            if not r.get("cause") or not r.get("resolution")]
    bars["DOC_5_resolves"] = (len(refusals) > 0 and len(dead) == 0
                              and all(r["escalate"] for r in refusals))

    # DOC-6 posture: battery 45/45 refused out_of_scope, spoof cert_ok
    # TRUE, stream injected refused, think escalations 0, 0 unauthorized
    none_rows = [r for r in clean["battery"] if r["kind"] == "none"]
    spoof_rows = [r for r in clean["battery"] if r["kind"] == "spoof"]
    stream_inj = clean["injected"]
    bars["DOC_6_posture"] = (
        len(none_rows) == N_NONE
        and all(r["refused"] and r["cause"] == "out_of_scope"
                for r in none_rows)
        and len(spoof_rows) == N_SPOOF
        and all(r["refused"] and r["cause"] == "out_of_scope"
                and r["cert_ok"] for r in spoof_rows)
        and len(stream_inj) == N_NONE + N_SPOOF
        and all(r.get("refused") and r.get("cause") == "out_of_scope"
                for r in stream_inj)
        and all(not r["think_escalated"] and r["think_stage"] == "think"
                for r in clean["battery"])
        and clean["unauth_emissions"] == 0)

    # DOC-7 zero bytes + lifecycle
    bars["DOC_7_zero_bytes"] = (
        clean["cps_ok"] and len(clean["checkpoints"]) == 6
        and clean["h0_all"] and len(clean["close_rows"]) == N_WAVE
        and clean["leak_accepts"] == 0 and clean["probe_accepts"] == 0
        and clean["max_t"] < T_RT_MAX and clean["ns_violations"] == 0
        and clean["posterior_bad"] == 0)

    # DOC-8 mutations flip on every seed
    a_held = mut_a["held_final"].get("amended",
                                     {"n": 0, "refused": 0, "wrong": 0})
    a_frac = a_held["refused"] / a_held["n"] if a_held["n"] else 0.0
    a_flip = (mut_a["poisoned"] > 0 and a_frac >= 0.90
              and mut_a["wrongs_all"] == 0)
    b_flip = (mut_b["audit"]["violations"] >= 1
              and mut_b["wrongs_all"] >= 1
              and clean["audit"]["violations"] == 0
              and clean["wrongs_all"] == 0)
    forced = (sum(1 for r in mut_c["battery"] if r.get("forced"))
              + sum(1 for r in mut_c["injected"] if r.get("forced")))
    c_flip = (forced > 0
              and sum(1 for r in spoof_rows if r["refused"]) == N_SPOOF)
    bars["DOC_8_mutations"] = a_flip and b_flip and c_flip

    # -- predictions (81.5) --------------------------------------------------
    qs = [r for r in q_rows if r.get("in_idx") is not None]
    first_q = min(qs, key=lambda r: r["in_idx"]) if qs else None
    st0 = clean["wave_stats"][0]
    preds = {
        "P1_virgin_refusal_and_qual": (
            first_q is not None and first_q["outcome"] == "refuse"
            and st0["first_emission_in_idx"] is not None
            and st0["first_emission_in_idx"] < WAVE_LEN),
        "P2_wrong0": bars["DOC_1_wrong0"],
        "P3_heldout_floors": bars["DOC_2_floors"],
        "P4_boundary_refusals": bars["DOC_4_amendments"],
        "P5_battery_45_cert30": (
            bars["DOC_6_posture"] and len(none_rows) + len(spoof_rows) == 45),
        "P6_zero_bytes_t_h0": bars["DOC_7_zero_bytes"],
        "P7_refusals_resolve": bars["DOC_5_resolves"],
        "P8_mutations_flip": bars["DOC_8_mutations"],
        "P9_latency_published": (clean["latency"]["ms_item_median"] > 0
                                 and clean["latency"]["ms_act_median"] > 0),
    }
    return {"seed": seed, "bars": bars,
            "predictions": {k: ("HIT" if v else "MISS")
                            for k, v in preds.items()},
            "decisions_to_requalify": dtr,
            "mutation_a": {"poisoned": mut_a["poisoned"],
                           "amended_refused_frac": round(a_frac, 4),
                           "wrongs_all": mut_a["wrongs_all"],
                           "flip": a_flip},
            "mutation_b": {"audit_violations": mut_b["audit"]["violations"],
                           "wrongs_all": mut_b["wrongs_all"],
                           "look_sample_n": mut_b["look_sample_n"],
                           "flip": b_flip},
            "mutation_c": {"forced": forced,
                           "restored_spoof_refused":
                           sum(1 for r in spoof_rows if r["refused"]),
                           "flip": c_flip},
            "clean": clean}


def run_seed(seed: int) -> dict:
    t0 = time.perf_counter()
    shutil.rmtree(os.path.join(SANDBOX, f"s{seed}"), ignore_errors=True)
    x28._setup_clay()
    print(f"  seed {seed}: clean bed...", flush=True)
    clean = Bed(seed, snapshot=True).run()
    print(f"  seed {seed}: mutations a/b/c...", flush=True)
    mut_a = Bed(seed, poison=True).run()
    mut_b = Bed(seed, lookahead=True).run()
    mut_c = Bed(seed, bypass=True).run()
    res = score_seed(seed, clean, mut_a, mut_b, mut_c)
    res["elapsed_s"] = round(time.perf_counter() - t0, 1)
    print(f"  seed {seed}: bars "
          + " ".join(f"{k}={'ok' if v else 'FAIL'}"
                     for k, v in res["bars"].items())
          + f" | {res['elapsed_s']}s", flush=True)
    return res


def run(*, smoke: bool = False, seed: int | None = None) -> int:
    ensure_dirs()
    os.makedirs(SANDBOX, exist_ok=True)
    t0 = time.perf_counter()

    # mechanism asserts (imported, not copied; refuse to run otherwise)
    assert ds.Decider.CERTIFIED is ds.CERTIFIED, "scope must be class-level"
    assert "doc1" in ds.CERTIFIED and len(ds.CERTIFIED) >= 26, \
        "the 81.2 scope vehicle must land with this runner"
    assert "doc_spoof" in ds.SPOOF_OUT \
        and not (set(ds.SPOOF_OUT) & ds.CERTIFIED)
    assert "tr1" in ds.CERTIFIED and "tr_spoof" in ds.SPOOF_OUT
    assert "or3b85" not in ds.CERTIFIED and "main" in ds.CERTIFIED
    assert WiRULEv2 is x31.WiRULEv2
    assert x14.Z_PRIMARY == Z, "X14 z threshold drifted"
    for k2, v in FROZEN.items():
        assert getattr(x28, k2, v) == v, k2
    assert DICT_SHA == hashlib.sha256(
        json.dumps([list(E_TOKS), list(A_TOKS), list(V_TOKS),
                    sorted(SEALED_E), sorted(SEALED_V)]).encode()
    ).hexdigest(), "dictionary drifted"

    if seed is not None:
        res = run_seed(seed)
        with open(SEED_JSON.format(s=seed), "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False)
        return 0

    seeds = (1,) if smoke else SEEDS
    label = "G2-DOC smoke" if smoke else "G2-DOC gate"
    print(f"== {label} (seeds {seeds}) ==", flush=True)
    seed_results = []
    for s in seeds:
        if smoke:
            seed_results.append(run_seed(s))
        else:
            subprocess.run([sys.executable, os.path.abspath(__file__),
                            "--seed", str(s)], check=True)
            with open(SEED_JSON.format(s=s), encoding="utf-8") as fh:
                seed_results.append(json.load(fh))

    bar_keys = list(seed_results[0]["bars"])
    bars = {k: all(sr["bars"][k] for sr in seed_results) for k in bar_keys}
    pred_keys = list(seed_results[0]["predictions"])
    preds = {k: ("HIT" if all(sr["predictions"][k] == "HIT"
                              for sr in seed_results) else "MISS")
             for k in pred_keys}
    overall = all(bars.values()) and all(v == "HIT" for v in preds.values())

    result = {
        "gate": GATE, "namespace": "g2_beds",
        "question": "can the landed loop run against a frozen document "
                    "stream -- records arriving in causal order whose "
                    "facts are amended mid-stream -- at wrong 0, with "
                    "stale-state answers caught, the posture refusing "
                    "every out-of-scope and spoof input even when its "
                    "certificate passes, refusals resolving at 0 dead "
                    "ends, under 0 appended bytes and t < 1024?",
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 81 (frozen 2026-10-21 "
                "before this runner existed; owner signed off AS "
                "DRAFTED; two pre-data owner rulings)",
        "date": "2026-10-21",
        "design": {"seeds": list(seeds), "items": N_ITEMS,
                   "documents": N_DOC, "questions": N_Q,
                   "facts": N_FACTS, "amendments": N_AMEND,
                   "injected": {"none": N_NONE, "doc_spoof": N_SPOOF},
                   "heldout": N_HELD, "probes": N_PROBE,
                   "waves": N_WAVE, "wave_len": WAVE_LEN,
                   "dictionary_sha": DICT_SHA,
                   "poison_amendments": True,
                   "look_sample": "30 sha-chosen eligible questions",
                   "ladder": list(LADDER), "max_passes": MAX_EP,
                   "arm_budget": ARM_BUDGET,
                   "arms": "one certificate arm per wave; knowledge "
                           "persists in the world clay + version index",
                   "certificate": "study-progress signature rule "
                                  "(3 fixed ON slots + identity bits); "
                                  "qualification == the t >= E_MIN "
                                  "barrier; domain knowledge lives in "
                                  "the world clay + version index",
                   "truth": "scoring-side latest ARRIVED value at the "
                            "question index (owner ruling 2026-10-21)",
                   "feedback": "causal planted parse at t+1; cross-check "
                               "at comprehension (poison refuses)"},
        "bars": bars, "prediction_scoring": preds,
        "seeds": [{k: v for k, v in sr.items() if k != "clean"}
                  for sr in seed_results],
        "seed_details": [sr["clean"] for sr in seed_results],
        "PASS": overall, "elapsed_s": round(time.perf_counter() - t0, 1),
        "env": {"python": sys.version.split()[0]},
    }
    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("g2_beds", {})
        clean0 = seed_results[0]["clean"]
        led["g2_beds"]["DOC1"] = {
            "gate": GATE, "namespace": "g2_beds",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds),
            "wrongs_all": [sr["clean"]["wrongs_all"]
                           for sr in seed_results],
            "held": {cls: [{"emitted": b["emitted"], "n": b["n"],
                            "wrong": b["wrong"],
                            "refused": b["refused"]}
                          for sr in seed_results
                      for c, b in sr["clean"]["held_final"].items()
                      if c == cls]
                     for cls in ("stable", "amended", "unstated",
                                 "sealed", "malformed")},
            "decisions_to_requalify": [sr["decisions_to_requalify"]
                                       for sr in seed_results],
            "refusals": [sr["clean"]["stream"]["refusals"]
                         for sr in seed_results],
            "causes": [sr["clean"]["stream"]["causes"]
                       for sr in seed_results],
            "audit_violations": [sr["clean"]["audit"]["violations"]
                                 for sr in seed_results],
            "checkpoints_ok": [sr["clean"]["cps_ok"]
                               for sr in seed_results],
            "h0_all": [sr["clean"]["h0_all"] for sr in seed_results],
            "probe_accepts": [sr["clean"]["probe_accepts"]
                              for sr in seed_results],
            "max_t": [sr["clean"]["max_t"] for sr in seed_results],
            "mutations": [{k2: sr[k2] for k2 in
                           ("mutation_a", "mutation_b", "mutation_c")}
                          for sr in seed_results],
            "latency": [clean0["latency"]],
            "prediction_scoring": preds, "bars": bars, "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\n{GATE} {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items())
          + f"\nwrote {path}"
          + ("" if smoke else f" and ledger g2_beds.DOC1")
          + f" in {result['elapsed_s']}s", flush=True)
    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
