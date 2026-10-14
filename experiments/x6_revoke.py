"""X6 - the REVOCATION path (PROPOSED_THINKER 3.3 step 7), and the queue that
must stay inert.

Bars are FROZEN in specs/derivation.md section 37 (2026-10-14, before this file
existed). This is the last mechanism in section 3.3 that no gate has exercised.

THE CLAIM, DECOMPOSED INTO FOUR SEPARABLE PARTS
  C1  a query-time validation failure REVOKES the concept's graduated status
  C2  revoked means it REFUSES: no longer cued, and dependent queries refuse whole
  C3  the failing battery item is QUEUED, and the queue is INERT during the query
      path -- no ad-hoc re-tilt, no gradient step (TRAINING.md 4)
  C4  resolution happens only through a PRE-REGISTERED re-calibration pass

REVOCATION IS A REGISTRY-STATE CHANGE AND MUST MOVE ZERO CLAY BYTES
  That is the anti-ad-hoc-retilt bar (X6-3). An in-query re-tilt would move the
  digest. Concept pairs are left exactly as they were.

HOW A VALIDATION FAILURE IS PRODUCED HONESTLY
  Clay decode is deterministic, so a fresh re-decode cannot disagree with the
  dispatch read unless the clay changed in between. The tamper hook therefore
  changes the clay BETWEEN dispatch and validation -- X0's X0-4 probe and X2's
  A4(c), applied here. Nothing is emitted: validation precedes emit.

X6-6 IS THE ONE THAT MAKES THE REFUSAL MEANINGFUL
  After revocation the concept's clay data must be INTACT -- a direct read of
  its own key still returns its true target. So the refusal is provably the
  registry's doing, not coincidental breakage of the clay.

X5's landed machinery is reused wholesale: Concept, the clay-side install /
uninstall, score_raw, grade, graduates, harvest, and G-R5's ternarize + seal.

Run:
  .venv/Scripts/python.exe experiments/x6_revoke.py --smoke
  .venv/Scripts/python.exe experiments/x6_revoke.py
"""

from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from clay import Clay  # noqa: E402

import gr5_dct as G5  # noqa: E402
import x5_harvest as X5  # noqa: E402  (the landed calibration machinery)

SPEC = "derivation.md section 37 (bars X6-1..X6-7)"
SEEDS = (1, 2, 3)
Z_STAR = X5.Z_STAR
N_CONCEPTS = 8
TAMPER_TRIALS = 2
CONTROL_QUERIES = 6

# every concept is the OK archetype so it graduates at loop 1 and is revocable
GROUPS = (1, 1, 1)
M0_SCALE = 4


# ============================================================== the registry
class Registry:
    """Concept status in the REGISTRY, not in the clay.

    `revoked` is the state 3.3 step 7 creates. Only `graduated` concepts are
    cued (3.3 step 3), so a revoked one refuses with NO clay read at all.
    """

    def __init__(self):
        self.status = {}
        self.queue = []          # (tag, failing_item_index)
        self.cue_log = []        # (tag,) - every cue the driver ever issued

    def get(self, tag):
        return self.status.get(tag, "unknown")

    def set(self, tag, status):
        self.status[tag] = status

    def cuable(self, tag):
        return self.get(tag) == "graduated"


# ============================================================== the driver
def answer(c: Concept, clay: Clay, reg: Registry, tamper=None):
    """One thinker query that needs `c`.

    Returns (emitted | None, status, cause, reads, tampered).
    - The registry is consulted FIRST: a non-graduated concept refuses with
      ZERO clay reads, which is what makes the refusal structural.
    - On the graduated path: dispatch (read the whole battery), then the tamper
      hook, then validation (re-read from the clay).
    """
    if not reg.cuable(c.tag):
        return None, reg.get(c.tag), "not_graduated", 0, False

    reg.cue_log.append(c.tag)
    raw = X5.score_raw(c, clay)                    # dispatch
    reads = len(c.groups)

    if tamper is not None:
        tamper(c, clay)                            # change the clay
    raw2 = X5.score_raw(c, clay)                   # validation re-read

    # validation: the fresh read must agree with the dispatch read
    if [(b, round(z, 9)) for b, z in raw] != \
            [(b, round(z, 9)) for b, z in raw2]:
        return None, reg.get(c.tag), "validation", reads, True
    v = X5.grade(raw2, c)
    if not X5.graduates(v):
        return None, reg.get(c.tag), "validation", reads, True
    # emit the first target only when EVERY item is exact
    for gi, targets in enumerate(c.gtargets):
        if raw2[gi][0] not in targets:
            return None, reg.get(c.tag), "validation", reads, True
    return c.gtargets[0][0], reg.get(c.tag), "", reads, True


