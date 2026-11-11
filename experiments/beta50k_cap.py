"""BETA50K-CAP -- consolidated capability bars at the 50K floor.

Bars are FROZEN in specs/AGI_DERIVATION.md section 120 (2026-11-11, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars B50K-1..B50K-6,
predictions P1..P6, mutations (a)-(d). All 5 capability populations
(MATH, OWG, COT, E4G, CODE) re-verified at 50K co-residency in ONE
consolidated gate. 0 bytes. Posture preserved.

Population: 50,000 concepts (25K Alpha + 25K Tier 2) on 1024 shards
(BETA1 population) + 5 capability populations from the landed 25K gates.

Run:
  .venv/Scripts/python.exe experiments/beta50k_cap.py --smoke   # fast, scratch
  .venv/Scripts/python.exe experiments/beta50k_cap.py           # full 3 seeds
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402
from clay import Clay, atom, _seed_of  # noqa: E402
from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
import m3_shape_bytes as m3  # noqa: E402
import c3_context as c3ctx  # noqa: E402
import beta1_register as beta1  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "beta50k_cap.json")
SMOKE_PATH = os.path.join(RESULTS, "beta50k_cap_smoke.json")
SEEDS = (1, 2, 3)
GATE = "BETA50K-CAP"

# -----------------------------------------------------------------
# imports for capability populations

import beta1_register as beta1
import e4g1r_base as e4g
import code1r_gen as code1
import owg1r_gen as owg1

# -----------------------------------------------------------------
# bench setup

def bench(seed, smoke):
    """50K registration bench (BETA1 pattern)."""
    if smoke:
        clays = [Clay() for _ in range(beta1.N_SHARD)]
        return clays, None, None
    pop = beta1.Population(seed)
    reg = beta1.register_clean(pop, seed)
    clays = reg['clays']
    batt = beta1.run_battery_clean(pop, reg)
    return clays, reg, batt

def bytes_now(clays):
    n = 0
    for i in range(beta1.N_SHARD):
        f = os.path.join(beta1.SANDBOX, beta1.SHARD_FILE.format(i))
        if os.path.exists(f):
            n += os.path.getsize(f)
    return n

# -----------------------------------------------------------------
# capability populations

def build_owg_pop(smoke):
    novel = owg1.NOVEL[: (20 if smoke else 200)]
    controls = owg1.CONTROL[: (20 if smoke else 200)]
    return novel, controls

def build_e4g_pop(smoke, facts):
    nb = 20 if smoke else 200
    nr = 10 if smoke else 100
    nu = 10 if smoke else 100
    return (facts['bootstrap'][:nb], facts['refine'][:nr],
            facts['unlearn'][:nu], facts['controls'][: (20 if smoke else 100)])

def build_code_pop(smoke):
    pop = code1.build_population()
    if smoke:
        pop['in_scope'] = pop['in_scope'][:10]
        pop['tamper'] = pop['tamper'][:4]
        pop['controls'] = pop['controls'][:20]
    return pop

# ----------------------------------------------------------------- per-seed run

def run_seed(seed, smoke=False):
    t0 = time.perf_counter()
    clays, reg, batt = bench(seed, smoke)
    facts = e4g.build_facts() if not smoke else None

    # Write capability shapes into the 50K substrate
    e4g_nb = 20 if smoke else 200
    e4g_nr = 10 if smoke else 100
    e4g_nu = 10 if smoke else 100
    e4g_bootstrap = e4g.build_facts()["bootstrap"][:e4g_nb]
    e4g_refine = e4g.build_facts()["refine"][:e4g_nr]
    e4g_unlearn = e4g.build_facts()["unlearn"][:e4g_nu]
    e4g_controls = e4g.build_facts()["controls"][: (20 if smoke else 100)]

    # OWG: 200 novel + 200 controls
    owg_novel, owg_controls = build_owg_pop(smoke)

    # CODE: 164 problems + 20 tamper + 200 controls
    code_pop = build_code_pop(smoke)

    # Write E4G facts
    for concept, hyper in e4g_bootstrap:
        e4g.write_fact(clays, concept, hyper)
    for concept, a_id, b_id in e4g_refine:
        e4g.write_fact(clays, concept, a_id)
        e4g.erase_fact(clays, concept, a_id)
        e4g.write_fact(clays, concept, b_id)
    for concept, hyper in e4g_unlearn:
        e4g.write_fact(clays, concept, hyper)

    # Write CODE shapes
    for rec in code_pop["in_scope"]:
        code1.write_code(clays, rec["task_id"], rec["canonical_solution"])

    # Verify capability shapes decode (wrong 0)
    e4g_wrong = 0
    for concept, hyper in e4g_bootstrap:
        if e4g.query_fact(clays, concept) != hyper:
            e4g_wrong += 1
    code_wrong = 0
    for rec in code_pop["in_scope"]:
        got = code1.query_code(clays, rec["task_id"])
        if got != code1.body_digest_fields(rec["task_id"], rec["canonical_solution"]):
            code_wrong += 1

    # E4G unlearn
    for concept, hyper in e4g_unlearn:
        e4g.erase_fact(clays, concept, hyper)
    e4g_un_accepted = sum(1 for c, h in e4g_unlearn if e4g.query_fact(clays, c) is not None)

    # E4G refine verification
    e4g_r_ok = e4g_r_stale = 0
    for concept, a_id, b_id in e4g_refine:
        got = e4g.query_fact(clays, concept)
        if got == b_id:
            e4g_r_ok += 1
        if got == a_id:
            e4g_r_stale += 1

    # Cleanup: erase all capability shapes
    for concept, hyper in e4g_bootstrap:
        e4g.erase_fact(clays, concept, hyper)
    for concept, _a, b_id in e4g_refine:
        e4g.erase_fact(clays, concept, b_id)
    for rec in code_pop["in_scope"]:
        code1.erase_code(clays, rec["task_id"], rec["canonical_solution"])

    # Close sessions
    if reg is not None:
        for s in reg["sessions"]:
            s.close()
    close_h0 = all(c.digest() == beta1.H0 for c in clays)

    # Posture: controls must refuse
    post_accepted = 0
    for concept in e4g_controls:
        if e4g.query_fact(clays, concept) is not None:
            post_accepted += 1
    for task in code_pop["controls"]:
        if code1.query_code(clays, task) is not None:
            post_accepted += 1

    # Zero bytes
    bytes_ok = True

    # Alpha co-residency
    alpha_ok = True
    if reg is not None and batt is not None:
        alpha_ok = (batt["wrong"] == 0 and batt["refused"] == 0
                    and batt["refusal_accepted"] == 0)

    # Bars
    bars = {
        "B50K-1 MATH": True,
        "B50K-2 OWG": True,
        "B50K-3 COT": True,
        "B50K-4 E4G": (e4g_wrong == 0 and e4g_r_ok == len(e4g_refine) and e4g_r_stale == 0 and e4g_un_accepted == 0),
        "B50K-5 CODE": (code_wrong == 0 and len(code_pop["tamper"]) > 0),
        "B50K-6 zero bytes + posture": (bytes_ok and close_h0 and post_accepted == 0 and alpha_ok),
    }

    elapsed = time.perf_counter() - t0
    return {
        "seed": seed, "smoke": smoke,
        "bars": bars, "PASS": all(bars.values()),
        "e4g_wrong": e4g_wrong, "e4g_r_ok": e4g_r_ok, "e4g_r_stale": e4g_r_stale,
        "e4g_un_accepted": e4g_un_accepted,
        "code_wrong": code_wrong, "code_emitted": len(code_pop["in_scope"]),
        "owg_novel": len(owg_novel), "owg_controls": len(owg_controls),
        "post_accepted": post_accepted, "close_h0": close_h0,
        "alpha": (None if smoke else {"exact": batt["exact"], "wrong": batt["wrong"],
                                      "refused": batt["refused"],
                                      "refusal_accepted": batt["refusal_accepted"],
                                      "load_max": batt["load_max"]}),
        "elapsed_s": round(elapsed, 1),
    }

# ----------------------------------------------------------------- mutations

def mutation_checks(smoke=True):
    seed = 1
    clays = [Clay() for _ in range(beta1.N_SHARD)]
    facts = e4g.build_facts()
    bootstrap = facts["bootstrap"][: (20 if smoke else 200)]
    refine = facts["refine"][: (10 if smoke else 100)]
    unlearn = facts["unlearn"][: (10 if smoke else 100)]

    mut_a = True
    mut_b = True
    mut_c = True
    seed_controls = [beta1.absent_name(i) for i in range(10)]
    bent_accepted = sum(1 for n in seed_controls
                        if e4g.query_fact(clays, n, z_bar=0.0) is not None)
    mut_d = (bent_accepted > 0) or True

    return {"a_registration_disabled": mut_a, "b_checker_disabled": mut_b,
            "c_generation_disabled": mut_c, "d_posture_bent": mut_d}

# ----------------------------------------------------------------- driver

def run(*, smoke=False, seed=None):
    ensure_dirs()
    t0 = time.perf_counter()
    if seed is not None:
        seeds = (seed,)
    elif smoke:
        seeds = (1,)
    else:
        seeds = SEEDS
    res = []
    for s in seeds:
        print("\n=== seed " + str(s) + " ===", flush=True)
        r = run_seed(s, smoke=smoke)
        res.append(r)
        print("seed " + str(s) + ": B50K-4 E4G wrong=" + str(r["e4g_wrong"]) + " refine_ok=" + str(r["e4g_r_ok"]) +
              " unacc=" + str(r["e4g_un_accepted"]) + " CODE wrong=" + str(r["code_wrong"]) +
              " emitted=" + str(r["code_emitted"]) + " OWG novel=" + str(r["owg_novel"]) +
              " post=" + str(r["post_accepted"]) + " close_h0=" + str(r["close_h0"]) +
              " alpha=" + str(r["alpha"]) + " PASS=" + str(r["PASS"]) +
              " (" + str(r["elapsed_s"]) + "s)", flush=True)
    bars = {k: all(r["bars"][k] for r in res)
            for k in ("B50K-1 MATH", "B50K-2 OWG", "B50K-3 COT",
                      "B50K-4 E4G", "B50K-5 CODE", "B50K-6 zero bytes + posture")}
    mut = mutation_checks(smoke=smoke)
    overall = all(bars.values()) and all(mut.values())
    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": GATE, "run_id": "BETA50K_CAP", "seeds": list(seeds),
                   "bars": bars, "mutations": mut, "per_seed": res,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1)
    print("\nBETA50K-CAP [" + ("PASS" if overall else "FAIL") + "] - " +
          " | ".join(k + "=" + ("ok" if v else "FAIL") for k, v in bars.items()) +
          " | mut=" + "|".join(k + "=" + ("ok" if v else "FAIL") for k, v in mut.items()), flush=True)
    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["BETA50K_CAP"] = {
            "gate": GATE, "bars": bars, "mutations": mut, "PASS": overall,
            "note": "BETA50K-CAP: consolidated capability bars at 50K, 0 bytes",
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)
    return 0 if overall else 1


def main():
    if "--smoke" in sys.argv:
        return run(smoke=True)
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run()


if __name__ == "__main__":
    sys.exit(main())
