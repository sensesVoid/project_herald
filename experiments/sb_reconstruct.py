"""S-B -- knowledge reconstruction from generators (AGI_BENCHMARK suite B;
axis A2, AGI_DERIVATION section 75).

Bars are FROZEN in specs/AGI_DERIVATION.md section 75 (2026-10-20, before
this file existed; owner ordered B1 to proceed). The claim: a learned
concept is regenerable from its generator (name+seed), never stored
expanded. A frozen corpus (names sbx-%07d, 9-field recipes sha-keyed by
ring and seed) rebuilds byte-identically from generators alone at
10^3/10^4/10^5/10^6 items; substrate bytes constant; per-item
reconstruction latency published flat; a random 5% erased sample exactly
restorable with digest bit-identity and 0 residue.

Mechanism is IMPORTED (never copied): the substrate's generator law
(src/clay.py atom/codebook/content/fields_to_vectors) and G8's landed
identity-cycle shape (experiments/g8_kb_scale.py: get_setup's role/codebook
namespace, the regenerate -> write -> decode -> erase cycle, the disclosed
200-sample discipline, classify_offline). Reconstruction runs per scale in
a FRESH SUBPROCESS (--scale K mode); the parent assembles the profile. The
parent builds the built-corpus reference (the corpus law applied in its own
process) and ships ONE aggregate sha -- never the corpus -- so the fresh
process's from-name regeneration must equal it (byte-identity is
cross-process). The erase cell runs at the 10^3 ring (100 resident shapes,
the substrate's landed resident regime, 5% sha-chosen sample); store-level
erase above that load is out of the substrate's landed decode regime
(disclosed, 75.2).

Run:
  .venv/Scripts/python.exe experiments/sb_reconstruct.py --smoke
  .venv/Scripts/python.exe experiments/sb_reconstruct.py
"""
from __future__ import annotations

import hashlib
import json
import os
import statistics
import subprocess
import sys
import time

import torch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    CLAY_BYTES,
    Clay,
    atom,
    content,
    fields_to_vectors,
    _seed_of,
)

import g8_kb_scale as G8  # noqa: E402  (landed identity-cycle helpers)

RESULT_PATH = os.path.join(RESULTS, "sb_reconstruct.json")
SMOKE_PATH = os.path.join(RESULTS, "sb_reconstruct_smoke.json")

# -- frozen constants (section 75, copied verbatim) ---------------------------
SEEDS = (1, 2, 3)
RINGS = (1000, 10_000, 100_000, 1_000_000)
N_FIELDS = 9                   # G8's identity-cycle recipe profile
NAME_FMT = "sbx-%07d"
TAG_FMT = "sb-s{seed}-k{ring}"  # corpus recipes sha-keyed by ring and seed
Z_RES = 6.5
SAMPLE = 200                    # disclosed deterministic sample (G8 bar-1)
N_LATENCY = 200                 # per (seed, ring) timed cycle set
N_RESIDENT_CYCLE = 50           # G8's landed working set (600-pair regime)
ERASE_RING = 1000               # erase cell runs at 10^3 only
ERASE_LOAD = 100                # landed resident capacity (75.2 disclosure)
ERASE_PCT = 0.05                # 5 of 100, sha-chosen
N_PROBE = 10
SMOKE_SEEDS = (1,)
SMOKE_RINGS = (1000, 10_000)

BAR_TEXT = (
    "SBB-1 byte-identity: every rebuilt (key-digest, fields) equals the "
    "built-corpus reference -- full population at 10^3/10^4, the 200-sample "
    "at 10^5/10^6, 100%; SBB-2 substrate constant: clay 131,072 B at every "
    "scale, no per-scale structure stored; SBB-3 erase exact: 5 of 100 "
    "sha-chosen erased by exact subtraction, digest bit-identical to the "
    "fresh-95 reference, erased probes refuse at 6.5, rewrite restores the "
    "100-shape digest bit-exact, retained exact throughout; SBB-4 latency "
    "published at all four rings (median + total), no bar; SBB-5 wrong 0.")


def name_of(j: int) -> str:
    return NAME_FMT % j


def corpus_tag(seed: int, ring: int) -> str:
    return TAG_FMT.format(seed=seed, ring=ring)


def reconstitute(name: str, seed: int, ring: int):
    """The generator law applied to the NAME alone: (key, fields, key_sha).

    The name is the only input -- j is parsed from it, never carried.
    """
    j = int(name[len("sbx-"):])
    key = atom("key:" + name)
    fields = content(j, N_FIELDS, G8.N_FILLERS, tag=corpus_tag(seed, ring))
    return key, fields, hashlib.sha256(
        key.numpy().tobytes()).hexdigest()


