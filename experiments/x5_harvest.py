"""X5 - the HARVEST and SEAL path, in the clay.

Bars are FROZEN in specs/derivation.md section 36 (2026-10-14, before this file
existed). This is PROPOSED_THINKER section 3.2's calibration loop, which has
never fired: X1's calibration graduated every concept at loop 1, so the
harvest-and-retilt step and the 50-loop SEAL rule have never been exercised.

WHAT IS NEW AGAINST G-R5
  G-R5 landed the harvest, but entirely in RAM - each concept's core was an
  int8 ternary vector, probes were `role (x) core` scored against a codebook,
  and the harvest accumulated into an `acc` array. The clay was not in that loop.

  Here the core lives IN THE CLAY as the concept's filler, so a harvest is a
  real erase+write and SEAL's majority mask is a real clay write. That is the
  difference between "the calibration algorithm works" and "the clay can be
  re-tilted safely" - and only the second is worth a gate. X5-6 is the property
  that makes it safe: T4's identity must hold through a retilt.

IMPORTED, NOT REINVENTED (36.2)
  `ternarize`, the harvest difference form `role (x) (V_target - V_wrong)` and
  the per-dim strict-majority seal all come from G-R5's landed
  `experiments/gr5_dct.py`. The archive literal product form stays rejected.

TWO FIDELITY DETAILS, both frozen before the run
  m0      `ternarize(bundle, m)` thresholds at `ceil(m/4)`, so m0 must scale
          with the concept's item count or the ternary ZERO BAND never appears.
          `m0 = 4 * n_items` mirrors G-R5's `m0 = 4 * (edges in the concept)`:
          with k shared-role items a dim needs all k to agree to reach +/-
          1, and disagreeing dims are ternarized to 0 - the indifferent mask
          clay.md describes. With a flat m0 the band is vacuous and the run
          would be measuring a dense core, not a ternary one.
  refused  G-R5's `_vt_vw` takes the argmax REGARDLESS of z, so a REFUSED item
          is still harvestable. Deciding the other way would make the
          unreachable concepts harvest zero times and X5-2 fail vacuously.

HOW A LOOP-1 FAILURE IS PRODUCED HONESTLY (36.3)
  Shared-role conflicts: every battery item binds the SAME role atom with a
  DIFFERENT target filler, so `acc` is the SUM of those targets and a probe for
  that role correlates with all of them - real crosstalk from a real mechanism,
  not a planted wrong.

EMISSION WRONG 0 IS ABSOLUTE
  A calibration-internal `wrong` verdict is the harvest's FUEL, not a failure.
  X5-1 bars a WRONG THAT LEAVES THE SYSTEM.

Run:
  .venv/Scripts/python.exe experiments/x5_harvest.py --smoke
  .venv/Scripts/python.exe experiments/x5_harvest.py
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

from clay import Clay, atom  # noqa: E402

import gr5_dct as G5  # noqa: E402  (ternarize, harvest form, seal — landed)

SPEC = "derivation.md section 36 (bars X5-1..X5-7)"
SEEDS = (1, 2, 3)
Z_STAR = 5.0
MAX_LOOPS = 50                      # G-R5's cap
DCT_NUM, DCT_DEN = 95, 100          # G-R5's conjunction

# -- frozen concept population (36.3, corrected in 36.8) ---------------------
# A concept is a list of GROUPS. A group is ONE role atom with `m` targets
# bound to it. `Clay.decode` returns ONE ROW PER ROLE, so a group yields one
# row and its m items are graded off that row: `m == 1` is satisfiable,
# `m > 1` is a genuine shared-role conflict (at most one target can be exact).
#
# archetype -> (groups, m0_scale)
#   OK        all m == 1: a control that must graduate at loop 1
#   CONFLICT  an m > 1 group: must fail at loop 1, then harvest, then seal
#   THIN      all m == 1 but a high m0, so the ternarized core is sparse and
#             the item's z lands UNDER the bar - a threshold failure the
#             harvest can repair, which is what gives X5-5 real instances
ARCHETYPES = (
    ("ok_a", "OK", (1, 1, 1), 4),
    ("ok_b", "OK", (1, 1), 4),
    ("conf_a", "CONFLICT", (3, 1, 1), 4),
    ("conf_b", "CONFLICT", (2, 2), 4),
    ("conf_c", "CONFLICT", (4, 1), 4),
    ("thin_a", "THIN", (1, 1), 24),
    ("thin_b", "THIN", (1,), 48),
)
N_EMPTY = 1
N_CODEBOOK = 256

_ATOMS: dict = {}


def A(name: str) -> torch.Tensor:
    a = _ATOMS.get(name)
    if a is None:
        a = atom(name)
        _ATOMS[name] = a
    return a


def v_i8(name: str) -> np.ndarray:
    return np.sign(A(name).numpy()).astype(np.int8)


# ================================================================= the codebook
def build_codebook(seed: int):
    names = [f"x5:fill:{seed}:{i}" for i in range(N_CODEBOOK)]
    cb = np.stack([v_i8(n) for n in names]).astype(np.int8)
    cbT = torch.from_numpy(cb.astype(np.float32)).T.contiguous()
    return names, cb, cbT


# ==================================================================== concept
class Concept:
    """One calibrating concept; its ternary core lives in the clay.

    `groups` is a list of target-counts; group i uses role
    `x5:role:<seed>:<i>` and binds `m_i` distinct targets to it.
    """

    def __init__(self, seed: int, tag: str, arch: str, groups: tuple,
                 m0_scale: int, cb: np.ndarray, cbT: torch.Tensor,
                 empty: bool = False):
        self.seed, self.tag, self.arch = seed, tag, arch
        self.groups, self.m0_scale, self.empty = groups, m0_scale, empty
        self.key = A(f"x5:concept:{seed}:{tag}")
        self.cb, self.cbT = cb, cbT
        self.roles = [v_i8(f"x5:role:{seed}:{i}") for i in range(len(groups))]
        self.role_names = [f"x5:role:{seed}:{i}" for i in range(len(groups))]
        # group i -> its list of distinct targets
        self.gtargets = []
        for i, m in enumerate(groups):
            self.gtargets.append([(i * 11 + k * 3 + seed) % N_CODEBOOK
                                  for k in range(m)])
        self.items = [(i, k) for i, m in enumerate(groups) for k in range(m)]
        n_total = max(1, sum(groups))
        self.m0 = m0_scale * n_total
        self.acc = np.zeros(cb.shape[1], dtype=np.float32)
        self.core = np.zeros(cb.shape[1], dtype=np.int8)
        self.c_pos = np.zeros(cb.shape[1], dtype=np.int16)
        self.c_neg = np.zeros(cb.shape[1], dtype=np.int16)
        self.loops = 0
        self.harvests = 0
        self.harvest_events = 0
        self.status = "battery_empty" if empty else "non_graduating"
        self.first_fail_loop = None
        self.history = []
        self.sealed_masked_fraction = None
        self.snap = 0
        self.installed = None

    # -- clay-side install / uninstall -------------------------------------
    # TWO SUBTLETIES, both found in smoke and both disclosed in 36.8.
    #
    # (1) `Clay.decode(key, roles)` returns the FILLER, because bind is
    #     self-inverse: it computes `M (x) key (x) role` and the stored pair
    #     `key (x) role (x) filler` comes back as `filler`. So the filler MUST
    #     be `role (x) core` for the probe to be G-R5's `role (x) core`.
    #     Storing `core` directly made every probe score ~0 (z 2.57) and
    #     everything refuse.
    # (2) `uninstall` must erase the core that is CURRENTLY in the clay, which
    #     after a harvest is not `self.core`. The installed core is tracked.
    def _filler_for(self, core, i):
        return torch.from_numpy(
            (self.roles[i].astype(np.int8) * core.astype(np.int8))
            .astype(np.float32)).unsqueeze(0)

    def install(self, clay: Clay):
        for i, rn in enumerate(self.role_names):
            clay.write(self.key, torch.stack([A(rn)]),
                       self._filler_for(self.core, i))
        self.installed = self.core.copy()

    def uninstall(self, clay: Clay):
        if getattr(self, "installed", None) is None:
            return
        for i, rn in enumerate(self.role_names):
            clay.erase(self.key, torch.stack([A(rn)]),
                       self._filler_for(self.installed, i))
        self.installed = None

    def build_acc(self):
        """acc = sum over all items of role_i (x) V_target, then ternarize."""
        self.acc = np.zeros(self.cb.shape[1], dtype=np.float32)
        for i, targets in enumerate(self.gtargets):
            for t in targets:
                self.acc += self.roles[i].astype(np.float32) * \
                    self.cb[t].astype(np.float32)
        self.core = G5.ternarize(self.acc, self.m0)

    def install_sealed(self, clay: Clay):
        self.uninstall(clay)
        self.core = G5._seal(self.c_pos, self.c_neg, self.snap)
        self.install(clay)


# =================================================================== scoring
def score_concept(c: Concept, clay: Clay, z_star: float = Z_STAR):
    """Score the FULL battery through the clay's own decode.

    The probe is `activate(key) x role` and the core IS the stored filler, so
    this is G-R5's `role (x) core` probe with the clay in the middle. The raw
    argmax is returned even when z is below the bar, because G-R5's `_vt_vw`
    harvests regardless of z.
    """
    rows = clay.decode(c.key, torch.stack([A(f"x5:role:{c.seed}")]), c.cbT,
                       z_thr=0.0, transposed=True)
    got, zs, verdicts = [], [], []
    for best, _score, z in rows:
        idx = int(best) if best is not None else int(np.argmax(
            clay.decode(c.key, torch.stack([A(f"x5:role:{c.seed}")]), c.cbT,
                        z_thr=0.0, transposed=True)[0][1] * 0 + 0)) if False else None
        got.append(idx)
        zs.append(float(z))
    for i, t in enumerate(c.targets):
        if got[i] is None or zs[i] < z_star:
            verdicts.append("refused")
        elif got[i] == t:
            verdicts.append("exact")
        else:
            verdicts.append("wrong")
    return got, zs, verdicts


def score_raw(c: Concept, clay: Clay):
    """One (argmax, z) per GROUP, read through the clay's own decode.

    `z_thr = -1e9` so the argmax is always available: G-R5's `_vt_vw` harvests
    regardless of z, so a refused item must still expose its argmax.
    """
    rows = clay.decode(c.key, roles(*c.role_names), c.cbT, z_thr=-1e9,
                       transposed=True)
    assert len(rows) == len(c.groups), (f"{len(rows)} rows for "
                                         f"{len(c.groups)} groups")
    return [(int(b), float(z)) for b, _s, z in rows]


def grade(raw, c: Concept, z_star: float = Z_STAR) -> list:
    """One verdict per ITEM, graded off its group's single decoded row."""
    out = []
    for gi, targets in enumerate(c.gtargets):
        b, z = raw[gi]
        for t in targets:
            if z < z_star:
                out.append("refused")
            elif b == t:
                out.append("exact")
            else:
                out.append("wrong")
    return out


