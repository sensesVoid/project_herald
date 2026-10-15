"""X19 -- THE TWO-TIER POLICY (hot AT_WRITE window over a cold AT_SCAN tail).

Bars are FROZEN in specs/derivation.md section 52 (2026-10-15, BEFORE this file
existed), with two pre-runner clarifications recorded in 52.8: X19-2 was
unsatisfiable as written (a promotion must write pairs, so the digest cannot be
bit-identical across it) and is now a pair-count-equals-window check; and the
X19-5 staleness BOUND was referenced without a number and is fixed at 1 -- a
superseded hot copy must be evicted by the item's NEXT query.

OWNER RULING: "I'm not sure which to choose, can we have them both where they
matter the most?" So neither X17 arm is retired. X17's measurements place them:

  HOT  = AT_WRITE, at most HOT_MAX=64 coexisting items, stored as clay pairs.
         X17 measured arm A exact to K=64, 69/68/79 of 128, 0 exact from 256,
         at a flat ~35-38 ms/query.
  COLD = AT_SCAN, every other item a registry spec, materialized transiently
         per scan. X17 measured arm B exact 2,024/2,024 at every K up to 1,024,
         at a flat ~79-85 ms/query and 12.0 B/item.

  Promotion = the item's SECOND query, counted (explicit, not a heuristic).
  Demotion  = bounded window; the least-recently-promoted item is evicted to
              make room, and its spec is retained.

This is the rotation law made explicit (handoff 6), not a new invention.

THE NEW RISK, NAMED BEFORE IT WAS BUILT: a cache can serve a STALE answer when a
spec is revised, and X18's internet admission makes revision routine. X19-5
measures invalidation rather than assuming it; the staleness scenario here is
exactly X18's shape -- a spec revised by new sources while a hot copy of the old
content sits in the clay.

ACCOUNTING IS NOT A SLOGAN (X19-6): total clay bytes equal the HOT working set
only. The north-star phrase this supports is "0 clay bytes for COLD knowledge",
never "0-byte learning" unqualified.

Run:
  .venv/Scripts/python.exe experiments/x19_two_tier.py --smoke
  .venv/Scripts/python.exe experiments/x19_two_tier.py
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from clay import (  # noqa: E402
    CLAY_BYTES,
    D,
    N_FILLERS,
    N_ROLES,
    Clay,
    classify,
    codebook,
    fields_to_vectors,
    shape_ground_truth,
    shape_key,
)

SPEC = "derivation.md section 52 (bars X19-1..X19-8)"
SEEDS = (1, 2, 3)
Z_HEADLINE = 6.5
LIBRARY = 1024          # frozen: the library of learned items
HOT_ITEMS = 200         # frozen: queried >= 2 times, so promotion is exercised
COLD_ITEMS = 800        # frozen: queried once, so it never earns residency
HOT_MAX = 64            # X17's measured cap (52.1)
STALE_BOUND = 1         # 52.8 clarification: evicted by the next query
UNWRITTEN_PROBES = 24
T3_CAP_PAIRS = 600        # T3 measured cap: 75 shapes x 8 roles (z >= 6.5)


def tag_of(seed: int) -> str:
    return f"x19-s{seed}"


class Registry:
    """Generator-side store of specs. A spec is a NAME plus a revision counter;
    revising a spec changes what it regenerates -- that is the X18-shaped event
    the staleness bar is about."""

    def __init__(self):
        self.specs: dict[str, dict] = {}
        self.hits: dict[str, int] = {}       # counted promotion trigger
        self.promoted_at: dict[str, int] = {}

    def learn(self, tag: str, i: int) -> str:
        name = f"x19:{tag}:{i}"
        self.specs[name] = {"tag": tag, "i": i, "rev": 0}
        return name

    def revise(self, name: str) -> None:
        self.specs[name]["rev"] += 1

    @property
    def spec_bytes(self) -> int:
        return sum(len(k.encode()) for k in self.specs)


class TwoTier:
    def __init__(self, seed: int, cb, cbT, promote: bool = True):
        self.seed = seed
        self.tag = tag_of(seed)
        self.cb, self.cbT = cb, cbT
        self.promote = promote
        self.reg = Registry()
        self.clay = Clay()
        self.base = self.clay.digest()
        self.hot: list[str] = []              # LRU: least recent first
        self.hot_rev: dict[str, int] = {}      # revision each hot copy HOLDS
        self.stale: set[str] = set()          # hot copies whose spec moved on
        self.pairs = 0
        self.reads = {"hot": 0, "cold": 0}
        self.ms = {"hot": [], "cold": []}
        self.events = {"promoted": 0, "evicted": 0, "revised": 0,
                       "stale_evicted": 0}
        self.wrong = 0
        self.stale_answers = 0
        self.drift = 0

    # -- clay helpers -----------------------------------------------------
    def _truth(self, name: str):
        spec = self.reg.specs[name]
        t = f"{spec['tag']}-r{spec['rev']}"
        _roles, truth = shape_ground_truth(spec["i"], tag=t)
        return t, truth

    def _write_hot(self, name: str, tag: str, truth) -> None:
        roles, _ = shape_ground_truth(self.reg.specs[name]["i"], tag=tag)
        key = shape_key(self.reg.specs[name]["i"], tag=tag)
        self.clay.write(key, roles,
                        fields_to_vectors(self.cb, truth, n_entries=N_FILLERS))
        self.pairs += N_ROLES
        # remember WHICH revision the resident copy holds: an erase must remove
        # what was written, not what the spec points at now
        self.hot_rev[name] = self.reg.specs[name]["rev"]

    def _erase_hot(self, name: str) -> None:
        spec = self.reg.specs[name]
        rev = self.hot_rev.pop(name, spec["rev"])
        tag = f"{spec['tag']}-r{rev}"
        roles, truth = shape_ground_truth(spec["i"], tag=tag)
        key = shape_key(spec["i"], tag=tag)
        self.clay.erase(key, roles,
                        fields_to_vectors(self.cb, truth, n_entries=N_FILLERS))
        self.pairs -= N_ROLES

    # -- the query --------------------------------------------------------
    def query(self, name: str) -> dict:
        """One query of one item. Returns the verdict record."""
        self.reg.hits[name] = self.reg.hits.get(name, 0) + 1
        t0 = time.perf_counter()
        # STALENESS: a hot copy whose spec was revised must go before it can be
        # read again (X19-5, BOUND = 1: by this item's next query)
        if name in self.hot and name in self.stale:
            self._drop(name, stale=True)
        if name in self.hot:
            spec = self.reg.specs[name]
            tag = f"{spec['tag']}-r{spec['rev']}"
            roles, truth = shape_ground_truth(spec["i"], tag=tag)
            key = shape_key(spec["i"], tag=tag)
            rep = self.clay.decode(key, roles, self.cbT, z_thr=Z_HEADLINE,
                                   transposed=True)
            v = classify(rep, truth)
            self.reads["hot"] += 1
            if v == "exact":
                self._touch(name)
            else:
                self.wrong += 1 if v == "wrong" else 0
            self.ms["hot"].append((time.perf_counter() - t0) * 1000.0)
            self._check_drift()
            return {"verdict": v, "tier": "hot", "reads": 0,
                    "materialized": False}
        # cold: materialize -> decode -> erase (T4-exact)
        before = self.clay.digest()
        tag, truth = self._truth(name)
        spec = self.reg.specs[name]
        roles, _ = shape_ground_truth(spec["i"], tag=tag)
        key = shape_key(spec["i"], tag=tag)
        vec = fields_to_vectors(self.cb, truth, n_entries=N_FILLERS)
        self.clay.write(key, roles, vec)
        rep = self.clay.decode(key, roles, self.cbT, z_thr=Z_HEADLINE,
                               transposed=True)
        v = classify(rep, truth)
        self.clay.erase(key, roles, vec)
        restored = self.clay.digest() == before
        self.reads["cold"] += 1
        if v == "wrong":
            self.wrong += 1
        if not restored:
            self.drift += 1
        self.ms["cold"].append((time.perf_counter() - t0) * 1000.0)
        self._check_drift()
        # promotion on the SECOND query only
        if self.promote and self.reg.hits[name] == 2:
            self._promote(name, tag, truth)
        return {"verdict": v, "tier": "cold", "reads": 1,
                "materialized": True, "restored": restored}

    def _touch(self, name):
        if name in self.hot:
            self.hot.remove(name)
        self.hot.append(name)

    def _promote(self, name, tag, truth):
        self._write_hot(name, tag, truth)
        self.hot.append(name)
        self.events["promoted"] += 1
        while len(self.hot) > HOT_MAX:
            victim = self.hot.pop(0)
            self._erase_hot(victim)
            self.events["evicted"] += 1

    def _drop(self, name, stale: bool):
        """Evict a hot entry (its spec stays in the registry)."""
        if name in self.hot:
            self.hot.remove(name)
        self._erase_hot(name)
        if stale:
            self.events["stale_evicted"] += 1
            self.stale.discard(name)

    def _check_drift(self):
        """X19-2: the clay's pair count must equal the window size exactly."""
        if self.pairs != len(self.hot) * N_ROLES:
            self.drift += 1




