"""Diagnostic: never-written keys are being ACCEPTED, and the score rises with
load. Which of the two gates (tau or z) is failing, and is the false positive
a threshold problem or a leak?

Observation from T3: at load 100 one never-written key scored 0.5925 with
z=5.127 and was accepted. At load 750 the accepted scores reach 1.55.

Two candidate explanations:

  (A) Threshold problem. For a key nobody stored, the probe is pure
      crosstalk: a row of near-iid noise. Its max over 1024 entries is a
      max-of-noise statistic, so z = (best - mean)/std of a noise row is
      ~Gumbel and INDEPENDENT of load. A fixed z=5 bar over 1600 fields then
      has a fixed false-positive rate, and the score should stay ~O(1/sqrt(D))
      rather than climbing with load.

  (B) Leak. If the score climbs with load, the probe is not pure noise --
      something correlates the never-written key with stored content. That
      would be a correctness failure, not a tuning failure.

This measures the score and z distributions against load and decides.
"""

import numpy as np
import torch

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

TAG = "t3:s1"
LOADS = (25, 50, 100, 150, 200, 400, 1000)
N_PROBE = 200

cb = codebook("f:", N_FILLERS, transposed=True)
roles, _ = shape_ground_truth(0, tag=TAG)
probe_keys = [shape_key(i, tag=f"{TAG}-unwritten") for i in range(N_PROBE)]

clay = Clay()
written = 0
print(f"{'load':>5} {'rms(M)':>9} {'mean|sc|':>9} {'maxsc':>8} {'maxz':>7} "
      f"{'meanz':>7} {'sc>=0.5':>8} {'z>=5':>6} {'both':>5}")
print("-" * 74)

rows = []
for load in LOADS:
    for i in range(written, load):
        r, f = shape_ground_truth(i, tag=TAG)
        clay.write(shape_key(i, tag=TAG), r, fields_to_vectors(cb, f, n_entries=N_FILLERS))
    written = load

    reported = clay.decode_many(probe_keys, roles, cb)
    sc = [s for x in reported for _, s, _ in x]
    zs = [z for x in reported for _, _, z in x]
    rms = float(clay.M.to(torch.float32).pow(2).mean().sqrt())

    n_sc = sum(1 for s in sc if s >= 0.5)
    n_z = sum(1 for z in zs if z >= 5.0)
    n_both = sum(1 for s, z in zip(sc, zs) if s >= 0.5 and z >= 5.0)
    rows.append((load, rms, max(sc), max(zs)))

    print(f"{load:>5} {rms:>9.2f} {np.mean(np.abs(sc)):>9.4f} {max(sc):>8.4f} "
          f"{max(zs):>7.3f} {np.mean(zs):>7.3f} {n_sc:>8} {n_z:>6} {n_both:>5}")

print()
print("--- verdict ---")
rms_ratios = [rows[i + 1][1] / rows[i][1] for i in range(len(rows) - 1)]
load_ratios = [(rows[i + 1][0] / rows[i][0]) for i in range(len(rows) - 1)]
print(f"  clay rms growth vs load growth, load/sqrt(load) would be the crosstalk law:")
for i, (lr, rr) in enumerate(zip(load_ratios, rms_ratios)):
    print(f"    x{load_ratios[i]:>6.2f} load -> x{rr:>6.3f} rms   "
          f"(expected sqrt: x{np.sqrt(load_ratios[i]):.3f})")

print()
print(f"  max score vs load: {[round(r[2], 4) for r in rows]}")
print(f"  if the max score CLIMBS with load, the probe is not pure noise -> a leak")
print(f"  max z vs load:     {[round(r[3], 3) for r in rows]}")
print(f"  if max z is flat, the false positive is a fixed-rate threshold effect")

print()
print("--- what does a pure-noise row's z look like? ---")
print("  Simulate: 1600 rows x 1024 iid N(0,1) entries, z = (max-mean)/std.")
g = torch.Generator().manual_seed(5)
noise = torch.randn(N_PROBE * N_ROLES, N_FILLERS, generator=g)
flat_best, flat_z = [], []
for row in noise:
    b = int(row.argmax())
    rest = torch.cat([row[:b], row[b + 1:]])
    flat_best.append(float(row[b]))
    flat_z.append((row[b] - rest.mean()) / max(float(rest.std()), 1e-12))
flat_z = np.array(flat_z)
print(f"  pure noise max z over {len(flat_z)} draws: {flat_z.max():.3f}")
for t in (3.0, 4.0, 5.0, 5.5, 6.0, 7.0):
    print(f"    P(z > {t}) = {np.mean(flat_z > t):.4f}  -> expected false positives "
          f"in 1600 draws: {np.mean(flat_z > t) * len(flat_z):.1f}")