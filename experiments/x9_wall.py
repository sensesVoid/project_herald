"""X9 - HARVEST UNDER THE CAPACITY WALL.

Bars are FROZEN in specs/derivation.md section 42 (2026-10-15, before this file
existed). This is X5 section 36.6's first named open item: X5 calibrated its
concepts against a LIGHT clay, so nothing measured says whether a harvest helps
or hurts once background crosstalk eats the z margin.

WHAT IS IMPORTED, NOT REINVENTED (42.1)
  X5's calibration loop runs UNCHANGED: the same archetypes, z* = 5.0, loop
  cap 50, G-R5's `ternarize` / difference-form harvest / strict-majority seal
  (via `gr5_dct`, imported by `x5_harvest`), the core living IN the clay as
  `filler = role (x) core`, installed-core tracking. The Concept class, the
  scoring, the grading and the harvest itself are all `x5_harvest`'s code,
  called directly.

WHAT IS NEW (42.1, and only this)
  1. a BACKGROUND LOAD resident in the clay for the whole calibration -
     T3-style shapes of 8 pairs each at the frozen ladder
     {0, 38, 56, 75} shapes = {0, 304, 448, 600} pairs (0/51/75/100% of T3's
     measured cap, anchored as a REFERENCE point, not a claim);
  2. a paired NO-HARVEST CONTROL arm at every (seed, load): identical seeds,
     identical background, identical population - a concept failing at loop 1
     seals immediately, so "helps or hurts once loaded" is a comparison;
  3. X9-8: a FULL-MANIFEST background decode before calibration starts, so
     the harvest numbers are interpretable against the background's health.

ORDERING DISCLOSURE (read before comparing to X5)
  X5's landed runner cues its driver AFTER uninstalling every concept
  (`x5_harvest.py`, undo block precedes the driver block), so X5's emission
  path reads erased rows: below-bar reads cannot be wrong, and `drive()` then
  returns the first target unconditionally. X9 drives BEFORE the erase - while
  the calibrated core is still in the clay - so X9-1 and X9-6 measure actual
  read-back under load. X5's record is untouched; this ordering is X9's own
  and is published in the artifact.

HOW THE TWO ARMS DIFFER
  Only in the calibration loop. HARVEST arm: X5's loop verbatim (grade ->
  graduate or harvest -> seal at the cap). CONTROL arm: one pass; fail at
  loop 1 seals immediately; `harvest()` is never called (harvests == 0 by
  construction, asserted in smoke).

Run:
  .venv/Scripts/python.exe experiments/x9_wall.py --smoke
  .venv/Scripts/python.exe experiments/x9_wall.py
"""

from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from clay import Clay  # noqa: E402

import x5_harvest as X5  # noqa: E402  (Concept, loop mechanics, scoring - imported)

SPEC = "derivation.md section 42 (bars X9-1..X9-8)"
DATE = "2026-10-15"

# -- frozen load ladder (42.2): T3-style shapes of 8 pairs -------------------
PAIRS_PER_SHAPE = 8
LOAD_SHAPES = (0, 38, 56, 75)               # = pairs {0, 304, 448, 600}
LOAD_PAIRS = tuple(s * PAIRS_PER_SHAPE for s in LOAD_SHAPES)
EVAL_LOAD_SHAPES = 38                       # X9-5's pre-registered 304-pair point
SEEDS = (1, 2, 3)
Z_STAR = X5.Z_STAR                          # 5.0 - X5's verdict z, unchanged
N_CODEBOOK = X5.N_CODEBOOK                  # 256 - X5's frozen codebook

BG_ROLES = tuple(f"x9:bgrole:{i}" for i in range(PAIRS_PER_SHAPE))
A = X5.A
roles = X5.roles


# ============================================================ background =====
def bg_key_name(seed: int, j: int) -> str:
    return f"x9:bg:{seed}:{j}"


