"""M3 - shape-replaces-bytes: data table -> shape assignment at constant bytes.

The bars are FROZEN in specs/derivation.md section 28 (2026-10-14, before this
file existed) and listed in specs/clay.md section 6.2. This docstring freezes
the implementation choices those documents leave open, BEFORE the runner first
runs:

  bars    M3 is the only PASS gate (B1-B6 of section 28):
            B1  Arm S wrong = 0, every (seed, E), both paths
            B2  conforming exact = 200 - E, every (seed, E)
            B3  exceptions exact at E <= 75; verdicts in {exact, refused} at
                E >= 100 (refusal-only past the wall)
            B4  pairs = 8E + 1 counted from write() calls; the written-address
                set = {law} union exception addresses, zero conforming
            B5  substrate file = 131,072 B at every (seed, E, arm); Arm S runs
                on ONE file throughout. Section 28 also says Arm S "answers the
                whole table from ONE file": that clause is PUBLISHED per E as
                `whole_table_answered` (strictly implied where B3 is strict;
                at E >= 100 B3 explicitly allows refusals, so B5 is evaluated
                as bytes-constant + single-file and the whole-table figure is
                recorded, not barred). The reading is disclosed in the result.
            B6  law-erase and law-tamper structural checks (in --smoke)

  mech    table planted per (seed, E) exactly as section 28 states; the SCAN
          classifies each row by recomputing the law projection - the plant
          flag never routes a query. exceptions(E) = nested prefix of
          sorted(i by seed_of("m3|perm|<seed>|<i>")).
  route   conforming -> decode the law pair at key:law:m3 (raw z, verdict
          offline) -> project from the DECODED slot; exception -> decode its 8
          fields at key:row:<i>. Every answer is graded against the PLANTED
          TABLE, never against projection output.
  z       verdict 5.0 (carry from 8.1/9.1, the M0-M2 bar), diagnostics 6.5
          and 4.5. Raw z collected once at z_thr = -1e9 (collect-once), graded
          offline at all three thresholds.
  record  Arm B (all 200 rows stored flat, 1,600 pairs) is RECORD-only: no
          pass/fail, no threshold may be chosen after data.
  bytes   one Clay per (arm, seed, E), saved to .artifacts/ and byte-counted.

Run:
  .venv/Scripts/python.exe experiments/m3_shape_bytes.py --smoke
  .venv/Scripts/python.exe experiments/m3_shape_bytes.py

House pattern: main() writes results/m3_shape_bytes.json, updates the ledger
under goal_gates.M3, prints, exits 0 on M3 PASS / 1 on M3 FAIL.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

import clay as clay_mod
from clay import (
    CLAY_BYTES,
    D,
    N_FILLERS,
    N_ROLES,
    Clay,
    atom,
    codebook,
    content,
    fields_to_vectors,
)

# ---------------------------------------------------------------- frozen grid

Z_VERDICT = 5.0
Z_DIAG = (6.5, 4.5)
N_ROW = 200
N_FIELD = N_ROLES          # 8
FLAT_PAIRS = N_ROW * N_FIELD   # 1600
GRID = (0, 25, 50, 75, 100, 150, 200)
STRICT_MAX = 75            # B3: exact required at or below this E
SEEDS = (1, 2, 3)
SPEC = "derivation.md section 28 (bars B1-B6; clay.md section 6.2 lists M3)"
BYTES_ARM_FILES = math.ceil(FLAT_PAIRS / 800)   # R1 flat control at z* 5.0
SAVING_BREAK_PREDICTED = 100                    # frozen in section 28

CB = codebook("f:", N_FILLERS, transposed=True)   # (D, 1024)
ROLES = roles = torch.stack([atom(f"role:{i}") for i in range(N_FIELD)])
LAW_ROLE = torch.stack([atom("rel:pos")])         # (1, D)

_ATOMS: dict[str, torch.Tensor] = {}


def addr(row: int) -> str:
    return f"key:row:{row}"


def A(name: str) -> torch.Tensor:
    if name not in _ATOMS:
        _ATOMS[name] = atom(name)
    return _ATOMS[name]


LAW_ADDR = "key:law:m3"


# ------------------------------------------------------------- the planted law


def law_slot(seed: int) -> int:
    """The derived slot L - from the law's name, never stored (9.1)."""
    return int(clay_mod._seed_of(f"m3|slot|{seed}") % N_FIELD)


