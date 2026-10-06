"""Pick the decode gate on measured evidence, not on a plausible story.

T3 failed because acceptance required `score >= tau AND z >= z_thr`. Score is
dot/D, unbounded, and grows as sqrt(load): a never-written key's max score runs
0.265 (load 25) to 1.643 (load 1000), so tau=0.5 accepts all 1600 fields at
load 200 and beyond. Absolute floors on unbounded statistics cannot work.

Two scale-free candidates, each a ratio to the row's own spread:
    z   = (best - mean(rest)) / std(rest)
    gap = (best - second) / std(rest)

diag_t3_gate.py showed each separates stored from never-written at the cap on
its own, but thinly, and each has false accepts at *different* loads. Requiring
both is stricter than either alone. This sweeps the (z_thr, gap_thr) plane over
all three seeds and every load, and reports what each candidate gate actually
costs: exact counts, refusals, wrongs, and unwritten false accepts.

The bar is exact-or-refuse: wrong must be 0 everywhere, unwritten must be 0
false accepts everywhere, and the cap must not drop.
"""

import itertools
import numpy as np
import torch

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))

from clay import (
    N_FILLERS,
    N_ROLES,
    Clay,
    codebook,
    content,
    fields_to_vectors,
    shape_key,
    shape_ground_truth,
)

SEEDS = (1, 2, 3)
LOADS = (25, 50, 75, 100, 125, 150, 175, 200, 250, 300, 400, 500, 750, 1000)
N_PROBE = 200
SAMPLE_ABOVE = 60
FULL_BELOW = 100


def row_stats(probes: torch.Tensor, cb: torch.Tensor, d: int):
    """(best, z, gap, runner_up) per row for a batch of probes."""
    scores = probes @ cb / d
    best_i = scores.argmax(dim=1)
    ar = torch.arange(scores.shape[0])
    best = scores[ar, best_i]
    masked = scores.clone()
    masked[ar, best_i] = float("-inf")
    second = masked.max(dim=1).values
    n = scores.shape[1]
    total = scores.sum(dim=1)
    total_sq = scores.pow(2).sum(dim=1)
    # std of the rest, computed from the full row minus the winner
    rest_n = n - 1
    rest_mean = (total - best) / rest_n
    rest_var = (total_sq - best.pow(2)) / rest_n - rest_mean.pow(2)
    rest_std = rest_var.clamp(min=1e-24).sqrt()
    z = (best - rest_mean) / rest_std
    gap = (best - second) / rest_std
    return best, z, gap, second, best_i


def sweep_gate(cb, tag):
    """Collect stats for one seed at every load, stored and unwritten."""
    clay = Clay()
    roles, _ = shape_ground_truth(0, tag=tag)
    probe_keys = [shape_key(i, tag=f"{tag}-unwritten") for i in range(N_PROBE)]
    written = 0
    out = []

    for load in LOADS:
        for i in range(written, load):
            r, f = shape_ground_truth(i, tag=tag)
            clay.write(shape_key(i, tag=tag), r, fields_to_vectors(cb, f, n_entries=N_FILLERS))
        written = load

        idx = (list(range(load)) if load <= FULL_BELOW
               else sorted(int(j) for j in torch.randperm(
                   load, generator=torch.Generator().manual_seed(abs(hash((tag, load))) % 2**31)
               )[:SAMPLE_ABOVE]))

        act = torch.stack([clay.activate(shape_key(i, tag=tag)) for i in idx])
        sp = (act.unsqueeze(1) * roles.to(torch.int32)).reshape(-1, clay.dimensions).float()
        s_best, s_z, s_gap, s_second, s_arg = row_stats(sp, cb, clay.dimensions)

        uact = torch.stack([clay.activate(k) for k in probe_keys])
        up = (uact.unsqueeze(1) * roles.to(torch.int32)).reshape(-1, clay.dimensions).float()
        u_best, u_z, u_gap, u_second, _ = row_stats(up, cb, clay.dimensions)

        # Which stored fields are actually correct? A wrong is a confident
        # accept that names the wrong filler.
        truths = []
        for i in idx:
            truths.append(shape_ground_truth(i, tag=tag)[1])
        truths_t = torch.tensor(truths)

        out.append({
            "load": load, "idx": idx, "n": len(idx),
            "sampled": len(idx) < load,
            "s_z": s_z, "s_gap": s_gap, "s_score": s_best,
            "u_z": u_z, "u_gap": u_gap, "u_score": u_best,
            "truth": truths_t, "arg": s_arg,
        })
    return out


