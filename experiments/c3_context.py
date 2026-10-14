"""C3 - context clay lifecycle (temporal medium; goal.md no-leakage, digest-checked).

Bars are FROZEN in specs/derivation.md section 30 (2026-10-14, before this
file existed) and listed in specs/clay.md section 6.3. This docstring freezes
the implementation choices those documents leave open:

  bars   C3-1 trial start and both session ends digest == H0 bit-identical;
         C3-2 live rows exact, overwritten rows return ONLY the new fields;
         C3-3 evicted rows refuse, retained exact, wrong 0 everywhere;
         C3-4 leak bar: 0 session addresses ACCEPTED after session end
              (acceptance = every role z >= z*; partial z is published, not
              accepted; K1 tail disclosed via published max raw z);
         C3-5 cross-session: session B exact while live; after B's end both
              A and B addresses refuse.
  mech   write-log entries are (name, fields) - undo re-derives the exact
         tensors (fields_to_vectors is deterministic), so the log costs
         ~bytes-of-names+ints, and BOTH that and the naive tensor-storing log
         cost are published (context's undo cost record). The log count is
         ASSERTED (section 30's mechanism clause): every clay.write must be
         followed 1:1 by a log entry, every clay.erase by a log removal
         (writes_total == len(log) + undo_count at all times).
  truth  planted via clay.content with a per (seed, trial, row, version)
         tag; grading always against the planted truth, never decode output.
  z      verdict 5.0 (carry), diagnostics 6.5/4.5, raw z at -1e9.
  perf   all reads are batched decode_many (chunk pattern of m3); a per-row
         decode loop would be ~50 ms x 6,000+ reads.
  post   REPORT-ONLY (added after the first verdict run, does NOT gate
         c3_pass, which is C3-1..C3-5 only): while session B is live, every
         erased session-A address is probed once per trial - the one
         cross-session state that is non-empty during probing (A-end/B-end
         probes see a bit-empty clay because C3-1 already demands H0, so
         their raw z is structurally 0). Disclosed in section 30's
         changelog; a non-zero acceptance there is published, not barred.

Run:
  .venv/Scripts/python.exe experiments/c3_context.py --smoke
  .venv/Scripts/python.exe experiments/c3_context.py

House pattern: writes results/c3_context.json, updates ledger
goal_gates.C3, exits 0 on PASS / 1 on FAIL.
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

from clay import Clay

import m3_shape_bytes as m3

SPEC = "derivation.md section 30 (bars C3-1..C3-5)"
SEEDS = (1, 2, 3)
TRIALS = 25
N_ROWS = 20          # session A bindings
N_OVER = 5           # overwrites (rows 0..4)
N_EVICT = 5          # evictions (rows 5..9)
N_B = 15             # session B rows
Z_VERDICT = m3.Z_VERDICT


def truth(seed: int, trial: int, row: int, version: int) -> list[int]:
    return m3.content(row, m3.N_FIELD, m3.N_FILLERS,
                       tag=f"c3|{seed}|{trial}|{row}|{version}")


def a_name(trial: int, row: int) -> str:
    return f"key:c3:a:t{trial}:r{row}"


def b_name(trial: int, row: int) -> str:
    return f"key:c3:b:t{trial}:r{row}"


# ------------------------------------------------- batched read (one call)


def read(clay: Clay, names: list[str], thr: float) -> list[dict]:
    """Batched decode at a single threshold (collect-once per threshold).

    Returns one dict per name: {"idxs", "zmax"} when every role clears thr,
    else {"v": "refused", "zmax"} - the raw max z is kept either way.
    """
    reps = clay.decode_many([m3.A(n) for n in names], m3.ROLES, m3.CB,
                            z_thr=-1e9, transposed=True)
    out = []
    for rep in reps:
        zmax = max(z for _i, _s, z in rep)
        if any(z < thr for _i, _s, z in rep):
            out.append({"v": "refused", "zmax": zmax})
        else:
            out.append({"idxs": [i for i, _s, _z in rep], "zmax": zmax})
    return out


def grade(clay: Clay, names: list[str], truths: dict[str, list[int]],
          thr: float = Z_VERDICT) -> list[str]:
    """exact | refused | wrong per name, always against the planted truth."""
    got = read(clay, names, thr)
    return ["refused" if "v" in g else
            ("exact" if g["idxs"] == truths[n] else "wrong")
            for n, g in zip(names, got)]


# ------------------------------------------------------------------ mechanics


class Session:
    """One clay + its write-log. Every write is logged; undo is exact.

    The log-count invariant (section 30: "Every write must be logged (count
    asserted)") is checked inside write()/undo(): a clay.write without its
    log entry (or a clay.erase without its log removal) raises.
    """

    def __init__(self, clay: Clay):
        self.clay = clay
        self.log: list[tuple[str, list[int]]] = []
        self.writes_total = 0
        self.undos_total = 0

    def _check(self) -> None:
        if self.writes_total != len(self.log) + self.undos_total:
            raise AssertionError(
                f"log count violated: writes={self.writes_total} "
                f"live={len(self.log)} undos={self.undos_total}")

    def write(self, name: str, fields: list[int]) -> None:
        fillers = m3.fields_to_vectors(m3.CB, fields, n_entries=m3.N_FILLERS)
        self.clay.write(m3.A(name), m3.ROLES, fillers)
        self.log.append((name, list(fields)))
        self.writes_total += 1
        self._check()

    def undo(self, name: str, fields: list[int]) -> None:
        fillers = m3.fields_to_vectors(m3.CB, fields, n_entries=m3.N_FILLERS)
        self.clay.erase(m3.A(name), m3.ROLES, fillers)
        self.log.remove((name, list(fields)))
        self.undos_total += 1
        self._check()

    def close(self) -> None:
        for name, fields in list(self.log):
            self.undo(name, fields)
        if self.log:
            raise AssertionError("close() left entries in the log")


# -------------------------------------------------------------------- smoke


def smoke() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, ok: bool):
        checks.append((name, bool(ok)))

    h0 = Clay().digest()
    clay = Clay()
    check("fresh clay digest == H0", clay.digest() == h0)
    s = Session(clay)

    t0 = truth(0, 0, 0, 0)
    n0 = a_name(0, 0)
    s.write(n0, t0)
    check("mid-session write is accepted (detector non-vacuous)",
          grade(clay, [n0], {n0: t0})[0] == "exact")
    s.undo(n0, t0)
    check("exact undo returns digest to H0", clay.digest() == h0)
    check("after undo the address refuses (leak probe)",
          "v" in read(clay, [n0], Z_VERDICT)[0])

    # overwrite: only the new fields ever come back
    s.write(n0, t0)
    t1 = truth(0, 0, 0, 1)
    s.undo(n0, t0)
    s.write(n0, t1)
    check("overwritten row returns ONLY the new fields",
          grade(clay, [n0], {n0: t1})[0] == "exact")
    check("old truth is never accepted after overwrite",
          grade(clay, [n0], {n0: t0})[0] == "wrong")
    s.close()
    check("close() (full undo) returns digest to H0", clay.digest() == h0)
    check("log count invariant held through the session",
          s.writes_total == s.undos_total and not s.log)

    # log completeness: an unlogged write cannot be undone by close()
    clay2 = Clay()
    s2 = Session(clay2)
    clay2.write(m3.A("key:c3:rogue"), m3.ROLES,
                m3.fields_to_vectors(m3.CB, t0, n_entries=m3.N_FILLERS))
    s2.write(a_name(1, 0), t0)
    s2.close()
    check("an UNLOGGED write blocks the H0 return (log completeness loads)",
          clay2.digest() != h0)

    s3 = Session(clay2)
    s3.write(a_name(2, 0), t0)
    s3.close()
    s3.close()
    check("double close() is safe (log empties on first close)",
          not s3.log and s3.writes_total == s3.undos_total)

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


# --------------------------------------------------------------- verdict run


def run() -> int:
    t_start = time.perf_counter()
    h0 = Clay().digest()
    per_seed = []

    for seed in SEEDS:
        clay = Clay()
        agg = {"trials": 0, "wrong": 0, "leak_accepted": 0,
               "h0_mismatch": 0, "live_refused": 0, "b_wrong": 0,
               "log_violations": 0}
        ms = {p: 0.0 for p in ("a_query", "overwrite", "evict", "a_end",
                               "probe_a", "b_query", "b_end", "mid_b_probe")}
        log_entries, leak_zmax = [], []
        mid_b = {"accepted": 0, "max_raw_z": 0.0}
        t0 = time.perf_counter()

        for t in range(TRIALS):
            agg["trials"] += 1
            s = Session(clay)
            if clay.digest() != h0:
                agg["h0_mismatch"] += 1

            # session A: N_ROWS bindings
            a_names = [a_name(t, r) for r in range(N_ROWS)]
            a_truths = {n: truth(seed, t, r, 0)
                        for r, n in enumerate(a_names)}
            for n in a_names:
                s.write(n, a_truths[n])
            if len(s.log) != N_ROWS:
                agg["log_violations"] += 1
            t1 = time.perf_counter()
            for v in grade(clay, a_names, a_truths):
                agg["wrong"] += 1 if v == "wrong" else 0
                agg["live_refused"] += 1 if v == "refused" else 0
            ms["a_query"] += (time.perf_counter() - t1) * 1000

            # overwrites (rows 0..4): erase-by-log + rewrite, new truth only
            t1 = time.perf_counter()
            for r in range(N_OVER):
                n = a_name(t, r)
                new = truth(seed, t, r, 1)
                s.undo(n, a_truths[n])
                s.write(n, new)
                a_truths[n] = new
            if len(s.log) != N_ROWS:
                agg["log_violations"] += 1
            for v in grade(clay, a_names, a_truths):
                agg["wrong"] += 1 if v == "wrong" else 0
                agg["live_refused"] += 1 if v == "refused" else 0
            ms["overwrite"] += (time.perf_counter() - t1) * 1000

            # evictions (rows 5..9): erase-by-log, then the row must refuse
            t1 = time.perf_counter()
            for r in range(N_OVER, N_OVER + N_EVICT):
                n = a_name(t, r)
                s.undo(n, a_truths[n])
            evict_names = [a_name(t, r)
                           for r in range(N_OVER, N_OVER + N_EVICT)]
            if len(s.log) != N_ROWS - N_EVICT:
                agg["log_violations"] += 1
            for g in read(clay, evict_names, Z_VERDICT):
                if "v" not in g:            # any z-pass on an evicted row
                    agg["wrong"] += 1
            ms["evict"] += (time.perf_counter() - t1) * 1000

            log_entries.append(len(s.log))
            t1 = time.perf_counter()
            s.close()                                   # session A end
            if clay.digest() != h0:
                agg["h0_mismatch"] += 1
            if s.log:
                agg["log_violations"] += 1
            ms["a_end"] += (time.perf_counter() - t1) * 1000

            # leak probes: all session-A addresses at z* (section 30 step 5)
            t1 = time.perf_counter()
            a_probe = [a_name(t, r) for r in range(N_ROWS)]
            for g in read(clay, a_probe, Z_VERDICT):
                leak_zmax.append(round(g["zmax"], 4))
                if "v" not in g:
                    agg["leak_accepted"] += 1
            ms["probe_a"] += (time.perf_counter() - t1) * 1000

            # session B: N_B fresh rows, then end + cross-session leak probes
            s = Session(clay)
            b_names = [b_name(t, r) for r in range(N_B)]
            b_truths = {n: truth(seed, t, 100 + r, 0)
                        for r, n in enumerate(b_names)}
            for n in b_names:
                s.write(n, b_truths[n])
            if len(s.log) != N_B:
                agg["log_violations"] += 1

            # REPORT-ONLY mid-B bleed probe (post first verdict run; does
            # not gate anything): erased A addresses while B is resident.
            t1 = time.perf_counter()
            for g in read(clay, a_probe, Z_VERDICT):
                mid_b["max_raw_z"] = max(mid_b["max_raw_z"], g["zmax"])
                if "v" not in g:
                    mid_b["accepted"] += 1
            ms["mid_b_probe"] += (time.perf_counter() - t1) * 1000

            t1 = time.perf_counter()
            for v in grade(clay, b_names, b_truths):
                agg["wrong"] += 1 if v == "wrong" else 0
                agg["b_wrong"] += 1 if v == "wrong" else 0
                agg["live_refused"] += 1 if v == "refused" else 0
            ms["b_query"] += (time.perf_counter() - t1) * 1000

            t1 = time.perf_counter()
            s.close()
            if clay.digest() != h0:
                agg["h0_mismatch"] += 1
            if s.log:
                agg["log_violations"] += 1
            for g in read(clay, a_probe + b_names, Z_VERDICT):
                leak_zmax.append(round(g["zmax"], 4))
                if "v" not in g:
                    agg["leak_accepted"] += 1
            ms["b_end"] += (time.perf_counter() - t1) * 1000

        naive_bytes = max(log_entries) * (m3.N_FIELD * m3.D * 4 + 32)
        derived_bytes = max(log_entries) * 64
        per_seed.append({
            "seed": seed,
            **agg,
            "log_entries_max": max(log_entries),
            "log_entries_mean": round(sum(log_entries) / len(log_entries), 1),
            "log_bytes_naive_tensor": naive_bytes,
            "log_bytes_derived_name_fields": derived_bytes,
            "leak_probe_max_raw_z": max(leak_zmax),
            "mid_b_bleed_report_only": {
                "accepted": mid_b["accepted"],
                "max_raw_z": round(mid_b["max_raw_z"], 4),
                "note": "report-only, not a bar (post-verdict disclosure)",
            },
            "ms_per_trial": {p: round(v / TRIALS, 3) for p, v in ms.items()},
            "digest_final_is_h0": clay.digest() == h0,
        })
        print(f"  seed {seed}: trials {agg['trials']} wrong {agg['wrong']} | "
              f"leak accepted {agg['leak_accepted']} | H0 mismatches "
              f"{agg['h0_mismatch']} | live refused {agg['live_refused']} | "
              f"leak max z {max(leak_zmax):.3f} | log<= {max(log_entries)} "
              f"entries (naive {naive_bytes / 1e6:.1f} MB vs derived "
              f"{derived_bytes} B) | mid-B bleed accepted "
              f"{mid_b['accepted']} (max z {mid_b['max_raw_z']:.3f})")

    c3_pass = all(
        s["wrong"] == 0 and s["leak_accepted"] == 0 and s["h0_mismatch"] == 0
        and s["live_refused"] == 0 and s["b_wrong"] == 0
        and s["log_violations"] == 0
        and s["digest_final_is_h0"] for s in per_seed)

    result = {
        "gate": "C3",
        "spec": SPEC,
        "protocol": {
            "seeds": list(SEEDS), "trials_per_seed": TRIALS,
            "session_a": (f"{N_ROWS} rows + {N_OVER} overwrites + "
                          f"{N_EVICT} evictions"),
            "session_b": f"{N_B} rows",
            "z_verdict": Z_VERDICT,
            "leak_acceptance": "every role z >= z* (partial z published only)",
            "digest_check": "T4 bit-exact vs H0",
        },
        "bars": {
            "C3_1_h0_digest": "start and both session ends == H0",
            "C3_2_overwrite": "new fields only, old truth never accepted",
            "C3_3_evict": "evicted refuse, retained exact, wrong 0",
            "C3_4_leak": "0 session addresses accepted after session end",
            "C3_5_cross_session": "B exact live; A+B refuse after B ends",
        },
        "per_seed": per_seed,
        "c3_pass": c3_pass,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0]},
    }
    out = os.path.join(ROOT, "results", "c3_context.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["C3"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    print(f"\nC3 {'PASS' if c3_pass else 'FAIL'} - leak accepted "
          f"{sum(s['leak_accepted'] for s in per_seed)} / H0 mismatches "
          f"{sum(s['h0_mismatch'] for s in per_seed)} / wrong "
          f"{sum(s['wrong'] for s in per_seed)} / log violations "
          f"{sum(s['log_violations'] for s in per_seed)} over "
          f"{TRIALS * len(SEEDS)} trials")
    print(f"wrote {out} and ledger goal_gates.C3")
    return 0 if c3_pass else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
