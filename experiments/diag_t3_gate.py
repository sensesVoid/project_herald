"""Find a scale-free acceptance gate for decode.

T3's failure: never-written keys get accepted because tau=0.5 is an ABSOLUTE
floor on a score that grows as sqrt(load). Two gates are available and only one
of them is scale-free:

  z        = (best - mean(rest)) / std(rest)          already scale-free
  top2gap  = (best - second) / std(rest)              also scale-free

Both are ratios to the row's own spread, so neither grows with load. An
absolute floor cannot work: signal on a correct read is ~1.0 at every load
(unit recovery), while the max of 1024 crosstalk entries climbs past 1.6 by
load 1000. The signal is bounded and the noise is not, so any fixed floor
either fires on noise at high load or kills the signal at low load.

AM-18 in the KGM archive already says this: rank-based readouts survive
bundling, absolute-floor readouts die at k>=8.

This measures z and top2gap on BOTH populations -- stored shapes at several
loads, and never-written keys at the same loads -- so the gate is chosen on
measured separation rather than on a plausible story.
"""

import numpy as np
import torch

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))

from clay import (
    N_FILLERS,
    N_ROLES,
    Clay,
    codebook,
    fields_to_vectors,
    shape_ground_truth,
    shape_key,
)

TAG = "t3:s1"
LOADS = (25, 100, 200, 400, 1000)
N_PROBE = 200
N_STORED = 100


def stats_of(rows: torch.Tensor) -> dict:
    """Per-row acceptance statistics for a (n_rows, n_entries) score matrix."""
    zs, gaps, scores, tops = [], [], [], []
    for row in rows:
        b = int(row.argmax())
        rest = torch.cat([row[:b], row[b + 1:]])
        sd = max(float(rest.std()), 1e-12)
        mean = float(rest.mean())
        second = float(rest.max())
        zs.append((float(row[b]) - mean) / sd)
        gaps.append((float(row[b]) - second) / sd)
        scores.append(float(row[b]))
        tops.append(second)
    return {
        "z": np.array(zs), "gap": np.array(gaps),
        "score": np.array(scores), "second": np.array(tops),
    }


def fmt(name, arr):
    return (f"{name:>26}  min {arr.min():7.3f}  p05 {np.percentile(arr, 5):7.3f}  "
            f"med {np.median(arr):7.3f}  max {arr.max():7.3f}")


cb = codebook("f:", N_FILLERS, transposed=True)
clay = Clay()
probe_keys = [shape_key(i, tag=f"{TAG}-unwritten") for i in range(N_PROBE)]
written = 0

print("=" * 96)
print("STORED shapes vs NEVER-WRITTEN keys, same load, same clay")
print("=" * 96)

for load in LOADS:
    for i in range(written, load):
        r, f = shape_ground_truth(i, tag=TAG)
        clay.write(shape_key(i, tag=TAG), r, fields_to_vectors(cb, f, n_entries=N_FILLERS))
    written = load

    roles, _ = shape_ground_truth(0, tag=TAG)
    # stored: only shapes actually in the clay
    stored_idx = list(range(min(load, N_STORED)))
    sk = [shape_key(i, tag=TAG) for i in stored_idx]
    uk = probe_keys if load >= min(load, N_PROBE) else probe_keys[:load]

    s_rows, u_rows = [], []
    for keys, sink in ((sk, s_rows), (uk, u_rows)):
        act = torch.stack([clay.activate(k) for k in keys])
        pr = (act.unsqueeze(1) * roles.to(torch.int32)).reshape(-1, clay.dimensions).float()
        sink.append(pr @ cb / clay.dimensions)

    s = stats_of(torch.cat(s_rows))
    u = stats_of(torch.cat(u_rows))

    print(f"\n--- load {load}  ({len(stored_idx)} stored shapes = "
          f"{len(stored_idx) * N_ROLES} fields; {len(uk)} unwritten keys = "
          f"{len(uk) * N_ROLES} fields)")
    print(f"  STORED")
    for k in ("score", "z", "gap"):
        print("   " + fmt(k, s[k]))
    print(f"  NEVER-WRITTEN")
    for k in ("score", "z", "gap"):
        print("   " + fmt(k, u[k]))

    # Separation on each candidate: worst stored vs best unwritten.
    for k in ("score", "z", "gap"):
        lo, hi = s[k].min(), u[k].max()
        sep = lo - hi
        verdict = "SEPARATES" if sep > 0 else "OVERLAP"
        print(f"  -> {k:>6}: worst stored {lo:7.3f}  best unwritten {hi:7.3f}  "
              f"margin {sep:+7.3f}  {verdict}")

print()
print("=" * 96)
print("PURE NOISE baseline: 1600 rows x 1024 iid N(0,1). No clay involved.")
print("=" * 96)
g = torch.Generator().manual_seed(5)
noise = stats_of(torch.randn(N_PROBE * N_ROLES, N_FILLERS, generator=g))
for k in ("score", "z", "gap"):
    print("  " + fmt(k, noise[k]))
print()
print("  gates that clear pure noise over 1600 draws:")
for name, arr, thr in (("z > 5.0", noise["z"], 5.0), ("z > 5.5", noise["z"], 5.5),
                       ("z > 6.0", noise["z"], 6.0), ("gap > 3", noise["gap"], 3.0),
                       ("gap > 4", noise["gap"], 4.0), ("gap > 5", noise["gap"], 5.0),
                       ("gap > 8", noise["gap"], 8.0), ("score > 0.5", noise["score"], 0.5)):
    print(f"    {name:>14}: {int((arr > thr).sum()):>5} false accepts  "
          f"(max {arr.max():.3f})")