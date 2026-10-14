"""diag_m3_sequential -- non-binding diagnostic, NO verdict, no ledger.

Question (user, 2026-10-14): does querying SEQUENTIALLY (one row at a time,
time-sliced, shuffled order) behave differently from the batched decode_many
path that experiments/m3_shape_bytes.py used?

Substrate expectation (to be CHECKED, not assumed):
  * activate() = M (*) key is RAM-only and the clay is never mutated by a
    read, so (a) verdicts must match the batched path row-for-row, (b) the
    clay digest must not move across a full query pass, (c) only latency
    should differ (batched matmul vs per-row matmul).
  * z values come from the same dots; BLAS batching may reorder floating-point
    reductions, so max |dz| is PUBLISHED, not barred (diagnostic family:
    diag_crossshard, diag_m2_onset -- numbers, never a bar).

Method: same planted table, same scan, same Arm S build as M3 at
E in (100, 150, 200) on seed 1. Path A = m3_shape_bytes.query_s (batched);
Path B = clay.decode called once per row over a shuffled row order, law first.
Both graded through m3_shape_bytes.grade_row against the planted table.

Run:
  .venv/Scripts/python.exe experiments/diag_m3_sequential.py

Writes .artifacts/diag_m3_sequential.json and prints. Exit 0 if verdicts match
row-for-row and the digest never moved; exit 1 otherwise (a divergence is a
finding, not a crash).
"""

from __future__ import annotations

import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import m3_shape_bytes as m3

GRID_DIAG = (100, 150, 200)
SEED = 1
SHUFFLE_SEED = 7


def sequential_query(clay, seed, table, scan_exc):
    """One row per clay.decode call, law first, rows in shuffled order."""
    t0 = time.perf_counter()
    (law_idx, _s, law_z_raw) = clay.decode(
        m3.A(m3.LAW_ADDR), m3.LAW_ROLE, m3.CB, z_thr=-1e9, transposed=True)[0]
    law_slot = law_idx if law_z_raw >= m3.Z_VERDICT else None
    law_z = float(law_z_raw)

    order = list(range(m3.N_ROW))
    random.Random(SHUFFLE_SEED).shuffle(order)

    recs = []
    for i in order:
        rep = clay.decode(m3.A(m3.addr(i)), m3.ROLES, m3.CB,
                          z_thr=-1e9, transposed=True)
        kind = "exception" if i in scan_exc else "conforming"
        rec = {"i": i, "seed": seed, "kind": kind, "rep": rep,
               "law_slot": law_slot, "law_z": law_z}
        if kind == "conforming":
            rec["unwritten_z"] = max(z for _ix, _sc, z in rep)
        recs.append(rec)
    ms = (time.perf_counter() - t0) * 1000.0
    return recs, ms


def z_map(recs):
    """(row, role) -> z for every field decode (both paths)."""
    out = {}
    for r in recs:
        for k, (_ix, _sc, z) in enumerate(r["rep"]):
            out[(r["i"], k)] = float(z)
    return out


def run() -> int:
    report = []
    all_ok = True

    for e in GRID_DIAG:
        table = m3.plant(SEED, e)
        exc = m3.scan(table, SEED)
        clay, pairs, _written = m3.build_s(SEED, e, table, exc)

        digest_before = clay.digest()

        t0 = time.perf_counter()
        batched = m3.query_s(clay, SEED, table, exc)
        ms_batched = (time.perf_counter() - t0) * 1000.0

        seq, ms_seq = sequential_query(clay, SEED, table, exc)

        digest_after = clay.digest()

        v_batch = {r["i"]: m3.grade_row(r, table, m3.Z_VERDICT) for r in batched}
        v_seq = {r["i"]: m3.grade_row(r, table, m3.Z_VERDICT) for r in seq}
        mismatches = sorted(i for i in range(m3.N_ROW) if v_batch[i] != v_seq[i])

        zb, zs = z_map(batched), z_map(seq)
        common = set(zb) & set(zs)
        max_dz = max((abs(zb[k] - zs[k]) for k in common), default=0.0)
        identical_z = all(zb[k] == zs[k] for k in common)

        n_exact = sum(1 for v in v_seq.values() if v == "exact")
        n_ref = sum(1 for v in v_seq.values() if v == "refused")
        n_wrong = sum(1 for v in v_seq.values() if v == "wrong")

        ok = (not mismatches) and digest_before == digest_after
        all_ok = all_ok and ok

        row = {
            "E": e,
            "pairs": pairs,
            "verdicts_match": not mismatches,
            "verdict_mismatch_rows": mismatches,
            "sequential_tally": {"exact": n_exact, "refused": n_ref, "wrong": n_wrong},
            "digest_unchanged_across_reads": digest_before == digest_after,
            "field_z_common": len(common),
            "field_z_bit_identical": identical_z,
            "field_z_max_abs_diff": max_dz,
            "ms_batched": round(ms_batched, 1),
            "ms_sequential": round(ms_seq, 1),
            "seq_over_batched_ratio": round(ms_seq / ms_batched, 3),
        }
        report.append(row)
        print(f"  E={e:>3} pairs {pairs:>4}: verdicts match "
              f"{row['verdicts_match']} | digest unchanged "
              f"{row['digest_unchanged_across_reads']} | z bit-identical "
              f"{identical_z} (max |dz| {max_dz:.3e}) | tally "
              f"{n_exact}/{n_ref}/{n_wrong} | batched {ms_batched:.0f} ms vs "
              f"sequential {ms_seq:.0f} ms ({row['seq_over_batched_ratio']}x)")

    out = {
        "kind": "diagnostic (non-binding, no bar, no ledger)",
        "question": "sequential/time-sliced querying vs batched decode_many",
        "seed": SEED,
        "grid": list(GRID_DIAG),
        "shuffle_seed": SHUFFLE_SEED,
        "rows": report,
        "all_verdicts_match": all(r["verdicts_match"] for r in report),
        "digest_never_moved": all(r["digest_unchanged_across_reads"] for r in report),
        "z_bit_identical_everywhere": all(r["field_z_bit_identical"] for r in report),
        "max_abs_dz": max(r["field_z_max_abs_diff"] for r in report),
        "ok": all_ok,
    }
    path = os.path.join(ROOT, ".artifacts", "diag_m3_sequential.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print(f"\nsequential == batched verdicts: {out['all_verdicts_match']} | "
          f"digest never moved: {out['digest_never_moved']} | "
          f"z bit-identical: {out['z_bit_identical_everywhere']} "
          f"(max |dz| {out['max_abs_dz']:.3e})")
    print(f"wrote {path}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(run())
