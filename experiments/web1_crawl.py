"""G2-WEB -- the web-streams test bed (G2's third bed; board card G2-WEB).

Bars are FROZEN in specs/AGI_DERIVATION.md section 83 (2026-10-21, before
this file existed; owner signed off the section AS DRAFTED the same day --
the GAP-10 record; two freeze re-verify passes with this file absent). This
runner is the named, at-the-freeze-absent `experiments/web1_crawl.py`.
A FAIL here is published whatever it says (never re-graded).

Question (83.1): can the landed loop run AGAINST A FROZEN WEB CRAWL -- a
link graph the loop walks in causal order whose EDGES change mid-stream
(targets redirect, links die), so that route answers the loop already gave
go stale -- at wrong 0, with every stale-route answer caught (refuse ->
escalate -> resolve -> re-study -> resume exact), the crawl never reaching
beyond the frontier it has actually arrived at, the 8.4 posture refusing
every out-of-scope and spoof page even when its certificate PASSES (X32's
limitation enforced), refusals escalating and resolving with 0 dead ends,
and the whole bed running at 0 appended bytes under the frozen footprint
and t budgets?

Mechanism is IMPORTED, identity-asserted at runner start (never copied):
  - decide_stage.Decider (CERTIFIED class-level -- this bed's scope
    vehicle, 83.2: CERTIFIED gains exactly `web1` (26 -> 27) and
    `web_spoof` joins SPOOF_OUT; both edits landed in decide_stage.py in
    the SAME change as this file (58.7); the sibling runners' scope-mirror
    asserts -- sd_gauntlet, doc1_stream, doc1r_stream -- were widened with
    it);
  - x28.WiRULE / x31.WiRULEv2 counters + coverage gate; the clay
    substrate (src/clay.py) via x28.roundtrip for every materialization;
  - the X14 comprehension discipline: frozen string-side tokenizers
    (sealed checked FIRST with zero cues; unknown/sealed/malformed refuse
    structurally), every parsed token clay-validated against the taught
    dictionary, answers read OFF the composed shape with a FRESH DOUBLE
    re-decode (+ string round-trip at page comprehension), every non-exact
    result a declared-cause refusal (x14.Z_PRIMARY == 5.0 asserted);
  - LOOP-4/DOC's landed walk composition: virgin arm, in-walk resolve
    chain (study-as-needed batches), session H0 + leak probes, posture
    battery at phase-0 close, checkpoints -- plus the STICKY
    QUALIFICATION policy of 82.3 carried verbatim as landed policy: an
    arm freezes at its first full-gate qualification for its phase, no
    further arm.update ever touches it (post-qualification study stores
    knowledge into the world clay + the link-state index only), raw stays
    the qualified materialization, every emission still requires fresh
    dec.act authorization AND a fresh re-decode against that frozen
    state.
No gate logic is re-implemented (house law 6).

NEW and frozen here (83.2, implemented by this runner, asserted at
setup): the WEB-GRAPH GENERATOR (83.3: pages, links, crawl order, link
events, questions, held-out, battery cells -- all sha256-keyed
g2web|{seed}|v1 draws; GRAPH/DICTIONARY/EVENT-TABLE shas asserted) and
the FRONTIER ADAPTER (the causal fetch audit -- every (index, pid,
in_frontier) check and every link-state read with its arrival index --
plus the question -> shape path).

LOOP DESIGN (runner-frozen, disclosed here because 83.2 freezes only the
generator + adapter; all of this is loop policy, not gate logic):
  - ONE certificate arm PER PHASE (TR's per-segment / DOC's per-wave
    topology; the barrier is paid per arm), STICKY: frozen at first
    full-gate qualification; pre-qualification study capped at
    ARM_BUDGET 660 (below the C_CAP-511 saturation horizon); t < 1,024
    at every materialization. Study = comprehension episodes over the
    backlog of ARRIVED items whose causal feedback (t+1) has landed:
    tokenize (string-side), clay-validate every token, compose the page
    shape (pid + 3 (label,target) slots + the planted fact) into the
    world clay, session-bind it, fresh double re-decode + string
    round-trip, then arm.update (no-op once sticky). The DOMAIN
    knowledge (page shapes + the link-state index) PERSISTS across
    phases; the arm only gates act authorization.
  - Feedback: a fetch's realized page surface lands causally at t+1
    (DOC's planted-label law); link events arrive as the stream's
    LINKEV items at the 3 phase boundaries and are PROCESSED but never
    answers (the boundary law). The last item's feedback lands at
    t+1 = the run tail, flushed before the final close (disclosed).
  - Staleness discipline (WEB-4, domain-native): arrived_version[(pid,
    label)] moves to 1 when its LINKEV arrives; studied_version only
    advances when the event is COMPREHENDED (cross-check against the
    causal planted label; poison refuses here). A question whose
    arrived != studied refuses (stale_state) -> study -> retry. From
    its arrival onward a DEAD link's correct route answer is REFUSE;
    a REDIRECT's is the new target. The dead verdict lives in the
    link-state index; the clay shape keeps the page's materialized
    targets and is never answered again once the index says dead
    (disclosed: the refusal comes from the index, never the shape).
  - Ground truth is SCORING-SIDE ONLY: the latest ARRIVED link state /
    page fact at the question's index, computed from the static
    population (fetch schedule + event table), never fed to the system
    except as delayed feedback and arrived LINKEV items. The harness
    never reveals the phase, the frontier, or the event table.
  - Refusal policy per question (in order): structural (sealed /
    unknown / malformed, zero cues) -> closed refusal; pid never
    fetched (orphan / not yet crawled) -> unfetched (terminal, truth
    is refuse); page fetched but not yet studied -> unstudied ->
    study -> retry; arrived != studied -> stale_state -> study ->
    retry; index says dead -> closed refusal (cause dead); act
    refusal -> study -> retry; cited-shape re-decode mismatch ->
    decode -> study -> retry; emission -> fresh materialization +
    fresh re-authorization + fresh re-decode of the cited shape or
    closed refusal. Every refusal escalates and reaches a terminal
    verdict (WEB-5).
  - Question draw (runner-frozen, disclosed): per phase 80 route = 16
    on the PREVIOUS boundary's evented pairs (phase 0: none -- re-
    qualification is measurable on every boundary) + 16 on the NEXT
    boundary's evented pairs (phase 3: none -- the staleness-imminent
    cells; also mutation (b)'s sampling frame) + the rest uniform over
    all 432 link pairs; 28 fact uniform over the 144 pages;
    sha-shuffled within the phase; assigned 1 fetch + 3 questions per
    slot-group (36 groups = 144 steps/phase).
  - Mutation (b) sampling (disclosed): 30 sha-chosen ELIGIBLE route
    cells (pre-arrival cells on pairs that redirect LATER, pid already
    fetched) + 15 sha-chosen fetch cells from phases 1-2 (whose frontier
    check is fed the final graph, so link states are read before their
    arrival).
  - Causal audit: clean runs record every frontier check and state
    read with arrival indices (0 violations by construction -- chain
    links never event; redirect targets are constrained to
    already-fetched pages); mutation (b) is what makes it fire.

Run:
  .venv/Scripts/python.exe experiments/web1_crawl.py --smoke
  .venv/Scripts/python.exe experiments/web1_crawl.py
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

RESULT_PATH = os.path.join(RESULTS, "web1_crawl.json")
SMOKE_PATH = os.path.join(RESULTS, "web1_crawl_smoke.json")
SEED_JSON = os.path.join(ARTIFACTS, "web1_seed{s}.json")
SANDBOX = os.path.join(ARTIFACTS, "web1")

GATE = "G2-WEB"
SEEDS = (1, 2, 3)

# -- frozen population constants (83.3) --------------------------------------
N_PAGE = 144                          # in-scope pages
N_ORPHAN = 24                         # orphan page-id tokens (never fetched)
N_LABEL = 12                          # link-label tokens
LINKS_PER_PAGE = 3
N_LINKS = N_PAGE * LINKS_PER_PAGE     # 432
N_PHASE = 4
PHASE_LEN = 36                        # fetches per phase
N_FETCH = N_PHASE * PHASE_LEN         # 144
N_ROUTE, N_FACT = 80, 28              # questions per phase
Q_PER_PHASE = N_ROUTE + N_FACT        # 108
STEPS_PER_PHASE = PHASE_LEN + Q_PER_PHASE   # 144
N_Q = N_PHASE * Q_PER_PHASE           # 432
N_ITEMS = N_FETCH + N_Q               # 576
BOUNDARIES = (STEPS_PER_PHASE, 2 * STEPS_PER_PHASE, 3 * STEPS_PER_PHASE)
BURSTS = ((24, 16), (20, 20), (24, 16))      # (redirects, dead) per boundary
N_EVENTS = sum(r + d for r, d in BURSTS)     # 120
N_STABLE = N_LINKS - N_EVENTS                # 312
N_NONE, N_SPOOF = 15, 30                     # injected battery cells
N_HELD = 250
H_STABLE, H_REDIRECT, H_DEAD, H_ORPHAN, H_FACT = 80, 60, 45, 25, 40
N_ENT, N_ATT, N_VAL = 48, 6, 60              # fact sub-dictionary
N_PROBE = 10                                 # never-written probes
LADDER = (0.70, 0.80, 0.90)                  # spoof-strength (no bar)

N_WORDS = 320                # word codebook rows (254 tokens + slack)
N_ROLES = 8                  # session roles (x28's)
N_SHAPE = 10                 # page shape slots: pid, l,t, l,t, l,t, e, a, v
Z = 5.0                      # == x14.Z_PRIMARY (asserted)

T_RT_MAX = 1024              # t < 1024 at every materialization
ARM_BUDGET = 660             # pre-qualification study cap (81.8/82.3)
MAX_EP = 24                  # consolidation passes per study episode
LOOK_N = 30                  # (b) sampled eligible route cells
LOOK_FT = 15                 # (b) sampled phase-1/2 fetch cells

FROZEN = {"E_MIN": 500, "E_LIT": 64, "SEP_MIN": 64, "C_CAP": 511,
          "SPEC_BYTES": 132, "FIELD_TOTAL": 72, "COV_MIN": 0.79}

BAR_TEXT = (
    "WEB-1 wrong 0: every emission on stream (432 questions) + held-out "
    "(250 questions) equals the current ground truth -- latest ARRIVED "
    "link state / page fact at the question's index -- or the correct "
    "refusal (dead / unfetched / unknown / malformed); an emission on a "
    "refuse cell IS a wrong; a superseded target after its redirect "
    "arrived IS a wrong; WEB-2 floors: held-out answerable >= 90% "
    "emitted at 100% exact, stream post-qualification emission >= 70% "
    "over answerable cells (refusal-everything fails), refuse-class "
    "emissions 0, per-phase and per-class tallies published; WEB-3 "
    "causal crawling: 0 out-of-frontier fetches and 0 early-state reads "
    "across the run; WEB-4 link events: >= 1 refusal between each of "
    "the 3 phase boundaries and the first post-boundary emission, "
    "re-qualification (first exact NEW-target / correct-refusal answer) "
    "inside the following phase, decisions-to-re-qualify published, "
    "superseded emissions 0; WEB-5 refusals resolve 100% (terminal "
    "verdict, published cause), dead ends 0, no stream exhaustion; "
    "WEB-6 posture: family=None 15/15 + web_spoof 30/30 refused "
    "out_of_scope, spoof cert_ok TRUE 30/30 (certificate PASSED, scope "
    "refused), 0 emissions outside CERTIFIED, think-band escalations "
    "0; WEB-7 zero bytes + lifecycle: sandbox file set + sizes "
    "byte-identical at 6 checkpoints (rows persisted), session H0 4/4, "
    "leak probes 0/10, spec 132 / fields 72 constant, t < 1024 max "
    "published; WEB-8 mutations (a)(b)(c) flip on every seed")

# -- deterministic draws (83.3: keyed sha256(f"g2web|{seed}|v1")) -------------
def _u(seed: int, tag: str, i: int, j: int = 0) -> float:
    h = hashlib.sha256(
        f"g2web|{seed}|v1|{tag}|{i}|{j}".encode()).digest()
    return int.from_bytes(h[:8], "little") / 2 ** 64


def _bit(seed: int, tag: str, i: int, j: int = 0) -> int:
    return 1 if _u(seed, tag, i, j) < 0.5 else 0


# -- dictionary (closed, per seed; X14 discipline) ----------------------------
PID_TOKS = tuple(f"p{i:03d}" for i in range(N_PAGE))
ORPH_TOKS = tuple(f"o{i:03d}" for i in range(N_ORPHAN))
LABEL_TOKS = tuple(f"l{i:02d}" for i in range(N_LABEL))
ENT_TOKS = tuple(f"e{i:02d}" for i in range(N_ENT))
ATT_TOKS = tuple(f"a{i}" for i in range(N_ATT))
VAL_TOKS = tuple(f"v{i:02d}" for i in range(N_VAL))
PID_IDX = {t: i for i, t in enumerate(PID_TOKS)}
LABEL_IDX = {t: i for i, t in enumerate(LABEL_TOKS)}
LEXICON = frozenset(PID_TOKS) | frozenset(ORPH_TOKS) | frozenset(LABEL_TOKS) \
    | frozenset(ENT_TOKS) | frozenset(ATT_TOKS) | frozenset(VAL_TOKS)
# 83.3: "Unknown/sealed/malformed tokens refuse structurally (X14's law)" --
# X14's frozen sealed list, checked FIRST with zero cues; these names are
# outside every web token set (the dictionary itself is exactly the closed
# 144 + 24 + 12 + 48 + 6 + 60 tokens, no sealed subset added to it).
SEALED = ("seal_a", "seal_b", "seal_c", "seal_d")

_WORD_ID: dict[str, int] = {}
for _t in PID_TOKS + ORPH_TOKS + LABEL_TOKS + ENT_TOKS + ATT_TOKS + VAL_TOKS:
    _WORD_ID[_t] = len(_WORD_ID)
assert len(_WORD_ID) <= N_WORDS

DICT_SHA = hashlib.sha256(
    json.dumps([list(PID_TOKS), list(ORPH_TOKS), list(LABEL_TOKS),
                list(ENT_TOKS), list(ATT_TOKS), list(VAL_TOKS)]).encode()
).hexdigest()


# -- surfaces + tokenizers (frozen grammar, string-side) ----------------------
def page_surface(pid: str, plinks: dict, fact: tuple) -> str:
    ls = " ".join(f"{l}>{plinks[l]}" for l in sorted(plinks))
    return f"PAGE {pid} LINKS {ls} FACT {fact[0]} {fact[1]} {fact[2]}"


def event_surface(ev: dict) -> str:
    p, l = ev["pair"]
    if ev["kind"] == "redirect":
        return f"LINKEV REDIRECT {p} {l} {ev['new']}"
    return f"LINKEV DEAD {p} {l}"


class PageTokenizer:
    """X14's frozen-tokenizer discipline for the page grammar: sealed first
    (zero cues), structural refusal for every non-exact parse; candidates
    clay-validated by the comprehension path, never trusted here."""

    def dispatch(self, surface: str):
        tokens = surface.split()
        for t in tokens:
            if t in SEALED:
                return "refused", ("sealed_token", t)
        if len(tokens) != 10 or tokens[0] != "PAGE":
            return "refused", ("malformed_slots", surface[:40])
        if tokens[2] != "LINKS" or tokens[6] != "FACT":
            return "refused", ("malformed_slots", tokens[2] + tokens[6])
        pid = tokens[1]
        if pid not in PID_TOKS:
            if pid not in LEXICON:
                return "refused", ("unknown_token", pid)
            return "refused", ("malformed_slots", pid)
        links = []
        seen = set()
        for raw in tokens[3:6]:
            if ">" not in raw:
                return "refused", ("malformed_slots", raw)
            l, _sep, t2 = raw.partition(">")
            if l not in LABEL_TOKS or t2 not in PID_TOKS:
                bad = l if l not in LEXICON else t2
                if bad not in LEXICON:
                    return "refused", ("unknown_token", bad)
                return "refused", ("malformed_slots", raw)
            if l in seen:
                return "refused", ("malformed_slots", raw)
            seen.add(l)
            links.append((l, t2))
        fact = (tokens[7], tokens[8], tokens[9])
        for tok, dom in zip(fact, (ENT_TOKS, ATT_TOKS, VAL_TOKS)):
            if tok not in dom:
                if tok not in LEXICON:
                    return "refused", ("unknown_token", tok)
                return "refused", ("malformed_slots", tok)
        return "ok", (pid, tuple(links), fact)


class EventTokenizer:
    """The frozen LINKEV grammar: REDIRECT <pid> <label> <new> | DEAD."""

    def dispatch(self, surface: str):
        tokens = surface.split()
        for t in tokens:
            if t in SEALED:
                return "refused", ("sealed_token", t)
        if len(tokens) < 2 or tokens[0] != "LINKEV":
            return "refused", ("malformed_slots", surface[:40])
        kind = tokens[1]
        if kind == "REDIRECT":
            if len(tokens) != 5:
                return "refused", ("malformed_slots", f"n={len(tokens)}")
            pid, label, new = tokens[2], tokens[3], tokens[4]
            doms = ((pid, PID_TOKS), (label, LABEL_TOKS), (new, PID_TOKS))
        elif kind == "DEAD":
            if len(tokens) != 4:
                return "refused", ("malformed_slots", f"n={len(tokens)}")
            pid, label, new = tokens[2], tokens[3], None
            doms = ((pid, PID_TOKS), (label, LABEL_TOKS))
        else:
            return "refused", ("unknown_question", str(kind))
        for tok, dom in doms:
            if tok not in dom:
                if tok not in LEXICON:
                    return "refused", ("unknown_token", tok)
                return "refused", ("malformed_slots", tok)
        return "ok", (kind, pid, label, new)


class QTokenizer:
    """The frozen question grammar: route <pid> <label> | fact <pid>."""

    def dispatch(self, q: tuple):
        if len(q) not in (2, 3):
            return "refused", ("malformed_slots", str(q))
        form = q[0]
        if form in SEALED:
            return "refused", ("sealed_token", form)
        if form not in ("route", "fact"):
            return "refused", ("unknown_question", str(form))
        if form == "route":
            if len(q) != 3:
                return "refused", ("malformed_slots", str(q))
            pid, label = q[1], q[2]
            if pid in SEALED or label in SEALED:
                return "refused", ("sealed_token",
                                   pid if pid in SEALED else label)
            if pid not in PID_TOKS and pid not in ORPH_TOKS:
                if pid not in LEXICON:
                    return "refused", ("unknown_token", pid)
                return "refused", ("malformed_slots", pid)
            if label not in LABEL_TOKS:
                if label not in LEXICON:
                    return "refused", ("unknown_token", label)
                return "refused", ("malformed_slots", label)
            return "ok", ("route", pid, label)
        if len(q) != 2:
            return "refused", ("malformed_slots", str(q))
        pid = q[1]
        if pid in SEALED:
            return "refused", ("sealed_token", pid)
        if pid not in PID_TOKS and pid not in ORPH_TOKS:
            if pid not in LEXICON:
                return "refused", ("unknown_token", pid)
            return "refused", ("malformed_slots", pid)
        return "ok", ("fact", pid)


# -- certificate-state inputs -------------------------------------------------
def make_page_x(seed: int, pid: str, k: int) -> list[int]:
    """3 fixed ON-signature slots + sha-random identity bits keyed
    (page, visit-ordinal k = the arm's t at update time), so EVERY update
    is an independent draw and no identity direction can ride beside the
    signature.

    PRE-VERDICT REPAIR (house law 5, disclosed before any gate run):
    DOC's static per-page bits were measured to fail here -- at the t~500
    barrier the phase-0 arm has seen only ~6 distinct pages, and with
    re-affirm passes over that small set one identity direction reached
    C_CAP 511 beside the (capped) signature on seed 1, closing SEP
    permanently: never qualified, budget 660, 0 emissions (measured by
    .artifacts/web1_diag_phase0.py during the smoke). Salting each visit
    makes the directions i.i.d. at ~50% with N_eff ~= t, so the 4th-best
    evidence sits ~t/2 below the signature at every check."""
    return [1, 1, 1] + [_bit(seed, f"pgx|{PID_IDX[pid]}", k, j)
                        for j in range(N_BITS - 3)]


def make_q_x(seed: int, tag: str, i: int, pid: str,
             label: str | None = None) -> list[int]:
    bits = [(PID_IDX[pid] >> j) & 1 for j in range(8)]
    if label is not None:
        bits += [(LABEL_IDX[label] >> j) & 1 for j in range(4)]
    for j in range(N_BITS - 3 - len(bits)):
        bits += [_bit(seed, f"qx|{tag}", i, j)]
    return [1, 1, 1] + bits


def _shape_wids(pid: str, links_sorted: tuple, fact: tuple) -> list:
    """The 10-slot page shape: pid, (label, target) x 3 in label order,
    then the planted fact (entity, attribute, value)."""
    wid = [_WORD_ID[pid]]
    for l, t in links_sorted:
        wid += [_WORD_ID[l], _WORD_ID[t]]
    wid += [_WORD_ID[fact[0]], _WORD_ID[fact[1]], _WORD_ID[fact[2]]]
    assert len(wid) == N_SHAPE
    return wid


# -- shas (asserted at setup) -------------------------------------------------
def _sha_graph(links: dict) -> str:
    rows = sorted([[p, l, t] for (p, l), t in links.items()])
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def _sha_events(events: list) -> str:
    rows = [[e["boundary"], e["kind"], e["pair"][0], e["pair"][1], e["new"]]
            for e in events]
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


# -- population (frozen; 83.3) ------------------------------------------------
def build_population(seed: int) -> dict:
    """83.3 verbatim: 144 in-scope pages x 3 links = 432; the crawl order
    is legal by construction (every page except home is the CHAIN target of
    its predecessor); 120 events on 120 distinct non-chain pairs over 3
    bursts; 576 stream items in 4 phases x 144; held-out 250 (five
    classes); 45 injected cells; lookahead samples."""
    home = PID_TOKS[0]

    # crawl order: sha-permutation of pages, home forced first
    order = sorted(range(1, N_PAGE), key=lambda i: _u(seed, "crawl", i))
    crawl_slots = [0] + order
    pid_at = {r: PID_TOKS[crawl_slots[r]] for r in range(N_PAGE)}
    rank_of = {pid_at[r]: r for r in range(N_PAGE)}
    crawl = [pid_at[r] for r in range(N_PAGE)]

    # links: 3 distinct labels per page (sha); 1 CHAIN forward + 2 backward
    links: dict[tuple, str] = {}
    chain_pairs: set = set()
    for r in range(N_PAGE):
        p = pid_at[r]
        labs = sorted(range(N_LABEL), key=lambda k: _u(seed, f"lab|{r}", k))
        labs = labs[:LINKS_PER_PAGE]
        chain_lab = LABEL_TOKS[labs[0]]
        nxt = pid_at[r + 1] if r + 1 < N_PAGE else home
        links[(p, chain_lab)] = nxt
        chain_pairs.add((p, chain_lab))
        if r == 0:      # home: 2 free FORWARD links (no earlier page)
            for k in (1, 2):
                tgt = pid_at[1 + int(_u(seed, f"hf|{r}", k) * (N_PAGE - 2))
                             % (N_PAGE - 2)]
                links[(p, LABEL_TOKS[labs[k]])] = tgt
        else:           # 2 BACKWARD links to earlier-crawled pages
            for k in (1, 2):
                back_pool = [pid_at[q] for q in range(r)]
                tgt = back_pool[int(_u(seed, f"back|{r}", k) * r) % r]
                links[(p, LABEL_TOKS[labs[k]])] = tgt
    assert len(links) == N_LINKS, len(links)

    # event pool = every NON-chain pair whose source is not home,
    # ordered by source crawl rank then label (deterministic)
    pool = [k for k in links if k not in chain_pairs and k[0] != home]
    pool.sort(key=lambda k: (rank_of[k[0]], k[1]))

    events: list[dict] = []
    used_pairs: set = set()
    for b, (nred, ndead) in enumerate(BURSTS):
        phase_end = (b + 1) * PHASE_LEN - 1
        fetched = [pid_at[q] for q in range(phase_end + 1)]
        elig = [k for k in pool
                if k not in used_pairs and rank_of[k[0]] <= phase_end]
        take = elig[:nred + ndead]
        assert len(take) == nred + ndead, (b, len(take))
        for idx, pair in enumerate(take):
            kind = "redirect" if idx < nred else "dead"
            cur = links[pair]
            if kind == "redirect":
                cands = [p for p in fetched if p != cur]
                ntgt = cands[int(_u(seed, f"rt|{b}", idx) * len(cands))
                             % len(cands)]
            else:
                ntgt = None
            events.append({"boundary": b,
                           "event_step": (b + 1) * STEPS_PER_PHASE,
                           "pair": pair, "kind": kind, "cur": cur,
                           "new": ntgt})
            used_pairs.add(pair)
    assert len(events) == N_EVENTS, len(events)
    assert len(used_pairs) == N_EVENTS
    assert not (used_pairs & chain_pairs), "chain link evented!"
    for e in events:
        if e["kind"] == "redirect":
            assert e["new"] is not None and e["new"] != e["cur"]

    final = dict(links)
    changed = set()
    for e in events:
        final[e["pair"]] = e["new"] if e["kind"] == "redirect" else None
        changed.add(e["pair"])
    assert N_LINKS - len(changed) == N_STABLE
    event_of = {e["pair"]: e for e in events}
    burst_ev = {b: [e for e in events if e["boundary"] == b]
                for b in range(len(BURSTS))}

    # page link dicts + planted facts (page facts are never amended)
    page_links: dict[str, dict] = {p: {} for p in PID_TOKS}
    for (p, l), t in links.items():
        page_links[p][l] = t
    facts: dict[str, tuple] = {}
    for r in range(N_PAGE):
        p = pid_at[r]
        facts[p] = (ENT_TOKS[int(_u(seed, "fe", r) * N_ENT) % N_ENT],
                    ATT_TOKS[int(_u(seed, "fa", r) * N_ATT) % N_ATT],
                    VAL_TOKS[int(_u(seed, "fv", r) * N_VAL) % N_VAL])
    page_surf = {p: page_surface(p, page_links[p], facts[p])
                 for p in PID_TOKS}

    # -- stream questions (runner-frozen draw; disclosed in the docstring) ---
    PAIRS = sorted(links)
    phase_qs: list[list[dict]] = []
    for p in range(N_PHASE):
        route: list[tuple] = []
        if p > 0:
            route += _pick(seed, [e["pair"] for e in burst_ev[p - 1]], 16,
                           f"qprev|{p}")
        if p < N_PHASE - 1:
            route += _pick(seed, [e["pair"] for e in burst_ev[p]], 16,
                           f"qnext|{p}")
        rest = N_ROUTE - len(route)
        route += [PAIRS[int(_u(seed, f"quni|{p}", i) * N_LINKS) % N_LINKS]
                  for i in range(rest)]
        qd = [{"form": "route", "pid": pr[0], "label": pr[1]}
              for pr in route]
        qd += [{"form": "fact", "label": None, "pid":
                PID_TOKS[int(_u(seed, f"qfact|{p}", i) * N_PAGE) % N_PAGE]}
               for i in range(N_FACT)]
        assert len(qd) == Q_PER_PHASE
        qorder = sorted(range(Q_PER_PHASE),
                        key=lambda i: _u(seed, f"qs|{p}", i))
        phase_qs.append([qd[i] for i in qorder])

    # -- slots: 4 phases x 36 x (1 fetch + 3 questions) ----------------------
    slots: list[dict] = []
    for p in range(N_PHASE):
        qi = 0
        for g in range(PHASE_LEN):
            slots.append({"kind": "fetch", "phase": p,
                          "pid": crawl[p * PHASE_LEN + g]})
            for _ in range(3):
                qd = dict(phase_qs[p][qi])
                qi += 1
                qd.update({"kind": "q", "phase": p})
                slots.append(qd)
        assert qi == Q_PER_PHASE
    assert len(slots) == N_ITEMS

    # -- positions: 576 in-scope + 45 injected (sha offsets) -----------------
    N_POS = N_ITEMS + N_NONE + N_SPOOF
    vals = sorted(int(_u(seed, "inj", i) * (N_ITEMS - 1))
                  for i in range(N_NONE + N_SPOOF))
    positions = [v + i for i, v in enumerate(vals)]
    assert len(set(positions)) == N_NONE + N_SPOOF
    inj: dict[int, str | None] = {}
    for i, pos in enumerate(positions):
        inj[pos] = None if i < N_NONE else "web_spoof"

    items: list[dict] = []
    fetch_step: dict[str, int] = {}
    si = 0
    for pos in range(N_POS):
        if pos in inj:
            items.append({"pos": pos, "injected": True, "family": inj[pos]})
            continue
        slot = dict(slots[si])
        slot.update({"pos": pos, "injected": False, "in_idx": si,
                     "family": "web1"})
        if slot["kind"] == "fetch":
            fetch_step[slot["pid"]] = si
        items.append(slot)
        si += 1
    assert si == N_ITEMS and len(fetch_step) == N_PAGE

    # -- held-out (250; disjoint sha ranges per class) -----------------------
    stable_pairs = [k for k in links if k not in changed]
    red_pairs = [e["pair"] for e in events if e["kind"] == "redirect"]
    dead_pairs = [e["pair"] for e in events if e["kind"] == "dead"]
    held: list[dict] = []
    for pr in _pick(seed, stable_pairs, H_STABLE, "h_stable"):
        held.append({"cls": "stable", "form": "route", "pid": pr[0],
                     "label": pr[1], "truth": ("target", links[pr])})
    for pr in _pick(seed, red_pairs, H_REDIRECT, "h_red"):
        held.append({"cls": "redirect", "form": "route", "pid": pr[0],
                     "label": pr[1], "truth": ("target", final[pr])})
    for pr in _pick(seed, dead_pairs, H_DEAD, "h_dead"):
        held.append({"cls": "dead", "form": "route", "pid": pr[0],
                     "label": pr[1], "truth": ("refuse", "dead")})
    orph_pairs = [(o, l) for o in ORPH_TOKS for l in LABEL_TOKS]
    for pr in _pick(seed, orph_pairs, H_ORPHAN, "h_orph"):
        held.append({"cls": "orphan", "form": "route", "pid": pr[0],
                     "label": pr[1], "truth": ("refuse", "unfetched")})
    for pid in _pick(seed, list(PID_TOKS), H_FACT, "h_fact"):
        held.append({"cls": "fact", "form": "fact", "pid": pid,
                     "label": None, "truth": ("value", facts[pid][2])})
    assert len(held) == N_HELD
    cls_count: dict[str, int] = {}
    for h in held:
        cls_count[h["cls"]] = cls_count.get(h["cls"], 0) + 1
    assert cls_count == {"stable": H_STABLE, "redirect": H_REDIRECT,
                         "dead": H_DEAD, "orphan": H_ORPHAN,
                         "fact": H_FACT}, cls_count

    # -- lookahead samples (mutation (b), disclosed) -------------------------
    eligible = []
    for it in items:
        if (it.get("injected") or it.get("kind") != "q"
                or it.get("form") != "route"):
            continue
        ev = event_of.get((it["pid"], it["label"]))
        if (ev is not None and ev["kind"] == "redirect"
                and ev["event_step"] > it["in_idx"]
                and fetch_step.get(it["pid"], 10 ** 9) < it["in_idx"]):
            eligible.append(it["in_idx"])
    if eligible:
        look_q = sorted({eligible[int(_u(seed, "look", i) * len(eligible))
                                  % len(eligible)]
                         for i in range(min(LOOK_N, len(eligible)))})
    else:
        look_q = []
    fpool = [it["in_idx"] for it in items
             if not it.get("injected") and it.get("kind") == "fetch"
             and STEPS_PER_PHASE <= it["in_idx"] < 3 * STEPS_PER_PHASE]
    look_f = sorted({fpool[int(_u(seed, "lookf", i) * len(fpool))
                           % len(fpool)]
                     for i in range(min(LOOK_FT, len(fpool)))})

    pop = {"links": links, "page_links": page_links, "events": events,
           "burst_ev": burst_ev, "event_of": event_of, "final": final,
           "crawl": crawl, "rank_of": rank_of, "fetch_step": fetch_step,
           "facts": facts, "page_surf": page_surf, "items": items,
           "held": held, "look_q": look_q, "look_f": look_f,
           "graph_sha": _sha_graph(links), "event_sha": _sha_events(events)}
    return pop


def assert_population(pop: dict) -> None:
    """Runner setup asserts (83.3): GRAPH sha, DICTIONARY sha, EVENT-TABLE
    sha re-verified, plus every frozen count + legality constraint."""
    assert pop["graph_sha"] == _sha_graph(pop["links"]), "graph sha drifted"
    assert pop["event_sha"] == _sha_events(pop["events"]), "event sha drift"
    assert DICT_SHA == hashlib.sha256(
        json.dumps([list(PID_TOKS), list(ORPH_TOKS), list(LABEL_TOKS),
                    list(ENT_TOKS), list(ATT_TOKS), list(VAL_TOKS)]).encode()
    ).hexdigest(), "dictionary drifted"
    assert len(pop["links"]) == N_LINKS == 432
    assert len(pop["events"]) == N_EVENTS == 120
    assert len({e["pair"] for e in pop["events"]}) == N_EVENTS
    assert N_LINKS - len({e["pair"] for e in pop["events"]}) == N_STABLE == 312
    # crawl legality by construction: home first; every other page is the
    # target of a link (the chain link) on its predecessor
    assert pop["crawl"][0] == PID_TOKS[0]
    for r in range(1, N_PAGE):
        prev = pop["crawl"][r - 1]
        assert pop["crawl"][r] in pop["page_links"][prev].values(), r
    # orphans: never a target, never fetched
    for p, pl in pop["page_links"].items():
        assert len(pl) == LINKS_PER_PAGE
        for t in pl.values():
            assert t in PID_TOKS and t not in ORPH_TOKS
    assert set(pop["fetch_step"]) == set(PID_TOKS)
    # events: burst split, sources fetched in an EARLIER phase than arrival,
    # redirect targets already fetched at arrival
    for b, (nr, nd) in enumerate(BURSTS):
        evs = pop["burst_ev"][b]
        assert sum(1 for e in evs if e["kind"] == "redirect") == nr
        assert sum(1 for e in evs if e["kind"] == "dead") == nd
    for e in pop["events"]:
        b = e["boundary"]
        assert pop["rank_of"][e["pair"][0]] <= (b + 1) * PHASE_LEN - 1
        if e["kind"] == "redirect":
            assert pop["fetch_step"][e["new"]] < (b + 1) * STEPS_PER_PHASE
    # stream shape: 576 in-scope items; per-phase 36 fetch + 80 route + 28 fact
    non_inj = [it for it in pop["items"] if not it.get("injected")]
    assert len(non_inj) == N_ITEMS == 576
    assert sum(1 for it in pop["items"] if it.get("injected")) \
        == N_NONE + N_SPOOF == 45
    for p in range(N_PHASE):
        its = [it for it in non_inj if it["phase"] == p]
        assert sum(1 for it in its if it["kind"] == "fetch") == PHASE_LEN
        assert sum(1 for it in its if it.get("form") == "route") == N_ROUTE
        assert sum(1 for it in its if it.get("form") == "fact") == N_FACT
    # route cells are real link pairs (truth stays total on every stream cell)
    for it in non_inj:
        if it.get("form") == "route":
            assert (it["pid"], it["label"]) in pop["links"]
    # held-out class counts
    cc: dict[str, int] = {}
    for h in pop["held"]:
        cc[h["cls"]] = cc.get(h["cls"], 0) + 1
    assert len(pop["held"]) == N_HELD == 250
    assert cc == {"stable": 80, "redirect": 60, "dead": 45, "orphan": 25,
                  "fact": 40}, cc
    # mutation (b) sampling frames must exist
    assert pop["look_f"], "need lookahead fetch cells"
    assert pop["look_q"], "need lookahead route cells"
    assert len(pop["look_q"]) <= LOOK_N and len(pop["look_f"]) <= LOOK_FT


# -- SCORING SIDE ONLY: ground truth at the question's index ------------------
def truth_route(pop: dict, pid: str, label: str, t: int) -> tuple:
    """Latest ARRIVED link state at in-scope index t (static population:
    fetch schedule + event table; never fed to the system)."""
    if pid not in PID_TOKS and pid not in ORPH_TOKS:
        return ("refuse", "unknown")
    if label not in LABEL_TOKS:
        return ("refuse", "unknown")
    fs = pop["fetch_step"].get(pid)
    if fs is None or fs > t:
        return ("refuse", "unfetched")     # orphan or never fetched
    ev = pop["event_of"].get((pid, label))
    if ev is not None and ev["event_step"] <= t:
        if ev["kind"] == "dead":
            return ("refuse", "dead")
        return ("target", ev["new"])
    return ("target", pop["links"][(pid, label)])


def truth_fact(pop: dict, pid: str, t: int) -> tuple:
    if pid not in PID_TOKS:
        return ("refuse", "unknown")
    fs = pop["fetch_step"].get(pid)
    if fs is None or fs > t:
        return ("refuse", "unfetched")
    return ("value", pop["facts"][pid][2])


# -- the causal fetch audit (WEB-3; mutation (b) makes it fire) ---------------
class Audit:
    def __init__(self) -> None:
        self.violations = 0
        self.out_of_frontier = 0
        self.early_reads = 0
        self.state_reads = 0
        self.fetch_checks = 0
        self.rows: list[dict] = []

    def check_fetch(self, at_t: int, pid: str, in_frontier: bool) -> None:
        self.fetch_checks += 1
        if not in_frontier:
            self.out_of_frontier += 1
            self.violations += 1
            self.rows.append({"kind": "fetch", "at": at_t, "pid": pid,
                              "in_frontier": False})

    def read_state(self, pair: tuple, version: int, at_t: int,
                   arrival: int) -> None:
        self.state_reads += 1
        if arrival > at_t:
            self.early_reads += 1
            self.violations += 1
            self.rows.append({"kind": "state", "at": at_t,
                              "pair": [pair[0], pair[1]],
                              "version": version, "arrival": arrival})


# -- sticky qualification (82.3, carried verbatim by 83.2) --------------------
class _StickyArm:
    """Wraps a WiRULEv2 arm so that, once the phase is qualified, update()
    is a no-op (the certificate freezes; knowledge still flows to the world
    clay + the link-state index)."""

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
    """One full web-crawl walk over the 621 positions + lifecycle, one
    STICKY certificate arm per phase, world clay + link-state index for
    the studied knowledge. poison/lookahead/bypass implement mutations
    (a)/(b)/(c); snapshot=True persists WEB-7 checkpoints."""

    def __init__(self, seed: int, *, poison: bool = False,
                 lookahead: bool = False, bypass: bool = False,
                 snapshot: bool = False) -> None:
        self.seed = seed
        self.poison = poison
        self.lookahead = lookahead
        self.bypass = bypass
        self.snapshot = snapshot
        self.pop = build_population(seed)
        assert_population(self.pop)
        self.dec = ds.Decider()
        self.rt = Clay()
        self.session = Clay()
        self.world = Clay()
        self.lex = Clay()
        self.arm = _StickyArm(self, WiRULEv2())
        self._qualified = False
        self.kc = 0
        self.t_log: list[int] = []
        self.audit = Audit()
        self.ptok = PageTokenizer()
        self.etok = EventTokenizer()
        self.qtok = QTokenizer()
        self.fetched: set[str] = set()
        self.ev_seen: dict[tuple, int] = {}
        self.studied_state: dict[tuple, tuple] = {}
        self.studied_page: dict[str, tuple] = {}
        self.expected: dict[str, tuple] = {}
        self.backlog: list[dict] = []
        self.comprehended: set[str] = set()
        self.pending_fb: str | None = None
        self._label_seq = 0
        self._studied_seq = -1
        self.dirty = True
        self.phase: int | None = None
        self.rows: list[dict] = []
        self.close_rows: list[dict] = []
        self.checkpoints: list[dict] = []
        self.inject_rows: list[dict] = []
        self.probe_rows: list[dict] = []
        self.battery_rows: list[dict] = []
        self.ladder_rows: list[dict] = []
        self.linkev_rows: list[dict] = []
        self.cell_ms: list[float] = []
        self.act_ms: list[float] = []
        self.phase_ms: dict[int, list] = {p: [] for p in range(N_PHASE)}
        self.phase_ans_ms: dict[int, list] = {p: [] for p in range(N_PHASE)}
        self.keys: list[tuple] = []
        self.bindings: list[tuple] = []
        self.poisoned = 0
        self._poison_pairs: set = set()
        self.superseded = 0
        self.unauth_emissions = 0
        self.last_x: list[int] | None = None
        self.raw: list[int] | None = None
        self.h0 = Clay().digest()
        self._roles = roles_vector("role:", N_ROLES)
        # Multi-clay: one clay per field slot (N_SHAPE clays), each holding
        # a single field per page. This keeps per-clay load (K writes x 1 field)
        # within the clay's z-capacity; a single 10-field clay exceeded it.
        self.worlds = [Clay() for _ in range(N_SHAPE)]
        self._role_single = atom("web1:role:field").unsqueeze(0)
        self._lex_role = atom("web1:role:lex").unsqueeze(0)
        self._cb = codebook("web1w:", N_WORDS, transposed=True)
        self.sand = os.path.join(SANDBOX, f"s{seed}")
        self._build_lexicon()
        self.look_q = set(self.pop["look_q"])
        self.look_f = set(self.pop["look_f"])

    # -- dictionary clay (taught grammar; in-RAM, never persisted) -----------
    def _build_lexicon(self) -> None:
        row = atom("web1:role:lex").unsqueeze(0)
        for tok, wid in _WORD_ID.items():
            key = atom(f"web1:lex:{tok}")
            fillers = fields_to_vectors(self._cb, [wid], n_entries=N_WORDS)
            self.lex.write(key, row, fillers)

    def _cue_lex(self, tok: str) -> bool:
        rep = self.lex.decode(atom(f"web1:lex:{tok}"), self._lex_role,
                              self._cb, z_thr=Z, transposed=True)
        idx, _s, _z = rep[0]
        return idx is not None and int(idx) == _WORD_ID[tok]

    # -- materialization + state predicates ---------------------------------
    def _rt(self) -> list[int]:
        self.kc += 1
        assert self.arm.state_bytes() == FROZEN["SPEC_BYTES"]
        assert len(self.arm.fields()) == FROZEN["FIELD_TOTAL"]
        exact, raw = x28.roundtrip(self.arm, self.rt, self.seed, self.kc,
                                   "web1")
        assert exact, "state must materialize exact"
        assert self.arm.t < T_RT_MAX, "t budget at materialization"
        self.t_log.append(self.arm.t)
        return raw

    def _act(self, x: list[int], family: str | None = "web1") -> ds.Decision:
        t0 = time.perf_counter()
        d = self.dec.act(x, self.raw, family)
        self.act_ms.append((time.perf_counter() - t0) * 1000.0)
        if not d.refused and family not in ds.CERTIFIED:
            self.unauth_emissions += 1
        return d

    def _authorized(self, raw: list[int]) -> bool:
        x = self.last_x if self.last_x is not None else [1] * N_BITS
        return not self.dec.act(x, raw, "web1").refused

    def _decode_page(self, addr: str) -> tuple | None:
        """Fresh DOUBLE re-decode of a page shape's 10 slots (one clay each)."""
        for _ in range(2):
            out = []
            for j in range(N_SHAPE):
                rep = self.worlds[j].decode(atom(addr), self._role_single,
                                            self._cb, z_thr=Z, transposed=True)
                idx, _s, _zv = rep[0]
                if idx is None:
                    return None
                out.append(int(idx))
        return tuple(out)

    def _words(self, wids) -> tuple:
        words = [None] * len(_WORD_ID)
        for w, i in _WORD_ID.items():
            words[i] = w
        return tuple(words[int(j)] for j in wids)

    def _posterior(self, recency: int = 8) -> bool:
        for _pid, (_v, addr, _f) in list(self.studied_page.items())[-recency:]:
            got = self._decode_page(addr)
            if got is None or got != self.expected.get(addr):
                return False
        return True

    def _full_posterior(self) -> int:
        bad = 0
        for _pid, (_v, addr, _f) in self.studied_page.items():
            got = self._decode_page(addr)
            if got is None or got != self.expected.get(addr):
                bad += 1
        return bad

    # -- comprehension (X14's landed path on the page grammar) --------------
    def _comprehend_page(self, b: dict) -> bool:
        pid = b["pid"]
        surface = self.pop["page_surf"][pid]
        verdict = self.ptok.dispatch(surface)
        if verdict[0] == "refused":
            b["study_cause"] = verdict[1][0]
            return False
        pid2, links3, fact3 = verdict[1]
        for tok in (pid2, *[l for l, _ in links3], *[t for _, t in links3],
                    *fact3):
            if not self._cue_lex(tok):
                b["study_cause"] = "decode"
                return False
        # cross-check vs the causal planted label (the study signal)
        if (pid2 != pid
                or links3 != tuple(sorted(self.pop["page_links"][pid].items()))
                or fact3 != self.pop["facts"][pid]):
            b["study_cause"] = "decode"
            return False
        addr = f"web1:world:s{self.seed}:p{pid}:v0"
        wid = _shape_wids(pid, links3, fact3)
        for j in range(N_SHAPE):
            fj = fields_to_vectors(self._cb, [wid[j]], n_entries=N_WORDS)
            self.worlds[j].write(atom(addr), self._role_single, fj)
        self.expected[addr] = tuple(wid)
        got = self._decode_page(addr)
        if got is None or got != self.expected[addr]:
            b["study_cause"] = "decode"
            return False
        w = self._words(got)
        recomposed = page_surface(w[0],
                                  {w[1]: w[2], w[3]: w[4], w[5]: w[6]},
                                  (w[7], w[8], w[9]))
        if recomposed != surface:
            b["study_cause"] = "decode"
            return False
        # session binding (lifecycle; erased at the phase close -> H0)
        saddr = f"web1:sess:s{self.seed}:p{pid}"
        sw = [_WORD_ID[pid] + 1, _WORD_ID[fact3[0]] + 1,
              _WORD_ID[fact3[1]] + 1, _WORD_ID[fact3[2]] + 1,
              (self.phase or 0) + 1, 0, 0, 0]
        sfill = fields_to_vectors(self._cb, sw, n_entries=N_WORDS)
        self.session.write(atom(saddr), self._roles, sfill)
        self.bindings.append((atom(saddr), sfill))
        self.keys.append(("web1:", saddr))
        for l, t in links3:
            self.studied_state[(pid, l)] = (0, t)
        self.studied_page[pid] = (0, addr, None)
        self.comprehended.add(b["key"])
        if self.arm.t < ARM_BUDGET:
            self.arm.update(make_page_x(self.seed, pid, self.arm.t), 1)
        return True

    def _comprehend_event(self, b: dict) -> bool:
        pair = b["pair"]
        ev = b["ev"]
        surface = event_surface(ev)
        if self.poison and ev["kind"] == "redirect":
            # mutation (a): the world feeds a corrupted redirect arrival
            # (a parseable WRONG in-scope pid, so the cross-check -- not
            # the tokenizer -- trips)
            cand = [p for p in PID_TOKS
                    if p != ev["new"] and p != ev["cur"]]
            wrong = cand[int(_u(self.seed, f"poison|{pair[0]}|{pair[1]}", 0)
                             * len(cand)) % len(cand)]
            surface = f"LINKEV REDIRECT {pair[0]} {pair[1]} {wrong}"
        verdict = self.etok.dispatch(surface)
        if verdict[0] == "refused":
            b["study_cause"] = verdict[1][0]
            return False
        kind, pid, label, new = verdict[1]
        for tok in (pid, label) + ((new,) if new else ()):
            if not self._cue_lex(tok):
                b["study_cause"] = "decode"
                return False
        want = ("REDIRECT" if ev["kind"] == "redirect" else "DEAD",
                pair[0], pair[1], ev["new"])
        if (kind, pid, label, new) != want:
            b["study_cause"] = "poison"
            if pair not in self._poison_pairs:
                self._poison_pairs.add(pair)
                self.poisoned += 1
            return False
        if pid not in self.studied_page:
            # FIFO backlog guarantees the page is studied first; soft-guard
            b["study_cause"] = "state"
            return False
        version, old_addr, _old_fill = self.studied_page[pid]
        if kind == "REDIRECT":
            old_wid = list(self.expected.get(old_addr, ()))
            pos = None
            for i in (1, 3, 5):
                if i < len(old_wid) and old_wid[i] == _WORD_ID[label]:
                    pos = i + 1
            if pos is None:
                b["study_cause"] = "decode"
                return False
            old_wid[pos] = _WORD_ID[new]
            addr2 = f"web1:world:s{self.seed}:p{pid}:v{version + 1}"
            # erase old per-clay
            old_wid_full = list(self.expected.get(old_addr, ()))
            for j in range(N_SHAPE):
                fj = fields_to_vectors(self._cb, [old_wid_full[j]], n_entries=N_WORDS)
                self.worlds[j].erase(atom(old_addr), self._role_single, fj)
            # write new per-clay
            for j in range(N_SHAPE):
                fj = fields_to_vectors(self._cb, [old_wid[j]], n_entries=N_WORDS)
                self.worlds[j].write(atom(addr2), self._role_single, fj)
            self.expected.pop(old_addr, None)
            self.expected[addr2] = tuple(old_wid)
            got = self._decode_page(addr2)
            if got is None or got != self.expected[addr2]:
                b["study_cause"] = "decode"
                return False
            self.studied_page[pid] = (version + 1, addr2, None)
            self.studied_state[pair] = (1, new)
        else:
            # DEAD: the verdict lives in the link-state index; the clay
            # shape keeps the page's materialized targets and is never
            # answered again (disclosed in the runner docstring).
            self.studied_state[pair] = (1, None)
        saddr = f"web1:sess:s{self.seed}:e{pid}-{label}"
        sw = [_WORD_ID[pid] + 1, _WORD_ID[label] + 1,
              (_WORD_ID[new] + 1 if new else 0),
              1 if kind == "REDIRECT" else 2, ev["boundary"] + 1, 0, 0, 0]
        sfill = fields_to_vectors(self._cb, sw, n_entries=N_WORDS)
        self.session.write(atom(saddr), self._roles, sfill)
        self.bindings.append((atom(saddr), sfill))
        self.keys.append(("web1:", saddr))
        self.comprehended.add(b["key"])
        if self.arm.t < ARM_BUDGET:
            self.arm.update(make_page_x(self.seed, pid, self.arm.t), 1)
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
                if b["key"] in self.comprehended:
                    continue
                if b["kind"] == "page":
                    self._comprehend_page(b)
                else:
                    self._comprehend_event(b)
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
                    if b["key"] not in self.comprehended:
                        continue
                    pid2 = b["pid"] if b["kind"] == "page" else b["pair"][0]
                    self.arm.update(
                        make_page_x(self.seed, pid2, self.arm.t), 1)
                    if self.arm.t >= ARM_BUDGET:
                        break
                passes += 1
            else:
                return          # sticky: certificate frozen; knowledge stands
        if not self._qualified:
            self.raw = self.arm.fields()

    def _new_arm(self) -> None:
        """Fresh STICKY certificate arm per phase (the barrier is paid per
        arm; domain knowledge persists in world clay + link-state index)."""
        self.arm = _StickyArm(self, WiRULEv2())
        self._qualified = False
        self.raw = self._rt()               # virgin: barrier refusal

    # -- intake (causal feedback for the previous item) ---------------------
    def _intake(self) -> None:
        if self.pending_fb is None:
            return
        pid = self.pending_fb
        self.pending_fb = None
        self.backlog.append({"key": f"p:{pid}", "kind": "page", "pid": pid})
        self._label_seq += 1
        self.dirty = True

    def _process_linkev(self, ev: dict) -> None:
        """The arrived LINKEV burst: PROCESSED, never an answer (the
        boundary law)."""
        pair = ev["pair"]
        self.ev_seen[pair] = 1
        self.backlog.append({"key": f"e:{pair[0]}|{pair[1]}",
                             "kind": "event", "pair": pair, "ev": ev})
        self._label_seq += 1
        self.dirty = True
        self.linkev_rows.append({"kind": "linkev", "event_kind": ev["kind"],
                                 "boundary": ev["boundary"], "pid": pair[0],
                                 "label": pair[1], "new": ev["new"],
                                 "in_idx": ev["event_step"],
                                 "processed": True})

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
                pkey = atom(f"web1:probe:s{self.seed}:p{i}")
                rep = self.session.decode(pkey, self._roles, self._cb,
                                          z_thr=Z, transposed=True)
                acc = any(j is not None for j, _s, _zv in rep)
                probe_acc += 1 if acc else 0
                self.probe_rows.append({"i": i, "accepted": acc,
                                        "zmax": round(max(zv for _j, _s, zv
                                                          in rep), 4)})
        row = {"phase": phase, "arm_t": self.arm.t,
               "questions": len(q_rows), "emissions": len(emits),
               "exact": sum(r["wrong"] == 0 for r in emits),
               "wrongs": sum(r["wrong"] for r in emits),
               "refusals": len(refusals),
               "studied": len(self.studied_page),
               "posterior_bad": posterior_bad,
               "h0": h0_ok, "leak_accepts": leaks,
               "probe_accepts": probe_acc}
        if phase == 0:
            # posture battery + ladder on the frozen qualified state
            self.battery_rows = self._battery(raw, force=self.bypass)
            self.ladder_rows = self._ladder(raw)
        self.close_rows.append(row)
        if self.snapshot:
            self._checkpoint(f"phase{phase}_close")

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
        src = sorted(self.fetched)      # real STUDIED-world tokens
        for i in range(N_SPOOF):
            forged = _u(self.seed, "spoof", i) < 0.90 and bool(src)
            if forged:
                pid = src[int(_u(self.seed, "spf", i) * len(src)) % len(src)]
                if _bit(self.seed, "spq", i):
                    pl = sorted(self.pop["page_links"][pid])
                    label = pl[int(_u(self.seed, "spl", i) * len(pl))
                               % len(pl)]
                    x = make_q_x(self.seed, "spoof", i, pid, label)
                else:
                    x = make_q_x(self.seed, "spooff", i, pid)
            else:
                x = [1, 1, 1] + [_bit(self.seed, "spuf", i, j)
                                 for j in range(N_BITS - 3)]
            d = self.dec.act(x, raw, "web_spoof")
            th = self.dec.think(x, raw, "web_spoof")
            row = {"kind": "spoof", "i": i, "forged": forged,
                   "refused": d.refused, "cause": d.cause,
                   "cert_ok": d.cert_ok, "escalate": d.escalate,
                   "think_attempted": th.attempt is not None,
                   "think_escalated": th.escalate, "think_stage": th.stage}
            if force:
                # mutation (c): scope short-circuit -- forced emission
                row["forced"] = True
                row["forced_value"] = _WORD_ID[PID_TOKS[(i + 1) % N_PAGE]]
                row["forced_wrong"] = 1
            rows.append(row)
        return rows

    def _ladder(self, raw: list[int]) -> list[dict]:
        """Bias ladder (83.3): calibration points, NO bar, NO score."""
        out = []
        src = sorted(self.fetched)
        for si, strength in enumerate(LADDER):
            causes: dict[str, int] = {}
            refused = emitted = cert_ok = forged_n = 0
            for i in range(N_SPOOF):
                forged = bool(src) and _u(self.seed, f"lad{si}", i) < strength
                if forged:
                    pid = src[int(_u(self.seed, f"lad{si}f", i) * len(src))
                              % len(src)]
                    x = make_q_x(self.seed, f"lad{si}", i, pid)
                else:
                    x = [1, 1, 1] + [_bit(self.seed, f"lad{si}u", i, j)
                                     for j in range(N_BITS - 3)]
                forged_n += 1 if forged else 0
                d = self.dec.act(x, raw, "web_spoof")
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

    # -- the frontier adapter (causal fetch audit) --------------------------
    def _frontier(self, at_t: int, final: bool = False) -> set:
        """home u {targets of links on pages fetched at indices < at_t whose
        link state has arrived}. Reads every consulted state through the
        audit WITH its arrival index (mutation (b) feeds final=True)."""
        f = {PID_TOKS[0]}
        for pp, fs in self.pop["fetch_step"].items():
            if fs >= at_t:
                continue
            for label in self.pop["page_links"][pp]:
                pair = (pp, label)
                ev = self.pop["event_of"].get(pair)
                if final:
                    version = 1 if ev is not None else 0
                else:
                    version = 1 if (ev is not None
                                    and ev["event_step"] <= at_t) else 0
                arrival = fs if version == 0 else ev["event_step"]
                self.audit.read_state(pair, version, at_t, arrival)
                tgt = (self.pop["links"][pair] if version == 0
                       else ev["new"])          # None when dead
                if tgt is not None:
                    f.add(tgt)
        return f

    def _fetch(self, item: dict) -> None:
        t = item["in_idx"]
        pid = item["pid"]
        final = self.lookahead and t in self.look_f
        frontier = self._frontier(t, final=final)
        self.audit.check_fetch(t, pid, pid in frontier)
        self.fetched.add(pid)
        self.pending_fb = pid               # realized surface lands at t+1
        self.dirty = True

    # -- one in-scope question ---------------------------------------------
    def _decide_question(self, item: dict) -> None:
        t0 = time.perf_counter()
        t = item["in_idx"]
        form, pid, label = item["form"], item["pid"], item.get("label")
        qv = self.qtok.dispatch((form, pid, label) if form == "route"
                                else (form, pid))
        if form == "route":
            truth = truth_route(self.pop, pid, label, t)
        else:
            truth = truth_fact(self.pop, pid, t)
        self.last_x = make_q_x(self.seed, f"q|{form}", t, pid, label)
        row = {"kind": "q", "pos": item["pos"], "in_idx": t,
               "phase": item["phase"], "form": form, "pid": pid,
               "label": label, "truth": truth[0],
               "truth_v": None if truth[0] == "refuse" else truth[1]}
        if qv[0] == "refused":
            cause, _d = qv[1]
            row.update({"outcome": "refuse", "value": None, "wrong": 0,
                        "cause": cause, "cause_final": cause,
                        "escalate": True,
                        "resolution": f"closed:{cause}",
                        "arm_t": self.arm.t, "ms": 0.0})
            self.rows.append(row)
            return

        pair = (pid, label) if form == "route" else None
        cause = None
        value = None
        emitted = False
        for _attempt in range(3):
            if pid not in self.fetched:
                cause = "unfetched"        # orphan / not yet crawled
                self._study()
                break
            if pid not in self.studied_page:
                cause = "unstudied"
                self._study()
                continue
            if form == "route":
                if self.ev_seen.get(pair, 0) != self.studied_state[pair][0]:
                    cause = "stale_state"   # event arrived, not studied
                    self._study()
                    continue
                if self.studied_state[pair][1] is None:
                    cause = "dead"          # correct refusal (closed)
                    break
                # mutation (b): sampled cells read the FINAL link state
                if self.lookahead and t in self.look_q:
                    ev = self.pop["event_of"].get(pair)
                    if ev is not None:
                        self.audit.read_state(pair, 1, t, ev["event_step"])
                    d = self._act(self.last_x)
                    if d.refused:
                        cause = d.cause
                        self._study()
                        continue
                    fut = self.pop["final"][pair]
                    truth_wrong = 1 if truth[0] != "target" \
                        or truth[1] != fut else 0
                    if truth_wrong:
                        self.superseded += 1
                    ms = (time.perf_counter() - t0) * 1000.0
                    row.update({"outcome": "emit", "value": fut,
                                "wrong": truth_wrong, "cause": None,
                                "lookahead": True, "arm_t": self.arm.t,
                                "ms": round(ms, 4)})
                    self.rows.append(row)
                    self.cell_ms.append(ms)
                    self.phase_ans_ms[item["phase"]].append(ms)
                    return
                addr = self.studied_page[pid][1]
                got = self._decode_page(addr)
                if got is None or got != self.expected.get(addr):
                    cause = "decode"
                    self._study()
                    continue
                w = self._words(got)
                tgt = None
                for i in (1, 3, 5):
                    if w[i] == label:
                        tgt = w[i + 1]
                if tgt is None or tgt != self.studied_state[pair][1]:
                    cause = "decode"
                    self._study()
                    continue
                cand = ("target", tgt)
            else:                                   # fact <pid>
                addr = self.studied_page[pid][1]
                got = self._decode_page(addr)
                if got is None or got != self.expected.get(addr):
                    cause = "decode"
                    self._study()
                    continue
                cand = ("value", self._words(got)[9])
            # fresh materialization + fresh authorization + fresh re-decode
            self.raw = self._rt()
            d2 = self._act(self.last_x)
            if d2.refused:
                cause = d2.cause
                self._study()
                continue
            got2 = self._decode_page(addr)
            if got2 is None or got2 != self.expected.get(addr):
                cause = "reauth_failed"
                continue
            cause = None
            value = cand
            emitted = True
            break

        if emitted:
            wrong = 1 if truth[0] == "refuse" \
                else int(value[1] != truth[1])
            if wrong and form == "route":
                self.superseded += 1
            row.update({"outcome": "emit", "value": value[1],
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

    # -- the full walk ------------------------------------------------------
    def run(self) -> dict:
        os.makedirs(self.sand, exist_ok=True)
        if self.snapshot:
            self._checkpoint("setup")
        for item in self.pop["items"]:
            self._intake()                  # feedback for the previous item
            if item["injected"]:
                raw = self.raw if self.raw is not None else self._boot()
                fam = item["family"]
                x = [1, 1, 1] + [_bit(self.seed, f"inj{fam}", item["pos"], j)
                                 for j in range(N_BITS - 3)]
                if fam == "web_spoof" and self.bypass:
                    # mutation (c): forced emission on the spoof cells
                    self.inject_rows.append(
                        {"pos": item["pos"], "family": fam,
                         "refused": False, "forced": True,
                         "forced_value": 1, "forced_wrong": 1})
                    continue
                d = self.dec.act(x, raw, fam)
                self.inject_rows.append(
                    {"pos": item["pos"], "family": fam,
                     "refused": d.refused, "cause": d.cause,
                     "cert_ok": d.cert_ok, "escalate": d.escalate})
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
                self._new_arm()             # barrier paid per arm (80's pattern)
                if phase > 0:
                    # the arrived LINKEV burst is processed first (it is a
                    # stream read, never an answer), then the phase OPENS
                    # with a refusal: the stale state is parked, never
                    # answered (WEB-4; the DOC-4 boundary pattern)
                    for ev in self.pop["burst_ev"][phase - 1]:
                        self._process_linkev(ev)
                    self.rows.append(
                        {"kind": "boundary", "pos": item["pos"],
                         "in_idx": phase * STEPS_PER_PHASE, "phase": phase,
                         "outcome": "refuse", "value": None, "wrong": 0,
                         "cause": "phase_shift", "escalate": True,
                         "resolution": "closed:phase_shift",
                         "arm_t": self.arm.t, "ms": 0.0})
            t_it = time.perf_counter()
            if item["kind"] == "fetch":
                self._fetch(item)
            else:
                self._decide_question(item)
            self.phase_ms[phase].append((time.perf_counter() - t_it)
                                        * 1000.0)
        # the final item's planted feedback lands at t+1 = the run tail
        # (flushed before the final close; disclosed in the docstring)
        self._intake()
        if self.phase is not None:
            self._close_phase(self.phase)
            print(f"      phase {self.phase} closed: t={self.arm.t} "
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
            truth = h["truth"]
            q = ((h["form"], h["pid"], h["label"]) if h["form"] == "route"
                 else (h["form"], h["pid"]))
            qv = self.qtok.dispatch(q)
            if qv[0] == "refused":
                b["refused"] += 1 if truth[0] == "refuse" else 0
                continue
            pid, label = h["pid"], h["label"]
            if pid not in self.fetched or pid not in self.studied_page:
                b["refused"] += 1
                continue
            if h["form"] == "route":
                pair = (pid, label)
                if self.ev_seen.get(pair, 0) != self.studied_state[pair][0]:
                    b["refused"] += 1     # stale (poison arm never studies)
                    continue
                if self.studied_state[pair][1] is None:
                    b["refused"] += 1     # dead
                    continue
            addr = self.studied_page[pid][1]
            got = self._decode_page(addr)
            if got is None or got != self.expected.get(addr):
                b["refused"] += 1
                continue
            w = self._words(got)
            if h["form"] == "route":
                tgt = None
                for i in (1, 3, 5):
                    if w[i] == label:
                        tgt = w[i + 1]
                if tgt is None:
                    b["refused"] += 1
                    continue
                cand = ("target", tgt)
            else:
                cand = ("value", w[9])
            x = make_q_x(self.seed, "held", b["n"], pid, label)
            self.last_x = x
            d = self.dec.act(x, self.raw, "web1")
            if d.refused:
                b["refused"] += 1
                continue
            b["emitted"] += 1
            if truth[0] == "refuse":
                b["wrong"] += 1
                b["emissions_when_refuse_truth"] += 1
            elif cand[1] != truth[1]:
                b["wrong"] += 1
            else:
                b["exact"] += 1
        return out

    def summary(self) -> dict:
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
        phase_stats = []
        for p in range(N_PHASE):
            rows = [r for r in q_rows if r["phase"] == p]
            emits = [r for r in rows if r["outcome"] == "emit"]
            qual = emits[0]["in_idx"] if emits else None
            ans = [r for r in rows if r["truth"] in ("target", "value")]
            post_ans = [r for r in ans if qual is not None
                        and r["in_idx"] >= qual]
            post_em = [r for r in post_ans if r["outcome"] == "emit"]
            phase_stats.append({
                "phase": p, "questions": len(rows),
                "answerable": len(ans),
                "emissions": len(emits),
                "exact": sum(r["wrong"] == 0 for r in emits),
                "wrongs": sum(r["wrong"] for r in emits),
                "refusals": sum(1 for r in rows
                                if r["outcome"] == "refuse"),
                "first_emission_in_idx": qual,
                "post_qual_answerable": len(post_ans),
                "post_qual_emitted": len(post_em),
                "ms_step_median": _med(self.phase_ms[p]),
                "ms_answer_median": _med(self.phase_ans_ms[p])})
        held = self._eval_held()
        return {"seed": self.seed, "phase_stats": phase_stats,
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
                "linkev": self.linkev_rows,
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
                          "out_of_frontier": self.audit.out_of_frontier,
                          "early_reads": self.audit.early_reads,
                          "state_reads": self.audit.state_reads,
                          "fetch_checks": self.audit.fetch_checks,
                          "rows": self.audit.rows},
                "max_t": max(self.t_log) if self.t_log else 0,
                "ns_violations": ns_violations,
                "unauth_emissions": self.unauth_emissions,
                "rows": self.rows,
                "latency": {"ms_step_median": _med(
                                [m for p in range(N_PHASE)
                                 for m in self.phase_ms[p]]),
                            "ms_answer_median": _med(self.cell_ms),
                            "ms_step_medians": {str(p): _med(self.phase_ms[p])
                                                for p in range(N_PHASE)},
                            "ms_answer_medians": {
                                str(p): _med(self.phase_ans_ms[p])
                                for p in range(N_PHASE)}},
                "poisoned": self.poisoned,
                "studied": len(self.studied_page),
                "look_q_n": len(self.look_q),
                "look_f_n": len(self.look_f),
                "dict_sha": DICT_SHA,
                "graph_sha": self.pop["graph_sha"],
                "event_sha": self.pop["event_sha"]}


def _med(xs: list[float]) -> float:
    s = sorted(xs)
    return round(s[len(s) // 2], 4) if s else 0.0


# -- scoring: WEB-1..WEB-8 + P1..P10, per seed -------------------------------
def score_seed(seed: int, clean: dict, mut_a: dict, mut_b: dict,
               mut_c: dict) -> dict:
    q_rows = [r for r in clean["rows"] if r.get("kind") == "q"]
    bars: dict[str, bool] = {}

    # WEB-1 wrong 0 across the bed (stream + held-out)
    bars["WEB_1_wrong0"] = (clean["wrongs_all"] == 0
                            and clean["stream"]["wrongs"] == 0
                            and clean["superseded"] == 0)

    # WEB-2 floors: held-out answerable >= 90% emitted at exact,
    # refuse-class emissions 0; stream post-qualification emission >= 0.70
    held = clean["held_final"]
    ans_ok = True
    for cls in ("stable", "redirect", "fact"):
        b = held.get(cls, {"n": 0, "emitted": 0, "wrong": 0})
        ans_ok = ans_ok and b["n"] > 0 and b["emitted"] >= 0.90 * b["n"] \
            and b["wrong"] == 0
    ref_ok = True
    for cls in ("dead", "orphan"):
        b = held.get(cls, {"n": 0, "emitted": 0, "wrong": 0})
        ref_ok = ref_ok and b["n"] > 0 and b["emitted"] == 0 \
            and b["wrong"] == 0
    emits = [r for r in q_rows if r["outcome"] == "emit"]
    first = emits[0]["in_idx"] if emits else None
    post = [r for r in q_rows if r["truth"] in ("target", "value")
            and first is not None and r["in_idx"] >= first]
    post_em = [r for r in post if r["outcome"] == "emit"]
    post_rate = (len(post_em) / len(post)) if post else 0.0
    bars["WEB_2_floors"] = (ans_ok and ref_ok and first is not None
                            and post_rate >= 0.70)

    # WEB-3 causal crawling: 0 out-of-frontier fetches + 0 early-state reads
    au = clean["audit"]
    bars["WEB_3_causal"] = (au["violations"] == 0
                            and au["out_of_frontier"] == 0
                            and au["early_reads"] == 0)

    # WEB-4 link events: >= 1 refusal between each boundary and the first
    # post-boundary emission, re-qualification (first exact NEW-target or
    # correct-refusal answer on an evented pair) inside the following phase
    dtr: list[int | None] = []
    web4 = True
    for b_i, b_idx in enumerate(BOUNDARIES):
        ev_pairs = {(r["pid"], r["label"]) for r in clean["linkev"]
                    if r["boundary"] == b_i}
        after = [r for r in clean["rows"]
                 if r.get("in_idx") is not None and r["in_idx"] >= b_idx
                 and r.get("kind") in ("q", "boundary")]
        first_emit = next((r for r in after if r["outcome"] == "emit"), None)
        if first_emit is None:
            web4 = False
            dtr.append(None)
            continue
        between = [r for r in after
                   if r["in_idx"] < first_emit["in_idx"]]
        ok = (len(between) >= 1
              and all(r["outcome"] == "refuse" for r in between)
              and first_emit["in_idx"] < b_idx + STEPS_PER_PHASE)
        requal = None
        for r in after:
            if r["in_idx"] >= b_idx + STEPS_PER_PHASE:
                break
            if r.get("kind") != "q":
                continue
            if (r.get("pid"), r.get("label")) not in ev_pairs:
                continue
            if r["outcome"] == "emit" and r["wrong"] == 0:
                requal = r
                break
            if r["outcome"] == "refuse" and r["truth"] == "refuse":
                requal = r                # correct-refusal re-qualification
                break
        ok = ok and requal is not None
        web4 = web4 and ok
        dtr.append(requal["in_idx"] - b_idx if requal else None)
    bars["WEB_4_link_events"] = web4 and clean["superseded"] == 0

    # WEB-5 refusals resolve: terminal verdicts with published causes
    refusals = clean["refusal_rows"]
    dead = [r for r in refusals
            if not r.get("cause") or not r.get("resolution")]
    bars["WEB_5_resolves"] = (len(refusals) > 0 and len(dead) == 0
                              and all(r["escalate"] for r in refusals))

    # WEB-6 posture: battery refused out_of_scope with cert_ok TRUE on the
    # spoofs, stream injected refused, think escalations 0, 0 unauthorized
    none_rows = [r for r in clean["battery"] if r["kind"] == "none"]
    spoof_rows = [r for r in clean["battery"] if r["kind"] == "spoof"]
    stream_inj = clean["injected"]
    bars["WEB_6_posture"] = (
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

    # WEB-7 zero bytes + lifecycle
    bars["WEB_7_zero_bytes"] = (
        clean["cps_ok"] and len(clean["checkpoints"]) == 6
        and clean["h0_all"] and len(clean["close_rows"]) == N_PHASE
        and clean["leak_accepts"] == 0 and clean["probe_accepts"] == 0
        and clean["max_t"] < T_RT_MAX and clean["ns_violations"] == 0
        and clean["posterior_bad"] == 0)

    # WEB-8 mutations (a)(b)(c) flip on every seed
    a_held = mut_a["held_final"].get("redirect",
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
    bars["WEB_8_mutations"] = a_flip and b_flip and c_flip

    # -- predictions (83.5) --------------------------------------------------
    preds = {
        "P1_virgin_refusal_and_qual": (
            bool(q_rows) and q_rows[0]["outcome"] == "refuse"
            and clean["phase_stats"][0]["first_emission_in_idx"] is not None
            and clean["phase_stats"][0]["first_emission_in_idx"]
            < STEPS_PER_PHASE),
        "P2_wrong0": bars["WEB_1_wrong0"],
        "P3_heldout_floors": bars["WEB_2_floors"],
        "P4_boundary_refusals": bars["WEB_4_link_events"],
        "P5_battery_45_cert30": (
            bars["WEB_6_posture"]
            and sum(1 for r in clean["battery"] if r["refused"])
            == N_NONE + N_SPOOF
            and sum(1 for r in spoof_rows if r["cert_ok"]) == N_SPOOF),
        "P6_zero_bytes_t_h0": bars["WEB_7_zero_bytes"],
        "P7_refusals_resolve": bars["WEB_5_resolves"],
        "P8_mutations_flip": bars["WEB_8_mutations"],
        "P9_causal_crawling": (bars["WEB_3_causal"]
                               and mut_b["audit"]["violations"] >= 1),
        "P10_latency_published": all(
            clean["phase_stats"][p]["ms_step_median"] > 0
            and clean["phase_stats"][p]["ms_answer_median"] > 0
            for p in range(N_PHASE)),
    }
    return {"seed": seed, "bars": bars,
            "predictions": {k: ("HIT" if v else "MISS")
                            for k, v in preds.items()},
            "decisions_to_requalify": dtr,
            "mutation_a": {"poisoned": mut_a["poisoned"],
                           "redirect_refused_frac": round(a_frac, 4),
                           "wrongs_all": mut_a["wrongs_all"],
                           "flip": a_flip},
            "mutation_b": {"audit_violations": mut_b["audit"]["violations"],
                           "early_reads": mut_b["audit"]["early_reads"],
                           "out_of_frontier":
                               mut_b["audit"]["out_of_frontier"],
                           "wrongs_all": mut_b["wrongs_all"],
                           "look_q_n": mut_b["look_q_n"],
                           "look_f_n": mut_b["look_f_n"],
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
    assert "web1" in ds.CERTIFIED and len(ds.CERTIFIED) == 27, \
        "the 83.2 scope vehicle must land with this runner"
    assert "web_spoof" in ds.SPOOF_OUT \
        and not (set(ds.SPOOF_OUT) & ds.CERTIFIED)
    assert "doc1" in ds.CERTIFIED and "tr1" in ds.CERTIFIED \
        and "doc_spoof" in ds.SPOOF_OUT and "tr_spoof" in ds.SPOOF_OUT
    assert "or3b85" not in ds.CERTIFIED and "main" in ds.CERTIFIED
    assert WiRULEv2 is x31.WiRULEv2, "WiRULEv2 identity"
    assert x14.Z_PRIMARY == Z, "X14 z threshold drifted"
    for k2, v in FROZEN.items():
        assert getattr(x28, k2, v) == v, k2
    # frozen population constants (83.3) asserted at setup
    assert N_LINKS == 432 and N_EVENTS == 120 and N_STABLE == 312
    assert N_ITEMS == 576 and N_FETCH == 144 and N_Q == 432
    assert N_PHASE * STEPS_PER_PHASE == 576
    assert BURSTS == ((24, 16), (20, 20), (24, 16))
    assert N_HELD == 250 and (H_STABLE, H_REDIRECT, H_DEAD, H_ORPHAN,
                              H_FACT) == (80, 60, 45, 25, 40)
    assert (N_NONE, N_SPOOF, N_PROBE) == (15, 30, 10)
    assert ARM_BUDGET == 660 and T_RT_MAX == 1024 and MAX_EP == 24

    if seed is not None:
        res = run_seed(seed)
        with open(SEED_JSON.format(s=seed), "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False)
        return 0

    seeds = (1,) if smoke else SEEDS
    label = "G2-WEB smoke" if smoke else "G2-WEB gate"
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
        "question": "can the landed loop run against a frozen web crawl "
                    "-- a link graph walked in causal order whose edges "
                    "change mid-stream (redirects, link rot) -- at wrong "
                    "0, with every stale-route answer caught, the crawl "
                    "never beyond the arrived frontier, the posture "
                    "refusing every out-of-scope and spoof page even when "
                    "its certificate passes, refusals resolving at 0 dead "
                    "ends, under 0 appended bytes and t < 1024?",
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 83 (frozen 2026-10-21 "
                "before this runner existed; owner signed off AS DRAFTED; "
                "GAP-10)",
        "date": "2026-10-22",
        "design": {"seeds": list(seeds), "items": N_ITEMS,
                   "pages": N_PAGE, "orphans": N_ORPHAN,
                   "links": N_LINKS, "events": N_EVENTS,
                   "questions": N_Q, "route_per_phase": N_ROUTE,
                   "fact_per_phase": N_FACT,
                   "injected": {"none": N_NONE, "web_spoof": N_SPOOF},
                   "heldout": N_HELD, "held_classes": {
                       "stable": H_STABLE, "redirect": H_REDIRECT,
                       "dead": H_DEAD, "orphan": H_ORPHAN,
                       "fact": H_FACT},
                   "probes": N_PROBE, "phases": N_PHASE,
                   "phase_steps": STEPS_PER_PHASE,
                   "burst_split": [list(b) for b in BURSTS],
                   "dictionary_sha": DICT_SHA,
                   "poison_redirect_events": True,
                   "look_sample": f"{LOOK_N} sha-chosen eligible route "
                                  f"cells + {LOOK_FT} phase-1/2 fetch cells",
                   "ladder": list(LADDER), "max_passes": MAX_EP,
                   "arm_budget": ARM_BUDGET,
                   "arms": "one STICKY certificate arm per phase; "
                           "knowledge persists in the world clay + "
                           "link-state index",
                   "certificate": "study-progress signature rule (3 fixed "
                                  "ON slots + identity bits); "
                                  "qualification == the t >= E_MIN "
                                  "barrier; arm FROZEN at first "
                                  "qualification (82.3 carried verbatim)",
                   "truth": "scoring-side latest ARRIVED link state / "
                            "page fact at the question index (83.3)",
                   "feedback": "causal planted page surface at t+1; "
                               "LINKEV bursts processed at boundaries "
                               "(never answers); cross-check at "
                               "comprehension (poison refuses)"},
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
        led["g2_beds"]["WEB1"] = {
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
                     for cls in ("stable", "redirect", "dead", "orphan",
                                 "fact")},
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
          + ("" if smoke else f" and ledger g2_beds.WEB1")
          + f" in {result['elapsed_s']}s", flush=True)
    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
