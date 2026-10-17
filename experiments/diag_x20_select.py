"""X20 selection diagnostic -- which of the THREE learners suits us, by numbers.

CALIBRATION, non-binding (no ledger entry, no bar closes): the owner's order
2026-10-17 -- "test first which of the 3 suits well with numbers; test the
0-byte all-system probe after." The arm named here carries into the X20
0-byte-system gate (derivation.md section 53, bars frozen 2026-10-17 before
the gate runner existed). Nothing in this file ticks a box (handoff rule 7).

Three arms on ONE frozen task (the X20 population, derivation 53.2):
    A  Tsetlin-style literal counters   -- gradient-free, feedback, clause
    B  encoder-sign training            -- gradient-free, sign flips, vote
    C  gradient-family stand-in         -- logistic probe trained by gradient
                                           descent; stands for DWN's family
                                           (Extended Finite Difference is the
                                           real thing; C is its simplest
                                           faithful representative). C exists
                                           ONLY so the numbers can say what a
                                           gradient would buy -- admitting it
                                           into a gate needs an owner ruling
                                           (goal.md no-gradient law).

Frozen task: conjunction of 3 literals over 16 bits (2 ON, 1 OFF), per-seed
rule drawn by sha256 rank; streams k in {10, 100, 1000} alternating
positive/negative; held-out 500 (250/250) never in any stream.

Winner rule (stated BEFORE running, non-binding but pre-committed):
    eligibility  wrong == 0 on every checkpoint, every seed -- an arm with a
                 confident wrong cannot win (exact-or-refuse law);
    then          highest mean held-out accuracy at k=1000 over seeds;
    tie-break    fewer state bytes, then fewer refusals; still tied -> TIE.

Run:
  .venv/Scripts/python.exe experiments/diag_x20_select.py --smoke
  .venv/Scripts/python.exe experiments/diag_x20_select.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

import torch  # noqa: E402

from paths import RESULTS, ensure_dirs  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "x20_select_diag.json")
SMOKE_PATH = os.path.join(RESULTS, "x20_select_diag_smoke.json")

# -- frozen task (derivation 53.2) -------------------------------------------

N_BITS = 16
K_LADDER = (10, 100, 1000)
HELDOUT_POS = 250
HELDOUT_NEG = 250
SEEDS = (1, 2, 3)

# -- operational constants (fixed before any data) ---------------------------

C_MAX = 16            # A: counter bound (refused beyond, not clamped)
T_INC = 1             # A: include threshold (counter > T_INC)
T_CONF = 12           # A: confident-negative threshold on the violated lit
MARGIN_B = 2          # B: |score| >= MARGIN_B to emit
MARGIN_C = 1.0        # C: |logit| >= MARGIN_C to emit
C_LR = 0.5            # C: gradient-descent learning rate
C_EPOCHS = 200        # C: passes over the stream


def _seed_of(name: str) -> int:
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")


def gen(name: str) -> torch.Generator:
    return torch.Generator().manual_seed(_seed_of(name))


def hidden_rule(seed: int) -> tuple[list[int], list[int]]:
    g = gen(f"x20:rule:{seed}")
    perm = torch.randperm(N_BITS, generator=g).tolist()
    return [perm[0], perm[1]], [perm[2]]


def satisfied(x: list[int], on: list[int], off: list[int]) -> bool:
    return all(x[i] == 1 for i in on) and all(x[i] == 0 for i in off)


def draw(seed: int, tag: str, n: int, want_sat: bool, forbid: set) -> list[list[int]]:
    on, off = hidden_rule(seed)
    g = gen(f"x20:{tag}:{seed}")
    out: list[list[int]] = []
    seen = set(forbid)
    while len(out) < n:
        x = torch.randint(0, 2, (N_BITS,), generator=g).tolist()
        if satisfied(x, on, off) != want_sat:
            continue
        key = tuple(x)
        if key in seen:
            continue
        seen.add(key)
        out.append(x)
    return out


def make_stream(seed: int, k: int) -> list[tuple[list[int], int]]:
    pos = draw(seed, f"stream:{k}:pos", (k + 1) // 2, True, set())
    neg = draw(seed, f"stream:{k}:neg", k // 2, False,
               {tuple(v) for v in pos})
    return [(pos[j // 2] if j % 2 == 0 else neg[j // 2],
             1 if j % 2 == 0 else -1) for j in range(k)]


def make_heldout(seed: int, forbid: set) -> list[tuple[list[int], int]]:
    pos = draw(seed, "held:pos", HELDOUT_POS, True, forbid)
    neg = draw(seed, "held:neg", HELDOUT_NEG, False,
               forbid | {tuple(v) for v in pos})
    return [(x, 1) for x in pos] + [(x, -1) for x in neg]


# -- arm A: Tsetlin-style literal counters (clause) --------------------------

class ArmA:
    name = "A_tsetlin_counters"

    def __init__(self):
        self.c = [0] * (2 * N_BITS)   # [0..15] ON-lits, [16..31] OFF-lits

    @property
    def state_bytes(self) -> int:
        return 2 * N_BITS             # int8 per counter, constant in k

    def _sat(self, x: list[int]) -> set[int]:
        return ({i for i in range(N_BITS) if x[i] == 1}
                | {N_BITS + i for i in range(N_BITS) if x[i] == 0})

    def predict(self, x: list[int]) -> int | None:
        inc = [i for i in range(2 * N_BITS) if self.c[i] > T_INC]
        if not inc:
            return None                           # nothing learned
        sat = self._sat(x)
        violated = [i for i in inc if i not in sat]
        if not violated:
            return 1                              # clause fires
        # confident -1 only if a HIGH-counter literal was violated;
        # otherwise the "miss" is low-evidence noise -> refuse, not wrong
        if max(self.c[i] for i in violated) >= T_CONF:
            return -1
        return None

    def update(self, x: list[int], y: int) -> None:
        sat = self._sat(x)
        inc = {i for i in range(2 * N_BITS) if self.c[i] > T_INC}
        if y == 1:
            for i in sat:
                if self.c[i] < C_MAX:
                    self.c[i] += 1
            for i in inc - sat:
                if self.c[i] > 0:
                    self.c[i] -= 1                 # pull clause over the positive
        else:
            for i in inc & sat:
                if self.c[i] > 0:
                    self.c[i] -= 1                 # push clause off the negative


# -- arm B: encoder-sign training (differential vote) ------------------------

class ArmB:
    name = "B_encoder_signs"

    def __init__(self):
        self.s = [0] * N_BITS            # -1 / 0 / +1

    @property
    def state_bytes(self) -> int:
        return N_BITS                    # int8 per sign, constant in k

    def _score(self, x: list[int]) -> int:
        return sum(si * (1 if x[i] else -1)
                   for i, si in enumerate(self.s) if si != 0)

    def predict(self, x: list[int]) -> int | None:
        score = self._score(x)
        if score >= MARGIN_B:
            return 1
        if score <= -MARGIN_B:
            return -1
        return None

    def update(self, x: list[int], y: int) -> None:
        score = self._score(x)
        if score * y >= MARGIN_B:
            return                          # confident and correct: no change
        for i in range(N_BITS):
            vote = 1 if x[i] else -1
            if self.s[i] == 0:
                self.s[i] = y * vote        # recruit a silent bit
            elif self.s[i] * vote * y < 0:
                self.s[i] = -self.s[i]      # flip a bit that voted wrong


# -- arm C: gradient-family stand-in (logistic + gradient descent) -----------

class ArmC:
    name = "C_gradient_logistic"

    def __init__(self):
        self.w = [0.0] * N_BITS
        self.b = 0.0

    @property
    def state_bytes(self) -> int:
        return 4 * (N_BITS + 1)            # float32 weights + bias, constant

    def _logit(self, x: list[int]) -> float:
        return sum(self.w[i] * (1.0 if x[i] else -1.0)
                   for i in range(N_BITS)) + self.b

    def predict(self, x: list[int]) -> int | None:
        z = self._logit(x)
        if z >= MARGIN_C:
            return 1
        if z <= -MARGIN_C:
            return -1
        return None                         # inside the margin: refuse

    def update(self, x: list[int], y: int) -> None:
        # full-batch gradient step is done by train(); per-example hook unused
        raise NotImplementedError

    def train(self, stream: list[tuple[list[int], int]]) -> None:
        # logistic loss, gradient descent -- THE gradient mechanism, disclosed
        n = len(stream)
        if n == 0:
            return
        xs = [x for x, _ in stream]
        ys = [float(y) for _, y in stream]
        for _ in range(C_EPOCHS):
            gw = [0.0] * N_BITS
            gb = 0.0
            for x, y in zip(xs, ys):
                z = self._logit(x)
                p = 1.0 / (1.0 + pow(2.718281828459045, -max(-30.0, min(30.0, z))))
                g = p - (0.5 * (y + 1.0))    # sigmoid(z) - target
                for i in range(N_BITS):
                    gw[i] += g * (1.0 if x[i] else -1.0)
                gb += g
            for i in range(N_BITS):
                self.w[i] -= C_LR * gw[i] / n
            self.b -= C_LR * gb / n


# -- head-to-head -------------------------------------------------------------

def evaluate(arm, heldout: list) -> dict:
    exact = refused = wrong = 0
    t0 = time.perf_counter()
    for x, y in heldout:
        p = arm.predict(x)
        if p is None:
            refused += 1
        elif p == y:
            exact += 1
        else:
            wrong += 1
    ms = (time.perf_counter() - t0) * 1000.0 / max(len(heldout), 1)
    return {"exact": exact, "refused": refused, "wrong": wrong,
            "total": len(heldout),
            "accuracy": round(exact / len(heldout), 5),
            "ms_per_query": round(ms, 4)}


def run_arm(arm_cls, seed: int, cps: tuple) -> list[dict]:
    rows = []
    for k in cps:
        arm = arm_cls()
        stream = make_stream(seed, k)
        t0 = time.perf_counter()
        if isinstance(arm, ArmC):
            arm.train(stream)
        else:
            for x, y in stream:
                arm.update(x, y)
        train_ms = (time.perf_counter() - t0) * 1000.0
        rows.append({"seed": seed, "arm": arm.name, "k": k,
                     "state_bytes": arm.state_bytes,
                     "train_ms": round(train_ms, 2),
                     **evaluate(arm, heldout_cache[seed])})
    return rows


heldout_cache: dict[int, list] = {}


def run(*, smoke: bool = False) -> int:
    ensure_dirs()
    seeds = (1,) if smoke else SEEDS
    cps = (10,) if smoke else K_LADDER
    forbid: set = set()
    for s in seeds:
        for k in cps:
            for x, _y in make_stream(s, k):
                forbid.add(tuple(x))
    for s in seeds:
        heldout_cache[s] = make_heldout(s, forbid)

    label = "select-diag smoke" if smoke else "X20 SELECTION DIAGNOSTIC"
    print(f"== {label} (seeds {seeds}, k {cps}) ==", flush=True)

    rows: list[dict] = []
    for seed in seeds:
        for arm_cls in (ArmA, ArmB, ArmC):
            rows.extend(run_arm(arm_cls, seed, cps))
        print(f"   seed {seed} done", flush=True)

    last_k = max(cps)

    def mean_acc(arm: str, k: int) -> float:
        v = [r["accuracy"] for r in rows if r["arm"] == arm and r["k"] == k]
        return round(sum(v) / len(v), 5) if v else 0.0

    arms = [ArmA.name, ArmB.name, ArmC.name]
    summary = {a: {
        "acc_at_k": {str(k): mean_acc(a, k) for k in cps},
        "wrong_total": sum(r["wrong"] for r in rows if r["arm"] == a),
        "refused_total": sum(r["refused"] for r in rows if r["arm"] == a),
        "state_bytes": next(r["state_bytes"] for r in rows if r["arm"] == a),
        "ms_per_query_median": sorted(
            r["ms_per_query"] for r in rows
            if r["arm"] == a and r["k"] == last_k)[len(seeds) // 2],
    } for a in arms}

    # winner rule, as stated in the module docstring
    eligible = [a for a in arms if summary[a]["wrong_total"] == 0]
    if not eligible:
        winner, tie = "NONE (every arm has a wrong)", True
    else:
        best = max(summary[a]["acc_at_k"][str(last_k)] for a in eligible)
        top = [a for a in eligible
               if summary[a]["acc_at_k"][str(last_k)] == best]
        if len(top) == 1:
            winner, tie = top[0], False
        else:                                 # tie-break: bytes, then refusals
            top.sort(key=lambda a: (summary[a]["state_bytes"],
                                    summary[a]["refused_total"]))
            tie = (summary[top[0]]["state_bytes"] == summary[top[1]]["state_bytes"]
                   and summary[top[0]]["refused_total"]
                   == summary[top[1]]["refused_total"])
            winner = "TIE" if tie else top[0]

    print("\n-- results (mean held-out accuracy over seeds) --")
    for a in arms:
        s = summary[a]
        print(f"  {a:24s} acc {s['acc_at_k']}  wrong {s['wrong_total']:3d}  "
              f"refused {s['refused_total']:4d}  bytes {s['state_bytes']:3d}  "
              f"ms {s['ms_per_query_median']:.3f}")
    print(f"\n  WINNER: {winner}"
          + ("  (TIE -- recorded as TIE, never forced)" if tie else ""))
    print("  NOTE: calibration only. No ledger, no bar closed. The winner "
          "carries into the X20 0-byte-system gate; admitting arm C (gradients) "
          "into any gate needs an owner ruling (goal.md no-gradient law).")

    result = {"kind": "calibration", "non_binding": True,
              "gate": None, "date": "2026-10-17",
              "owner_order": "test first which of the 3 suits well with "
                             "numbers; test the 0-byte all-system probe after",
              "winner_rule": "wrong 0 to be eligible; then acc@max_k; "
                             "tie-break bytes, refusals; TIE recorded as TIE",
              "task": {"n_bits": N_BITS, "checkpoints": list(cps),
                       "heldout": HELDOUT_POS + HELDOUT_NEG,
                       "rule": "conjunction of 3 literals (2 ON, 1 OFF)"},
              "constants": {"C_MAX": C_MAX, "T_INC": T_INC, "T_CONF": T_CONF,
                            "MARGIN_B": MARGIN_B, "MARGIN_C": MARGIN_C,
                            "C_LR": C_LR, "C_EPOCHS": C_EPOCHS},
              "summary": summary, "winner": winner, "tie": tie,
              "rows": rows,
              "env": {"python": sys.version.split()[0],
                      "torch": torch.__version__}}
    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    print(f"\nwrote {path} (calibration, no ledger entry)")
    return 0


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
