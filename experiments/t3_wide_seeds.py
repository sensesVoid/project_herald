"""Wider seed set: is z=5.5 actually safe, or is seed 2's +0.042 margin a coin flip?

The 3-seed run gave caps of 100, 75, 100 and worst never-written noise z of
5.295, 5.458, 5.105 against a 5.5 bar. Margins of +0.205, +0.042, +0.395 are
inside the run-to-run spread, so three seeds cannot settle whether the gate
holds. This runs many more seeds and reports the distribution.

Method notes, both deliberate:

  * The cap is decided on the FULL POPULATION at every candidate load, on a
    clay holding exactly that load. clay.md 5.3 item 5 is explicit that a
    sampled check hid two refusals at 250 and moved the real cap from 200 --
    and my own first T3 run reproduced that trap when a 125-shape sample came
    back clean and the full population found a refusal. So no sampled result
    sets a cap here.

  * Statistics are collected ONCE per (seed, load) and cached to disk, then
    every candidate threshold is evaluated offline against the same data. That
    makes the threshold comparison free and, more importantly, makes every
    threshold see identical samples -- no threshold gets a luckier draw.

A load passes a threshold iff, over the full population,
    min z over stored fields >= threshold   AND   max z over unwritten < threshold
The first term is what the threshold costs in capacity, the second is the
false-accept risk it has to buy that with.
"""

import json
import os
import sys

import numpy as np
import torch

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))
from paths import T3_STATS

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))

from clay import (
    D,
    N_FILLERS,
    N_ROLES,
    Clay,
    codebook,
    fields_to_vectors,
    shape_ground_truth,
    shape_key,
)

SEEDS = tuple(range(1, 25))
CAP_LOADS = (50, 75, 100, 125, 150)
"""Full-population cap candidates. Every one checked in full, no sampling."""

SCREEN_LOADS = (200, 300, 500, 1000)
"""Above the cap. Sampled, to show z stays load-independent and never-wrong."""

N_PROBE = 200
CACHE = T3_STATS

THRESHOLDS = (5.0, 5.25, 5.5, 5.75, 6.0, 6.5)


def row_stats(probes, cb, d):
    """(best, z, gap, argmax) per row, computed without per-row python loops."""
    scores = probes @ cb / d
    n = scores.shape[1]
    ar = torch.arange(scores.shape[0])
    best_i = scores.argmax(dim=1)
    best = scores[ar, best_i]
    masked = scores.clone()
    masked[ar, best_i] = float("-inf")
    second = masked.max(dim=1).values
    total = scores.sum(dim=1)
    total_sq = scores.pow(2).sum(dim=1)
    rest_n = n - 1
    rest_mean = (total - best) / rest_n
    rest_var = (total_sq - best.pow(2)) / rest_n - rest_mean.pow(2)
    sd = rest_var.clamp(min=1e-24).sqrt()
    return best, (best - rest_mean) / sd, (best - second) / sd, best_i


def probe_at(clay, cb, roles, keys):
    act = torch.stack([clay.activate(k) for k in keys])
    pr = (act.unsqueeze(1) * roles.to(torch.int32)).reshape(-1, clay.dimensions).float()
    return row_stats(pr, cb, clay.dimensions)


