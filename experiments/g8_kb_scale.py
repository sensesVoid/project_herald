"""G8 -- KB scaling to 10^6 concepts (goal.md section 10, the scale half).

Pre-registration: the BAR lives in goal.md section 10 / PLAN section 3 and
the DESIGN is frozen in derivation.md section 21 (2026-10-12), written
BEFORE this file existed.

Gate: does the operating cycle -- generate -> write -> use -> erase ->
regenerate (PLAN section 0.4) -- stay fast and constant-active-memory as
the knowledge base grows 10^2 -> 10^6? G-R7 closed the active-memory half
at K <= 15,360; this is the unattempted 10^6 scale half.

Bars (derivation.md section 21, copied here so the run cannot negotiate):
    1  wrong = 0 at every (seed, scale); queries are a disclosed
       deterministic sample of 200 per (seed, scale) (latency statistic,
       K1/G7 precedent), full-population exactness is the carried W0/T3
       anchor.
    2  flatness: max/min median per-query latency across the five scales
       <= 1.5x, per seed (house bar).
    3  budget: median per-query latency <= 100 ms at every scale on every
       seed (G7 budget).
    4  active memory: substrate bytes IDENTICAL (131,072) at every K; no
       per-K structure held in RAM.
PASS = bars 1-4. Generator-storage ratio REPORTED with the 0.2 caveat,
not barred (G6 precedent). The superposition route is NOT run
(design-rejected); its cost is published as arithmetic from measured
per-write/per-decode times x 10^6, so PLAN 0.3's prediction is checked.

Design frozen in derivation.md section 21 (copied here):
    scales   K in {100, 1,000, 10,000, 100,000, 1,000,000}. Concepts are
             synthetic names concept-%07d; content = 9-field recipe (W0
             profile), fields = content(j, 9, 1024, tag "s10-s{seed}"),
             key = atom("key:"+name).
    cycle    per query: draw j in [0, K) from a deterministic RNG
             (seed_of "s10-q:{seed}:{K}"); regenerate key + fields (O(1));
             write into the clay (resident 50 + 1 = 51 shapes = 459
             pairs, under the 600-pair z-6.5 cap); decode at z_thr 0.0;
             classify offline at 6.5; erase by name. Timed whole cycle.
    resident 50 shapes per (seed, scale), deterministic seeded sample
             (seed_of "s10-res:{seed}:{K}"), written once before timing.
    seeds    1, 2, 3 (payload streams); 200 queries per (seed, scale).

House pattern: main() writes results/g8_kb_scale.json, updates the ledger
under goal_gates.G8, prints, exits 0 on PASS / 1 on FAIL. Smoke is
diagnostic only and exits 0.

Run:
  .venv/Scripts/python.exe experiments/g8_kb_scale.py --smoke   # ~15 s
  .venv/Scripts/python.exe experiments/g8_kb_scale.py           # ~7 min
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

import torch  # noqa: E402

from paths import RESULTS, LEDGER, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    CLAY_BYTES,
    D,
    N_FILLERS,
    Clay,
    atom,
    codebook,
    content,
    fields_to_vectors,
    roles_vector,
    _seed_of,
)

RESULT_PATH = os.path.join(RESULTS, "g8_kb_scale.json")

# -- frozen constants (derivation.md section 21, copied verbatim) ------------
SEEDS = (1, 2, 3)
SCALES = (100, 1_000, 10_000, 100_000, 1_000_000)
N_RESIDENT = 50                # working set written before timing
N_QUERIES = 200                # per (seed, scale)
N_FIELDS = 9                   # W0 recipe profile: 3 pairs x 3 fields
Z_VERDICT = 6.5
BUDGET_MS = 100.0
FLAT_BAR = 1.5
NAME_FMT = "concept-%07d"
SMOKE_SCALES = (100, 1_000)
SMOKE_QUERIES = 40

BAR_TEXT = ("wrong 0 at every (seed, scale) · flatness max/min median "
            "across scales <= 1.5x per seed · median <= 100 ms at every "
            "scale · substrate bytes identical 131,072 at every K "
            "(derivation section 21)")

_roles_v = None
_cb_T = None


def get_setup():
    global _roles_v, _cb_T
    if _roles_v is None:
        _roles_v = roles_vector("role:", N_FIELDS)
        _cb_T = codebook("f:", N_FILLERS, transposed=True)
    return _roles_v, _cb_T


def name_of(j: int) -> str:
    return NAME_FMT % j


def classify_offline(reported, truth, thr: float = Z_VERDICT) -> str:
    for _, _, z in reported:
        if z < thr:
            return "refused"
    idx = [j for j, _, _ in reported]
    return "exact" if idx == list(truth) else "wrong"


def _sample(pop: int, n: int, tag: str) -> list[int]:
    g = torch.Generator().manual_seed(_seed_of(tag))
    idx = torch.randperm(pop, generator=g)[:n]
    return sorted(int(i) for i in idx)


# -- one (seed, scale) point -------------------------------------------------

def run_point(seed: int, k: int, *, n_queries: int) -> dict:
    roles_v, cb_T = get_setup()
    tag = f"s10-s{seed}"
    clay = Clay()

    def entry(j: int):
        """(key, fillers, truth) regenerated O(1) from the concept index."""
        key = atom("key:" + name_of(j))
        truth = content(j, N_FIELDS, N_FILLERS, tag=tag)
        fillers = fields_to_vectors(cb_T, truth, n_entries=N_FILLERS)
        return key, fillers, truth

    # -- resident working set, written once before timing -------------------
    resident = _sample(k, min(N_RESIDENT, k), f"s10-res:{seed}:{k}")
    resident_set = set(resident)
    write_refused = 0
    for j in resident:
        key, fillers, _ = entry(j)
        try:
            clay.write(key, roles_v, fillers)
        except OverflowError:
            write_refused += 1

    # -- timed query cycle --------------------------------------------------
    gen = torch.Generator().manual_seed(_seed_of(f"s10-q:{seed}:{k}"))
    query_js = [int(i) for i in
                torch.randint(0, k, (n_queries,), generator=gen).tolist()]

    counts = {"exact": 0, "refused": 0, "wrong": 0}
    wrong_detail = []
    times_ms = []
    for j in query_js:
        t0 = time.perf_counter()
        key, fillers, truth = entry(j)                 # regenerate (O(1))
        clay.write(key, roles_v, fillers)              # write
        reported = clay.decode(key, roles_v, cb_T,
                               z_thr=0.0, transposed=True)   # use
        clay.erase(key, roles_v, fillers)              # erase by name
        times_ms.append((time.perf_counter() - t0) * 1000.0)

        verdict = classify_offline(reported, truth)
        counts[verdict] += 1
        if verdict == "wrong" and len(wrong_detail) < 5:
            wrong_detail.append({"j": j, "got": [i for i, _, _ in reported],
                                 "truth": truth})

    # erase must return the clay to the resident-only digest
    post_digest = clay.digest()
    check = Clay()
    for j in resident:
        key, fillers, _ = entry(j)
        check.write(key, roles_v, fillers)
    resident_digest = check.digest()

    times_ms.sort()
    p50 = statistics.median(times_ms)
    p90 = times_ms[int(0.9 * (len(times_ms) - 1))]

    return {
        "seed": seed, "K": k,
        "queries": len(query_js),
        "sampled": len(query_js) < k,
        "resident": len(resident),
        "resident_overlap_with_queries":
            len(resident_set.intersection(query_js)),
        "exact": counts["exact"], "refused": counts["refused"],
        "wrong": counts["wrong"], "wrong_detail": wrong_detail,
        "write_refused": write_refused,
        "p50_ms": round(p50, 3), "p90_ms": round(p90, 3),
        "min_ms": round(times_ms[0], 3), "max_ms": round(times_ms[-1], 3),
        "mean_ms": round(sum(times_ms) / len(times_ms), 3),
        "erase_restored_digest": post_digest == resident_digest,
        "substrate_bytes": clay.M.numpy().nbytes,
        "PASS": (counts["wrong"] == 0 and not write_refused
                 and post_digest == resident_digest
                 and clay.M.numpy().nbytes == CLAY_BYTES),
    }


# -- driver ------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    t_start = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    scales = SMOKE_SCALES if smoke else SCALES
    n_q = SMOKE_QUERIES if smoke else N_QUERIES
    label = "G8 smoke" if smoke else "G8 KB scaling to 10^6"
    print(f"== {label} (K in {scales}, {n_q} queries/point, budget "
          f"{BUDGET_MS} ms, flatness bar {FLAT_BAR}x, z {Z_VERDICT}) ==",
          flush=True)

    points = []
    for seed in seeds:
        for k in scales:
            r = run_point(seed, k, n_queries=n_q)
            points.append(r)
            print(f"   seed {seed} K={k:>9,}: p50 {r['p50_ms']:>7.3f} ms "
                  f"p90 {r['p90_ms']:>7.3f}, exact {r['exact']}/{r['queries']} "
                  f"refused {r['refused']} wrong {r['wrong']}, "
                  f"erase restored {r['erase_restored_digest']}, "
                  f"substrate {r['substrate_bytes']} B "
                  f"{'PASS' if r['PASS'] else 'FAIL'}", flush=True)

    if smoke:
        print("\nG8 smoke done (diagnostic; bars cannot hold on a truncated "
              "grid) - exiting 0")
        return 0

    # -- bars 2/3/4 ---------------------------------------------------------
    flat_ratios = []
    budget_ok = True
    substrate_ok = True
    for seed in seeds:
        pts = [p for p in points if p["seed"] == seed]
        p50s = [p["p50_ms"] for p in pts]
        flat_ratios.append(round(max(p50s) / min(p50s), 3))
        if any(p["p50_ms"] > BUDGET_MS for p in pts):
            budget_ok = False
        if len({p["substrate_bytes"] for p in pts}) != 1:
            substrate_ok = False
        if any(p["substrate_bytes"] != CLAY_BYTES for p in pts):
            substrate_ok = False

    wrong_total = sum(p["wrong"] for p in points)
    flat_ok = all(r <= FLAT_BAR for r in flat_ratios)
    overall = (wrong_total == 0 and flat_ok and budget_ok and substrate_ok
               and all(p["erase_restored_digest"] for p in points)
               and all(p["write_refused"] == 0 for p in points))
    elapsed = time.perf_counter() - t_start

    # -- superposition arithmetic (PLAN 0.3 prediction, checked not run) ----
    # cost of the design-rejected route: every query regenerates and writes
    # its OWN shape only (O(1)); superposition would write all 10^6 into one
    # clay, so its per-query cost ~ per-write x 10^6 -- published as
    # arithmetic from the measured mean cycle, never run.
    per_write_ms = statistics.median(
        p["mean_ms"] for p in points if p["K"] == SCALES[0])
    supertposed_ms_1e6 = per_write_ms * 1_000_000

    result = {
        "gate": "G8",
        "namespace": "goal_gates",
        "question": "does the operating cycle (generate -> write -> use -> "
                    "erase -> regenerate) stay fast and constant-active-"
                    "memory as the KB grows to 10^6 concepts?",
        "bar": BAR_TEXT,
        "spec": "goal.md section 10 (bar) + derivation.md section 21 "
                "(design, frozen 2026-10-12 before this runner existed)",
        "date": "2026-10-12",
        "budget_ms": BUDGET_MS,
        "flat_bar": FLAT_BAR,
        "z_verdict": Z_VERDICT,
        "scales": list(SCALES),
        "points": points,
        "flat_ratios_per_seed": flat_ratios,
        "budget_ok": budget_ok,
        "substrate_constant": substrate_ok,
        "wrong_total": wrong_total,
        "generator_report": {
            "concepts": SCALES[-1],
            "synthetic": True,
            "content_bytes_per_concept": "0 (regenerated from seed; the "
                                         "generator is a NAME - section 0.2 "
                                         "caveat, representation compactness "
                                         "not captured semantics)",
            "real_corpus_anchor": "D4-0: 117,659 lemmas = 2,662,959 B "
                                  "(22.6 B/concept), cited not rebuilt",
            "expanded_int16_baseline_1e6": SCALES[-1] * CLAY_BYTES,
            "note": "the generator-storage ratio passes by construction and "
                    "is reported, not barred (G6 precedent)",
        },
        "superposition_arithmetic": {
            "route": "design-rejected (PLAN 0.3); NOT run",
            "per_cycle_ms_measured": round(per_write_ms, 3),
            "projected_ms_at_1e6": round(supertposed_ms_1e6, 1),
            "projected_hours_at_1e6": round(supertposed_ms_1e6 / 3.6e6, 2),
            "note": "one query regenerates ONE shape (O(1)); superposition "
                    "would materialize all 10^6 per query, so PLAN 0.3's "
                    "latency prediction is checked as arithmetic",
        },
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__,
                "D": D},
    }

    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    with open(LEDGER, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["G8"] = {
        "gate": "G8",
        "namespace": "goal_gates",
        "question": result["question"],
        "bar": BAR_TEXT,
        "seeds": len(seeds),
        "scales": list(SCALES),
        "flat_ratios_per_seed": flat_ratios,
        "budget_ms": BUDGET_MS,
        "p50_at_1e6_ms": [p["p50_ms"] for p in points
                          if p["K"] == SCALES[-1]],
        "wrong_total": wrong_total,
        "substrate_constant": substrate_ok,
        "PASS": overall,
    }
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    flat_s = ", ".join(str(r) for r in flat_ratios)
    p50_1e6 = [p["p50_ms"] for p in points if p["K"] == SCALES[-1]]
    p50_100 = [p["p50_ms"] for p in points if p["K"] == SCALES[0]]
    print(f"\nG8 {'PASS' if overall else 'FAIL'} - flatness {flat_s} "
          f"(bar <= {FLAT_BAR}); p50 at K=100 {p50_100} ms, at K=10^6 "
          f"{p50_1e6} ms (budget {BUDGET_MS} ms); wrong {wrong_total}; "
          f"substrate constant {substrate_ok}; superposition@10^6 would be "
          f"~{result['superposition_arithmetic']['projected_hours_at_1e6']} "
          f"h (design-rejected)")
    print(f"wrote {RESULT_PATH} and ledger goal_gates.G8 in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
