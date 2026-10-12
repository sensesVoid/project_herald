"""S0 -- sharded dictionary (clay.md section 6.4).

Pre-registration: the BAR lives in clay.md section 6.4 (written long before
any runner) and the DESIGN choices are frozen in derivation.md section 12
(2026-10-12), which was written BEFORE this file existed. Bars are copied
here verbatim so the run cannot negotiate them; this file only executes them.

Gate: hash the headword to one of 8 files, 800 entries.

Bar (clay.md section 6.4, verbatim):
    800 of 800 exact; one file touched per recall; total 8 x 128 KB.
House rules on top (wrong must be 0; full population, never sampled; no bar
moves after data) make PASS = all three bars AND wrong == 0 at the headline
z, on every seed.

Design frozen in derivation.md section 12 (copied here):
    population  800 headwords = evenly spaced indices `i * N // 800` over the
                SORTED keys of .artifacts/e0_registry.json :: lemma_index
                (N = 149,229). Deterministic, seed-independent.
    shard       int(sha256(headword).hexdigest(), 16) % 8
    entry       key atom = atom("key:" + headword) (unique per headword);
                payload = content(i, 8, 1024, tag="s0-s{seed}") under roles
                role:0..7 against codebook f:0..1023 -- one flat 8-field
                definition, the flat precursor of W0's recipe entries.
    seeds       1, 2, 3 -- vary ONLY the payload tag, never headwords, keys
                or shard assignment.
    file layout 8 shard files per seed, seed-scoped names
                .artifacts/s0_s{seed}_shard{k}.bin (never reused across
                seeds -- clay.md 5.3 item 4), each exactly 131,072 bytes,
                total 1,048,576 per seed.
    z           verdict at the headline 6.5, applied offline from one raw
                decode; 5.5 is a published DIAGNOSTIC arm only (D4-1
                precedent) and can neither pass nor fail S0.
    file touch  Clay.load is wrapped with a tap: exactly one load per recall
                of that headword's own shard, for all 800 recalls, zero other
                shards opened during recall. Codebook and roles are RAM.

Disclosure before data (derivation.md section 12): mean per-file load is
100 entries = 800 pairs; T3's exact-or-refuse cap at z 6.5 is 75 shapes and
G1 measured N = 100 at z 6.5 at >= 95% retrieval, not 100%. Whether 800/800
holds is exactly what this gate measures; a shortfall is published FAIL as
measured, never tuned.

House pattern (k0/gates.py, context_gates.py): main() writes
results/s0_shard.json, updates the ledger under substrate_gates.S0, prints,
exits 0 on PASS / 1 on FAIL.

Run:
  .venv/Scripts/python.exe experiments/s0_shard.py --smoke    # seconds
  .venv/Scripts/python.exe experiments/s0_shard.py            # ~30 s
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
)

RESULT_PATH = os.path.join(RESULTS, "s0_shard.json")
REGISTRY_PATH = os.path.join(ARTIFACTS, "e0_registry.json")

# -- frozen constants (derivation.md section 12, copied verbatim) ------------
N_ENTRIES = 800
N_SHARDS = 8          # default = the section-12 design; --shards K overrides
                      # (section-14 revision, user decision 2026-10-12)
SEEDS = (1, 2, 3)
Z_VERDICT = 6.5          # headline (PLAN section 4 standing rule; D3)
Z_DIAG = 5.5             # diagnostic arm only, cannot pass or fail S0
KEY_PREFIX = "key:"
SMOKE_ENTRIES = 64

def bar_text() -> str:
    """The byte-total clause follows the shard count (section 14)."""
    return (f"800 of 800 exact; one file touched per recall; "
            f"total {N_SHARDS} x 128 KB (clay.md section 6.4); wrong 0")

# -- shared, seed-independent setup (built once) ------------------------------
_roles = None
_cb_rows = None
_cb_T = None


def get_roles():
    global _roles
    if _roles is None:
        _roles = roles_vector("role:", N_ROLES)
    return _roles


def get_codebooks():
    global _cb_rows, _cb_T
    if _cb_rows is None:
        _cb_rows = codebook("f:", N_FILLERS)          # (1024, D) for writes
        _cb_T = _cb_rows.T.contiguous()               # (D, 1024) for scoring
    return _cb_rows, _cb_T


def population(n: int) -> list[str]:
    """Evenly spaced headwords over the SORTED lemma keys (frozen rule)."""
    with open(REGISTRY_PATH, encoding="utf-8") as fh:
        reg = json.load(fh)
    keys = sorted(reg["lemma_index"].keys())
    total = len(keys)
    return [keys[i * total // n] for i in range(n)]


def shard_of(headword: str) -> int:
    return int(hashlib.sha256(headword.encode()).hexdigest(), 16) % N_SHARDS


def shard_path(seed: int, shard: int) -> str:
    return os.path.join(ARTIFACTS, f"s0_s{seed}_shard{shard}.bin")


# -- file-touch instrumentation ----------------------------------------------
# The only path that opens clay bytes is Clay.load; wrap it with a tap so
# "one file touched per recall" is OBSERVED, not asserted by the caller.
_load_tap: list[str] = []
_ORIG_LOAD = Clay.load.__func__


def _tapped_load(cls, path, *, dimensions=D):
    _load_tap.append(os.fspath(path))
    return _ORIG_LOAD(cls, path, dimensions=dimensions)


Clay.load = classmethod(_tapped_load)


def classify_offline(reported, truth: list[int], thr: float) -> str:
    """exact / refused / wrong from a raw decode, at an offline threshold.

    The decode ran with z_thr=0 (raw), so every row carries (best, score, z);
    acceptance at `thr` is z alone, exactly like clay.classify. A partially
    refused read is a refusal, never a wrong (clay.md rule 2).
    """
    for _, _, z in reported:
        if z < thr:
            return "refused"
    idx = [j for j, _, _ in reported]
    if idx == list(truth):
        return "exact"
    return "wrong"


def run_seed(seed: int, headwords: list[str], shards: list[int],
             keys: list, *, expect_entries: int) -> dict:
    cb_rows, cb_T = get_codebooks()
    roles_v = get_roles()
    n = len(headwords)

    # -- write phase: one clay per shard, saved seed-scoped ------------------
    write_refused: list[int] = []
    clay_by_shard = [Clay() for _ in range(N_SHARDS)]
    for i in range(n):
        truth = content(i, N_ROLES, N_FILLERS, tag=f"s0-s{seed}")
        fillers = fields_to_vectors(cb_rows, truth, n_entries=N_FILLERS)
        try:
            clay_by_shard[shards[i]].write(keys[i], roles_v, fillers)
        except OverflowError:
            write_refused.append(i)

    files_ok = True
    bytes_total = 0
    for s in range(N_SHARDS):
        path = shard_path(seed, s)
        clay_by_shard[s].save(path)
        size = os.path.getsize(path)
        bytes_total += size
        if size != CLAY_BYTES:
            files_ok = False
    if bytes_total != N_SHARDS * CLAY_BYTES:
        files_ok = False
    del clay_by_shard

    # -- recall phase: load ONLY the headword's own shard, once, per recall --
    counts = {t: 0 for t in ("exact", "refused", "wrong")}
    counts_diag = {t: 0 for t in ("exact", "refused", "wrong")}
    touch_violations = 0
    loads_total = 0
    per_shard = [{"shard": s, "load": sum(1 for x in shards if x == s),
                  "exact": 0, "refused": 0, "wrong": 0} for s in range(N_SHARDS)]
    times_ms: list[float] = []
    min_field_z = float("inf")

    for i in range(n):
        path = shard_path(seed, shards[i])
        _load_tap.clear()
        t0 = time.perf_counter()
        clay = Clay.load(path)
        reported = clay.decode(keys[i], roles_v, cb_T,
                               z_thr=0.0, transposed=True)
        times_ms.append((time.perf_counter() - t0) * 1000.0)
        loads_total += len(_load_tap)
        if len(_load_tap) != 1 or _load_tap[0] != path:
            touch_violations += 1
        del clay

        for _, _, z in reported:
            if z < min_field_z:
                min_field_z = z

        truth = content(i, N_ROLES, N_FILLERS, tag=f"s0-s{seed}")
        label = classify_offline(reported, truth, Z_VERDICT)
        counts[label] += 1
        per_shard[shards[i]][label] += 1
        counts_diag[classify_offline(reported, truth, Z_DIAG)] += 1

    seed_pass = (
        counts["exact"] == expect_entries
        and counts["wrong"] == 0
        and not write_refused
        and touch_violations == 0
        and loads_total == expect_entries
        and files_ok
    )

    return {
        "seed": seed,
        "exact_65": counts["exact"],
        "refused_65": counts["refused"],
        "wrong_65": counts["wrong"],
        "exact_55_diag": counts_diag["exact"],      # diagnostic arm only
        "refused_55_diag": counts_diag["refused"],
        "wrong_55_diag": counts_diag["wrong"],
        "write_refused": len(write_refused),
        "loads_total": loads_total,
        "touch_violations": touch_violations,
        "files": N_SHARDS,
        "bytes_total": bytes_total,
        "files_ok": files_ok,
        "median_recall_ms": round(statistics.median(times_ms), 3),
        "min_field_z": round(min_field_z, 4),
        "per_shard": per_shard,
        "PASS": seed_pass,
    }


def run(*, entries: int = N_ENTRIES) -> dict:
    ensure_dirs()
    t_start = time.perf_counter()
    print(f"== S0 sharded dictionary ({entries} entries, {N_SHARDS} shards) ==",
          flush=True)
    result_path = (RESULT_PATH if N_SHARDS == 8 else
                   os.path.join(RESULTS, f"s0_shard_r{N_SHARDS}.json"))

    hws = population(entries)
    shards = [shard_of(h) for h in hws]
    keys = [atom(KEY_PREFIX + h) for h in hws]

    loads = [sum(1 for x in shards if x == s) for s in range(N_SHARDS)]
    print(f"   shard loads: {loads} (mean {entries / N_SHARDS:.1f})", flush=True)

    seed_results = []
    for seed in SEEDS:
        r = run_seed(seed, hws, shards, keys, expect_entries=entries)
        seed_results.append(r)
        print(f"   seed {seed}: exact {r['exact_65']}/{entries}, "
              f"refused {r['refused_65']}, wrong {r['wrong_65']}, "
              f"touch violations {r['touch_violations']}, "
              f"bytes {r['bytes_total']}, "
              f"diag@5.5 exact {r['exact_55_diag']} "
              f"{'PASS' if r['PASS'] else 'FAIL'}", flush=True)

    overall = all(r["PASS"] for r in seed_results)
    exact_total = sum(r["exact_65"] for r in seed_results)
    refused_total = sum(r["refused_65"] for r in seed_results)
    wrong_total = sum(r["wrong_65"] for r in seed_results)
    elapsed = time.perf_counter() - t_start

    result = {
        "gate": "S0",
        "namespace": "substrate_gates",
        "question": f"can a dictionary be hash-sharded across {N_SHARDS} files "
                    "with exact recall and one file touched per recall?",
        "bar": bar_text(),
        "spec": ("clay.md section 6.4 (bar) + derivation.md section 12 "
                 "(design) + section 14 (16-shard revision, user decision)"
                 if N_SHARDS != 8 else
                 "clay.md section 6.4 (bar) + derivation.md section 12 "
                 "(design, frozen 2026-10-12 before this runner existed)"),
        "shards": N_SHARDS,
        "date": "2026-10-12",
        "design": {
            "population": f"evenly spaced indices i*N//{entries} over sorted "
                          "lemma_index keys",
            "shard_rule": "int(sha256(headword).hexdigest(),16) % 8",
            "entry": 'atom("key:"+headword) -> 8 fields, tag "s0-s{seed}"',
            "z_verdict": Z_VERDICT,
            "z_diagnostic": Z_DIAG,
            "diagnostic_note": "the 5.5 arm is diagnostic only and cannot "
                               "pass or fail S0 (D4-1 precedent)",
        },
        "shard_loads": loads,
        "seeds": seed_results,
        "entries_per_seed": entries,
        "exact_total_65": exact_total,
        "refused_total_65": refused_total,
        "wrong_total_65": wrong_total,
        "seeds_expected": len(SEEDS),
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {
            "python": sys.version.split()[0],
            "D": D,
            "clay_bytes": CLAY_BYTES,
        },
    }

    with open(result_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    with open(LEDGER, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("substrate_gates", {})
    s0_ledger = {
        "gate": "S0",
        "namespace": "substrate_gates",
        "question": result["question"],
        "bar": bar_text(),
        "seeds": len(SEEDS),
        "entries_per_seed": entries,
        "exact_total_65": exact_total,
        "refused_total_65": refused_total,
        "wrong_total_65": wrong_total,
        "touch_violations_total": sum(r["touch_violations"]
                                      for r in seed_results),
        "bytes_per_seed": N_SHARDS * CLAY_BYTES,
        "shards": N_SHARDS,
        "PASS": overall,
    }
    if N_SHARDS != 8:
        s0_ledger["revises"] = ("8-shard run 2026-10-12 FAIL ("
                                "results/s0_shard.json; derivation 12)")
    led["substrate_gates"]["S0"] = s0_ledger
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    print(f"\nS0 {'PASS' if overall else 'FAIL'} - exact "
          f"{exact_total}/{entries * len(SEEDS)} @z{Z_VERDICT}, "
          f"refused {refused_total}, wrong {wrong_total}, "
          f"touch violations {sum(r['touch_violations'] for r in seed_results)}")
    print(f"wrote {result_path} and ledger substrate_gates.S0 "
          f"in {elapsed:.1f}s")
    return 0 if overall else 1


def smoke() -> int:
    """Seconds: exercise the whole mechanism on a small population."""
    ensure_dirs()
    print(f"== S0 smoke ({SMOKE_ENTRIES} entries) ==", flush=True)
    hws = population(SMOKE_ENTRIES)
    shards = [shard_of(h) for h in hws]
    keys = [atom(KEY_PREFIX + h) for h in hws]
    r = run_seed(1, hws, shards, keys, expect_entries=SMOKE_ENTRIES)

    ok = (r["exact_65"] == SMOKE_ENTRIES
          and r["wrong_65"] == 0
          and r["touch_violations"] == 0
          and r["loads_total"] == SMOKE_ENTRIES
          and r["files_ok"]
          and r["bytes_total"] == N_SHARDS * CLAY_BYTES
          and r["write_refused"] == 0)
    print(f"   exact {r['exact_65']}/{SMOKE_ENTRIES}, wrong {r['wrong_65']}, "
          f"loads {r['loads_total']}, touch violations {r['touch_violations']}, "
          f"bytes {r['bytes_total']} ({N_SHARDS} x {CLAY_BYTES}), "
          f"median recall {r['median_recall_ms']} ms", flush=True)
    print(f"   smoke {'OK' if ok else 'BROKEN'}", flush=True)
    return 0 if ok else 1


def main() -> int:
    global N_SHARDS
    if "--shards" in sys.argv:
        i = sys.argv.index("--shards")
        N_SHARDS = int(sys.argv[i + 1])
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    sys.exit(main())