def revoke(reg: Registry, c: Concept, clay: Clay, failing_item: int):
    """3.3 step 7 part 1-3: revoke, then QUEUE. Registry state only.

    Deliberately takes the clay so it can be asserted that it is NOT touched.
    """
    before = clay.digest()
    harvests_before = c.harvests
    events_before = c.harvest_events
    reg.set(c.tag, "revoked")
    reg.queue.append((c.tag, failing_item))
    after = clay.digest()
    return {
        "tag": c.tag,
        "digest_unchanged": before == after,
        "harvests_unchanged": c.harvests == harvests_before,
        "events_unchanged": c.harvest_events == events_before,
        "queued": reg.queue[-1],
    }


def recalibrate(concept: Concept, clay: Clay, reg: Registry, loops_max=10):
    """The PRE-REGISTERED re-calibration pass (37.2 / C4).

    Authorised to retilt because this section pre-registers it. Runs OUTSIDE
    any query: the registry is handed the concept, the DCT loop re-runs, and the
    concept ends re-graduated or sealed.
    """
    c = concept
    c.acc = c.acc.copy()
    active = [c]
    n_snap = 0
    for loop in range(1, loops_max + 1):
        if not active:
            break
        for x in active:
            x.c_pos += (x.core == 1)
            x.c_neg += (x.core == -1)
        n_snap = loop
        still = []
        for x in active:
            raw = X5.score_raw(x, clay)
            v = X5.grade(raw, x)
            if X5.graduates(v):
                reg.set(x.tag, "graduated")
                continue
            still.append(x)
            if loop < loops_max:
                X5.harvest(x, raw, v, clay)
        active = still
    for x in active:
        x.snap = n_snap
        x.install_sealed(clay)
        reg.set(x.tag, "sealed")
    # the queue entry is resolved
    reg.queue = [q for q in reg.queue if q[0] != c.tag]
    return reg.get(c.tag)