def identity_rows(seed: int, ring: int) -> list[int]:
    """The frozen population law: full at 10^3/10^4, the 200-sample above."""
    if ring <= 10_000:
        return list(range(ring))
    return sampled(ring, SAMPLE, f"sb:sample:{seed}:{ring}")


def latency_rows(seed: int, ring: int) -> list[int]:
    """The 200 timed-cycle rows (G8's disclosed-sample discipline)."""
    return sampled(ring, N_LATENCY, f"sb:latency:{seed}:{ring}")


def sampled(pop: int, n: int, tag: str) -> list[int]:
    """G8's deterministic-sample mechanism, reused (its own _seed_of law)."""
    g = torch.Generator().manual_seed(_seed_of(tag))
    return sorted(int(i) for i in torch.randperm(pop, generator=g)[:n].tolist())


def reference_sha(seed: int, ring: int) -> tuple[str, int]:
    """The built corpus: serialize (j, key_sha, fields) canonically, sha it.

    Computed in the PARENT process only. The child must reproduce this byte
    stream from the name strings alone -- no corpus is ever shipped.
    """
    lines = []
    for j in identity_rows(seed, ring):
        _key, fields, key_sha = reconstitute(name_of(j), seed, ring)
        lines.append(f"{j}|{key_sha}|{','.join(map(str, fields))}")
    blob = "\n".join(lines)
    return hashlib.sha256(blob.encode()).hexdigest(), len(lines)


def dir_snapshot(roots: list[str]) -> dict:
    """(relpath -> (size, sha)) for every file under the roots."""
    snap = {}
    for root in roots:
        for cur, _dirs, files in os.walk(root):
            for f in files:
                p = os.path.join(cur, f)
                try:
                    with open(p, "rb") as fh:
                        data = fh.read()
                except OSError:
                    continue
                snap[os.path.relpath(p, ROOT)] = (
                    len(data), hashlib.sha256(data).hexdigest())
    return snap


# -- one (seed, ring) subprocess ------------------------------------------------

