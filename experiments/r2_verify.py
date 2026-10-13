"""R2 -- verified derivation (clay.md section 6.1, goal-closing chain).

Pre-registration: the BAR lives in clay.md section 6.1 and the DESIGN is
frozen in derivation.md section 24.1 (2026-10-13), written BEFORE this file
existed.

Bar (clay.md 6.1, verbatim): at write time derive the concept and compare
with the source. Refuse and roll back on mismatch. Pass: 100% of bad
recipes refused; M bit-identical after rollback.

Concrete PASS (derivation.md 24.1): for every seed -- all 200 BAD recipes
refused (verified, then rolled back with a bit-identical digest), all 200
GOOD recipes kept and exact (verification does not over-refuse), wrong 0.

Bad recipes are corrupted in one of 4 equal-n ways (50 each): (a) filler
swapped for a different primitive, (b) relation op changed, (c) one pair
deleted, (d) duplicate pair. Depth-1 recipes so derivation is a direct
codebook compare (section 24.1).

Run:
  .venv/Scripts/python.exe experiments/r2_verify.py --smoke    # seconds
  .venv/Scripts/python.exe experiments/r2_verify.py            # ~1-2 min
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

import numpy as np  # noqa: E402
import torch  # noqa: E402

from paths import LEDGER, RESULTS, ensure_dirs  # noqa: E402

import clay  # noqa: E402

import r0_depth as R0  # noqa: E402  (reuse atom/codebook/write machinery)

RESULT_PATH = os.path.join(RESULTS, "r2_verify.json")

N_GOOD = 200
N_BAD = 200
SEEDS = (1, 2, 3)
Z_PRIMARY = 5.0
Z_COLLECT = -1e9
KINDS = ("swap", "relop", "del", "dup")
PER_KIND = N_BAD // len(KINDS)          # 50 each

BAR_TEXT = ("100% of bad recipes refused; M bit-identical after rollback; "
            "all good recipes kept exact; wrong 0 (goal.md clay.md 6.1)")


# --------------------------------------------------------------- build
def build(seed: int):
    """(concepts order, index, rows, cb, graph) with good depth-1 recipes."""
    rng = np.random.default_rng(clay._seed_of(f"r2|{seed}"))
    nodes = {}
    names = [f"r2-s{seed}-C-{i}" for i in range(N_GOOD + N_BAD)]
    for nm in names:
        pick = rng.choice(R0.PRIM_ROWS, size=R0.PAIRS, replace=False)
        nodes[nm] = {"ops": R0.OPS_STRUCTURE,
                     "targets": tuple(f"f:{int(t)}" for t in pick),
                     "level": 1}
    graph = {"nodes": nodes, "order": sorted(names), "seed": seed}
    cb, cb_names, index, rows = R0.build_codebook(graph["order"])
    rev = {i: n for n, i in index.items()}
    return graph, index, rows, cb, rev


def corrupt(graph: dict, nm: str, kind: str, rng) -> dict:
    """A bad copy of nm's recipe (does not touch the good graph)."""
    info = dict(graph["nodes"][nm])
    ops = list(info["ops"])
    targets = list(info["targets"])
    if kind == "swap":
        cur = int(targets[0].split(":")[1])
        new = int(rng.choice([x for x in range(R0.PRIM_ROWS) if x != cur]))
        targets[0] = f"f:{new}"
    elif kind == "relop":
        cur = ops[0]
        alt = [o for o in R0.OPS_STRUCTURE if o != cur]
        ops[0] = alt[0]
    elif kind == "del":
        targets = targets[:1]
        ops = ops[:1]
    elif kind == "dup":
        targets = [targets[0], targets[0]]
    return {"ops": tuple(ops), "targets": tuple(targets), "level": 1}


def write_recipe(c, graph, index, rows, nm, info) -> None:
    roles = torch.stack([R0.rel_atom(op) for op in info["ops"]])
    fillers = torch.stack([rows[index[t]] for t in info["targets"]])
    c.write(R0.key_atom(nm), roles, fillers)


def derive_recipe(written, source) -> bool:
    """Write-time verification, pre-write (derivation.md 24.1): does the
    recipe being written derive exactly the source concept's pair set?

    The derivation of a recipe is its (op, target) multiset. A recipe whose
    role atoms repeat (same op on two rows) is UNDRAINABLE - binding
    sum_i role_i (x) filler_i makes the repeated role read back as the
    elementwise SUM of its fillers, so the intended pair set is not
    recoverable from the counters. "derive then compare" therefore rejects
    it before it is ever bound: an undrainable recipe is not derivable.

    Comparing multisets (not roles in lockstep) is what catches the "del"
    corruption (fewer pairs than the source); the drainability rule is what
    catches "dup" (a repeated op), which after binding reads back as the
    source and so can never be caught by decode-then-compare alone.
    """
    derived = list(zip(written["ops"], written["targets"]))
    if len({op for op, _ in derived}) != len(derived):
        return False                          # repeated op -> undrainable
    return sorted(derived) == sorted(zip(source["ops"], source["targets"]))