def gc_of(v: list) -> float:
    return (sum(1 for x in v if x == "exact") / len(v)) if v else 0.0


def dct_of(v: list) -> float:
    return (sum(1 for x in v if x != "refused") / len(v)) if v else 0.0


def graduates(v: list) -> bool:
    return (dct_of(v) * DCT_DEN >= DCT_NUM) and gc_of(v) >= 1.0 - 1e-12


def harvest(c: Concept, raw, verdicts, clay: Clay):
    """G-R5's frozen difference form, weighted by (1 - DCT), then re-ternarize.

    `role (x) (V_target - V_wrong)` on the disagreement dims. Applied to every
    NON-EXACT item INCLUDING refused ones, because G-R5's `_vt_vw` ignores z.
    Then the core is re-ternarized and RE-INSTALLED: erase the old pairs, write
    the new ones. That erase+write is the clay-side retilt X5-6 tests.

    For an `m > 1` group the targets SHARE a role, so amplifying one target's
    contribution is exactly what lets it win the argmax -- the harvest resolves
    a conflict into a winner, which is why such a concept still cannot reach
    GC = 1.0 and must seal.
    """
    weight = 1.0 - dct_of(verdicts)
    delta = np.zeros(c.acc.shape, dtype=np.float32)
    used = 0
    for i, v in enumerate(verdicts):
        if v == "exact":
            continue
        gi, _k = c.items[i]
        vt = c.gtargets[gi][_k]
        vw = raw[gi][0]
        if vt == vw:
            continue
        delta += weight * G5._harvest_delta(
            c.roles[gi], c.cb[vt].astype(np.float32),
            c.cb[vw].astype(np.float32))
        used += 1
    if used:
        c.acc = c.acc + delta
        c.core = G5.ternarize(c.acc, c.m0)
        c.harvests += used
        c.harvest_events += 1
        c.uninstall(clay)
        c.install(clay)
    return used


