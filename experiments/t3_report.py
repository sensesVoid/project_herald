"""Evaluate threshold candidates from the cached wide-seed statistics.

The cache (t3_seed_stats.json) holds 24 seeds x 9 loads: per-field z and gap
for stored shapes and never-written keys, plus n_correct -- how many stored
fields had argmax naming the true filler. That is everything the threshold
comparison needs, so nothing is recomputed. collect() stored the correctness
COUNT rather than a per-field mask, which is sufficient: a wrong requires an
argmax to name the wrong filler, so n_correct < n_fields bounds the wrong
count from above without knowing which field it was.

The trap this avoids: an earlier version rebuilt every clay to recover a
per-field mask, roughly doubling a 30-minute collection for no new
information.

Reads the cache, writes t3_wide_report.json, prints the tables.
"""

import json
import os

import numpy as np

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))
from paths import T3_REPORT, T3_STATS

CACHE = T3_STATS
REPORT = T3_REPORT
CAP_LOADS = (50, 75, 100, 125, 150)
THRESHOLDS = (5.0, 5.25, 5.5, 5.75, 6.0, 6.5)


def load_cache():
    with open(CACHE, encoding="utf-8") as fh:
        data = json.load(fh)
    seeds = sorted({r["seed"] for r in data})
    return data, seeds


def cap_for_seed(rows, thr):
    """Largest cap load where every field clears thr AND noise stays under it.

    Full-population records only. A sampled screen never sets a cap.
    Returns (cap, details).
    """
    by_load = {r["load"]: r for r in rows if r["kind"] == "full"}
    caps, detail = [], {}
    for load in CAP_LOADS:
        r = by_load.get(load)
        if r is None:
            detail[load] = {"status": "missing"}
            continue
        sz = np.asarray(r["s_z"])
        n_acc = int((sz >= thr).sum())
        n_fld = r["n_fields"]
        # Bound on wrongs: every accepted field that argmaxed wrong. If the
        # total wrong count is smaller than the accepted count, at least one
        # accepted field must have been wrong.
        n_wrong_argmax = n_fld - r["n_correct"]
        worst_wrong = max(0, n_acc - r["n_correct"])
        info = {
            "n_fields": n_fld, "accepted": n_acc,
            "refused": n_fld - n_acc,
            "all_accepted": n_acc == n_fld,
            "n_correct": r["n_correct"],
            "argmax_wrong": n_wrong_argmax,
            "worst_wrong_bound": worst_wrong,
            "min_z": float(sz.min()),
            "u_max_z": r["u_max_z"],
            "noise_ok": r["u_max_z"] < thr,
        }
        detail[load] = info
        if info["all_accepted"] and info["noise_ok"] and worst_wrong == 0:
            caps.append(load)
    return (max(caps) if caps else 0), detail


def evaluate(data, seeds):
    rows = []
    for thr in THRESHOLDS:
        caps, margins, false_acc, lost, worst_bound = [], [], 0, 0, 0
        for seed in seeds:
            srows = [r for r in data if r["seed"] == seed]
            cap, detail = cap_for_seed(srows, thr)
            caps.append(cap)
            worst_noise = max(r["u_max_z"] for r in srows)
            margins.append(thr - worst_noise)
            for load, info in detail.items():
                lost += info.get("refused", 0)
                worst_bound = max(worst_bound, info.get("worst_wrong_bound", 0))
                # A false accept is a never-written field that cleared the bar.
                r = next(x for x in srows
                         if x["load"] == load and x["kind"] == "full")
                if r["u_max_z"] >= thr:
                    false_acc += 1
        rows.append({
            "threshold": thr,
            "caps": caps,
            "cap_min": min(caps),
            "cap_median": int(np.median(caps)),
            "cap_max": max(caps),
            "cap_unanimous": len(set(caps)) == 1,
            "seeds_at_100": sum(1 for c in caps if c == 100),
            "n_seeds": len(caps),
            "worst_margin": round(min(margins), 3),
            "median_margin": round(float(np.median(margins)), 3),
            "negative_margin_seeds": sum(1 for m in margins if m <= 0),
            "false_accept_loads": false_acc,
            "worst_wrong_bound": worst_bound,
            "fields_refused_at_cap_loads": lost,
        })
    return rows


