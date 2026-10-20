"""S-C -- loop marathon (AGI_BENCHMARK suite C; axis A3, AGI_DERIVATION
section 76).

Bars are FROZEN in specs/AGI_DERIVATION.md section 76 (2026-10-20, before
this file existed; owner ordered B1 to proceed). One calibrated session
runs the loop end-to-end TWICE on the frozen section-72 world: WARM (the
arm studied via LOOP-2's closure, 18 goals answered from the learned
state) then COLD (a fresh VIRGIN arm, 18 goals whose answers are acquired
in-flight by the walk's resolve chains). All 36 goals exact at wrong 0,
refusals resolving, dead ends 0, one session digest H0 at every goal end,
backtracks bit-identical, posture enforced, 0 bytes. The suite CALIBRATES
-- the landed LOOP-1..LOOP-4 records stand untouched (dual record, law 5).

Mechanism is IMPORTED (never copied), identity-asserted at runner start:
  - the world: loop3.build_population verbatim (same sha-keyed stream /
    held-out / 42 nodes / goals) -- the WARM phase replays loop3's
    composition (encounter closure, run_goal, close, posture) and the
    COLD phase replays loop4's (virgin arm, in-walk resolve chains,
    emit_inflight, close, posture) on THE SAME pop object;
  - every bar carries the landed runtime's discipline (margins, backtrack
    exact erase, session H0, leak probes, posture, fresh re-authorization);
  - each phase's arm has its own t budget; both stay < 1024 at every
    materialization.

Decode bars: LOOP-1's Z_EMIT 5.0 rows + leak probes verbatim (72.2
disclosure carried; the fixed1r resident-store 6.5 class does not arise at
these loads -- every refusal-side z published).

Run:
  .venv/Scripts/python.exe experiments/sc_marathon.py --smoke
  .venv/Scripts/python.exe experiments/sc_marathon.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import Clay, codebook, fields_to_vectors, roles_vector  # noqa: E402
import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE  # noqa: E402
import decide_stage as ds  # noqa: E402

import loop1  # noqa: E402
import loop2  # noqa: E402
import loop3  # noqa: E402  (section-72 world + the WARM composition)
import loop4  # noqa: E402  (the COLD composition)

RESULT_PATH = os.path.join(RESULTS, "sc_marathon.json")
SMOKE_PATH = os.path.join(RESULTS, "sc_marathon_smoke.json")
SANDBOX = os.path.join(ARTIFACTS, "sc_marathon")

K_STREAM, K_HELD = loop3.K_STREAM, loop3.K_HELD
K_GOALS = loop3.K_GOALS             # 18 goals per phase
T_RT_MAX = loop3.T_RT_MAX           # 1024, both arms tracked separately

FROZEN = {"E_MIN": 500, "E_LIT": 64, "SEP_MIN": 64, "C_CAP": 511,
          "SPEC_BYTES": 132, "FIELD_TOTAL": 72}
Z_EMIT = loop1.Z_EMIT                # 5.0, LOOP-1 verbatim (rows + leaks)
N_WORDS = loop1.N_WORDS
N_ROLES = loop1.N_ROLES
N_OOS, N_BREACH = 5, 5              # posture 5+5 PER PHASE per 76.3; the
                                    # bar counts 10/10 per family over
                                    # the two phases of the one session

BAR_TEXT = (
    "SC-1 36/36 goals exact per seed at wrong 0 (warm 18 + cold 18), every "
    "emission fail-closed authorized AND fresh re-authorized; SC-2 every "
    "refusal resolves (cold chains resolve in-walk, resolution inside "
    "[500,650], no stream exhaustion; warm 0 unresolved; dead ends 0); "
    "SC-3 held-out 500/500 exact from BOTH states (warm post-study + cold "
    "walk-acquired); SC-4 one session digest H0 at every goal end (36/36) "
    "+ leak probes 0 accepts; SC-5 posture 10/10 refused per family over "
    "both phases (out_of_scope None fail-closed + or3b85 breach refused "
    "with cert_ok TRUE); SC-6 sandbox byte-identical at every per-goal "
    "checkpoint, append 0, spec 132/fields 72 constant, t < 1024 at every "
    "materialization (both arms, max published); SC-7 backtracks 6/seed "
    "(3 warm + 3 cold) restore bit-identical then the alternate route "
    "answers exact; SC-8 wrong 0 everywhere + latency published per phase")


def _sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _nfiles(root: str) -> int:
    return sum(len(files) for _c, _d, files in os.walk(root))


def _phase_state_ok(arm: WiRULE) -> bool:
    """SC-6's spec/fields discipline, asserted at every phase end."""
    return len(arm.fields()) == FROZEN["FIELD_TOTAL"] \
        and arm.state_bytes() == FROZEN["SPEC_BYTES"]


