"""Diagnostic: why does the T0 vote score read 0.1414 when clay.md's reference
says 0.112? Not a gate — a scratch investigation, kept so the answer is not
re-derived.

Two definitions are in play:

  (A) cos(atom, raw_sum)      = <atom, sum> / (|atom| |sum|)
      For a member, <atom, sum> = D + noise, so A ~ 1/sqrt(S).
  (B) <atom, sign(sum)> / |sum|
      Numerator is ~N(0, D) so E|B| ~ sqrt(2D/pi), giving sqrt(2/(pi S)).

clay.md's theory value sqrt(2/(pi*50)) = 0.1128 is definition (B).
"""

import numpy as np
import torch
import torchhd

D = 65536
S = 50
N = 500

pool = torchhd.random(N, D, vsa="MAP", generator=torch.Generator().manual_seed(7))
members = pool[:S]

raw = members.numpy().astype(np.int64).sum(axis=0)
acc = members.to(torch.int32).sum(dim=0)
accf = acc.to(torch.float64)

norm_atom = float(members[0].norm())
norm_sum = float(accf.norm())

print(f"pool {N} atoms, {S} members")
print("sum: norm", round(norm_sum, 1), "expected sqrt(S*D) =", round(float(np.sqrt(S * D)), 1))
print("sum: |unique|", int(acc.unique().numel()), "range", int(acc.min()), int(acc.max()))
print("sum matches numpy:", bool((acc.numpy().astype(np.int64) == raw).all()))
print()

print("--- definition A: cos(atom, raw_sum) ---")
dotsA = pool.numpy().astype(np.float64) @ raw
cosA = dotsA / (norm_atom * norm_sum)
print("member  dots[0]", int(dotsA[0]), " D =", D, " -> cos", round(float(cosA[0]), 5))
print("member  cos mean:", round(float(cosA[:S].mean()), 5),
      " theory 1/sqrt(S) =", round(1 / np.sqrt(S), 5))
print("nonmem  |cos| max:", round(float(np.abs(cosA[S:]).max()), 5),
      " theory ~3.3/sqrt(S) =", round(3.3 / np.sqrt(S), 5))
print()

print("--- definition B: <atom, sign(sum)> / |sum| ---")
sign = np.sign(raw)
valB = (pool.numpy().astype(np.float64) @ sign) / norm_sum
print("member  mean:", round(float(valB[:S].mean()), 5),
      " mean|.|:", round(float(np.abs(valB[:S]).mean()), 5),
      " theory sqrt(2/(pi*S)) =", round(float(np.sqrt(2 / (np.pi * S))), 5))
print("nonmem  |.| max:", round(float(np.abs(valB[S:]).max()), 5))
print()

print("--- torchhd.cosine_similarity: which definition is it? ---")
thd = torchhd.cosine_similarity(accf.to(torch.float32).unsqueeze(0), pool)[0].numpy()
print("torchhd member mean:", round(float(thd[:S].mean()), 5),
      " nonmember max:", round(float(np.abs(thd[S:]).max()), 5))
print("manual-A member mean:", round(float(cosA[:S].mean()), 5),
      " nonmember max:", round(float(np.abs(cosA[S:]).max()), 5))
print("-> matches A?" , np.abs(thd - cosA).max() < 1e-4)
print()

print("--- how clay.md gates.py actually scores (the 37 ms path) ---")
scores = (accf.to(torch.float32).unsqueeze(0) @ pool.to(torch.float32).T) / D
print("dot/D member mean:", round(float(scores[0, :S].mean()), 5),
      " nonmember max:", round(float(np.abs(scores[0, S:].numpy()).max()), 5))
print("reference numbers: members 0.112, best non-member 0.013")
print("member 0.112 is 1/sqrt(50)/1.259 ~ sqrt(2/pi)/sqrt(50) -> definition B scaled")
print("nonmember 0.013 ~ 3.3/sqrt(D) =", round(3.3 / np.sqrt(D), 5), " -> independent atoms")