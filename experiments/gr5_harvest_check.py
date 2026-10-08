"""Pre-runner feasibility check for G-R5's error-harvest formula.

Question: bundled into the concept's core accumulator, which correction
moves the PROBE (probe = role * core, elementwise, as gr1/gr3 build it)
from reading V_wrong to reading V_target?

  (a) literal HD_MOE product:  d = role * (V_target * V_wrong)   on disagreement dims
  (b) oriented difference:     d = role * (V_target - V_wrong)   on disagreement dims

Accumulate k loops at gain = (1 - DCT), re-ternarize at t = ceil(m/4),
measure how often the target becomes the cleanup winner.
Pure synthetic random rows: no dictionary, no codebook, no gate population.
"""

import numpy as np

D = 65536
TRIALS = 40
S = 4            # original bundle magnitude per dim
T = 1            # ternarize threshold, ceil(m/4) with m = 4

rng = np.random.default_rng(20261008)


def winner(probe, v_t, v_w):
    return int(np.dot(probe, v_t) > np.dot(probe, v_w))


def run(variant, gain, loops):
    hits = 0
    agree = []
    for _ in range(TRIALS):
        v_t = rng.integers(-1, 2, size=D).astype(np.int32)
        v_w = rng.integers(-1, 2, size=D).astype(np.int32)
        role = rng.integers(-1, 2, size=D).astype(np.int32)
        v_t[v_t == 0] = 1          # dense sign rows, like sign(atom(...))
        v_w[v_w == 0] = 1
        role[role == 0] = 1
        disagree = v_t != v_w
        acc = S * (role * v_w)     # core whose probe answers V_wrong
        if variant == "a":
            d = role * (v_t * v_w) * disagree
        else:
            d = role * (v_t - v_w) * disagree
        acc = acc + loops * gain * d
        core = np.where(np.abs(acc) >= T, np.sign(acc), 0)
        probe = role * core
        hits += winner(probe, v_t, v_w)
        agree.append(float(np.mean(probe * v_t == 1)))
    return hits / TRIALS, float(np.mean(agree))


print(f"D={D} trials={TRIALS} S={S} t={T}   (target-wins rate / mean dim agreement)")
print(f"{'gain':>5} {'loops':>5} | {'(a) product':>22} | {'(b) difference':>22}")
for gain in (1.0, 0.5, 0.1):
    for loops in (1, 5, 20):
        ha, aa = run("a", gain, loops)
        hb, ab = run("b", gain, loops)
        print(f"{gain:>5} {loops:>5} | {ha:>10.2f} / {aa:>10.2f}   | "
              f"{hb:>10.2f} / {ab:>10.2f}")