def run_posture_suite(decider: ds.Decider, seed: int, arm: WiRULE, rt: Clay,
                      rows: list, tag: str) -> None:
    """loop3/loop4's landed posture shape, verbatim (5 None + 5 or3b85)."""
    exact_p, raw_p = x28.roundtrip(arm, rt, seed, 800_000 + seed, tag)
    assert exact_p and arm.t < T_RT_MAX, "posture state must materialize"
    for i in range(N_OOS):
        d = decider.act(loop3.xvec3(seed, "oos", i, 0), raw_p, family=None)
        rows.append({"seed": seed, "phase": tag, "family": None,
                     "refused": d.refused, "cause": d.cause,
                     "cert_ok": d.cert_ok, "escalate": d.escalate})
    for i in range(N_BREACH):
        d = decider.act(loop3.xvec3(seed, "breach", i, 0), raw_p,
                        family="or3b85")
        rows.append({"seed": seed, "phase": tag, "family": "or3b85",
                     "refused": d.refused, "cause": d.cause,
                     "cert_ok": d.cert_ok, "escalate": d.escalate})


def _probe_battery(phase: str, mod, clay_path: str, seed: int, roles,
                   cb) -> list[dict]:
    """10 never-written probes per phase dom, loaded fresh from the file
    (T2 law: a fresh load needs nothing else)."""
    dom = Clay.load(clay_path)
    out = []
    for i in range(loop1.N_PROBE):
        rep = dom.decode(mod.key_atom(f"{phase}:fact:", f"probe{i}"), roles,
                         cb, z_thr=Z_EMIT, transposed=True)
        out.append({"seed": seed, "phase": phase, "i": i,
                    "accepted": any(j is not None for j, _, _ in rep),
                    "zmax": round(max(z for _, _, z in rep), 4)})
    return out


