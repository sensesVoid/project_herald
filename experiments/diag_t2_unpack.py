"""Diagnostic: T2's correct entries score ~0 while wrong entries score ~0.33.

That inversion should not be possible if the write were correct: probing with
key (x) role must recover that role's own filler. So either the signal is
missing or the score is dominated by something else. Find out which, on a
single shape at load 1 where there is no crosstalk at all.
"""

import torch
import torchhd

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))

from clay import D, N_FILLERS, N_ROLES, Clay, codebook, shape_ground_truth, shape_key

TAG = "load1"

# ---- one shape, no crosstalk ------------------------------------------------
clay = Clay()
cb = codebook("f:", N_FILLERS)
roles, truth = shape_ground_truth(0, tag=TAG)
key = shape_key(0, tag=TAG)
fillers = cb[torch.tensor(truth, dtype=torch.long)]

clay.write(key, roles, fillers)
print("shape 0 truth:", truth)
print("clay rms", round(float(clay.M.to(torch.float32).pow(2).mean().sqrt()), 2),
      " max", int(clay.M.abs().max()))
print()

x = clay.activate(key)
print("activate: rms", round(float(x.to(torch.float32).pow(2).mean().sqrt()), 2),
      " (a clean unpack should give rms ~sqrt(2)=1.41)")
print()

probe = (x.unsqueeze(0) * roles.to(torch.int32)).to(torch.float32)
print("probe rms", round(float(probe.pow(2).mean().sqrt()), 3))

for r in range(N_ROLES):
    row = (probe[r] @ cb.T) / D
    j = int(row.argmax())
    own = float(row[truth[r]])
    masked = row.clone()
    masked[j] = float("-inf")
    second = float(masked.max())
    print(f"  role {r}: argmax={j} truth={truth[r]}  score@argmax={float(row[j]):+.4f}"
          f"  score@truth={own:+.4f}  runner_up={second:+.4f}"
          f"  {'OK' if j == truth[r] else 'MISMATCH'}")

print()
print("--- is the probe itself equal to the filler? ---")
r = 0
want = fillers[r]
got = probe[r]
print("  cos(probe, truth filler)      =", round(float(torchhd.cosine_similarity(got.unsqueeze(0), want.unsqueeze(0))[0]), 4))
print("  dot(probe, truth filler)/D   =", round(float((got * want).sum() / D), 4))
print("  |probe| per dim (should be 1)=", round(float(got.abs().mean()), 4),
      " unique", got.unique().numel())
print()

print("--- try the roles step alone: role (x) role ---")
for r in (0, 3, 7):
    prod = torchhd.bind(roles[r], roles[r])
    print(f"  role {r}: bind(role,role) == role ?", bool((prod == roles[r]).all()))

print()
print("--- unpack identity check: key (x) (key (x) filler) == filler ---")
p = torchhd.bind(key, torchhd.bind(key, fillers[0]))
print("  equals filler ?", bool((p == fillers[0]).all()))

print()
print("--- where does the 0.33 on wrong entries come from? ---")
row = (probe[0] @ cb.T) / D
order = torch.argsort(row.abs(), descending=True)[:6]
print("  top |scores| by index:", [(int(i), round(float(row[i]), 4)) for i in order])
print("  truth index", truth[0], "score", round(float(row[truth[0]]), 4))
print()
print("  mean score over all 1024 entries:", round(float(row.mean()), 5))
print("  std  score over all 1024 entries:", round(float(row.std()), 5))
print("  -> a nonzero mean means the probe has a DC component against every atom")