def bg_targets(seed: int, j: int) -> list:
    """Deterministic codebook row indices for shape j's 8 pairs (42.2)."""
    return [(seed * 7919 + j * 13 + i * 31) % N_CODEBOOK
            for i in range(PAIRS_PER_SHAPE)]


def write_background(clay: Clay, seed: int, n_shapes: int) -> None:
    """T3-style background shapes: 8 pairs each, fillers = codebook rows."""
    for j in range(n_shapes):
        idxs = bg_targets(seed, j)
        fillers = torch.from_numpy(
            np.stack([cb_of(seed)[i] for i in idxs]).astype(np.float32))
        clay.write(A(bg_key_name(seed, j)), roles(*BG_ROLES), fillers)


_CB_CACHE: dict = {}


def cb_of(seed: int):
    if seed not in _CB_CACHE:
        _CB_CACHE[seed] = X5.build_codebook(seed)
    return _CB_CACHE[seed][1]          # cb (N_CODEBOOK, D) int8


def cbT_of(seed: int):
    if seed not in _CB_CACHE:
        _CB_CACHE[seed] = X5.build_codebook(seed)
    return _CB_CACHE[seed][2]


def probe_background(clay: Clay, seed: int, n_shapes: int) -> dict:
    """X9-8: FULL-MANIFEST decode of every background shape (never sampled).

    Classification is grade()'s own rule: z < Z_STAR -> refused;
    argmax != expected -> wrong (this bar demands wrong == 0).
    """
    exact = refused = wrong = 0
    min_z = float("inf")
    for j in range(n_shapes):
        idxs = bg_targets(seed, j)
        rows = clay.decode(A(bg_key_name(seed, j)), roles(*BG_ROLES),
                           cbT_of(seed), z_thr=-1e9, transposed=True)
        assert len(rows) == PAIRS_PER_SHAPE
        for i, (best, _score, z) in enumerate(rows):
            z = float(z)
            min_z = min(min_z, z)
            if z < Z_STAR:
                refused += 1
            elif int(best) == idxs[i]:
                exact += 1
            else:
                wrong += 1
    return {"shapes": n_shapes, "decodes": n_shapes * PAIRS_PER_SHAPE,
            "exact": exact, "refused": refused, "wrong": wrong,
            "min_z": round(min_z, 3) if n_shapes else None}


# ============================================================ calibration ====
def calibrate_harvest(clay: Clay, concepts) -> dict:
    """X5's loop VERBATIM (x5_harvest.run_seed, lines 364-389), arm-tagged.

    Only the variable names changed; the harvest itself is X5.harvest.
    """
    calib = {"exact": 0, "refused": 0, "wrong": 0}
    n_snap = 0
    active = list(concepts)
    for loop in range(1, X5.MAX_LOOPS + 1):
        if not active:
            break
        for c in active:                       # SEAL trajectory snapshot
            c.c_pos += (c.core == 1)
            c.c_neg += (c.core == -1)
        n_snap = loop
        still = []
        for c in active:
            raw = X5.score_raw(c, clay)
            v = X5.grade(raw, c)
            calib["exact"] += sum(1 for x in v if x == "exact")
            calib["refused"] += sum(1 for x in v if x == "refused")
            calib["wrong"] += sum(1 for x in v if x == "wrong")
            c.history.append({"loop": loop, "dct": round(X5.dct_of(v), 3),
                              "gc": round(X5.gc_of(v), 3),
                              "harvests": c.harvests})
            if X5.graduates(v):
                c.status = "graduated"
                c.loops = loop
                continue
            if c.first_fail_loop is None:
                c.first_fail_loop = loop
            still.append(c)
            if loop < X5.MAX_LOOPS:             # the cap is a cap
                X5.harvest(c, raw, v, clay)
        active = still

    for c in active:                            # SEAL the cap-losers
        c.snap = n_snap
        c.install_sealed(clay)
        c.status = "sealed"
        c.sealed_masked_fraction = round(float((c.core == 0).mean()), 4)
    return calib


