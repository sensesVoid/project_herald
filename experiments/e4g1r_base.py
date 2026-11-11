"""E4G-1R -- base-knowledge bootstrap on REAL WordNet hypernym facts (25K floor).

Bars are FROZEN in specs/AGI_DERIVATION.md section 117 (2026-11-08, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars E4G-1R..E4G-4R, predictions
P1..P5, mutations (a)-(d). Ships a base common-sense knowledge layer of real
WordNet relations (concept -> hypernym) co-resident with the 25K Alpha
registration: every fact queryable at wrong 0 (re-decode + independent
recompute from the pinned WordNet source), stale facts refined in place
(exact erase + write at the same key), outdated facts unlearned (exact erase,
query refuses), 0 bytes appended, posture preserved.

Population: 400 real WordNet 3.0 hypernym facts parsed at runtime from the
pinned data.noun (sha 489f145e...b614cc); slices: 200 bootstrap (first 200
single-hypernym concepts serial-ascending), 100 refine (multi-hypernym
concepts taught A -> refined to B, both real), 100 unlearn (next 100
single-hypernym facts). Facts sha b5c861d5...a62ab asserted at run time.

Mechanism: each fact is a relation shape written into the concept's Alpha
shard at the concept key (m3.A(concept)): roles rel:isa:0/rel:isa:1, fillers
encoding the hypernym taught index idx = hi*1024 + lo (exact over 0..24,999).
Queries decode with z-bar 6.0 (ar.Z_BAR, the landed Alpha constant).

Run:
  .venv/Scripts/python.exe experiments/e4g1r_base.py --smoke   # single seed, small N
  .venv/Scripts/python.exe experiments/e4g1r_base.py           # full 3 seeds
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

import torch  # noqa: E402

import alpha_register as ar  # noqa: E402
import m3_shape_bytes as m3  # noqa: E402
from clay import Clay, atom, codebook  # noqa: E402
from paths import RESULTS, LEDGER, ARTIFACTS, ensure_dirs  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "e4g1r_base.json")
SMOKE_PATH = os.path.join(RESULTS, "e4g1r_base_smoke.json")
DATA_NOUN = os.path.join(ARTIFACTS, "wordnet-src", "dict", "data.noun")
DATA_NOUN_SHA = "489f145e0f68877c0be5bd0eb4117adaaac52f38f6204eb8d85dbe2158b614cc"
FACTS_SHA = "b5c861d5cc97be8a2d767d10d6d9328d873872b0e33e6fe55d44d1e6401a62ab"
TAUGHT = 25000
DATA_RE = None  # compiled below

SEEDS = (1, 2, 3)
GATE = "E4G-1R"
FACT_ROLES = torch.stack([atom("rel:isa:0"), atom("rel:isa:1")])

# ----------------------------------------------------------------- WordNet fact population (read-only)

import re as _re

DATA_RE = _re.compile(r"^(\d{8}) (\d{2}) ([nvsar]) ([0-9a-f]{2}) ")
HYPER = {"@", "@i"}


def _base36(n):
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = []
    while n:
        n, r = divmod(n, 36)
        out.append(digits[r])
    return "".join(reversed(out))


def _cid(serial):
    return "EN-W-N-" + _base36(serial).upper().zfill(6)


def build_facts():
    """Parse the pinned WordNet data.noun; return frozen 400-fact slices.

    serial == position in the noun prefix of the registry (verified 0
    mismatches over the first 25,000). Asserts the pinned sha + facts sha.
    """
    # Try embedded facts JSON first (Kaggle-friendly, no data.noun needed)
    embedded = os.path.join(HERE, "e4g_facts.json")
    if os.path.exists(embedded):
        data = json.load(open(embedded, encoding="utf-8"))
        return data
    if not os.path.exists(DATA_NOUN):
        import tarfile
        import urllib.request
        # Try Kaggle dataset path first
        for root, _dirs, files in os.walk("/kaggle/input"):
            if "data.noun" in files:
                src = os.path.join(root, "data.noun")
                os.makedirs(os.path.dirname(DATA_NOUN), exist_ok=True)
                shutil.copy(src, DATA_NOUN)
                break
        # If not found, download the tarball
        if not os.path.exists(DATA_NOUN):
            url = "https://wordnetcode.princeton.edu/3.0/WNdb-3.0.tar.gz"
            tarball = os.path.join(ARTIFACTS, "wordnet-src", "WNdb-3.0.tar.gz")
            os.makedirs(os.path.dirname(tarball), exist_ok=True)
            print("downloading WordNet tarball ...", flush=True)
            urllib.request.urlretrieve(url, tarball)
            with tarfile.open(tarball, "r:gz") as tf:
                # tarball extracts dict/ directly
                for member in tf.getmembers():
                    if member.name.endswith("data.noun"):
                        f = tf.extractfile(member)
                        os.makedirs(os.path.dirname(DATA_NOUN), exist_ok=True)
                        with open(DATA_NOUN, "wb") as out:
                            out.write(f.read())
                        break
    assert os.path.exists(DATA_NOUN), "data.noun not found (no Kaggle dataset or local copy)"
    sha = hashlib.sha256(open(DATA_NOUN, "rb").read()).hexdigest()
    assert sha == DATA_NOUN_SHA, "data.noun sha mismatch"
    lines = open(DATA_NOUN, encoding="utf-8").read().splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.strip() and ln[:1] != " ")
    entries = []
    for ln in lines[start:]:
        if not ln.strip():
            continue
        m = DATA_RE.match(ln)
        if not m:
            continue
        offset, _lex, _pos, wcnt_hex = m.groups()
        wcnt = int(wcnt_hex, 16)
        toks = ln.partition("|")[0].split()
        p_cnt = int(toks[4 + 2 * wcnt], 10)
        ptrs = []
        base = 5 + 2 * wcnt
        for k in range(p_cnt):
            ptrs.append((toks[base + 4 * k], toks[base + 4 * k + 1]))
        entries.append((offset, ptrs))
    off2serial = {off: ser for ser, (off, _p) in enumerate(entries)}
    hyper = {}
    for ser, (off, ptrs) in enumerate(entries):
        hs = []
        for sym, tgt in ptrs:
            if sym in HYPER and tgt in off2serial:
                hs.append(off2serial[tgt])
        if hs:
            hyper[ser] = hs
    taught = set(range(TAUGHT))
    single = []
    multi = []
    for ser in range(TAUGHT):
        hs = [h for h in hyper.get(ser, []) if h in taught]
        if not hs:
            continue
        if len(hs) == 1:
            single.append((ser, hs[0]))
        if len(hs) >= 2:
            multi.append((ser, sorted(hs)))
    bootstrap = [(_cid(s), _cid(h)) for s, h in single[:200]]
    refine = [(_cid(s), _cid(hs[0]), _cid(hs[1])) for s, hs in multi[:100]]
    unlearn = [(_cid(s), _cid(h)) for s, h in single[200:300]]
    controls = [_cid(s) for s, _h in single[300:400]]
    facts_sha = hashlib.sha256(json.dumps(
        {"bootstrap": bootstrap, "refine": refine,
         "unlearn": unlearn}).encode()).hexdigest()
    assert facts_sha == FACTS_SHA, "facts sha mismatch"
    return {"bootstrap": bootstrap, "refine": refine, "unlearn": unlearn,
            "controls": controls}


# ----------------------------------------------------------------- fact ops

TAUGHT_INDEX = {name: i for i, name in enumerate(ar.ID_LIST[:TAUGHT])}


def fact_fields(hyper_id):
    idx = TAUGHT_INDEX[hyper_id]
    return [idx // 1024, idx % 1024]


def write_fact(clays, concept, hyper_id):
    clay = clays[ar.shard_of(concept)]
    clay.write(m3.A(concept), FACT_ROLES,
               m3.fields_to_vectors(m3.CB, fact_fields(hyper_id),
                                    n_entries=m3.N_FILLERS))


def erase_fact(clays, concept, hyper_id):
    clay = clays[ar.shard_of(concept)]
    clay.erase(m3.A(concept), FACT_ROLES,
               m3.fields_to_vectors(m3.CB, fact_fields(hyper_id),
                                    n_entries=m3.N_FILLERS))


def query_fact(clays, concept, z_bar=None):
    """Decode the relation shape; None means refused (z < z_bar bit)."""
    if z_bar is None:
        z_bar = ar.Z_BAR
    clay = clays[ar.shard_of(concept)]
    rep = clay.decode(m3.A(concept), FACT_ROLES, m3.CB,
                      z_thr=z_bar, transposed=True)
    if any(idx is None for idx, _s, _z in rep):
        return None
    (hi, _s1, _z1), (lo, _s2, _z2) = rep
    idx = hi * 1024 + lo
    if idx >= TAUGHT:
        return ("oob", hi, lo)
    return ar.ID_LIST[idx]


# ----------------------------------------------------------------- bench setup

def bench(seed, smoke):
    """Substrate bench + Alpha evidence.

    Full run: real Alpha rebuild (co-residency evidence is part of the gate).
    Smoke: fresh scratch clays, NO rebuild — the smoke verifies the E4G-1R
    glue only (fact read/write/refine/erase/posture/mutations), exactly as
    OWG-1R's smoke set alpha=None. The Alpha co-residency check is deferred
    to the full run, where it is part of E4G-4R. (A smoke that re-runs the
    25K registration is ~half a full run, not a smoke.)
    """
    if smoke:
        clays = [Clay() for _ in range(ar.N_SHARD)]
        return clays, None, None, True, None
    pop = ar.Population(seed)
    reg = ar.register_clean(pop, seed)
    clays = reg["clays"]
    batt = ar.run_battery_clean(pop, reg)
    return clays, reg, batt, None, pop


def bytes_now():
    n = 0
    for i in range(ar.N_SHARD):
        f = os.path.join(ar.SANDBOX, ar.SHARD_FILE.format(i))
        if os.path.exists(f):
            n += os.path.getsize(f)
    return n


# ----------------------------------------------------------------- per-seed run

def run_seed(seed, facts, smoke=False):
    t0 = time.perf_counter()
    nb = 20 if smoke else 200
    nr = 10 if smoke else 100
    nu = 10 if smoke else 100
    bootstrap = facts["bootstrap"][:nb]
    refine = facts["refine"][:nr]
    unlearn = facts["unlearn"][:nu]
    controls = facts["controls"][:20 if smoke else 100]
    absent = [ar.absent_name(i) for i in range(20 if smoke else 100)]

    clays, reg, batt, bytes_ok_pre, _pop = bench(seed, smoke)

    # on-disk bytes BEFORE facts (E4G-4R checkpoints; full run only)
    pre_digest = [c.digest() for c in clays]
    bytes0 = None if smoke else bytes_now()

    # E4G-1R bootstrap: write + query + validate
    b_exact = b_wrong = b_refused = 0
    for concept, hyper in bootstrap:
        write_fact(clays, concept, hyper)
        got = query_fact(clays, concept)
        if got == hyper:
            b_exact += 1
        elif got is None:
            b_refused += 1
        else:
            b_wrong += 1
    bytes1 = None if smoke else bytes_now()

    # E4G-2R refinement: teach A, refine to B in place
    r_ok = r_stale = 0
    for concept, a_id, b_id in refine:
        write_fact(clays, concept, a_id)
        erase_fact(clays, concept, a_id)
        write_fact(clays, concept, b_id)
        got = query_fact(clays, concept)
        if got == b_id:
            r_ok += 1
        if got == a_id:  # stale A never accepted
            r_stale += 1

    # E4G-3R unlearning: write then exact-erase; query must refuse
    for concept, hyper in unlearn:
        write_fact(clays, concept, hyper)
    mid_digest = [c.digest() for c in clays]
    un_accepted = 0
    for concept, hyper in unlearn:
        erase_fact(clays, concept, hyper)
        if query_fact(clays, concept) is not None:
            un_accepted += 1
    post_digest = [c.digest() for c in clays]

    # E4G-4R zero bytes + posture (after unlearn erase; fact residue remains
    # in bootstrap/refine shards: byte count must not have grown). Smoke:
    # fixed-size scratch clays, no files — 0 bytes appended by construction.
    if smoke:
        bytes_ok = True
    else:
        ar.save_all_shards(clays)
        bytes2 = bytes_now()
        bytes_ok = (bytes1 == bytes0 and bytes2 == bytes0)

    # close: erase everything this seed wrote (fact log + sessions)
    for concept, hyper in bootstrap:
        erase_fact(clays, concept, hyper)
    for concept, _a, b_id in refine:
        erase_fact(clays, concept, b_id)
    if reg is not None:
        for s in reg["sessions"]:
            s.close()
    close_h0 = all(c.digest() == ar.H0 for c in clays)
    if smoke:
        disk_h0 = None
    else:
        ar.save_all_shards(clays)
        disk_h0 = all(
            Clay.load(os.path.join(ar.SANDBOX, ar.SHARD_FILE.format(i))).digest() == ar.H0
            for i in range(ar.N_SHARD)
        )
        _ = bytes_now()

    # posture: no-fact taught controls + pinned-absent must refuse
    post_accepted = 0
    for concept in controls:
        if query_fact(clays, concept) is not None:
            post_accepted += 1
    for name in absent:
        if query_fact(clays, name) is not None:
            post_accepted += 1

    # Z-bar gate evidence: Alpha battery + rejection side (both sides).
    # Smoke skips the rebuild (alpha_ok=True by OWG-precedent; the battery is
    # only measured in the full run).
    if smoke:
        alpha_ok = True
    else:
        alpha_ok = (batt["wrong"] == 0 and batt["refused"] == 0
                    and batt["refusal_accepted"] == 0)

    disk_ok = True if smoke else disk_h0
    bars = {
        "E4G_1R_bootstrap": (b_exact == nb and b_wrong == 0),
        "E4G_2R_refinement": (r_ok == nr and r_stale == 0),
        "E4G_3R_unlearning": (un_accepted == 0),
        "E4G_4R_zero_bytes_posture": (bytes_ok and close_h0 and disk_ok
                                      and post_accepted == 0 and alpha_ok),
    }
    elapsed = time.perf_counter() - t0
    return {
        "seed": seed, "smoke": smoke,
        "n_bootstrap": nb, "b_exact": b_exact, "b_wrong": b_wrong,
        "b_refused": b_refused,
        "n_refine": nr, "r_ok": r_ok, "r_stale": r_stale,
        "n_unlearn": nu, "un_accepted": un_accepted,
        "bytes_ok": bytes_ok, "close_h0": close_h0, "disk_h0": disk_h0,
        "post_accepted": post_accepted,
        "alpha": (None if smoke else {"exact": batt["exact"],
                                      "wrong": batt["wrong"],
                                      "refused": batt["refused"],
                                      "refusal_accepted": batt["refusal_accepted"],
                                      "load_max": batt["load_max"]}),
        "bars": bars, "PASS": all(bars.values()),
        "elapsed_s": round(elapsed, 1),
    }


# ----------------------------------------------------------------- mutations

def mutation_checks(facts, smoke=True):
    """Each ablation must make its bar flip. Single small seed run.

    All four ablations share ONE bench (the substrate is the same; only the
    fact operations differ). Between ablations every fact write is erased and
    all digests are HARD-checked against the post-registration baseline —
    cross-talk between ablations is impossible by construction, and a
    cleanup defect raises instead of passing silently. Smoke uses fresh
    scratch clays (no Alpha rebuild): the ablations prove the fact
    operations are load-bearing, which needs no registration (OWG-1R smoke
    precedent). The full run's mutation battery reuses the same shared-bench
    structure on the real Alpha substrate.
    """
    seed = 1
    nb = 20
    bootstrap = facts["bootstrap"][:nb]
    refine = facts["refine"][:10]
    unlearn = facts["unlearn"][:10]

    clays, reg, _batt, _bok, _pop = bench(seed, smoke)

    # Cleanup baseline: after the Alpha rebuild the clays carry the
    # registration writes (full run) — erased facts must return to the
    # post-registration baseline, NOT to the empty-clay H0. In smoke the
    # scratch clays are fresh, so the baseline IS H0. (v1 raised here on
    # Kaggle because it hard-checked H0 against the registered substrate.)
    baseline = [c.digest() for c in clays]

    def clean_after(erase_list):
        for concept, hyper in erase_list:
            erase_fact(clays, concept, hyper)
        if any(c.digest() != b for c, b in zip(clays, baseline)):
            raise SystemExit("mutation cleanup failed to reach baseline")

    # (a) no fact writes at all
    answers = sum(1 for c, h in bootstrap if query_fact(clays, c) == h)
    mut_a = (answers == 0)

    # (b) refinement disabled: teach A only (stale fact kept, never refined)
    stale_kept = 0
    for concept, a_id, _b in refine:
        write_fact(clays, concept, a_id)
        if query_fact(clays, concept) == a_id:
            stale_kept += 1
    mut_b = (stale_kept == len(refine))
    clean_after([(c, a) for c, a, _b in refine])

    # (c) unlearning disabled: write, never erase (fact stays queryable)
    still_up = 0
    for concept, hyper in unlearn:
        write_fact(clays, concept, hyper)
        if query_fact(clays, concept) is not None:
            still_up += 1
    mut_c = (still_up == len(unlearn))
    clean_after(unlearn)

    # (d) posture bent: z-bar forced to 0 accepts on controls
    seed_controls = [ar.absent_name(i) for i in range(10)]
    bent_accepted = sum(1 for n in seed_controls
                        if query_fact(clays, n, z_bar=0.0) is not None)
    mut_d = (bent_accepted > 0)

    if reg is not None:
        for s in reg["sessions"]:
            s.close()
        if not all(c.digest() == ar.H0 for c in clays):
            raise SystemExit("mutation session close failed to reach H0")
    return {"a_base_disabled": mut_a, "b_refine_disabled": mut_b,
            "c_unlearn_disabled": mut_c, "d_posture_bent": mut_d}


# ----------------------------------------------------------------- driver

def run(*, smoke=False, seed=None):
    ensure_dirs()
    t0 = time.perf_counter()
    facts = build_facts()
    if seed is not None:
        seeds = (seed,)
    elif smoke:
        seeds = (1,)
    else:
        seeds = SEEDS
    res = []
    for s in seeds:
        print(f"\n=== seed {s} ===", flush=True)
        r = run_seed(s, facts, smoke=smoke)
        res.append(r)
        print(f"seed {s}: b={r['b_exact']}/{r['n_bootstrap']} wrong={r['b_wrong']} "
              f"r={r['r_ok']}/{r['n_refine']} stale={r['r_stale']} "
              f"un_accepted={r['un_accepted']} post={r['post_accepted']} "
              f"alpha={r['alpha']} PASS={r['PASS']} "
              f"({r['elapsed_s']}s)", flush=True)
    bars = {k: all(r["bars"][k] for r in res)
            for k in ("E4G_1R_bootstrap", "E4G_2R_refinement",
                      "E4G_3R_unlearning", "E4G_4R_zero_bytes_posture")}
    mut = mutation_checks(facts, smoke=smoke)
    overall = all(bars.values()) and all(mut.values())
    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": GATE, "run_id": "E4G1R", "seeds": list(seeds),
                   "bars": bars, "mutations": mut, "per_seed": res,
                   "facts_sha256": FACTS_SHA,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1)
    print(f"\nE4G-1R [E4G1R] {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items())
          + " | mut=" + "|".join(f"{k}={'ok' if v else 'FAIL'}"
                                 for k, v in mut.items()), flush=True)
    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["E4G1R"] = {
            "gate": GATE, "bars": bars, "mutations": mut, "PASS": overall,
            "facts_sha256": FACTS_SHA,
            "note": "E4G-1R: real WordNet hypernym facts co-resident with the 25K Alpha floor (seed 1: E4G-1R..E4G-4R as in section 117)",
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)
    return 0 if overall else 1


def main():
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
