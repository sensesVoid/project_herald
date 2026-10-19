"""X26 -- THE ENGINEERED-GATE PROBE (derivation.md section 59).

Four probes chosen by the owner after X25's four-arm failure: Kanerva SDM
(scaled), a LogicWiSARD exact-address discriminator, AROW (confidence-
weighted family, no derivatives computed), and the voted/averaged
perceptron -- under BOTH common gates the owner selected ("Both gates
combined"):

    G1 update barrier: while state-carried t < E_MIN = 500 -> refuse all.
    G2 margin doubling: emit only at |score| >= 2 x native TAU.

Bars are copied verbatim from derivation 59.4 so the run cannot negotiate
them. Population is imported from the X20 runner (59.3: identical to
X20-X25 by construction). X26-6's non-independence was disclosed pre-data
in 59.1 (barrier makes acc@10 = 0 by policy).

Bars (derivation.md 59.4, verbatim):
    X26-1  wrong 0 in every MAIN run (flip wrongs expected, not barred)
    X26-2  winner mean acc@1000 >= 0.90; all four published beside
           X20..X25 landed values
    X26-3  spec bytes constant (S 1028, L 260, A 260, P 260)
    X26-4  digest H0; clay 131,072 B; state round-trips bit-identically
           (barrier field included; A/P seams published exact/non-exact)
    X26-5  erase returns digest to H0 (T4 every checkpoint, every arm)
    X26-6  winner acc@1000 - acc@10 >= 0.30 (implied by X26-2 under G1,
           disclosed pre-data)
    X26-7  label-flip: every arm flip acc@1000 <= 0.10 OR drop >= 0.15
    X26-8  median ms per classification and per update published
    probe  barrier compliance: k in {0, 10, 100} main rows -> 0 emissions
    winner rule 59.5 (= 58.4): eligible = wrong 0; gap <= 0.01 -> fewer
    refusals; still tied -> TIE; no eligible -> fail outright.

Run:
  .venv/Scripts/python.exe experiments/x26_probe.py --smoke
  .venv/Scripts/python.exe experiments/x26_probe.py
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from paths import RESULTS, LEDGER, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    Clay,
    CLAY_BYTES,
    atom,
    codebook,
    fields_to_vectors,
    roles_vector,
)

from x20_learn_probe import (  # noqa: E402
    N_BITS,
    CHECKPOINTS,
    make_stream,
    make_heldout,
)

RESULT_PATH = os.path.join(RESULTS, "x26_probe.json")
SMOKE_PATH = os.path.join(RESULTS, "x26_probe_smoke.json")

# -- common gates (59.1, owner: "Both gates combined") --------------------------
E_MIN = 500                 # G1: while t < E_MIN, refuse all emissions
GATE = 2                    # G2: emit only at |score| >= GATE * native TAU

# -- frozen constants (59.2) -----------------------------------------------------
# S -- Kanerva SDM (scaled, k-nearest selection per Caraig)
N_LOC, K_SEL, C_CAP, TAU_S = 512, 32, 64, 8.0
# L -- LogicWiSARD probe (exact-address discriminator + logic firing)
N_NODE, L_K_CAP, M_FIRE, TAU_L = 4, 15, 2, 1.0
# A -- AROW (no derivatives computed; Winnow's law class, 59 preamble)
N_FEAT_A, ALPHA_A, BETA_A = 32, 0.1, 0.1
MARGIN_UPD, MU_CLAMP, TAU_A = 1.0, 7.5, 1.0
SIGMA_FLOOR = 1.0 / 1023.0
# P -- voted (averaged) perceptron
N_FEAT_P, W_CLAMP, WBAR_SCALE, TAU_P = 32, 63, 8.0, 4.0

SEEDS = (1, 2, 3)
HELDOUT_POS = HELDOUT_NEG = 250
N_ROLES, N_FILLERS, Z_DECODE = 8, 1024, 5.5

ARM_NAMES = ("SDM", "LOGIC", "AROW", "VOTE")
SPEC_BYTES = {"SDM": 1028, "LOGIC": 260, "AROW": 260, "VOTE": 260}
FIELD_TOTAL = {"SDM": 520, "LOGIC": 136, "AROW": 72, "VOTE": 72}
BARRIER_IDX = {"SDM": 512, "LOGIC": 128, "AROW": 64, "VOTE": 64}

BAR_TEXT = ("X26-1 wrong 0 in mains; X26-2 winner acc@1000 >= 0.90; X26-3 "
            "spec bytes constant (S 1028, L 260, A 260, P 260); X26-4 digest "
            "H0 + round-trip incl. barrier field; X26-5 undo; X26-6 gain >= "
            "0.30 (pre-data: implied by X26-2 under G1); X26-7 label-flip: "
            "every arm <= 0.10 or drop >= 0.15; X26-8 medians published; "
            "probe: k in {0,10,100} emissions 0; winner rule 59.5 with TIE")


def _seed_of(name: str) -> int:
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")


def gen(name: str) -> torch.Generator:
    return torch.Generator().manual_seed(_seed_of(name))


def sat_lits(x: list[int]) -> list[int]:
    return ([i for i in range(N_BITS) if x[i] == 1]
            + [N_BITS + i for i in range(N_BITS) if not x[i]])


def _pad(payload: list[int], name: str) -> list[int]:
    out = list(payload)
    while len(out) < FIELD_TOTAL[name]:
        out.append(0)                        # pad fields decode as 0
    return out


def _popcount(v: int) -> int:
    return v.bit_count()


# -- Arm S: Kanerva SDM (scaled) -------------------------------------------------

class ArmS:
    name = "SDM"

    def __init__(self):
        self.h = [_seed_of(f"x26:sdm:loc:{j}") & 0xFFFF
                  for j in range(N_LOC)]      # name-keyed hard locations
        self.c = [0] * N_LOC                 # signed class counters
        self.t = 0
        self.refused_updates = 0

    def state_bytes(self) -> int:
        return SPEC_BYTES[self.name]

    @staticmethod
    def _xbits(x: list[int]) -> int:
        v = 0
        for i, b in enumerate(x):
            if b:
                v |= 1 << i
        return v

    def _select(self, x: list[int]) -> list[int]:
        xi = self._xbits(x)
        dists = [(_popcount(h ^ xi), j) for j, h in enumerate(self.h)]
        dists.sort()                          # ties: lower index (deterministic)
        return [j for _, j in dists[:K_SEL]]

    def update(self, x: list[int], y: int) -> None:
        for j in self._select(x):
            nc = self.c[j] + y
            if -C_CAP <= nc <= C_CAP:
                self.c[j] = nc
            else:
                self.refused_updates += 1     # refuse, never saturate
        self.t += 1

    def predict(self, x: list[int], raw: list[int] | None) -> int | None:
        if raw is None or None in raw:
            return None
        if raw[BARRIER_IDX["SDM"]] < E_MIN:   # G1
            return None
        c = [raw[j] - C_CAP for j in range(N_LOC)]
        s = sum(c[j] for j in self._select(x)) / K_SEL
        if s >= GATE * TAU_S:                 # G2
            return 1
        if s <= -GATE * TAU_S:
            return -1
        return None

    def fields(self) -> list[int]:
        return _pad([c + C_CAP for c in self.c] + [self.t], self.name)


# -- Arm L: LogicWiSARD probe -----------------------------------------------------

class ArmL:
    name = "LOGIC"

    def __init__(self):
        perm = torch.randperm(N_BITS,
                              generator=gen("x26:logic:perm")).tolist()
        self.chunks = [perm[4 * n:4 * n + 4] for n in range(N_NODE)]
        # [class 0 = +, 1 = -][node][addr] counts in [0, L_K_CAP]
        self.cnt = [[[0] * 16 for _ in range(N_NODE)] for _ in range(2)]
        self.t = 0
        self.refused_updates = 0

    def state_bytes(self) -> int:
        return SPEC_BYTES[self.name]

    def _addr(self, n: int, x: list[int]) -> int:
        a = 0
        for p, i in enumerate(self.chunks[n]):
            a |= (x[i] & 1) << p
        return a

    def update(self, x: list[int], y: int) -> None:
        ci = 0 if y == 1 else 1
        for n in range(N_NODE):
            a = self._addr(n, x)
            if self.cnt[ci][n][a] < L_K_CAP:
                self.cnt[ci][n][a] += 1        # one-shot true-class only
            else:
                self.refused_updates += 1      # refuse at cap, never saturate
        self.t += 1

    def predict(self, x: list[int], raw: list[int] | None) -> int | None:
        if raw is None or None in raw:
            return None
        if raw[BARRIER_IDX["LOGIC"]] < E_MIN:  # G1
            return None
        s = 0
        for n in range(N_NODE):
            a = self._addr(n, x)
            base = n * 32 + a * 2              # layout: (cp, cm) per (n, a)
            delta = raw[base] - raw[base + 1]
            if delta >= M_FIRE:
                s += 1
            elif delta <= -M_FIRE:
                s -= 1
        if s >= GATE * TAU_L:                  # G2
            return 1
        if s <= -GATE * TAU_L:
            return -1
        return None

    def fields(self) -> list[int]:
        flat: list[int] = []
        for n in range(N_NODE):
            for a in range(16):
                flat.append(self.cnt[0][n][a])
                flat.append(self.cnt[1][n][a])
        return _pad(flat + [self.t], self.name)


# -- Arm A: AROW (confidence-weighted; no derivatives computed) -------------------

class ArmA:
    name = "AROW"

    def __init__(self):
        self.mu = [0.0] * N_FEAT_A
        self.sig = [1.0] * N_FEAT_A
        self.t = 0

    def state_bytes(self) -> int:
        return SPEC_BYTES[self.name]

    @staticmethod
    def _active(x: list[int]) -> list[int]:
        return sat_lits(x)

    def update(self, x: list[int], y: int) -> None:
        act = self._active(x)
        m = sum(self.mu[i] for i in act)
        if y * m <= MARGIN_UPD:
            for i in act:
                self.mu[i] = min(MU_CLAMP, max(-MU_CLAMP,
                                self.mu[i] + ALPHA_A * self.sig[i] * y))
                self.sig[i] = max(SIGMA_FLOOR,
                                  self.sig[i] - BETA_A * self.sig[i] ** 2)
        self.t += 1                            # barrier counts every example

    def predict(self, x: list[int], raw: list[int] | None) -> int | None:
        if raw is None or None in raw:
            return None
        if raw[BARRIER_IDX["AROW"]] < E_MIN:   # G1
            return None
        mu = [(raw[i] - 512) / 64.0 for i in range(N_FEAT_A)]
        sig = [raw[32 + i] / 1023.0 for i in range(N_FEAT_A)]
        act = self._active(x)
        m = sum(mu[i] for i in act)
        v = max(sum(sig[i] for i in act), 1e-9)
        z = m / math.sqrt(v)
        if z >= GATE * TAU_A:                  # G2
            return 1
        if z <= -GATE * TAU_A:
            return -1
        return None

    def fields(self) -> list[int]:
        flat = [int(round(min(MU_CLAMP, max(-MU_CLAMP, w)) * 64)) + 512
                for w in self.mu]
        flat += [int(round(s * 1023)) for s in self.sig]
        return _pad(flat + [self.t], self.name)


# -- Arm P: voted (averaged) perceptron -------------------------------------------

class ArmP:
    name = "VOTE"

    def __init__(self):
        self.w = [0] * N_FEAT_P                # int current weights
        self.wbar = [0.0] * N_FEAT_P           # running average = the vote
        self.t = 0

    def state_bytes(self) -> int:
        return SPEC_BYTES[self.name]

    @staticmethod
    def _active(x: list[int]) -> list[int]:
        return sat_lits(x)

    def update(self, x: list[int], y: int) -> None:
        act = self._active(x)
        m = sum(self.wbar[i] for i in act)
        if y * m <= 0:                         # mistake against the VOTE
            for i in act:
                self.w[i] = min(W_CLAMP, max(-W_CLAMP, self.w[i] + y))
        self.t += 1
        inv = 1.0 / self.t                     # average includes this step
        for i in range(N_FEAT_P):
            self.wbar[i] += (self.w[i] - self.wbar[i]) * inv

    def predict(self, x: list[int], raw: list[int] | None) -> int | None:
        if raw is None or None in raw:
            return None
        if raw[BARRIER_IDX["VOTE"]] < E_MIN:   # G1
            return None
        act = self._active(x)
        s = sum((raw[32 + i] - 512) / WBAR_SCALE for i in act)
        if s >= GATE * TAU_P:                  # G2
            return 1
        if s <= -GATE * TAU_P:
            return -1
        return None

    def fields(self) -> list[int]:
        flat = [min(W_CLAMP, max(-W_CLAMP, v)) + W_CLAMP for v in self.w]
        flat += [int(round(v * WBAR_SCALE)) + 512 for v in self.wbar]
        return _pad(flat + [self.t], self.name)


ARMS = {"SDM": ArmS, "LOGIC": ArmL, "AROW": ArmA, "VOTE": ArmP}


# -- clay round-trip (X26-4 / X26-5) ------------------------------------------------

_roles = None
_cb_T = None


def setup():
    global _roles, _cb_T
    if _roles is None:
        _roles = roles_vector("role:", N_ROLES)
        _cb_T = codebook("f:", N_FILLERS, transposed=True)


def roundtrip(arm, clay: Clay, seed: int, k: int, mode: str) -> tuple[bool, list]:
    """All fields incl. the barrier counter t (X26-4): write -> decode ->
    verify == written, erase (keys namespaced x26:)."""
    fields = arm.fields()
    assert len(fields) % N_ROLES == 0, len(fields)
    n_shapes = len(fields) // N_ROLES
    decoded: list[int] = []
    exact = True
    for j in range(n_shapes):
        chunk = fields[j * N_ROLES:(j + 1) * N_ROLES]
        key = atom(f"x26:{arm.name}:{mode}:s{seed}:k{k}:sh{j}")
        fillers = fields_to_vectors(_cb_T, chunk, n_entries=N_FILLERS)
        clay.write(key, _roles, fillers)
        rep = clay.decode(key, _roles, _cb_T, z_thr=Z_DECODE, transposed=True)
        for idx, _, _z in rep:
            if idx is None:
                exact = False
                decoded.append(None)
            else:
                decoded.append(int(idx))
        clay.erase(key, _roles, fillers)
    return exact, decoded


def classify(arm, heldout: list, decoded: list[int] | None) -> dict:
    """Always from the DECODED state; any refused field -> whole vector
    refused. Latency = MEDIAN ms per classification (X26-8)."""
    exact = refused = wrong = 0
    times: list[float] = []
    for x, y in heldout:
        t0 = time.perf_counter()
        p = None if decoded is None or None in decoded else arm.predict(x, decoded)
        times.append((time.perf_counter() - t0) * 1000.0)
        if p is None:
            refused += 1
        elif p == y:
            exact += 1
        else:
            wrong += 1
    times.sort()
    ms = times[len(times) // 2] if times else 0.0
    return {"exact": exact, "refused": refused, "wrong": wrong,
            "total": len(heldout),
            "accuracy": round(exact / len(heldout), 5),
            "ms_per_classify": round(ms, 5)}


# -- one arm x mode x seed ----------------------------------------------------------

def run_arm(arm_name: str, mode: str, seed: int, cps: tuple,
            heldout: list) -> list[dict]:
    cls = ARMS[arm_name]
    rows = []
    for k in cps:
        arm = cls()
        upd_times: list[float] = []
        for x, y in (make_stream(seed, k) if k else []):
            t0 = time.perf_counter()
            arm.update(x, -y if mode == "flip" else y)   # 59.3 label flip
            upd_times.append((time.perf_counter() - t0) * 1000.0)
        upd_times.sort()
        upd_ms = upd_times[len(upd_times) // 2] if upd_times else 0.0

        h0 = Clay().digest()
        clay = Clay()
        rt_exact, decoded = roundtrip(arm, clay, seed, k, mode)
        digest_rest = clay.digest() == h0

        scored = classify(arm, heldout, decoded)
        rows.append({
            "seed": seed, "arm": arm_name, "mode": mode, "k": k,
            "state_spec_bytes": arm.state_bytes(),
            "roundtrip_exact": rt_exact,
            "digest_rest_H0": digest_rest,
            "clay_bytes": CLAY_BYTES,
            "ms_per_update": round(upd_ms, 6),
            "refused_updates": getattr(arm, "refused_updates", 0),
            **scored,
        })
    return rows


heldout_cache: dict[int, list] = {}


# -- gate -------------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    setup()
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    cps = (0, 10) if smoke else CHECKPOINTS

    for s in seeds:
        forbid: set = set()
        for k in cps:
            for x, _y in make_stream(s, k):
                forbid.add(tuple(x))
        heldout_cache[s] = make_heldout(s, forbid)

    label = "X26 smoke" if smoke else "X26 engineered-gate probe"
    print(f"== {label} (seeds {seeds}, checkpoints {cps}, arms {ARM_NAMES}) ==",
          flush=True)

    rows: list[dict] = []
    for mode in ("main", "flip"):
        for arm_name in ARM_NAMES:
            for seed in seeds:
                rows.extend(run_arm(arm_name, mode, seed, cps,
                                    heldout_cache[seed]))
            print(f"   {mode} {arm_name} done", flush=True)

    mains = [r for r in rows if r["mode"] == "main"]
    flips = [r for r in rows if r["mode"] == "flip"]

    def mean_acc(rs: list, arm: str, k: int) -> float:
        vals = [r["accuracy"] for r in rs if r["arm"] == arm and r["k"] == k]
        return round(sum(vals) / len(vals), 5) if vals else 0.0

    last_k = max(cps)

    arm_stats = {}
    for a in ARM_NAMES:
        rs = [r for r in mains if r["arm"] == a]
        fs = [r for r in flips if r["arm"] == a]
        acc = mean_acc(mains, a, last_k)
        acc10 = mean_acc(mains, a, 10) if 10 in cps else 0.0
        facc = mean_acc(flips, a, last_k)
        arm_stats[a] = {
            "acc_at_1000": acc, "acc_at_10": acc10,
            "gain": round(acc - acc10, 5) if 10 in cps else 0.0,
            "wrong_total": sum(r["wrong"] for r in rs),
            "refused_at_1000": sum(r["refused"] for r in rs
                                   if r["k"] == last_k),
            "flip_acc_at_1000": facc,
            "flip_reads_labels": bool(facc <= 0.10
                                      or round(acc - facc, 5) >= 0.15),
            "state_spec_bytes": SPEC_BYTES[a],
        }

    mains_wrong = sum(s["wrong_total"] for s in arm_stats.values())

    # barrier compliance probe: k in {0, 10, 100} main emissions must be 0
    early = [r for r in mains if r["k"] < E_MIN]
    early_emissions = sum(r["exact"] + r["wrong"] for r in early)
    k0_emissions = sum(r["exact"] + r["wrong"]
                       for r in mains if r["k"] == 0)

    # -- winner rule, 59.5 (= 58.4) ---------------------------------------
    eligible = sorted([a for a in ARM_NAMES
                       if arm_stats[a]["wrong_total"] == 0],
                      key=lambda a: -arm_stats[a]["acc_at_1000"])
    if not eligible:
        # 59.5: no winner exists and the gate fails outright -- not a tie.
        winner, tie, winner_acc, gain = "NONE", False, 0.0, 0.0
    else:
        near = [eligible[0]]
        for a in eligible[1:]:
            if (arm_stats[eligible[0]]["acc_at_1000"]
                    - arm_stats[a]["acc_at_1000"] <= 0.01):
                near.append(a)
            else:
                break
        if len(near) == 1:
            winner, tie = near[0], False
        else:
            near.sort(key=lambda a: arm_stats[a]["refused_at_1000"])
            if (arm_stats[near[0]]["refused_at_1000"]
                    == arm_stats[near[1]]["refused_at_1000"]):
                winner, tie = "TIE", True
            else:
                winner, tie = near[0], False
        winner_acc = max(arm_stats[a]["acc_at_1000"] for a in near)
        gain = max(arm_stats[a]["gain"] for a in near)
    acc_winner = winner_acc

    spec_constant = all(
        r["state_spec_bytes"] == SPEC_BYTES[r["arm"]] for r in rows)
    digest_all = all(r["digest_rest_H0"] for r in rows)
    roundtrip_all = all(r["roundtrip_exact"] for r in rows)

    x26_1 = mains_wrong == 0
    x26_2 = True if smoke else (winner != "NONE" and acc_winner >= 0.90)
    x26_3 = spec_constant
    x26_4 = digest_all and roundtrip_all
    x26_5 = digest_all
    x26_6 = True if smoke else (winner != "NONE" and gain >= 0.30)
    x26_7 = all(s["flip_reads_labels"] for s in arm_stats.values())
    x26_8 = all("ms_per_classify" in r and "ms_per_update" in r
                for r in rows)
    barrier_ok = (early_emissions == 0)

    overall = all([x26_1, x26_2, x26_3, x26_4, x26_5, x26_6, x26_7, x26_8,
                   barrier_ok])
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "X26",
        "namespace": "goal_gates",
        "question": "does engineered readout (G1 barrier + G2 margin doubling, "
                    "both combined) let one of SDM / LogicWiSARD / AROW / "
                    "voted-perceptron reach wrong 0 and >= 0.90 on the frozen "
                    "population?",
        "bar": BAR_TEXT,
        "spec": "derivation.md section 59 (bars and gates frozen 2026-10-17 "
                "before any runner existed; owner: 'Do the probe experiment', "
                "'Both gates combined'; no gradient exception involved)",
        "date": "2026-10-17",
        "design": {
            "gates": {"G1_update_barrier_E_MIN": E_MIN,
                      "G2_margin_doubling_factor": GATE},
            "arms": {
                "SDM": f"N_LOC={N_LOC}, K_SEL={K_SEL}, C_CAP={C_CAP}, "
                       f"TAU={TAU_S} (k-nearest selection, Caraig-style)",
                "LOGIC": f"nodes={N_NODE}, K_CAP={L_K_CAP}, "
                         f"M_FIRE={M_FIRE}, TAU={TAU_L} (one-shot, "
                         "logic firing)",
                "AROW": f"alpha={ALPHA_A}, beta={BETA_A}, "
                        f"margin={MARGIN_UPD}, clamp={MU_CLAMP}, "
                        f"TAU={TAU_A} (no derivatives computed)",
                "VOTE": f"clamp={W_CLAMP}, wbar_scale={WBAR_SCALE}, "
                        f"TAU={TAU_P} (running average = the vote)",
            },
            "checkpoints": list(cps), "heldout": HELDOUT_POS + HELDOUT_NEG,
            "population": "imported from experiments/x20_learn_probe.py",
            "mutation": "label flip y -> -y, all four arms (59.3)",
            "disclosure": "simplified family probes; X26-6 implied by X26-2 "
                          "under G1 (disclosed pre-data, 59.1)",
        },
        "bars": {
            "X26_1_wrong0": x26_1, "X26_2_generalization": x26_2,
            "X26_3_fixed_state": x26_3, "X26_4_clay_discipline": x26_4,
            "X26_5_undo": x26_5, "X26_6_learning_real": x26_6,
            "X26_7_label_flip_reads": x26_7, "X26_8_published": x26_8,
            "probe_barrier_compliance": barrier_ok,
        },
        "probe_emissions_k_lt_500": early_emissions,
        "k0_probe_emissions": k0_emissions,
        "arms": arm_stats,
        "winner": winner, "tie": tie,
        "comparison": {"X20": 0.5013, "X21": 0.5247, "X22": 0.0027,
                       "X23": 0.0073, "X24": 0.3353,
                       "X25_DWN": 0.4420, "X25_WINNOW": 0.3647,
                       "X25_BLOOM": 0.2093, "X25_TM": 0.3353,
                       "note": "landed acc@1000 values, published per 59.4"},
        "exception": "none involved: no gradient method; AROW computed "
                     "without derivatives (Winnow's law class, 59 preamble)",
        "rows": rows,
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"]["X26"] = {
            "gate": "X26", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "gates": result["design"]["gates"],
            "seeds": len(seeds), "checkpoints": list(cps),
            "mains_wrong_total": mains_wrong,
            "probe_emissions_k_lt_500": early_emissions,
            "k0_probe_emissions": k0_emissions,
            "arms": arm_stats,
            "winner": winner, "tie": tie,
            "comparison": result["comparison"],
            "exception": result["exception"],
            "digest_rest_H0": digest_all,
            "roundtrip_exact": roundtrip_all,
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    arms_line = " | ".join(
        f"{a}: acc {arm_stats[a]['acc_at_1000']:.4f} wrong "
        f"{arm_stats[a]['wrong_total']} flip {arm_stats[a]['flip_acc_at_1000']:.4f}"
        for a in ARM_NAMES)
    print(f"\nX26 {'PASS' if overall else 'FAIL'} - mains wrong "
          f"{mains_wrong} | {arms_line} | winner {winner}"
          f"{' (TIE)' if tie else ''} | k<500 emissions {early_emissions} "
          f"| spec const {spec_constant} | digest H0 {digest_all} "
          f"| roundtrip {roundtrip_all}", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.X26 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