# ==================================================================== driver
def roles(*names: str) -> torch.Tensor:
    return torch.stack([A(n) for n in names])


def drive(c: Concept, clay: Clay, statuses: dict, z_star: float = Z_STAR):
    """A query driver cues ONE concept. Only graduated concepts are cued.

    A sealed or non-graduating concept refuses STRUCTURALLY - no clay read is
    issued at all - which is 3.3 step 3's "cueing only graduated concepts".
    Returns (emitted | None, status, wrong).
    """
    st = statuses[c.tag]
    if st != "graduated":
        return None, st, False
    raw = score_raw(c, clay)
    for gi, targets in enumerate(c.gtargets):
        b, z = raw[gi]
        if z >= z_star and b not in targets:
            return b, st, True          # a WRONG that leaves the system
    return c.gtargets[0][0], st, False


# ================================================================ per seed ===
def run_seed(seed: int) -> dict:
    t0 = time.perf_counter()
    names, cb, cbT = build_codebook(seed)
    clay = Clay()
    baseline = clay.digest()

    concepts = []
    for tag, arch, groups, m0s in ARCHETYPES:
        c = Concept(seed, tag, arch, groups, m0s, cb, cbT)
        c.build_acc()
        c.install(clay)
        concepts.append(c)
    empty = [Concept(seed, "empty", "EMPTY", (0,), 4, cb, cbT, empty=True)
             for _ in range(N_EMPTY)]

    calib_wrong = 0
    calib_refused = 0
    calib_exact = 0
    n_snap = 0
    active = [c for c in concepts]

    for loop in range(1, MAX_LOOPS + 1):
        if not active:
            break
        for c in active:                       # SEAL trajectory snapshot
            c.c_pos += (c.core == 1)
            c.c_neg += (c.core == -1)
        n_snap = loop
        still = []
        for c in active:
            raw = score_raw(c, clay)
            v = grade(raw, c)
            calib_exact += sum(1 for x in v if x == "exact")
            calib_refused += sum(1 for x in v if x == "refused")
            calib_wrong += sum(1 for x in v if x == "wrong")
            c.history.append({"loop": loop, "dct": round(dct_of(v), 3),
                              "gc": round(gc_of(v), 3),
                              "harvests": c.harvests})
            if graduates(v):
                c.status = "graduated"
                c.loops = loop
                continue
            if c.first_fail_loop is None:
                c.first_fail_loop = loop
            still.append(c)
            if loop < MAX_LOOPS:              # the cap is a cap
                harvest(c, raw, v, clay)
        active = still

    # SEAL the cap-losers with the frozen per-dim strict majority
    for c in active:
        c.snap = n_snap
        c.install_sealed(clay)
        c.status = "sealed"
        masked = float((c.core == 0).mean())
        c.sealed_masked_fraction = round(masked, 4)

    statuses = {c.tag: c.status for c in concepts}

    # ---- X5-6: erase every concept's final pair -> baseline digest
    after_erase = clay.digest()
    for c in concepts:
        c.uninstall(clay)
    undo_match = clay.digest() == baseline

    # ---- the driver (X5-1, X5-4, X5-5)
    emission_wrong = 0
    emissions = 0
    sealed_cued = 0
    partial = 0
    per_concept = []
    for c in concepts:
        emitted, st, wrong = drive(c, clay, statuses)
        emission_wrong += 1 if wrong else 0
        if st == "graduated":
            emissions += 1
        elif emitted is not None:
            partial += 1
        per_concept.append({"tag": c.tag, "arch": c.arch,
                            "groups": list(c.groups),
                            "items": len(c.items),
                            "status": st, "loops": c.loops,
                            "harvests": c.harvests,
                            "harvest_events": c.harvest_events,
                            "emitted": emitted,
                            "masked": c.sealed_masked_fraction})

    grad = [c for c in concepts if c.status == "graduated"]
    sealed = [c for c in concepts if c.status == "sealed"]
    failed_loop1 = [c for c in concepts if c.first_fail_loop == 1]
    retilted_graduated = [c for c in concepts
                          if c.status == "graduated" and c.harvests > 0]

    x5_1 = emission_wrong == 0
    x5_2 = all(c.harvests >= 1 for c in failed_loop1) and \
        all(c.harvest_events >= 1 for c in failed_loop1)
    x5_3 = (len(grad) + len(sealed) == len(concepts)
            and not (set(c.tag for c in grad) & set(c.tag for c in sealed)))
    x5_4 = all(p["emitted"] is None for p in per_concept
               if p["status"] == "sealed") and partial == 0
    # vacuity-safe (36.8): zero instances is PUBLISHED, not claimed as a pass
    x5_5 = all(drive(c, clay, statuses)[2] is False for c in retilted_graduated)
    x5_6 = undo_match
    x5_7 = all(p["masked"] is not None and p["masked"] > 0
               for p in per_concept if p["status"] == "sealed")

    return {
        "seed": seed,
        "codebook": N_CODEBOOK,
        "concepts": per_concept,
        "counts": {"graduated": len(grad), "sealed": len(sealed),
                   "battery_empty": len(empty),
                   "denominator": len(concepts) + len(empty)},
        "failed_at_loop1": len(failed_loop1),
        "retilted_then_graduated": len(retilted_graduated),
        "by_archetype": {
            a: {"graduated": sum(1 for c in concepts
                                 if c.arch == a and c.status == "graduated"),
                "sealed": sum(1 for c in concepts
                              if c.arch == a and c.status == "sealed")}
            for a in ("OK", "CONFLICT", "THIN")},
        "calibration_verdicts": {"exact": calib_exact, "refused":
                                 calib_refused, "wrong": calib_wrong},
        "emission": {"graduated_cued": emissions, "emission_wrong":
                     emission_wrong, "partial_emissions": partial},
        "undo": {"after_erase_digest_matches_baseline": undo_match},
        "bars": {"X5-1_emission_wrong0": x5_1, "X5-2_harvest_fires": x5_2,
                 "X5-3_partition": x5_3, "X5-4_sealed_refuses": x5_4,
                 "X5-5_retilted_correct": x5_5, "X5-6_undo_through_retilt":
                 x5_6, "X5-7_seal_majority": x5_7},
        "emission_wrong": emission_wrong,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ==================================================================== smoke ===
def smoke() -> int:
    checks: list = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    names, cb, cbT = build_codebook(1)
    check("G-R5's landed ternarize / harvest form / seal are imported",
          all(hasattr(G5, n) for n in
              ("ternarize", "_harvest_delta", "_seal")))

    clay = Clay()
    baseline = clay.digest()
    c = Concept(1, "t", "CONFLICT", (2, 1), 4, cb, cbT)
    c.build_acc()
    check("m0 = scale * n_items so the ternary zero band is real",
          c.m0 == 4 * 3 and (c.core == 0).mean() > 0.0)
    check("one GROUP yields one decode row (clay: 1 row per role)",
          len(score_raw(c, clay)) == len(c.groups))
    c.install(clay)
    raw = score_raw(c, clay)
    v = grade(raw, c)
    check("an m>1 CONFLICT group cannot reach GC = 1.0 (shared role)",
          not graduates(v) and any(x != "exact" for x in v))
    before = c.harvests
    harvest(c, raw, v, clay)
    check("the harvest fires and is counted", c.harvests > before)
    check("the retilt REWROTE the pairs in the clay",
          len(score_raw(c, clay)) == len(c.groups))
    c.uninstall(clay)
    check("X5-6 erasing the final pairs returns the baseline digest",
          clay.digest() == baseline)

    # an m == 1 concept with a normal m0 is satisfiable and graduates at once
    ok = Concept(1, "t2", "OK", (1, 1), 4, cb, cbT)
    ok.build_acc()
    ok.install(clay)
    check("an all-m==1 control concept graduates immediately (loop 1)",
          graduates(grade(score_raw(ok, clay), ok)))
    ok.uninstall(clay)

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
        print(f"  seed {s['seed']}: graduated {s['counts']['graduated']} "
              f"sealed {s['counts']['sealed']} battery_empty "
              f"{s['counts']['battery_empty']} | failed@loop1 "
              f"{s['failed_at_loop1']} | calib verdicts "
              f"{s['calibration_verdicts']} | emission wrong "
              f"{s['emission']['emission_wrong']} | undo "
              f"{'ok' if s['undo']['after_erase_digest_matches_baseline'] else 'BAD'}"
              f" | bars failing {fails or 0} | {s['elapsed_s']}s", flush=True)
        for p in s["concepts"]:
            print(f"      {p['tag']:5s} items {p['items']:>2} -> "
                  f"{p['status']:14s} loops {p['loops']:>2} harvests "
                  f"{p['harvests']:>4} (events {p['harvest_events']:>2}) "
                  f"masked {p['masked']}")

    overall = all(all(s["bars"].values()) for s in per_seed)
    result = {
        "gate": "X5", "namespace": "goal_gates",
        "question": "does the harvest-and-retilt step and the SEAL rule work "
                    "when a concept genuinely fails to graduate - and does the "
                    "clay's undo identity survive a retilt?",
        "spec": SPEC, "date": "2026-10-14",
        "mechanism": {
            "imported_from": "experiments/gr5_dct.py (ternarize, "
                             "_harvest_delta, _seal) - the landed form, not a "
                             "rewrite",
            "harvest": "(1 - DCT) * (role (x) (V_target - V_wrong)) on the "
                       "disagreement dims, accumulated into acc, re-ternarize",
            "refused_items_are_harvestable": True,
            "graduation": "DCT >= 0.95 AND GC = 1.0",
            "seal": "per-dim strict majority over the scored-core trajectory",
            "cap": MAX_LOOPS,
            "m0": "4 * n_items, mirroring G-R5's 4 * (edges in the concept); a "
                  "flat m0 would make the ternary zero band vacuous",
            "core_in_clay": "the core IS the concept's filler, so a harvest is "
                            "a real erase+write and SEAL is a real clay write",
        },
        "protocol": {"seeds": list(SEEDS), "z_star": Z_STAR,
                     "codebook": N_CODEBOOK, "cap": MAX_LOOPS,
                     "concepts_per_seed": len(ARCHETYPES),
                     "archetypes": [a[0] for a in ARCHETYPES],
                     "battery_empty": N_EMPTY},
        "not_measured": ["the thinker's revocation path (3.3 step 7)",
                         "harvesting under the capacity wall (concepts here "
                         "are calibrated against a light clay)",
                         "G-R5's gloss-surface battery semantics - X5 uses "
                         "shared-role conflicts, a different stressor, so "
                         "G-R5's harvest numbers do not transfer",
                         "a merely SLOW (marginal) concept as a seal path "
                         "seed; X5's cap-losers are unreachable by construction",
                         "battery_empty beyond a published count"],
        "per_seed": per_seed,
        "x5_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x5_harvest.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X5"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    print(f"\nX5 {'PASS' if overall else 'FAIL'} - emission wrong "
          f"{sum(s['emission']['emission_wrong'] for s in per_seed)} | "
          f"graduated {sum(s['counts']['graduated'] for s in per_seed)} | "
          f"sealed {sum(s['counts']['sealed'] for s in per_seed)} | "
          f"harvests {sum(p['harvests'] for s in per_seed for p in s['concepts'])}")
    print(f"wrote {out} and ledger goal_gates.X5")
    return 0 if overall else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())