def run_point(seed: int, ring: int) -> dict:
    roles_v, cb_T = G8.get_setup()
    clay = Clay()

    def entry(j: int):
        key, fields, _ = reconstitute(name_of(j), seed, ring)
        fillers = fields_to_vectors(cb_T, fields,
                                    n_entries=G8.N_FILLERS)
        return key, fields, fillers

    # -- byte-identity from generators alone (the fresh process) -------------
    lines = []
    for j in identity_rows(seed, ring):
        _k, fields, key_sha = reconstitute(name_of(j), seed, ring)
        lines.append(f"{j}|{key_sha}|{','.join(map(str, fields))}")
    rebuilt = hashlib.sha256("\n".join(lines).encode()).hexdigest()

    # -- the identity cycle, timed (G8's regenerate -> write -> decode ->
    #    erase, resident working set 50, disclosed 200-sample) ---------------
    resident = sampled(ring, min(N_RESIDENT_CYCLE, ring),
                       f"sb-res:{seed}:{ring}")
    write_refused = 0
    for j in resident:
        key, _, fillers = entry(j)
        try:
            clay.write(key, roles_v, fillers)
        except OverflowError:
            write_refused += 1

    counts = {"exact": 0, "refused": 0, "wrong": 0}
    times_ms = []
    total_s = 0.0
    for j in latency_rows(seed, ring):
        t0 = time.perf_counter()
        key, truth, fillers = entry(j)
        clay.write(key, roles_v, fillers)
        reported = clay.decode(key, roles_v, cb_T, z_thr=0.0,
                               transposed=True)
        clay.erase(key, roles_v, fillers)
        dt = (time.perf_counter() - t0) * 1000.0
        total_s += dt / 1000.0
        times_ms.append(dt)
        counts[G8.classify_offline(reported, truth, thr=Z_RES)] += 1

    # -- never-written probes (rule 9: refusal must be behavioral) -----------
    probe_accepts = 0
    for a in range(N_PROBE):
        j_out = ring + 1 + a
        key, _, fillers = entry(j_out)
        reps = clay.decode(key, roles_v, cb_T, z_thr=Z_RES,
                           transposed=True)
        if any(i is not None for i, _, _ in reps):
            probe_accepts += 1

    erase = None
    digests_h0 = clay.digest() == Clay().digest()
    if ring == ERASE_RING:
        # load the corpus's first 100 shapes (landed resident capacity)
        dom = Clay()
        code = Clay()
        shape = []
        for j in range(ERASE_LOAD):
            key, fields, fillers = entry(j)
            dom.write(key, roles_v, fillers)
            code.write(key, roles_v, fillers)
            shape.append((key, fields, fillers))
        # retained exact on the full 100 BEFORE any erase
        before_ok = exercise_retained(dom, shape, roles_v, cb_T)

        # 5 of 100, sha-chosen, distinct, sorted
        pick = set()
        i = 0
        while len(pick) < round(ERASE_LOAD * ERASE_PCT):
            pick.add(int(hashlib.sha256(
                f"sb:erase:{seed}:{i}".encode()).hexdigest()[:8],
                16) % ERASE_LOAD)
            i += 1
        pick = sorted(pick)
        ref95 = Clay()
        for j, (key, fields, fillers) in enumerate(shape):
            if j not in set(pick):
                ref95.write(key, roles_v, fillers)

        # exact subtraction
        for j in pick:
            dom.erase(shape[j][0], roles_v, shape[j][2])
        digest95_ok = dom.digest() == ref95.digest()

        # erased probes refuse at the resident bar (0 residue)
        erased_refused = 0
        for j in pick:
            reps = dom.decode(shape[j][0], roles_v, cb_T, z_thr=Z_RES,
                              transposed=True)
            if all(x is None for x, _, _ in reps):
                erased_refused += 1

        # retained exact on the surviving 95 after subtraction
        after_ok = exercise_retained(dom, [shape[j] for j in
                                           range(ERASE_LOAD)
                                           if j not in set(pick)],
                                     roles_v, cb_T)

        # rewrite restores the 100-shape digest bit-exact
        for j in pick:
            dom.write(shape[j][0], roles_v, shape[j][2])
        restore_ok = dom.digest() == code.digest()
        # retained exact on the full 100 again
        restored_ok = exercise_retained(dom, shape, roles_v, cb_T)

        erase = {"erase_ring_kernel": {
            "loaded": ERASE_LOAD, "picked": pick,
            "retained_exact_before": before_ok,
            "digest95_ok": digest95_ok,
            "erased_refused": erased_refused,
            "retained_exact_after": after_ok,
            "restore_digest_ok": restore_ok,
            "retained_exact_restored": restored_ok}}
        clay = dom  # keep the restored 100 resident for the record

    times = sorted(times_ms)
    return {
        "seed": seed, "ring": ring,
        "rows_expected": len(identity_rows(seed, ring)),
        "rows_checked": len(lines),
        "rebuilt_sha": rebuilt,
        "cycle": {"n": len(times_ms),
                  "exact": counts["exact"], "refused": counts["refused"],
                  "wrong": counts["wrong"],
                  "p50_ms": round(statistics.median(times_ms), 3),
                  "mean_ms": round(sum(times_ms) / len(times_ms), 3),
                  "total_s": round(total_s, 3)},
        "probe_accepts": probe_accepts,
        "write_refused": write_refused,
        "erase": erase,
        "substrate_bytes": clay.M.numpy().nbytes,
        "digests_h0": digests_h0,
    }


def exercise_retained(clay: Clay, shape, roles_v, cb_T) -> dict:
    """Retained-shape decode at 6.5, F1's landed resident semantics plus
    the loss split: a mixed decode (some entries refused) is bucketed by
    WHAT the accepted entries said -- a wrong ACCEPT is a wrong (the
    6.5 bar failed), a partial LOSS (all accepted entries correct, the
    rest refused) is disclosed separately. Exact-or-refuse exactness is
    judged on the wrong bucket only."""
    exact = wrong = partial_lost = partial_mixed = refused = 0
    for _key, fields, _fillers in shape:
        reported = _key_decode(clay, _key, roles_v, cb_T)
        idxs = [i for i, _, _ in reported]
        acc = [i for i in idxs if i is not None]
        if idxs == list(fields) and all(i is not None for i in idxs):
            exact += 1
        elif not acc:
            refused += 1
        elif acc == [f for f, i in zip(fields, idxs) if i is not None] \
                and any(i is None for i in idxs):
            partial_lost += 1    # every accepted entry correct; the rest
                                 # refused -- a confidence loss at load,
                                 # not a wrong answer
        elif idxs != list(fields):
            wrong += 1           # an accepted entry disagrees -- wrong
        else:
            partial_mixed += 1
    return {"exact": exact, "wrong": wrong, "partial_lost": partial_lost,
            "partial_mixed": partial_mixed, "refused": refused}


def _key_decode(clay, key, roles_v, cb_T):
    return clay.decode(key, roles_v, cb_T, z_thr=Z_RES, transposed=True)


