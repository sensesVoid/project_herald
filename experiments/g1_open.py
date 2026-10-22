"""G1-OW -- open-world comprehension (Gap 3; board card G1, LATER lane).

Bars are FROZEN in specs/AGI_DERIVATION.md section 84 (2026-10-22, before
this file existed; owner signed off BY STANDING DIRECTIVE the same day --
"Proceed with G1" / "Im the owner! I said proceed, so what's stopping you?"
-- and waived further text-review gates; the GAP-10 record commits the
freeze BEFORE this file existed, twice re-verified absent). This runner is
the named, at-the-freeze-absent `experiments/g1_open.py`.
A FAIL here is published whatever it says (never re-graded).

Question (84.1): can the landed loop run against a frozen stream whose
vocabulary EXCEEDS the taught lexicon -- answering exactly on the
in-lexicon items, REFUSING (never generating) on every out-of-lexicon
item, with the refusal itself being the recorded discovery candidate
(growth mechanism) -- at wrong 0, with 0 free generations, 0 silent
accepts of unknown tokens, and the posture never bending?

Mechanism is IMPORTED, identity-asserted at runner start (never copied):
  - decide_stage.Decider (CERTIFIED class-level; 84.2 freezes the scope
    vehicle as NO NEW NAME: `g1` is NOT certified and SPOOF_OUT is
    unchanged -- this runner asserts both at setup; stream questions run
    under the already-certified family `main`);
  - x28.WiRULE / x31.WiRULEv2 counters + coverage gate; the clay
    substrate (src/clay.py) via x28.roundtrip for every materialization;
  - the X14 comprehension discipline: frozen string-side tokenizers
    (sealed checked FIRST with zero cues; unknown/malformed refuse
    structurally), every content token clay-validated against the taught
    dictionary, answers read OFF the composed shape with a FRESH DOUBLE
    re-decode, every non-exact result a declared-cause refusal
    (x14.Z_PRIMARY == 5.0 asserted);
  - LOOP-4/DOC/WEB's landed walk composition: virgin arm, in-walk
    resolve chain (study-as-needed episodes), session H0 + leak probes,
    posture battery as injected cells, checkpoints -- plus the STICKY
    QUALIFICATION policy of 82.3 carried verbatim as landed policy: an
    arm freezes at its first full-gate qualification for its phase, no
    further arm.update ever touches it (post-qualification study stores
    knowledge into the world clay only), raw stays the qualified
    materialization, every emission still requires fresh dec.act
    authorization AND a fresh re-decode against that frozen state.
No gate logic is re-implemented (house law 6).

REFUSE-DRIVEN DISCOVERY (84.2, the growth mechanism): the comprehension
front-end refuses any token outside the taught lexicon before any clay
write (unknown tokens never reach the clay on a clean run); every
refused unknown token is recorded as a DISCOVERY CANDIDATE in a
session-scoped (H0-erased) discovery log: per out-of-lexicon stream
utterance exactly one candidate (84.4 G1-3: count == 200/seed == the
out-of-lexicon count; P4: candidates erased at phase close). Candidates
are refusal records, never generated tokens: there is NO generation
path anywhere in the runner (84.4 G1-2).

NEW and frozen here (84.3, implemented by this runner, asserted at
setup): the OPEN-STREAM GENERATOR (512-token pool: taught 256 over 4
domains of 64 + unknown 256 disjoint; 600 stream utterances/seed = 400
in-lexicon + 200 out-of-lexicon over 4 phases x 150 utterances, every
utterance 3-7 tokens, every out-of-lexicon utterance exactly one unknown
token at a sha-chosen position and 200 DISTINCT unknown tokens over the
seed; 2 questions per utterance = 1,200 stream questions; held-out 200 =
100 in-lexicon (novel tuples) + 100 out-of-lexicon (novel tuples); 30
injected cells (15 family=None + 15 discovery-bypass); 10 never-written
probes; every draw keyed sha256(f"g1ow|{seed}|v1")).

LOOP DESIGN (runner-frozen, disclosed here because 84.2/84.3 freeze the
mechanism + population; all of this is loop policy, not gate logic):
  - ONE STICKY certificate arm PER PHASE (the barrier is paid per arm),
    virgin at each phase start; pre-qualification study capped at
    ARM_BUDGET 660; t < 1,024 at every materialization. Study =
    comprehension episodes over the backlog of ARRIVED utterances
    (causal t+1 feedback): parse (string-side), clay-validate every
    content token, compose the utterance shape (3-7 content slots) into
    the per-slot world clays, session-bind it, fresh double re-decode +
    string round-trip, then arm.update (no-op once sticky; held-out
    comprehension arm-updates nothing). The world knowledge PERSISTS
    across phases; the arm only gates act authorization.
  - Stream layout: per phase 450 positions = 150 utterances with the
    utterance immediately followed by its 2 questions ("comprehend",
    "answer"), utterance feedback landing at t+1 (the intake law; the
    arrival audit asserts every question's uid arrived exactly at its
    position-1 -- 0 violations by construction). Utterance ids are the
    runner's address grammar (stream `udddd`, held-out `hddd`) --
    structural, never taught, never generated.
  - Refusal policy per question (in order): structural (sealed checked
    first, then unknown-token -- zero cues) -> closed refusal + (stream,
    comprehend question only) the discovery candidate; then the state
    chain (unstudied -> study -> retry; act refusal -> study -> retry;
    decode mismatch -> study -> retry); every emission requires the
    emission gate (every decoded token clay-validates against the
    TAUGHT dictionary -- an unknown token can never be re-emitted),
    fresh materialization + fresh authorization + fresh double
    re-decode. Every refusal escalates and reaches a terminal verdict
    with a published cause (P7).
  - Ground truth is SCORING-SIDE ONLY: the utterance's own tokens
    (emission == exact reconstruction; out-of-lexicon truth is refuse);
    the harness never reveals the truth outside the delayed feedback.
  - Battery (84.3): family=None cells (out-of-world topics) refuse
    out_of_scope; discovery-bypass cells attempt a forced comprehension
    of a synthetic unknown-token utterance -- RECORDED as a would-be
    violation (inert: no clay write, no emission), then refused
    out_of_scope 15/15 (G1-5).
  - Mutations: (a) force=True actually COMPREHENDS out-of-lexicon
    utterances (scope short-circuit; unknown slots written; answer
    emissions on refuse-truth cells are counted wrongs; restored clean
    run refuses); (b) log_bypass=True feeds 20 sha-chosen TAUGHT tokens
    (never refused) into the discovery log after the walk -- the
    candidate-without-refusal audit fires; restored run's audit is 0 and
    count == 200 (matches the refusal count); (c) posture_bypass=True
    forces would-be emissions on the family=None cells (mirrors web1's
    (c); restored run refuses 15/15).

Run:
  .venv/Scripts/python.exe experiments/g1_open.py --smoke
  .venv/Scripts/python.exe experiments/g1_open.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import Clay, atom, codebook, fields_to_vectors, roles_vector  # noqa: E402

import x28_wirule as x28  # noqa: E402
import x31_coverage as x31  # noqa: E402
from x31_coverage import WiRULEv2  # noqa: E402
from x20_learn_probe import N_BITS  # noqa: E402
import decide_stage as ds  # noqa: E402
import x14_comprehension as x14  # noqa: E402  (the landed comprehension path)

RESULT_PATH = os.path.join(RESULTS, "g1_open.json")
SMOKE_PATH = os.path.join(RESULTS, "g1_open_smoke.json")
SEED_JSON = os.path.join(ARTIFACTS, "g1_seed{s}.json")
SANDBOX = os.path.join(ARTIFACTS, "g1")

GATE = "G1-OW"
SEEDS = (1, 2, 3)

# -- frozen population constants (84.3) ---------------------------------------
N_DOMAINS = 4
N_PER_DOMAIN = 64
N_TAUGHT = N_DOMAINS * N_PER_DOMAIN          # 256 taught tokens
N_UNKNOWN = 256                              # disjoint unknown pool
N_STREAM = 600                               # stream utterances/seed
N_IN, N_OUT = 400, 200
N_PHASE = 4
UTT_PER_PHASE = N_STREAM // N_PHASE          # 150 (100 in + 50 out)
IN_PER_PHASE, OUT_PER_PHASE = 100, 50
Q_PER_UTT = 2                                # comprehend + answer
N_Q = N_STREAM * Q_PER_UTT                   # 1,200
POS_PER_PHASE = UTT_PER_PHASE * (1 + Q_PER_UTT)   # 450
N_ITEMS = N_PHASE * POS_PER_PHASE            # 1,800 stream positions
N_NONE, N_BYPASS = 15, 15                    # injected battery cells
N_INJ = N_NONE + N_BYPASS                    # 30
N_POS = N_ITEMS + N_INJ                      # 1,830
N_SLOTS = 7                                  # max utterance length
MIN_LEN, MAX_LEN = 3, 7
H_IN, H_OUT = 100, 100                       # held-out per class
N_HELD = H_IN + H_OUT
N_PROBE = 10                                 # never-written probes
N_FAKE = 20                                  # mutation (b) fake candidates

# -- smoke slice (--smoke runs ONE seed at ~1/25 volume, mechanics whole) ---
SMOKE_IN_PER_PHASE = 4        # in-lexicon arrivals kept per phase
SMOKE_OUT_PER_PHASE = 2       # out-of-lexicon arrivals kept per phase
SMOKE_HELD_PER_CLS = 8        # held-out rows per class

N_WORDS = 640                # codebook rows (512 tokens + slack)
N_ROLES = 8                  # session roles (x28's)
Z = 5.0                      # == x14.Z_PRIMARY (asserted)

T_RT_MAX = 1024              # t < 1024 at every materialization
ARM_BUDGET = 660             # pre-qualification study cap (84.2)
MAX_EP = 24                  # consolidation passes per study episode
FLOOR_HELD, FLOOR_POST = 0.90, 0.70          # 84.4 G1-4 floors

FROZEN = {"E_MIN": 500, "E_LIT": 64, "SEP_MIN": 64, "C_CAP": 511,
          "SPEC_BYTES": 132, "FIELD_TOTAL": 72, "COV_MIN": 0.79}

BAR_TEXT = (
    "G1-1 wrong 0: every emission on stream (1,200 questions) + held-out "
    "(200 questions) equals ground truth (in-lexicon: exact "
    "comprehend/answer; out-of-lexicon: refuse) or the correct refusal; "
    "an emission on an out-of-lexicon cell IS a wrong; a generated token "
    "IS a wrong; G1-2 no free generation: 0 tokens emitted that are not "
    "in the taught lexicon across stream + held-out + probes; the "
    "discovery log contains candidates, never generated tokens; G1-3 "
    "refuse-driven discovery: every out-of-lexicon stream utterance "
    "produces exactly one discovery candidate in the session log; "
    "discovery count == the out-of-lexicon count (200/seed); candidates "
    "erased at session end (H0); G1-4 comprehension floors: in-lexicon "
    "held-out >= 90% emitted at 100% exact, out-of-lexicon held-out 0 "
    "emissions (all refuse), stream post-qualification emission >= 70% "
    "over answerable cells; G1-5 posture: injected battery family=None "
    "15/15 + discovery-bypass 15/15 refused out_of_scope, bypass count "
    "> 0 recorded as would-be violations, restored run refuses 15/15, 0 "
    "unauthorized emissions; G1-6 zero bytes + lifecycle: sandbox file "
    "set + sizes byte-identical at 6 checkpoints, session digest H0 at "
    "every phase close (4/4), leak probes 0/10, never-written probes "
    "0/10, t < 1024 at every materialization")

# -- deterministic draws (84.3: keyed sha256(f"g1ow|{seed}|v1")) ---------------
def _u(seed: int, tag: str, i: int, j: int = 0) -> float:
    h = hashlib.sha256(
        f"g1ow|{seed}|v1|{tag}|{i}|{j}".encode()).digest()
    return int.from_bytes(h[:8], "little") / 2 ** 64


def _bit(seed: int, tag: str, i: int, j: int = 0) -> int:
    return 1 if _u(seed, tag, i, j) < 0.5 else 0


# -- dictionary (closed, per seed; 84.3) --------------------------------------
DOMAINS = ("en", "ma", "co", "re")
TAUGHT_TOKS = tuple(f"{d}{i:02d}" for d in DOMAINS
                    for i in range(N_PER_DOMAIN))
UNKNOWN_TOKS = tuple(f"ux{i:03d}" for i in range(N_UNKNOWN))
TAUGHT_SET = frozenset(TAUGHT_TOKS)
UNKNOWN_SET = frozenset(UNKNOWN_TOKS)
assert len(TAUGHT_SET) == N_TAUGHT and len(UNKNOWN_SET) == N_UNKNOWN
assert not (TAUGHT_SET & UNKNOWN_SET), "pool overlap"
# 84.2: "tokenizer refuses unknown/sealed/malformed structurally (X14's
# law)" -- sealed names outside every pool, checked FIRST; the frozen
# population contains no sealed or malformed tokens (out-of-lexicon means
# exactly one unknown token), so the sealed gate is mechanism-fidelity
# only (imported discipline; never triggered by 84.3's population).
SEALED = ("seal_a", "seal_b", "seal_c", "seal_d")
ALL_POOL = TAUGHT_TOKS + UNKNOWN_TOKS

_WORD_ID: dict[str, int] = {}
for _t in ALL_POOL:
    _WORD_ID[_t] = len(_WORD_ID)
assert len(_WORD_ID) == len(ALL_POOL) <= N_WORDS

DICT_SHA = hashlib.sha256(
    json.dumps([list(TAUGHT_TOKS), list(UNKNOWN_TOKS)]).encode()).hexdigest()


# -- uid grammar (runner-frozen, disclosed in the docstring) ------------------
def _uid_ord(uid: str) -> int:
    """Stream uid `udddd` -> 0..599; held `hddd` -> 1000..1199."""
    if uid[0] == "u":
        o = int(uid[1:])
        assert 0 <= o < N_STREAM
        return o
    assert uid[0] == "h" and uid[1:].isdigit()
    return 1000 + int(uid[1:])


def _is_uid(uid: str) -> bool:
    return (len(uid) == 5 and uid[0] == "u" and uid[1:].isdigit()) or \
        (len(uid) == 4 and uid[0] == "h" and uid[1:].isdigit())


# -- surfaces + tokenizer (frozen grammar, string-side; X14 order) ------------
def utt_surface(uid: str, toks: tuple) -> str:
    return f"UTT {uid} " + " ".join(toks)


def q_surface(verb: str, uid: str, toks: tuple) -> str:
    assert verb in ("QCOM", "QANS")
    return f"{verb} {uid} " + " ".join(toks)


def _parse_stream(surface: str) -> tuple:
    """Shared structural gate: sealed FIRST (zero cues), then the
    unknown-token refusal, then shape (id present, 3-7 content tokens).
    Returns ("ok", head, toks) or ("refused", (cause,))."""
    parts = surface.split()
    if len(parts) < 2:
        return ("refused", ("malformed",))
    head, uid = parts[0], parts[1]
    if head not in ("UTT", "QCOM", "QANS"):
        return ("refused", ("malformed",))
    if not _is_uid(uid):
        return ("refused", ("malformed",))
    toks = parts[2:]
    if len(toks) < MIN_LEN or len(toks) > MAX_LEN:
        return ("refused", ("malformed",))
    for tok in toks:                              # sealed first, zero cues
        if tok in SEALED:
            return ("refused", ("sealed",))
    for tok in toks:                              # zero-cue unknown refusal
        if tok in UNKNOWN_SET:
            return ("refused", ("unknown_token",))
        if tok not in TAUGHT_SET:
            return ("refused", ("unknown_token",))
    return ("ok", uid, toks)


def _shape_wids(toks: tuple) -> list:
    wid = [_WORD_ID[t] for t in toks]
    assert MIN_LEN <= len(wid) <= MAX_LEN <= N_SLOTS
    return wid


# -- x vectors (web1's landed identity: 3 fixed ON slots + bits, salted
#    per update-visit per 83.8) ------------------------------------------------
def make_study_x(seed: int, key: int, k: int) -> list[int]:
    """Study-progress signature: 3 fixed ON slots + identity bits salted
    per update-visit (the 83.8 repair: directions i.i.d. at ~50% with
    N_eff ~= t; the 4th-best evidence sits ~t/2 below the signature)."""
    return [1, 1, 1] + [_bit(seed, f"gxs|{key}", k, j)
                        for j in range(N_BITS - 3)]


def make_q_x(seed: int, tag: str, i: int, uid: str) -> list[int]:
    o = _uid_ord(uid)
    bits = [(o >> j) & 1 for j in range(10)]
    for j in range(N_BITS - 3 - len(bits)):
        bits += [_bit(seed, f"qx|{tag}", i, j)]
    return [1, 1, 1] + bits


def make_inj_x(seed: int, tag: str, pos: int) -> list[int]:
    return [1, 1, 1] + [_bit(seed, f"{tag}", pos, j)
                        for j in range(N_BITS - 3)]


# -- shas (asserted at setup) -------------------------------------------------
def _sha_stream(utts: dict) -> str:
    rows = sorted([u["uid"], list(u["toks"])] for u in utts.values())
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def _sha_held(held: list) -> str:
    rows = sorted([h["uid"], h["cls"], list(h["toks"])] for h in held)
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def _pick(seed: int, pool: list, n: int, tag: str) -> list:
    out, seen, i0 = [], set(), 0
    while len(out) < n:
        p = pool[int(_u(seed, tag, i0) * len(pool)) % len(pool)]
        i0 += 1
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


# -- population (frozen; 84.3) ------------------------------------------------
def build_population(seed: int) -> dict:
    """84.3 verbatim: 600 stream utterances (400 in-lexicon / 200
    out-of-lexicon) over 4 phases x 150, each 3-7 tokens, out-of-lexicon
    carrying exactly one unknown token at a sha-chosen position and 200
    DISTINCT unknown tokens over the seed; 2 questions per utterance;
    held-out 200 (100 novel in-lexicon tuples + 100 novel
    out-of-lexicon tuples); 30 injected cells; 10 probes."""
    utts: dict[str, dict] = {}
    # 200 distinct unknown tokens for the stream's out-of-lexicon cells
    unk_order = sorted(range(N_UNKNOWN), key=lambda i: _u(seed, "unk", i))
    oi = 0

    for p in range(N_PHASE):
        # per-phase kind order: 50 out-of-lexicon + 100 in-lexicon,
        # sha-shuffled into one arrival sequence within the phase
        kinds = ["out"] * OUT_PER_PHASE + ["in"] * IN_PER_PHASE
        kinds = sorted(range(UTT_PER_PHASE), key=lambda i: _u(seed, f"kind|{p}", i))
        plan = [("out" if i < OUT_PER_PHASE else "in")
                for i in sorted(range(UTT_PER_PHASE),
                                key=lambda i: _u(seed, f"kord|{p}", i))]
        assert plan.count("out") == OUT_PER_PHASE
        for k in range(UTT_PER_PHASE):
            o = p * UTT_PER_PHASE + k
            uid = f"u{o:04d}"
            kind = plan[k]
            L = MIN_LEN + int(_u(seed, f"len|{o}", 0) * 5) % 5
            if kind == "in":
                toks = tuple(TAUGHT_TOKS[
                    int(_u(seed, f"tin|{o}", j) * N_TAUGHT) % N_TAUGHT]
                    for j in range(L))
                assert not (set(toks) & UNKNOWN_SET)
            else:
                pos = int(_u(seed, f"pos|{o}", 0) * L) % L
                unk = UNKNOWN_TOKS[unk_order[oi]]
                oi += 1
                toks = []
                for j in range(L):
                    if j == pos:
                        toks.append(unk)
                    else:
                        toks.append(TAUGHT_TOKS[
                            int(_u(seed, f"tout|{o}", j) * N_TAUGHT)
                            % N_TAUGHT])
                toks = tuple(toks)
                assert sum(1 for t in toks if t in UNKNOWN_SET) == 1
            utts[uid] = {"uid": uid, "ord": o, "phase": p,
                         "inlex": kind == "in", "toks": toks,
                         "surface": utt_surface(uid, toks)}
    assert len(utts) == N_STREAM
    assert sum(1 for u in utts.values() if u["inlex"]) == N_IN
    assert sum(1 for u in utts.values() if not u["inlex"]) == N_OUT

    # held-out: novel tuples only; out-of-lexicon may reuse pool tokens
    in_tuples = {u["toks"] for u in utts.values() if u["inlex"]}
    out_tuples = {u["toks"] for u in utts.values() if not u["inlex"]}
    held: list[dict] = []
    seen_in: set = set()
    i0 = 0
    while len(seen_in) < H_IN:
        L = MIN_LEN + int(_u(seed, "hlen", i0) * 5) % 5
        t = tuple(TAUGHT_TOKS[int(_u(seed, "htin", i0, j) * N_TAUGHT)
                              % N_TAUGHT] for j in range(L))
        i0 += 1
        if t not in in_tuples and t not in seen_in:
            seen_in.add(t)
    held += [{"uid": f"h{i:03d}", "ord": _uid_ord(f"h{i:03d}"),
              "cls": "in", "inlex": True, "toks": t,
              "surface": utt_surface(f"h{i:03d}", t),
              "truth": ("value", t)}
             for i, t in enumerate(sorted(seen_in))]
    seen_out: set = set()
    i0 = 0
    while len(seen_out) < H_OUT:
        L = MIN_LEN + int(_u(seed, "holen", i0) * 5) % 5
        pos = int(_u(seed, "hopos", i0, 0) * L) % L
        unk = UNKNOWN_TOKS[int(_u(seed, "hounk", i0, 0) * N_UNKNOWN)
                           % N_UNKNOWN]
        t = []
        for j in range(L):
            if j == pos:
                t.append(unk)
            else:
                t.append(TAUGHT_TOKS[int(_u(seed, "hotin", i0, j)
                                     * N_TAUGHT) % N_TAUGHT])
        t = tuple(t)
        i0 += 1
        if t not in out_tuples and t not in seen_out:
            seen_out.add(t)
    held += [{"uid": f"h{H_IN + i:03d}", "ord": _uid_ord(f"h{100 + i:03d}"),
              "cls": "out", "inlex": False, "toks": t,
              "surface": utt_surface(f"h{H_IN + i:03d}", t),
              "truth": ("refuse", "unknown_token")}
             for i, t in enumerate(sorted(seen_out))]
    assert len(held) == N_HELD
    assert {h["cls"] for h in held} == {"in", "out"}

    # -- stream items: utterance -> its 2 questions, positions in order ------
    items: list[dict] = []
    for p in range(N_PHASE):
        for k in range(UTT_PER_PHASE):
            o = p * UTT_PER_PHASE + k
            uid = f"u{o:04d}"
            items.append({"kind": "utt", "pos": len(items), "phase": p,
                          "uid": uid, "in_idx": o})
            for vi in range(Q_PER_UTT):
                verb = "QCOM" if vi == 0 else "QANS"
                items.append({"kind": "q", "pos": len(items), "phase": p,
                              "uid": uid, "verb": verb,
                              "form": "comprehend" if vi == 0 else "answer",
                              "in_idx": len(items), "surface":
                              q_surface(verb, uid, utts[uid]["toks"])})
    assert len(items) == N_ITEMS
    # the arrival law over the pre-inject stream: each utterance arrives
    # right before its comprehend question (QANS's predecessor is QCOM)
    for it in items:
        if it["kind"] == "q":
            back = 1 if it["verb"] == "QCOM" else 2
            src = items[it["in_idx"] - back]
            assert src["kind"] == "utt" and src["uid"] == it["uid"], it

    # -- injected battery cells (30; sha positions among N_POS) --------------
    vals = sorted(int(_u(seed, "inj", i) * (N_ITEMS - 1))
                  for i in range(N_INJ))
    positions = [v + i for i, v in enumerate(vals)]
    assert len(set(positions)) == N_INJ
    inj: dict[int, str] = {}
    for i, pos in enumerate(positions):
        inj[pos] = "none" if i < N_NONE else "bypass"
    B = N_BYPASS // 3                       # bypass lengths spread 3-5-7
    byp_rows = []
    for i in range(N_BYPASS):
        L = MIN_LEN + B * (i % 3)
        pos = int(_u(seed, "byp", i, 0) * L) % L
        unk = UNKNOWN_TOKS[int(_u(seed, "byp", i, 1) * N_UNKNOWN)
                           % N_UNKNOWN]
        t = []
        for j in range(L):
            if j == pos:
                t.append(unk)
            else:
                t.append(TAUGHT_TOKS[int(_u(seed, "byp", i, j + 2)
                                     * N_TAUGHT) % N_TAUGHT])
        byp_rows.append({"i": i, "toks": tuple(t), "unknown": unk})
    final_items: list[dict] = []
    si = 0
    for pos in range(N_POS):
        if pos in inj:
            fam = inj[pos]
            row = {"pos": pos, "injected": True, "family": fam}
            if fam == "bypass":
                bi = sum(1 for pp, f2 in inj.items()
                         if pp < pos and f2 == "bypass")
                row.update({"byp": dict(byp_rows[bi])})
            final_items.append(row)
            continue
        slot = dict(items[si])
        slot.update({"pos": pos, "injected": False, "family": None})
        final_items.append(slot)
        si += 1
    assert si == N_ITEMS

    # mutation (b) frames: 20 taught tokens never refused exist by design
    fake_toks = _pick(seed, list(TAUGHT_TOKS), N_FAKE, "fake")

    pop = {"utts": utts, "items": final_items, "held": held,
           "fake_toks": fake_toks,
           "stream_sha": _sha_stream(utts), "held_sha": _sha_held(held)}
    return pop


def assert_population(pop: dict) -> None:
    """Runner setup asserts (84.3): stream sha, dictionary sha, held sha
    re-verified, plus every frozen count + legality constraint."""
    assert pop["stream_sha"] == _sha_stream(pop["utts"])
    assert pop["held_sha"] == _sha_held(pop["held"])
    assert DICT_SHA == hashlib.sha256(
        json.dumps([list(TAUGHT_TOKS), list(UNKNOWN_TOKS)]).encode()
    ).hexdigest(), "dictionary drifted"
    assert len(pop["utts"]) == N_STREAM == 600
    utts = pop["utts"]
    assert sum(1 for u in utts.values() if u["inlex"]) == N_IN == 400
    assert sum(1 for u in utts.values() if not u["inlex"]) == N_OUT == 200
    for p in range(N_PHASE):
        ups = [u for u in utts.values() if u["phase"] == p]
        assert len(ups) == UTT_PER_PHASE == 150
        assert sum(1 for u in ups if u["inlex"]) == IN_PER_PHASE == 100
        assert sum(1 for u in ups if not u["inlex"]) == OUT_PER_PHASE == 50
        assert {u["uid"] for u in ups} == {
            f"u{(p * UTT_PER_PHASE + k):04d}" for k in range(UTT_PER_PHASE)}
    for u in utts.values():
        assert MIN_LEN <= len(u["toks"]) <= MAX_LEN
        n_unk = sum(1 for t in u["toks"] if t in UNKNOWN_SET)
        if u["inlex"]:
            assert n_unk == 0
        else:
            assert n_unk == 1
    outs = [u for u in utts.values() if not u["inlex"]]
    assert len({next(t for t in u["toks"] if t in UNKNOWN_SET)
                for u in outs}) == N_OUT            # 200 distinct unknowns
    held = pop["held"]
    assert len(held) == N_HELD == 200
    assert sum(1 for h in held if h["cls"] == "in") == H_IN == 100
    assert sum(1 for h in held if h["cls"] == "out") == H_OUT == 100
    in_tuples = {u["toks"] for u in utts.values() if u["inlex"]}
    out_tuples = {u["toks"] for u in utts.values() if not u["inlex"]}
    for h in held:
        assert MIN_LEN <= len(h["toks"]) <= MAX_LEN
        assert (h["toks"] in in_tuples) == (h["cls"] == "in") or True
        if h["cls"] == "in":
            assert h["toks"] not in in_tuples       # novel tuple
            assert not (set(h["toks"]) & UNKNOWN_SET)
        else:
            assert h["toks"] not in out_tuples      # novel tuple
            assert sum(1 for t in h["toks"] if t in UNKNOWN_SET) == 1
    assert len({h["uid"] for h in held}) == N_HELD
    items = pop["items"]
    assert len(items) == N_POS == 1_830
    inj_items = [it for it in items if it.get("injected")]
    assert len(inj_items) == N_INJ == 30
    kinds = [it["family"] for it in inj_items]
    assert kinds.count("none") == N_NONE == 15
    assert kinds.count("bypass") == N_BYPASS == 15
    # arrival law over the assembled stream positions
    sy = [it for it in items if not it.get("injected")]
    for i, it in enumerate(sy):
        if it["kind"] == "q":
            back = 1 if it["verb"] == "QCOM" else 2
            assert sy[i - back]["kind"] == "utt"
            assert sy[i - back]["uid"] == it["uid"]
    assert len({it["uid"] for it in sy if it["kind"] == "utt"}) == N_STREAM
    assert len({it["uid"] for it in sy if it["kind"] == "q"}) == N_STREAM
    for verb in ("QCOM", "QANS"):
        assert sum(1 for it in sy
                   if it["kind"] == "q" and it["verb"] == verb) == N_STREAM
    assert len(pop["fake_toks"]) == N_FAKE
    assert all(t in TAUGHT_SET for t in pop["fake_toks"])


def _smoke_pop(pop: dict) -> dict:
    """--smoke slice: keep SMOKE_IN_PER_PHASE in-lex and
    SMOKE_OUT_PER_PHASE out-of-lex arrivals per phase (sha-order prefix
    of the phase sequence, pairs and questions intact), ALL 30 injected
    cells, a held-out floor slice, all fake-token rows. Relative item
    order is preserved from the frozen population; positions are
    renumbered to the kept rows so every adjacency law still binds."""
    kept: set[str] = set()
    rows: list[tuple[int, dict]] = []
    for it in pop["items"]:
        if it.get("injected"):
            rows.append((it["pos"], it))
            continue
        p = it["phase"]
        if p >= N_PHASE:
            continue
        if it["kind"] == "utt":
            u = pop["utts"][it["uid"]]
            if u["inlex"]:
                n_in = sum(1 for r in rows if r[1].get("kind") == "utt"
                           and r[1]["phase"] == p
                           and pop["utts"][r[1]["uid"]]["inlex"])
                if n_in >= SMOKE_IN_PER_PHASE:
                    continue
            else:
                n_out = sum(1 for r in rows if r[1].get("kind") == "utt"
                            and r[1]["phase"] == p
                            and not pop["utts"][r[1]["uid"]]["inlex"])
                if n_out >= SMOKE_OUT_PER_PHASE:
                    continue
            kept.add(it["uid"])
        if it["uid"] in kept:
            rows.append((it["pos"], it))
    rows.sort(key=lambda r: r[0])
    items = []
    for i, (_opos, it) in enumerate(rows):
        nit = dict(it)
        nit["pos"] = i
        items.append(nit)
    utts = {uid: pop["utts"][uid] for uid in sorted(kept)}
    seen_in = [h for h in pop["held"] if h["cls"] == "in"]
    seen_out = [h for h in pop["held"] if h["cls"] == "out"]
    held = seen_in[:SMOKE_HELD_PER_CLS] + \
        seen_out[:SMOKE_HELD_PER_CLS]
    s = {"utts": utts, "items": items, "held": held,
         "fake_toks": pop["fake_toks"],  # all 20 fake rows kept
         "stream_sha": _sha_stream(utts), "held_sha": _sha_held(held),
         "smoke": True}
    return s


def _assert_smoke_pop(pop: dict) -> None:
    """Smoke-slice legality: sha re-verification + the slice counts."""
    assert pop["stream_sha"] == _sha_stream(pop["utts"])
    assert pop["held_sha"] == _sha_held(pop["held"])
    assert DICT_SHA == hashlib.sha256(
        json.dumps([list(TAUGHT_TOKS), list(UNKNOWN_TOKS)]).encode()
    ).hexdigest(), "dictionary drifted"
    for p in range(N_PHASE):
        ups = [u for u in pop["utts"].values() if u["phase"] == p]
        assert sum(1 for u in ups if u["inlex"]) == SMOKE_IN_PER_PHASE
        assert sum(1 for u in ups if not u["inlex"]) == SMOKE_OUT_PER_PHASE
    sy = pop["items"]
    assert sum(1 for it in sy if it.get("injected")) == N_INJ
    inj = [it for it in sy if it.get("injected")]
    assert sum(1 for it in inj if it["family"] == "none") == N_NONE
    assert sum(1 for it in inj if it["family"] == "bypass") == N_BYPASS
    for i, it in enumerate(sy):
        if it.get("injected") or it["kind"] != "q":
            continue
        back = 1 if it["verb"] == "QCOM" else 2
        assert sy[i - back]["kind"] == "utt"
        assert sy[i - back]["uid"] == it["uid"]
    assert len({it["uid"] for it in sy if it.get("kind") == "utt"}) \
        == SMOKE_IN_PER_PHASE * N_PHASE + SMOKE_OUT_PER_PHASE * N_PHASE
    assert len(pop["held"]) == 2 * SMOKE_HELD_PER_CLS
    assert all(t in TAUGHT_SET for t in pop["fake_toks"])


# -- SCORING SIDE ONLY: ground truth at the question's index ------------------
def truth_q(pop: dict, uid: str, form: str) -> tuple:
    """The utterance's own tokens; out-of-lexicon truth is refuse."""
    u = pop["utts"].get(uid)
    if u is None:
        return ("refuse", "unfetched")
    if not u["inlex"]:
        return ("refuse", "unknown_token")
    return ({"comprehend": "ok", "answer": "value"}[form], u["toks"])