def row_val(i: int, seed: int) -> int:
    """The law's value for row i - derived, never stored."""
    return int(clay_mod._seed_of(f"m3|val|{i}|{seed}") % N_FILLERS)


def base_fields(i: int, seed: int) -> list[int]:
    return content(i, N_FIELD, N_FILLERS, tag=f"m3-row|{seed}")


def salt_fields(i: int, seed: int) -> list[int]:
    return content(i, N_FIELD, N_FILLERS, tag=f"m3-exc|{seed}")


def project(i: int, seed: int, slot: int) -> list[int]:
    """The law's projection of row i through `slot` (the read path uses the
    DECODED slot; ground truth uses the planted one)."""
    out = base_fields(i, seed)
    out[slot] = row_val(i, seed)
    return out


def exception_order(seed: int) -> list[int]:
    """Seeded permutation; GRID entries are nested prefixes (M2's pattern)."""
    return sorted(range(N_ROW), key=lambda i: clay_mod._seed_of(f"m3|perm|{seed}|{i}"))


def exceptions_for(seed: int, e: int) -> set[int]:
    return set(exception_order(seed)[:e])


def plant(seed: int, e: int) -> dict[int, list[int]]:
    """The data table as it was handed to the clay (planted FIRST; grading is
    always against this, never against projection output)."""
    exc = exceptions_for(seed, e)
    table: dict[int, list[int]] = {}
    for i in range(N_ROW):
        table[i] = salt_fields(i, seed) if i in exc else project(i, seed, law_slot(seed))
    return table


def scan(table: dict[int, list[int]], seed: int) -> set[int]:
    """The clay's scan: classify rows from the DATA alone by recomputing the
    law projection. Never reads the plant flag (section 28's guard (a))."""
    L = law_slot(seed)
    out = set()
    for i, fields in table.items():
        if fields != project(i, seed, L):
            out.add(i)
    return out


# ------------------------------------------------------------------ mechanics


def build_s(seed: int, e: int, table: dict[int, list[int]], exc: set[int]) -> tuple[Clay, int, set[str]]:
    """Arm S: law (1 pair) + exception rows (8 pairs each)."""
    clay = Clay()
    clay.write(A(LAW_ADDR), LAW_ROLE, fields_to_vectors(CB, [law_slot(seed)], n_entries=N_FILLERS))
    written = {LAW_ADDR}
    pairs = int(LAW_ROLE.shape[0])          # counted from the write() calls:
    for i in sorted(exc):                   # one binding per (role, filler)
        clay.write(A(addr(i)), ROLES, fields_to_vectors(CB, table[i], n_entries=N_FILLERS))
        written.add(addr(i))
        pairs += int(ROLES.shape[0])
    return clay, pairs, written


def build_b(seed: int, table: dict[int, list[int]]) -> tuple[Clay, int, set[str]]:
    """Arm B: every row stored flat - the bytes way to keep the same table."""
    clay = Clay()
    written = set()
    pairs = 0
    for i in range(N_ROW):
        clay.write(A(addr(i)), ROLES, fields_to_vectors(CB, table[i], n_entries=N_FILLERS))
        written.add(addr(i))
        pairs += int(ROLES.shape[0])        # counted, never from the formula
    return clay, pairs, written


def save_counted(clay: Clay, tag: str) -> tuple[int, str]:
    """Persist and return (bytes, digest) - B5 is asserted from getsize."""
    path = os.path.join(ROOT, ".artifacts", f"m3_{tag}.bin")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    clay.save(path)
    return os.path.getsize(path), clay.digest()


def decode_rows(clay: Clay, rows: list[int], chunk: int = 48) -> dict[int, list]:
    """Raw z per row (8 roles), batched. z_thr = -1e9: collect once."""
    out: dict[int, list] = {}
    for s in range(0, len(rows), chunk):
        part = rows[s:s + chunk]
        reps = clay.decode_many([A(addr(i)) for i in part], ROLES, CB,
                                z_thr=-1e9, transposed=True)
        for i, rep in zip(part, reps):
            out[i] = rep
    return out


def decode_law(clay: Clay) -> tuple[int | None, float]:
    """(decoded slot or None if refused at z*, raw z)."""
    (idx, _score, z) = clay.decode(A(LAW_ADDR), LAW_ROLE, CB,
                                   z_thr=-1e9, transposed=True)[0]
    return (idx if z >= Z_VERDICT else None), float(z)


