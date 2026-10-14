"""X8 - DEPTH BEYOND 64: does the third clay stay exact-or-refuse as
expression DAGs deepen past X3's measured 64, and does the recursive-recall
saving keep pace?

Bars are FROZEN in specs/derivation.md section 41 (2026-10-15, before this
file existed). X3's builders, driver, store arms and z* are IMPORTED, not
rewritten: X8's depth-64 cell replicates X3's depth-64 cell exactly and is
barred against X3's stored ledger row (X8-8), so the extension is anchored
at the overlap point.

WHAT IS NEW: CELL_DEPTHS = {64, 128, 256} over ALL_DEPTHS = X3's ladder
extended ({1,2,4,8,16,32,64,128,256}); the RECALL population for a cell at
depth d is ALL_DEPTHS strictly below d (X3's rule). X3 found z flat with
depth (depth adds reads, not load); X8 asks whether that holds past 64 and
whether the spine-collapse saving extends.

Run:
  .venv/Scripts/python.exe experiments/x8_beyond64.py --smoke
  .venv/Scripts/python.exe experiments/x8_beyond64.py
"""

from __future__ import annotations

import json
import os
import sys
import time
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

import x2_math as X2  # noqa: E402
import x3_depth as X3  # noqa: E402  (builders, driver, store -- imported)

Cues = X3.Cues
DepthDriver = X3.DepthDriver
build = X3.build
sig_of = X3.sig_of
width_of = X3.width_of
write_number = X3.write_number
erase_number = X3.erase_number
m_res = X3.m_res

SPEC = "derivation.md section 41 (bars X8-1..X8-8)"
SEEDS = (1, 2, 3)
Z_VERDICT = X3.Z_VERDICT
Z_DIAG = X3.Z_DIAG

# -- frozen population (41.2) -------------------------------------------------
ALL_DEPTHS = (1, 2, 4, 8, 16, 32, 64, 128, 256)
CELL_DEPTHS = (64, 128, 256)
SHAPES = X3.SHAPES
VARS = X3.VARS
VAR_VALUE = X3.VAR_VALUE
DECLARED_CAUSES = {"decode", "wrong_leaf"}

X3_RESULTS = os.path.join(ROOT, "results", "x3_depth.json")
SMOKE_CELLS = (16, 64)


def load_x3_rows():
    """X3's stored ledger rows keyed (seed, depth, shape) -- the X8-8 anchor."""
    r = json.load(open(X3_RESULTS, encoding="utf-8"))
    out = {}
    for s in r["per_seed"]:
        for row in s["rows"]:
            out[(s["seed"], row["depth"], row["shape"])] = row
    return out


def _cell_rec(r, ms):
    return {"status": r["status"], "cause": r["cause"],
            "reads": r["reads"], "recalls": r["recalls"],
            "min_z": round(r["min_z"], 3) if r["min_z"] is not None else None,
            "ms": round(ms, 1),
            "emitted": (str(r["emitted"]) if r["status"] == "exact"
                        else None)}


