"""X23 -- the two isolated fixes (derivation.md section 56).

X22's post-mortem isolated the defect to ONE component across three gates:
the absolute include rule's noise absorption (X20's 0.50 ceiling, X21's
starved wrongs, X22's non-firing clauses), while the ternary vote sum was
exonerated by its mutation (1,543 wrongs on identical state). The owner
ordered the two lawful candidates from the X22 outcome row checked; X23
runs BOTH as arms over the exonerated X22 machinery, each with a
revert-mutation that restores X22's exact config in ONE line, so each fix's
contribution is isolated:

    Arm R  relative include threshold (counter >= max(2, ceil(0.5*max)))
    Arm P  stochastic-gated feedback (increment satisfied literals iff
           sha256(...) mod (s + |V|) < s, s=3; classic-TM incremental
           feedback in deterministic form)

Bars are copied here verbatim from derivation 56.3 so the run cannot
negotiate them. Population is imported from the X20 runner itself, so
56.2's "IDENTICAL to X20/X21/X22" is structural, not a copy that could drift.

Bars (derivation.md 56.3, verbatim):
    X23-1  wrong 0 in both MAIN runs (mutation wrongs expected, not barred)
    X23-2  winning arm's mean acc@1000 >= 0.90; both arms published beside
           X20 0.5013 / X21 0.5247 / X22 0.0027
    X23-3  spec bytes 256 constant, both arms and both mutations
    X23-4  digest H0 after every erase; clay fixed; round-trip exact
    X23-5  erase returns digest to H0 (T4 every checkpoint)
    X23-6  winning arm k1000 - k10 >= 0.30
    X23-7  BOTH revert-mutations must collapse (drop >= 0.15 and/or wrongs)
    X23-8  latency and bytes published beside every accuracy number

Run:
  .venv/Scripts/python.exe experiments/x23_include_fixes.py --smoke
  .venv/Scripts/python.exe experiments/x23_include_fixes.py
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

# population imported from the landed X20 runner (56.2)
from x20_learn_probe import (  # noqa: E402
    N_BITS,
    CHECKPOINTS,
    make_stream,
    make_heldout,
)

RESULT_PATH = os.path.join(RESULTS, "x23_include_fixes.json")
SMOKE_PATH = os.path.join(RESULTS, "x23_include_fixes_smoke.json")

# -- frozen design (derivation.md 56.1) --------------------------------------

M = 4                   # clauses PER SET (F+ and F-): 8 total
TAU = 1                 # refuse band: |V| < TAU refuses (X22's, unchanged)
T_INC = 1               # absolute include threshold (P's include; R's revert)
C_MAX = 16              # counter bound; updates beyond REFUSED and counted
REL = 0.5               # Arm R: relative include fraction (X21's frozen value)
INC_FLOOR = 2           # Arm R: absolute floor on the include threshold
S_FB = 3                # Arm P: feedback gate saturation (frozen)
SAMPLING_MOD = 2        # name-keyed 1/2 feedback sampling (X22's, unchanged)

SEEDS = (1, 2, 3)
HELDOUT_POS = 250
HELDOUT_NEG = 250

N_ROLES = 8
N_FILLERS = 1024
Z_DECODE = 5.5                        # landed decode default (clay.py)

N_CLAUSES = 2 * M
STATE_SPEC_BYTES = N_CLAUSES * 2 * N_BITS   # 256, constant at every checkpoint

BAR_TEXT = ("X23-1 wrong 0 in mains; X23-2 winner acc@1000 >= 0.90; X23-3 "
            "spec 256 constant; X23-4 digest H0 + round-trip; X23-5 undo; "
            "X23-6 winner gain >= 0.30; X23-7 both revert-mutations collapse "
            "(drop >= 0.15 and/or wrongs); X23-8 latency/bytes published")


def _seed_of(name: str) -> int:
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")


def trains_on(j: int, x: list[int]) -> bool:
    """Name-keyed 50% feedback sampling (X22's, unchanged in every run)."""
    key = "x23:fc:" + str(j) + ":" + ",".join(str(b) for b in x)
    return _seed_of(key) % SAMPLING_MOD == 0


# -- one clause ----------------------------------------------------------------

class Clause:
    """32 bounded integer counters; Arm A update family, polarity-mirrored.

    ``mode``:
      R      relative include: counter >= max(INC_FLOOR, ceil(REL*max))
      P      absolute include (> T_INC) + stochastic-gated Type I increment
      R_rev  R with the include rule reverted to absolute (X22's config)
      P_rev  P with the feedback gate removed, p = 1 (X22's config)
    """

    def __init__(self, polarity: int, mode: str, j: int):
        self.c = [0] * (2 * N_BITS)   # [0..15] ON-literals, [16..31] OFF
        self.polarity = polarity
        self.mode = mode
        self.j = j                    # clause index, for the P-gate hash
        self.refused_updates = 0

    def included(self) -> set[int]:
        if self.mode in ("P", "P_rev", "R_rev"):
            # R_rev: the REVERT mutation -- back to X22's absolute include
            # (56.7 second row: run 1's branch omitted "R_rev" and made the
            # mutation a byte-identical copy of Arm R)
            return {i for i, c in enumerate(self.c) if c > T_INC}
        mx = max(self.c)
        thr = max(INC_FLOOR, math.ceil(REL * mx))
        return {i for i, c in enumerate(self.c) if c >= thr}

    @staticmethod
    def _sat(x: list[int]) -> set[int]:
        return ({i for i in range(N_BITS) if x[i] == 1}
                | {N_BITS + i for i in range(N_BITS) if x[i] == 0})

    def _gate(self, i: int, x: list[int], v: int) -> bool:
        """Arm P's deterministic incremental-feedback gate: admit the
        increment iff sha256('x23:fb:{j}:{i}:{x}') mod (s+|V|) < s.
        Open at V=0 (p=1), selective as the ensemble grows confident."""
        if self.mode != "P":
            return True                    # R and both revs: ungated
        key = f"x23:fb:{self.j}:{i}:" + ",".join(str(b) for b in x)
        return _seed_of(key) % (S_FB + abs(v)) < S_FB

    def update(self, x: list[int], y: int, v: int) -> None:
        """v = the ensemble's CURRENT vote sum on x (pre-update), for P's gate."""
        sat = self._sat(x)
        inc = self.included()
        if y == self.polarity:                   # reinforce (Type I + pull-down)
            for i in sat:
                if not self._gate(i, x, v):
                    continue
                if self.c[i] < C_MAX:
                    self.c[i] += 1
                else:
                    self.refused_updates += 1         # refused, not clamped
            for i in inc - sat:
                if self.c[i] > 0:
                    self.c[i] -= 1                     # pull clause over the example
        else:                                     # penalize (Type II), ungated
            for i in inc & sat:
                if self.c[i] > 0:
                    self.c[i] -= 1                     # push clause off the example


class Ensemble:
    """F+ / F- clause sets, ternary vote-sum readout (X22's, unchanged).

    mode in {"R", "P", "R_rev", "P_rev"} -- see Clause docstring.
    """

    def __init__(self, mode: str):
        self.mode = mode
        self.clauses = [Clause(+1, mode, j) for j in range(M)] \
                     + [Clause(-1, mode, M + j) for j in range(M)]
        self.arm = mode[0]                # "R" or "P" -- which ARM this run is

    def state_bytes(self) -> int:
        return STATE_SPEC_BYTES                  # 256, constant in k

    def fields(self) -> list[int]:
        out: list[int] = []
        for cl in self.clauses:
            out.extend(c + C_MAX for c in cl.c)  # 0..2*C_MAX into codebook
        return out

    def load_fields(self, fields: list[int]) -> None:
        for j, cl in enumerate(self.clauses):
            chunk = fields[j * (2 * N_BITS):(j + 1) * (2 * N_BITS)]
            cl.c = [f - C_MAX for f in chunk]

    def vote_sum(self, x: list[int]) -> int:
        sat = Clause._sat(x)
        v = 0
        for cl in self.clauses:
            inc = cl.included()
            if inc and inc <= sat:
                v += cl.polarity
        return v

    def update(self, x: list[int], y: int) -> None:
        v = self.vote_sum(x)                # pre-update vote sum (P's gate)
        for j, cl in enumerate(self.clauses):
            if trains_on(j, x):
                cl.update(x, y, v)

    def predict(self, x: list[int]) -> int | None:
        v = self.vote_sum(x)
        if v >= TAU:
            return 1
        if v <= -TAU:
            return -1
        return None                              # inside the band: refuse


# -- clay round-trip of the learned state (X23-4 / X23-5) --------------------

_roles = None
_cb_T = None


def setup():
    global _roles, _cb_T
    if _roles is None:
        _roles = roles_vector("role:", N_ROLES)
        _cb_T = codebook("f:", N_FILLERS, transposed=True)


def roundtrip_state(ens: Ensemble, clay: Clay, seed: int, k: int) -> tuple[bool, list]:
    """256 fields = 32 shapes of 8, key-namespaced x23: (56.1)."""
    fields = ens.fields()
    n_shapes = len(fields) // N_ROLES
    decoded: list[int] = []
    exact = True
    for j in range(n_shapes):
        chunk = fields[j * N_ROLES:(j + 1) * N_ROLES]
        key = atom(f"x23:s{seed}:k{k}:sh{j}")
        fillers = fields_to_vectors(_cb_T, chunk, n_entries=N_FILLERS)
        clay.write(key, _roles, fillers)
        reported = clay.decode(key, _roles, _cb_T, z_thr=Z_DECODE,
                               transposed=True)
        for idx, _, _z in reported:
            if idx is None:
                exact = False
                decoded.append(None)
            else:
                decoded.append(int(idx))
        clay.erase(key, _roles, fillers)          # never rest holding knowledge
    return exact, decoded


def classify_heldout(ens: Ensemble, heldout: list) -> dict:
    exact = refused = wrong = 0
    t0 = time.perf_counter()
    for x, y in heldout:
        p = ens.predict(x)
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
            "ms_per_classify": round(ms, 4)}