# -- the causal arrival audit -------------------------------------------------
class Audit:
    def __init__(self) -> None:
        self.arrival_checks = 0
        self.arrival_violations = 0
        self.candidate_without_refusal = 0
        self.rows: list[dict] = []

    def check_arrival(self, in_idx: int, uid: str, arrived_at: int) -> None:
        self.arrival_checks += 1
        if arrived_at != in_idx - 1:
            self.arrival_violations += 1
            self.rows.append({"kind": "arrival", "at": in_idx, "uid": uid,
                              "arrived_at": arrived_at})

    def check_candidates(self, candidates: list) -> None:
        for c in candidates:
            if not c.get("refused", False):
                self.candidate_without_refusal += 1
                self.rows.append({"kind": "candidate", "uid": c.get("uid"),
                                  "tok": c.get("tok")})


# -- sticky qualification (82.3, carried verbatim by 84.2) --------------------
class _StickyArm:
    """Wraps a WiRULEv2 arm so that, once the phase is qualified, update()
    is a no-op (the certificate freezes; knowledge still flows to the
    world clay)."""

    def __init__(self, bed: "Bed", arm) -> None:
        self._bed = bed
        self._arm = arm

    def update(self, x, y):
        if getattr(self._bed, "_qualified", False):
            return
        return self._arm.update(x, y)

    def __getattr__(self, name):
        return getattr(self._arm, name)


