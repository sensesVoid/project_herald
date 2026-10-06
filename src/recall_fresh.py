"""Gate T2 — fresh process recall.

Runs in its own interpreter. It is given a clay file and nothing else: no
pickle, no cached atoms, no in-memory state from the writer. If any of the
regeneration machinery were secretly load-bearing rather than seed-derived,
this is where it shows.

Checks every shape against ground truth recomputed from its index alone.
Reference: 100 of 100 exact.

Usage (called by gates.py T2, safe to run by hand):
    python recall_fresh.py <clay_file> <n_shapes> <tag> [z_thr]

The z bar is an argument rather than an implicit default, so a recorded result
always states the bar it was measured at. The bar is echoed back in the JSON so
a result can never be compared against a run at a different threshold.
"""

from __future__ import annotations

import json
import sys
import time

from clay import (
    N_FILLERS,
    N_ROLES,
    Clay,
    classify,
    codebook,
    shape_ground_truth,
    shape_key,
)


DEFAULT_Z = 5.5
"""Matches Clay.decode's own default. T2's published 100/100 reference was
measured at 5.0; at 5.5 seed 1 reads 98/100 (2 fields at min_z 5.232)."""


def main(argv: list[str]) -> int:
    if len(argv) not in (4, 5):
        print(__doc__)
        return 2
    path, n_shapes, tag = argv[1], int(argv[2]), argv[3]
    z_thr = float(argv[4]) if len(argv) == 5 else DEFAULT_Z

    # The clay file is the only input. Everything else is regenerated.
    clay = Clay.load(path)
    cb = codebook("f:", N_FILLERS, transposed=True)

    exact = refused = wrong = 0
    scores, zs = [], []
    started = time.perf_counter()

    for i in range(n_shapes):
        roles, truth = shape_ground_truth(i, tag=tag)
        reported = clay.decode(shape_key(i, tag=tag), roles, cb,
                               z_thr=z_thr, transposed=True)
        verdict = classify(reported, truth)
        exact += verdict == "exact"
        refused += verdict == "refused"
        wrong += verdict == "wrong"
        for _, score, z in reported:
            scores.append(score)
            zs.append(z)

    elapsed = time.perf_counter() - started

    result = {
        "shapes": n_shapes,
        "z_thr": z_thr,
        "exact": exact,
        "refused": refused,
        "wrong": wrong,
        "all_exact": exact == n_shapes,
        "mean_score": round(sum(scores) / len(scores), 5) if scores else None,
        "min_z": round(min(zs), 3) if zs else None,
        "mean_z": round(sum(zs) / len(zs), 3) if zs else None,
        "seconds_total": round(elapsed, 3),
        "ms_per_shape": round(elapsed / n_shapes * 1000, 2) if n_shapes else None,
    }
    print(json.dumps(result))
    # Wrong must be 0, always. A refusal at a given bar is not a failure, so
    # exit 0 when wrong == 0 even if some fields refused -- but say so via the
    # all_exact flag rather than by the exit code.
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))