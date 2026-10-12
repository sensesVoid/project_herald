"""W0 -- end-to-end dictionary demonstration (clay.md section 6.5).

Pre-registration: the BAR lives in clay.md section 6.5 and the DESIGN is
frozen in derivation.md section 17 (2026-10-12), written BEFORE this file
existed.

Gate: headwords as keys, definitions as recipes, sharded across files.

Bar (clay.md section 6.5, verbatim):
    Report: entries evoked exactly, file count, total bytes, recall time,
    refusals, and the same dictionary compressed as plain text for
    comparison. Pass: stated honestly even if the clay is bigger than
    plain text. The claim is fixed size, exact undo and refusal, not
    compression.
Concrete PASS (section 17): wrong = 0 AND exact 800/800 on every seed,
with every report published. The plain-text comparison is expected to
show the clay tens of times BIGGER than the text - published proudly,
per the box.

Design frozen in derivation.md section 17 (copied here):
    population  800 headwords, evenly spaced over sorted lemma_index
                keys (the S0 rule); seeds 1, 2, 3 vary only the payload
                stream (tag "w0-s{seed}").
    entry       key atom("key:"+headword) -> definition = recipe of
                3 pairs (OP, ARG1, ARG2) = 9 fields, roles role:0..8,
                codebook f:0..1023 (flat R1 p=3 format; rule-form
                definitions are a declared future extension).
    sharding    16 files, int(sha256(headword).hexdigest(),16) % 16
                (S0R-revised design); seed-scoped files, each 131,072 B,
                total 2,097,152 per seed; mean load 50 entries = 450
                pairs per shard, under the 600-pair exact cap at z 6.5.
    z           headline 6.5, offline from one raw decode; file-touch
                instrumentation identical to S0 (exactly one Clay.load
                per recall).

House pattern: main() writes results/w0_dictionary.json, updates the
ledger under substrate_gates.W0, prints, exits 0 on PASS / 1 on FAIL.

Run:
  .venv/Scripts/python.exe experiments/w0_dictionary.py --smoke    # sec
  .venv/Scripts/python.exe experiments/w0_dictionary.py            # ~2 min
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
    Clay,
    atom,
    codebook,
    content,
    fields_to_vectors,
    roles_vector,
)

RESULT_PATH = os.path.join(RESULTS, "w0_dictionary.json")
REGISTRY_PATH = os.path.join(ARTIFACTS, "e0_registry.json")

# -- frozen constants (derivation.md section 17, copied verbatim) ------------
N_ENTRIES = 800
N_SHARDS = 16
N_PAIRS = 3                      # recipe pairs (OP, ARG1, ARG2)
N_FIELDS = N_PAIRS * 3           # 9 fields per definition
SEEDS = (1, 2, 3)
Z_VERDICT = 6.5
KEY_PREFIX = "key:"
SMOKE_ENTRIES = 64

BAR_TEXT = ("wrong = 0 AND exact 800/800 per seed at z 6.5, 16 shard files, "
            "2,097,152 B per seed, all reports published incl. the "
            "plain-text comparison (clay.md section 6.5)")

_roles = None
_cb_T = None


def get_setup():
    global _roles, _cb_T
    if _roles is None:
        _roles = roles_vector("role:", N_FIELDS)
        _cb_T = codebook("f:", N_FILLERS, transposed=True)
    return _roles, _cb_T


def population(n: int) -> list[str]:
    with open(REGISTRY_PATH, encoding="utf-8") as fh:
        reg = json.load(fh)
    keys = sorted(reg["lemma_index"].keys())
    total = len(keys)
    return [keys[i * total // n] for i in range(n)]


def shard_of(headword: str) -> int:
    return int(hashlib.sha256(headword.encode()).hexdigest(), 16) % N_SHARDS


def shard_path(seed: int, shard: int) -> str:
    return os.path.join(ARTIFACTS, f"w0_s{seed}_shard{shard}.bin")


# -- file-touch instrumentation (S0 pattern) ---------------------------------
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


def recipe_tsv(headwords: list[str], seed: int, entries: int) -> bytes:
    """The same dictionary as plain text: headword + serialized recipe."""
    lines = []
    for i in range(entries):
        fields = content(i, N_FIELDS, N_FILLERS, tag=f"w0-s{seed}")
        triples = ["%d,%d,%d" % tuple(fields[3 * p:3 * p + 3])
                   for p in range(N_PAIRS)]
        lines.append(headwords[i] + "\t" + ";".join(triples))
    return ("\n".join(lines) + "\n").encode("utf-8")


def run_seed(seed: int, headwords: list[str], shards: list[int], keys: list,
             *, expect: int) -> dict:
    roles_v, cb_T = get_setup()
    n = len(headwords)

    # -- write phase ---------------------------------------------------------
    clay_by_shard = [Clay() for _ in range(N_SHARDS)]
    write_refused = 0
    for i in range(n):
        truth = content(i, N_FIELDS, N_FILLERS, tag=f"w0-s{seed}")
        fillers = fields_to_vectors(cb_T, truth, n_entries=N_FILLERS)
        try:
            clay_by_shard[shards[i]].write(keys[i], roles_v, fillers)
        except OverflowError:
            write_refused += 1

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

    # -- recall phase: exactly one file per recall ---------------------------
    counts = {"exact": 0, "refused": 0, "wrong": 0}
    touch_violations = 0
    loads_total = 0
    times_ms = []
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
        truth = content(i, N_FIELDS, N_FILLERS, tag=f"w0-s{seed}")
        counts[classify_offline(reported, truth)] += 1

    seed_pass = (counts["exact"] == expect and counts["wrong"] == 0
                 and not write_refused and touch_violations == 0
                 and loads_total == expect and files_ok)
    return {
        "seed": seed,
        "exact": counts["exact"], "refused": counts["refused"],
        "wrong": counts["wrong"],
        "write_refused": write_refused,
        "loads_total": loads_total,
        "touch_violations": touch_violations,
        "files": N_SHARDS, "bytes_total": bytes_total, "files_ok": files_ok,
        "median_recall_ms": round(statistics.median(times_ms), 3),
        "tsv_bytes": len(recipe_tsv(headwords, seed, n)),
        "PASS": seed_pass,
    }


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    t_start = time.perf_counter()
    entries = SMOKE_ENTRIES if smoke else N_ENTRIES
    seeds = (1,) if smoke else SEEDS
    label = "W0 smoke" if smoke else "W0 end-to-end dictionary"
    print(f"== {label} ({entries} entries, {N_SHARDS} shards) ==",
          flush=True)

    hws = population(entries)
    shards = [shard_of(h) for h in hws]
    keys = [atom(KEY_PREFIX + h) for h in hws]
    loads = [sum(1 for x in shards if x == s) for s in range(N_SHARDS)]
    print(f"   shard loads: min {min(loads)} max {max(loads)} "
          f"mean {entries / N_SHARDS:.1f}", flush=True)

    seed_results = [run_seed(seed, hws, shards, keys, expect=entries)
                    for seed in seeds]
    for r in seed_results:
        print(f"   seed {r['seed']}: exact {r['exact']}/{entries}, "
              f"refused {r['refused']}, wrong {r['wrong']}, "
              f"touch violations {r['touch_violations']}, "
              f"median recall {r['median_recall_ms']} ms "
              f"{'PASS' if r['PASS'] else 'FAIL'}", flush=True)

    overall = all(r["PASS"] for r in seed_results)
    elapsed = time.perf_counter() - t_start

    headword_list_bytes = sum(len(h.encode('utf-8')) + 1 for h in hws)
    result = {
        "gate": "W0",
        "namespace": "substrate_gates",
        "question": "does the end-to-end dictionary work: headwords as "
                    "keys, definitions as recipes, sharded across files?",
        "bar": BAR_TEXT,
        "spec": "clay.md section 6.5 (bar) + derivation.md section 17 "
                "(design, frozen 2026-10-12 before this runner existed)",
        "date": "2026-10-12",
        "reports": {
            "entries_per_seed": entries,
            "files": N_SHARDS,
            "bytes_per_seed": N_SHARDS * CLAY_BYTES,
            "tsv_bytes_per_seed": [r["tsv_bytes"] for r in seed_results],
            "headword_list_bytes": headword_list_bytes,
            "clay_vs_tsv_ratio": round((N_SHARDS * CLAY_BYTES)
                                       / seed_results[0]["tsv_bytes"], 2)
            if seed_results else None,
            "note": "the clay is tens of times BIGGER than the plain text; "
                    "per clay.md 6.5 the claim is fixed size, exact undo "
                    "and refusal, not compression - published, not hidden",
        },
        "shard_loads": loads,
        "seeds": seed_results,
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__,
                "D": D},
    }

    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("substrate_gates", {})
        led["substrate_gates"]["W0"] = {
            "gate": "W0",
            "namespace": "substrate_gates",
            "question": result["question"],
            "bar": BAR_TEXT,
            "seeds": len(seeds),
            "exact_total": sum(r["exact"] for r in seed_results),
            "refused_total": sum(r["refused"] for r in seed_results),
            "wrong_total": sum(r["wrong"] for r in seed_results),
            "bytes_per_seed": N_SHARDS * CLAY_BYTES,
            "tsv_bytes_per_seed": result["reports"]["tsv_bytes_per_seed"],
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nW0 {'PASS' if overall else 'FAIL'} - exact "
          f"{sum(r['exact'] for r in seed_results)}/{entries * len(seeds)}, "
          f"wrong {sum(r['wrong'] for r in seed_results)}, clay "
          f"{N_SHARDS * CLAY_BYTES} B vs TSV "
          f"{seed_results[0]['tsv_bytes']} B per seed")
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger substrate_gates.W0 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
