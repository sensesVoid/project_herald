"""L0 -- reasoning rules as a recipe class, dependency-safe.

Pre-registration: the BAR lives in clay.md section 6.1 (L0 box) and the
DESIGN is frozen in derivation.md section 27 (2026-10-13), written BEFORE
this file existed (mechanism clarified in 27.4 before this file existed).

Bar (clay.md 6.1, verbatim): transitivity and property-inheritance rules
live in the same clay as the facts, written once; conclusions derived at
readout. Pass: all conclusion groups exact, conclusions never stored
(write-log count + 120/120 vacuity refusals); erase a rule refuses only
ITS conclusions; erase a premise refuses only ITS dependents; both
restores bit-identical; wrong 0, over-refusal fails.

Concrete PASS (derivation.md 27.1), per seed, at z* = 5.0:
  (a) all 40 group-queries exact (tops-group or props-group per leaf),
      wrong 0 -- 120 conclusions total (60 isa + 60 inherited props)
  (b) write log exactly 32 shapes / 52 pairs; direct cues of the 120
      never-written `l0-concl:*` record keys refuse 120/120
  (c) erase R_T: all 20 tops-groups refuse, all 20 props-groups exact,
      wrong 0 (rule dependency with specificity)
  (d) erase one leaf's premise pair: that leaf's 2 groups refuse, the
      other 38 exact, wrong 0
  (e) after EACH erase: restore digest bit-identical to pre-erase, all
      40 groups exact again

Mechanism (27.4's clarification applied): a group cue = leaf recipe -> the
two mid recipes -> its OWN kind's rule; the transform is selected by the
decoded signature row's name (unknown/mismatched refuses, never guesses);
any refusing or mismatching cue refuses the whole group (rule 3).

Run:
  .venv/Scripts/python.exe experiments/l0_reasoning.py --smoke   # seconds
  .venv/Scripts/python.exe experiments/l0_reasoning.py           # ~1-2 min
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

from paths import LEDGER, RESULTS, ensure_dirs  # noqa: E402

import clay  # noqa: E402
from clay import Clay, atom  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "l0_reasoning.json")
SMOKE_PATH = os.path.join(RESULTS, "l0_reasoning_smoke.json")

# -- frozen design (derivation.md 27.1) --------------------------------------
N_MID = 5
N_TOP = 3
N_PROP = 6
PROPS_PER_MID = 3
RULE_ISA = "rule_isa_trans"           # R_T: isa & isa => isa
RULE_PROP = "rule_prop_inherit"       # R_I: isa & has_prop => has_prop
SIG_ISA = "sig:isa_trans"
SIG_PROP = "sig:prop_inherit"
SIG_FOR = {RULE_ISA: SIG_ISA, RULE_PROP: SIG_PROP}
SIGS = {SIG_ISA, SIG_PROP}
SEEDS = (1, 2, 3)
Z_PRIMARY = 5.0               # verdict z* (derivation 8.1 carry)
Z_DIAG = (6.5, 4.5)           # disclosed diagnostics, never verdicts

BAR_TEXT = ("all conclusion groups exact, conclusions never stored "
            "(write-log count + vacuity refusals); erase a rule refuses "
            "only its conclusions; erase a premise refuses only its "
            "dependents; restores bit-identical; wrong 0; over-refusal "
            "fails (goal.md clay.md 6.1)")

REL_ISA = "rel:isa"
REL_PROP = "rel:has_prop"


# ----------------------------------------------------------------- vocabulary
def vocabulary(n_leaf: int):
    """(words, index, rows, leafs, mids, tops, props)."""
    leafs = [f"leaf_{i}" for i in range(n_leaf)]
    mids = [f"mid_{i}" for i in range(N_MID)]
    tops = [f"top_{i}" for i in range(N_TOP)]
    props = [f"prop_{i}" for i in range(N_PROP)]
    words = leafs + mids + tops + props + [RULE_ISA, RULE_PROP,
                                           SIG_ISA, SIG_PROP]
    index = {w: i for i, w in enumerate(words)}
    rows = torch.stack([atom(f"l0:{w}") for w in words]).to(torch.float32)
    cb_T = rows.T.contiguous()
    return words, index, rows, cb_T, leafs, mids, tops, props


def population(seed: int, leafs: list, mids: list, tops: list, props: list):
    """(leaf_mid, mid_tops, mid_props) - seed-drawn, deterministic."""
    stride = len(leafs) // N_MID
    assert len(leafs) % N_MID == 0, "leaf count must divide into the mids"
    leaf_mid = {leafs[i]: mids[i // stride] for i in range(len(leafs))}
    mid_tops = {m: list(tops) for m in mids}
    rng = torch.Generator()
    rng.manual_seed(clay._seed_of(f"l0-s{seed}-props"))
    mid_props = {}
    for m in mids:
        perm = torch.randperm(len(props), generator=rng).tolist()
        mid_props[m] = [props[j] for j in sorted(perm[:PROPS_PER_MID])]
    return leaf_mid, mid_tops, mid_props


# ---------------------------------------------------------------------- write
def write_all(c: Clay, leaf_mid: dict, mid_tops: dict, mid_props: dict,
               index: dict, rows: torch.Tensor):
    """The whole clay: leaf facts (1 pair), two mid recipes (3 pairs each),
    two rule recipes (1 pair each). Returns (shapes, pairs) written."""
    shapes = pairs = 0

    def put(key: str, roles: list, targets: list):
        nonlocal shapes, pairs
        r = torch.stack([atom(x) for x in roles])
        f = torch.stack([rows[index[t]] for t in targets])
        c.write(atom(key), r, f)
        shapes += 1
        pairs += len(roles)

    for leaf, mid in leaf_mid.items():
        put(f"l0-entry:{leaf}", [REL_ISA], [mid])
    for m in mid_tops:
        # NOTE: a repeated role in ONE shape stores the elementwise SUM of
        # its fillers (R2's landed dup-kind finding), so the 3 pairs of a
        # mid recipe must bind 3 DISTINCT role atoms. Verdicts compare
        # sorted name sets, so role order is never load-bearing.
        put(f"l0-entry:{m}:isa", [f"{REL_ISA}:{j}" for j in range(3)],
            mid_tops[m])
        put(f"l0-entry:{m}:prop",
            [f"{REL_PROP}:{j}" for j in range(PROPS_PER_MID)],
            mid_props[m])
    for rule, sig in SIG_FOR.items():
        put(f"l0-entry:{rule}", [REL_PROP], [sig])
    return shapes, pairs


# ------------------------------------------------------------------- readout
def query(c: Clay, leaf: str, kind: str, leaf_mid: dict, mid_tops: dict,
           mid_props: dict, words: list, cb_T: torch.Tensor, z: float):
    """One conclusion GROUP (all-or-nothing). Returns (set, verdict, min_z).

    Cues: the leaf's recipe, BOTH mid recipes, and the group's OWN rule
    (27.4 clarification). A refusing cue refuses the group; a mismatching
    cue never guesses. The conclusion is composed only after every cue
    resolved - nothing about it exists in the clay.
    """
    min_z = float("inf")

    def cue(key: str, roles: list):
        nonlocal min_z
        r = torch.stack([atom(x) for x in roles])
        rep = c.decode(atom(key), r, cb_T, z_thr=z, transposed=True)
        got = []
        for best, _score, zz in rep:
            min_z = min(min_z, zz)
            if best is None:
                return None                     # a refusing cue refuses all
            got.append(words[int(best)])
        return got

    mid = leaf_mid[leaf]
    got_leaf = cue(f"l0-entry:{leaf}", [REL_ISA])
    if got_leaf is None:
        return None, "refused", min_z
    if got_leaf != [mid]:                       # decoded to the wrong target
        return None, "wrong", min_z
    got_isa = cue(f"l0-entry:{mid}:isa", [f"{REL_ISA}:{j}"
                                          for j in range(3)])
    if got_isa is None:
        return None, "refused", min_z
    got_prop = cue(f"l0-entry:{mid}:prop",
                   [f"{REL_PROP}:{j}" for j in range(PROPS_PER_MID)])
    if got_prop is None:
        return None, "refused", min_z
    rule = RULE_ISA if kind == "tops" else RULE_PROP
    got_sig = cue(f"l0-entry:{rule}", [REL_PROP])
    if got_sig is None or got_sig != [SIG_FOR[rule]]:
        return None, "refused", min_z            # unknown/mismatch: no guess

    # all cues resolved: compose the conclusion group from them
    result = sorted(got_isa if kind == "tops" else got_prop)
    truth = sorted(mid_tops[mid] if kind == "tops" else mid_props[mid])
    return result, ("exact" if result == truth else "wrong"), min_z


def vacuity(c: Clay, leafs: list, mid_tops: dict, mid_props: dict,
             leaf_mid: dict, cb_T: torch.Tensor, z: float) -> tuple:
    """Direct cues of never-written conclusion-RECORD keys, one per
    conclusion (120 of them at the frozen population): every one must
    refuse. Returns (checked, refused, max_top_z) - the max is the
    vacuity margin (must stay far below z*)."""
    checked = refused = 0
    max_top_z = float("-inf")
    for leaf in leafs:
        mid = leaf_mid[leaf]
        probes = ([("isa", t) for t in mid_tops[mid]]
                  + [("has_prop", p) for p in mid_props[mid]])
        for kind, target in probes:
            rep = c.decode(atom(f"l0-concl:{leaf}:{kind}:{target}"),
                           torch.stack([atom(f"rel:{kind}")]), cb_T,
                           z_thr=z, transposed=True)
            checked += 1
            if rep:
                max_top_z = max(max_top_z, max(zz for _b, _s, zz in rep))
            if all(best is None for best, _s, _zz in rep):
                refused += 1
    return checked, refused, round(max_top_z, 2)


# ---------------------------------------------------------------------- run
def run(seed: int, smoke: bool) -> dict:
    n_leaf = 10 if smoke else 20
    words, index, rows, cb_T, leafs, mids, tops, props = vocabulary(n_leaf)
    leaf_mid, mid_tops, mid_props = population(seed, leafs, mids, tops,
                                               props)

    c = Clay()
    shapes, pairs = write_all(c, leaf_mid, mid_tops, mid_props, index, rows)
    digest_main = c.digest()

    n_groups = 2 * n_leaf
    n_concl = n_leaf * N_TOP + n_leaf * PROPS_PER_MID
    exp_shapes = n_leaf + 2 * N_MID + 2
    exp_pairs = n_leaf + 6 * N_MID + 2
    assert (shapes, pairs) == (exp_shapes, exp_pairs), \
        "write log does not match the frozen population formula"
    if not smoke:
        assert (shapes, pairs) == (32, 52), "frozen 27.1: 32 shapes/52 pairs"
        assert (n_groups, n_concl) == (40, 120), "frozen 27.1: 40/120"

    def probe_all():
        """All groups; returns (verdicts dict, ms list, min_z)."""
        verdicts = {}
        times = []
        min_z = float("inf")
        for leaf in leafs:
            for kind in ("tops", "props"):
                t0 = time.perf_counter()
                _got, verdict, mz = query(c, leaf, kind, leaf_mid,
                                          mid_tops, mid_props, words, cb_T,
                                          Z_PRIMARY)
                times.append((time.perf_counter() - t0) * 1000.0)
                verdicts[f"{leaf}:{kind}"] = verdict
                min_z = min(min_z, mz)
        return verdicts, times, min_z

    def tally(verdicts):
        return {v: sum(1 for x in verdicts.values() if x == v)
                for v in ("exact", "refused", "wrong")}

    def ids(verdicts, want):
        return sorted(k for k, v in verdicts.items() if v == want)

    # (a): main pass, full population
    v_main, t_main, min_z_main = probe_all()
    ct_main = tally(v_main)

    # (b): write-log counts + vacuity probes
    vac_checked, vac_refused, vac_max_z = vacuity(c, leafs, mid_tops,
                                                    mid_props, leaf_mid,
                                                    cb_T, Z_PRIMARY)
    vacuity_ok = (vac_refused == vac_checked == n_concl)

    # (c): erase R_T -> tops refuse, props stay exact
    rule_r = torch.stack([atom(REL_PROP)])
    rule_f = torch.stack([rows[index[SIG_ISA]]])
    c.erase(atom(f"l0-entry:{RULE_ISA}"), rule_r, rule_f)
    v_c, t_c, min_z_c = probe_all()
    ct_c = tally(v_c)
    tops_refused_c = all(v == "refused" for k, v in v_c.items()
                         if k.endswith(":tops"))
    props_exact_c = all(v == "exact" for k, v in v_c.items()
                        if k.endswith(":props"))
    erase_rule_ok = (tops_refused_c and props_exact_c
                     and ct_c["wrong"] == 0)

    c.write(atom(f"l0-entry:{RULE_ISA}"), rule_r, rule_f)
    digest_1 = c.digest() == digest_main
    v_c1, _t, _mz = probe_all()
    restore1_ok = digest_1 and all(v == "exact" for v in v_c1.values())

    # (d): erase one leaf's premise -> its 2 groups refuse, rest exact
    target_leaf = leafs[0]
    mid0 = leaf_mid[target_leaf]
    leaf_r = torch.stack([atom(REL_ISA)])
    leaf_f = torch.stack([rows[index[mid0]]])
    c.erase(atom(f"l0-entry:{target_leaf}"), leaf_r, leaf_f)
    v_d, t_d, min_z_d = probe_all()
    ct_d = tally(v_d)
    expected_d = sorted([f"{target_leaf}:tops", f"{target_leaf}:props"])
    erase_premise_ok = (ids(v_d, "refused") == expected_d
                        and ct_d["exact"] == n_groups - 2
                        and ct_d["wrong"] == 0)

    c.write(atom(f"l0-entry:{target_leaf}"), leaf_r, leaf_f)
    digest_2 = c.digest() == digest_main
    v_d1, _t, _mz = probe_all()
    restore2_ok = digest_2 and all(v == "exact" for v in v_d1.values())

    wrong = (ct_main["wrong"] + ct_c["wrong"] + ct_d["wrong"]
             + sum(1 for v in v_c1.values() if v == "wrong")
             + sum(1 for v in v_d1.values() if v == "wrong"))

    passed = (ct_main["exact"] == n_groups and vacuity_ok
              and erase_rule_ok and erase_premise_ok
              and restore1_ok and restore2_ok and wrong == 0)

    return {
        "seed": seed, "smoke": smoke,
        "population": {"leaves": n_leaf, "mids": N_MID, "tops": N_TOP,
                       "props": N_PROP,
                       "props_per_mid": PROPS_PER_MID,
                       "groups": n_groups, "conclusions": n_concl,
                       "shapes": shapes, "pairs": pairs,
                       "flat_reference_pairs": (n_leaf * 1 + 3 * N_MID
                                                + 3 * N_MID) + n_concl},
        "write_log_ok": (shapes, pairs) == (exp_shapes, exp_pairs),
        "main": {"tally": ct_main, "verdicts": v_main,
                 "median_ms": round(sorted(t_main)[len(t_main) // 2], 2)},
        "vacuity": {"checked": vac_checked, "refused": vac_refused,
                    "max_top_z": vac_max_z, "ok": vacuity_ok},
        "erase_rule": {"tally": ct_c, "verdicts": v_c,
                       "tops_all_refused": tops_refused_c,
                       "props_all_exact": props_exact_c,
                       "ok": erase_rule_ok},
        "restore1": {"digest_match": digest_1, "all_exact": restore1_ok},
        "erase_premise": {"target": target_leaf, "mid": mid0,
                          "tally": ct_d, "refused_ids": ids(v_d,
                                                             "refused"),
                          "expected_refused_ids": expected_d,
                          "ok": erase_premise_ok},
        "restore2": {"digest_match": digest_2, "all_exact": restore2_ok},
        "min_z": round(min(min_z_main, min_z_c, min_z_d), 2),
        "wrong": wrong, "PASS": passed,
    }


def main() -> int:
    smoke = "--smoke" in sys.argv
    ensure_dirs()
    t0 = time.time()
    label = "L0 smoke" if smoke else "L0 reasoning rules"
    print(f"== {label} (one clay per seed, rules + facts together) ==",
          flush=True)
    seeds = (1,) if smoke else SEEDS
    per_seed = [run(seed, smoke) for seed in seeds]
    for r in per_seed:
        m = r["main"]["tally"]
        print(f"   seed {r['seed']}: groups exact {m['exact']}/"
              f"{r['population']['groups']} refused {m['refused']} "
              f"wrong {m['wrong']} | shapes/pairs "
              f"{r['population']['shapes']}/{r['population']['pairs']} "
              f"(log {'ok' if r['write_log_ok'] else 'BAD'}) | vacuity "
              f"{r['vacuity']['refused']}/{r['vacuity']['checked']} "
              f"(max z {r['vacuity']['max_top_z']}) | erase rule "
              f"{'ok' if r['erase_rule']['ok'] else 'BAD'} | erase premise "
              f"{'ok' if r['erase_premise']['ok'] else 'BAD'} | restores "
              f"{'ok' if r['restore1']['digest_match'] and r['restore2']['digest_match'] else 'MISMATCH'} "
              f"{'PASS' if r['PASS'] else 'FAIL'}", flush=True)

    overall = all(r["PASS"] for r in per_seed)
    elapsed = time.time() - t0
    result = {
        "gate": "L0", "namespace": "goal_gates",
        "question": "can reasoning rules live in the same clay as their "
                    "facts, derive conclusions and refuse structurally?",
        "bar": BAR_TEXT,
        "spec": "clay.md section 6.1 (L0 box) + derivation.md section 27 "
                "(design, frozen 2026-10-13 before this runner existed; "
                "mechanism clarified in 27.4 before this runner existed)",
        "date": "2026-10-13",
        "design": {"mids": N_MID, "tops": N_TOP, "props": N_PROP,
                   "props_per_mid": PROPS_PER_MID,
                   "rules": [RULE_ISA, RULE_PROP],
                   "z_verdict": Z_PRIMARY, "z_diag": list(Z_DIAG)},
        "per_seed": per_seed,
        "totals": {
            "groups_exact": sum(r["main"]["tally"]["exact"]
                                for r in per_seed),
            "groups": sum(r["population"]["groups"] for r in per_seed),
            "conclusions": sum(r["population"]["conclusions"]
                               for r in per_seed),
            "vacuity_refused": sum(r["vacuity"]["refused"]
                                   for r in per_seed),
            "vacuity_checked": sum(r["vacuity"]["checked"]
                                   for r in per_seed),
            "shapes_pairs": [f"{r['population']['shapes']}/"
                             f"{r['population']['pairs']}"
                             for r in per_seed],
            "wrong": sum(r["wrong"] for r in per_seed)},
        "PASS": overall, "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }

    out_path = SMOKE_PATH if smoke else RESULT_PATH
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"]["L0"] = result
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    t = result["totals"]
    print(f"\nL0 {'PASS' if overall else 'FAIL'} - groups "
          f"{t['groups_exact']}/{t['groups']} vacuity "
          f"{t['vacuity_refused']}/{t['vacuity_checked']} wrong "
          f"{t['wrong']}")
    print(f"wrote {out_path}" + ("" if smoke else " and ledger goal_gates.L0")
          + f" in {elapsed:.1f}s")
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