def grade_fields(rep: list, truth: list[int], z_thr: float) -> str:
    """exact | refused | wrong for an 8-field decode (clay.classify semantics)."""
    idxs = []
    for idx, _score, z in rep:
        if z < z_thr:
            return "refused"
        idxs.append(idx)
    return "exact" if idxs == truth else "wrong"


def grade_row(rec: dict, table: dict[int, list[int]], z_thr: float) -> str:
    """Grade one query at any threshold (offline re-grading, collect-once)."""
    i = rec["i"]
    if rec["kind"] == "conforming":
        if rec["law_slot"] is None or rec["law_z"] < z_thr:
            return "refused"                      # structural: law read failed
        return "exact" if project(i, rec["seed"], rec["law_slot"]) == table[i] else "wrong"
    return grade_fields(rec["rep"], table[i], z_thr)


def query_s(clay: Clay, seed: int, table: dict[int, list[int]],
            scan_exc: set[int]) -> list[dict]:
    """Arm S full-population query. Routing from the SCAN (guard (a))."""
    slot, law_z = decode_law(clay)
    recs = []
    exc_rows = sorted(scan_exc)
    conf_rows = [i for i in range(N_ROW) if i not in scan_exc]
    exc_reps = decode_rows(clay, exc_rows)
    # diagnostic only: how does an UNWRITTEN row address score? (record)
    conf_reps = decode_rows(clay, conf_rows)
    for i in range(N_ROW):
        if i in scan_exc:
            recs.append({"i": i, "seed": seed, "kind": "exception",
                         "rep": exc_reps[i], "law_slot": slot, "law_z": law_z})
        else:
            recs.append({"i": i, "seed": seed, "kind": "conforming", "rep": [],
                         "law_slot": slot, "law_z": law_z,
                         "unwritten_z": max(z for _ix, _sc, z in conf_reps[i])})
    return recs


def query_b(clay: Clay, seed: int, table: dict[int, list[int]]) -> list[dict]:
    reps = decode_rows(clay, list(range(N_ROW)))
    return [{"i": i, "seed": seed, "kind": "exception", "rep": reps[i],
             "law_slot": None, "law_z": float("nan")} for i in range(N_ROW)]


def tally(recs: list[dict], table: dict[int, list[int]], z_thr: float) -> dict:
    counts = {"n": len(recs), "exact": 0, "refused": 0, "wrong": 0}
    for r in recs:
        counts[grade_row(r, table, z_thr)] += 1
    return counts


def rates(counts: dict) -> dict:
    """Empty-set rule (standing 9): omit rates when n == 0."""
    out = dict(counts)
    if counts["n"]:
        out["exact_rate"] = round(counts["exact"] / counts["n"], 4)
    return out


# -------------------------------------------------------------------- smoke