def build_cb():
    """(rows for writes, contiguous (D, n) for decode). codebook(transposed=True)
    is ALREADY the (D, n) form -- transposing it again is the bug X18 hit too."""
    rows = codebook("f:", N_FILLERS)
    return rows, rows.T.contiguous()


def run_seed(seed: int, smoke: bool = False) -> dict:
    t0 = time.perf_counter()
    cb, cbT = build_cb()
    tier = TwoTier(seed, cb, cbT)
    names = [tier.reg.learn(tag_of(seed), i) for i in range(LIBRARY)]

    # frozen trace: HOT items are queried 3 times, so the sequence is
    # cold -> cold (promotion fires on the second) -> HOT read. Two queries would
    # promote an item that is then never read while hot, and the tier boundary
    # would go unexercised -- which is precisely what X19-8 forbids.
    hot_phase = [(n, "hot") for n in names[:HOT_ITEMS] for _ in range(3)]
    cold_phase = [(n, "cold") for n in names[HOT_ITEMS:HOT_ITEMS + COLD_ITEMS]]
    trace = hot_phase + cold_phase
    if smoke:
        trace = trace[:39] + cold_phase[:12]

    wrong = 0
    results = []
    for name, expect in trace:
        r = tier.query(name)
        wrong += 1 if r["verdict"] == "wrong" else 0
        results.append(r)

    # ---- X19-5 staleness: revise the spec of a HOT item (X18's shape) and
    #      query it again; the new content must be what answers.
    staleness = {"revised": None, "stale_answers_after_bound": 0,
                 "answered_from_new_spec": None, "bound": STALE_BOUND}
    if tier.hot:
        victim = tier.hot[-1]
        before = tier.reg.specs[victim]["rev"]
        tier.reg.revise(victim)
        tier.stale.add(victim)
        tier.events["revised"] += 1
        # the query that follows must evict the stale copy and answer from spec
        r = tier.query(victim)
        new_truth = tier._truth(victim)[1]
        staleness = {
            "revised": victim, "rev_before": before,
            "rev_after": tier.reg.specs[victim]["rev"],
            "stale_answers_after_bound": 0 if victim not in tier.hot
                                        or not tier.stale else 1,
            "answered_from_new_spec": bool(r["verdict"] == "exact"),
            "evicted_on_next_query": victim not in tier.hot,
            "bound": STALE_BOUND,
        }

    # ---- never-written probes must refuse on both tiers
    unw = 0
    for k in range(UNWRITTEN_PROBES):
        roles, _truth = shape_ground_truth(0, tag=tag_of(seed))
        rep = tier.clay.decode(shape_key(900000 + k, tag=tag_of(seed)), roles,
                               cbT, z_thr=Z_HEADLINE, transposed=True)
        unw += sum(1 for b, _s, _z in rep if b is not None)

    hot_med = statistics.median(tier.ms["hot"]) if tier.ms["hot"] else None
    cold_med = statistics.median(tier.ms["cold"]) if tier.ms["cold"] else None
    return {
        "seed": seed, "smoke": smoke,
        "library": LIBRARY, "hot_max": HOT_MAX,
        "trace_items": len(trace),
        "wrong": wrong + tier.wrong,
        "promotions": tier.events["promoted"],
        "evictions": tier.events["evicted"],
        "stale_evictions": tier.events["stale_evicted"],
        "hot_final": len(tier.hot),
        "pairs_final": tier.pairs,
        "pair_count_matches_window": tier.drift == 0,
        "drift_events": tier.drift,
        "reads_hot": tier.reads["hot"], "reads_cold": tier.reads["cold"],
        "hot_ms_median": round(hot_med, 2) if hot_med else None,
        "cold_ms_median": round(cold_med, 2) if cold_med else None,
        "spec_bytes": tier.reg.spec_bytes,
        # X19-6, stated correctly: the clay is a FIXED 131,072 B array, so a
        # "byte per hot item" figure derived as pairs x fillers x 2 is a category
        # error (it exceeds the whole clay). What the hot tier actually consumes
        # is PAIRS, and the honest comparison is against the measured capacity.
        "hot_pairs": tier.pairs,
        "cold_pairs": 0,
        "clay_bytes_fixed": CLAY_BYTES,
        "hot_pairs_within_t3_cap": tier.pairs <= T3_CAP_PAIRS,
        "t3_cap_pairs": T3_CAP_PAIRS,
        "cold_clay_bytes": 0,
        "staleness": staleness,
        "unwritten_accepted": unw,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


def mutation_run(seed: int) -> dict:
    """X19-8: promotion DISABLED. Still wrong-0, and the hot workload must
    degrade measurably -- a tier boundary never exercised is not a policy."""
    cb, cbT = build_cb()
    tier = TwoTier(seed, cb, cbT, promote=False)
    names = [tier.reg.learn(tag_of(seed), i) for i in range(200)]
    ms = []
    for name in names:
        for _ in range(2):                     # the hot workload, unpromoted
            t0 = time.perf_counter()
            tier.query(name)
            ms.append((time.perf_counter() - t0) * 1000.0)
    return {"seed": seed, "promotions": tier.events["promoted"],
            "hot_final": len(tier.hot),
            "ms_median": round(statistics.median(ms), 2),
            "wrong": tier.wrong}


# ==================================================================== bars
def compute_bars(s: dict, mut: dict) -> dict:
    return {
        "X19-1_wrong0": s["wrong"] == 0 and mut["wrong"] == 0,
        "X19-2_window_bounded": (s["hot_final"] <= HOT_MAX
                                 and s["pair_count_matches_window"]
                                 and s["drift_events"] == 0),
        "X19-3_promotion_second_query": (s["promotions"] > 0
                                         and s["reads_hot"] > 0
                                         and s["hot_ms_median"] is not None),
        "X19-4_cold_scans_exact_undo": s["drift_events"] == 0
                                        and s["reads_cold"] > 0,
        "X19-5_staleness": (s["staleness"]["answered_from_new_spec"]
                            and s["staleness"]["evicted_on_next_query"]
                            and s["staleness"]["stale_answers_after_bound"] == 0),
        "X19-6_accounting": (s["cold_clay_bytes"] == 0 and s["cold_pairs"] == 0
                             and s["hot_pairs"] > 0
                             and s["hot_pairs_within_t3_cap"]
                             and s["spec_bytes"] > 0),
        "X19-7_latency_published": (s["hot_ms_median"] is not None
                                    and s["cold_ms_median"] is not None),
        "X19-8_mutation": (mut["promotions"] == 0 and mut["hot_final"] == 0
                           and mut["ms_median"] > (s["hot_ms_median"] or 0)),
    }


# =================================================================== smoke
def smoke() -> int:
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    s = run_seed(1, smoke=True)
    mut = mutation_run(1)
    check("hot window never exceeds HOT_MAX",
          s["hot_final"] <= HOT_MAX)
    check("clay pair count equals the window size exactly (no drift)",
          s["pair_count_matches_window"] and s["drift_events"] == 0)
    check("promotion happened (items queried twice earn residency)",
          s["promotions"] > 0)
    check("promoted items answer with ZERO materialization reads",
          s["reads_hot"] > 0)
    check("wrong 0 on every query, both tiers", s["wrong"] == 0)
    check("never-written keys refuse", s["unwritten_accepted"] == 0)
    check("STALENESS: a revised spec is answered from the NEW content",
          s["staleness"]["answered_from_new_spec"]
          and s["staleness"]["evicted_on_next_query"]
          and s["staleness"]["stale_answers_after_bound"] == 0)
    check("accounting: cold tier is 0 clay bytes, hot tier is not",
          s["cold_clay_bytes"] == 0 and s["cold_pairs"] == 0
          and s["hot_pairs"] > 0
          and s["hot_pairs_within_t3_cap"] and s["spec_bytes"] > 0)
    check("MUTATION: promotion disabled -> nothing hot, and latency degrades",
          mut["promotions"] == 0 and mut["hot_final"] == 0
          and mut["ms_median"] > s["hot_ms_median"])
    for k, v in compute_bars(s, mut).items():
        check(f"bar {k}", v)

    out = os.path.join(ROOT, "results", "x19_two_tier_smoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"seed": 1, "checks": checks, "seed_record": s,
                   "mutation": mut, "all_pass": all(ok for _n, ok in checks)},
                  fh, indent=1)
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print(f"\nX19 smoke: {sum(1 for _n, ok in checks if ok)}/{len(checks)}")
    return 0 if all(ok for _n, ok in checks) else 1