def evaluate(data, z_thr, gap_thr, use_tau=None):
    """Apply a gate to one seed's collected stats. Returns per-load counts."""
    rows = []
    for d in data:
        accept = (d["s_z"] >= z_thr) & (d["s_gap"] >= gap_thr)
        if use_tau is not None:
            accept &= d["s_score"] >= use_tau
        truth = d["truth"].reshape(-1)
        n_fields = truth.numel()
        correct = (d["arg"].reshape(-1) == truth)
        accepted = accept
        wrong = int((accepted & ~correct).sum())
        exact = int((accepted & correct).sum())
        refused = int((~accepted).sum())
        u_accept = int(((d["u_z"] >= z_thr) & (d["u_gap"] >= gap_thr)).sum())
        rows.append({
            "load": d["load"], "n_fields": n_fields, "sampled": d["sampled"],
            "exact": exact, "refused": refused, "wrong": wrong,
            "u_false": u_accept,
            "all_exact": exact == n_fields,
            "cap_ok": exact == n_fields and wrong == 0 and u_accept == 0,
        })
    return rows


def main():
    cb = codebook("f:", N_FILLERS, transposed=True)
    all_data = {}
    for s in SEEDS:
        all_data[s] = sweep_gate(cb, f"t3:s{s}")
        print(f"collected seed {s}", flush=True)

    cands = []
    # The spec's original gate, for reference.
    cands.append(("spec: score>=0.5 & z>=5.0", 5.0, 0.0, 0.5))
    # z alone at the spec bar.
    cands.append(("z>=5.0 only", 5.0, 0.0, None))
    # z alone raised, which is what K1 asks for.
    cands.append(("z>=5.5 only", 5.5, 0.0, None))
    cands.append(("z>=6.0 only", 6.0, 0.0, None))
    # gap alone.
    cands.append(("gap>=2.0 only", 0.0, 2.0, None))
    cands.append(("gap>=2.5 only", 0.0, 2.5, None))
    # both.
    for zt, gt in itertools.product((4.5, 5.0, 5.5), (1.5, 2.0, 2.5)):
        cands.append((f"z>={zt} & gap>={gt}", zt, gt, None))

    print()
    print("=" * 104)
    print("GATE SWEEP over 3 seeds x 14 loads. wrong must be 0; unwritten false accepts must be 0.")
    print("=" * 104)
    print(f"{'gate':<28} {'cap':>5} {'wrong':>6} {'uFalse':>7} {'exact@cap':>10} "
          f"{'refus@cap':>10} {'verdict':>10}")
    print("-" * 104)

    results = []
    for name, zt, gt, tau in cands:
        caps, wrongs, ufalse = [], 0, 0
        for s in SEEDS:
            rows = evaluate(all_data[s], zt, gt, tau)
            for r in rows:
                wrongs += r["wrong"]
                ufalse += r["u_false"]
            ok = [r["load"] for r in rows if r["cap_ok"]]
            caps.append(max(ok) if ok else 0)
        cap = max(caps)
        per_cap = []
        for s in SEEDS:
            rows = evaluate(all_data[s], zt, gt, tau)
            match = [r for r in rows if r["load"] == cap]
            per_cap.append(match[0] if match else {"exact": 0, "n_fields": 0, "refused": 0})
        ok = wrongs == 0 and ufalse == 0 and cap > 0
        results.append((name, zt, gt, tau, cap, wrongs, ufalse, ok))
        print(f"{name:<28} {cap:>5} {wrongs:>6} {ufalse:>7} "
              f"{per_cap[0]['exact']}/{per_cap[0]['n_fields']:>4} "
              f"{per_cap[0]['refused']:>6} "
              f"{'PASS' if ok else 'fail':>10}")

    print()
    print("=" * 104)
    print("PER-LOAD DETAIL for the spec gate and the best passing candidate")
    print("=" * 104)
    passing = [r for r in results if r[7]]
    show = [results[0]]
    if passing:
        best = max(passing, key=lambda r: (r[4], -r[5], -r[6]))
        if best[0] != results[0][0]:
            show.append(best)

    for name, zt, gt, tau, *_ in show:
        print(f"\n--- {name}  (z>={zt}, gap>={gt}"
              f"{', score>=' + str(tau) if tau else ''})")
        print(f"  {'load':>5} {'n_fld':>6} {'exact':>6} {'refus':>6} {'wrong':>6} {'uFalse':>7}")
        for s in SEEDS:
            for r in evaluate(all_data[s], zt, gt, tau):
                mark = "s" if r["sampled"] else "f"
                print(f"  s{s} {r['load']:>4}{mark} {r['n_fields']:>6} {r['exact']:>6} "
                      f"{r['refused']:>6} {r['wrong']:>6} {r['u_false']:>7}")


if __name__ == "__main__":
    main()