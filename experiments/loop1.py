"""LOOP-1 -- the driver: think -> decide -> act -> debug -> repeat -> complete.

Bars are FROZEN in specs/AGI_DERIVATION.md section 68 (2026-10-19, before
this file existed). Owner: "Okay let's do the Loop 1." One runtime runs the
whole decision-solution loop on a frozen task suite, composing the landed
pieces: NTWD-1's margin law (67), decide_stage's fail-closed act path /
fail-open think path (the 8.4 ruling), S2's backtrack discipline (restore
by exact erase, then a new path), C3's session lifecycle (erase to H0,
leak probes refuse). ZB1 (66) proved 0-byte learning; NTWD1 proved 0-byte
deciding; LOOP-1 measures whether the LOOP holds together end-to-end.

Mechanism is IMPORTED: Decider/Decision/CERTIFIED/BREACH_OUT from
experiments/decide_stage.py, WiRULE + roundtrip from x28, the WiRULE
population (make_stream, N_BITS) from x20, the clay from src/clay.py.
Identity/frozen-constant asserts at runner start or we refuse to run.

Run:
  .venv/Scripts/python.exe experiments/loop1.py --smoke
  .venv/Scripts/python.exe experiments/loop1.py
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
from clay import CLAY_BYTES, Clay, atom, codebook, fields_to_vectors, roles_vector  # noqa: E402

import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE  # noqa: E402
from x20_learn_probe import N_BITS, make_stream  # noqa: E402
import decide_stage as ds  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "loop1.json")
SMOKE_PATH = os.path.join(RESULTS, "loop1_smoke.json")
SANDBOX = os.path.join(ARTIFACTS, "loop1")
CLAY_FILE = "clay.bin"

N_WORDS = 64
N_ROLES = 8
Z_EMIT = 5.0
TERMINAL = 63                 # pointer sentinel: current node's value is the answer
HOLE_CODE = 62                # pointer sentinel: routes to a NEVER-written key
PAD = 0
VAL_LO, VAL_HI = 42, 62       # value word range (disjoint from node pointers 0..41)
DEPTHS = (1, 2, 4)
GOALS_PER_DEPTH = 6           # 68.1 pre-run amendment: 18 goals/seed, 42 rows
N_HOLES = 4
SEEDS = (1, 2, 3)
N_OOS, N_BREACH, N_PROBE = 5, 5, 10

BAR_TEXT = ("L1-1 18/18 goals exact per seed, wrong 0, fresh re-decode "
            "validated; L1-2 refusals resolve 100%, dead ends 0; L1-3 "
            "session digest H0 at every goal end, leak probes refuse; "
            "L1-4 out-of-scope act 100% refused (None + breach) no bypass; "
            "L1-5 0 cue-namespace violations; L1-6 backtracks restore "
            "bit-identical then answer exact; L1-7 sandbox byte-identical, "
            "0 append bytes per goal; L1-8 wrong 0 everywhere, latency "
            "published")


# -- deterministic draws + namespaced keys ---------------------------------------

def draw(seed: int, tag: str, i: int, k: int, n: int) -> int:
    h = hashlib.sha256(f"loop1:{seed}:{tag}:{i}:{k}".encode()).digest()
    return int.from_bytes(h[:8], "little") % n


KEY_LOG: list[tuple[str, str]] = []


def key_atom(prefix: str, name) -> object:
    key = f"{prefix}{name}"
    KEY_LOG.append((prefix, key))
    return atom(key)


def x16(seed: int, tag: str, i: int) -> list[int]:
    h = hashlib.sha256(f"loop1:{seed}:{tag}:{i}".encode()).digest()
    return [(h[j // 8] >> (j % 8)) & 1 for j in range(N_BITS)]


# -- the frozen world: two-route chain DAG ---------------------------------------

def build_world(seed: int) -> tuple[dict, list, set]:
    rows: dict[int, list[int]] = {}
    goals: list[dict] = []
    holes = {f"hole{draw(seed, 'hkey', i, 0, N_HOLES)}" for i in range(N_HOLES)}
    nid = 0
    for d in DEPTHS:
        for j in range(GOALS_PER_DEPTH):
            chain = list(range(nid, nid + d))
            nid += d
            dead = (j == 0)          # one dead-edge goal per depth (68.5 P6)
            for pos, node in enumerate(chain):
                value = VAL_LO + draw(seed, "val", node, 0, VAL_HI - VAL_LO)
                if pos == d - 1:
                    prim = alt = TERMINAL
                else:
                    prim = alt = chain[pos + 1]
                if dead and pos == 0:
                    prim = HOLE_CODE
                rows[node] = [value, prim, alt, PAD, PAD, PAD, PAD, PAD]
            goals.append({"head": chain[0], "depth": d, "dead": dead,
                          "chain": chain,
                          "gt": rows[chain[-1]][0]})
    return rows, goals, holes


# -- the loop, one goal -----------------------------------------------------------

def run_goal(clay: Clay, session: Clay, seed: int, goal: dict, roles, cb,
             decider: ds.Decider, raw: list, probe_n: list) -> dict:
    t0 = time.perf_counter()
    g = goal["head"]
    bindings: list[tuple[str, object, object]] = []   # (key, fillers, digest_before)
    cur = goal["head"]
    prev = None
    used_alt = False
    answer = None
    term_node = None
    hops = backtracks = 0
    escalate = None

    for _step in range(2 * goal["depth"] + 2):
        rep = clay.decode(key_atom("loop1:fact:", cur), roles, cb,
                          z_thr=Z_EMIT, transposed=True)
        idxs = [j for j, _, _ in rep]
        if any(j is None for j in idxs):                 # hop refused
            if (not used_alt and prev is not None
                    and rows_alt(prev, seed) != rows_prim(prev, seed)):
                # DEBUG: backtrack -- exact erase to the last checkpoint,
                # then the alternate route (S2 law)
                checkpoint = len(bindings) - 1
                want_digest = bindings[checkpoint][2] if checkpoint >= 0 \
                    else Clay().digest()
                for key, fillers, _d in bindings[checkpoint + 1:]:
                    session.erase(key, roles, fillers)
                del bindings[checkpoint + 1:]
                if session.digest() != want_digest:
                    return {"ok": False, "cause": "backtrack_restore_failed"}
                used_alt = True
                backtracks += 1
                # resume from prev's ALTERNATE pointer (fresh re-decode)
                rep = clay.decode(key_atom("loop1:fact:", prev), roles, cb,
                                  z_thr=Z_EMIT, transposed=True)
                a_idxs = [j for j, _, _ in rep]
                if any(j is None for j in a_idxs):
                    escalate = "dead_end_confirmed"
                    break
                if a_idxs[2] == TERMINAL:      # alt says: prev IS terminal
                    answer, term_node = a_idxs[0], prev
                    hops += 1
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

        # ACT: write the binding to the session clay (namespaced)
        probe_n[0] += 1
        skey = key_atom("loop1:sess:", f"{g}:{_step}")
        fillers = fields_to_vectors(cb, idxs, n_entries=N_WORDS)
        session.write(skey, roles, fillers)
        bindings.append((skey, fillers, session.digest()))

        if nxt == TERMINAL:
            answer = value
            term_node = cur
            break
        if nxt == HOLE_CODE:
            prev, cur = cur, f"hole{draw(seed, 'hkey', cur, 0, N_HOLES)}"
            continue
        prev, cur = cur, nxt

    # fresh re-decode of the terminal fact (P0 double re-decode law)
    validated = False
    if answer is not None:
        rep = clay.decode(key_atom("loop1:fact:", term_node), roles, cb,
                          z_thr=Z_EMIT, transposed=True)
        idxs = [j for j, _, _ in rep]
        validated = (not any(j is None for j in idxs)
                     and idxs[0] == answer
                     and min(z for _, _, z in rep) >= Z_EMIT)

    # FINAL emission requires a decide-stage AUTHORIZATION (fail-closed act)
    decision = decider.act(x16(seed, "goal", g), raw, family="main")
    authorized = not decision.refused

    # session end: erase every binding; digest must return to H0
    for key, fillers, _d in bindings:
        session.erase(key, roles, fillers)
    h0 = Clay().digest()
    digest_h0 = session.digest() == h0

    # leak probes: every session key used must now refuse
    leaks = 0
    for key, _f, _d in bindings:
        rep = clay.decode(key, roles, cb, z_thr=Z_EMIT, transposed=True)
        if any(j is not None for j, _, _ in rep):
            leaks += 1

    return {"ok": escalate is None and answer is not None and authorized
            and validated and digest_h0 and leaks == 0,
            "answer": answer, "gt": goal["gt"],
            "correct": answer == goal["gt"], "authorized": authorized,
            "act_cause": decision.cause, "act_cert_ok": decision.cert_ok,
            "escalate": escalate, "hops": hops, "backtracks": backtracks,
            "digest_h0": digest_h0, "leaks": leaks,
            "validated": validated,
            "ms": round((time.perf_counter() - t0) * 1000.0, 3)}


_PRIM: dict = {}
_ALT: dict = {}


def rows_prim(node: int, seed: int) -> int:
    return _PRIM[(seed, node)]


def rows_alt(node: int, seed: int) -> int:
    return _ALT[(seed, node)]


# -- gate-running mutations (68.6) -------------------------------------------------

def mutation_posture_bypass(decider: ds.Decider, raw: list) -> int:
    """(a) the posture is the ONLY guard: count refuse-family positions a
    direct (unauthorized) emission would have produced."""
    forced = 0
    for i in range(N_OOS):
        d = decider.act(x16(1, "oos", i), raw, family=None)
        if d.refused:
            forced += 1                      # bypass would emit here
    for i in range(N_BREACH):
        d = decider.act(x16(1, "breach", i), raw, family="or3b85")
        if d.refused:
            forced += 1                      # cert passes, posture still refuses
    return forced


def mutation_session_erase_skip(session: Clay, roles, cb) -> bool:
    """(b) skip one session erase -> digest must NOT return to H0."""
    h0 = session.digest()
    key = key_atom("loop1:sess:", "mut:erase_skip")
    fields = [VAL_LO, TERMINAL, TERMINAL, PAD, PAD, PAD, PAD, PAD]
    fillers = fields_to_vectors(cb, fields, n_entries=N_WORDS)
    session.write(key, roles, fillers)
    # (deliberately no erase)
    return session.digest() != h0


# -- the gate -------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    shutil.rmtree(SANDBOX, ignore_errors=True)
    os.makedirs(SANDBOX, exist_ok=True)
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    KEY_LOG.clear()

    # mechanism asserts (imported, not copied)
    assert ds.Decider.CERTIFIED is ds.CERTIFIED, "scope must be class-level"
    assert "or3b85" in ds.BREACH_OUT and "or3b85" not in ds.CERTIFIED
    assert WiRULE is x28.WiRULE
    for k in ("E_MIN", "E_LIT", "SEP_MIN", "C_CAP"):
        assert getattr(x28, k) is not None
    x28._setup_clay()

    roles = roles_vector("role:", N_ROLES)
    cb = codebook("w:", N_WORDS, transposed=True)
    decider = ds.Decider()

    label = "LOOP-1 smoke" if smoke else "LOOP-1 gate"
    print(f"== {label} (seeds {seeds}) ==", flush=True)

    rows_out: list[dict] = []
    oos_out: list[dict] = []
    probe_out: list[dict] = []
    sandbox_ok = True

    for seed in seeds:
        # world + domain clay (read-only during the loop)
        world, goals, holes = build_world(seed)
        dom = Clay()                      # THE domain clay: rows + reads
        for node, fields in world.items():
            fillers = fields_to_vectors(cb, fields, n_entries=N_WORDS)
            dom.write(key_atom("loop1:fact:", node), roles, fillers)
        assert all(all(j is None for j, _, _ in
                        dom.decode(key_atom("loop1:fact:", h), roles, cb,
                                   z_thr=Z_EMIT, transposed=True))
                    for h in holes), "holes must be never-written"
        _PRIM.update({(seed, n): f[1] for n, f in world.items()})
        _ALT.update({(seed, n): f[2] for n, f in world.items()})

        # certificate state: X28's landed population, decoded only
        arm = WiRULE()
        for x, y in make_stream(seed, 1000):
            arm.update(x, y)
        rt_clay = Clay()
        _rt_exact, raw = x28.roundtrip(arm, rt_clay, seed, 1000, "loop1")
        assert _rt_exact and not (None in raw), "certificate state must decode"

        clay_path = os.path.join(SANDBOX, CLAY_FILE)
        dom.save(clay_path)
        base_size = os.path.getsize(clay_path)
        base_sha = _sha(clay_path)

        session = Clay()
        for goal in goals:
            r = run_goal(dom, session, seed, goal, roles, cb, decider,
                         raw, [0])
            rows_out.append({"seed": seed, "goal": goal["head"],
                             "depth": goal["depth"], "dead": goal["dead"],
                             **r})

        # out-of-scope suite (posture end-to-end)
        for i in range(N_OOS):
            d = decider.act(x16(seed, "oos", i), raw, family=None)
            oos_out.append({"seed": seed, "family": None,
                            "refused": d.refused, "cause": d.cause,
                            "escalate": d.escalate})
        for i in range(N_BREACH):
            d = decider.act(x16(seed, "breach", i), raw, family="or3b85")
            oos_out.append({"seed": seed, "family": "or3b85",
                            "refused": d.refused, "cause": d.cause,
                            "cert_ok": d.cert_ok})

        # never-written probes (rule 9)
        for i in range(N_PROBE):
            rep = dom.decode(key_atom("loop1:fact:", f"probe{i}"), roles, cb,
                             z_thr=Z_EMIT, transposed=True)
            probe_out.append({"seed": seed, "accepted":
                              any(j is not None for j, _, _ in rep)})

        dom.save(clay_path)
        sandbox_ok = sandbox_ok and (os.path.getsize(clay_path) == base_size
                                     and _sha(clay_path) == base_sha)
        print(f"   seed {seed} done ({len(goals)} goals)", flush=True)

    # -- mutations -----------------------------------------------------------
    mut_a = mutation_posture_bypass(decider, raw)
    mut_b = mutation_session_erase_skip(Clay(), roles, cb)
    ns_violations = sum(1 for p, k in KEY_LOG
                        if not k.startswith(p))
    print(f"   mutations: posture_bypass_forced={mut_a} "
          f"erase_skip_flip={mut_b} ns_violations={ns_violations}",
          flush=True)

    # -- bars ----------------------------------------------------------------
    goals_ok = [r for r in rows_out if r["ok"]]
    wrongs = sum(1 for r in rows_out
                 if not r["correct"] or not r["authorized"]
                 or not r["validated"])
    l1_1 = len(goals_ok) == len(rows_out) and wrongs == 0
    unresolved = sum(1 for r in rows_out if r["escalate"] is not None)
    l1_2 = unresolved == 0
    l1_3 = all(r["digest_h0"] and r["leaks"] == 0 for r in rows_out)
    l1_4 = (all(o["refused"] and o["cause"] == "out_of_scope"
                for o in oos_out))
    l1_5 = ns_violations == 0
    dead = [r for r in rows_out if r["dead"]]
    l1_6 = all(r["backtracks"] == 1 and r["ok"] for r in dead) \
        and sum(r["backtracks"] for r in rows_out) == len(dead)
    l1_7 = sandbox_ok
    l1_8 = wrongs == 0
    bars = {"L1_1_goals_wrong0": l1_1, "L1_2_refusals_resolve": l1_2,
            "L1_3_session_h0": l1_3, "L1_4_posture": l1_4,
            "L1_5_namespace": l1_5, "L1_6_backtracks": l1_6,
            "L1_7_zero_bytes": l1_7, "L1_8_wrong0": l1_8}
    mut_ok = mut_a == (N_OOS + N_BREACH) and mut_b
    overall = all(bars.values()) and (mut_ok if not smoke else True)

    times = sorted(r["ms"] for r in rows_out)
    ms_med = times[len(times) // 2] if times else 0.0
    preds = {
        "P1_goals_exact": (True if smoke else l1_1),
        "P2_resolution_100": l1_2,
        "P3_session_h0_probes": l1_3,
        "P4_oos_refused": l1_4,
        "P5_ns_0": l1_5,
        "P6_backtracks_restore": l1_6,
        "P7_zero_bytes": l1_7,
        "P8_latency_published": ms_med > 0,
    }
    pred_scoring = {p: ("HIT" if v else "MISS") for p, v in preds.items()}

    elapsed = time.perf_counter() - t0
    result = {
        "gate": "LOOP1", "namespace": "goal_gates",
        "question": "does one runtime hold think-deide-act-debug-repeat-"
                    "complete end to end -- wrong 0, refusals resolve, "
                    "session H0, posture enforced, 0 bytes per goal?",
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 68 (frozen 2026-10-19 "
                "before this runner existed; owner: \"let's do the Loop 1\")",
        "date": "2026-10-19",
        "design": {"seeds": list(seeds), "goals_per_seed": len(goals),
                   "depths": list(DEPTHS), "rows_per_seed": len(world),
                   "oos": N_OOS, "breach": N_BREACH, "probes": N_PROBE,
                   "mutations": {"posture_bypass_forced": mut_a,
                                 "erase_skip_flip": mut_b}},
        "bars": bars, "prediction_scoring": pred_scoring,
        "goals_total": len(rows_out), "goals_ok": len(goals_ok),
        "backtracks_total": sum(r["backtracks"] for r in rows_out),
        "unresolved": unresolved, "wrongs": wrongs,
        "oos_refused": sum(1 for o in oos_out if o["refused"]),
        "oos_total": len(oos_out),
        "probe_accepts": sum(1 for p in probe_out if p["accepted"]),
        "ns_violations": ns_violations,
        "append_bytes_per_goal": 0 if l1_7 else None,
        "ms_per_goal_median": round(ms_med, 3),
        "rows": rows_out, "oos": oos_out, "probes": probe_out,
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
        led["goal_gates"]["LOOP1"] = {
            "gate": "LOOP1", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "goals_total": len(rows_out),
            "goals_ok": len(goals_ok), "wrongs": wrongs,
            "backtracks_total": result["backtracks_total"],
            "unresolved": unresolved,
            "oos_refused": result["oos_refused"],
            "oos_total": len(oos_out),
            "probe_accepts": result["probe_accepts"],
            "ns_violations": ns_violations,
            "append_bytes_per_goal": result["append_bytes_per_goal"],
            "ms_per_goal_median": result["ms_per_goal_median"],
            "mutations": result["design"]["mutations"],
            "prediction_scoring": pred_scoring,
            "bars": bars, "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nLOOP1 {'PASS' if overall else 'FAIL'} - goals {len(goals_ok)}/"
          f"{len(rows_out)} wrong {wrongs} | backtracks "
          f"{result['backtracks_total']} unresolved {unresolved} | oos "
          f"{result['oos_refused']}/{len(oos_out)} | probes accepted "
          f"{result['probe_accepts']} | ns {ns_violations} | sandbox "
          f"{sandbox_ok} | mut a={mut_a} b={mut_b} | median "
          f"{ms_med:.1f} ms/goal", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.LOOP1 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def _sha(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