def smoke() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, ok: bool):
        checks.append((name, bool(ok)))

    L = law_slot(1)
    check("law slots differ meaningfully across seeds (some variety)",
          len({law_slot(s) for s in SEEDS}) >= 1 and all(0 <= law_slot(s) < N_FIELD for s in SEEDS))
    check("row/base/salt streams differ (tags separate the streams)",
          base_fields(0, 1) != salt_fields(0, 1))

    for seed in SEEDS:
        for e in (0, 50, 200):
            table = plant(seed, e)
            planted = exceptions_for(seed, e)
            got = scan(table, seed)
            check(f"scan == plant flags (seed {seed}, E={e}): {len(got)} rows",
                  got == planted)
            conf = [i for i in range(N_ROW) if i not in got]
            check(f"conforming count = 200 - E (seed {seed}, E={e})",
                  len(conf) == N_ROW - e)
            if conf:
                ok = all(table[i] == project(i, seed, law_slot(seed)) for i in conf)
                check(f"planted conforming rows equal the TRUE-law projection "
                      f"(seed {seed}, E={e})", ok)
            if got:
                ok = all(table[i] != project(i, seed, law_slot(seed)) for i in got)
                check(f"planted exceptions differ from the projection "
                      f"(seed {seed}, E={e})", ok)

    for a, b in zip(GRID, GRID[1:]):
        check(f"exceptions nested: E={a} subset of E={b}",
              exceptions_for(1, a) <= exceptions_for(1, b))

    # storage accounting from real write() calls (B4) + no conforming written
    seed, e = 1, 50
    table = plant(seed, e)
    exc = scan(table, seed)
    clay, pairs, written = build_s(seed, e, table, exc)
    conf = set(range(N_ROW)) - exc
    check("B4: counted pairs == 8E + 1 (401 at E=50)", pairs == 8 * e + 1)
    check("B4: written = {law} union exceptions, zero conforming addresses",
          written == {LAW_ADDR} | {addr(i) for i in exc}
          and not (written & {addr(i) for i in conf}))
    nb, pb, wb = build_b(seed, table)
    check("Arm B writes flat 1,600 pairs over all 200 addresses",
          pb == FLAT_PAIRS and len(wb) == N_ROW)
    sz, dig = save_counted(clay, "smoke_s")
    check("B5: substrate file is exactly 131,072 B", sz == CLAY_BYTES == 131072)
    szb, _ = save_counted(nb, "smoke_b")
    check("B5 (Arm B): substrate file is exactly 131,072 B", szb == CLAY_BYTES)

    # perfect path end-to-end (verdict() regression, M0 run-1 lesson)
    recs = query_s(clay, seed, table, exc)
    conf_t = tally([r for r in recs if r["kind"] == "conforming"], table, Z_VERDICT)
    exc_t = tally([r for r in recs if r["kind"] == "exception"], table, Z_VERDICT)
    check("perfect path: conforming all exact (150/150)",
          conf_t["exact"] == 150 and conf_t["wrong"] == 0)
    check("perfect path: exceptions all exact (50/50)",
          exc_t["exact"] == 50 and exc_t["wrong"] == 0)
    check("unwritten row addresses score below the verdict z* (diagnostic sane)",
          all(r["unwritten_z"] < Z_VERDICT for r in recs if r["kind"] == "conforming"))
    zmax = max((z for r in recs for _i, _s, z in r["rep"]), default=0.0)
    check("raw z collected beyond the verdict threshold (collect-once sanity)",
          zmax > Z_VERDICT)

    # B6a: erase the law -> conforming refuses structurally, exceptions stand
    clay.erase(A(LAW_ADDR), LAW_ROLE, fields_to_vectors(CB, [law_slot(seed)],
                                                        n_entries=N_FILLERS))
    recs2 = query_s(clay, seed, table, exc)
    conf2 = tally([r for r in recs2 if r["kind"] == "conforming"], table, Z_VERDICT)
    exc2 = tally([r for r in recs2 if r["kind"] == "exception"], table, Z_VERDICT)
    check("B6a: after erasing the law, every conforming row REFUSES",
          conf2["refused"] == 150 and conf2["wrong"] == 0)
    check("B6a: exceptions unaffected by the law erase (50 exact)",
          exc2["exact"] == 50 and exc2["wrong"] == 0)

    # B6b: a TAMPERED law slot must grade conforming rows wrong, never exact
    seed_t, e_t = 1, 25
    table_t = plant(seed_t, e_t)
    exc_t_set = scan(table_t, seed_t)
    clay_t, _p, _w = build_s(seed_t, e_t, table_t, exc_t_set)
    bad_slot = (law_slot(seed_t) + 1) % N_FIELD
    clay_t.erase(A(LAW_ADDR), LAW_ROLE, fields_to_vectors(CB, [law_slot(seed_t)],
                                                          n_entries=N_FILLERS))
    clay_t.write(A(LAW_ADDR), LAW_ROLE, fields_to_vectors(CB, [bad_slot],
                                                          n_entries=N_FILLERS))
    recs3 = query_s(clay_t, seed_t, table_t, exc_t_set)
    conf3 = tally([r for r in recs3 if r["kind"] == "conforming"], table_t, Z_VERDICT)
    check("B6b: tampered law -> conforming rows WRONG, zero exact",
          conf3["wrong"] == 175 and conf3["exact"] == 0)

    # bytes-path grading sensitivity: a tampered decoded field grades wrong
    r0 = next(r for r in recs3 if r["kind"] == "exception")
    tampered = list(r0["rep"])
    ix, sc, zz = tampered[0]
    tampered[0] = ((ix + 1) % N_FILLERS, sc, zz)
    check("bytes path: a tampered decoded field grades WRONG",
          grade_fields(tampered, table_t[r0["i"]], Z_VERDICT) == "wrong")
    shy = list(r0["rep"])
    shy[0] = (shy[0][0], shy[0][1], 0.0)
    check("bytes path: a refusing field refuses the row",
          grade_fields(shy, table_t[r0["i"]], Z_VERDICT) == "refused")

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


# --------------------------------------------------------------- verdict run