# -- one mode over one seed ----------------------------------------------------

def run_ensemble(mode: str, seed: int, cps: tuple, heldout: list) -> list[dict]:
    rows = []
    for k in cps:
        ens = Ensemble(mode)             # fresh per checkpoint: trained on
        upd_ms = 0.0                     # exactly k examples (53.2 discipline)
        n_upd = 0
        for x, y in (make_stream(seed, k) if k else []):
            t0 = time.perf_counter()
            ens.update(x, y)
            upd_ms += (time.perf_counter() - t0) * 1000.0
            n_upd += 1

        # clay round-trip of the CURRENT state, fresh clay, erase to H0
        h0 = Clay().digest()
        clay = Clay()
        rt_exact, decoded = roundtrip_state(ens, clay, seed, k)
        digest_rest = clay.digest() == h0

        # classify from the DECODED state only (the clay is the data store)
        view = Ensemble(mode)
        if None not in decoded:
            view.load_fields(decoded)
            scored = classify_heldout(view, heldout)
        else:
            scored = {"exact": 0, "refused": len(heldout), "wrong": 0,
                      "total": len(heldout), "accuracy": 0.0,
                      "ms_per_classify": 0.0}

        rows.append({
            "seed": seed, "mode": mode, "arm": ens.arm, "k": k,
            "state_spec_bytes": ens.state_bytes(),
            "roundtrip_exact": rt_exact,
            "digest_rest_H0": digest_rest,
            "clay_bytes": CLAY_BYTES,
            "refused_updates_cum": sum(cl.refused_updates for cl in ens.clauses),
            "ms_per_update": round(upd_ms / max(n_upd, 1), 5),
            **scored,
        })
    return rows