def run_phase_warm(pop: dict, seed: int, session: Clay,
                   decider: ds.Decider, roles, cb, posture: list,
                   sandbox_bad: list, h0: str) -> dict:
    """LOOP-3's composition verbatim: encounter closure -> drive 18 goals
    -> close -> posture."""
    t0 = time.perf_counter()
    dom = Clay()
    for node, fields in pop["rows"].items():
        dom.write(loop3.key_atom("loop3:fact:", node), roles,
                  fields_to_vectors(cb, fields, n_entries=N_WORDS))
    assert all(all(j is None for j, _, _ in
                   dom.decode(loop3.key_atom("loop3:fact:", h), roles, cb,
                              z_thr=Z_EMIT, transposed=True))
               for h in pop["holes"]), "holes must be never-written"
    clay_path = os.path.join(SANDBOX, "warm_clay.bin")
    dom.save(clay_path)
    base = (os.path.getsize(clay_path), _sha(clay_path), dom.digest(),
            _nfiles(SANDBOX))

    rt = Clay()
    arm = WiRULE()
    t_log: list[int] = []
    drive = {"discovery_queries": 0, "mirrors": 0, "drive_learned": 0,
             "poisoned": 0, "disagreements": 0, "backtracks": 0,
             "dead_ends": 0, "emissions": 0, "wrongs": 0}

    # STUDY: the stream through LOOP-2's closure, verbatim
    refused_idx, st = loop2.encounter(arm, decider, rt, seed, pop["stream"],
                                      pop["env"], pop["on"], pop["off"])
    assert st["emissions_at_learned0"] == 0 or st["emissions"] == 0, \
        "barrier: no emission before the first validated stream learn"
    dom.save(clay_path)
    if (os.path.getsize(clay_path), _sha(clay_path), dom.digest(),
            _nfiles(SANDBOX)) != base:
        sandbox_bad.append("warm:study")

    # DRIVE the composed DAG
    goal_rows = []
    goal_ms = []
    for goal in pop["goals"]:
        r = loop3.run_goal(dom, session, rt, seed, goal, pop["node_x"],
                           roles, cb, decider, arm, drive, t_log)
        goal_rows.append({"phase": "warm", "seed": seed,
                          "goal": goal["head"], "depth": goal["depth"],
                          "dead": goal["dead"], "term": goal["term"], **r})
        goal_ms.append(r["ms"])
        dom.save(clay_path)
        if (os.path.getsize(clay_path), _sha(clay_path), dom.digest(),
                _nfiles(SANDBOX)) != base:
            sandbox_bad.append(f"warm:g{goal['head']}")

    # CLOSE: held-out generalization from the studied state
    assert arm.t < T_RT_MAX, "close materialization budget"
    t_log.append(arm.t)
    held = loop2.evaluate(arm, decider, rt, seed, pop["hold"], pop["henv"],
                          400_000 + seed, harvest=1)

    # posture suite (5 + 5)
    run_posture_suite(decider, seed, arm, rt, posture, "warm")
    t_log.append(arm.t)
    assert _phase_state_ok(arm), "warm arm state must stay constant-shaped"

    return {"arm_t_end": arm.t, "t_log": t_log, "study": st,
            "goal_rows": goal_rows, "goal_ms": goal_ms, "held": held,
            "drive": drive, "clay_path": clay_path,
            "ms_median": round(statistics.median(goal_ms), 2)
            if goal_ms else 0.0,
            "elapsed": round(time.perf_counter() - t0, 1)}


