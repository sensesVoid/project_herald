"""Pipeline stage budget: does each stage of the proposed pipeline have
headroom, and do the losses compound?

Target pipeline:
    concept generator -> shape -> activate -> superpose -> sparsify
                      -> resonate -> reason -> deactivate/reset

If each stage costs signal-to-noise, and the stages compose multiplicatively,
then measuring only the composite tells us *that* it failed and nothing about
*which stage* failed. So measure each stage separately, against a never-written
control at the same stage, and predict the composite from the parts.

Three stages are in question, because two of them have failing evidence in this
programme's own archive:

  sparsify  sign(x) with a dead zone. Cheap, but clay.md 5.3 item 9 records a
            ternary readout giving confident WRONG answers once load passed the
            cap, and item 10 records that sparsity did not raise capacity.

  resonate  iterative retrieval. clay.md 5.3 item 4 records a resonator network
            on a shared clay recovering 31/40 composites with nothing else
            loaded and 3/40 with 100 background shapes. HD_MOE SR-0's zero-state
            law says superposition *destroys* the zeros that resonance needs:
            at S=64 the container is 92.9% nonzero.

So this measures, at load S:
    SNR     = median z of the CORRECT field on a written key
    CEILING = max z over never-written keys at the same stage
    margin  = SNR - CEILING
A stage is viable only if margin stays positive as S grows. A stage with a
positive median but a CEILING above it is a false-accept machine regardless of
its median.
"""

import json

import numpy as np
import torch
import torchhd

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))
from paths import PIPE_BUDGET

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))

from clay import (
    D,
    N_FILLERS,
    N_ROLES,
    Clay,
    atom,
    codebook,
    fields_to_vectors,
    shape_ground_truth,
    shape_key,
)

SEEDS = (1, 2, 3)
LOADS = (1, 4, 16, 32, 64)
N_WRITTEN_PROBE = 40
N_UNWRITTEN_PROBE = 100
THETA_FRAC = 0.5          # sparsify dead zone, as a fraction of the probe's std
RESONATE_ITER = (1, 3, 10)


def stats(rows):
    """(correct-field z, never-written z) for a batch of probe rows."""
    zs = []
    for row in rows:
        b = int(row.argmax())
        rest = torch.cat([row[:b], row[b + 1:]])
        zs.append((float(row[b]) - float(rest.mean())) / max(float(rest.std()), 1e-12))
    return np.asarray(zs)


def sparsify(probe, theta):
    """Ternarise: keep sign where |x| clears the dead zone, else zero."""
    return torch.sign(probe) * (probe.abs() > theta)


def resonate(probe, cb, n_iter):
    """Iterative retrieval: re-project toward the codebook n_iter times.

    The classic move: weight each codebook entry by its correlation to the
    current state, add those back, renormalize, repeat. Renormalizing each
    step is not cosmetic -- without it the state grows geometrically and
    overflows to nan by iteration 10.
    """
    state = probe.clone()
    for _ in range(n_iter):
        # cb is stored (D, n_entries) contiguous for scoring speed, so this
        # matmul is state @ cb -> (n_rows, n_entries).
        sims = state @ cb
        state = state + sims @ cb.T
        state = state / state.norm(dim=1, keepdim=True).clamp(min=1e-12)
    return state * probe.norm(dim=1, keepdim=True).clamp(min=1e-12)


def measure(clay, cb, roles, keys, tag, stage, n_iter=0):
    """Apply one pipeline stage and score every row."""
    act = torch.stack([clay.activate(k) for k in keys])
    probes = (act.unsqueeze(1) * roles.to(torch.int32)).reshape(-1, clay.dimensions).float()

    if stage == "raw":
        out = probes
    elif stage == "sparse":
        theta = THETA_FRAC * probes.std()
        out = sparsify(probes, theta)
    elif stage == "resonate":
        out = resonate(probes, cb, n_iter)
    else:
        raise ValueError(stage)

    scores = out @ cb / clay.dimensions
    return scores