def main():
    data, seeds = load_cache()
    rows = evaluate(data, seeds)
    cap_loads_total = len(seeds) * len(CAP_LOADS)

    print("=" * 120)
    print(f"WIDE SEED SET: {len(seeds)} seeds. Cap from FULL population only "
          f"({cap_loads_total} full checks).")
    print("=" * 120)
    print(f"{'z_thr':>6} {'capmin':>7} {'capmed':>7} {'capmax':>7} {'unanim':>7} "
          f"{'@100':>7} {'worstMarg':>10} {'medMarg':>8} {'negMarg':>8} "
          f"{'falsAcc':>8} {'wrongBnd':>9} {'refused':>9}")
    print("-" * 120)
    for r in rows:
        print(f"{r['threshold']:>6} {r['cap_min']:>7} {r['cap_median']:>7} "
              f"{r['cap_max']:>7} {str(r['cap_unanimous']):>7} "
              f"{r['seeds_at_100']:>3}/{r['n_seeds']:<3} {r['worst_margin']:>10.3f} "
              f"{r['median_margin']:>8.3f} {r['negative_margin_seeds']:>8} "
              f"{r['false_accept_loads']:>8} {r['worst_wrong_bound']:>9} "
              f"{r['fields_refused_at_cap_loads']:>9}")

    print()
    print("cap distribution per threshold:")
    for r in rows:
        dist = {}
        for c in r["caps"]:
            dist[c] = dist.get(c, 0) + 1
        pretty = "  ".join(f"cap {k}: {v} seeds" for k, v in sorted(dist.items()))
        print(f"  z>={r['threshold']:<5} {pretty}")

    print()
    print("=" * 120)
    print("NEVER-WRITTEN NOISE CEILING per load, pooled over all seeds.")
    print("z must be flat in load for a single bar to work everywhere.")
    print("=" * 120)
    print(f"{'load':>6} {'kind':>7} {'n draws':>9} {'max z':>8} {'p99.9':>8} "
          f"{'med z':>8} {'max score':>11}")
    ceiling = {}
    for load in sorted({r["load"] for r in data}):
        sel = [r for r in data if r["load"] == load]
        uz = np.concatenate([r["u_z"] for r in sel])
        us = np.concatenate([r["u_score"] for r in sel])
        ceiling[load] = float(uz.max())
        print(f"{load:>6} {sel[0]['kind']:>7} {len(uz):>9} {uz.max():>8.3f} "
              f"{np.percentile(uz, 99.9):>8.3f} {np.median(uz):>8.3f} {us.max():>11.4f}")
    print(f"\n  noise ceiling across ALL loads and seeds: {max(ceiling.values()):.3f}")
    print("  a bar must exceed that to clear every seed at every load")

    print()
    print("=" * 120)
    print("STORED-FIELD z at load 100, pooled: the capacity cost side.")
    print("=" * 120)
    sel = [r for r in data if r["load"] == 100 and r["kind"] == "full"]
    sz = np.concatenate([r["s_z"] for r in sel])
    print(f"  n = {len(sz)} fields over {len(sel)} seeds "
          f"({len(sel)} seeds x 100 shapes x 8 fields)")
    for q in (0, 0.5, 1, 2, 5, 10):
        print(f"  p{q:<5} = {np.percentile(sz, q):7.3f}")
    for thr in THRESHOLDS:
        lost = int((sz < thr).sum())
        print(f"  z>={thr:<5} loses {lost:>4} of {len(sz)} fields "
              f"({lost / len(sz) * 100:.3f}%)")

    print()
    print("=" * 120)
    print("ARGMAX CORRECTNESS: is a wrong answer possible at all?")
    print("=" * 120)
    tot_fld = sum(r["n_fields"] for r in data)
    tot_corr = sum(r["n_correct"] for r in data)
    by_kind = {}
    for r in data:
        k = by_kind.setdefault(r["kind"], [0, 0])
        k[0] += r["n_fields"]
        k[1] += r["n_correct"]
    print(f"  all records: {tot_corr}/{tot_fld} argmaxes correct")
    for kind, (n, c) in sorted(by_kind.items()):
        print(f"  {kind:>7}: {c}/{n} correct" + ("  <-- argmax errors here" if c != n else ""))
    print("  note: argmax may be wrong while z refuses the field, so a wrong")
    print("        requires the argmax error AND z >= threshold")

    report = {
        "seeds": seeds,
        "n_seeds": len(seeds),
        "cap_loads": list(CAP_LOADS),
        "thresholds": rows,
        "noise_ceiling_by_load": {str(k): round(v, 3) for k, v in ceiling.items()},
        "noise_ceiling_overall": round(max(ceiling.values()), 3),
        "argmax_correct_all": tot_corr == tot_fld,
        "argmax_by_kind": {k: {"fields": v[0], "correct": v[1]} for k, v in by_kind.items()},
    }
    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"\nwrote {REPORT}")


if __name__ == "__main__":
    main()