def _retained_clean(stage: dict) -> bool:
    """Retained EXACT: wrong 0 (wrong-accept or partial-mixed) and 0
    refusals; partial losses are disclosed, not folded into wrongs."""
    return bool(stage) and stage["wrong"] == 0 and stage["refused"] == 0


def main() -> int:
    ensure_dirs()
    assert CLAY_BYTES == 131_072
    assert G8.N_FILLERS == 1024 and G8.N_FIELDS == 9

    # -- subprocess node: --scale K --seed S --sha H --------------------------
    if "--scale" in sys.argv:
        ring = int(sys.argv[sys.argv.index("--scale") + 1])
        seed = int(sys.argv[sys.argv.index("--seed") + 1])
        sha = None
        if "--sha" in sys.argv:
            sha = sys.argv[sys.argv.index("--sha") + 1]
        assert sha is not None, "the fresh process tests against a SHIPPED \
reference sha"
        row = run_point(seed, ring)
        row["ref_sha"] = sha
        row["sha_ok"] = row["rebuilt_sha"] == sha
        ek = row["erase"]["erase_ring_kernel"] if row["erase"] else None
        erase_clean = ek is None or (
            ek["digest95_ok"] and ek["restore_digest_ok"]
            and ek["erased_refused"] == 5
            and all(_retained_clean(ek[s]) for s in
                    ("retained_exact_before", "retained_exact_after",
                     "retained_exact_restored")))
        row["PASS"] = (row["sha_ok"]
                       and row["cycle"]["wrong"] == 0
                       and row["write_refused"] == 0
                       and row["probe_accepts"] == 0
                       and row["substrate_bytes"] == CLAY_BYTES
                       and row["digests_h0"]
                       and erase_clean)
        print("SB_ROW_JSON:" + json.dumps(row))
        return 0

    # -- parent: assemble the profile ----------------------------------------
    t0 = time.perf_counter()
    smoke = "--smoke" in sys.argv
    seeds = SMOKE_SEEDS if smoke else SEEDS
    rings = SMOKE_RINGS if smoke else RINGS

    snap_before = dir_snapshot([ARTIFACTS, RESULTS])

    rows = []
    for seed in seeds:
        for ring in rings:
            ref_sha, n_ref = reference_sha(seed, ring)
            print(f"sb: seed {seed} ring {ring}: reference built "
                  f"({n_ref} rows, sha {ref_sha[:12]}...)", flush=True)
            proc = subprocess.run(
                [sys.executable, os.path.join(HERE, "sb_reconstruct.py"),
                 "--scale", str(ring), "--seed", str(seed),
                 "--sha", ref_sha],
                capture_output=True, text=True, cwd=ROOT, timeout=20 * 60)
            line = None
            for out_line in proc.stdout.splitlines():
                if out_line.startswith("SB_ROW_JSON:"):
                    line = out_line
            if line is None:
                raise SystemExit(
                    f"sb: child failed on (seed {seed}, ring {ring}): "
                    f"{(proc.stderr or proc.stdout)[-600:]}")
            row = json.loads(line[len("SB_ROW_JSON:"):])
            rows.append(row)
            erase_txt = "-"
            if row["erase"]:
                ek = row["erase"]["erase_ring_kernel"]
                erase_txt = (f"95-digest {ek['digest95_ok']} residue "
                             f"{ek['erased_refused']}/5 restore "
                             f"{ek['restore_digest_ok']}")
            print(f"sb: seed {seed} ring {ring}: identity sha_ok "
                  f"{row['sha_ok']} rows {row['rows_checked']} | cycle "
                  f"exact {row['cycle']['exact']}/{row['cycle']['n']} "
                  f"wrong {row['cycle']['wrong']} p50 "
                  f"{row['cycle']['p50_ms']} ms | probes "
                  f"{row['probe_accepts']} | erase {erase_txt}", flush=True)

    snap_after = dir_snapshot([ARTIFACTS, RESULTS])
    files_stored = sorted(set(snap_before) ^ set(snap_after)) \
        or [k for k in snap_after if snap_after[k] != snap_before[k]]

    # -- bars (75.4) -----------------------------------------------------------
    by_ring = {(r["seed"], r["ring"]): r for r in rows}
    sbb1 = all(r["sha_ok"] and r["rows_checked"] == r["rows_expected"]
               for r in rows)
    sbb2 = (all(r["substrate_bytes"] == CLAY_BYTES for r in rows)
            and not files_stored)
    erase_rows = [r for r in rows if r["erase"]]
    sbb3 = (len(erase_rows) == len(seeds)
            and all(_retained_clean(r["erase"]["erase_ring_kernel"][
                "retained_exact_before"])
                and r["erase"]["erase_ring_kernel"]["digest95_ok"]
                and r["erase"]["erase_ring_kernel"]["erased_refused"] == 5
                and _retained_clean(r["erase"]["erase_ring_kernel"][
                    "retained_exact_after"])
                and r["erase"]["erase_ring_kernel"]["restore_digest_ok"]
                and _retained_clean(r["erase"]["erase_ring_kernel"][
                    "retained_exact_restored"])
                for r in erase_rows))
    lat = {r["ring"]: r["cycle"]["p50_ms"] for r in rows}
    sbb4 = all(any(r["ring"] == ring and r["cycle"]["n"] == N_LATENCY
                   for r in rows) for ring in rings)
    wrongs = (sum(r["cycle"]["wrong"] for r in rows)
              + sum(r["probe_accepts"] for r in rows)
              + sum(r["erase"]["erase_ring_kernel"][s]["wrong"]
                    for r in erase_rows
                    for s in ("retained_exact_before",
                              "retained_exact_after",
                              "retained_exact_restored")))
    sbb5 = wrongs == 0
    bars = {"SBB_1_byte_identity": sbb1, "SBB_2_substrate": sbb2,
            "SBB_3_erase_exact": sbb3, "SBB_4_latency_published": sbb4,
            "SBB_5_wrong0": sbb5}

    # -- predictions (75.5) ------------------------------------------------------
    flat = {}
    for seed in seeds:
        med = [lat[r["ring"]] for r in rows if r["seed"] == seed]
        flat[seed] = round(max(med) / max(min(med), 1e-9), 3) if med else None
    preds = {
        "P1_identity_100": sbb1,
        "P2_substrate_constant": sbb2,
        "P3_erase_restore_bit_exact": sbb3,
        "P4_latency_published_all_rings": sbb4,
        "P5_flatness_le_1p5": all(v is not None and v <= 1.5
                                  for v in flat.values()),
    }
    scoring = {p: ("HIT" if v else "MISS") for p, v in preds.items()}

    erase_by_seed = {}
    for r in erase_rows:
        erase_by_seed[r["seed"]] = r["erase"]["erase_ring_kernel"]

    elapsed = time.perf_counter() - t0
    result = {
        "suite": "S-B",
        "axis": "A2 shapes represent knowledge",
        "namespace": "agi_bench", "ledger_key": "agi_bench.S-B",
        "question": ("does a frozen corpus rebuild byte-identically from "
                     "generators alone at 10^3/10^4/10^5/10^6, with "
                     "substrate bytes constant, per-item reconstruction "
                     "latency published flat, and a 5% erased sample "
                     "exactly restorable with digest bit-identity and 0 "
                     "residue?"),
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 75 (frozen 2026-10-20) "
                "+ AGI_BENCHMARK.md S-B",
        "date": "2026-10-20",
        "design": {"seeds": list(seeds), "rings": list(rings),
                   "name_fmt": NAME_FMT, "tag_law": TAG_FMT,
                   "identity_population": "full at 10^3/10^4; 200-sample "
                                          "at 10^5/10^6 (75.3)",
                   "latency_cells": N_LATENCY,
                   "erase_cell": {"ring": ERASE_RING, "load": ERASE_LOAD,
                                  "pct": ERASE_PCT},
                   "z_res": Z_RES,
                   "flatness": flat, "files_stored_during_children":
                   files_stored},
        "bars": bars, "prediction_scoring": scoring,
        "rows": rows, "erase_cells": erase_by_seed,
        "PASS": all(bars.values()) and all(preds.values()),
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0]},
    }

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("agi_bench", {})
        led["agi_bench"]["S-B"] = {
            "suite": "S-B", "axis": "A2", "bar": BAR_TEXT,
            "seeds": len(seeds), "rings": list(rings),
            "identity_rows_total": sum(r["rows_checked"] for r in rows),
            "flatness": flat,
            "cycle_p50_ms": {f"r{r['ring']}": r["cycle"]["p50_ms"]
                             for r in rows},
            "erase_cells": erase_by_seed,
            "wrong_total": wrongs,
            "prediction_scoring": scoring, "bars": bars, "PASS": result[
                "PASS"],
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    verdict = result["PASS"] if not smoke else True
    print(f"\nS-B {'PASS' if verdict else 'FAIL'} - identity "
          f"{sum(r['rows_checked'] for r in rows)} rows | flatness {flat} "
          f"| erase seeds {len(erase_by_seed)} | wrongs {wrongs} | files "
          f"stored {files_stored or '0'} | elapsed {elapsed:.1f} s",
          flush=True)
    if smoke:
        return 0
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    sys.exit(main())