heldout_cache: dict[int, list] = {}

MODES = ("R", "P", "R_rev", "P_rev")


# -- gate -----------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    setup()
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    cps = (0, 10) if smoke else CHECKPOINTS

    # held-out identical to X20-X22's: forbid the union of EVERY checkpoint
    for s in seeds:
        forbid: set = set()
        for k in cps:
            for x, _y in make_stream(s, k):
                forbid.add(tuple(x))
        heldout_cache[s] = make_heldout(s, forbid)

    label = "X23 smoke" if smoke else "X23 the two isolated fixes"
    print(f"== {label} (seeds {seeds}, checkpoints {cps}, F+/F- {M}+{M}, "
          f"TAU={TAU}, modes {MODES}) ==", flush=True)

    rows: list[dict] = []
    for mode in MODES:
        for seed in seeds:
            rows.extend(run_ensemble(mode, seed, cps, heldout_cache[seed]))
        print(f"   mode {mode} done", flush=True)

    mains = [r for r in rows if r["mode"] in ("R", "P")]
    muts = [r for r in rows if r["mode"] in ("R_rev", "P_rev")]

    def mean_acc(rs: list, k: int) -> float:
        vals = [r["accuracy"] for r in rs if r["k"] == k]
        return round(sum(vals) / len(vals), 5) if vals else 0.0

    last_k = max(cps)

    # -- arms summary ----------------------------------------------------------
    arm_stats = {}
    for arm in ("R", "P"):
        rs = [r for r in mains if r["arm"] == arm]
        rms = [r for r in muts if r["arm"] == arm]
        acc = mean_acc(rs, last_k)
        acc10 = mean_acc(rs, 10) if 10 in cps else 0.0
        macc = mean_acc(rms, last_k)
        mwrong = sum(r["wrong"] for r in rms)
        arm_stats[arm] = {
            "acc_at_1000": acc, "acc_at_10": acc10,
            "gain": round(acc - acc10, 5) if 10 in cps else 0.0,
            "wrong_total": sum(r["wrong"] for r in rs),
            "refused_at_1000": sum(r["refused"] for r in rs if r["k"] == last_k),
            "mutation_acc_at_1000": macc, "mutation_wrong": mwrong,
            "mutation_drop": round(acc - macc, 5),
            "mutation_flips": (round(acc - macc, 5) >= 0.15) or (mwrong > 0),
        }

    # -- bars --------------------------------------------------------------------
    wrong_total = mains_wrong = sum(a["wrong_total"] for a in arm_stats.values())
    k0 = [r for r in mains if r["k"] == 0]
    k0_emissions = sum(r["exact"] + r["wrong"] for r in k0)

    # winner: higher mean acc@1000 among MAIN runs; no winner if both wrong
    eligible = [a for a in ("R", "P") if arm_stats[a]["wrong_total"] == 0]
    if not eligible:
        winner, tie = "NONE (both arms have a wrong)", True
    else:
        best = max(arm_stats[a]["acc_at_1000"] for a in eligible)
        top = [a for a in eligible if arm_stats[a]["acc_at_1000"] == best]
        if len(top) == 1:
            winner, tie = top[0], False
        else:
            # tie-break: fewer refusals, then TIE (56.4 never forces a winner)
            top.sort(key=lambda a: arm_stats[a]["refused_at_1000"])
            tie = (arm_stats[top[0]]["refused_at_1000"]
                   == arm_stats[top[1]]["refused_at_1000"])
            winner = "TIE" if tie else top[0]

    acc_1000 = max(a["acc_at_1000"] for a in arm_stats.values()) if eligible \
        else 0.0
    gain = arm_stats[winner[0]]["gain"] if (not tie and winner in ("R", "P")) else 0.0

    spec_constant = all(r["state_spec_bytes"] == STATE_SPEC_BYTES for r in rows)
    digest_all = all(r["digest_rest_H0"] for r in rows)
    roundtrip_all = all(r["roundtrip_exact"] for r in rows)

    x23_1 = mains_wrong == 0
    x23_2 = (acc_1000 >= 0.90) if not smoke else True   # smoke has no k=1000
    x23_3 = spec_constant
    x23_4 = digest_all and roundtrip_all
    x23_5 = digest_all
    x23_6 = (gain >= 0.30) if 10 in cps else True
    x23_7 = all(a["mutation_flips"] for a in arm_stats.values())
    x23_8 = all("ms_per_classify" in r and "ms_per_update" in r
                for r in rows if r["k"] > 0)

    overall = all([x23_1, x23_2, x23_3, x23_4, x23_5, x23_6, x23_7, x23_8])
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "X23",
        "namespace": "goal_gates",
        "question": "do the two isolated fixes from the X22 outcome row -- "
                    "relative include threshold (Arm R) and stochastic-gated "
                    "feedback (Arm P), both over the exonerated vote-sum "
                    "machinery -- keep wrong 0 and reach >= 0.90 held-out "
                    "accuracy on the X20-X22 population?",
        "bar": BAR_TEXT,
        "spec": "derivation.md section 56 (bars frozen 2026-10-17 before this "
                "runner existed)",
        "date": "2026-10-17",
        "design": {
            "m_per_set": M, "tau": TAU, "t_inc": T_INC, "c_max": C_MAX,
            "arm_R": f"relative include: >= max({INC_FLOOR}, ceil({REL}*max))",
            "arm_P": f"stochastic-gated Type I: sha256 mod (s+|V|) < s, "
                     f"s={S_FB}; include > {T_INC}",
            "mutations": "R_rev = R with absolute include (X22 config); "
                         "P_rev = P with gate removed p=1 (X22 config)",
            "sampling": f"sha256 mod {SAMPLING_MOD} == 0, name-keyed, "
                        "unchanged from X22",
            "checkpoints": list(cps), "heldout": HELDOUT_POS + HELDOUT_NEG,
            "population": "imported from experiments/x20_learn_probe.py "
                          "(identical streams and held-out by construction)",
            "disclosure": "simplified family probes per 56.1/56.6, not full "
                          "published Tsetlin Machines",
        },
        "bars": {
            "X23_1_wrong0": x23_1, "X23_2_generalization": x23_2,
            "X23_3_fixed_state": x23_3, "X23_4_clay_discipline": x23_4,
            "X23_5_undo": x23_5, "X23_6_learning_real": x23_6,
            "X23_7_mutations_collapse": x23_7, "X23_8_published": x23_8,
        },
        "k0_probe_emissions": k0_emissions,
        "arms": arm_stats,
        "winner": winner, "tie": tie,
        "comparison": {"X20_acc_at_1000": 0.5013, "X21_acc_at_1000": 0.5247,
                       "X22_acc_at_1000": 0.0027,
                       "note": "landed values from goal_gates.X20/X21/X22, "
                               "published per 56.3"},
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
        led["goal_gates"]["X23"] = {
            "gate": "X23", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "checkpoints": list(cps),
            "wrong_total_mains": mains_wrong,
            "k0_probe_emissions": k0_emissions,
            "arms": arm_stats,
            "winner": winner, "tie": tie,
            "state_spec_bytes": STATE_SPEC_BYTES,
            "comparison": result["comparison"],
            "digest_rest_H0": digest_all,
            "roundtrip_exact": roundtrip_all,
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    arms_line = " | ".join(
        f"{a}: acc@{last_k} {arm_stats[a]['acc_at_1000']:.4f} wrong "
        f"{arm_stats[a]['wrong_total']} mut {arm_stats[a]['mutation_acc_at_1000']:.4f}"
        f"/{'FLIPS' if arm_stats[a]['mutation_flips'] else 'survives'}"
        for a in ("R", "P"))
    print(f"\nX23 {'PASS' if overall else 'FAIL'} - mains wrong {mains_wrong} | "
          f"{arms_line} | winner {winner}{' (TIE)' if tie else ''} | k0 "
          f"{k0_emissions} | spec const {spec_constant} | digest H0 "
          f"{digest_all} | roundtrip {roundtrip_all}", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.X23 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