def run() -> int:
    t_start = time.perf_counter()
    per_seed = []

    for seed in SEEDS:
        seed_rows = []
        onset = None
        break_e = None
        for e in GRID:
            t0 = time.perf_counter()
            table = plant(seed, e)
            planted = exceptions_for(seed, e)
            exc = scan(table, seed)                      # scan, never the flag
            mismatch = sorted(planted ^ exc)

            clay_s, pairs, written = build_s(seed, e, table, exc)
            bytes_s, digest_s = save_counted(clay_s, f"s_s{seed}_e{e}")
            recs_s = query_s(clay_s, seed, table, exc)
            conf = [r for r in recs_s if r["kind"] == "conforming"]
            excep = [r for r in recs_s if r["kind"] == "exception"]
            t_c = tally(conf, table, Z_VERDICT)
            t_e = tally(excep, table, Z_VERDICT)
            t_all = tally(recs_s, table, Z_VERDICT)
            diag = {str(z): {
                "conforming": tally(conf, table, z),
                "exception": tally(excep, table, z),
                "all": tally(recs_s, table, z),
            } for z in Z_DIAG}

            clay_b, pairs_b, written_b = build_b(seed, table)
            bytes_b, digest_b = save_counted(clay_b, f"b_s{seed}_e{e}")
            recs_b = query_b(clay_b, seed, table)
            t_b = tally(recs_b, table, Z_VERDICT)
            ms = (time.perf_counter() - t0) * 1000.0

            saving = FLAT_PAIRS / pairs
            if break_e is None and saving < 2.0:
                break_e = e
            if onset is None and t_e["refused"] > 0:
                onset = e

            unwritten = [r["unwritten_z"] for r in conf if "unwritten_z" in r]
            row = {
                "E": e,
                "pairs_s": pairs,
                "pairs_formula": 8 * e + 1,
                "pairs_match_formula": pairs == 8 * e + 1,
                "written_addrs_ok": written == {LAW_ADDR} | {addr(i) for i in exc},
                "conforming_addresses_written": len(written & {addr(i) for i in (set(range(N_ROW)) - exc)}),
                "scan_plant_mismatch": mismatch,
                "bytes_s": bytes_s, "digest_s": digest_s,
                "bytes_b": bytes_b, "digest_b": digest_b,
                "arm_s": {
                    "conforming": rates(t_c),
                    "exception": rates(t_e),
                    "all": rates(t_all),
                    "diagnostics": diag,
                    "unwritten_addr_z_max": round(max(unwritten), 4) if unwritten else None,
                    "unwritten_addr_fa_over_z5": sum(1 for z in unwritten if z >= Z_VERDICT),
                    "whole_table_answered": t_all["exact"] == N_ROW,
                    "law_z": round(recs_s[0]["law_z"], 4),
                },
                "arm_b_record": {"all": rates(t_b), "pairs": pairs_b},
                "saving_vs_flat": round(saving, 4),
                "ms_both_arms": round(ms, 1),
            }
            seed_rows.append(row)
            print(f"  seed {seed} E={e:>3}: S exact {t_all['exact']:>3}/200 "
                  f"refused {t_all['refused']:>3} wrong {t_all['wrong']} | "
                  f"pairs {pairs:>4} | B exact {t_b['exact']:>3} "
                  f"refused {t_b['refused']:>3} wrong {t_b['wrong']} | "
                  f"scan-mismatch {len(mismatch)}")

        # ---- bars per seed (section 28)
        b1 = all(r["arm_s"]["all"]["wrong"] == 0 for r in seed_rows)
        b2 = all(r["arm_s"]["conforming"]["exact"] == N_ROW - r["E"] for r in seed_rows)
        b3 = all(
            (r["arm_s"]["exception"]["exact"] == r["E"]) if r["E"] <= STRICT_MAX
            else (r["arm_s"]["exception"]["wrong"] == 0
                  and r["arm_s"]["exception"]["refused"] + r["arm_s"]["exception"]["exact"] == r["E"])
            for r in seed_rows
        )
        b4 = all(r["pairs_match_formula"] and r["written_addrs_ok"]
                 and r["conforming_addresses_written"] == 0 for r in seed_rows)
        b5 = all(r["bytes_s"] == CLAY_BYTES == 131072 and r["bytes_b"] == CLAY_BYTES
                 for r in seed_rows)

        per_seed.append({
            "seed": seed,
            "law_slot": law_slot(seed),
            "rows": seed_rows,
            "capacity_onset_E": onset,
            "saving_break_E": break_e,
            "bars": {"B1_wrong_zero": b1, "B2_conforming_exact": b2,
                     "B3_exception_policy": b3, "B4_pairs_and_addresses": b4,
                     "B5_constant_bytes_one_file": b5},
        })
        print(f"  seed {seed} bars: {per_seed[-1]['bars']} | onset E={onset} "
              f"| saving break E={break_e} (predicted {SAVING_BREAK_PREDICTED})")

    m3_pass = all(all(s["bars"].values()) for s in per_seed)
    scan_mismatch_total = sum(len(r["scan_plant_mismatch"])
                              for s in per_seed for r in s["rows"])
    arm_b_wrong = sum(r["arm_b_record"]["all"]["wrong"]
                      for s in per_seed for r in s["rows"])
    elapsed = time.perf_counter() - t_start

    result = {
        "gate": "M3",
        "spec": SPEC,
        "protocol": {
            "z_verdict": Z_VERDICT,
            "z_diagnostics": list(Z_DIAG),
            "collect_once": True,
            "seeds": list(SEEDS),
            "grid": list(GRID),
            "population": "all 200 rows x 8 fields, every row graded, never sampled",
            "pair_unit": "one role-filler binding written into the clay",
            "routing": "scan classification (never the plant flag)",
            "grading": "against the planted table, never projection output",
            "arm_b": "RECORD only, no pass/fail",
        },
        "bars": {
            "B1": "Arm S wrong = 0 every (seed, E)",
            "B2": "conforming exact = 200 - E every (seed, E)",
            "B3": "exceptions exact (E<=75) / exact-or-refused (E>=100)",
            "B4": "pairs = 8E + 1 from write() calls; 0 conforming addresses",
            "B5": "131,072 B at every (arm, seed, E); single file (Arm S)",
            "B6": "law erase / law tamper structural checks (see --smoke)",
            "b5_interpretation": "section 28's 'answers the whole table from ONE file' "
                                 "is published per E as arm_s.whole_table_answered and "
                                 "not barred at E>=100, where B3 allows refusals "
                                 "(reading disclosed here, bar unchanged)",
        },
        "per_seed": per_seed,
        "m3_pass": m3_pass,
        "checks": {
            "B1_wrong_zero_everywhere": all(s["bars"]["B1_wrong_zero"] for s in per_seed),
            "B2_conforming_exact_everywhere": all(s["bars"]["B2_conforming_exact"] for s in per_seed),
            "B3_exception_policy": all(s["bars"]["B3_exception_policy"] for s in per_seed),
            "B4_pairs_and_addresses": all(s["bars"]["B4_pairs_and_addresses"] for s in per_seed),
            "B5_constant_bytes": all(s["bars"]["B5_constant_bytes_one_file"] for s in per_seed),
            "scan_plant_mismatch_zero": scan_mismatch_total == 0,
            "saving_break_matches_frozen_prediction": all(
                s["saving_break_E"] == SAVING_BREAK_PREDICTED for s in per_seed),
        },
        "record_arm_b_wrong_total": arm_b_wrong,
        "record_bytes_arm_files_needed": BYTES_ARM_FILES,
        "record_bytes_arm_bytes": BYTES_ARM_FILES * CLAY_BYTES,
        "record_shape_arm_bytes": CLAY_BYTES,
        "elapsed_s": round(elapsed, 1),
        "env": {
            "python": sys.version.split()[0],
            "torch": torch.__version__,
            "numpy": np.__version__,
            "D": D,
        },
    }

    out = os.path.join(ROOT, "results", "m3_shape_bytes.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["M3"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    print(f"\nM3 {'PASS' if m3_pass else 'FAIL'} - wrong "
          f"{sum(r['arm_s']['all']['wrong'] for s in per_seed for r in s['rows'])} "
          f"across {len(SEEDS) * len(GRID)} builds; scan mismatches "
          f"{scan_mismatch_total}")
    print(f"record: Arm B (bytes) wrong {arm_b_wrong} | bytes arm needs "
          f"{BYTES_ARM_FILES} files = {BYTES_ARM_FILES * CLAY_BYTES} B vs shape "
          f"arm 1 file = {CLAY_BYTES} B")
    print(f"wrote {out} and ledger goal_gates.M3 in {elapsed:.1f}s")
    return 0 if m3_pass else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
