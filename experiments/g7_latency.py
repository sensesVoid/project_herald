"""G7 -- latency versus knowledge size (goal.md section 12, falsification 6).

Pre-registration: the BAR lives in goal.md section 12 / PLAN section 3 and
the DESIGN is frozen in derivation.md section 20 (2026-10-12), written
BEFORE this file existed.

Gate: does latency stay within budget as knowledge grows, given that a
query only touches one shard? Report latency vs number of ACTIVATED
shapes (arm A) and vs total knowledge (arm B), per the box.

Bars (derivation.md section 20, copied here so the run cannot negotiate):
    arm A   per-shape decode median at N_act = 75 <= 1.5x per-shape at
            N_act = 1, every seed (batching must not degrade per-shape
            cost beyond the bar).
    arm B   median end-to-end recall <= 100 ms at every scale AND
            max/min median across scales <= 1.5x, every seed.
    wrong   must be 0 in both arms.
PASS = arm A bar AND arm B bar AND wrong 0. Everything is published
including any break point, per the box.

Design frozen in derivation.md section 20 (copied here):
    query       one headword recall (the W0 unit): load exactly one shard
                file + one 8-field... (9-field, W0 recipe) decode at the
                headline z 6.5; offline classification at z 6.5.
    budget      100 ms median per query (the G-R6 budget); flatness bar
                1.5x (the G-R6/G-R7 bar), warm path.
    arm A       one clay at loads N_act in {1, 8, 32, 75}, shapes with
                N_ROLES fields (T3 profile); one warmup decode_many then
                5 timed repeats, median; per-shape = total / N_act.
    arm B       sharded dictionaries at three scales, same per-shard load
                (~50 entries), sha256 mod n_shards, tag "g7-s{seed}":
                (800, 16), (1600, 32), (3200, 64). Scale 800 measured on
                the FULL population; scales above on a deterministic
                sample of 200 queries per seed (published as sampled; a
                latency statistic, not a gate-close).
    seeds       1, 2, 3 (payload stream only).

House pattern: main() writes results/g7_latency.json, updates the ledger
under goal_gates.G7, prints, exits 0 on PASS / 1 on FAIL. Smoke is
diagnostic only (bars cannot hold on a truncated grid, D0 lesson) and
always exits 0.

Run:
  .venv/Scripts/python.exe experiments/g7_latency.py --smoke    # ~40 s
  .venv/Scripts/python.exe experiments/g7_latency.py            # ~6 min
"""

from __future__ import annotations

import hashlib
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

import torch  # noqa: E402

from paths import ARTIFACTS, RESULTS, LEDGER, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    CLAY_BYTES,
    D,
    N_FILLERS,
    N_ROLES,
    Clay,
    atom,
    codebook,
    content,
    fields_to_vectors,
    roles_vector,
    _seed_of,
)

RESULT_PATH = os.path.join(RESULTS, "g7_latency.json")
REGISTRY_PATH = os.path.join(ARTIFACTS, "e0_registry.json")

# -- frozen constants (derivation.md section 20, copied verbatim) ------------
SEEDS = (1, 2, 3)
Z_VERDICT = 6.5
BUDGET_MS = 100.0
FLAT_BAR = 1.5
ARM_A_LOADS = (1, 8, 32, 75)
ARM_A_REPEATS = 5
N_FIELDS = 9                      # W0 recipe profile: 3 pairs x 3 fields
SCALES = ((800, 16), (1600, 32), (3200, 64))   # (entries, shards)
N_SAMPLED = 200
KEY_PREFIX = "key:"
SMOKE_QUERIES = 32

BAR_A = ("per-shape decode median at N_act 75 <= 1.5x per-shape at "
         "N_act 1, every seed (derivation section 20)")
BAR_B = ("median end-to-end recall <= 100 ms at every scale AND "
         "max/min median across scales <= 1.5x, every seed, wrong 0 "
         "(derivation section 20)")
BAR_TEXT = f"arm A: {BAR_A}; arm B: {BAR_B}; wrong 0 in both arms"

_roles_a = None
_roles_b = None
_cb_T = None