def collect(cb):
    """Gather per-(seed, load) statistics. Expensive; cached."""
    out = []
    for seed in SEEDS:
        tag = f"t3w:s{seed}"
        roles, _ = shape_ground_truth(0, tag=tag)
        unwritten = [shape_key(i, tag=f"{tag}-unwritten") for i in range(N_PROBE)]

        for load in CAP_LOADS:
            clay = Clay()
            for i in range(load):
                r, f = shape_ground_truth(i, tag=tag)
                clay.write(shape_key(i, tag=tag), r,
                           fields_to_vectors(cb, f, n_entries=N_FILLERS))
            keys = [shape_key(i, tag=tag) for i in range(load)]
            sb, sz, sg, sarg = probe_at(clay, cb, roles, keys)
            ub, uz, ug, _ = probe_at(clay, cb, roles, unwritten)
            truth = torch.tensor([shape_ground_truth(i, tag=tag)[1] for i in range(load)])
            out.append({
                "seed": seed, "load": load, "kind": "full",
                "n_fields": int(truth.numel()),
                "s_z": sz.tolist(), "u_z": uz.tolist(),
                "s_gap": sg.tolist(), "u_gap": ug.tolist(),
                "s_score": sb.tolist(), "u_score": ub.tolist(),
                "n_correct": int((sarg.reshape(-1) == truth.reshape(-1)).sum()),
                "u_max_score": float(ub.max()), "u_max_z": float(uz.max()),
            })
            print(f"  seed {seed:>2} load {load:>4} full  "
                  f"{out[-1]['n_fields']:>5} fields  "
                  f"min z {min(out[-1]['s_z']):6.3f}  uMax z {out[-1]['u_max_z']:6.3f}",
                  flush=True)

        # Above the cap: sampled, to confirm no wrong answers appear and that
        # the never-written noise ceiling does not climb with load.
        clay = Clay()
        written = 0
        for load in SCREEN_LOADS:
            for i in range(written, load):
                r, f = shape_ground_truth(i, tag=tag)
                clay.write(shape_key(i, tag=tag), r,
                           fields_to_vectors(cb, f, n_entries=N_FILLERS))
            written = load
            g = torch.Generator().manual_seed(seed * 1000 + load)
            idx = sorted(int(j) for j in torch.randperm(load, generator=g)[:60])
            keys = [shape_key(i, tag=tag) for i in idx]
            sb, sz, sg, sarg = probe_at(clay, cb, roles, keys)
            ub, uz, ug, _ = probe_at(clay, cb, roles, unwritten)
            truth = torch.tensor([shape_ground_truth(i, tag=tag)[1] for i in idx])
            out.append({
                "seed": seed, "load": load, "kind": "screen",
                "n_fields": int(truth.numel()),
                "s_z": sz.tolist(), "u_z": uz.tolist(),
                "s_gap": sg.tolist(), "u_gap": ug.tolist(),
                "s_score": sb.tolist(), "u_score": ub.tolist(),
                "n_correct": int((sarg.reshape(-1) == truth.reshape(-1)).sum()),
                "u_max_score": float(ub.max()), "u_max_z": float(uz.max()),
            })
            print(f"  seed {seed:>2} load {load:>4} screen{len(idx):>4} fields  "
                  f"min z {min(out[-1]['s_z']):6.3f}  uMax z {out[-1]['u_max_z']:6.3f}",
                  flush=True)
    return out


def evaluate(data):
    """Per threshold: cap distribution, worst noise margin, false accepts."""
    rows = []
    for thr in THRESHOLDS:
        caps, margins, fp, wrongs, lost = [], [], 0, 0, 0
        for seed in SEEDS:
            seed_rows = [r for r in data if r["seed"] == seed]
            ok_loads = []
            for load in CAP_LOADS:
                r = next(x for x in seed_rows if x["load"] == load and x["kind"] == "full")
                if r["n_correct"] != r["n_fields"]:
                    continue
                accepted = sum(1 for z in r["s_z"] if z >= thr)
                lost += r["n_fields"] - accepted
                if accepted != r["n_fields"]:
                    continue
                if r["u_max_z"] >= thr:
                    fp += 1
                    continue
                ok_loads.append(load)
            caps.append(max(ok_loads) if ok_loads else 0)
            # worst noise z this seed ever saw, at any load
            worst = max(r["u_max_z"] for r in seed_rows)
            margins.append(thr - worst)
            for r in seed_rows:
                if r["kind"] == "screen":
                    wrongs += sum(
                        1 for z, ok in zip(r["s_z"], _correct_mask(r))
                        if z >= thr and not ok
                    )
        rows.append({
            "threshold": thr,
            "caps": caps,
            "cap_min": min(caps), "cap_median": int(np.median(caps)),
            "cap_max": max(caps),
            "cap_unanimous": len(set(caps)) == 1,
            "cap_100_seeds": sum(1 for c in caps if c == 100),
            "seeds": len(caps),
            "worst_margin": min(margins),
            "median_margin": round(float(np.median(margins)), 3),
            "negative_margin_seeds": sum(1 for m in margins if m <= 0),
            "false_accepts": fp,
            "wrongs_above_cap": wrongs,
            "fields_lost_at_cap": lost,
        })
    return rows


def _correct_mask(r):
    """Boolean per stored field: did argmax name the true filler?"""
    return r["_mask"]