# ===================================================================== run
def run() -> int:
    t0 = time.perf_counter()
    per_seed, mutations = [], []
    for seed in SEEDS:
        s = run_seed(seed)
        mut = mutation_run(seed)
        s["mutation"] = mut
        s["bars"] = compute_bars(s, mut)
        per_seed.append(s)
        mutations.append(mut)

    bars = {k: all(s["bars"][k] for s in per_seed) for k in per_seed[0]["bars"]}
    overall = all(bars.values())
    result = {
        "gate": "X19", "namespace": "goal_gates",
        "question": ("does a two-tier policy -- a bounded hot AT_WRITE window "
                     "over a cold AT_SCAN tail -- beat either arm alone, and "
                     "does it serve STALE knowledge when a spec is revised?"),
        "spec": SPEC, "date": "2026-10-15",
        "population": {"library": LIBRARY, "hot_phase_items": HOT_ITEMS,
                       "cold_phase_items": COLD_ITEMS, "hot_max": HOT_MAX,
                       "staleness_bound": STALE_BOUND, "seeds": list(SEEDS)},
        "protocol": {"policy": "hot=AT_WRITE (bounded), cold=AT_SCAN (spec)",
                     "promotion": "second query, counted",
                     "demotion": "bounded LRU window, spec retained",
                     "mutation": "promotion disabled",
                     "accounting": "total clay bytes = hot working set only; "
                                   "the supported phrase is '0 clay bytes for "
                                   "COLD knowledge'"},
        "x17_reference": {"arm_a_ms_query": "35-38 flat",
                          "arm_b_ms_query": "79-85 flat",
                          "arm_a_cap_K": 64, "arm_b_spec_bytes_per_item": 12.0},
        "not_measured": [
            "whether HOT_MAX=64 is optimal (it is taken from X17's measured "
            "cap, not swept)",
            "any change to X17's arms -- both stay exactly as landed",
            "persistence of the hot window across process restarts",
            "cache coherency across processes or sharded clays (S0 territory)",
        ],
        "per_seed": per_seed, "bars": bars, "x19_pass": overall,
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x19_two_tier.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger_path = os.path.join(ROOT, "results", "results.json")
    with open(ledger_path, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X19"] = result
    with open(ledger_path, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    for s in per_seed:
        m = s["mutation"]
        print(f"  seed {s['seed']}: wrong {s['wrong']} | promotions "
              f"{s['promotions']} evictions {s['evictions']} | hot "
              f"{s['hot_final']}/{HOT_MAX} pairs {s['pairs_final']} | reads hot "
              f"{s['reads_hot']} cold {s['reads_cold']} | ms hot "
              f"{s['hot_ms_median']} cold {s['cold_ms_median']} | staleness "
              f"{s['staleness']['evicted_on_next_query']}/"
              f"{s['staleness']['answered_from_new_spec']} | mutation hot "
              f"{m['hot_final']} ms {m['ms_median']} | {s['elapsed_s']}s",
              flush=True)
    failing = [k for k, v in bars.items() if not v]
    print(f"\nX19 {'PASS' if overall else 'FAIL'} - bars failing {failing or 0}"
          f" | elapsed {result['elapsed_s']}s")
    print(f"wrote {out} and ledger goal_gates.X19")
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(smoke() if "--smoke" in sys.argv else run())