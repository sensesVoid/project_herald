"""Gate T2 — fresh process recall.

Runs in its own interpreter. It is given a clay file and nothing else: no
pickle, no cached atoms, no in-memory state from the writer. If any of the
regeneration machinery were secretly load-bearing rather than seed-derived,
this is where it shows.

Checks every shape against ground truth recomputed from its index alone.
Reference: 100 of 100 exact.

Usage (called by gates.py T2, safe to run by hand):
    python recall_fresh.py <clay_file> <n_shapes> <tag>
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


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__)
        return 2
    path, n_shapes, tag = argv[1], int(argv[2]), argv[3]

    # The clay file is the only input. Everything else is regenerated.
    clay = Clay.load(path)
    cb = codebook("f:", N_FILLERS, transposed=True)

    exact = refused = wrong = 0
    scores, zs = [], []
    started = time.perf_counter()

    for i in range(n_shapes):
        roles, truth = shape_ground_truth(i, tag=tag)
        reported = clay.decode(shape_key(i, tag=tag), roles, cb, transposed=True)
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
        "exact": exact,
        "refused": refused,
        "wrong": wrong,
        "mean_score": round(sum(scores) / len(scores), 5) if scores else None,
        "min_z": round(min(zs), 3) if zs else None,
        "mean_z": round(sum(zs) / len(zs), 3) if zs else None,
        "seconds_total": round(elapsed, 3),
        "ms_per_shape": round(elapsed / n_shapes * 1000, 2) if n_shapes else None,
    }
    print(json.dumps(result))
    # Wrong must be 0. Exact-or-refuse is the bar (clay.md rule 2).
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))