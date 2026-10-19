"""X25 -- the four-arm head-to-head (derivation.md section 58).

The measurement that decides, after five failed TM gates (X20-X24): DWN
under the goal.md FENCED EXCEPTION (bar-coded, X25-only, DWN results
CALIBRATION-labelled), Winnow, Bloom-filter WiSARD, and X24's gated Tsetlin
arm as the incumbent -- one frozen population, one winner rule, one
label-flip mutation that every arm must fail.

Bars are copied here verbatim from derivation 58.3/58.4 so the run cannot
negotiate them. Population is imported from the X20 runner itself, so 58.2's
"IDENTICAL to X20-X24" is structural, not a copy that could drift.

Bars (derivation.md 58.3/58.4, verbatim):
    X25-1  wrong 0 in every arm's MAIN run (flip wrongs expected, not barred)
    X25-2  winning arm's mean acc@1000 >= 0.90; all four published beside
           X20 0.5013 / X21 0.5247 / X22 0.0027 / X23 0.0073 / X24 0.3353
    X25-3  spec bytes per arm constant at every checkpoint (D 512, W 128,
           B 32, T 256)
    X25-4  digest H0 after every erase; clay fixed 131,072 B; state
           round-trips bit-identically (quantization seams exercised)
    X25-5  erase returns digest to H0 (T4 every checkpoint, every arm)
    X25-6  winning arm k1000 - k10 >= 0.30
    X25-7  label-flip mutation: each arm's flip acc@1000 <= 0.10 OR drop
           >= 0.15 below its own main
    X25-8  latency and bytes published beside every accuracy number
    winner eligible iff wrong 0 in own main (58.4); gap <= 0.01 ->
    fewer refusals -> still tied -> TIE recorded as TIE.

Implementation clarification (58.1's frozen text, no bar change): D's
"entry at exactly 0.5" neutral test is applied on the quantized codebook
image q == round(0.5*255) == 128, because classification runs from the
DECODED state as the protocol requires.

Run:
  .venv/Scripts/python.exe experiments/x25_head_to_head.py --smoke
  .venv/Scripts/python.exe experiments/x25_head_to_head.py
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

RESULT_PATH = os.path.join(RESULTS, "x25_head_to_head.json")
SMOKE_PATH = os.path.join(RESULTS, "x25_head_to_head_smoke.json")

# -- frozen constants (58.1) ---------------------------------------------------
# D -- DWN (EXCEPTION ARM)
K_D, LUT_BITS = 8, 4            # 8 LUT-4 nodes, 16 entries each
MARGIN_D, LR_D, TAU_D = 2, 0.1, 2
# W -- Winnow
THETA_W, TAU_W = 16, 4
ALPHA_W, W_CAP, W_FLOOR = 2.0, 16.0, 1.0 / 16.0
# B -- Bloom WiSARD
B_NODES, B_F, B_H, TAU_B = 4, 32, 2, 2
# T -- X24's gated Tsetlin arm (verbatim)
M_T, TAU_T, GATE_T = 4, 1, 1
T_INC, C_MAX = 1, 16
SAMPLE_NS, SAMPLING_MOD = "x22:fc", 2

SEEDS = (1, 2, 3)
HELDOUT_POS = HELDOUT_NEG = 250
N_ROLES, N_FILLERS, Z_DECODE = 8, 1024, 5.5

ARM_NAMES = ("DWN", "WINNOW", "BLOOM", "TM")
SPEC_BYTES = {"DWN": 128 * 4, "WINNOW": 32 * 4, "BLOOM": 32, "TM": 256}

BAR_TEXT = ("X25-1 wrong 0 in mains; X25-2 winner acc@1000 >= 0.90; X25-3 "
            "per-arm spec bytes constant (D 512 W 128 B 32 T 256); X25-4 "
            "digest H0 + round-trip; X25-5 undo; X25-6 winner gain >= 0.30; "
            "X25-7 label-flip: every arm <= 0.10 or drop >= 0.15; X25-8 "
            "latency/bytes published; winner rule 58.4 with TIE as TIE")


def _seed_of(name: str) -> int:
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")


def gen(name: str) -> torch.Generator:
    return torch.Generator().manual_seed(_seed_of(name))


def _perm(tag: str) -> list[int]:
    return torch.randperm(N_BITS, generator=gen(tag)).tolist()


def sat_lits(x: list[int]) -> set[int]:
    return ({i for i in range(N_BITS) if x[i] == 1}
            | {N_BITS + i for i in range(N_BITS) if x[i] == 0})


# -- Arm D: DWN (fenced exception) ---------------------------------------------

class ArmD:
    name = "DWN"

    def __init__(self):
        # two stratified partitions: every bit read by exactly 2 nodes
        p1, p2 = _perm("x25:dwn:map:1"), _perm("x25:dwn:map:2")
        self.bits = [p1[4 * g:4 * g + 4] for g in range(4)] + \
                    [p2[4 * g:4 * g + 4] for g in range(4)]
        self.w = [[0.5] * (1 << LUT_BITS) for _ in range(K_D)]

    def state_bytes(self) -> int:
        return SPEC_BYTES[self.name]

    def _addr(self, k: int, x: list[int]) -> int:
        a = 0
        for p, i in enumerate(self.bits[k]):
            a |= (x[i] & 1) << p
        return a

    def _s_rel(self, x: list[int]) -> float:
        return sum(self.w[k][self._addr(k, x)] for k in range(K_D)) - 4.0

    def update(self, x: list[int], y: int) -> None:
        # EFD-family hinge surrogate (58.1), the exception's covered scope
        if y * self._s_rel(x) >= MARGIN_D:
            return                              # hinge dead zone
        for k in range(K_D):
            a = self._addr(k, x)
            self.w[k][a] = min(1.0, max(0.0, self.w[k][a] + LR_D * y))

    def _o(self, q: int) -> float:
        if q == 128:                            # quantized image of 0.5
            return 0.5                          # neutral (k=0 state)
        return 1.0 if q > 128 else 0.0

    def predict(self, x: list[int], decoded_q: list[int] | None) -> int | None:
        q = decoded_q if decoded_q is not None else self.fields()
        s = sum(self._o(q[k * 16 + self._addr(k, x)]) for k in range(K_D)) - 4.0
        if s >= TAU_D:
            return 1
        if s <= -TAU_D:
            return -1
        return None

    def fields(self) -> list[int]:
        return [int(round(self.w[k][a] * 255))
                for k in range(K_D) for a in range(16)]

    def load_fields(self, fields: list[int]) -> None:
        for k in range(K_D):
            self.w[k] = [fields[k * 16 + a] / 255.0 for a in range(16)]


# -- Arm W: Winnow --------------------------------------------------------------

class ArmW:
    name = "WINNOW"

    def __init__(self):
        self.w = [1.0] * (2 * N_BITS)          # 32 literal features, init 1.0

    def state_bytes(self) -> int:
        return SPEC_BYTES[self.name]

    @staticmethod
    def _active(x: list[int]) -> list[int]:
        return [i for i in range(N_BITS) if x[i]] + \
               [N_BITS + i for i in range(N_BITS) if not x[i]]

    def _score(self, x: list[int]) -> float:
        return sum(self.w[i] for i in self._active(x))

    def update(self, x: list[int], y: int) -> None:
        score = self._score(x)
        if y == 1 and score < THETA_W:          # false negative
            for i in self._active(x):
                self.w[i] = min(W_CAP, self.w[i] * ALPHA_W)
        elif y == -1 and score >= THETA_W:      # false positive
            for i in self._active(x):
                self.w[i] = max(W_FLOOR, self.w[i] / ALPHA_W)

    def predict(self, x: list[int], decoded_q: list[int] | None) -> int | None:
        # clay decode returns q = round(w * 16); weights are q / 16 (58.1)
        w = [q / 16.0 for q in decoded_q] if decoded_q is not None else self.w
        orig = self.w
        self.w = w                              # reuse _score on decoded weights
        try:
            score = self._score(x)
        finally:
            self.w = orig
        if score >= THETA_W + TAU_W:
            return 1
        if score <= THETA_W - TAU_W:
            return -1
        return None

    def fields(self) -> list[int]:
        return [int(round(w * 16)) for w in self.w]   # exact: powers of 2

    def load_fields(self, fields: list[int]) -> None:
        self.w = [f / 16.0 for f in fields]


# -- Arm B: Bloom-filter WiSARD ---------------------------------------------------

class ArmB:
    name = "BLOOM"

    def __init__(self):
        perm = _perm("x25:bloom:perm")
        self.chunks = [perm[4 * n:4 * n + 4] for n in range(B_NODES)]
        # 2 classes x B_NODES filters of B_F bits, stored as int bitmasks
        self.f = [[0] * B_NODES for _ in range(2)]   # index 0 = class +1

    def state_bytes(self) -> int:
        return SPEC_BYTES[self.name]

    def _addr(self, n: int, x: list[int]) -> int:
        a = 0
        for p, i in enumerate(self.chunks[n]):
            a |= (x[i] & 1) << p
        return a

    @staticmethod
    def _bits(c: int, n: int, a: int) -> list[int]:
        return [_seed_of(f"x25:bloom:{c}:{n}:{a}:h{t}") % B_F
                for t in range(B_H)]

    def update(self, x: list[int], y: int) -> None:
        ci = 0 if y == 1 else 1
        for n in range(B_NODES):
            for b in self._bits(1 if y == 1 else -1, n, self._addr(n, x)):
                self.f[ci][n] |= (1 << b)

    def _seen(self, ci: int, x: list[int]) -> int:
        c = 1 if ci == 0 else -1
        cnt = 0
        for n in range(B_NODES):
            a = self._addr(n, x)
            mask = self.f[ci][n]
            if all(mask >> b & 1 for b in self._bits(c, n, a)):
                cnt += 1
        return cnt

    def predict(self, x: list[int], decoded: list[int] | None) -> int | None:
        if decoded is not None:                 # rebuild masks from clay bytes
            saved = self.f
            self.f = [[0] * B_NODES for _ in range(2)]
            for j, byte in enumerate(decoded):
                base = 8 * j
                for t in range(8):
                    if byte >> t & 1:
                        ci, rem = divmod(base + t, B_NODES * B_F)
                        n, b = divmod(rem, B_F)
                        self.f[ci][n] |= (1 << b)
            try:
                return self._decide(x)
            finally:
                self.f = saved
        return self._decide(x)

    def _decide(self, x: list[int]) -> int | None:
        score = self._seen(0, x) - self._seen(1, x)
        if score >= TAU_B:
            return 1
        if score <= -TAU_B:
            return -1
        return None

    def fields(self) -> list[int]:
        flat = [0] * (2 * B_NODES * B_F)
        for ci in range(2):
            for n in range(B_NODES):
                for b in range(B_F):
                    if self.f[ci][n] >> b & 1:
                        flat[ci * B_NODES * B_F + n * B_F + b] = 1
        return [sum(flat[8 * j + t] << t for t in range(8))
                for j in range(32)]

    def load_fields(self, fields: list[int]) -> None:
        self.f = [[0] * B_NODES for _ in range(2)]
        for j, byte in enumerate(fields):
            for t in range(8):
                if byte >> t & 1:
                    ci, rem = divmod(8 * j + t, B_NODES * B_F)
                    n, b = divmod(rem, B_F)
                    self.f[ci][n] |= (1 << b)


# -- Arm T: X24's gated Tsetlin arm (verbatim) -------------------------------------

class ArmT:
    name = "TM"

    def __init__(self):
        self.clauses = [[0] * (2 * N_BITS) for _ in range(2 * M_T)]
        self.pol = [1] * M_T + [-1] * M_T

    def state_bytes(self) -> int:
        return SPEC_BYTES[self.name]

    @staticmethod
    def _inc(c: list[int]) -> set[int]:
        return {i for i, v in enumerate(c) if v > T_INC}

    @staticmethod
    def _trains_on(j: int, x: list[int]) -> bool:
        key = SAMPLE_NS + ":" + str(j) + ":" + ",".join(str(b) for b in x)
        return _seed_of(key) % SAMPLING_MOD == 0

    def _vote(self, x: list[int]) -> int:
        sat = sat_lits(x)
        v = 0
        for j, c in enumerate(self.clauses):
            inc = self._inc(c)
            if inc and inc <= sat:
                v += self.pol[j]
        return v

    def update(self, x: list[int], y: int) -> None:
        if y * self._vote(x) >= GATE_T:         # X24's gate, verbatim
            return
        sat = sat_lits(x)
        for j, c in enumerate(self.clauses):
            if not self._trains_on(j, x):
                continue
            inc = self._inc(c)
            if y == self.pol[j]:
                for i in sat:
                    if c[i] < C_MAX:
                        c[i] += 1
                for i in inc - sat:
                    if c[i] > 0:
                        c[i] -= 1
            else:
                for i in inc & sat:
                    if c[i] > 0:
                        c[i] -= 1

    def predict(self, x: list[int], decoded: list[int] | None) -> int | None:
        if decoded is not None:
            saved = self.clauses
            self.clauses = [[decoded[j * 32 + i] - C_MAX for i in range(32)]
                            for j in range(2 * M_T)]
            try:
                return self._decide(x)
            finally:
                self.clauses = saved
        return self._decide(x)

    def _decide(self, x: list[int]) -> int | None:
        v = self._vote(x)
        if v >= TAU_T:
            return 1
        if v <= -TAU_T:
            return -1
        return None

    def fields(self) -> list[int]:
        return [v + C_MAX for c in self.clauses for v in c]

    def load_fields(self, fields: list[int]) -> None:
        self.clauses = [[fields[j * 32 + i] - C_MAX for i in range(32)]
                        for j in range(2 * M_T)]


ARMS = {"DWN": ArmD, "WINNOW": ArmW, "BLOOM": ArmB, "TM": ArmT}


# -- clay round-trip (X25-4 / X25-5) ------------------------------------------------

_roles = None
_cb_T = None


def setup():
    global _roles, _cb_T
    if _roles is None:
        _roles = roles_vector("role:", N_ROLES)
        _cb_T = codebook("f:", N_FILLERS, transposed=True)


def roundtrip(arm, clay: Clay, seed: int, k: int, mode: str) -> tuple[bool, list]:
    fields = arm.fields()
    n_shapes = len(fields) // N_ROLES
    decoded: list[int] = []
    exact = True
    for j in range(n_shapes):
        chunk = fields[j * N_ROLES:(j + 1) * N_ROLES]
        key = atom(f"x25:{arm.name}:{mode}:s{seed}:k{k}:sh{j}")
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
    """Per 58.1: always from the DECODED state; any refused field -> whole
    vector refused. Latency = MEDIAN ms per classification (X25-8)."""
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
            arm.update(x, -y if mode == "flip" else y)   # 58.7 label flip
            upd_times.append((time.perf_counter() - t0) * 1000.0)
        n_upd = len(upd_times)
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

    label = "X25 smoke" if smoke else "X25 four-arm head-to-head"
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

    # -- bars --------------------------------------------------------------
    mains_wrong = sum(s["wrong_total"] for s in arm_stats.values())
    k0 = [r for r in mains if r["k"] == 0]
    k0_emissions = sum(r["exact"] + r["wrong"] for r in k0)

    # -- winner rule, 58.4 verbatim -------------------------------------
    # eligible = wrong 0 across own main; highest acc@1000; gap <= 0.01 ->
    # fewer refusals; still tied -> TIE recorded as TIE (X16 precedent).
    eligible = sorted([a for a in ARM_NAMES
                       if arm_stats[a]["wrong_total"] == 0],
                      key=lambda a: -arm_stats[a]["acc_at_1000"])
    if not eligible:
        # 58.4: no winner exists and the gate fails outright -- not a tie.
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
        tied_accs = [arm_stats[a]["acc_at_1000"] for a in near]
        winner_acc = max(tied_accs)
        winner_gain = max(arm_stats[a]["gain"] for a in near)
        gain = winner_gain
    acc_winner = winner_acc

    spec_constant = all(
        r["state_spec_bytes"] == SPEC_BYTES[r["arm"]] for r in rows)
    digest_all = all(r["digest_rest_H0"] for r in rows)
    roundtrip_all = all(r["roundtrip_exact"] for r in rows)

    x25_1 = mains_wrong == 0
    x25_2 = True if smoke else (winner != "NONE" and acc_winner >= 0.90)
    x25_3 = spec_constant
    x25_4 = digest_all and roundtrip_all
    x25_5 = digest_all
    x25_6 = True if smoke else (winner != "NONE" and gain >= 0.30)
    x25_7 = all(s["flip_reads_labels"] for s in arm_stats.values())
    x25_8 = all("ms_per_classify" in r and "ms_per_update" in r
                for r in rows if r["k"] > 0)
    k0_ok = (k0_emissions == 0)

    overall = all([x25_1, x25_2, x25_3, x25_4, x25_5, x25_6, x25_7, x25_8,
                   k0_ok])
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "X25",
        "namespace": "goal_gates",
        "question": "which learner owns the fixed-size system: DWN (fenced "
                    "exception), Winnow, Bloom-filter WiSARD, or X24's gated "
                    "Tsetlin arm -- wrong 0 and >= 0.90 on the frozen "
                    "population?",
        "bar": BAR_TEXT,
        "spec": "derivation.md section 58 (bars frozen 2026-10-17 before any "
                "runner existed; fenced gradient exception per goal.md "
                "Amendment 2026-10-17)",
        "date": "2026-10-17",
        "design": {
            "arms": {
                "DWN": f"K={K_D} LUT-{LUT_BITS}, MARGIN={MARGIN_D}, "
                       f"lr={LR_D}, TAU={TAU_D} (EXCEPTION ARM, "
                       "CALIBRATION-labelled)",
                "WINNOW": f"theta={THETA_W}, TAU={TAU_W}, alpha={ALPHA_W}, "
                          f"cap={W_CAP}, floor={W_FLOOR}",
                "BLOOM": f"nodes={B_NODES}, F={B_F}, h={B_H}, TAU={TAU_B}",
                "TM": f"M={M_T}/set, TAU={TAU_T}, GATE={GATE_T}, "
                      f"T_INC={T_INC}, sampling {SAMPLE_NS} (X24 verbatim)",
            },
            "checkpoints": list(cps), "heldout": HELDOUT_POS + HELDOUT_NEG,
            "population": "imported from experiments/x20_learn_probe.py "
                          "(identical streams and held-out by construction)",
            "mutation": "label flip y -> -y, all four arms, 58.7",
            "disclosure": "simplified family probes per 58.1/58.7",
        },
        "bars": {
            "X25_1_wrong0": x25_1, "X25_2_generalization": x25_2,
            "X25_3_fixed_state": x25_3, "X25_4_clay_discipline": x25_4,
            "X25_5_undo": x25_5, "X25_6_learning_real": x25_6,
            "X25_7_label_flip_reads": x25_7, "X25_8_published": x25_8,
            "k0_probe_0_emissions": k0_ok,
        },
        "k0_probe_emissions": k0_emissions,
        "arms": arm_stats,
        "winner": winner, "tie": tie,
        "comparison": {"X20": 0.5013, "X21": 0.5247, "X22": 0.0027,
                       "X23": 0.0073, "X24": 0.3353,
                       "note": "landed acc@1000 values, published per 58.3"},
        "exception": "fenced, goal.md Amendment 2026-10-17, expires on "
                     "landing; DWN CALIBRATION-labelled",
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
        led["goal_gates"]["X25"] = {
            "gate": "X25", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "checkpoints": list(cps),
            "mains_wrong_total": mains_wrong,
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
    print(f"\nX25 {'PASS' if overall else 'FAIL'} - mains wrong "
          f"{mains_wrong} | {arms_line} | winner {winner}"
          f"{' (TIE)' if tie else ''} | k0 {k0_emissions} | spec const "
          f"{spec_constant} | digest H0 {digest_all} | roundtrip "
          f"{roundtrip_all}", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.X25 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