def get_setup():
    """(arm A N_ROLES roles, arm B 9-field recipe roles, transposed cb)."""
    global _roles_a, _roles_b, _cb_T
    if _roles_a is None:
        _roles_a = roles_vector("role:", N_ROLES)
        _roles_b = roles_vector("role:", N_FIELDS)
        _cb_T = codebook("f:", N_FILLERS, transposed=True)
    return _roles_a, _roles_b, _cb_T


def population(n: int) -> list[str]:
    with open(REGISTRY_PATH, encoding="utf-8") as fh:
        reg = json.load(fh)
    keys = sorted(reg["lemma_index"].keys())
    total = len(keys)
    return [keys[i * total // n] for i in range(n)]


def shard_of(headword: str, n_shards: int) -> int:
    return int(hashlib.sha256(headword.encode()).hexdigest(), 16) % n_shards


def shard_path(seed: int, n: int, shard: int) -> str:
    return os.path.join(ARTIFACTS, f"g7_s{seed}_n{n}_shard{shard}.bin")


# -- file-touch instrumentation (S0/W0 pattern) ------------------------------
_load_tap: list[str] = []
_ORIG_LOAD = Clay.load.__func__


def _tapped_load(cls, path, *, dimensions=D):
    _load_tap.append(os.fspath(path))
    return _ORIG_LOAD(cls, path, dimensions=dimensions)


Clay.load = classmethod(_tapped_load)


def classify_offline(reported, truth, thr: float = Z_VERDICT) -> str:
    for _, _, z in reported:
        if z < thr:
            return "refused"
    idx = [j for j, _, _ in reported]
    return "exact" if idx == list(truth) else "wrong"


def sample_queries(pool: int, seed: int) -> list[int]:
    g = torch.Generator().manual_seed(_seed_of(f"g7-sample:s{seed}:{pool}"))
    idx = torch.randperm(pool, generator=g)[:N_SAMPLED]
    return sorted(int(i) for i in idx)


# -- arm A: activated-shape curve --------------------------------------------

def arm_a(seed: int) -> dict:
    """One clay at each load; batched decode_many; warm path medians."""
    roles_v, _, cb_T = get_setup()
    curve = []
    for n_act in ARM_A_LOADS:
        clay = Clay()
        keys = [atom(f"{KEY_PREFIX}g7a-s{seed}-{i}") for i in range(n_act)]
        truths = [content(i, N_ROLES, N_FILLERS, tag=f"g7a-s{seed}")
                  for i in range(n_act)]
        for i in range(n_act):
            clay.write(keys[i], roles_v,
                       fields_to_vectors(cb_T, truths[i], n_entries=N_FILLERS))

        # correctness from one decode; warmup for the substrate cache too
        batched = clay.decode_many(keys, roles_v, cb_T, z_thr=0.0)
        counts = {"exact": 0, "refused": 0, "wrong": 0}
        for reported, truth in zip(batched, truths):
            counts[classify_offline(reported, truth)] += 1

        times = []
        for _ in range(ARM_A_REPEATS):
            t0 = time.perf_counter()
            clay.decode_many(keys, roles_v, cb_T, z_thr=0.0)
            times.append((time.perf_counter() - t0) * 1000.0)
        total_ms = statistics.median(times)
        curve.append({
            "n_act": n_act,
            "total_ms": round(total_ms, 3),
            "per_shape_ms": round(total_ms / n_act, 3),
            "exact": counts["exact"], "refused": counts["refused"],
            "wrong": counts["wrong"],
        })
        del clay

    ratio = (curve[-1]["per_shape_ms"] / curve[0]["per_shape_ms"]
             if curve[0]["per_shape_ms"] > 0 else None)
    return {
        "seed": seed,
        "fields_per_shape": N_ROLES,
        "curve": curve,
        "ratio_75_over_1": round(ratio, 3) if ratio is not None else None,
        "wrong_total": sum(c["wrong"] for c in curve),
        "PASS": ratio is not None and ratio <= FLAT_BAR
                and all(c["wrong"] == 0 for c in curve),
    }


# -- arm B: total-knowledge curve --------------------------------------------

def arm_b_scale(seed: int, n_entries: int, n_shards: int,
                n_queries: int, *, sampled: bool) -> dict:
    _, roles_v, cb_T = get_setup()
    hws = population(n_entries)
    shards = [shard_of(h, n_shards) for h in hws]
    keys = [atom(KEY_PREFIX + h) for h in hws]
    loads = [sum(1 for x in shards if x == s) for s in range(n_shards)]

    clay_by_shard = [Clay() for _ in range(n_shards)]
    write_refused = 0
    for i in range(n_entries):
        truth = content(i, N_FIELDS, N_FILLERS, tag=f"g7-s{seed}")
        fillers = fields_to_vectors(cb_T, truth, n_entries=N_FILLERS)
        try:
            clay_by_shard[shards[i]].write(keys[i], roles_v, fillers)
        except OverflowError:
            write_refused += 1

    files_ok = True
    for s in range(n_shards):
        path = shard_path(seed, n_entries, s)
        clay_by_shard[s].save(path)
        if os.path.getsize(path) != CLAY_BYTES:
            files_ok = False
    del clay_by_shard

    if sampled:
        query_idx = sample_queries(n_entries, seed)
        query_idx = [i for i in query_idx][:n_queries]
    else:
        query_idx = list(range(n_entries))[:n_queries]

    counts = {"exact": 0, "refused": 0, "wrong": 0}
    times_ms = []
    touch_violations = 0
    try:
        for i in query_idx:
            path = shard_path(seed, n_entries, shards[i])
            _load_tap.clear()
            t0 = time.perf_counter()
            clay = Clay.load(path)
            reported = clay.decode(keys[i], roles_v, cb_T,
                                   z_thr=0.0, transposed=True)
            times_ms.append((time.perf_counter() - t0) * 1000.0)
            if len(_load_tap) != 1 or _load_tap[0] != path:
                touch_violations += 1
            del clay
            truth = content(i, N_FIELDS, N_FILLERS, tag=f"g7-s{seed}")
            counts[classify_offline(reported, truth)] += 1
    finally:
        for s in range(n_shards):
            path = shard_path(seed, n_entries, s)
            if os.path.exists(path):
                os.remove(path)

    p50 = statistics.median(times_ms) if times_ms else None
    return {
        "entries": n_entries, "shards": n_shards,
        "shard_load_min": min(loads), "shard_load_max": max(loads),
        "queries": len(query_idx), "sampled": sampled,
        "exact": counts["exact"], "refused": counts["refused"],
        "wrong": counts["wrong"], "write_refused": write_refused,
        "touch_violations": touch_violations, "files_ok": files_ok,
        "p50_ms": round(p50, 3) if p50 is not None else None,
        "p90_ms": round(sorted(times_ms)[int(0.9 * (len(times_ms) - 1))], 3)
        if times_ms else None,
        "max_ms": round(max(times_ms), 3) if times_ms else None,
    }


def arm_b(seed: int, *, smoke: bool = False) -> dict:
    scales = SCALES[:1] if smoke else SCALES
    rows = []
    for n_entries, n_shards in scales:
        full = n_entries <= SMOKE_QUERIES * 8 if smoke else n_entries <= 800
        n_q = (SMOKE_QUERIES if smoke else
               (n_entries if full else N_SAMPLED))
        rows.append(arm_b_scale(seed, n_entries, n_shards, n_q,
                                sampled=not (n_entries <= 800)))
        r = rows[-1]
        print(f"   seed {seed} scale {n_entries}/{n_shards}: "
              f"p50 {r['p50_ms']} ms, exact {r['exact']}/{r['queries']}, "
              f"wrong {r['wrong']}", flush=True)

    p50s = [r["p50_ms"] for r in rows if r["p50_ms"] is not None]
    flat = (max(p50s) / min(p50s)) if len(p50s) > 1 and min(p50s) > 0 else None
    budget_ok = all(r["p50_ms"] is not None and r["p50_ms"] <= BUDGET_MS
                    for r in rows)
    wrong_total = sum(r["wrong"] for r in rows)
    return {
        "seed": seed,
        "scales": rows,
        "flat_ratio": round(flat, 3) if flat is not None else None,
        "budget_ms": BUDGET_MS,
        "budget_ok": budget_ok,
        "wrong_total": wrong_total,
        "PASS": budget_ok and wrong_total == 0
                and (flat is None or flat <= FLAT_BAR),
    }


# -- driver ------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    t_start = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    label = "G7 smoke" if smoke else "G7 latency vs knowledge"
    print(f"== {label} (budget {BUDGET_MS} ms, flatness bar {FLAT_BAR}x, "
          f"z {Z_VERDICT}) ==", flush=True)

    arm_a_results = []
    arm_b_results = []
    for seed in seeds:
        a = arm_a(seed)
        arm_a_results.append(a)
        print(f"   seed {seed} arm A: per-shape "
              f"{a['curve'][0]['per_shape_ms']} -> "
              f"{a['curve'][-1]['per_shape_ms']} ms "
              f"(ratio {a['ratio_75_over_1']}), wrong {a['wrong_total']} "
              f"{'PASS' if a['PASS'] else 'FAIL'}", flush=True)
        b = arm_b(seed, smoke=smoke)
        arm_b_results.append(b)
        print(f"   seed {seed} arm B: flat {b['flat_ratio']}x, "
              f"budget {'ok' if b['budget_ok'] else 'BROKEN'}, "
              f"wrong {b['wrong_total']} "
              f"{'PASS' if b['PASS'] else 'FAIL'}", flush=True)

    if smoke:
        print("\nG7 smoke done (diagnostic; bars cannot hold on a truncated "
              "grid) - exiting 0")
        return 0

    wrong_total = (sum(a["wrong_total"] for a in arm_a_results)
                   + sum(b["wrong_total"] for b in arm_b_results))
    overall = (all(a["PASS"] for a in arm_a_results)
               and all(b["PASS"] for b in arm_b_results)
               and wrong_total == 0)
    elapsed = time.perf_counter() - t_start

    # where (if anywhere) the total-knowledge curve breaks the budget
    break_points = []
    for b in arm_b_results:
        for r in b["scales"]:
            if r["p50_ms"] is not None and r["p50_ms"] > BUDGET_MS:
                break_points.append(f"seed {b['seed']} at {r['entries']} "
                                    f"entries: {r['p50_ms']} ms")

    result = {
        "gate": "G7",
        "namespace": "goal_gates",
        "question": "does latency stay within budget as knowledge grows, "
                    "given that a query only touches one shard?",
        "bar": BAR_TEXT,
        "spec": "goal.md section 12 / PLAN section 3 (bar) + derivation.md "
                "section 20 (design, frozen 2026-10-12 before this runner "
                "existed)",
        "date": "2026-10-12",
        "budget_ms": BUDGET_MS,
        "flat_bar": FLAT_BAR,
        "z_verdict": Z_VERDICT,
        "arm_a": arm_a_results,
        "arm_b": arm_b_results,
        "budget_break": break_points or
                        "not reached within the tested range "
                        "800-3,200 entries",
        "wrong_total": wrong_total,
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
    led["goal_gates"]["G7"] = {
        "gate": "G7",
        "namespace": "goal_gates",
        "question": result["question"],
        "bar": BAR_TEXT,
        "seeds": len(seeds),
        "budget_ms": BUDGET_MS,
        "arm_a_ratios": [a["ratio_75_over_1"] for a in arm_a_results],
        "arm_b_flat_ratios": [b["flat_ratio"] for b in arm_b_results],
        "arm_b_p50_ms": [[r["p50_ms"] for r in b["scales"]]
                         for b in arm_b_results],
        "wrong_total": wrong_total,
        "PASS": overall,
    }
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    a_ratios = ", ".join(str(a["ratio_75_over_1"]) for a in arm_a_results)
    b_flats = ", ".join(str(b["flat_ratio"]) for b in arm_b_results)
    p50_800 = [b["scales"][0]["p50_ms"] for b in arm_b_results]
    p50_3200 = [b["scales"][-1]["p50_ms"] for b in arm_b_results]
    print(f"\nG7 {'PASS' if overall else 'FAIL'} - arm A ratios {a_ratios} "
          f"(bar <= {FLAT_BAR}); arm B flatness {b_flats} "
          f"(bar <= {FLAT_BAR}); p50 at 800 entries {p50_800} ms, at "
          f"3,200 entries {p50_3200} ms (budget {BUDGET_MS} ms); wrong "
          f"{wrong_total}; budget break: {result['budget_break']}")
    print(f"wrote {RESULT_PATH} and ledger goal_gates.G7 in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