def run_seed(seed):
    cb = codebook("f:", N_FILLERS, transposed=True)
    tag = f"pipe:s{seed}"
    roles, _ = shape_ground_truth(0, tag=tag)
    written_keys, truths, unwritten_keys = [], [], []
    for i in range(max(LOADS)):
        r, f = shape_ground_truth(i, tag=tag)
        written_keys.append(shape_key(i, tag=tag))
        truths.append(f)
    for i in range(N_UNWRITTEN_PROBE):
        unwritten_keys.append(shape_key(i, tag=f"{tag}-unwritten"))

    rows = []
    clay = Clay()
    written_upto = 0
    for load in LOADS:
        for i in range(written_upto, load):
            r, f = shape_ground_truth(i, tag=tag)
            clay.write(shape_key(i, tag=tag), r,
                       fields_to_vectors(cb, f, n_entries=N_FILLERS))
        written_upto = load

        # Probe only concepts that ARE written at this load. Probing the full
        # list at load 1 would count 39 never-written keys as written probes
        # and report them as wrong argmaxes -- a probe bug, not a substrate
        # result.
        n_probe = min(load, N_WRITTEN_PROBE)
        wk = written_keys[:n_probe]
        wt = truths[:n_probe]

        for stage, n_iter in [("raw", 0), ("sparse", 0),
                              ("resonate", 1), ("resonate", 3), ("resonate", 10)]:
            name = stage if stage != "resonate" else f"resonate{n_iter}"

            s_rows = measure(clay, cb, roles, wk, tag, stage, n_iter)
            s_rows = s_rows.reshape(len(wk), N_ROLES, N_FILLERS)
            u_rows = measure(clay, cb, roles, unwritten_keys, tag, stage, n_iter)
            u_rows = u_rows.reshape(N_UNWRITTEN_PROBE, N_ROLES, N_FILLERS)

            # SNR: z of the correct entry for each written field
            snr, wrongs = [], 0
            for k in range(len(wk)):
                for r in range(N_ROLES):
                    row = s_rows[k, r]
                    snr.append(float(stats(row.unsqueeze(0))[0]))
                    if int(row.argmax()) != wt[k][r]:
                        wrongs += 1
            ceiling = float(np.max([stats(u_rows[i, r].unsqueeze(0))[0]
                                    for i in range(N_UNWRITTEN_PROBE)
                                    for r in range(N_ROLES)]))

            snr_arr = np.asarray(snr)
            rows.append({
                "load": load, "stage": name,
                "snr_median": float(np.median(snr_arr)),
                "snr_p10": float(np.percentile(snr_arr, 10)),
                "snr_min": float(snr_arr.min()),
                "ceiling": ceiling,
                "margin": float(np.median(snr_arr) - ceiling),
                "wrong_argmax": wrongs,
                "n_fields": len(snr),
            })
    return rows


def main():
    all_rows = []
    for seed in SEEDS:
        all_rows += run_seed(seed)
        print(f"seed {seed} done", flush=True)

    stages = ["raw", "sparse", "resonate1", "resonate3", "resonate10"]
    print()
    print("=" * 108)
    print("PIPELINE STAGE BUDGET. margin = median SNR - never-written ceiling. "
          "Negative margin = false accepts.")
    print("=" * 108)
    print(f"{'stage':>12} {'load':>5} {'SNR med':>8} {'SNR p10':>8} {'SNR min':>8} "
          f"{'ceiling':>8} {'margin':>8} {'wrongArg':>9}")
    print("-" * 108)
    for stage in stages:
        for load in LOADS:
            sel = [r for r in all_rows if r["stage"] == stage and r["load"] == load]
            if not sel:
                continue
            med = float(np.median([r["snr_median"] for r in sel]))
            p10 = float(np.median([r["snr_p10"] for r in sel]))
            mn = float(np.min([r["snr_min"] for r in sel]))
            ceil = float(np.max([r["ceiling"] for r in sel]))
            wrong = sum(r["wrong_argmax"] for r in sel)
            print(f"{stage:>12} {load:>5} {med:>8.2f} {p10:>8.2f} {mn:>8.2f} "
                  f"{ceil:>8.2f} {med - ceil:>8.2f} {wrong:>9}")
        print()

    with open(PIPE_BUDGET, "w", encoding="utf-8") as fh:
        json.dump(all_rows, fh, indent=2)
    print(f"wrote {PIPE_BUDGET}")


if __name__ == "__main__":
    main()