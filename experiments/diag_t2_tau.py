"""Diagnostic: T2 refuses everything. Why?

T2 gives 0/100 exact, 100 refused, 0 wrong. z is healthy (mean 9.04, min
5.23) so argmax is separating correctly; the tau gate is what rejects.

Hypothesis: the scoring basis is wrong. clay.md section 4 says decode scores
against the codebook and accepts at score >= 0.5, and section 5.1 implements
it as

    scores = (probes @ codebook.T) / D

That is a DOT PRODUCT over D, not a cosine. "~1.0 means present" in the
clay.md comment only makes sense for a dot product: a write stores key (x) role
(x) filler, and probing with key (x) role recovers filler with unit magnitude,
so <probe, filler>/D ~ 1.0 for the correct entry.

Cosine normalizes by |probe|, which grows like sqrt(load). At load 100 the
clay entries are ~sqrt(100), so cosine reads ~1/sqrt(load) = 0.1 and tau=0.5
can never be met.

This compares the two bases on the same T2 clay.
"""

import time

import torch
import torchhd

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))

from paths import ARTIFACTS
from clay import N_FILLERS, N_ROLES, Clay, codebook, shape_ground_truth, shape_key

D = 65536
TAG = "t2:s3"  # clay_t2.bin holds the LAST seed T2 wrote; SEEDS = (1, 2, 3)
N = 100

clay = Clay.load(os.path.join(ARTIFACTS, "clay_t2.bin"))
cb = codebook("f:", N_FILLERS)

print("clay: |M| max", int(clay.M.abs().max()), " rms", round(float(clay.M.to(torch.float32).pow(2).mean().sqrt()), 3))
print("theoretical rms sqrt(D*N) =", round((D * N) ** 0.5 / (D ** 0.5), 3),
      " i.e. sqrt(N) =", round(N ** 0.5, 3))
print()

dot_scores, cos_scores = [], []
dot_scores, cos_scores = [], []
t0 = time.perf_counter()
for i in range(N):
    roles, truth = shape_ground_truth(i, tag=TAG)
    key = shape_key(i, tag=TAG)
    x = clay.activate(key)
    probe = (x.unsqueeze(0) * roles.to(torch.int32)).to(torch.float32)

    # basis 1: clay.md 5.1 -- dot over D
    dot = (probe @ cb.T) / D
    # basis 2: torchhd cosine -- normalizes by |probe|
    cos = torchhd.cosine_similarity(probe, cb)

    for r in range(N_ROLES):
        dot_scores.append((float(dot[r, truth[r]]), r == 0))
        cos_scores.append((float(cos[r, truth[r]]), r == 0))
elapsed = time.perf_counter() - t0
# NOTE: clay_t2.bin is rewritten by every seed of T2, so it holds the LAST
# seed's content. Read it with that seed's tag or every score is garbage.
# Seed order is (1, 2, 3), so the file on disk is the seed-3 clay.

print(f"{N} shapes, {N * N_ROLES} fields, {elapsed:.2f}s total, "
      f"{elapsed / N * 1000:.1f} ms/shape")
print()

for name, vals in (("dot/D  (clay.md 5.1)", dot_scores), ("cosine  (torchhd)", cos_scores)):
    got = [v for v, _ in vals]
    print(f"--- {name} on the CORRECT entry ---")
    print(f"  mean {sum(got) / len(got):.4f}   min {min(got):.4f}   max {max(got):.4f}")
    print(f"  above tau=0.5: {sum(1 for v in got if v >= 0.5)}/{len(got)}")
    print()

# z behaviour is basis-independent (z is read from the same row after argmax),
# so only the absolute gate moves. Show the off-target spread to confirm the
# separation is real and not just small.
row_correct, row_best_wrong = [], []
for i in range(N):
    roles, truth = shape_ground_truth(i, tag=TAG)
    probe = (clay.activate(shape_key(i, tag=TAG)).unsqueeze(0)
             * roles.to(torch.int32)).to(torch.float32)
    dot = (probe @ cb.T) / D
    for r in range(N_ROLES):
        j = int(dot[r].argmax())
        s = dot[r].clone()
        s[j] = -1e9
        row_correct.append(float(dot[r, truth[r]]))
        row_best_wrong.append(float(s.max()))

print("--- separation on the dot/D basis ---")
print(f"  correct entry   mean {sum(row_correct) / len(row_correct):.4f}")
print(f"  best wrong      mean {sum(row_best_wrong) / len(row_best_wrong):.4f}"
      f"   max {max(row_best_wrong):.4f}")
ratio = (sum(row_correct) / len(row_correct)) / max(sum(row_best_wrong) / len(row_best_wrong), 1e-12)
print(f"  ratio {ratio:.1f}x   -> tau=0.5 sits inside the gap")