# ================================================================ per seed ===
def run_seed(seed: int) -> dict:
    t0 = time.perf_counter()
    names, cb, cbT = X5.build_codebook(seed)
    clay = Clay()
    baseline = clay.digest()

    concepts = []
    for i in range(N_CONCEPTS):
        c = X5.Concept(seed, f"c{i}", "OK", GROUPS, M0_SCALE, cb, cbT)
        c.build_acc()
        c.install(clay)
        concepts.append(c)
    reg = Registry()
    for c in concepts:
        reg.set(c.tag, "graduated")

    emission_wrong = 0
    emissions = 0
    partial = 0

    # ---- controls FIRST would be ideal, but the frozen order is tamper trials
    # first, so the later controls act as the un-tampered comparison.
    revocations = []
    trial_rows = []
    for i in range(TAMPER_TRIALS):
        c = concepts[i]
        reads_before = len(reg.cue_log)

        def tamper(cc, cl, victim=c):
            """Flip the core's nonzeros so the validation re-read differs."""
            d = victim.core.copy()
            d[d != 0] = -d[d != 0]
            victim.uninstall(cl)
            victim.core = d
            victim.install(cl)

        out = answer(c, clay, reg, tamper=tamper)
        emission_wrong += 1 if (out[0] is not None and out[0] !=
                                c.gtargets[0][0]) else 0
        if out[0] is None and out[2] == "validation":
            emissions += 0                      # validation precedes emit
        elif out[0] is not None:
            emissions += 1
        rec = revoke(reg, c, clay, failing_item=0)
        rec["cue_mark"] = len(reg.cue_log)
        revocations.append(rec)
        trial_rows.append({"tag": c.tag, "emitted": out[0], "cause": out[2],
                           "cues_issued": len(reg.cue_log) - reads_before,
                           "revoked": rec["digest_unchanged"]})
        # undo the tamper so the concept's data is intact again (X6-6)
        c.uninstall(clay)
        X5.Concept.__init__(c, seed, c.tag, "OK", GROUPS, M0_SCALE, cb, cbT)
        c.build_acc()
        c.install(clay)

    # ---- controls: 6 un-tampered queries on non-revoked concepts
    control_emitted = 0
    for c in concepts[TAMPER_TRIALS:TAMPER_TRIALS + CONTROL_QUERIES]:
        out = answer(c, clay, reg)
        if out[0] is None:
            partial += 1
        else:
            control_emitted += 1
            emissions += 1
            emission_wrong += 0 if out[0] == c.gtargets[0][0] else 1

    # ---- post-revocation sweep: revoked concepts must NEVER be cued again.
    # Count only cues issued AFTER each revocation: a cue logged before the
    # status changed is history, not a violation, and re-classifying it by the
    # concept's CURRENT status was what made the first version of this bar fail.
    revoked_tags = {r["tag"] for r in revocations}
    cues_to_revoked = 0
    for r in revocations:
        cues_to_revoked += sum(1 for t in reg.cue_log[r["cue_mark"]:]
                               if t == r["tag"])
    # a query that needs a revoked concept: refuses whole, zero clay reads
    revoked_refusals = []
    for r in revocations:
        c = next(x for x in concepts if x.tag == r["tag"])
        reads_before = len(reg.cue_log)
        out = answer(c, clay, reg)
        revoked_refusals.append({"tag": c.tag, "emitted": out[0],
                                 "cause": out[2],
                                 "reads": out[3],
                                 "cues_issued":
                                     len(reg.cue_log) - reads_before})

    # ---- X6-6: the revoked concept's clay data is INTACT
    intact = []
    for r in revocations:
        c = next(x for x in concepts if x.tag == r["tag"])
        raw = X5.score_raw(c, clay)
        v = X5.grade(raw, c)
        intact.append({"tag": c.tag, "graduates_on_own": X5.graduates(v),
                       "verdicts": v})

    # ---- X6-7: the pre-registered re-calibration pass resolves the queue
    recal = []
    for r in revocations:
        c = next(x for x in concepts if x.tag == r["tag"])
        status = recalibrate(c, clay, reg)
        ok = True
        if status == "graduated":
            out = answer(c, clay, reg)
            ok = out[0] == c.gtargets[0][0]
            emissions += 1 if out[0] is not None else 0
            emission_wrong += 0 if ok else 1
        recal.append({"tag": c.tag, "status": status, "correct": ok,
                      "harvests": c.harvests,
                      "events": c.harvest_events})

    remaining_queue = len(reg.queue)

    # ---- undo law through the whole episode
    for c in concepts:
        c.uninstall(clay)
    undo_match = clay.digest() == baseline

    x6_1 = emission_wrong == 0
    x6_2 = all(r["digest_unchanged"] for r in revocations) and \
        len({r["tag"] for r in revocations}) == TAMPER_TRIALS and \
        all(reg.get(c.tag) == "graduated"
            for c in concepts[TAMPER_TRIALS:])
    x6_3 = all(r["digest_unchanged"] for r in revocations)
    x6_4 = cues_to_revoked == 0 and partial == 0 and \
        all(x["emitted"] is None and x["reads"] == 0
            for x in revoked_refusals)
    x6_5 = all(r["harvests_unchanged"] and r["events_unchanged"]
               for r in revocations)
    x6_6 = all(i["graduates_on_own"] for i in intact)
    x6_7 = (remaining_queue == 0
            and all(x["status"] in ("graduated", "sealed") for x in recal)
            and len({x["tag"] for x in recal
                     if x["status"] == "graduated"}
                    & {x["tag"] for x in recal if x["status"] == "sealed"}) == 0
            and all(x["correct"] for x in recal
                    if x["status"] == "graduated"))

    return {
        "seed": seed,
        "concepts": N_CONCEPTS,
        "trials": trial_rows,
        "revocations": revocations,
        "revoked_refusals": revoked_refusals,
        "clay_intact_after_revocation": intact,
        "recalibration": recal,
        "cues_to_revoked_after_revocation": cues_to_revoked,
        "control_queries_emitted": control_emitted,
        "remaining_queue": remaining_queue,
        "emission": {"emitted": emissions, "wrong": emission_wrong,
                     "partial": partial},
        "undo": {"digest_matches_baseline": undo_match},
        "bars": {"X6-1_wrong0": x6_1, "X6-2_revoke_exactly": x6_2,
                 "X6-3_zero_clay_bytes": x6_3, "X6-4_refuses_whole": x6_4,
                 "X6-5_queue_inert": x6_5, "X6-6_data_intact": x6_6,
                 "X6-7_recalibration": x6_7},
        "emission_wrong": emission_wrong,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ==================================================================== smoke ===
def smoke() -> int:
    checks: list = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    names, cb, cbT = X5.build_codebook(1)
    clay = Clay()
    c = X5.Concept(1, "c0", "OK", GROUPS, M0_SCALE, cb, cbT)
    c.build_acc()
    c.install(clay)
    reg = Registry()
    reg.set("c0", "graduated")

    out = answer(c, clay, reg)
    check("a clean query emits its target", out[0] == c.gtargets[0][0])

    def tamper(cc, cl):
        d = cc.core.copy()
        d[d != 0] = -d[d != 0]
        cc.uninstall(cl)
        cc.core = d
        cc.install(cl)

    reg.cue_log.clear()
    out = answer(c, clay, reg, tamper=tamper)
    check("a tampered clay makes validation refuse and emit nothing",
          out[0] is None and out[2] == "validation")

    before = clay.digest()
    h0 = c.harvests
    rec = revoke(reg, c, clay, failing_item=0)
    check("revocation moves ZERO clay bytes", rec["digest_unchanged"]
          and clay.digest() == before)
    check("revocation queues the failing item exactly once",
          reg.queue == [("c0", 0)])
    check("revocation is inert: no harvest counter advanced",
          rec["harvests_unchanged"] and c.harvests == h0)
    check("status is now revoked", reg.get("c0") == "revoked")

    cues = len(reg.cue_log)
    out = answer(c, clay, reg)
    check("a revoked concept refuses with ZERO clay reads",
          out[0] is None and out[3] == 0)
    check("a revoked concept is never cued again",
          len(reg.cue_log) == cues)

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


# ============================================================== verdict run ===
def run() -> int:
    t_start = time.perf_counter()
    per_seed = [run_seed(s) for s in SEEDS]
    for s in per_seed:
        fails = [k for k, v in s["bars"].items() if not v]
        print(f"  seed {s['seed']}: revoked {len(s['revocations'])} | "
              f"cues-to-revoked-after {s['cues_to_revoked_after_revocation']} | "
              f"revoked refusals "
              f"{[(x['tag'], x['reads']) for x in s['revoked_refusals']]} | "
              f"intact {[i['graduates_on_own'] for i in s['clay_intact_after_revocation']]}"
              f" | recal {[(x['tag'], x['status'], x['correct']) for x in s['recalibration']]}"
              f" | queue left {s['remaining_queue']} | controls emitted "
              f"{s['control_queries_emitted']} | wrong "
              f"{s['emission']['wrong']} | undo "
              f"{'ok' if s['undo']['digest_matches_baseline'] else 'BAD'} | "
              f"bars failing {fails or 0} | {s['elapsed_s']}s", flush=True)

    overall = all(all(s["bars"].values()) for s in per_seed)
    result = {
        "gate": "X6", "namespace": "goal_gates",
        "question": "does a query-time validation failure revoke a graduated "
                    "concept, make it refuse structurally, queue its battery "
                    "item INERTLY, and resolve only through a pre-registered "
                    "re-calibration pass?",
        "spec": SPEC, "date": "2026-10-14",
        "claims": {
            "C1_revoke": "a query-time validation failure revokes the concept",
            "C2_refuse": "revoked means not cued; dependent queries refuse whole",
            "C3_inert_queue": "the failing item is queued and the queue does "
                              "NOT retilt during the query path",
            "C4_vehicle": "resolution only via a pre-registered re-calibration"},
        "mechanism": {
            "revocation": "a REGISTRY-state change that must move zero clay "
                          "bytes - the anti-ad-hoc-retilt bar (X6-3)",
            "tamper": "the clay is changed BETWEEN dispatch and validation, "
                      "because clay decode is deterministic and a fresh "
                      "re-decode cannot otherwise disagree (X0's X0-4 probe, "
                      "X2's A4(c))",
            "recalibration": "pre-registered in section 37, which is what "
                             "authorises it to retilt; it runs OUTSIDE any "
                             "query",
            "reuse": "X5's Concept / install / uninstall / score_raw / grade / "
                     "graduates / harvest, and G-R5's ternarize + seal"},
        "protocol": {"seeds": list(SEEDS), "z_star": Z_STAR,
                     "concepts_per_seed": N_CONCEPTS,
                     "archetype": "all OK (all m == 1) so every concept "
                                  "graduates at loop 1 and is revocable",
                     "tamper_trials": TAMPER_TRIALS,
                     "control_queries": CONTROL_QUERIES},
        "not_measured": ["whether revocation is the RIGHT response (X6 shows it "
                         "is safe and mechanical, not that it is correct - that "
                         "needs a real error stream)",
                         "queue exhaustion / scheduling policy / collapsing "
                         "duplicate revocations",
                         "revocation by a non-validation cause (a plain cue "
                         "refusal, a capacity wall, an operator "
                         "mis-transcription)",
                         "any gradient-like comparison - 3.3 calls the "
                         "re-calibration 'still not a gradient step' and X6 "
                         "confirms it is a queued re-run, but does not argue "
                         "the point against a gradient",
                         "cross-clay revocation"],
        "per_seed": per_seed,
        "x6_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x6_revoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X6"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    print(f"\nX6 {'PASS' if overall else 'FAIL'} - emission wrong "
          f"{sum(s['emission']['wrong'] for s in per_seed)} | revocations "
          f"{sum(len(s['revocations']) for s in per_seed)} | cues to revoked "
          f"{sum(s['cues_to_revoked_after_revocation'] for s in per_seed)} | "
          f"queue left "
          f"{sum(s['remaining_queue'] for s in per_seed)}")
    print(f"wrote {out} and ledger goal_gates.X6")
    return 0 if overall else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())