def calibrate_control(clay: Clay, concepts) -> dict:
    """The NO-HARVEST control arm (42.3): one pass, fail -> seal immediately.

    `X5.harvest` is never called, so a failing concept gets ZERO harvests and
    the paired comparison isolates the harvest's contribution under load.
    """
    calib = {"exact": 0, "refused": 0, "wrong": 0}
    for c in concepts:
        c.c_pos += (c.core == 1)
        c.c_neg += (c.core == -1)
        c.snap = 1
        raw = X5.score_raw(c, clay)
        v = X5.grade(raw, c)
        calib["exact"] += sum(1 for x in v if x == "exact")
        calib["refused"] += sum(1 for x in v if x == "refused")
        calib["wrong"] += sum(1 for x in v if x == "wrong")
        c.history.append({"loop": 1, "dct": round(X5.dct_of(v), 3),
                          "gc": round(X5.gc_of(v), 3), "harvests": c.harvests})
        if X5.graduates(v):
            c.status = "graduated"
            c.loops = 1
        else:
            c.first_fail_loop = 1
            c.install_sealed(clay)
            c.status = "sealed"
            c.sealed_masked_fraction = round(float((c.core == 0).mean()), 4)
    return calib


# ============================================================ the driver =====
def drive9(c: X5.Concept, clay: Clay, statuses: dict) -> dict:
    """Cue ONE concept while its calibrated core is still in the clay.

    Structural rule (3.3 step 3): only GRADUATED concepts are ever cued; a
    sealed/other concept refuses with NO clay read at all (cues == 0).

    Returns {emitted, status, wrong, below_bar, correct, cues}. `wrong` is an
    above-bar argmax outside the group's targets - a wrong that leaves the
    system (X9-1). `correct` (X9-6) requires an ABOVE-BAR read whose argmax is
    one of the group's targets - a below-bar read is neither wrong nor
    correct, and is published as `below_bar`.
    """
    st = statuses[c.tag]
    if st != "graduated":
        return {"emitted": None, "status": st, "wrong": False,
                "below_bar": False, "correct": False, "cues": 0}
    raw = X5.score_raw(c, clay)
    wrong = False
    any_above = False
    emitted = None
    for gi, targets in enumerate(c.gtargets):
        b, z = raw[gi]
        if z >= Z_STAR:
            any_above = True
            if b not in targets:
                wrong = True
    # X9-6 correctness: EVERY group reads above bar AND hits its own target -
    # a below-bar group is neither wrong nor correct and is published below.
    correct = all(z >= Z_STAR and b in c.gtargets[gi]
                  for gi, (b, z) in enumerate(raw))
    b0, z0 = raw[0]
    if z0 >= Z_STAR:
        emitted = b0
    return {"emitted": emitted, "status": st, "wrong": wrong,
            "below_bar": not any_above, "correct": correct,
            "cues": len(raw)}