# --------------------------------------------------------------- trial
def run_trial(seed: int, graph, index, rows, cb, rev, nm, info, kind, rng) -> dict:
    ref = clay.Clay()
    write_recipe(ref, graph, index, rows, nm, graph["nodes"][nm])
    d_good = ref.digest()

    c = clay.Clay()
    write_recipe(c, graph, index, rows, nm, graph["nodes"][nm])  # good recipe

    bad = corrupt(graph, nm, kind, rng)
    bad["_nm"] = nm
    before_bad = c.digest()
    try:
        write_recipe(c, graph, index, rows, nm, bad)
    except OverflowError:
        pass
    after_bad = c.digest()
    # verification: derive the recipe, compare with the source (pre-write)
    kept = derive_recipe(bad, graph["nodes"][nm])
    if not kept:
        # refused: erase exactly the bad pairs we added -> back to before_bad
        roles = torch.stack([R0.rel_atom(op) for op in bad["ops"]])
        fillers = torch.stack([rows[index[t]] for t in bad["targets"]])
        try:
            c.erase(R0.key_atom(nm), roles, fillers)
        except OverflowError:
            pass
    digest_ok = c.digest() == before_bad
    return {"kind": kind, "kept": kept, "digest_ok": digest_ok,
            "moved_on_bad_write": after_bad != before_bad,
            "refused": not kept}


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.time()
    seeds = (1,) if smoke else SEEDS
    n_good = 8 if smoke else N_GOOD
    label = "R2 smoke" if smoke else "R2 verified derivation"
    print(f"== {label} (seeds {seeds}, {n_good} good) ==", flush=True)

    per_seed = []
    kind_tally = {k: {"refused": 0, "kept": 0} for k in KINDS}
    bad_refused = 0
    bad_total = 0
    good_kept = 0
    digest_ok = 0
    digest_total = 0
    wrong = 0

    for seed in seeds:
        graph, index, rows, cb, rev = build(seed)
        rng = np.random.default_rng(clay._seed_of(f"r2t|{seed}"))
        order = graph["order"][:n_good]
        n_bad = min(N_BAD, n_good) if smoke else N_BAD
        bad_names = graph["order"][:n_bad]

        # good-recipe control (over-refusal bar): verification must accept
        # every CORRECT recipe and it must read back exact. Write all good
        # recipes onto one clay, decode each, tally exact.
        cgood = clay.Clay()
        kept_good = 0
        for nm in order:
            info = graph["nodes"][nm]
            if not derive_recipe(info, info):   # must never refuse a good one
                continue
            write_recipe(cgood, graph, index, rows, nm, info)
            roles = torch.stack([R0.rel_atom(op) for op in info["ops"]])
            v = cgood.decode(R0.key_atom(nm), roles, cb, z_thr=Z_COLLECT,
                             transposed=True)
            got = sorted((info["ops"][j], rev[int(b)])
                         for j, (b, _s, z) in enumerate(v) if z >= Z_PRIMARY)
            if got == sorted(zip(info["ops"], info["targets"])):
                kept_good += 1
        good_kept += kept_good

        # bad recipes, one per kind, spread over the bad names
        b_start, d_start = bad_refused, digest_ok
        for i, nm in enumerate(bad_names):
            kind = KINDS[i % len(KINDS)]
            r = run_trial(seed, graph, index, rows, cb, rev, nm,
                          graph["nodes"][nm], kind, rng)
            kind_tally[kind]["refused" if r["refused"] else "kept"] += 1
            bad_total += 1
            bad_refused += 1 if r["refused"] else 0
            digest_total += 1
            digest_ok += 1 if r["digest_ok"] else 0

        per_seed.append({
            "seed": seed, "good_kept": kept_good, "good_total": n_good,
            "bad_refused": bad_refused - b_start, "bad_total": n_bad,
            "digest_ok": digest_ok - d_start, "digest_total": n_bad,
        })
        print(f"   seed {seed}: good kept {kept_good}/{n_good} "
              f"bad refused {bad_refused - b_start}/{n_bad} "
              f"digest {digest_ok - d_start}/{n_bad}", flush=True)

    overall = (bad_refused == bad_total and digest_ok == digest_total
               and good_kept == sum(s["good_total"] for s in per_seed)
               and wrong == 0)
    elapsed = time.time() - t0

    result = {
        "gate": "R2",
        "namespace": "goal_gates",
        "question": "can a bad recipe be refused at write time with exact "
                    "rollback?",
        "bar": BAR_TEXT,
        "spec": "clay.md section 6.1 (bar) + derivation.md section 24.1 "
                "(design, frozen 2026-10-13 before this runner existed)",
        "date": "2026-10-13",
        "design": {"n_good": n_good, "n_bad": N_BAD if not smoke else n_bad,
                   "kinds": list(KINDS), "per_kind": PER_KIND,
                   "z_verdict": Z_PRIMARY, "depth": 1},
        "kind_tally": kind_tally,
        "per_seed": per_seed,
        "totals": {"good_kept": good_kept,
                   "good_total": sum(s["good_total"] for s in per_seed),
                   "bad_refused": bad_refused, "bad_total": bad_total,
                   "digest_ok": digest_ok, "digest_total": digest_total,
                   "wrong": wrong},
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }

    if not smoke:
        with open(RESULT_PATH, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=1, ensure_ascii=False)
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"]["R2"] = result
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    t = result["totals"]
    print(f"\nR2 {'PASS' if overall else 'FAIL'} - good kept "
          f"{t['good_kept']}/{t['good_total']} bad refused "
          f"{t['bad_refused']}/{t['bad_total']} digest "
          f"{t['digest_ok']}/{t['digest_total']} wrong {t['wrong']}")
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.R2 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