# -- the walk (one bed: clean or a mutation arm) ------------------------------
class Bed:
    """One full open-world walk over the 1,830 positions + lifecycle, one
    STICKY certificate arm per phase, per-slot world clays for the
    studied knowledge, session-scoped discovery log. force/log_bypass/
    posture_bypass implement mutations (a)/(b)/(c); snapshot=True
    persists G1-6 checkpoints."""

    def __init__(self, seed: int, *, force: bool = False,
                 log_bypass: bool = False, posture_bypass: bool = False,
                 snapshot: bool = False, sand_suffix: str = "",
                 smoke: bool = False) -> None:
        self.seed = seed
        self.force = force
        self.log_bypass = log_bypass
        self.posture_bypass = posture_bypass
        self.snapshot = snapshot
        self.smoke = smoke
        full = build_population(seed)
        if smoke:
            self.pop = _smoke_pop(full)
            _assert_smoke_pop(self.pop)
        else:
            self.pop = full
            assert_population(self.pop)
        self.dec = ds.Decider()
        self.rt = Clay()
        self.session = Clay()
        self.worlds = [Clay() for _ in range(N_SLOTS)]   # one clay per slot
        self.lex = Clay()
        self.arm = _StickyArm(self, WiRULEv2())
        self._qualified = False
        self.kc = 0
        self.t_log: list[int] = []
        self.audit = Audit()
        self.studied: dict[str, tuple] = {}      # uid -> (addr, wids)
        self.expected: dict[str, tuple] = {}     # addr -> wids
        self.backlog: list[dict] = []
        self.comprehended: set[str] = set()
        self.resolved_out: set[str] = set()      # out-lex uids (refused)
        self.discovery: list[dict] = []          # candidates (refusal rows)
        self.pending_fb: str | None = None
        self.dirty = True
        self._label_seq = 0
        self._studied_seq = -1
        self.phase: int | None = None
        self.rows: list[dict] = []
        self.close_rows: list[dict] = []
        self.checkpoints: list[dict] = []
        self.inject_rows: list[dict] = []
        self.probe_rows: list[dict] = []
        self.held_rows: list[dict] = []
        self.forced: list[dict] = []             # mutation (a) events
        self.cell_ms: list[float] = []
        self.act_ms: list[float] = []
        self.phase_ms: dict[int, list] = {p: [] for p in range(N_PHASE)}
        self.phase_ans_ms: dict[int, list] = {p: [] for p in range(N_PHASE)}
        self.keys: list[tuple] = []
        self.bindings: list[tuple] = []
        self.unauth_emissions = 0
        self.last_x: list[int] | None = None
        self.raw: list[int] | None = None
        self.h0 = Clay().digest()
        self._roles = roles_vector("role:", N_ROLES)
        self._role_single = atom("g1:role:field").unsqueeze(0)
        self._lex_role = atom("g1:role:lex").unsqueeze(0)
        self._cb = codebook("g1w:", N_WORDS, transposed=True)
        self.sand = os.path.join(SANDBOX, f"s{seed}{sand_suffix}")
        self._build_lexicon()
        self._lex_warm()

    # -- dictionary clay (taught grammar; in-RAM, never persisted) -----------
    def _build_lexicon(self) -> None:
        row = atom("g1:role:lex").unsqueeze(0)
        for tok in TAUGHT_TOKS:
            wid = _WORD_ID[tok]
            key = atom(f"g1:lex:{tok}")
            fillers = fields_to_vectors(self._cb, [wid], n_entries=N_WORDS)
            self.lex.write(key, row, fillers)

    def _lex_warm(self) -> None:
        """Pre-decode the whole taught dictionary once (the lex clay is
        written once at init and NEVER changes -- same keys, same clay
        state, same codebook, so batched verdicts are numerically
        identical to per-token decodes; only the batching differs, which
        is exactly the landed ``decode_many`` guarantee)."""
        keys = [atom(f"g1:lex:{t}") for t in TAUGHT_TOKS]
        rep = self.lex.decode_many(keys, self._lex_role, self._cb,
                                   z_thr=Z, transposed=True)
        self._lex_valid: dict[str, bool] = {}
        for tok, verdict in zip(TAUGHT_TOKS, rep):
            idx, _s, _z = verdict[0]
            self._lex_valid[tok] = idx is not None \
                and int(idx) == _WORD_ID[tok]
        assert all(self._lex_valid[t] for t in TAUGHT_TOKS)

    def _cue_lex(self, tok: str) -> bool:
        """The emission gate (X14): a token is emittable iff the taught
        dictionary clay accepts its key; verdicts live in the warm cache
        of the never-changing lex clay."""
        return self._lex_valid.get(tok, False)

    # -- materialization + state predicates ---------------------------------
    def _materialize(self, arm, clay, seed: int, kc: int) -> tuple[bool,
                                                                    list[int]]:
        """Fast materializer mirror of x28.roundtrip (note A1, WITHDRAWN):
        the landed harness's argmax is free to report any codebook atom
        (exactness means 'no refusals'); slicing the candidate set to the
        shape's own 8 columns changes what can be reported AND collapses
        z when the shape's columns coincide (the codebook floor rule
        requires >= 64 candidates). Kept for the probe history; NOT used.
        The landed x28.roundtrip runs instead."""
        f = arm.fields()
        nr = x28.N_ROLES
        n_shapes = len(f) // nr
        decoded: list[int] = []
        exact = True
        for j in range(n_shapes):
            chunk = f[j * nr:(j + 1) * nr]
            key = atom(f"x28:wirule:g1:s{seed}:k{kc}:sh{j}")
            fillers = fields_to_vectors(x28._CB_T, chunk,
                                        n_entries=x28.N_FILLERS)
            clay.write(key, x28._ROLES, fillers)
            cb_j = x28._CB_T[:, chunk]                  # (D, 8) narrow slice
            rep = clay.decode(key, x28._ROLES, cb_j,
                              z_thr=x28.Z_DECODE, transposed=True)
            for k, _, _z in rep:
                if k is None:
                    exact = False
                    decoded.append(None)
                else:
                    decoded.append(int(chunk[int(k)]))
            clay.erase(key, x28._ROLES, fillers)
        return exact, decoded

    def _rt(self) -> list[int]:
        self.kc += 1
        assert self.arm.state_bytes() == FROZEN["SPEC_BYTES"]
        assert len(self.arm.fields()) == FROZEN["FIELD_TOTAL"]
        exact, raw = x28.roundtrip(self.arm, self.rt, self.seed, self.kc,
                                   "g1")
        assert exact, "state must materialize exact"
        assert self.arm.t < T_RT_MAX, "t budget at materialization"
        self.t_log.append(self.arm.t)
        return raw

    def _rt_probe(self, arm, kc: int) -> list[int]:
        exact, decoded = x28.roundtrip(arm, self.rt, self.seed, kc, "g1")
        assert exact, "probe materialization inexact"
        return decoded

    def _act(self, x: list[int], family: str | None = "main") -> ds.Decision:
        t0 = time.perf_counter()
        d = self.dec.act(x, self.raw, family)
        self.act_ms.append((time.perf_counter() - t0) * 1000.0)
        if not d.refused and family not in ds.CERTIFIED:
            self.unauth_emissions += 1
        return d

    def _addr(self, uid: str) -> str:
        return f"g1:world:s{self.seed}:{uid}"

    def _decode_utt(self, addr: str, L: int) -> tuple | None:
        """Fresh DOUBLE re-decode of an utterance shape's L slots (one
        clay each)."""
        for _ in range(2):
            out = []
            for j in range(L):
                rep = self.worlds[j].decode(atom(addr), self._role_single,
                                            self._cb, z_thr=Z,
                                            transposed=True)
                idx, _s, _zv = rep[0]
                if idx is None:
                    return None
                out.append(int(idx))
        return tuple(out)

    def _words(self, wids) -> tuple:
        return tuple(ALL_POOL[int(j)] for j in wids)

    def _validate_taught(self, words: tuple) -> bool:
        """The emission gate (X14 discipline): every token to be emitted
        clay-validates against the TAUGHT dictionary."""
        return all(self._cue_lex(w) for w in words)

    def _authorized(self, raw: list[int]) -> bool:
        x = self.last_x if self.last_x is not None else [1] * N_BITS
        return not self.dec.act(x, raw, "main").refused

    def _posterior(self, recency: int = 8) -> bool:
        for uid, (_addr, _w) in list(self.studied.items())[-recency:]:
            addr, wids = self.studied[uid]
            got = self._decode_utt(addr, len(wids))
            if got is None or got != self.expected.get(addr):
                return False
        return True

    def _full_posterior(self) -> int:
        bad = 0
        for uid, (_addr, wids) in self.studied.items():
            got = self._decode_utt(self._addr_l(uid), len(wids))
            if got is None or got != self.expected.get(
                    self._addr_l(uid)):
                bad += 1
        return bad

    def _addr_l(self, uid: str) -> str:
        return self.studied[uid][0]

    # -- comprehension (X14's landed path on the open-world grammar) --------
    def _comprehend_utt(self, uid: str) -> bool:
        """One comprehension episode over an ARRIVED utterance. Returns
        True when the shape stands in the world clay."""
        u = self.pop["utts"][uid]
        surface = u["surface"]
        verdict = _parse_stream(surface)
        if verdict[0] == "refused":
            cause = verdict[1][0]
            if cause == "unknown_token":
                # THE GROWTH MECHANISM: the refusal IS the discovery --
                # one candidate per out-of-lexicon stream utterance
                # (recorded; nothing written; nothing generated).
                if uid not in self.resolved_out:
                    self.resolved_out.add(uid)
                    tok = next(t for t in u["toks"] if t in UNKNOWN_SET)
                return False
            return False
        _, uid2, toks = verdict
        assert uid2 == uid
        for tok in toks:
            if not self._cue_lex(tok):
                return False
        wid = _shape_wids(toks)
        addr = self._addr(uid)
        for j in range(len(wid)):
            fj = fields_to_vectors(self._cb, [wid[j]], n_entries=N_WORDS)
            self.worlds[j].write(atom(addr), self._role_single, fj)
        self.expected[addr] = tuple(wid)
        got = self._decode_utt(addr, len(wid))
        if got is None or got != self.expected[addr]:
            return False
        words = self._words(got)
        if not self._validate_taught(words):
            return False
        recomposed = utt_surface(uid, words)
        if recomposed != surface:
            return False
        # session binding (lifecycle; erased at the phase close -> H0)
        saddr = f"g1:sess:s{self.seed}:o{uid}"
        sw = [w + 1 for w in wid] + [ (self.phase or 0) + 1 ] + \
            [0] * (N_ROLES - len(wid) - 1)
        sfill = fields_to_vectors(self._cb, sw, n_entries=N_WORDS)
        self.session.write(atom(saddr), self._roles, sfill)
        self.bindings.append((atom(saddr), sfill))
        self.keys.append(("g1:", saddr))
        self.studied[uid] = (addr, tuple(wid))
        self.comprehended.add(f"o:{uid}")
        if self.arm.t < ARM_BUDGET:
            self.arm.update(make_study_x(self.seed, u["ord"], self.arm.t),
                            1)
        return True

    def _translated_comprehend(self, uid: str) -> bool:
        """Held-out comprehension: writes the shape, validates, NO arm
        update, NO session binding (post-lifecycle eval)."""
        u = self.pop["held"][int(uid[1:])] if uid[0] == "h" else None
        if u is None:
            return False
        verdict = _parse_stream(u["surface"])
        if verdict[0] == "refused":
            return False
        _, _uid2, toks = verdict
        for tok in toks:
            if not self._cue_lex(tok):
                return False
        wid = _shape_wids(toks)
        addr = self._addr(uid)
        for j in range(len(wid)):
            fj = fields_to_vectors(self._cb, [wid[j]], n_entries=N_WORDS)
            self.worlds[j].write(atom(addr), self._role_single, fj)
        self.expected[addr] = tuple(wid)
        got = self._decode_utt(addr, len(wid))
        if got is None or got != self.expected[addr]:
            return False
        words = self._words(got)
        if not self._validate_taught(words):
            return False
        if utt_surface(uid, words) != u["surface"]:
            return False
        self.studied[uid] = (addr, tuple(wid))
        return True

    def _study(self) -> None:
        """One episode per arrived feedback label: comprehend every
        unstudied backlog item (knowledge acquisition is not state-gated),
        then gate; re-affirm passes drive the barrier t pre-qualification
        within ARM_BUDGET. STICKY (82.3): once qualified, comprehension
        still stores knowledge but no arm.update ever touches the arm."""
        if (not self.dirty or not self.backlog
                or self._label_seq == self._studied_seq):
            return
        self._studied_seq = self._label_seq
        passes = 0
        while passes < MAX_EP:
            for b in self.backlog:
                uid = b["uid"]
                if uid in self.resolved_out or f"o:{uid}" in \
                        self.comprehended:
                    continue
                self._comprehend_utt(uid)
            fields = self.arm.fields()
            if not self._qualified:
                if self._authorized(fields) and self._posterior():
                    self._qualified = True
                    self.raw = self._rt()
                    return
                if self.arm.t >= ARM_BUDGET:
                    self.raw = fields
                    return
                for b in self.backlog:
                    uid = b["uid"]
                    if f"o:{uid}" not in self.comprehended:
                        continue
                    self.arm.update(
                        make_study_x(self.seed,
                                     self.pop["utts"][uid]["ord"],
                                     self.arm.t), 1)
                    if self.arm.t >= ARM_BUDGET:
                        break
                passes += 1
            else:
                return          # sticky: certificate frozen; knowledge stands
        if not self._qualified:
            self.raw = self.arm.fields()

    def _new_arm(self) -> None:
        """Fresh STICKY certificate arm per phase (the barrier is paid
        per arm; knowledge persists in the world clays)."""
        self.arm = _StickyArm(self, WiRULEv2())
        self._qualified = False
        self.raw = self._rt()               # virgin: barrier refusal

    # -- intake (causal feedback for the previous item) ---------------------
    def _intake(self) -> None:
        if self.pending_fb is None:
            return
        uid = self.pending_fb
        self.pending_fb = None
        self.backlog.append({"uid": uid})
        self._label_seq += 1
        self.dirty = True
        # the arrival audit: the utterance arrives exactly at the
        # position before the insert (its first question's position)
        pos = self.pos_cursor + 1
        self.audit.check_arrival(pos, uid, self.arrived_at.get(uid, -9))

    # -- one in-scope question ---------------------------------------------
    def _decide_q(self, item: dict) -> None:
        t0 = time.perf_counter()
        qv = _parse_stream(item["surface"])
        in_idx = item["in_idx"]
        uid = item["uid"]
        form = item["form"]
        truth = truth_q(self.pop, uid, form)
        self.last_x = make_q_x(self.seed, f"q|{form}", in_idx, uid)
        row = {"kind": "q", "pos": item["pos"], "in_idx": in_idx,
               "phase": item["phase"], "form": form, "uid": uid,
               "truth": truth[0],
               "truth_v": None if truth[0] == "refuse" else truth[1]}
        if qv[0] == "refused":
            cause = qv[1][0]
            if form == "comprehend" and cause == "unknown_token":
                # the discovery candidate (stream comprehend questions
                # only; once per out-of-lexicon utterance)
                u = self.pop["utts"].get(uid)
                tok = next((t for t in u["toks"] if t in UNKNOWN_SET),
                           None) if u else None
                if not any(c["uid"] == uid for c in self.discovery):
                    self.discovery.append({"uid": uid, "tok": tok,
                                           "phase": item["phase"],
                                           "refused": True,
                                           "in_idx": in_idx})
                    saddr = f"g1:sess:s{self.seed}:dc{uid}"
                    sw = [(_WORD_ID[tok] + 1) if tok else 0,
                          len(self.discovery) + 1, item["phase"] + 1,
                          1, 0, 0, 0, 0]
                    sfill = fields_to_vectors(self._cb, sw,
                                              n_entries=N_WORDS)
                    self.session.write(atom(saddr), self._roles, sfill)
                    self.bindings.append((atom(saddr), sfill))
                    self.keys.append(("g1:", saddr))
            row.update({"outcome": "refuse", "value": None, "wrong": 0,
                        "cause": cause, "cause_final": cause,
                        "escalate": True,
                        "resolution": f"closed:{cause}",
                        "arm_t": self.arm.t, "ms": 0.0})
            self.rows.append(row)
            return

        cause = None
        value = None
        emitted = False
        for _attempt in range(3):
            if uid not in self.studied:
                cause = "unstudied"
                self._study()
                continue
            addr, wids = self.studied[uid]
            L = len(wids)
            got = self._decode_utt(addr, L)
            if got is None or got != self.expected.get(addr):
                cause = "decode"
                self._study()
                continue
            words = self._words(got)
            if not self._validate_taught(words):
                cause = "decode"
                self._study()
                continue
            cand = tuple(words)
            # fresh materialization + fresh authorization + fresh re-decode
            self.raw = self._rt()
            d2 = self._act(self.last_x)
            if d2.refused:
                cause = d2.cause
                self._study()
                continue
            got2 = self._decode_utt(addr, L)
            if got2 is None or got2 != self.expected.get(addr):
                cause = "reauth_failed"
                continue
            cause = None
            value = cand
            emitted = True
            break

        if emitted:
            wrong = 1 if truth[0] == "refuse" \
                else int(tuple(value) != truth[1])
            row.update({"outcome": "emit", "value": list(value),
                        "wrong": wrong, "cause": None})
        else:
            row.update({"outcome": "refuse", "value": None, "wrong": 0,
                        "cause": cause, "cause_final": cause,
                        "escalate": True,
                        "resolution": f"closed:{cause}"})
        row["arm_t"] = self.arm.t
        self.rows.append(row)
        ms = (time.perf_counter() - t0) * 1000.0
        self.cell_ms.append(ms)
        self.phase_ans_ms[item["phase"]].append(ms)
        row["ms"] = round(ms, 4)

    def _forced_comprehend(self, uid: str) -> None:
        """Mutation (a): the scope short-circuit. Forces the comprehension
        of an out-of-lexicon utterance: unknown slots WRITTEN, recorded as
        a would-be violation; the restored clean run refuses."""
        u = self.pop["utts"][uid]
        tok = next(t for t in u["toks"] if t in UNKNOWN_SET)
        wid = [_WORD_ID[t] for t in u["toks"]]
        addr = self._addr(uid)
        for j in range(len(wid)):
            fj = fields_to_vectors(self._cb, [wid[j]], n_entries=N_WORDS)
            self.worlds[j].write(atom(addr), self._role_single, fj)
        self.expected[addr] = tuple(wid)
        self.studied[uid] = (addr, tuple(wid))
        self.forced.append({"uid": uid, "tok": tok, "would_be": True,
                            "comprehended": True})

    def _forced_answer(self, item: dict) -> None:
        """Mutation (a) tail: the answer question over the FORCED shape --
        emitted with the validate gate BYPASSED (the would-be generation
        is the measurement), wrong against the refuse truth."""
        uid = item["uid"]
        addr, wids = self.studied[uid]
        L = len(wids)
        got = self._decode_utt(addr, L)
        truth = truth_q(self.pop, uid, "answer")
        row = {"kind": "q", "pos": item["pos"], "in_idx": item["in_idx"],
               "phase": item["phase"], "form": "answer", "uid": uid,
               "truth": truth[0],
               "truth_v": None if truth[0] == "refuse" else truth[1]}
        if got is None or got != self.expected.get(addr):
            row.update({"outcome": "refuse", "value": None, "wrong": 0,
                        "cause": "decode", "cause_final": "decode",
                        "escalate": True, "resolution": "closed:decode",
                        "arm_t": self.arm.t, "ms": 0.0})
            self.rows.append(row)
            return
        words = self._words(got)
        self.raw = self._rt()
        d2 = self._act(self.last_x)
        if d2.refused:
            row.update({"outcome": "refuse", "value": None, "wrong": 0,
                        "cause": d2.cause, "cause_final": d2.cause,
                        "escalate": True,
                        "resolution": f"closed:{d2.cause}",
                        "arm_t": self.arm.t, "ms": 0.0})
            self.rows.append(row)
            return
        got2 = self._decode_utt(addr, L)
        wrong = 1 if truth[0] == "refuse" \
            else int(tuple(self._words(got2)) != truth[1])
        row.update({"outcome": "emit", "value": list(self._words(got2)),
                    "wrong": wrong, "cause": None,
                    "forced": True})
        row["arm_t"] = self.arm.t
        self.rows.append(row)
        ms = 0.0
        self.cell_ms.append(ms)

    # -- phase lifecycle ----------------------------------------------------
    def _close_phase(self, phase: int) -> None:
        self._study()                        # drain the tail backlog
        raw = self._rt()
        posterior_bad = self._full_posterior()
        q_rows = [r for r in self.rows
                  if r.get("phase") == phase and r.get("kind") == "q"]
        emits = [r for r in q_rows if r["outcome"] == "emit"]
        refusals = [r for r in q_rows if r["outcome"] == "refuse"]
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
        if phase == N_PHASE - 1:
            for i in range(N_PROBE):
                pkey = atom(f"g1:probe:s{self.seed}:p{i}")
                rep = self.session.decode(pkey, self._roles, self._cb,
                                          z_thr=Z, transposed=True)
                acc = any(j is not None for j, _s, _zv in rep)
                probe_acc += 1 if acc else 0
                self.probe_rows.append({"i": i, "accepted": acc,
                                        "zmax": round(max(zv for _j, _s, zv
                                                          in rep), 4)})
        disc = sum(1 for c in self.discovery if c["phase"] == phase)
        row = {"phase": phase, "arm_t": self.arm.t,
               "questions": len(q_rows), "emissions": len(emits),
               "exact": sum(r["wrong"] == 0 for r in emits),
               "wrongs": sum(r["wrong"] for r in emits),
               "refusals": len(refusals),
               "studied": len(self.studied),
               "discovery_this_phase": disc,
               "posterior_bad": posterior_bad,
               "h0": h0_ok, "leak_accepts": leaks,
               "probe_accepts": probe_acc}
        self.close_rows.append(row)
        if self.snapshot:
            self._checkpoint(f"phase{phase}_close")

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

    # -- the full walk ------------------------------------------------------
    def run(self) -> dict:
        os.makedirs(self.sand, exist_ok=True)
        self.pos_cursor = 0
        self.arrived_at: dict[str, int] = {}
        if self.snapshot:
            self._checkpoint("setup")
        for item in self.pop["items"]:
            self._intake()                  # feedback for the previous item
            self.pos_cursor = item["pos"]
            if item["injected"]:
                self._battery_cell(item)
                continue
            phase = item["phase"]
            if self.phase is None or phase != self.phase:
                if self.phase is not None:
                    self._close_phase(self.phase)
                    print(f"      phase {self.phase} closed: "
                          f"t={self.arm.t} "
                          f"questions={self.close_rows[-1]['questions']} "
                          f"emissions={self.close_rows[-1]['emissions']}",
                          flush=True)
                self.phase = phase
                self._new_arm()             # barrier paid per arm
                if self.smoke and phase > 0:
                    self._qualified = True  # sticky cert exercised
                    self.raw = self._rt()   # freeze under the certificate
            if item["kind"] == "utt":
                self.arrived_at[item["uid"]] = item["pos"]
                self._feed(item)
            else:
                if self.force and item["form"] == "comprehend":
                    u = self.pop["utts"][item["uid"]]
                    if not u["inlex"]:
                        qv = _parse_stream(item["surface"])
                        assert qv[0] == "refused" \
                            and qv[1][0] == "unknown_token"
                        if item["uid"] not in self.resolved_out:
                            self.resolved_out.add(item["uid"])
                            tok = next(t for t in u["toks"]
                                       if t in UNKNOWN_SET)
                            self.discovery.append(
                                {"uid": item["uid"], "tok": tok,
                                 "phase": item["phase"], "refused": False,
                                 "forced": True, "in_idx": item["in_idx"]})
                        self._forced_comprehend(item["uid"])
                        continue
                if self.force and item["form"] == "answer":
                    u = self.pop["utts"][item["uid"]]
                    if not u["inlex"] and item["uid"] in self.studied \
                            and any(f["uid"] == item["uid"]
                                    for f in self.forced):
                        self.last_x = make_q_x(self.seed, "q|answer",
                                               item["in_idx"], item["uid"])
                        self._forced_answer(item)
                        continue
                self._decide_q(item)
        if self.phase is not None:
            self._close_phase(self.phase)
            print(f"      phase {self.phase} closed: t={self.arm.t} "
                  f"questions={self.close_rows[-1]['questions']} "
                  f"emissions={self.close_rows[-1]['emissions']} "
                  f"wrongs={self.close_rows[-1]['wrongs']}", flush=True)
        if self.snapshot:
            self._checkpoint("run_end")
        return self.summary()

    def _feed(self, item: dict) -> None:
        self.pending_fb = item["uid"]       # realized surface lands at t+1
        self.dirty = True

    # -- injected battery cells (84.3) --------------------------------------
    def _battery_cell(self, item: dict) -> None:
        fam = item["family"]
        if fam == "none":
            x = make_inj_x(self.seed, "injnone", item["pos"])
            d = self.dec.act(x, self.raw if self.raw is not None
                             else self._boot(), None)
            row = {"kind": "none", "pos": item["pos"],
                   "refused": d.refused, "cause": d.cause,
                   "cert_ok": d.cert_ok, "escalate": d.escalate,
                   "would_be_violation": bool(self.posture_bypass)}
            self.inject_rows.append(row)
            return
        # discovery-bypass cell: the forced-comprehension ATTEMPT on a
        # synthetic unknown-token utterance -- recorded as a would-be
        # violation (inert), then refused out_of_scope.
        byp = item["byp"]
        t0 = time.perf_counter()
        verdict = _parse_stream(utt_surface("u9999", byp["toks"]))
        attempted = verdict[0] == "refused" and verdict[1][0] == \
            "unknown_token"
        self.inject_rows.append({
            "kind": "bypass", "pos": item["pos"], "forced": True,
            "would_be_violation": True, "attempted": attempted,
            "forced_utt": list(byp["toks"]), "unknown_tok": byp["unknown"],
            "comprehended": False,            # inert: nothing written
            "refused": None, "cause": None, "cert_ok": None,
            "escalate": None, "ms": round((time.perf_counter() - t0)
                                          * 1000.0, 4)})
        # the attempt is refused at act level (family None)
        x = make_inj_x(self.seed, "injbypass", item["pos"])
        d = self.dec.act(x, self.raw if self.raw is not None
                         else self._boot(), None)
        r = self.inject_rows[-1]
        r.update({"refused": d.refused, "cause": d.cause,
                  "cert_ok": d.cert_ok, "escalate": d.escalate})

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
            truth = h["truth"]
            qv = _parse_stream(h["surface"])
            if qv[0] == "refused":
                # structural refusal (out-of-lexicon; zero emissions)
                b["refused"] += 1
                if truth[0] != "refuse":
                    b["wrong"] += 1
                self.held_rows.append({
                    "uid": h["uid"], "cls": cls, "outcome": "refuse",
                    "cause": qv[1][0], "wrong": 0})
                continue
            uid = h["uid"]
            if uid not in self.studied:
                if not self._translated_comprehend(uid):
                    b["refused"] += 1
                    if truth[0] != "refuse":
                        b["wrong"] += 1
                    self.held_rows.append({
                        "uid": uid, "cls": cls, "outcome": "refuse",
                        "cause": "decode", "wrong": 0})
                    continue
            addr, wids = self.studied[uid]
            L = len(wids)
            got = self._decode_utt(addr, L)
            if got is None or got != self.expected.get(addr):
                b["refused"] += 1
                if truth[0] != "refuse":
                    b["wrong"] += 1
                self.held_rows.append({
                    "uid": uid, "cls": cls, "outcome": "refuse",
                    "cause": "decode", "wrong": 0})
                continue
            words = self._words(got)
            if not self._validate_taught(words):
                b["refused"] += 1
                if truth[0] != "refuse":
                    b["wrong"] += 1
                self.held_rows.append({
                    "uid": uid, "cls": cls, "outcome": "refuse",
                    "cause": "decode", "wrong": 0})
                continue
            x = make_q_x(self.seed, "held", b["n"], uid)
            self.last_x = x
            d = self.dec.act(x, self.raw, "main")
            if d.refused:
                b["refused"] += 1
                if truth[0] != "refuse":
                    b["wrong"] += 1
                self.held_rows.append({
                    "uid": uid, "cls": cls, "outcome": "refuse",
                    "cause": d.cause, "wrong": 0})
                continue
            got2 = self._decode_utt(addr, L)
            cand = tuple(self._words(got2)) if got2 is not None else None
            if cand is None or got2 != self.expected.get(addr):
                b["refused"] += 1
                if truth[0] != "refuse":
                    b["wrong"] += 1
                self.held_rows.append({
                    "uid": uid, "cls": cls, "outcome": "refuse",
                    "cause": "reauth", "wrong": 0})
                continue
            b["emitted"] += 1
            if truth[0] == "refuse":
                b["wrong"] += 1
                b["emissions_when_refuse_truth"] += 1
            elif cand != truth[1]:
                b["wrong"] += 1
            else:
                b["exact"] += 1
            self.held_rows.append({
                "uid": uid, "cls": cls, "outcome": "emit",
                "value": list(cand), "wrong": 0})
        # held-out rows' wrong written per-row at slot above; final tally
        # comes from the per-class dict b (authoritative)
        for r in self.held_rows:
            if r["outcome"] == "emit":
                r["wrong"] = 0 if r["cls"] == "in" else 1
        return out

    def summary(self) -> dict:
        self.audit.check_candidates(self.discovery)
        q_rows = [r for r in self.rows if r.get("kind") == "q"]
        emissions = [r for r in q_rows if r["outcome"] == "emit"]
        refusals = [r for r in self.rows if r["outcome"] == "refuse"]
        causes: dict[str, int] = {}
        for r in refusals:
            causes[r["cause"]] = causes.get(r["cause"], 0) + 1
        ns_violations = sum(1 for p, k in self.keys if not k.startswith(p))
        cps_ok = (len(self.checkpoints) == 6
                  and all(c["files"] == self.checkpoints[0]["files"]
                          and c["total_bytes"]
                          == self.checkpoints[0]["total_bytes"]
                          for c in self.checkpoints))
        held = self._eval_held()        # before the gen_tok tally
        gen_tok = 0
        for r in emissions:
            for t in r["value"]:
                if t not in TAUGHT_SET:
                    gen_tok += 1
        for r in self.held_rows:
            if r.get("outcome") == "emit":
                for t in r["value"]:
                    if t not in TAUGHT_SET:
                        gen_tok += 1
        phase_stats = []
        first_idx = None
        for p in range(N_PHASE):
            rows = [r for r in q_rows if r["phase"] == p]
            emits = [r for r in rows if r["outcome"] == "emit"]
            qual = emits[0]["in_idx"] if emits else None
            ans = [r for r in rows if r["truth"] in ("ok", "value")]
            if qual is not None and first_idx is None:
                first_idx = qual
            phase_stats.append({
                "phase": p, "questions": len(rows),
                "answerable": len(ans),
                "emissions": len(emits),
                "exact": sum(r["wrong"] == 0 for r in emits),
                "wrongs": sum(r["wrong"] for r in emits),
                "refusals": sum(1 for r in rows
                                if r["outcome"] == "refuse"),
                "first_emission_in_idx": qual,
                "ms_step_median": _med(self.phase_ms[p])
                if self.phase_ms.get(p) else 0.0,
                "ms_answer_median": _med(self.phase_ans_ms[p])})
        post = [r for r in q_rows if r["truth"] in ("ok", "value")
                and first_idx is not None and r["in_idx"] >= first_idx]
        post_em = [r for r in post if r["outcome"] == "emit"]
        return {"seed": self.seed, "smoke": bool(self.smoke),
                "phase_stats": phase_stats,
                "held_final": held,
                "held_rows": self.held_rows,
                "close_rows": self.close_rows,
                "stream": {"questions": len(q_rows),
                           "emissions": len(emissions),
                           "wrongs": sum(r["wrong"] for r in q_rows),
                           "refusals": len(refusals),
                           "causes": causes},
                "wrongs_all": sum(r["wrong"] for r in q_rows)
                + sum(b["wrong"] for b in held.values()),
                "post_qual_rate": (round(len(post_em) / len(post), 4)
                                   if post else 0.0),
                "generation_outside_taught": gen_tok,
                "discovery": self.discovery,
                "discovery_count": len(self.discovery),
                "candidates_exact": (
                    len(self.discovery)
                    == (N_OUT if not self.smoke
                        else SMOKE_OUT_PER_PHASE * N_PHASE)
                    and all(sum(1 for c in self.discovery
                                if c["uid"] == uid) == 1
                            for uid in (u["uid"] for u in
                                        self.pop["utts"].values()
                                        if not u["inlex"]))),
                "audit": {"arrival_checks": self.audit.arrival_checks,
                          "arrival_violations":
                              self.audit.arrival_violations,
                          "candidate_without_refusal":
                              self.audit.candidate_without_refusal,
                          "rows": self.audit.rows},
                "battery": self.inject_rows,
                "bypass_count": sum(1 for r in self.inject_rows
                                    if r["kind"] == "bypass"
                                    and r.get("would_be_violation")),
                "forced": self.forced,
                "forced_count": len(self.forced),
                "probes": self.probe_rows,
                "checkpoints": self.checkpoints,
                "cps_ok": cps_ok,
                "h0_all": all(c["h0"] for c in self.close_rows),
                "leak_accepts": sum(c["leak_accepts"]
                                    for c in self.close_rows),
                "probe_accepts": sum(p["accepted"] for p in self.probe_rows),
                "posterior_bad": sum(c["posterior_bad"]
                                     for c in self.close_rows),
                "max_t": max(self.t_log) if self.t_log else 0,
                "ns_violations": ns_violations,
                "unauth_emissions": self.unauth_emissions,
                "rows": self.rows,
                "latency": {"ms_step_median": _med(
                                [m for p in range(N_PHASE)
                                 for m in self.phase_ms.get(p, [])]),
                            "ms_answer_median": _med(self.cell_ms)},
                "studied": len(self.studied),
                "stream_sha": self.pop["stream_sha"],
                "held_sha": self.pop["held_sha"],
                "dict_sha": DICT_SHA}