# ==================================================================== per seed ==
def run_seed(seed: int, x3rows: dict, cell_depths=CELL_DEPTHS) -> dict:
    t0 = time.perf_counter()
    w = X2.build_world(seed)
    vs_true = {v: Fraction(VAR_VALUE[v]) for v in VARS}
    cu = Cues()
    drv = DepthDriver(cu, w, Z_VERDICT)

    rows = []
    wrong = 0
    store_skips = {"not_exact": 0, "non_integral": 0, "negative": 0}
    for depth in cell_depths:
        for shape in SHAPES:
            e = build(seed, depth, shape)

            # ---- arm 1: EMPTY-STORE (the pure depth measurement)
            t = time.perf_counter()
            a = drv.solve(e, vs_true, recall=None)
            ms_empty = (time.perf_counter() - t) * 1000
            wrong += 1 if a["status"] == "wrong" else 0

            # ---- arm 2: RECALL from ALL_DEPTHS strictly below depth
            # (41.2: for the 64-cell this is exactly X3's {1..32}, so the
            # 64-cell replicates X3's 64-cell)
            recall = {}
            for d in ALL_DEPTHS:
                if d >= depth:
                    break
                src = build(seed, d, shape)
                r0 = drv.solve(src, vs_true, recall=None)
                if r0["status"] != "exact":
                    store_skips["not_exact"] += 1
                    continue
                if r0["emitted"].denominator != 1:
                    store_skips["non_integral"] += 1
                    continue
                if r0["emitted"] < 0:
                    store_skips["negative"] += 1
                    continue
                v = int(r0["emitted"])
                write_number(w["mc"], w, m_res(sig_of(src)), v)
                recall[sig_of(src)] = {"value": v, "width": width_of(v)}

            t = time.perf_counter()
            b = drv.solve(e, vs_true, recall=recall)
            ms_recall = (time.perf_counter() - t) * 1000
            wrong += 1 if b["status"] == "wrong" else 0

            for sig, info in recall.items():
                erase_number(w["mc"], w, m_res(sig), info["value"])

            rows.append({
                "depth": depth, "shape": shape,
                "nodes": len(X3.nodes_of(e)), "chain_length": X3.chain_length(e),
                "empty": _cell_rec(a, ms_empty),
                "recall": {**_cell_rec(b, ms_recall),
                           "store_rows": len(recall)},
            })

    # ---- X8-8: the depth-64 cells must bit-match X3's ledger rows
    replication = {}
    for row in rows:
        if row["depth"] != 64:
            continue
        ref = x3rows.get((seed, 64, row["shape"]))
        if ref is None:
            replication[f"64-{row['shape']}"] = {"matched": False,
                                                 "reason": "no X3 row"}
            continue
        ok = True
        for arm in ("empty", "recall"):
            mine, theirs = row[arm], ref[arm]
            for k in ("status", "cause", "reads", "recalls", "min_z"):
                if mine[k] != theirs[k]:
                    ok = False
        replication[f"64-{row['shape']}"] = {"matched": ok}

    all_z = [r[a]["min_z"] for r in rows for a in ("empty", "recall")
             if r[a]["min_z"] is not None]
    onset = None
    for d in CELL_DEPTHS:
        cell = [r for r in rows if r["depth"] == d]
        if cell and any(c[a]["status"] != "exact" for c in cell
                        for a in ("empty", "recall")):
            onset = d
            break
    return {
        "seed": seed, "rows": rows, "wrong": wrong,
        "store_skips": store_skips, "replication": replication,
        "refusal_onset_depth": onset,
        "min_z_overall": round(min(all_z), 3) if all_z else None,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ==================================================================== bars =====
def compute_bars(s: dict) -> dict:
    rows = s["rows"]
    x81 = s["wrong"] == 0
    x82 = all(
        (r[a]["status"] == "exact")
        or (r[a]["status"] == "refused"
            and r[a]["cause"] in DECLARED_CAUSES
            and r[a]["emitted"] is None)
        for r in rows for a in ("empty", "recall"))
    onset = s["refusal_onset_depth"]
    x83 = (onset is None) or all(
        r[a]["status"] in ("exact", "refused")
        for r in rows if r["depth"] >= onset for a in ("empty", "recall"))
    x84 = all(r[a]["min_z"] is not None for r in rows
              for a in ("empty", "recall"))
    x85 = all(r[a]["reads"] > 0 for r in rows for a in ("empty", "recall"))
    x86 = all(r["recall"]["reads"] <= r["empty"]["reads"] for r in rows)
    x87 = True  # the saving curve is published below, never barred (41.3)
    x88 = all(v["matched"] for v in s["replication"].values()) \
        and len(s["replication"]) == 2
    saving = {f"{r['depth']}-{r['shape']}":
              r["empty"]["reads"] - r["recall"]["reads"] for r in rows}
    z_curve = {f"{r['depth']}-{r['shape']}":
               {"empty": r["empty"]["min_z"], "recall": r["recall"]["min_z"]}
               for r in rows}
    ms_per_read = {f"{r['depth']}-{r['shape']}":
                   round(r["empty"]["ms"] / max(1, r["empty"]["reads"]), 3)
                   for r in rows}
    return {
        "X8-1_wrong0": x81,
        "X8-2_no_partial": x82,
        "X8-3_onset": x83,
        "X8-4_z_curve": x84,
        "X8-5_accounting": x85,
        "X8-6_recall_never_more_reads": x86,
        "X8-7_saving_published": x87,
        "X8-8_replication": x88,
    }, {"saving_curve": saving, "z_curve": z_curve,
        "ms_per_read": ms_per_read}


# ============================================================== verdict run ===
def run() -> int:
    t_start = time.perf_counter()
    x3rows = load_x3_rows()
    per_seed = []
    for s in SEEDS:
        r = run_seed(s, x3rows)
        r["bars"], r["curves"] = compute_bars(r)
        per_seed.append(r)
    for s in per_seed:
        fails = [k for k, v in s["bars"].items() if not v]
        print(f"  seed {s['seed']}: wrong {s['wrong']} | onset "
              f"{s['refusal_onset_depth']} | min z {s['min_z_overall']} | "
              f"replication {s['replication']} | bars failing {fails or 0} "
              f"| {s['elapsed_s']}s", flush=True)
        for r in s["rows"]:
            print(f"      d={r['depth']:>3} {r['shape']:4s} chain "
                  f"{r['chain_length']:>3} | empty {r['empty']['status']:7s} "
                  f"reads {r['empty']['reads']:>4} z {r['empty']['min_z']} "
                  f"| recall {r['recall']['status']:7s} reads "
                  f"{r['recall']['reads']:>4} recalls "
                  f"{r['recall']['recalls']:>3} z {r['recall']['min_z']}")
    overall = all(all(s["bars"].values()) for s in per_seed)
    result = {
        "gate": "X8", "namespace": "goal_gates",
        "question": "does the third clay stay exact-or-refuse as expression "
                    "DAGs deepen past 64 (to 128 and 256), and does the "
                    "recursive-recall saving keep pace?",
        "spec": SPEC, "date": "2026-10-15",
        "population": {"all_depths": list(ALL_DEPTHS),
                       "cell_depths": list(CELL_DEPTHS),
                       "shapes": list(SHAPES), "seeds": list(SEEDS),
                       "note": "RECALL population = ALL_DEPTHS strictly "
                               "below the cell depth; the 64-cell's "
                               "population is exactly X3's, so it "
                               "replicates X3's 64-cell (X8-8)"},
        "protocol": {"seeds": list(SEEDS), "z_verdict": Z_VERDICT,
                     "z_diag": list(Z_DIAG),
                     "truth": "independent int/Fraction recompute (X2.ev)",
                     "replication_source": "results/x3_depth.json"},
        "not_measured": ["operator variety beyond 64 (X7 crossed "
                         "operators to 64)", "cross-clay at depth",
                         "unbounded store pacing"],
        "per_seed": per_seed,
        "x8_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x8_beyond64.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X8"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    print(f"\nX8 {'PASS' if overall else 'FAIL'} - wrong "
          f"{sum(s['wrong'] for s in per_seed)} | onsets "
          f"{[s['refusal_onset_depth'] for s in per_seed]} | elapsed "
          f"{result['elapsed_s']}s")
    print(f"wrote {out} and ledger goal_gates.X8")
    return 0 if overall else 1


# ==================================================================== smoke ===
def smoke() -> int:
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    e256 = build(1, 256, "LEFT")
    b256 = build(1, 256, "BAL")
    check("depth-256 LEFT: 256 internal nodes, chain length 256",
          len(X3.nodes_of(e256)) - 257 == 256
          and X3.chain_length(e256) == 256)
    check("depth-256 BAL: same node count, much shorter chain",
          len(X3.nodes_of(b256)) - 257 == 256
          and X3.chain_length(b256) < X3.chain_length(e256))

    x3rows = load_x3_rows()
    r = run_seed(1, x3rows, cell_depths=SMOKE_CELLS)
    r["bars"], r["curves"] = compute_bars(r)
    check("smoke seed: wrong 0", r["wrong"] == 0)
    check("smoke: all 8 bars", all(r["bars"].values()))
    check("X8-8 replication: the 64-cell matches X3's ledger rows",
          all(v["matched"] for v in r["replication"].values())
          and len(r["replication"]) == 2)
    d64 = [row for row in r["rows"] if row["depth"] == 64]
    check("depth-64 cell exact in both arms",
          all(row[a]["status"] == "exact" for row in d64
              for a in ("empty", "recall")))
    check("recursive recall fires at depth 64 (recalls > 0)",
          all(row["recall"]["recalls"] > 0 for row in d64))
    check("recall reads <= empty reads (saving curve real)",
          all(row["recall"]["reads"] < row["empty"]["reads"] for row in d64))
    check("store skips published (guard: integral, non-negative)",
          isinstance(r["store_skips"], dict))

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    out = os.path.join(ROOT, "results", "x8_beyond64_smoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"gate": "X8", "mode": "smoke",
                   "checks": [{"name": n, "ok": ok} for n, ok in checks],
                   "passed": len(checks) - len(failed),
                   "total": len(checks)}, fh, indent=1)
    return 1 if failed else 0


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