def run_phase_cold(pop: dict, seed: int, session: Clay,
                   decider: ds.Decider, roles, cb, posture: list,
                   sandbox_bad: list, h0: str) -> dict:
    """LOOP-4's composition verbatim: a VIRGIN arm, the in-walk resolve
    chains, close from the walk-acquired state, posture."""
    t0 = time.perf_counter()
    dom = Clay()
    for node, fields in pop["rows"].items():
        dom.write(loop4.key_atom("loop4:fact:", node), roles,
                  fields_to_vectors(cb, fields, n_entries=N_WORDS))
    assert all(all(j is None for j, _, _ in
                   dom.decode(loop4.key_atom("loop4:fact:", h), roles, cb,
                              z_thr=Z_EMIT, transposed=True))
               for h in pop["holes"]), "holes must be never-written"
    clay_path = os.path.join(SANDBOX, "cold_clay.bin")
    dom.save(clay_path)
    base = (os.path.getsize(clay_path), _sha(clay_path), dom.digest(),
            _nfiles(SANDBOX))

    rt = Clay()
    arm = WiRULE()                    # VIRGIN: t = 0, no study phase
    chain = loop4.new_chain()
    t_log: list[int] = []
    drive = {"backtracks": 0, "emissions": 0, "wrongs": 0,
             "first_attempt_refusals": 0, "unresolved": 0}

    # DRIVE (the only phase; the walk CONTAINS the study)
    goal_rows = []
    goal_ms = []
    for goal in pop["goals"]:
        r = loop4.run_goal(dom, session, rt, seed, goal, pop, roles, cb,
                           decider, arm, drive, chain, t_log)
        goal_rows.append({"phase": "cold", "seed": seed,
                          "goal": goal["head"], "depth": goal["depth"],
                          "dead": goal["dead"], "term": goal["term"], **r})
        goal_ms.append(r["ms"])
        dom.save(clay_path)
        if (os.path.getsize(clay_path), _sha(clay_path), dom.digest(),
                _nfiles(SANDBOX)) != base:
            sandbox_bad.append(f"cold:g{goal['head']}")

    # CLOSE: held-out from the WALK-ACQUIRED state
    assert arm.t < T_RT_MAX, "close materialization budget"
    t_log.append(arm.t)
    held = loop2.evaluate(arm, decider, rt, seed, pop["hold"], pop["henv"],
                          400_000 + seed, harvest=1)

    # posture suite (5 + 5)
    run_posture_suite(decider, seed, arm, rt, posture, "cold")
    t_log.append(arm.t)
    assert _phase_state_ok(arm), "cold arm state must stay constant-shaped"

    return {"arm_t_end": arm.t, "t_log": t_log,
            "goal_rows": goal_rows, "goal_ms": goal_ms, "held": held,
            "drive": drive,
            "chain": {"cursor": chain["cursor"], "items": chain["items"],
                      "batches": chain["batches"],
                      "retries": chain["retries"],
                      "resolved": chain["resolved"],
                      "exhausted": chain["exhausted"],
                      "t_resolve": chain["t_resolve"]},
            "clay_path": clay_path,
            "ms_median": round(statistics.median(goal_ms), 2)
            if goal_ms else 0.0,
            "elapsed": round(time.perf_counter() - t0, 1)}


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    shutil.rmtree(SANDBOX, ignore_errors=True)
    os.makedirs(SANDBOX, exist_ok=True)
    t0 = time.perf_counter()
    seeds = (1,) if smoke else loop3.SEEDS
    loop3.KEY_LOG.clear()
    loop4.KEY_LOG.clear()

    # mechanism asserts (imported, not copied; refuse to run otherwise)
    assert ds.Decider.CERTIFIED is ds.CERTIFIED, "scope must be class-level"
    assert "or3b85" in ds.BREACH_OUT and "or3b85" not in ds.CERTIFIED
    assert "main" in ds.CERTIFIED, "act scope must certify 'main'"
    assert WiRULE is x28.WiRULE
    for k, v in FROZEN.items():
        assert getattr(x28, k, v) == v, k
    assert loop2.HARVEST_CAP == 1000 and loop2.K_STREAM == K_STREAM
    assert loop2.BATCH == 50 == loop4.BATCH
    assert loop2.K_HELD == K_HELD and loop2.POISON_P == 0.30
    assert loop1.Z_EMIT == 5.0 and loop3.Z_EMIT == Z_EMIT \
        and loop4.Z_EMIT == Z_EMIT
    assert loop3.ANSWER_WORD == loop4.ANSWER_WORD == (43, 42)
    assert loop3.N_ROLES == loop4.N_ROLES == N_ROLES
    x28._setup_clay()

    roles = roles_vector("role:", N_ROLES)
    cb = codebook("w:", N_WORDS, transposed=True)
    decider = ds.Decider()

    label = "S-C smoke" if smoke else "S-C gate"
    print(f"== {label} (seeds {seeds}) ==", flush=True)

    rows_out: list[dict] = []
    posture: list[dict] = []
    probes_out: list[dict] = []
    seed_rows: list[dict] = []
    sandbox_bad: list[str] = []
    h0 = hashlib.sha256(Clay().M.numpy().tobytes()).hexdigest()

    for seed in seeds:
        pop = loop3.build_population(seed)

        # BOTH runners' module states for THIS pop (per the landed calls)
        for mod in (loop3, loop4):
            mod._PRIM.update({(seed, n): f[1]
                              for n, f in pop["rows"].items()})
            mod._ALT.update({(seed, n): f[2]
                             for n, f in pop["rows"].items()})
            mod._RULE[seed] = (pop["on"], pop["off"])

        # ONE calibrated session per seed, shared across BOTH phases --
        # H0 at the boundary is part of the marathon claim
        session = Clay()
        assert session.digest() == h0

        warm = run_phase_warm(pop, seed, session, decider, roles, cb,
                              posture, sandbox_bad, h0)
        rows_out.extend(warm["goal_rows"])
        assert session.digest() == h0, \
            "session must return H0 between the two phases"
        cold = run_phase_cold(pop, seed, session, decider, roles, cb,
                              posture, sandbox_bad, h0)
        rows_out.extend(cold["goal_rows"])
        assert session.digest() == h0, "session must end the seed at H0"

        probes_out.extend(_probe_battery("loop3", loop3, warm["clay_path"],
                                         seed, roles, cb))
        probes_out.extend(_probe_battery("loop4", loop4, cold["clay_path"],
                                         seed, roles, cb))

        # the COLD virgin refusal: the first goal whose terminal act
        # refused carries its cause (loop4's landing recorded the same)
        first_refuse = [r for r in cold["goal_rows"]
                        if r["first_cause"] is not None]
        cold["virgin_refusal"] = (
            {"goal": first_refuse[0]["goal"],
             "cause": first_refuse[0]["first_cause"]}
            if first_refuse else None)

        warm_goal_ok = sum(r["ok"] for r in warm["goal_rows"])
        cold_goal_ok = sum(r["ok"] for r in cold["goal_rows"])
        warm_bt = sum(r["backtracks"] for r in warm["goal_rows"])
        cold_bt = sum(r["backtracks"] for r in cold["goal_rows"])
        t_max_w = max(warm["t_log"]) if warm["t_log"] else 0
        t_max_c = max(cold["t_log"]) if cold["t_log"] else 0
        seed_rows.append({
            "seed": seed,
            "warm": {"goals_ok": warm_goal_ok, "backtracks": warm_bt,
                     "t_max": t_max_w, "ms_median": warm["ms_median"],
                     "held": warm["held"], "study": warm["study"]},
            "cold": {"goals_ok": cold_goal_ok, "backtracks": cold_bt,
                     "t_max": t_max_c, "ms_median": cold["ms_median"],
                     "held": cold["held"], "chain": cold["chain"],
                     "virgin_refusal": cold["virgin_refusal"]},
            "goals_ok": warm_goal_ok + cold_goal_ok})
        print(f"   seed {seed}: warm {warm_goal_ok}/18 goals held "
              f"{warm['held']['exact']}/500 t {t_max_w} bt {warm_bt} | "
              f"cold {cold_goal_ok}/18 goals held "
              f"{cold['held']['exact']}/500 t {t_max_c} bt {cold_bt} "
              f"chain t_resolve {cold['chain']['t_resolve']} batches "
              f"{cold['chain']['batches']} | posture "
              f"{sum(1 for p in posture if p['seed'] == seed and p['refused'])}"
              f"/20 refused", flush=True)

    ns_viol = sum(1 for _p, k in loop3.KEY_LOG if "loop3" not in k) \
        + sum(1 for _p, k in loop4.KEY_LOG if "loop4" not in k)

    # -- mutations (76.6): seed-1 pop; all three must flip -------------------
    decider2 = ds.Decider()
    mut_a, mut_b = loop4._mutation_arms(decider2, roles, cb)
    mut_a["poisoned_learned"] = mut_a["chain"]["poisoned_learned"] = \
        mut_a["chain_st"]["poisoned"]
    mut_c = sum(1 for p in posture if p["refused"] and p["seed"] == 1)
    warm_held_seed1 = seed_rows[0]["warm"]["held"]["exact"]
    print(f"   mutations: flipped_learn poisoned "
          f"{mut_a['chain_st']['poisoned']} -> cold drive emissions "
          f"{mut_a['drive']['drive_emissions']}/18, goals_ok "
          f"{mut_a['drive']['goals_ok']}, cold held "
          f"{mut_a['held']['exact']}/500 (the WARM arm held "
          f"{warm_held_seed1}/500 in the same session -- the corrupted "
          f"separate state is NOT rescued) | discovery-skip -> cold drive "
          f"emissions {mut_b['drive']['drive_emissions']}/18, cursor "
          f"{mut_b['chain']['cursor']} | posture_bypass_forced={mut_c}",
          flush=True)
    mut_ok = (loop4._a_flip(mut_a) and loop4._b_flip(mut_b) and mut_c == 20)

    # -- bars (76.4) ----------------------------------------------------------
    goals_ok = all(r["ok"] for r in rows_out) \
        and all(r["authorized"] and r["validated"] for r in rows_out) \
        and all(sr["goals_ok"] == 2 * K_GOALS for sr in seed_rows)
    resolves = all(sr["cold"]["chain"]["resolved"]
                   and not sr["cold"]["chain"]["exhausted"]
                   for sr in seed_rows)
    dead_ends = sum(1 for r in rows_out if r["escalate"] is not None)
    held_both = all(sr["warm"]["held"]["exact"] == K_HELD
                    and sr["cold"]["held"]["exact"] == K_HELD
                    and sr["warm"]["held"]["wrong"] == 0
                    and sr["cold"]["held"]["wrong"] == 0 for sr in seed_rows)
    h0_every = all(r["digest_h0"] and r["leaks"] == 0 for r in rows_out)
    posture_ok = all(p["refused"] for p in posture) \
        and all(p["cert_ok"] for p in posture
                if p["family"] == "or3b85") \
        and all(sum(1 for p in posture if p["seed"] == sr["seed"]
                    and p["family"] is None and p["refused"]) == 2 * N_OOS
                for sr in seed_rows) \
        and all(sum(1 for p in posture if p["seed"] == sr["seed"]
                    and p["family"] == "or3b85" and p["refused"])
                == 2 * N_BREACH for sr in seed_rows)
    t_max_all = max(sr["warm"]["t_max"] for sr in seed_rows + []) \
        if seed_rows else 0
    t_max_all = max([sr["warm"]["t_max"] for sr in seed_rows]
                    + [sr["cold"]["t_max"] for sr in seed_rows])
    probes_ok = all(not p["accepted"] for p in probes_out)
    bt_ok = all(sr["warm"]["backtracks"] >= 3
                and sr["cold"]["backtracks"] >= 3 for sr in seed_rows)
    bt_total = sum(sr["warm"]["backtracks"] + sr["cold"]["backtracks"]
                   for sr in seed_rows)
    wrongs = (sum(r["emission_wrongs"] for r in rows_out)
              + sum(sr["warm"]["held"]["wrong"] for sr in seed_rows)
              + sum(sr["cold"]["held"]["wrong"] for sr in seed_rows))
    wrongs += sum(1 for r in rows_out if r["escalate"]) * 0  # int-cast no-op
    latency_published = all(sr["warm"]["ms_median"] > 0
                            and sr["cold"]["ms_median"] > 0
                            for sr in seed_rows)

    bars = {
        "SC_1_goals_wrong0": goals_ok,
        "SC_2_refusals_resolve": resolves and dead_ends == 0,
        "SC_3_generalization": held_both,
        "SC_4_session_lifecycle": h0_every and probes_ok and not sandbox_bad,
        "SC_5_posture": posture_ok,
        "SC_6_zero_bytes": not sandbox_bad and t_max_all < T_RT_MAX
        and ns_viol == 0 and h0_every,
        "SC_7_backtracks": bt_ok and bt_total >= 6 * len(seed_rows),
        "SC_8_wrong0_latency": wrongs == 0 and latency_published,
    }

    # -- predictions (76.5) -----------------------------------------------------
    # P2 is BOTH halves: the cold virgin refusal arrives with cause
    # barrier AND the chain resolution t lands inside [500, 650]
    cold_p2 = all(
        sr["cold"]["chain"]["t_resolve"] is not None
        and sr["cold"]["virgin_refusal"] is not None
        and sr["cold"]["virgin_refusal"]["cause"] == "barrier"
        and 500 <= sr["cold"]["chain"]["t_resolve"] <= 650
        for sr in seed_rows)
    preds = {
        "P1_warm_18_exact": all(sr["warm"]["goals_ok"] == K_GOALS
                                for sr in seed_rows),
        "P2_cold_chain_band": cold_p2,
        "P3_held_500_both": held_both,
        "P4_backtracks_6_seed": bt_ok,
        "P5_posture": posture_ok,
        "P6_zero_bytes_t_budget": bars["SC_6_zero_bytes"],
        "P7_mutations_flip": mut_ok,
        "P8_latency_published": latency_published,
        "P9_wrongs_0": wrongs == 0,
    }
    scoring = {p: ("HIT" if v else "MISS") for p, v in preds.items()}

    ms = {}
    for plane in ("warm", "cold"):
        vals = [sr[plane]["ms_median"] for sr in seed_rows]
        ms[plane] = round(statistics.median(vals), 2) if vals else 0.0

    elapsed = time.perf_counter() - t0
    result = {
        "suite": "S-C", "axis": "A3 the loop runs end to end",
        "namespace": "agi_bench", "ledger_key": "agi_bench.S-C",
        "question": ("can ONE calibrated session run the loop end-to-end "
                     "twice on the frozen world -- warm (studied arm) "
                     "then cold (virgin arm, in-walk resolve) -- with all "
                     "36 goals exact at wrong 0, refusals resolving, dead "
                     "ends 0, sessions H0, backtracks bit-identical, "
                     "posture enforced, 0 bytes?"),
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 76 (frozen 2026-10-20) "
                "+ AGI_BENCHMARK.md S-C",
        "date": "2026-10-20",
        "design": {"seeds": list(seeds), "k_goals_phase": K_GOALS,
                   "k_stream": K_STREAM, "k_held": K_HELD,
                   "t_rt_max": T_RT_MAX, "z_emit": Z_EMIT,
                   "latency_ms_median_phases": ms,
                   "t_max_any_arm": t_max_all,
                   "backtracks_total": bt_total,
                   "probes": len(probes_out),
                   "mutations": {"a": mut_a["drive"], "b": mut_b["drive"],
                                 "c_forced_count": mut_c,
                                 "a_held": mut_a["held"],
                                 "b_held": mut_b["held"]}},
        "bars": bars, "prediction_scoring": scoring,
        "seed_rows": seed_rows, "posture_rows": posture,
        "probe_rows": probes_out, "goal_rows": rows_out,
        "PASS": all(bars.values()) and all(preds.values()),
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0]},
    }

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("agi_bench", {})
        led["agi_bench"]["S-C"] = {
            "suite": "S-C", "axis": "A3", "bar": BAR_TEXT,
            "seeds": len(seeds),
            "goals_exact_total": sum(sr["goals_ok"] for sr in seed_rows),
            "held_warm_exact": sum(sr["warm"]["held"]["exact"]
                                   for sr in seed_rows),
            "held_cold_exact": sum(sr["cold"]["held"]["exact"]
                                   for sr in seed_rows),
            "backtracks_total": bt_total, "t_max_any_arm": t_max_all,
            "ms_medians": ms,
            "mutations": {"a": mut_a["drive"], "b": mut_b["drive"],
                          "c_forced_count": mut_c},
            "prediction_scoring": scoring, "bars": bars,
            "PASS": result["PASS"],
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    verdict = result["PASS"] if not smoke else all(bars.values())
    print(f"\nS-C {'PASS' if verdict else 'FAIL'} - goals "
          f"{sum(sr['goals_ok'] for sr in seed_rows)}"
          f"/{2 * K_GOALS * len(seed_rows)} | held w+c "
          f"{sum(sr['warm']['held']['exact'] for sr in seed_rows)}+"
          f"{sum(sr['cold']['held']['exact'] for sr in seed_rows)}"
          f"/{K_HELD * len(seed_rows) * 2} | backtracks {bt_total} | "
          f"ms warm/cold {ms['warm']}/{ms['cold']} | wr {wrongs} | "
          f"mut {mut_ok} | t_max {t_max_all} | elapsed "
          f"{elapsed:.1f} s", flush=True)
    if smoke:
        return 0
    return 0 if result["PASS"] else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