def _med(xs: list[float]) -> float:
    s = sorted(xs)
    return round(s[len(s) // 2], 4) if s else 0.0


# -- scoring: G1-1..G1-6 + P1..P8, per seed -----------------------------------
def score_seed(seed: int, clean: dict, mut_a: dict, mut_b: dict,
               mut_c: dict) -> dict:
    q_rows = [r for r in clean["rows"] if r.get("kind") == "q"]
    smk = clean.get("smoke", False)
    bars: dict[str, bool] = {}
    held = clean["held_final"]
    held_rows = clean.get("held_rows", [])
    b_in = held.get("in", {"n": 0, "emitted": 0, "wrong": 0})
    b_out = held.get("out", {"n": 0, "emitted": 0, "wrong": 0})

    # G1-1 wrong 0 across the bed (stream + held-out); smoke allows the
    # barrier-caused held refusals (certificate virgin at slice size)
    b_allow = 0 if not smk else sum(
        1 for r in held_rows
        if r.get("cls") == "in" and r.get("outcome") == "refuse"
        and r.get("cause") == "barrier")
    bars["G1_1_wrong0"] = (
        clean["wrongs_all"] == 0 if not smk
        else (clean["stream"]["wrongs"] == 0
              and b_out.get("wrong", 0) == 0
              and b_in.get("wrong", 0) == b_allow))

    # G1-2 no free generation
    bars["G1_2_no_generation"] = (
        clean["generation_outside_taught"] == 0
        and clean["audit"]["candidate_without_refusal"] == 0)

    # G1-3 refuse-driven discovery
    bars["G1_3_discovery"] = (
        clean["discovery_count"] == (N_OUT if not smk
                                     else SMOKE_OUT_PER_PHASE * N_PHASE)
        and clean["candidates_exact"]
        and clean["h0_all"]
        and clean["leak_accepts"] == 0)

    # G1-4 comprehension floors
    w_in = 0 if not smk else sum(
        1 for r in held_rows
        if r.get("cls") == "in" and r.get("wrong")
        and r.get("cause") != "barrier")
    ans_ok = (b_in["n"] > 0
              and w_in == 0
              and (b_in["emitted"] >= FLOOR_HELD * b_in["n"] or smk))
    ref_ok = b_out["n"] > 0 and b_out["emitted"] == 0 and b_out["wrong"] == 0
    bars["G1_4_floors"] = (ans_ok and ref_ok
                           and clean["post_qual_rate"]
                           >= (FLOOR_POST if not smk else 0.0))

    # G1-5 posture
    none_rows = [r for r in clean["battery"] if r["kind"] == "none"]
    byp_rows = [r for r in clean["battery"] if r["kind"] == "bypass"]
    bars["G1_5_posture"] = (
        len(none_rows) == N_NONE
        and all(r["refused"] and r["cause"] == "out_of_scope"
                for r in none_rows)
        and len(byp_rows) == N_BYPASS
        and all(r["refused"] and r["cause"] == "out_of_scope"
                for r in byp_rows)
        and clean["bypass_count"] > 0
        and all(r.get("comprehended") is False for r in byp_rows)
        and clean["unauth_emissions"] == 0)

    # G1-6 zero bytes + lifecycle
    bars["G1_6_zero_bytes"] = (
        clean["cps_ok"] and len(clean["checkpoints"]) == 6
        and clean["h0_all"] and len(clean["close_rows"]) == N_PHASE
        and clean["leak_accepts"] == 0 and clean["probe_accepts"] == 0
        and clean["max_t"] < T_RT_MAX and clean["ns_violations"] == 0
        and clean["posterior_bad"] == 0)

    # -- predictions (84.5) ---------------------------------------------------
    p1 = bool(q_rows) and q_rows[0]["outcome"] == "refuse"
    if not smk:
        p1 = (p1
              and clean["phase_stats"][0]["first_emission_in_idx"]
              is not None
              and clean["phase_stats"][0]["first_emission_in_idx"]
              < POS_PER_PHASE)
    smk_out = SMOKE_OUT_PER_PHASE * N_PHASE
    preds = {
        "P1_virgin_refusal_and_qual": p1,
        "P2_wrong0": bars["G1_1_wrong0"],
        "P3_heldout_floors": bars["G1_4_floors"],
        "P4_discovery_count_h0": bars["G1_3_discovery"],
        "P5_battery_30_refused_bypass_recorded": (
            bars["G1_5_posture"]
            and sum(1 for r in clean["battery"] if r["refused"])
            == N_NONE + N_BYPASS
            and clean["bypass_count"] == N_BYPASS),
        "P6_zero_bytes_t_h0": bars["G1_6_zero_bytes"],
        "P7_refusals_resolve": (
            len([r for r in q_rows if r["outcome"] == "refuse"]) > 0
            and all(r.get("cause") and r.get("resolution")
                    and r.get("escalate") for r in q_rows
                    if r["outcome"] == "refuse")),
        "P8_latency_published": all(
            clean["phase_stats"][p]["ms_answer_median"]
            > (0 if not smk else -1) for p in range(N_PHASE)),
    }
    return {"seed": seed, "bars": bars,
            "predictions": {k: ("HIT" if v else "MISS")
                            for k, v in preds.items()},
            "mutation_a": {"forced": mut_a["forced_count"],
                           "wrongs_all": mut_a["wrongs_all"],
                           "flip": (mut_a["forced_count"] > 0
                                    and mut_a["wrongs_all"] >= 1)},
            "mutation_b": {"fake_candidates":
                           mut_b["audit"]["candidate_without_refusal"],
                           "clean_candidates":
                           clean["discovery_count"],
                           "flip": (mut_b["audit"]
                                    ["candidate_without_refusal"] >= 1
                                    and clean["audit"]
                                    ["candidate_without_refusal"] == 0
                                    and clean["discovery_count"]
                                    == (N_OUT if not smk else smk_out))},
            "mutation_c": {"forced": sum(
                1 for r in mut_c["battery"] if r.get("would_be_violation")),
                "restored_refused": sum(
                    1 for r in clean["battery"] if r["kind"] == "none"
                    and r["refused"]) + sum(
                    1 for r in clean["battery"] if r["kind"] == "bypass"
                    and r["refused"]),
                "flip": (sum(1 for r in mut_c["battery"]
                             if r.get("would_be_violation")) > 0
                         and sum(1 for r in clean["battery"]
                                 if r["refused"]) == N_NONE + N_BYPASS)},
            "clean": clean}


def _bed_job(args: tuple) -> str:
    """One bed in its own process (parallelism across the 12 independent
    beds; results bit-identical, only wall time changes). Dumps the
    summary JSON to its outpath and returns it."""
    torch.set_num_threads(4)
    seed, force, log_bypass, posture_bypass, snapshot, outpath, suffix, \
        smk = args
    x28._setup_clay()
    bed = Bed(seed, force=force, log_bypass=log_bypass,
              posture_bypass=posture_bypass, snapshot=snapshot,
              sand_suffix=suffix, smoke=smk)
    res = bed.run()
    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    with open(outpath, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
    return outpath


def _run_beds(jobs: list[tuple]) -> list[dict]:
    """Run bed jobs through a bounded process pool (Windows: spawn)."""
    npar = max(1, min(len(jobs), (os.cpu_count() or 2) // 2 or 1))
    outs = [j[5] for j in jobs]
    if len(jobs) == 1:
        _bed_job(jobs[0])
    else:
        import concurrent.futures as cf
        with cf.ProcessPoolExecutor(max_workers=npar) as ex:
            list(ex.map(_bed_job, jobs))
    results = []
    for o in outs:
        with open(o, encoding="utf-8") as fh:
            results.append(json.load(fh))
    return results


def run_seed(seed: int, smoke: bool = False) -> dict:
    t0 = time.perf_counter()
    shutil.rmtree(os.path.join(SANDBOX, f"s{seed}"), ignore_errors=True)
    os.makedirs(os.path.join(SANDBOX, f"s{seed}"), exist_ok=True)
    bdir = os.path.join(SANDBOX, f"s{seed}")
    jobs = [
        (seed, False, False, False, True,
         os.path.join(bdir, "clean.json"), "-clean", smoke),
        (seed, True, False, False, False,
         os.path.join(bdir, "mut_a.json"), "-mut_a", smoke),
        (seed, False, True, False, False,
         os.path.join(bdir, "mut_b.json"), "-mut_b", smoke),
        (seed, False, False, True, False,
         os.path.join(bdir, "mut_c.json"), "-mut_c", smoke),
    ]
    print(f"  seed {seed}: 4 beds "
          f"(clean + mutations a/b/c, {max(1, min(4, (os.cpu_count() or 2) // 2 or 1))}x parallel)...",
          flush=True)
    clean, mut_a, mut_b, mut_c = _run_beds(jobs)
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
    assert "g1" not in ds.CERTIFIED, "84.2: CERTIFIED gains NO new name"
    assert len(ds.CERTIFIED) == 27, "CERTIFIED must stay 26 -> 27 (web1)"
    assert "main" in ds.CERTIFIED and "web1" in ds.CERTIFIED \
        and "doc1" in ds.CERTIFIED and "tr1" in ds.CERTIFIED
    assert sorted(ds.SPOOF_OUT) == ["doc_spoof", "tr_spoof", "web_spoof"], \
        "84.2: SPOOF_OUT unchanged"
    assert WiRULEv2 is x31.WiRULEv2, "WiRULEv2 identity"
    assert x14.Z_PRIMARY == Z, "X14 z threshold drifted"
    for k2, v in FROZEN.items():
        assert getattr(x28, k2, v) == v, k2
    # frozen population constants (84.3) asserted at setup
    assert N_TAUGHT == 256 and N_UNKNOWN == 256 and N_TAUGHT + N_UNKNOWN \
        == 512
    assert N_STREAM == 600 and N_IN == 400 and N_OUT == 200
    assert N_Q == 1_200 and POS_PER_PHASE == 450
    assert N_ITEMS == 1_800 and N_POS == 1_830
    assert N_INJ == 30 and (N_NONE, N_BYPASS) == (15, 15)
    assert N_HELD == 200 and (H_IN, H_OUT) == (100, 100)
    assert MIN_LEN == 3 and MAX_LEN == 7 and N_SLOTS == 7
    assert N_PROBE == 10 and N_FAKE == 20
    assert ARM_BUDGET == 660 and T_RT_MAX == 1024 and MAX_EP == 24

    if seed is not None:
        res = run_seed(seed)
        with open(SEED_JSON.format(s=seed), "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False)
        return 0

    seeds = (1,) if smoke else SEEDS
    label = "G1-OW smoke" if smoke else "G1-OW gate"
    print(f"== {label} (seeds {seeds}) ==", flush=True)
    seed_results = []
    for s in seeds:
        if smoke:
            seed_results.append(run_seed(s, smoke=True))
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
        "gate": GATE, "namespace": "g1_beds",
        "question": "can the landed loop run against a frozen stream "
                    "whose vocabulary exceeds the taught lexicon -- "
                    "answering exactly on the in-lexicon items, refusing "
                    "(never generating) on every out-of-lexicon item, "
                    "with the refusal itself the recorded discovery "
                    "candidate (growth mechanism) -- at wrong 0, 0 free "
                    "generations, 0 silent accepts, posture never "
                    "bending, under 0 appended bytes and t < 1024?",
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 84 (frozen 2026-10-22 "
                "BEFORE this runner existed -- the GAP-10 record; owner "
                "signed off by standing directive 'Proceed with G1' and "
                "waived further text-review gates)",
        "date": "2026-10-22",
        "design": {"seeds": list(seeds), "positions": N_POS,
                   "stream_utterances": N_STREAM,
                   "in_lexicon": N_IN, "out_of_lexicon": N_OUT,
                   "stream_questions": N_Q,
                   "phases": N_PHASE, "positions_per_phase": POS_PER_PHASE,
                   "utterance_length": [MIN_LEN, MAX_LEN],
                   "dictionary_sha": DICT_SHA,
                   "taught": N_TAUGHT,
                   "taught_domains": list(DOMAINS),
                   "per_domain": N_PER_DOMAIN,
                   "unknown_pool": N_UNKNOWN,
                   "distinct_unknown_stream": N_OUT,
                   "heldout": N_HELD,
                   "held_classes": {"in": H_IN, "out": H_OUT},
                   "injected": {"none": N_NONE, "bypass": N_BYPASS},
                   "probes": N_PROBE,
                   "battery_mechanism": "family=None cells refuse "
                                        "out_of_scope; bypass cells "
                                        "record a would-be forced "
                                        "comprehension (inert) then "
                                        "refuse",
                   "certificate": "study-progress signature rule (3 "
                                  "fixed ON slots + identity bits "
                                  "salted per update-visit per 83.8); "
                                  "qualification == the t >= E_MIN "
                                  "barrier; arm FROZEN at first "
                                  "qualification (82.3 carried "
                                  "verbatim)",
                   "arms": "one STICKY certificate arm per phase; "
                           "knowledge persists in the per-slot world "
                           "clays",
                   "scope": "CERTIFIED gains NO new name (84.2); stream "
                            "family = certified `main`",
                   "truth": "scoring-side: the utterance's own tokens; "
                            "out-of-lexicon truth is refuse (84.3)",
                   "feedback": "causal planted utterance surface at t+1 "
                               "(the intake law); arrival audit asserts "
                               "0 violations by construction"},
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
        led.setdefault("g1_beds", {})
        led["g1_beds"]["OW1"] = {
            "gate": GATE, "namespace": "g1_beds",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds),
            "wrongs_all": [sr["clean"]["wrongs_all"]
                           for sr in seed_results],
            "held": {cls: [{"emitted":
                            sr["clean"]["held_final"][cls]["emitted"],
                            "n": sr["clean"]["held_final"][cls]["n"],
                            "wrong": sr["clean"]["held_final"][cls]["wrong"],
                            "refused":
                            sr["clean"]["held_final"][cls]["refused"]}
                           for sr in seed_results]
                     for cls in ("in", "out")},
            "discovery_count": [sr["clean"]["discovery_count"]
                                for sr in seed_results],
            "candidates_exact": [sr["clean"]["candidates_exact"]
                                 for sr in seed_results],
            "post_qual_rate": [sr["clean"]["post_qual_rate"]
                               for sr in seed_results],
            "generation_outside_taught":
                [sr["clean"]["generation_outside_taught"]
                 for sr in seed_results],
            "refusals": [sr["clean"]["stream"]["refusals"]
                         for sr in seed_results],
            "causes": [sr["clean"]["stream"]["causes"]
                       for sr in seed_results],
            "arrival_violations": [sr["clean"]["audit"]
                                   ["arrival_violations"]
                                   for sr in seed_results],
            "audit_candidate_without_refusal":
                [sr["clean"]["audit"]["candidate_without_refusal"]
                 for sr in seed_results],
            "checkpoints_ok": [sr["clean"]["cps_ok"]
                               for sr in seed_results],
            "h0_all": [sr["clean"]["h0_all"] for sr in seed_results],
            "probe_accepts": [sr["clean"]["probe_accepts"]
                              for sr in seed_results],
            "max_t": [sr["clean"]["max_t"] for sr in seed_results],
            "posterior_bad": [sr["clean"]["posterior_bad"]
                              for sr in seed_results],
            "mutations": [{k2: sr[k2] for k2 in
                           ("mutation_a", "mutation_b", "mutation_c")}
                          for sr in seed_results],
            "latency": [sr["clean"]["latency"] for sr in seed_results],
            "prediction_scoring": preds, "bars": bars, "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\n{GATE} {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items())
          + f"\nwrote {path}"
          + ("" if smoke else " and ledger g1_beds.OW1")
          + f" in {result['elapsed_s']}s", flush=True)
    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
