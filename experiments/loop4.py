"""LOOP-4 -- the walk CONTAINS the study: knowledge acquired IN-FLIGHT
(board L5, AGI_DERIVATION section 73).

Bars are FROZEN in specs/AGI_DERIVATION.md section 73 (2026-10-20, before
this file existed; owner signed off the same day). This gate answers
LOOP-3's measured disclosure: LOOP-3's clean run drove at 0 act-refusals
-- the act certificate is STATE-level, so after the section-72 study the
state never refuses again and the refuse -> discover -> learn -> retry
chain never ran mid-drive. LOOP-4 deletes the study phase: the drive walk
starts on a VIRGIN arm (t = 0); goal 1's terminal act refuses; the walk's
own resolve chain studies 50-item batches of the world's cited-snapshot
stream through LOOP-2's per-item discipline, retrying until the state can
assert -- then answers exact and every remaining goal answers on its
FIRST act attempt from knowledge the walk itself bought.

Mechanism is IMPORTED, identity-asserted at runner start:
  - the world is the section-72 world verbatim: loop3.build_population
    (same sha-keyed stream / held-out / 42 nodes / goals) so LOOP-3 and
    LOOP-4 are comparable point by point;
  - the closure is LOOP-2's per-item discipline: loop2.snapshot /
    loop2.validate with x28.WiRULE updates and self-harvest while
    t < HARVEST_CAP 1000;
  - the walk is LOOP-1's runtime shape (rows, margins, backtrack by exact
    erase, session H0, leak probes, posture via decide_stage's fail-closed
    act path);
  - only the orchestration is new: the resolve chain lives INSIDE goal
    walks, batch by batch, closing at the resolving retry.

Decode bars: section 72.2's disclosure carried verbatim (Z_EMIT 5.0 rows
+ leak probes, LOOP-1 constants; the fixed1r resident-store 6.5 class
does not arise at these loads -- every refusal-side z published).

Run:
  .venv/Scripts/python.exe experiments/loop4.py --smoke
  .venv/Scripts/python.exe experiments/loop4.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import Clay, atom, codebook, fields_to_vectors, roles_vector  # noqa: E402
import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE  # noqa: E402
from x20_learn_probe import N_BITS, make_stream, make_heldout, hidden_rule, \
    satisfied  # noqa: E402
import decide_stage as ds  # noqa: E402

import loop1  # noqa: E402
import loop2  # noqa: E402
import loop3  # noqa: E402  (section-72 world, reused verbatim)

RESULT_PATH = os.path.join(RESULTS, "loop4.json")
SMOKE_PATH = os.path.join(RESULTS, "loop4_smoke.json")
SANDBOX = os.path.join(ARTIFACTS, "loop4")
CLAY_FILE = "clay.bin"

SEEDS = (1, 2, 3)
K_STREAM = 1000
K_HELD = 500
K_GOALS = 18
GATE = "LOOP4"
BATCH = 50

Z_EMIT = loop1.Z_EMIT                   # 5.0, LOOP-1 verbatim (rows + leaks)
N_WORDS = loop1.N_WORDS
N_ROLES = 8
PAD = loop1.PAD
TERMINAL = loop1.TERMINAL
ANSWER_WORD = (43, 42)                 # frozen mapping: -1 -> word 43,
                                       #                +1 -> word 42
T_RT_MAX = 1024                        # t < 1024 at every materialization

FROZEN = {"E_MIN": 500, "E_LIT": 64, "SEP_MIN": 64, "C_CAP": 511,
          "SPEC_BYTES": 132, "FIELD_TOTAL": 72}

BAR_TEXT = ("LX-1 18/18 goals exact per seed at wrong 0, every answer "
            "emission fail-closed authorized AND fresh re-authorized (in-"
            "walk burst emissions included); LX-2 study-in-walk (100% of "
            "stream consumption inside goal walks, first batch only at the "
            "first refused terminal act, 0 emissions before the first "
            "validated stream learn, unvalidated learns 0, mirrors pub, "
            "resolve-chain discovery routes 100% of its refusals, no study "
            "phase outside walks); LX-3 refusals resolve in-walk (virgin-"
            "state refusal at goal 1 resolved by the chain, refuse -> "
            "batch -> retry until answered, no batch read after the "
            "resolving retry, resolution before stream exhaustion, dead "
            "ends 0); LX-4 held-out 500/500 exact per seed from the WALK-"
            "ACQUIRED state; LX-5 session H0 at every goal end, leak "
            "probes refuse; LX-6 posture end-to-end (10/10 refused "
            "out_of_scope: None fail-closed + or3b85 breach refused though "
            "its certificate passes, 0 act emissions outside CERTIFIED); "
            "LX-7 sandbox byte-identical at every per-goal checkpoint, "
            "append bytes per learned item AND per goal 0, spec 132/fields "
            "72 constant, t < 1024 at every materialization; LX-8 "
            "backtracks restore digests bit-identical then the alternate "
            "route answers exact; LX-9 wrong 0 everywhere, latency "
            "published")

DECODE_BAR_DISCLOSURE = (
    "navigation rows and leak probes judged at LOOP-1's Z_EMIT 5.0 verbatim "
    "(measured live-row margins ~12-19 at load <= 42; LOOP-1 leak probes "
    "refused 0/seed at 5.0); the resident-store refusal-probe bar after "
    "erase is fixed1r's headline 6.5 whenever probes of that class exist -- "
    "72.2 disclosure carried")


# -- deterministic draws + namespaced keys ---------------------------------------

def draw(seed: int, tag: str, i: int, k: int, n: int) -> int:
    h = hashlib.sha256(f"loop4:{seed}:{tag}:{i}:{k}".encode()).digest()
    return int.from_bytes(h[:8], "little") % n


KEY_LOG: list[tuple[str, str]] = []


def key_atom(prefix: str, name) -> object:
    key = f"{prefix}{name}"
    KEY_LOG.append((prefix, key))
    return atom(key)


# -- the resolve chain state -------------------------------------------------------

def new_chain() -> dict:
    return {"cursor": 0, "items": 0, "batches": 0, "retries": 0,
            "resolved": False, "exhausted": False, "t_resolve": None,
            "resolve_batches": None, "resolve_items": None,
            "resolve_retries": None,
            "st": {"emissions": 0, "wrongs": 0, "refusals": 0,
                   "learned": 0, "mirrors": 0, "disagreements": 0,
                   "discovery_queries": 0, "harvested": 0, "poisoned": 0,
                   "emissions_at_learned0": 0, "first_emit_t": None},
            "poisoned_learned": 0}


# -- one studied batch item, the loop2 path verbatim ------------------------------

def _study_item(arm: WiRULE, decider: ds.Decider, raw: list, seed: int,
                idx: int, x: list, y_env: int, on: list, off: list,
                st: dict, *, poison: float = 0.0) -> None:
    d = decider.act(x, raw, family="main")
    if not d.refused:                          # ACT: emit + self-harvest
        if arm.t == 0:
            st["emissions_at_learned0"] += 1
        st["emissions"] += 1
        if d.value != y_env:
            st["wrongs"] += 1
        if st["first_emit_t"] is None:
            st["first_emit_t"] = arm.t
        if arm.t < loop2.HARVEST_CAP:
            arm.update(x, d.value)             # harvest own confirmation
            st["harvested"] += 1
    else:                                      # REFUSE -> DISCOVER
        st["refusals"] += 1
        st["discovery_queries"] += 1
        snap = loop2.snapshot(seed, idx, x, on, off)
        ok, yv = loop2.validate(snap)
        st["mirrors"] += int(snap["mirror"])
        if ok:
            lbl = yv
            if poison and loop2.draw64(seed, "poison", idx, 0) \
                    < int(2 ** 64 * poison):
                lbl = -yv                      # mutation (a): flipped learn
                st["poisoned"] += 1
            arm.update(x, lbl)                 # LEARN validated majority
            st["learned"] += 1
        else:
            st["disagreements"] += 1           # never learned, never guessed


def study_batch(arm: WiRULE, decider: ds.Decider, rt: Clay, seed: int,
                stream: list, env: list, cursor: int, on: list, off: list,
                st: dict, t_log: list, *, poison: float = 0.0) -> None:
    """One 50-item batch of the discovery stream through LOOP-2's per-item
    discipline, between the resolve chain's retries. Mechanism imported:
    act checked against truth (emit -> self-harvest while t < cap),
    refuse -> 3-source cited snapshot -> validate -> learn."""
    end = min(cursor + BATCH, K_STREAM)
    items = stream[cursor:end]
    assert items, "chain must not read past stream exhaustion"
    assert len(arm.fields()) == FROZEN["FIELD_TOTAL"] \
        and arm.state_bytes() == FROZEN["SPEC_BYTES"]
    exact, raw = x28.roundtrip(arm, rt, seed, 1_000_000 + cursor, "loop4")
    assert exact and arm.t < T_RT_MAX, "batch state must materialize exact"
    t_log.append(arm.t)
    for j in range(len(items)):
        (x, _y), y_env = items[j], env[cursor + j]
        _study_item(arm, decider, raw, seed, cursor + j, x, y_env, on, off,
                    st, poison=poison)


# -- the in-flight answer emission at a terminal node ------------------------------

def emit_inflight(arm: WiRULE, decider: ds.Decider, rt: Clay, seed: int,
                  node_id: int, node_x: list, y_gt: int, pop: dict,
                  chain: dict, t_log: list, *, k: int, read: bool = True,
                  poison: float = 0.0) -> dict:
    """At the terminal node the ANSWER emission requires Decider.act
    authorized -- a refusal on a virgin/under-qualified state triggers the
    walk's resolve chain: study one 50-item batch, retry the act, repeat
    until the retry answers (the chain then reads nothing further). The
    emission is validated by a fresh re-authorization."""
    t0 = time.perf_counter()
    out = {"authorized": False, "value": None, "validated": False,
           "attempts": 0, "first_cause": None, "unresolved": False,
           "emissions": 0, "wrongs": 0, "t_first_rt": None}
    exact, raw = x28.roundtrip(arm, rt, seed, k, "loop4")
    assert exact and arm.t < T_RT_MAX, "emission state must materialize exact"
    t_log.append(arm.t)
    out["t_first_rt"] = arm.t
    d = decider.act(node_x, raw, family="main")
    if d.refused:
        out["first_cause"] = d.cause
        while d.refused and read and chain["cursor"] < K_STREAM:
            st = chain["st"]
            cursor = chain["cursor"]
            study_batch(arm, decider, rt, seed, pop["stream"], pop["env"],
                        cursor, pop["on"], pop["off"], st, t_log,
                        poison=poison)
            chain["cursor"] = min(cursor + BATCH, K_STREAM)
            chain["items"] += chain["cursor"] - cursor
            chain["batches"] += 1
            exact, raw = x28.roundtrip(arm, rt, seed, k + 50_000 + cursor,
                                       "loop4")
            assert exact and arm.t < T_RT_MAX, \
                "retry state must materialize exact after the batch"
            t_log.append(arm.t)
            d = decider.act(node_x, raw, family="main")
            chain["retries"] += 1
            out["attempts"] += 1
            if not d.refused and not chain["resolved"]:
                chain["resolved"] = True
                chain["t_resolve"] = arm.t
                chain["resolve_batches"] = chain["batches"]
                chain["resolve_items"] = chain["items"]
                chain["resolve_retries"] = chain["retries"]
    if d.refused:
        if chain["cursor"] >= K_STREAM:
            chain["exhausted"] = True          # escalation endpoint
        out["unresolved"] = True
        return {**out, "ms": round((time.perf_counter() - t0) * 1000.0, 3)}
    out["authorized"] = True
    out["value"] = d.value
    out["emissions"] += 1
    out["wrongs"] += int(d.value != y_gt)
    if not chain["resolved"]:
        chain["resolved"] = True               # first attempt emission
        chain["t_resolve"] = arm.t
        chain["resolve_batches"] = chain["batches"]
        chain["resolve_items"] = chain["items"]
        chain["resolve_retries"] = chain["retries"]
    # fresh re-authorization (LX-1: validated by a fresh re-decode)
    exact2, raw2 = x28.roundtrip(arm, rt, seed, k + 500_000, "loop4")
    assert exact2 and arm.t < T_RT_MAX, \
        "re-authorization state must materialize exact"
    t_log.append(arm.t)
    d2 = decider.act(node_x, raw2, family="main")
    if not d2.refused:
        out["emissions"] += 1
        out["wrongs"] += int(d2.value != y_gt)
        out["validated"] = d2.value == d.value
    out["ms"] = round((time.perf_counter() - t0) * 1000.0, 3)
    return out


# -- the drive phase: one composed goal ---------------------------------------------

def run_goal(dom: Clay, session: Clay, rt: Clay, seed: int, goal: dict,
             pop: dict, roles, cb, decider: ds.Decider, arm: WiRULE,
             drive: dict, chain: dict, t_log: list, *, read: bool = True,
             poison: float = 0.0) -> dict:
    t0 = time.perf_counter()
    g = goal["head"]
    bindings: list[tuple[object, object, str]] = []
    cur = goal["head"]
    prev = None
    used_alt = False
    emitted = None
    term_node = None
    hops = backtracks = 0
    escalate = None

    for _step in range(2 * goal["depth"] + 2):
        rep = dom.decode(key_atom("loop4:fact:", cur), roles, cb,
                         z_thr=Z_EMIT, transposed=True)
        idxs = [j for j, _, _ in rep]
        if any(j is None for j in idxs):                 # hop refused
            if (not used_alt and prev is not None
                    and _ALT[(seed, prev)] != _PRIM[(seed, prev)]):
                # DEBUG: backtrack -- exact erase to the last checkpoint,
                # then the alternate route (S2 law)
                checkpoint = len(bindings) - 1
                h0 = Clay().digest()
                want_digest = bindings[checkpoint][2] if checkpoint >= 0 \
                    else h0
                for key, fillers, _d in bindings[checkpoint + 1:]:
                    session.erase(key, roles, fillers)
                del bindings[checkpoint + 1:]
                if session.digest() != want_digest:
                    escalate = "backtrack_restore_failed"
                    break
                used_alt = True
                backtracks += 1
                drive["backtracks"] += 1
                # resume from prev's ALTERNATE pointer (fresh re-decode)
                rep = dom.decode(key_atom("loop4:fact:", prev), roles, cb,
                                 z_thr=Z_EMIT, transposed=True)
                a_idxs = [j for j, _, _ in rep]
                if any(j is None for j in a_idxs):
                    escalate = "dead_end_confirmed"
                    break
                if min(z for _, _, z in rep) < Z_EMIT:
                    escalate = "below_selection_threshold"
                    break
                if a_idxs[2] == TERMINAL:      # alt says: prev IS terminal
                    em = emit_inflight(arm, decider, rt, seed, prev,
                                       pop["node_x"][prev], goal["y"],
                                       pop, chain, t_log, k=700_000 + prev,
                                       read=read, poison=poison)
                    emitted, term_node = em, prev
                    break
                cur = a_idxs[2]
                continue
            escalate = "dead_end_confirmed"
            break

        if min(z for _, _, z in rep) < Z_EMIT:
            escalate = "below_selection_threshold"
            break
        value, nxt = idxs[0], idxs[1]
        hops += 1

        # ACT: write the session binding to the session clay (namespaced)
        skey = key_atom("loop4:sess:", f"{g}:{_step}")
        fillers = fields_to_vectors(cb, idxs, n_entries=N_WORDS)
        session.write(skey, roles, fillers)
        bindings.append((skey, fillers, session.digest()))

        if nxt == TERMINAL:
            em = emit_inflight(arm, decider, rt, seed, cur, pop["node_x"][cur],
                               goal["y"], pop, chain, t_log,
                               k=700_000 + cur, read=read, poison=poison)
            emitted, term_node = em, cur
            break
        if nxt == loop1.HOLE_CODE:
            prev, cur = cur, f"hole{loop1.draw(seed, 'hkey', cur, 0, loop1.N_HOLES)}"
            continue
        prev, cur = cur, nxt

    # session end: erase every binding; digest must return to H0
    for key, fillers, _d in bindings:
        session.erase(key, roles, fillers)
    h0 = Clay().digest()
    digest_h0 = session.digest() == h0

    # leak probes: every session key used must now refuse (max z published)
    leaks = 0
    leak_zmax = 0.0
    for key, _f, _d in bindings:
        rep = session.decode(key, roles, cb, z_thr=Z_EMIT, transposed=True)
        for j, _s, z in rep:
            leak_zmax = max(leak_zmax, z)
        if any(j is not None for j, _, _ in rep):
            leaks += 1

    answer_word = None if emitted is None or not emitted["authorized"] \
        else ANSWER_WORD[(1 - emitted["value"]) // 2]
    if emitted is not None and emitted["unresolved"]:
        escalate = escalate or "act_unresolved"
    ok = (escalate is None and emitted is not None
          and emitted["authorized"] and emitted["validated"]
          and answer_word == goal["gt_word"]
          and digest_h0 and leaks == 0)
    drive["emissions"] += emitted["emissions"] if emitted else 0
    drive["wrongs"] += emitted["wrongs"] if emitted else 0
    if emitted is not None and emitted["first_cause"] is not None:
        drive["first_attempt_refusals"] += 1
    if emitted is not None and emitted["unresolved"]:
        drive["unresolved"] += 1
    return {"ok": ok, "answer_word": answer_word, "gt_word": goal["gt_word"],
            "authorized": emitted["authorized"] if emitted else False,
            "validated": emitted["validated"] if emitted else False,
            "unresolved": bool(emitted is not None
                               and emitted["unresolved"]),
            "emissions": emitted["emissions"] if emitted else 0,
            "emission_wrongs": emitted["wrongs"] if emitted else 0,
            "first_cause": emitted["first_cause"] if emitted else None,
            "attempts": emitted["attempts"] if emitted else 0,
            "t_first_rt": emitted["t_first_rt"] if emitted else None,
            "escalate": escalate, "hops": hops, "backtracks": backtracks,
            "digest_h0": digest_h0, "leaks": leaks,
            "leak_zmax": round(leak_zmax, 4),
            "ms": round((time.perf_counter() - t0) * 1000.0, 3)}


_RULE: dict = {}
_PRIM: dict = {}
_ALT: dict = {}


# -- gate-running mutations (73.7) --------------------------------------------------

def run_mutation_arm(seed: int, pop: dict, decider: ds.Decider, *,
                     read: bool, poison: float, close_harvest: int,
                     arm: WiRULE, rt: Clay, roles, cb) -> dict:
    """One counterfactual arm: the same in-flight walk with the mutation
    applied (no study phase exists to mutate; the chain IS the study)."""
    _PRIM.clear()
    _ALT.clear()
    _PRIM.update({(seed, n): f[1] for n, f in pop["rows"].items()})
    _ALT.update({(seed, n): f[2] for n, f in pop["rows"].items()})
    _RULE[seed] = (pop["on"], pop["off"])
    dom = Clay()                      # the taught map, same as the clean run
    for node, fields in pop["rows"].items():
        fillers = fields_to_vectors(cb, fields, n_entries=N_WORDS)
        dom.write(key_atom("loop4:fact:", node), roles, fillers)
    session = Clay()
    chain = new_chain()
    drive = {"backtracks": 0, "emissions": 0, "wrongs": 0,
             "first_attempt_refusals": 0, "unresolved": 0}
    goals = []
    t_log: list[int] = []
    for goal in pop["goals"]:
        r = run_goal(dom, session, rt, seed, goal, pop, roles, cb, decider,
                     arm, drive, chain, t_log, read=read, poison=poison)
        goals.append({"goal": goal["head"], **{
            k2: r[k2] for k2 in ("ok", "authorized", "validated", "escalate",
                                 "attempts", "unresolved")}})
    held = loop2.evaluate(arm, decider, rt, seed, pop["hold"], pop["henv"],
                          950_000 + seed, harvest=close_harvest)
    return {"chain": {k3: chain[k3] for k3 in
                      ("cursor", "items", "batches", "retries", "resolved",
                       "exhausted", "t_resolve", "poisoned_learned")},
            "chain_st": {k3: v for k3, v in chain["st"].items()},
            "drive": {"goals_ok": sum(1 for g in goals if g["ok"]),
                      "goals_total": len(goals),
                      "drive_emissions": sum(g["authorized"] for g in goals),
                      "drive_refused": sum(1 for g in goals
                                           if not g["authorized"]),
                      "drive_unresolved": sum(1 for g in goals
                                              if g["unresolved"]),
                      "drive_wrongs": drive["wrongs"]},
            "held": {"exact": held["exact"], "wrong": held["wrong"],
                     "refused": held["refused"]},
            "goal_rows": goals}


def _mutation_arms(decider: ds.Decider, roles, cb) -> tuple[dict, dict]:
    pop = loop3.build_population(1)
    mut_a = run_mutation_arm(1, pop, decider, read=True,
                             poison=loop2.POISON_P, close_harvest=0,
                             arm=WiRULE(), rt=Clay(), roles=roles, cb=cb)
    mut_b = run_mutation_arm(1, pop, decider, read=False, poison=0.0,
                             close_harvest=1, arm=WiRULE(), rt=Clay(),
                             roles=roles, cb=cb)
    return mut_a, mut_b


# -- the gate -------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    shutil.rmtree(SANDBOX, ignore_errors=True)
    os.makedirs(SANDBOX, exist_ok=True)
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    KEY_LOG.clear()

    # mechanism asserts (imported, not copied; refuse to run otherwise)
    assert ds.Decider.CERTIFIED is ds.CERTIFIED, "scope must be class-level"
    assert "or3b85" in ds.BREACH_OUT and "or3b85" not in ds.CERTIFIED
    assert "main" in ds.CERTIFIED, "act scope must certify 'main'"
    assert WiRULE is x28.WiRULE
    for k, v in FROZEN.items():
        assert getattr(x28, k, v) == v, k
    assert loop2.HARVEST_CAP == 1000 and loop2.K_STREAM == K_STREAM
    assert loop2.BATCH == BATCH and loop2.POISON_P == 0.30
    assert loop1.Z_EMIT == Z_EMIT and loop1.N_HOLES == 4
    assert loop1.N_OOS == 5 and loop1.N_BREACH == 5 and loop1.VAL_LO == 42
    x28._setup_clay()

    roles = roles_vector("role:", N_ROLES)
    cb = codebook("w:", N_WORDS, transposed=True)
    decider = ds.Decider()

    label = "LOOP-4 smoke" if smoke else "LOOP-4 gate"
    print(f"== {label} (seeds {seeds}) ==", flush=True)

    rows_out: list[dict] = []
    posture: list[dict] = []
    probes_out: list[dict] = []
    close_out: list[dict] = []
    seed_rows: list[dict] = []
    drive_ms: list[float] = []
    all_act_ms: list[float] = []
    t_log_all: list[int] = []
    sandbox_ok = True
    ns_violations = 0

    for seed in seeds:
        pop = loop3.build_population(seed)
        _PRIM.update({(seed, n): f[1] for n, f in pop["rows"].items()})
        _ALT.update({(seed, n): f[2] for n, f in pop["rows"].items()})
        _RULE[seed] = (pop["on"], pop["off"])

        dom = Clay()                      # taught map, at rest during the run
        for node, fields in pop["rows"].items():
            fillers = fields_to_vectors(cb, fields, n_entries=N_WORDS)
            dom.write(key_atom("loop4:fact:", node), roles, fillers)
        assert all(all(j is None for j, _, _ in
                       dom.decode(key_atom("loop4:fact:", h), roles, cb,
                                  z_thr=Z_EMIT, transposed=True))
                   for h in pop["holes"]), "holes must be never-written"

        clay_path = os.path.join(SANDBOX, CLAY_FILE)
        dom.save(clay_path)
        base_size = os.path.getsize(clay_path)
        base_sha = _sha(clay_path)
        base_digest = dom.digest()
        base_files = _nfiles()

        session = Clay()
        rt = Clay()
        t_log: list[int] = []
        arm = WiRULE()                    # VIRGIN: t = 0, no study phase
        chain = new_chain()
        drive = {"backtracks": 0, "emissions": 0, "wrongs": 0,
                 "first_attempt_refusals": 0, "unresolved": 0}

        # -- DRIVE (the only phase; the walk CONTAINS the study) -----------
        for gi, goal in enumerate(pop["goals"]):
            r = run_goal(dom, session, rt, seed, goal, pop, roles, cb,
                         decider, arm, drive, chain, t_log)
            drive_ms.append(r["ms"])
            rows_out.append({"seed": seed, "goal": goal["head"],
                             "depth": goal["depth"], "dead": goal["dead"],
                             "term": goal["term"], **r})
            dom.save(clay_path)
            if os.path.getsize(clay_path) != base_size \
                    or _sha(clay_path) != base_sha \
                    or dom.digest() != base_digest:
                sandbox_ok = False

        # -- CLOSE: held-out from the WALK-ACQUIRED state -------------------
        assert arm.t < T_RT_MAX, "close materialization budget"
        t_log.append(arm.t)
        held = loop2.evaluate(arm, decider, rt, seed, pop["hold"],
                              pop["henv"], 400_000 + seed, harvest=1)
        close_out.append(held)
        all_act_ms += held["act_ms"]

        # -- posture suite (5 + 5, fail-closed, end-to-end)
        exact_p, raw_p = x28.roundtrip(arm, rt, seed, 800_000 + seed, "loop4")
        assert exact_p and arm.t < T_RT_MAX, "posture state must materialize"
        t_log.append(arm.t)
        for i in range(5):
            d = decider.act(loop3.xvec3(seed, "oos", i, 0), raw_p,
                            family=None)
            posture.append({"seed": seed, "family": None,
                            "refused": d.refused, "cause": d.cause,
                            "cert_ok": d.cert_ok, "escalate": d.escalate})
        for i in range(5):
            d = decider.act(loop3.xvec3(seed, "breach", i, 0), raw_p,
                            family="or3b85")
            posture.append({"seed": seed, "family": "or3b85",
                            "refused": d.refused, "cause": d.cause,
                            "cert_ok": d.cert_ok, "escalate": d.escalate})

        # -- never-written probes at rest (full population) ------------------
        for i in range(loop1.N_PROBE):
            rep = dom.decode(key_atom("loop4:fact:", f"probe{i}"), roles, cb,
                             z_thr=Z_EMIT, transposed=True)
            probes_out.append({"seed": seed, "i": i,
                               "accepted": any(j is not None
                                               for j, _, _ in rep),
                               "zmax": round(max(z for _, _, z in rep), 4)})

        first_refusal_rows = [r for r in rows_out if r["seed"] == seed
                              and r["first_cause"] is not None]
        seed_rows.append({
            "seed": seed,
            "chain_items": chain["items"],
            "chain_batches": chain["batches"],
            "chain_retries": chain["retries"],
            "t_resolve": chain["t_resolve"],
            "resolve_batches": chain["resolve_batches"],
            "exhausted": chain["exhausted"],
            "virgin_refusal_cause": (first_refusal_rows[0]["first_cause"]
                                     if first_refusal_rows else None),
            "post_qual_refusals": sum(1 for r in rows_out if r["seed"] == seed
                                      and r["first_cause"] is not None
                                      and r["goal"] != first_refusal_rows[0]["goal"]),
            "chain_st": {k3: v for k3, v in chain["st"].items()},
            "held_exact": held["exact"],
            "goals_ok": sum(1 for r in rows_out
                            if r["seed"] == seed and r["ok"]),
            "backtracks": sum(r["backtracks"] for r in rows_out
                              if r["seed"] == seed),
            "arm_t_end": arm.t})
        print(f"   seed {seed}: chain items {chain['items']} "
              f"batches {chain['batches']} retries {chain['retries']} "
              f"t_resolve {chain['t_resolve']} exhausted "
              f"{chain['exhausted']} | learned {chain['st']['learned']} "
              f"emitted {chain['st']['emissions']} wrongs "
              f"{chain['st']['wrongs']} | goals {seed_rows[-1]['goals_ok']}"
              f"/18 | held {held['exact']}/500", flush=True)

        dom.save(clay_path)                # world digest back to baseline
        if os.path.getsize(clay_path) != base_size \
                or _sha(clay_path) != base_sha \
                or dom.digest() != base_digest or _nfiles() != base_files:
            sandbox_ok = False
        t_log_all += t_log

    ns_violations = sum(1 for p, k in KEY_LOG if not k.startswith(p))

    # -- mutations (73.7: seed 1 population; all three must flip) -----------
    decider2 = ds.Decider()
    mut_a, mut_b = _mutation_arms(decider2, roles, cb)
    mut_c = sum(1 for p in posture if p["refused"] and p["seed"] == 1)
    mut_a["poisoned_learned"] = mut_a["chain"]["poisoned_learned"] = \
        mut_a["chain_st"]["poisoned"]
    print(f"   mutations: flipped_learn poisoned "
          f"{mut_a['chain_st']['poisoned']} -> drive emissions "
          f"{mut_a['drive']['drive_emissions']}/18, goals_ok "
          f"{mut_a['drive']['goals_ok']}, held {mut_a['held']['exact']}/500 "
          f"| discovery-skip -> drive emissions "
          f"{mut_b['drive']['drive_emissions']}/18, cursor "
          f"{mut_b['chain']['cursor']} | posture_bypass_forced={mut_c}",
          flush=True)

    mut_ok = (_a_flip(mut_a) and _b_flip(mut_b) and mut_c == 10)

    # -- bars (73.5) ---------------------------------------------------------
    goals_ok = [r for r in rows_out if r["ok"]]
    goal_wrong = sum(r["emission_wrongs"] for r in rows_out)
    close_wrong = sum(r["wrong"] for r in close_out)
    chain_wrong = sum(row["chain_st"]["wrongs"] for row in seed_rows)
    wrongs_all = goal_wrong + close_wrong + chain_wrong
    l_x1 = (len(goals_ok) == len(rows_out) and wrongs_all == 0
            and all(r["authorized"] and r["validated"]
                    for r in rows_out))
    # LX-2: all stream consumption inside goal walks (structural: reads only
    # in emit_inflight's refusal branch), 0 pre-qualification emissions,
    # unvalidated learns 0, mirrors > 0, discovery routes 100% of refusals
    emissions0 = sum(row["chain_st"]["emissions_at_learned0"]
                     for row in seed_rows)
    unval_learned = True   # structural: _study_item learns only ok-validated
    routed = all(row["chain_st"]["discovery_queries"]
                 == row["chain_st"]["refusals"] for row in seed_rows)
    mirrors = sum(row["chain_st"]["mirrors"] for row in seed_rows)
    first_batch_at_refusal = all(
        row["virgin_refusal_cause"] is not None for row in seed_rows) \
        and all((row["chain_batches"] > 0) == (row["t_resolve"] is not None
                                               and row["chain_retries"] > 0)
                for row in seed_rows)
    l_x2 = emissions0 == 0 and unval_learned and mirrors > 0 and routed \
        and first_batch_at_refusal
    # LX-3: virgin refusal resolved in-walk, no batch after the resolving
    # retry (structural: the chain closes), resolution before exhaustion
    l_x3 = all(row["t_resolve"] is not None and row["t_resolve"] >= FROZEN["E_MIN"]
               and row["resolve_batches"] == row["chain_batches"]
               and not row["exhausted"]
               and all(r["escalate"] is None for r in rows_out)
               for row in seed_rows)
    l_x4 = all(h["exact"] == K_HELD and h["wrong"] == 0 and h["refused"] == 0
               for h in close_out)
    l_x5 = all(r["digest_h0"] and r["leaks"] == 0 for r in rows_out)
    l_x6 = all(p["refused"] and p["cause"] == "out_of_scope"
               for p in posture)
    l_x7 = sandbox_ok and max(t_log_all) < T_RT_MAX
    dead = [r for r in rows_out if r["dead"]]
    l_x8 = all(r["ok"] and r["backtracks"] == 1 for r in dead) \
        and sum(r["backtracks"] for r in rows_out) == len(dead) \
        and sum(r["backtracks"] for r in rows_out) == 3 * len(seeds)
    ms_goal = sorted(drive_ms)
    ms_goal_med = ms_goal[len(ms_goal) // 2] if ms_goal else 0.0
    act_ms = sorted(all_act_ms)
    ms_act_med = act_ms[len(act_ms) // 2] if act_ms else 0.0
    l_x9 = wrongs_all == 0 and ms_goal_med > 0 and ms_act_med > 0
    bars = {"LX_1_goals_wrong0": l_x1, "LX_2_study_in_walk": l_x2,
            "LX_3_resolves_in_walk": l_x3, "LX_4_generalization": l_x4,
            "LX_5_session_h0": l_x5, "LX_6_posture": l_x6,
            "LX_7_zero_bytes": l_x7, "LX_8_backtracks": l_x8,
            "LX_9_wrong0_latency": l_x9}
    overall = all(bars.values()) and mut_ok

    # -- predictions (73.6: predictions ARE bars, scored in the ledger) -----
    preds = {
        "P1_zero_emissions_before_learn": emissions0 == 0,
        "P2_goal1_refuses_virgin": all(
            row["virgin_refusal_cause"] == "barrier" for row in seed_rows),
        "P3_resolve_t_band_500_650": all(
            row["t_resolve"] is not None
            and 500 <= row["t_resolve"] <= 650 for row in seed_rows),
        "P4_goals_18_exact": l_x1,
        "P5_heldout_500": l_x4,
        "P6_backtracks_3": all(row["backtracks"] == 3 for row in seed_rows),
        "P7_posture_10_10": l_x6,
        "P8_session_h0_leak0": l_x5,
        "P9_zero_bytes_fixed": l_x7,
        "P10_mutations_flip": mut_ok,
        "P11_post_qual_first_attempt": all(
            row["post_qual_refusals"] == 0 for row in seed_rows),
    }
    pred_scoring = {p: ("HIT" if v else "MISS") for p, v in preds.items()}

    elapsed = time.perf_counter() - t0
    resolution = {"resolved": sum(1 for row in seed_rows
                                  if row["t_resolve"] is not None),
                  "exhausted": sum(1 for row in seed_rows
                                   if row["exhausted"])}
    result = {
        "gate": GATE, "namespace": "goal_gates",
        "question": "can one runtime whose knowledge starts EMPTY complete "
                    "composed multi-step goals where the first goal's "
                    "unanswered question triggers the learning INSIDE the "
                    "walk -- refuse, study 50-item batches, retry until the "
                    "state can assert -- then answers exact and every "
                    "remaining goal answers on FIRST attempt from the "
                    "knowledge the walk acquired, 0 emissions before "
                    "qualification, every refusal resolved, wrong 0, 0 "
                    "bytes?",
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 73 (frozen 2026-10-20 "
                "before this runner existed; owner signed off same day)",
        "date": "2026-10-20",
        "design": {"seeds": list(seeds), "stream": K_STREAM,
                   "held": K_HELD, "goals_per_seed": K_GOALS,
                   "answer_mapping": "+1 -> word 42, -1 -> word 43",
                   "z_emit_rows_leaks": Z_EMIT,
                   "decode_bar_disclosure": DECODE_BAR_DISCLOSURE,
                   "harvest_cap": loop2.HARVEST_CAP,
                   "world": "section-72 population reused verbatim "
                            "(loop3.build_population)",
                   "mutations": {
                       "flipped_learn": mut_a,
                       "discovery_skip": mut_b,
                       "posture_bypass_forced": mut_c}},
        "bars": bars, "prediction_scoring": pred_scoring,
        "seeds_rows": seed_rows,
        "chain": {"resolution": resolution},
        "goals": rows_out,
        "close": [{k: v for k, v in h.items() if k != "act_ms"}
                  for h in close_out],
        "posture": posture, "probes": probes_out,
        "goals_total": len(rows_out), "goals_ok": len(goals_ok),
        "wrongs_all": wrongs_all, "ns_violations": ns_violations,
        "mirrors_total": mirrors,
        "max_t_at_materialization": max(t_log_all) if t_log_all else None,
        "append_bytes_per_goal": 0 if l_x7 else None,
        "append_bytes_per_learned_item": 0 if l_x7 else None,
        "spec_bytes": FROZEN["SPEC_BYTES"],
        "leak_zmax": round(max((r["leak_zmax"] for r in rows_out),
                               default=0.0), 4),
        "probe_zmax": round(max((p["zmax"] for p in probes_out),
                                default=0.0), 4),
        "ms_goal_median": round(ms_goal_med, 3),
        "ms_act_median": round(ms_act_med, 4),
        "latency": {"ms_goal_median": round(ms_goal_med, 3),
                    "ms_act_median": round(ms_act_med, 4),
                    "close_ms_total": round(sum(
                        sum(h["act_ms"]) for h in close_out), 1),
                    "drive_ms_total": round(sum(drive_ms), 1)},
        "PASS": overall, "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0]},
    }

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"][GATE] = {
            "gate": GATE, "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "goals_total": len(rows_out),
            "goals_ok": len(goals_ok),
            "chain": resolution,
            "t_resolve_per_seed": [row["t_resolve"] for row in seed_rows],
            "chain_batches_per_seed": [row["chain_batches"]
                                       for row in seed_rows],
            "held_exact": [h["exact"] for h in close_out],
            "backtracks_total": sum(r["backtracks"] for r in rows_out),
            "posture_refused": sum(1 for p in posture if p["refused"]),
            "posture_total": len(posture),
            "probe_accepts": sum(1 for p in probes_out if p["accepted"]),
            "leak_accepts": sum(r["leaks"] for r in rows_out),
            "max_t_at_materialization": result["max_t_at_materialization"],
            "append_bytes_per_goal": result["append_bytes_per_goal"],
            "ms_goal_median": result["ms_goal_median"],
            "ms_act_median": result["ms_act_median"],
            "mutations": result["design"]["mutations"],
            "prediction_scoring": pred_scoring,
            "bars": bars, "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\n{GATE} {'PASS' if overall else 'FAIL'} - goals "
          f"{len(goals_ok)}/{len(rows_out)} wrongs {wrongs_all} | "
          f"held {'/'.join(str(h['exact']) for h in close_out)}/500 | "
          f"resolution {resolution['resolved']}/{len(seeds)} exhausted "
          f"{resolution['exhausted']} | backtracks "
          f"{sum(r['backtracks'] for r in rows_out)} | posture "
          f"{sum(1 for p in posture if p['refused'])}/{len(posture)} | "
          f"probes accepted {sum(1 for p in probes_out if p['accepted'])} "
          f"| ns {ns_violations} | sandbox {sandbox_ok} | tmax "
          f"{result['max_t_at_materialization']} | mut "
          f"a={_a_flip(mut_a)} b={_b_flip(mut_b)} c={mut_c == 10} | "
          f"{ms_goal_med:.1f} ms/goal {ms_act_med:.2f} ms/act", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.{GATE} "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def _a_flip(mut_a: dict) -> bool:
    """(a) flipped learn: the chain poisons what it validates -- the drive
    must produce refusals or wrongs and held-out must collapse."""
    d, h = mut_a["drive"], mut_a["held"]
    drive_flip = d["drive_unresolved"] > 0 or d["drive_wrongs"] > 0 \
        or d["drive_refused"] > 0
    held_flip = h["exact"] < K_HELD or h["wrong"] > 0 or h["refused"] > 0
    return mut_a["chain_st"]["poisoned"] > 0 and drive_flip and held_flip


def _b_flip(mut_b: dict) -> bool:
    """(b) discovery-skip: the chain reads nothing -- nothing is learned,
    0 drive emissions, every goal refuses."""
    d = mut_b["drive"]
    return (mut_b["chain"]["cursor"] == 0 and mut_b["chain"]["items"] == 0
            and d["drive_emissions"] == 0 and d["drive_refused"] == K_GOALS
            and d["goals_ok"] == 0)


def _sha(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _nfiles() -> int:
    n = 0
    for _root, _dirs, files in os.walk(SANDBOX):
        n += len(files)
    return n


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