def main():
    if os.path.exists(CACHE) and "--rebuild" not in sys.argv:
        with open(CACHE, encoding="utf-8") as fh:
            data = json.load(fh)
        print(f"loaded {CACHE}: {len(data)} (seed, load) records")
    else:
        print(f"collecting {len(SEEDS)} seeds x {len(CAP_LOADS)} full loads "
              f"+ {len(SCREEN_LOADS)} screens", flush=True)
        cb = codebook("f:", N_FILLERS, transposed=True)
        data = collect(cb)
        with open(CACHE, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        print(f"wrote {CACHE}")

    # Attach correctness masks now that everything is loaded.
    cb = codebook("f:", N_FILLERS, transposed=True)
    for r in data:
        if "_mask" in r:
            continue
        tag = f"t3w:s{r['seed']}"
        if r["kind"] == "full":
            idx = list(range(r["load"]))
        else:
            g = torch.Generator().manual_seed(r["seed"] * 1000 + r["load"])
            idx = sorted(int(j) for j in torch.randperm(r["load"], generator=g)[:60])
        roles, _ = shape_ground_truth(0, tag=tag)
        clay = Clay()
        for i in range(max(idx) + 1):
            rr, ff = shape_ground_truth(i, tag=tag)
            clay.write(shape_key(i, tag=tag), rr,
                       fields_to_vectors(cb, ff, n_entries=N_FILLERS))
        keys = [shape_key(i, tag=tag) for i in idx]
        _, _, _, sarg = probe_at(clay, cb, roles, keys)
        truth = torch.tensor([shape_ground_truth(i, tag=tag)[1] for i in idx])
        r["_mask"] = (sarg.reshape(-1) == truth.reshape(-1)).tolist()

    rows = evaluate(data)

    print()
    print("=" * 118)
    print(f"THRESHOLD COMPARISON over {len(SEEDS)} seeds. "
          f"Cap from FULL population only. wrong must be 0, false accepts must be 0.")
    print("=" * 118)
    print(f"{'z_thr':>6} {'cap min':>8} {'cap med':>8} {'cap max':>8} {'unanim':>7} "
          f"{'seeds@100':>10} {'worst margin':>13} {'med margin':>11} "
          f"{'neg marg':>9} {'falsAcc':>8} {'wrong':>6}")
    print("-" * 118)
    for r in rows:
        print(f"{r['threshold']:>6} {r['cap_min']:>8} {r['cap_median']:>8} "
              f"{r['cap_max']:>8} {str(r['cap_unanimous']):>7} "
              f"{r['cap_100_seeds']:>4}/{r['seeds']:<5} {r['worst_margin']:>13.3f} "
              f"{r['median_margin']:>11.3f} {r['negative_margin_seeds']:>9} "
              f"{r['false_accepts']:>8} {r['wrongs_above_cap']:>6}")

    print()
    print("cap distribution per threshold (how many seeds land on each cap):")
    for r in rows:
        dist = {}
        for c in r["caps"]:
            dist[c] = dist.get(c, 0) + 1
        pretty = ", ".join(f"{k}:{v}" for k, v in sorted(dist.items()))
        print(f"  z>={r['threshold']}: {pretty}")

    print()
    print("=" * 118)
    print("Never-written noise ceiling per load, pooled over all seeds.")
    print("This is what the threshold must clear. z should be flat in load.")
    print("=" * 118)
    print(f"{'load':>6} {'kind':>7} {'n probes':>9} {'max z':>8} {'p99 z':>8} "
          f"{'med z':>8} {'max score':>10}")
    for load in list(CAP_LOADS) + list(SCREEN_LOADS):
        sel = [r for r in data if r["load"] == load]
        if not sel:
            continue
        kind = sel[0]["kind"]
        uz = np.concatenate([r["u_z"] for r in sel])
        us = np.concatenate([r["u_score"] for r in sel])
        print(f"{load:>6} {kind:>7} {len(uz):>9} {uz.max():>8.3f} "
              f"{np.percentile(uz, 99):>8.3f} {np.median(uz):>8.3f} {us.max():>10.4f}")

    print()
    print("Stored-field z at load 100, pooled: the cost side of the trade.")
    sel = [r for r in data if r["load"] == 100 and r["kind"] == "full"]
    sz = np.concatenate([r["s_z"] for r in sel])
    print(f"  n = {len(sz)} fields across {len(sel)} seeds")
    for q in (0, 0.1, 0.5, 1, 2, 5):
        print(f"  p{q:<4} = {np.percentile(sz, q):7.3f}")
    for thr in THRESHOLDS:
        lost = int((sz < thr).sum())
        print(f"  z>={thr}: {lost:>4} of {len(sz)} fields lost "
              f"({lost / len(sz) * 100:.2f}%)")


if __name__ == "__main__":
    main()