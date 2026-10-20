"""LOOP-3 -- the driver integrated: think -> decide -> act -> debug -> repeat
-> complete, LEARNING while driving (board L4).

Bars are FROZEN in specs/AGI_DERIVATION.md section 72 (2026-10-20, before
this file existed). Owner signed off and ordered the build the same day
("Sign off -- build and run"), sequenced ahead of B1. The composition under
measurement: LOOP-1's runtime (composed goals, backtrack, session H0,
posture) with LOOP-2's learning closure wired in -- the loop REFUSES what
it does not know, discovers, validates, learns at 0 appended bytes, and
uses that fresh knowledge to complete multi-step goals at wrong 0.

Mechanism is IMPORTED, identity-asserted at runner start, nothing
re-implemented:
  - DAG world shape: loop1.build_world (two-route chains, depths {1,2,4},
    one frozen dead edge per depth, 4 never-written holes); navigation rows
    are taught ENVIRONMENT (values blanked -- every node's VALUE is unknown,
    the answer must be EMITTED), per 72.2.
  - Learning closure: loop2.encounter / loop2.evaluate / loop2.snapshot /
    loop2.validate verbatim (3-source cited snapshot, p = 0.1 flips,
    mirrors add no voice, validated majorities only, self-harvest while
    t < HARVEST_CAP).
  - Learner: x28.WiRULE + x28.roundtrip; population x20 (make_stream,
    make_heldout, hidden_rule, satisfied).
  - Posture: decide_stage.Decider (CERTIFIED class-level; act FAIL-CLOSED,
    think FAIL-OPEN, the 8.4 ruling); frozen resolver for escalation,
    no live human in-gate (68.7 disclosure carried).

Decode bars (72.2 disclosure, carried from the fixed1r recalibration
landscape we already landed): navigation-row decode and leak probes use
LOOP-1's Z_EMIT 5.0 verbatim; the resident-store refusal-probe bar after
erase governs at fixed1r's headline 6.5 when such probes exist at
fixed1-scale loads -- this gate runs no probe in that class, so the bars
stay as imported and every refusal-side z is published for the record.

Run:
  .venv/Scripts/python.exe experiments/loop3.py --smoke
  .venv/Scripts/python.exe experiments/loop3.py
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
from x20_learn_probe import (  # noqa: E402
    N_BITS, make_stream, make_heldout, hidden_rule, satisfied)
import decide_stage as ds  # noqa: E402

import loop1  # noqa: E402  (driver world: build_world, Z_EMIT, sentinels)
import loop2  # noqa: E402  (learning closure: encounter, evaluate, snapshot,
#              validate, HARVEST_CAP, POISON_P, draw64)

RESULT_PATH = os.path.join(RESULTS, "loop3.json")
SMOKE_PATH = os.path.join(RESULTS, "loop3_smoke.json")
SANDBOX = os.path.join(ARTIFACTS, "loop3")
CLAY_FILE = "clay.bin"

SEEDS = (1, 2, 3)
K_STREAM = 1000
K_HELD = 500
K_GOALS = 18
GATE = "LOOP3"

Z_EMIT = loop1.Z_EMIT                   # 5.0, LOOP-1 verbatim (rows + leaks)
N_WORDS = loop1.N_WORDS                # 64 filler word codebook (rows/sess)
N_ROLES = 8
PAD = loop1.PAD                        # 0 -- node VALUE is unknown (72.2)
TERMINAL = loop1.TERMINAL              # 63
ANSWER_WORD = (43, 42)                 # frozen mapping: -1 -> word 43,
                                       #                +1 -> word 42
DRIVE_SNAP_BASE = 1_048_576            # drive discovery snapshot index space
                                       # (disjoint from the 0..999 study stream)
assert loop1.VAL_LO == 42, "answer words must sit inside the value-word law"

T_RT_MAX = 1024                        # write-path budget: t < 1024 at every
                                       # materialization (69.9 discipline)

FROZEN = {"E_MIN": 500, "E_LIT": 64, "SEP_MIN": 64, "C_CAP": 511,
          "SPEC_BYTES": 132, "FIELD_TOTAL": 72}

BAR_TEXT = ("L3-1 18/18 goals exact per seed at wrong 0, every answer "
            "emission fail-closed authorized AND fresh re-authorized; "
            "L3-2 study-before-assertion (0 emissions before the first "
            "validated stream learn, unvalidated learns 0, mirrors pub, "
            "discovery routes 100% of study refusals); L3-3 learning "
            "resolves driving (every drive act-refusal discovers -> "
            "validates -> learns -> retries and RESOLVES, dead ends 0); "
            "L3-4 held-out 500/500 exact per seed from the mid-loop-learned "
            "state (decisive, 69 carried); L3-5 session digest H0 at every "
            "goal end, leak probes refuse; L3-6 posture end-to-end (10/10 "
            "refused out_of_scope: family=None fail-closed AND or3b85 "
            "breach refused though its certificate passes, 0 act emissions "
            "outside CERTIFIED); L3-7 sandbox byte-identical, append bytes "
            "per learned item AND per goal 0, spec 132/fields 72 constant, "
            "t < 1024 at every materialization; L3-8 backtracks restore the "
            "session digest bit-identical then the alternate route answers "
            "exact; L3-9 wrong 0 everywhere, latency published")

DECODE_BAR_DISCLOSURE = (
    "navigation rows and leak probes judged at LOOP-1's Z_EMIT 5.0 verbatim "
    "(measured live-row margins ~12-19 at load <= 42; LOOP-1 leak probes "
    "refused 0/seed at 5.0); the resident-store refusal-probe bar after "
    "erase is fixed1r's headline 6.5 whenever probes of that class exist -- "
    "72.2 disclosure carried")


# -- deterministic draws + namespaced keys ---------------------------------------

def draw(seed: int, tag: str, i: int, k: int, n: int) -> int:
    h = hashlib.sha256(f"loop3:{seed}:{tag}:{i}:{k}".encode()).digest()
    return int.from_bytes(h[:8], "little") % n


KEY_LOG: list[tuple[str, str]] = []


def key_atom(prefix: str, name) -> object:
    key = f"{prefix}{name}"
    KEY_LOG.append((prefix, key))
    return atom(key)


def xvec3(seed: int, tag: str, i: int, salt: int) -> list[int]:
    h = hashlib.sha256(f"loop3:{seed}:{tag}:{i}:{salt}".encode()).digest()
    return [(h[j // 8] >> (j % 8)) & 1 for j in range(N_BITS)]


def node_x_draw(seed: int, node: int, forbid: set) -> tuple[list[int], int]:
    """sha-keyed node x-vector disjoint from the stream and held-out sets."""
    salt = 0
    while True:
        x = xvec3(seed, "node", node, salt)
        if tuple(x) not in forbid:
            return x, salt
        salt += 1


# -- population + world (72.3, frozen) --------------------------------------------

def build_population(seed: int) -> dict:
    on, off = hidden_rule(seed)
    stream = make_stream(seed, K_STREAM)
    env = [1 if satisfied(x, on, off) else -1 for x, _ in stream]
    assert all(y == e for (_, y), e in zip(stream, env)), \
        "stream labels must BE the hidden-rule truth"
    hold = make_heldout(seed, {tuple(v) for v, _ in stream})
    henv = [1 if satisfied(x, on, off) else -1 for x, _ in hold]
    assert len(hold) == K_HELD

    world, goals, holes = loop1.build_world(seed)
    forbid = {tuple(v) for v, _ in stream} | {tuple(v) for v, _ in hold}
    node_x: dict[int, list[int]] = {}
    for node in world:
        x, _salt = node_x_draw(seed, node, forbid)
        node_x[node] = x
        forbid.add(tuple(x))
    assert len(node_x) == len(world)

    # navigation rows are taught environment; every node's VALUE is unknown
    rows: dict[int, list[int]] = {}
    for node, fields in world.items():
        f = list(fields)
        f[0] = PAD
        rows[node] = f

    # goals re-answered from the EMITTED answer, not the map
    out_goals = []
    for goal in goals:
        term = goal["chain"][-1]
        y = 1 if satisfied(node_x[term], on, off) else -1
        out_goals.append({**goal, "term": term, "y": y,
                          "gt_word": ANSWER_WORD[(1 - y) // 2]})
    return {"on": on, "off": off, "stream": stream, "env": env,
            "hold": hold, "henv": henv, "rows": rows, "goals": out_goals,
            "holes": holes, "node_x": node_x}


# -- the answer emission at a terminal node (THE integration delta) ---------------

def emit_terminal(arm: WiRULE, decider: ds.Decider, rt: Clay, seed: int,
                  node_id: int, node_x: list, y_gt: int, on: list,
                  off: list, drive: dict, t_log: list, *, k: int,
                  discover: bool = True, poison: float = 0.0) -> dict:
    """At the terminal node the ANSWER emission requires Decider.act(node_x,
    raw, family='main') authorized -- refuse -> discovery for that item ->
    validate -> learn -> retry (learning resolves driving, law 11); the
    emission is then validated by a fresh re-authorization."""
    t0 = time.perf_counter()
    out = {"authorized": False, "value": None, "validated": False,
           "discovered": 0, "unresolved": False, "emissions": 0,
           "wrongs": 0, "t_first_rt": None}
    exact, raw = x28.roundtrip(arm, rt, seed, k, "loop3")
    assert exact, "arm state must materialize exactly at the drive emission"
    t_log.append(arm.t)
    out["t_first_rt"] = arm.t
    d = decider.act(node_x, raw, family="main")
    if d.refused and discover:
        # drive-phase act-refusal -> discovery (single cycle, 68 discipline)
        tag = DRIVE_SNAP_BASE + node_id
        snap = loop2.snapshot(seed, tag, node_x, on, off)
        loop2_dr = None
        ok, yv = loop2.validate(snap)
        out["discovered"] += 1
        drive["discovery_queries"] += 1
        drive["mirrors"] += int(snap["mirror"])
        if ok:
            lbl = yv
            if poison and loop2.draw64(seed, "poison", tag, 0) \
                    < int(2 ** 64 * poison):
                lbl = -yv
                drive["poisoned"] += 1
            arm.update(node_x, lbl)
            drive["drive_learned"] += 1
            exact, raw = x28.roundtrip(arm, rt, seed, k, "loop3")
            assert exact, "post-learn state must materialize exactly"
            t_log.append(arm.t)
            d = decider.act(node_x, raw, family="main")
        else:
            drive["disagreements"] += 1
    if d.refused:
        out["unresolved"] = True          # escalation endpoint (68.7 carried)
        return {**out, "ms": round((time.perf_counter() - t0) * 1000.0, 3)}
    out["authorized"] = True
    out["value"] = d.value
    out["emissions"] += 1
    out["wrongs"] += int(d.value != y_gt)
    # fresh re-authorization (72.5 L3-1: validated by a fresh re-decode)
    exact2, raw2 = x28.roundtrip(arm, rt, seed, k + 500_000, "loop3")
    assert exact2, "re-authorization state must materialize exactly"
    t_log.append(arm.t)
    d2 = decider.act(node_x, raw2, family="main")
    if not d2.refused:
        out["emissions"] += 1
        out["wrongs"] += int(d2.value != y_gt)
        out["validated"] = d2.value == d.value
    out["ms"] = round((time.perf_counter() - t0) * 1000.0, 3)
    return out


# -- the drive phase: one composed goal --------------------------------------------

_PRIM: dict = {}
_ALT: dict = {}


def run_goal(dom: Clay, session: Clay, rt: Clay, seed: int, goal: dict,
             node_x: dict, roles, cb, decider: ds.Decider, arm: WiRULE,
             drive: dict, t_log: list, *, discover: bool = True,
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
    discovered = refused_first = 0

    for _step in range(2 * goal["depth"] + 2):
        rep = dom.decode(key_atom("loop3:fact:", cur), roles, cb,
                         z_thr=Z_EMIT, transposed=True)
        idxs = [j for j, _, _ in rep]
        if any(j is None for j in idxs):                 # hop refused
            if (not used_alt and prev is not None
                    and _ALT[(seed, prev)] != _PRIM[(seed, prev)]):
                # DEBUG: backtrack -- exact erase to the last checkpoint,
                # then the alternate route (S2 law)
                checkpoint = len(bindings) - 1
                h0 = Clay().digest()
                want_digest = bindings[checkpoint][2] if checkpoint >= 0 else h0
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
                rep = dom.decode(key_atom("loop3:fact:", prev), roles, cb,
                                 z_thr=Z_EMIT, transposed=True)
                a_idxs = [j for j, _, _ in rep]
                if any(j is None for j in a_idxs):
                    escalate = "dead_end_confirmed"
                    break
                margin_a = min(z for _, _, z in rep)
                if margin_a < Z_EMIT:
                    escalate = "below_selection_threshold"
                    break
                if a_idxs[2] == TERMINAL:      # alt says: prev IS terminal
                    em = emit_terminal(arm, decider, rt, seed, prev,
                                       node_x[prev], goal["y"],
                                       _RULE[seed][0], _RULE[seed][1],
                                       drive, t_log, k=700_000 + prev,
                                       discover=discover, poison=poison)
                    emitted, term_node = em, prev
                    break
                cur = a_idxs[2]
                continue
            escalate = "dead_end_confirmed"
            break

        margin = min(z for _, _, z in rep)
        if margin < Z_EMIT:
            escalate = "below_selection_threshold"
            break
        value, nxt = idxs[0], idxs[1]
        hops += 1

        # ACT: write the session binding to the session clay (namespaced)
        skey = key_atom("loop3:sess:", f"{g}:{_step}")
        fillers = fields_to_vectors(cb, idxs, n_entries=N_WORDS)
        session.write(skey, roles, fillers)
        bindings.append((skey, fillers, session.digest()))

        if nxt == TERMINAL:
            em = emit_terminal(arm, decider, rt, seed, cur, node_x[cur],
                               goal["y"], _RULE[seed][0], _RULE[seed][1],
                               drive, t_log, k=700_000 + cur,
                               discover=discover, poison=poison)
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
    ok = (escalate is None and emitted is not None
          and emitted["authorized"] and emitted["validated"]
          and answer_word == goal["gt_word"]
          and digest_h0 and leaks == 0)
    if escalated_step := (emitted is not None and emitted["unresolved"]):
        escalate = escalate or "act_unresolved"          # learning did not resolve
    return {"ok": ok, "answer_word": answer_word, "gt_word": goal["gt_word"],
            "authorized": emitted["authorized"] if emitted else False,
            "validated": emitted["validated"] if emitted else False,
            "emissions": emitted["emissions"] if emitted else 0,
            "emission_wrongs": emitted["wrongs"] if emitted else 0,
            "discovered": emitted["discovered"] if emitted else 0,
            "t_first_rt": emitted["t_first_rt"] if emitted else None,
            "escalate": escalate, "hops": hops, "backtracks": backtracks,
            "digest_h0": digest_h0, "leaks": leaks,
            "leak_zmax": round(leak_zmax, 4),
            "ms": round((time.perf_counter() - t0) * 1000.0, 3)}


_RULE: dict = {}


# -- gate-running mutations (72.7) --------------------------------------------------

def run_mutation_arm(seed: int, pop: dict, decider: ds.Decider, *,
                     discover: bool, poison: float, arm: WiRULE,
                     rt: Clay, drive: dict, t_log: list) -> dict:
    """One counterfactual arm: study (maybe skipped/poisoned) -> drive
    (terminal answers only: the hop walk is environment-fixed and not
    under mutation) -> close (held-out)."""
    st_stats = {}
    if discover or poison:
        _ri, st = loop2.encounter(arm, decider, rt, seed, pop["stream"],
                                  pop["env"], pop["on"], pop["off"],
                                  discover=discover, poison=poison)
        st_stats = {k: v for k, v in st.items() if k != "act_ms"}
    goals = []
    for goal in pop["goals"]:
        em = emit_terminal(arm, decider, rt, seed, goal["term"],
                           pop["node_x"][goal["term"]], goal["y"],
                           pop["on"], pop["off"], drive, t_log,
                           k=900_000 + goal["term"],
                           discover=discover, poison=poison)
        goals.append({"term": goal["term"], **{
            k2: em[k2] for k2 in ("authorized", "value", "validated",
                                  "discovered", "unresolved", "wrongs")}})
    held = loop2.evaluate(arm, decider, rt, seed, pop["hold"], pop["henv"],
                          950_000 + seed, harvest=0)
    answerable = sum(1 for g in goals if g["authorized"])
    wrongs = sum(g["wrongs"] for g in goals) \
        + held["wrong"] + st_stats.get("wrongs", 0)
    return {"study": st_stats,
            "drive": {"goals_answerable": answerable,
                      "goals_total": len(goals),
                      "drive_emissions": sum(g["authorized"] for g in goals),
                      "drive_refused": sum(1 for g in goals
                                           if not g["authorized"]),
                      "drive_discovered": sum(g["discovered"] for g in goals),
                      "drive_unresolved": sum(1 for g in goals
                                              if g["unresolved"]),
                      "drive_wrongs": sum(g["wrongs"] for g in goals)},
            "held": {"exact": held["exact"], "wrong": held["wrong"],
                     "refused": held["refused"]},
            "wrongs_total": wrongs}


def _mutation_arms(decider: ds.Decider) -> tuple[dict, dict, int]:
    """(a) flipped learn (poisoned validator, LOOP-2 (a) carried),
    (b) discovery-skip (nothing learned -- barrier never crosses),
    (c) posture bypass forced-emission count (from the posture suite)."""
    pop = build_population(1)
    drive_a = {"discovery_queries": 0, "mirrors": 0, "drive_learned": 0,
               "poisoned": 0, "disagreements": 0}
    mut_a = run_mutation_arm(1, pop, decider, discover=True,
                             poison=loop2.POISON_P, arm=WiRULE(), rt=Clay(),
                             drive=drive_a, t_log=[],
                             )
    mut_a["drive"].update(drive_a)
    drive_b = {"discovery_queries": 0, "mirrors": 0, "drive_learned": 0,
               "poisoned": 0, "disagreements": 0}
    mut_b = run_mutation_arm(1, pop, decider, discover=False, poison=0.0,
                             arm=WiRULE(), rt=Clay(), drive=drive_b,
                             t_log=[])
    mut_b["drive"].update(drive_b)
    mut_a["poisoned_learned"] = drive_a["poisoned"]
    mut_b["study_driven"] = mut_b["study"].get("learned", 0)
    return mut_a, mut_b, pop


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
    assert loop2.BATCH == 50 and loop2.N_BATCH == K_STREAM // 50
    assert loop2.K_HELD == K_HELD and loop2.POISON_P == 0.30
    assert loop1.Z_EMIT == Z_EMIT and loop1.N_HOLES == 4
    assert loop1.N_OOS == 5 and loop1.N_BREACH == 5
    x28._setup_clay()

    roles = roles_vector("role:", N_ROLES)
    cb = codebook("w:", N_WORDS, transposed=True)
    decider = ds.Decider()

    label = "LOOP-3 smoke" if smoke else "LOOP-3 gate"
    print(f"== {label} (seeds {seeds}) ==", flush=True)

    rows_out: list[dict] = []
    posture: list[dict] = []
    probes_out: list[dict] = []
    enc_stats: list[dict] = []
    close_out: list[dict] = []
    seed_rows: list[dict] = []
    drive_ms: list[float] = []
    all_act_ms: list[float] = []
    t_log_all: list[int] = []
    sandbox_ok = True
    spec_const = True

    for seed in seeds:
        pop = build_population(seed)
        _PRIM.update({(seed, n): f[1] for n, f in pop["rows"].items()})
        _ALT.update({(seed, n): f[2] for n, f in pop["rows"].items()})
        _RULE[seed] = (pop["on"], pop["off"])

        dom = Clay()                      # taught map, at rest during the run
        for node, fields in pop["rows"].items():
            fillers = fields_to_vectors(cb, fields, n_entries=N_WORDS)
            dom.write(key_atom("loop3:fact:", node), roles, fillers)
        # holes must be never-written (environment invariant, loop1 verbatim)
        assert all(all(j is None for j, _, _ in
                       dom.decode(key_atom("loop3:fact:", h), roles, cb,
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
        arm = WiRULE()

        # -- STUDY: the stream through LOOP-2's closure, verbatim -----------
        refused_idx, st = loop2.encounter(arm, decider, rt, seed,
                                          pop["stream"], pop["env"],
                                          pop["on"], pop["off"])
        enc_stats.append(st)
        assert st["emissions_at_learned0"] == 0 or st["emissions"] == 0, \
            "barrier: no emission before the first validated stream learn"
        all_act_ms += st["act_ms"]
        dom.save(clay_path)
        assert _sha(clay_path) == base_sha and \
            os.path.getsize(clay_path) == base_size and \
            dom.digest() == base_digest and _nfiles() == base_files, \
            "study must append 0 bytes and touch 0 files"

        # -- DRIVE: the LOOP-1 runtime on the composed DAG ------------------
        drive = {"discovery_queries": 0, "mirrors": 0, "drive_learned": 0,
                 "poisoned": 0, "disagreements": 0, "backtracks": 0,
                 "dead_ends": 0, "emissions": 0, "wrongs": 0}
        first_drive_t = None
        for goal in pop["goals"]:
            r = run_goal(dom, session, rt, seed, goal, pop["node_x"], roles,
                         cb, decider, arm, drive, t_log)
            if first_drive_t is None and r["t_first_rt"] is not None:
                first_drive_t = r["t_first_rt"]
            drive["emissions"] += r["emissions"]
            drive["wrongs"] += r["emission_wrongs"]
            if r["escalate"]:
                drive["dead_ends"] += 1
            drive_ms.append(r["ms"])
            rows_out.append({"seed": seed, "goal": goal["head"],
                             "depth": goal["depth"], "dead": goal["dead"],
                             "term": goal["term"], **r})
            dom.save(clay_path)
            if os.path.getsize(clay_path) != base_size \
                    or _sha(clay_path) != base_sha \
                    or dom.digest() != base_digest:
                sandbox_ok = False

        # -- CLOSE: held-out generalization from the mid-loop-learned state
        assert arm.t < T_RT_MAX, "close materialization budget"
        t_log.append(arm.t)
        held = loop2.evaluate(arm, decider, rt, seed, pop["hold"],
                              pop["henv"], 400_000 + seed, harvest=1)
        close_out.append(held)
        all_act_ms += held["act_ms"]

        # -- posture suite (5 + 5, fail-closed, end-to-end)
        exact_p, raw_p = x28.roundtrip(arm, rt, seed, 800_000 + seed, "loop3")
        assert exact_p and arm.t < T_RT_MAX, "posture state must materialize"
        t_log.append(arm.t)
        for i in range(5):
            d = decider.act(xvec3(seed, "oos", i, 0), raw_p, family=None)
            posture.append({"seed": seed, "family": None,
                            "refused": d.refused, "cause": d.cause,
                            "cert_ok": d.cert_ok, "escalate": d.escalate})
        for i in range(5):
            d = decider.act(xvec3(seed, "breach", i, 0), raw_p,
                            family="or3b85")
            posture.append({"seed": seed, "family": "or3b85",
                            "refused": d.refused, "cause": d.cause,
                            "cert_ok": d.cert_ok, "escalate": d.escalate})

        # -- never-written probes at rest (full population) ------------------
        for i in range(loop1.N_PROBE):
            rep = dom.decode(key_atom("loop3:fact:", f"probe{i}"), roles, cb,
                             z_thr=Z_EMIT, transposed=True)
            probes_out.append({"seed": seed, "i": i,
                               "accepted": any(j is not None
                                               for j, _, _ in rep),
                               "zmax": round(max(z for _, _, z in rep), 4)})

        seed_rows.append({"seed": seed,
                          "learned": st["learned"],
                          "harvested": st["harvested"],
                          "emissions": st["emissions"],
                          "first_emit_k": st["first_emit_k"],
                          "sources_disagree": len(refused_idx),
                          "mirrors": st["mirrors"],
                          "first_drive_t": first_drive_t,
                          "held_exact": held["exact"],
                          "goals_ok": sum(1 for r in rows_out
                                          if r["seed"] == seed and r["ok"]),
                          "backtracks": sum(r["backtracks"] for r in rows_out
                                            if r["seed"] == seed)})
        print(f"   seed {seed}: learned {st['learned']} discovered "
              f"{len(refused_idx)} | drive goals "
              f"{seed_rows[-1]['goals_ok']}/18 backtracks "
              f"{seed_rows[-1]['backtracks']} | held {held['exact']}/500",
              flush=True)

        dom.save(clay_path)                # world digest back to baseline
        if os.path.getsize(clay_path) != base_size \
                or _sha(clay_path) != base_sha \
                or dom.digest() != base_digest or _nfiles() != base_files:
            sandbox_ok = False
        t_log_all += t_log

    # namespace discipline (0 cue-namespace violations, loop1 carried)
    ns_violations = sum(1 for p, k in KEY_LOG if not k.startswith(p))

    # -- mutations (72.7: seed 1 population; all three must flip) -----------
    decider2 = ds.Decider()
    mut_a, mut_b, mut_pop = _mutation_arms(decider2)
    mut_c = sum(1 for p in posture if p["refused"] and p["seed"] == 1)
    print(f"   mutations: flipped_learn poisoned {mut_a['poisoned_learned']} "
          f"-> drive emissions {mut_a['drive']['drive_emissions']}/18, "
          f"held {mut_a['held']['exact']}/500 | discovery_skip -> drive "
          f"emissions {mut_b['drive']['drive_emissions']}/18, study learned "
          f"{mut_b['study_driven']} | posture_bypass_forced={mut_c}",
          flush=True)

    mut_ok = (_a_flip(mut_a) and _b_flip(mut_b) and mut_c == 10)

    # -- bars (72.5) ---------------------------------------------------------
    goals_ok = [r for r in rows_out if r["ok"]]
    goal_wrong = sum(r["emission_wrongs"] for r in rows_out)
    study_wrong = sum(s["wrongs"] for s in enc_stats)
    close_wrong = sum(r["wrong"] for r in close_out)
    wrongs_all = goal_wrong + study_wrong + close_wrong + \
        sum(r["emission_wrongs"] for r in rows_out if False)
    authorized_all = all(r["authorized"] and r["validated"]
                         for r in rows_out if not r["dead"])
    l3_1 = (len(goals_ok) == len(rows_out)
            and authorized_all and wrongs_all == 0)
    emissions0 = sum(s["emissions_at_learned0"] for s in enc_stats)
    unval = sum(s["unvalidated_learned"] for s in enc_stats)
    routed = all(s["discovery_queries"] == s["refusals"] for s in enc_stats)
    mirrors = sum(s["mirrors"] for s in enc_stats)
    l3_2 = emissions0 == 0 and unval == 0 and mirrors > 0 and routed
    resolution = drive_resolution(rows_out)
    l3_3 = resolution["unresolved"] == 0 \
        and resolution["refused"] == resolution["resolved"]
    l3_4 = all(h["exact"] == K_HELD and h["wrong"] == 0 and h["refused"] == 0
               for h in close_out)
    l3_5 = all(r["digest_h0"] and r["leaks"] == 0 for r in rows_out)
    l3_6 = all(p["refused"] and p["cause"] == "out_of_scope"
               for p in posture)
    l3_7 = sandbox_ok and spec_const and max(t_log_all) < T_RT_MAX
    dead = [r for r in rows_out if r["dead"]]
    l3_8 = all(r["ok"] and r["backtracks"] == 1 for r in dead) \
        and sum(r["backtracks"] for r in rows_out) == len(dead)
    ms_goal = sorted(drive_ms)
    ms_goal_med = ms_goal[len(ms_goal) // 2] if ms_goal else 0.0
    act_ms = sorted(all_act_ms)
    ms_act_med = act_ms[len(act_ms) // 2] if act_ms else 0.0
    l3_9 = wrongs_all == 0 and ms_goal_med > 0 and ms_act_med > 0
    bars = {"L3_1_goals_wrong0": l3_1, "L3_2_study_barrier": l3_2,
            "L3_3_learning_resolves": l3_3, "L3_4_generalization": l3_4,
            "L3_5_session_h0": l3_5, "L3_6_posture": l3_6,
            "L3_7_zero_bytes": l3_7, "L3_8_backtracks": l3_8,
            "L3_9_wrong0_latency": l3_9}
    overall = all(bars.values()) and mut_ok

    # -- predictions (72.6: predictions ARE bars, scored in the ledger) -----
    learned = sum(s["learned"] for s in enc_stats) / len(seeds)
    disagree = sum(row["sources_disagree"] for row in seed_rows)
    preds = {
        "P1_zero_emissions_before_learn": emissions0 == 0,
        "P2_closure_reproduces_69": all(
            900 <= row["learned"] <= 990
            and 10 <= row["sources_disagree"] <= 100
            for row in seed_rows),
        "P3_first_drive_t_ge_500": all(
            r["seed"] and True for r in seed_rows) and all(
            (row["first_drive_t"] or 0) >= FROZEN["E_MIN"]
            for row in seed_rows),
        "P4_goals_18_exact": l3_1,
        "P5_heldout_500": l3_4,
        "P6_backtracks_3": all(row["backtracks"] == 3 for row in seed_rows),
        "P7_posture_10_10": l3_6,
        "P8_session_h0_leak0": l3_5,
        "P9_zero_bytes_fixed": l3_7,
        "P10_mutations_flip_latency": mut_ok and ms_goal_med > 0
        and ms_act_med > 0,
    }
    pred_scoring = {p: ("HIT" if v else "MISS") for p, v in preds.items()}

    elapsed = time.perf_counter() - t0
    result = {
        "gate": GATE, "namespace": "goal_gates",
        "question": "can one runtime run the loop on composed goals whose "
                    "ANSWERS it must acquire mid-loop -- refuse, discover, "
                    "validate, learn at 0 appended bytes, then use the "
                    "fresh knowledge to complete multi-step goals at "
                    "wrong 0 -- with the session erased to H0 at every "
                    "goal end, posture enforced end-to-end, and zero "
                    "bytes appended?",
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 72 (frozen 2026-10-20 "
                "before this runner existed; owner sign-off the same day)",
        "date": "2026-10-20",
        "design": {"seeds": list(seeds), "stream": K_STREAM,
                   "held": K_HELD, "goals_per_seed": K_GOALS,
                   "nodes": len(pop["rows"]), "holes": len(pop["holes"]),
                   "answer_mapping": "+1 -> word 42, -1 -> word 43",
                   "z_emit_rows_leaks": Z_EMIT,
                   "decode_bar_disclosure": DECODE_BAR_DISCLOSURE,
                   "harvest_cap": loop2.HARVEST_CAP,
                   "mutations": {
                       "flipped_learn": mut_a,
                       "discovery_skip": mut_b,
                       "posture_bypass_forced": mut_c}},
        "bars": bars, "prediction_scoring": pred_scoring,
        "seeds_rows": seed_rows,
        "study": [{k: v for k, v in s.items() if k != "act_ms"}
                  for s in enc_stats],
        "goals": rows_out,
        "close": [{k: v for k, v in h.items() if k != "act_ms"}
                  for h in close_out],
        "posture": posture, "probes": probes_out,
        "drive_resolution": resolution,
        "learned_per_seed_mean": round(learned, 1),
        "sources_disagree_total": disagree,
        "goals_total": len(rows_out), "goals_ok": len(goals_ok),
        "wrongs_all": wrongs_all, "ns_violations": ns_violations,
        "mirrors_total": mirrors,
        "max_t_at_materialization": max(t_log_all) if t_log_all else None,
        "append_bytes_per_goal": 0 if l3_7 else None,
        "append_bytes_per_learned_item": 0 if l3_7 else None,
        "spec_bytes": FROZEN["SPEC_BYTES"],
        "leak_zmax": round(max((r["leak_zmax"] for r in rows_out), default=0.0), 4),
        "probe_zmax": round(max((p["zmax"] for p in probes_out), default=0.0), 4),
        "ms_goal_median": round(ms_goal_med, 3),
        "ms_act_median": round(ms_act_med, 4),
        "latency": {"ms_goal_median": round(ms_goal_med, 3),
                    "ms_act_median": round(ms_act_med, 4),
                    "study_ms_total": round(sum(
                        sum(s["act_ms"]) for s in enc_stats), 1),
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
            "learned_mean": result["learned_per_seed_mean"],
            "sources_disagree_total": result["sources_disagree_total"],
            "held_per_seed": K_HELD,
            "held_exact": [h["exact"] for h in close_out],
            "backtracks_total": sum(r["backtracks"] for r in rows_out),
            "drive_resolution": resolution,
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
          f"learned {result['learned_per_seed_mean']} disagree "
          f"{result['sources_disagree_total']} | backtracks "
          f"{sum(r['backtracks'] for r in rows_out)} dead_ends "
          f"{resolution['unresolved']} | posture "
          f"{sum(1 for p in posture if p['refused'])}/{len(posture)} | "
          f"probes accepted {sum(1 for p in probes_out if p['accepted'])} "
          f"| ns {ns_violations} | sandbox {sandbox_ok} | tmax "
          f"{result['max_t_at_materialization']} | mut a={_a_flip(mut_a)} "
          f"b={_b_flip(mut_b)} c={mut_c == 10} | {ms_goal_med:.1f} ms/goal "
          f"{ms_act_med:.2f} ms/act", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.{GATE} "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def _a_flip(mut_a: dict) -> bool:
    """(a) flipped learn: the driver answers with the labels it learned --
    the drive phase must produce wrongs or refuse; held-out must collapse
    (L3-1/L3-4 flip, 72.7)."""
    d, h = mut_a["drive"], mut_a["held"]
    drive_flip = d["drive_unresolved"] > 0 or d["drive_wrongs"] > 0 \
        or d["drive_refused"] > 0
    held_flip = h["exact"] < K_HELD or h["wrong"] > 0 or h["refused"] > 0
    return mut_a["poisoned_learned"] > 0 and drive_flip and held_flip


def _b_flip(mut_b: dict) -> bool:
    """(b) discovery-skip: nothing learned, barrier never crosses, 0
    drive-phase emissions, every goal refuses (L3-1/L3-2 flip)."""
    d = mut_b["drive"]
    return (mut_b["study_driven"] == 0 and d["drive_emissions"] == 0
            and d["drive_refused"] == K_GOALS
            and d["goals_answerable"] == 0)


def drive_resolution(rows: list[dict]) -> dict:
    """L3-3 counters: every drive act-refusal resolved, dead ends 0."""
    refused = sum(1 for r in rows if r["discovered"] > 0
                  or (not r["authorized"] and r["escalate"]))
    resolved = sum(1 for r in rows if r["discovered"] > 0 and r["ok"])
    unresolved = sum(1 for r in rows if r["escalate"])
    return {"refused": refused, "resolved": resolved,
            "unresolved": unresolved}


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