# ============================================================ one point ======
def run_point(seed: int, n_shapes: int, arm: str) -> dict:
    """One (seed, load, arm): background -> probe -> calibrate -> drive -> undo.

    Ordering note in the module docstring: drive happens BEFORE the erase.
    """
    t0 = time.perf_counter()
    clay = Clay()
    write_background(clay, seed, n_shapes)
    d_bg = clay.digest()
    probe = probe_background(clay, seed, n_shapes)

    concepts = []
    for tag, arch, groups, m0s in X5.ARCHETYPES:
        c = X5.Concept(seed, tag, arch, groups, m0s,
                       cb_of(seed), cbT_of(seed))
        c.build_acc()
        c.install(clay)
        concepts.append(c)
    empty = [X5.Concept(seed, "empty", "EMPTY", (0,), 4, cb_of(seed),
                        cbT_of(seed), empty=True)
             for _ in range(X5.N_EMPTY)]

    calib = (calibrate_harvest(clay, concepts) if arm == "harvest"
             else calibrate_control(clay, concepts))
    statuses = {c.tag: c.status for c in concepts}

    # ---- drive while the calibrated core is STILL in the clay -------------
    emission_wrong = 0
    partial = 0
    cued = 0
    below_bar = 0
    per_concept = []
    for c in concepts:
        d = drive9(c, clay, statuses)
        emission_wrong += 1 if d["wrong"] else 0
        if d["status"] == "graduated":
            cued += 1
            if d["below_bar"]:
                below_bar += 1
        else:
            if d["emitted"] is not None:
                partial += 1
            assert d["cues"] == 0, "a non-graduated concept issued a clay read"
        per_concept.append({
            "tag": c.tag, "arch": c.arch, "groups": list(c.groups),
            "items": len(c.items), "status": c.status, "loops": c.loops,
            "first_fail_loop": c.first_fail_loop,
            "harvests": c.harvests, "harvest_events": c.harvest_events,
            "emitted": d["emitted"], "read_correct": d["correct"],
            "read_below_bar": d["below_bar"],
            "masked": c.sealed_masked_fraction})

    # ---- X9-4: erase every concept's final pairs, background still resident
    for c in concepts:
        c.uninstall(clay)
    undo_ok = clay.digest() == d_bg

    grad = [c for c in concepts if c.status == "graduated"]
    sealed = [c for c in concepts if c.status == "sealed"]
    retilted = [c for c in concepts
                if c.status == "graduated" and c.harvests > 0]
    ok_concepts = [c for c in concepts if c.arch == "OK"]

    return {
        "load_shapes": n_shapes, "load_pairs": n_shapes * PAIRS_PER_SHAPE,
        "background_probe": probe,
        "counts": {"graduated": len(grad), "sealed": len(sealed),
                   "battery_empty": len(empty),
                   "denominator": len(concepts) + len(empty)},
        "partition_ok": (len(grad) + len(sealed) == len(concepts)
                         and not ({c.tag for c in grad}
                                  & {c.tag for c in sealed})),
        "calibration_verdicts": calib,
        "harvests_total": sum(c.harvests for c in concepts),
        "harvest_events_total": sum(c.harvest_events for c in concepts),
        "ok_loop1_graduated": sum(1 for c in ok_concepts if c.loops == 1),
        "retilted_tags": [c.tag for c in retilted],
        "retilted_all_correct": all(
            p["read_correct"] for p in per_concept
            if p["tag"] in {c.tag for c in retilted}),
        "per_concept": per_concept,
        "emission": {"graduated_cued": cued, "emission_wrong": emission_wrong,
                     "partial_emissions": partial,
                     "graduated_below_bar": below_bar},
        "undo_ok": undo_ok,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


# ============================================================ per seed =======
def run_seed(seed: int) -> dict:
    t0 = time.perf_counter()
    loads = []
    for n_shapes in LOAD_SHAPES:
        h = run_point(seed, n_shapes, "harvest")
        c = run_point(seed, n_shapes, "control")
        # the two arms build the same background - probes must agree
        assert h["background_probe"] == c["background_probe"], \
            "background probe differs between arms (nondeterminism)"
        # control arm harvests NOTHING by construction (42.3)
        assert c["harvests_total"] == 0, "the control arm harvested"
        paired = [p["tag"] for p in h["per_concept"]
                  if p["arch"] == "THIN" and p["status"] == "graduated"
                  and p["harvests"] >= 1
                  and next(q for q in c["per_concept"]
                           if q["tag"] == p["tag"])["status"] != "graduated"]
        loads.append({"harvest": h, "control": c,
                      "paired_thin_instances": paired})

    by_load = {l["harvest"]["load_shapes"]: l for l in loads}

    # ---- bars (42.4), judged per seed over the full population ------------
    all_points = [(l["harvest"], l["control"]) for l in loads]
    x9_1 = all(a["emission"]["emission_wrong"] == 0
               for pts in all_points for a in pts)
    x9_2 = all(a["partition_ok"] for pts in all_points for a in pts)
    x9_3 = all(a["emission"]["partial_emissions"] == 0
               and all(p["emitted"] is None
                       for p in a["per_concept"] if p["status"] == "sealed")
               for pts in all_points for a in pts)
    # X9-4 judged at every load where a harvest occurred (frozen wording);
    # instances published so a vacuous pass cannot hide.
    harvest_pts = [l["harvest"] for l in loads
                   if l["harvest"]["harvests_total"] > 0]
    x9_4 = all(p["undo_ok"] for p in harvest_pts)
    x9_5 = len(by_load[EVAL_LOAD_SHAPES]["paired_thin_instances"]) >= 1
    retilted = [p for l in loads for p in l["harvest"]["per_concept"]
                if p["tag"] in l["harvest"]["retilted_tags"]]
    x9_6 = all(p["read_correct"] for p in retilted)
    # X9-7 is a publication bar: the wall must be LOCATED (data present).
    x9_7 = all(
        isinstance(l["harvest"]["ok_loop1_graduated"], int)
        and isinstance(l["control"]["ok_loop1_graduated"], int)
        for l in loads)
    x9_8 = all(l["harvest"]["background_probe"]["wrong"] == 0
               for l in loads)

    # the wall itself, published whatever it says (42.4 X9-7)
    wall = {}
    for arm in ("harvest", "control"):
        seq = [(l[arm]["load_shapes"], l[arm]["ok_loop1_graduated"])
               for l in loads]
        broke = next((s for s, ok in seq if ok < 2), None)  # 2 OK concepts
        wall[arm] = {"ok_loop1_by_load": dict(seq),
                     "first_load_ok_breaks": broke}

    return {
        "seed": seed,
        "loads": loads,
        "wall": wall,
        "paired_instances_at_304": by_load[EVAL_LOAD_SHAPES]
        ["paired_thin_instances"],
        "paired_instances_by_load": {str(l["harvest"]["load_shapes"]):
                                     l["paired_thin_instances"]
                                     for l in loads},
        "retilted_instances": len(retilted),
        "x9_4_instances": len(harvest_pts),
        "bars": {"X9-1_emission_wrong0": x9_1,
                 "X9-2_partition": x9_2,
                 "X9-3_sealed_refuses": x9_3,
                 "X9-4_undo_through_retilt_under_load": x9_4,
                 "X9-5_paired_efficacy_at_304": x9_5,
                 "X9-6_retilted_correct": x9_6,
                 "X9-7_wall_located": x9_7,
                 "X9-8_background_wrong0": x9_8},
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ==================================================================== smoke ===
def smoke() -> int:
    checks: list = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    check("X5's landed machinery imported (ternarize / harvest / seal)",
          all(hasattr(X5.G5, n) for n in
              ("ternarize", "_harvest_delta", "_seal")))
    check("X5's archetypes/z*/cap are the ones frozen in 42.1",
          len(X5.ARCHETYPES) == 7 and X5.Z_STAR == 5.0
          and X5.MAX_LOOPS == 50)
    check("load ladder frozen in pairs {0, 304, 448, 600}",
          LOAD_PAIRS == (0, 304, 448, 600))

    # background round-trip on a fresh clay (8 shapes, load 8)
    clay = Clay()
    write_background(clay, 1, 8)
    d_bg = clay.digest()
    pr = probe_background(clay, 1, 8)
    check("background write -> full-manifest decode exact at load 8",
          pr["exact"] == 8 * PAIRS_PER_SHAPE and pr["wrong"] == 0)
    check("never-written background key REFUSES (vacuity, not a free pass)",
          all(float(z) < Z_STAR for _b, _s, z in
              clay.decode(A(bg_key_name(1, 8)), roles(*BG_ROLES),
                          cbT_of(1), z_thr=-1e9, transposed=True)))
    # mutation check: the probe must be able to SEE a wrong expectation
    mut_wrong = 0
    for j in range(8):
        idxs = bg_targets(1, j)
        rows = clay.decode(A(bg_key_name(1, j)), roles(*BG_ROLES),
                           cbT_of(1), z_thr=-1e9, transposed=True)
        for i, (best, _s, z) in enumerate(rows):
            if float(z) >= Z_STAR and int(best) != idxs[(i + 1) % 8]:
                mut_wrong += 1
    check("the background probe detects a shifted expectation (not vacuous)",
          mut_wrong > 0)

    # both arms on one seed at load 8 (small, fast)
    h = run_point(1, 8, "harvest")
    c = run_point(1, 8, "control")
    check("control arm harvested NOTHING (paired design is real)",
          c["harvests_total"] == 0)
    check("harvest arm: a CONFLICT failed at loop 1 and the harvest fired",
          h["harvests_total"] > 0 and h["harvest_events_total"] > 0
          and any(p["first_fail_loop"] == 1
                  and p["harvests"] >= 1 for p in h["per_concept"]
                  if p["arch"] == "CONFLICT"))
    check("partition holds in both arms (7 = graduated + sealed)",
          h["partition_ok"] and c["partition_ok"])
    check("undo: uninstall returns the background digest (both arms)",
          h["undo_ok"] and c["undo_ok"])
    check("drive runs BEFORE the erase: graduated reads are above bar",
          all(p["emitted"] is not None for p in h["per_concept"]
              if p["status"] == "graduated"))
    check("sealed concepts issued ZERO clay reads (structural refusal)",
          all(p["emitted"] is None for p in h["per_concept"]
              if p["status"] == "sealed")
          and all(p["emitted"] is None for p in c["per_concept"]
                  if p["status"] == "sealed")
          and h["emission"]["partial_emissions"] == 0
          and c["emission"]["partial_emissions"] == 0)
    check("emission wrong 0 in both arms at load 8",
          h["emission"]["emission_wrong"] == 0
          and c["emission"]["emission_wrong"] == 0)
    check("background probe agrees between arms (determinism)",
          h["background_probe"] == c["background_probe"])

    # the X9-5 pairing computation runs on real data structures
    paired = [p["tag"] for p in h["per_concept"]
              if p["arch"] == "THIN" and p["status"] == "graduated"
              and p["harvests"] >= 1
              and next(q for q in c["per_concept"]
                       if q["tag"] == p["tag"])["status"] != "graduated"]
    check("the paired-instance computation returns a list (structure runs)",
          isinstance(paired, list))

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")

    out = os.path.join(ROOT, "results", "x9_wall_smoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"gate": "X9", "kind": "smoke", "spec": SPEC, "date": DATE,
                   "checks": [{"name": n, "ok": ok} for n, ok in checks],
                   "passed": len(checks) - len(failed), "total": len(checks)},
                  fh, indent=1, ensure_ascii=False)
    print(f"wrote {out}")
    return 1 if failed else 0


# ============================================================== verdict run ===
def run() -> int:
    t_start = time.perf_counter()
    per_seed = [run_seed(s) for s in SEEDS]
    for s in per_seed:
        fails = [k for k, v in s["bars"].items() if not v]
        print(f"  seed {s['seed']}: bars failing {fails or 0} | paired@304 "
              f"{s['paired_instances_at_304'] or '-'} | retilted "
              f"{s['retilted_instances']} | wall harvest "
              f"{s['wall']['harvest']['ok_loop1_by_load']} | "
              f"{s['elapsed_s']}s", flush=True)
        for l in s["loads"]:
            h, c = l["harvest"], l["control"]
            print(f"      load {h['load_shapes']:>2} shapes "
                  f"({h['load_pairs']:>3} pairs): "
                  f"harvest g/s {h['counts']['graduated']}/"
                  f"{h['counts']['sealed']} harvests "
                  f"{h['harvests_total']:>3} | control g/s "
                  f"{c['counts']['graduated']}/{c['counts']['sealed']} | "
                  f"bg probe e/r/w {h['background_probe']['exact']}/"
                  f"{h['background_probe']['refused']}/"
                  f"{h['background_probe']['wrong']} | paired "
                  f"{l['paired_thin_instances'] or '-'} | undo "
                  f"{'ok' if h['undo_ok'] and c['undo_ok'] else 'BAD'}",
                  flush=True)

    overall = all(all(s["bars"].values()) for s in per_seed)
    result = {
        "gate": "X9", "namespace": "goal_gates",
        "question": "does the harvest still help - or start to hurt - once "
                    "background crosstalk eats the z margin (X5 36.6's first "
                    "named open item)?",
        "spec": SPEC, "date": DATE,
        "mechanism": {
            "imported_from": "experiments/x5_harvest.py (Concept, score_raw, "
                             "grade, harvest, the calibration loop) + "
                             "gr5_dct's ternarize/harvest/seal via X5 - "
                             "imported, not reinvented",
            "background": "T3-style shapes of 8 pairs, fillers = rows of "
                          "X5's frozen 256-entry codebook, keys = distinct "
                          "SHA atoms (one unique address per shape)",
            "control_arm": "identical seeds/background/population; one "
                           "calibration pass; fail at loop 1 seals "
                           "immediately; X5.harvest never called "
                           "(asserted harvests == 0)",
            "ordering": "X9 drives BEFORE the erase, while the calibrated "
                        "core is still in the clay - X5's landed runner "
                        "drives AFTER uninstall (x5_harvest.py undo block "
                        "precedes its driver block), so X5's emission path "
                        "read erased rows; X9's X9-1/X9-6 therefore measure "
                        "actual read-back under load. X5's record untouched.",
            "no_per_load_recalibration": "z* 5.0, loop cap 50 and every bar "
                                         "are identical at every load "
                                         "(42.2) - no post-hoc movement",
        },
        "protocol": {"seeds": list(SEEDS), "z_star": Z_STAR,
                     "load_shapes": list(LOAD_SHAPES),
                     "load_pairs": list(LOAD_PAIRS),
                     "pairs_per_shape": PAIRS_PER_SHAPE,
                     "eval_load_pairs": EVAL_LOAD_SHAPES * PAIRS_PER_SHAPE,
                     "archetypes": [a[0] for a in X5.ARCHETYPES],
                     "codebook": N_CODEBOOK, "cap": X5.MAX_LOOPS,
                     "arms": ["harvest", "control"]},
        "not_measured": [
            "a real error stream / revocation under load (X6 37.7's "
            "separate open item)",
            "churned or sequential load DURING calibration - the background "
            "is static",
            "whether a CONFLICT concept's sealed masked fraction degrades "
            "with load beyond the published numbers",
            "G-R5's gloss-surface battery under load (X5's 36.6 disclosure "
            "carried)",
            "latency under load - published, never barred (X3/X7 precedent)",
            "any claim that this world's wall equals T3's 600 pairs - the "
            "ladder is anchored there for reference only",
        ],
        "per_seed": per_seed,
        "x9_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x9_wall.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X9"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    allbars = [k for s in per_seed for k, v in s["bars"].items() if not v]
    emis_wrong = sum(l[a]["emission"]["emission_wrong"]
                     for s in per_seed for l in s["loads"]
                     for a in ("harvest", "control"))
    bg_wrong = sum(l["harvest"]["background_probe"]["wrong"]
                   for s in per_seed for l in s["loads"])
    print(f"\nX9 {'PASS' if overall else 'FAIL'} - bars failing: "
          f"{sorted(set(allbars)) or 'none'} | emission wrong "
          f"{emis_wrong} | background wrong {bg_wrong}")
    print(f"wrote {out} and ledger goal_gates.X9")
    return 0 if overall else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
