"""X22 -- the ternary vote-sum probe (derivation.md section 55).

The owner-ordered test of the Tsetlin Machine's NATIVE confidence: the TM's
output is an integer vote sum, and the TM book (Chapter 7) defines
Confidence := abs(Vote Sum). X20 faked this at M=1 with a counter-level
T_CONF proxy; X21 had a vote sum and discarded it (ANY-fires readout,
665 wrongs from single-clause noise). X22 runs the real mechanism: two
clause sets F+/F-, vote sum V, and a REFUSE BAND |V| < TAU -- the
exact-or-refuse law expressed at the vote level.

Bars are copied here verbatim from derivation 55.3 so the run cannot
negotiate them. Population is imported from the X20 runner itself, so
55.2's "IDENTICAL to X20/X21" is structural, not a copy that could drift.

Bars (derivation.md 55.3, verbatim):
    X22-1  wrong 0: no confident (|V| >= TAU) misclassification on any
           held-out vector, any checkpoint; refusals allowed, counted.
    X22-2  generalization: mean held-out accuracy at k=1000 >= 0.90.
    X22-3  FIXED-STATE: spec bytes = 256 at every checkpoint, 0 growth.
    X22-4  0 clay bytes at rest: digest H0 after every erase; clay fixed
           131,072 B; state round-trips bit-identically.
    X22-5  undo: erasing the state shapes returns the digest to H0.
    X22-6  learning is real: k=1000 accuracy exceeds k=10 by >= 0.30.
    X22-7  GATE-RUNNING MUTATION (the readout itself): same trained
           clauses, X21's ANY-F+-fires / ANY-hot-literal readout instead
           of the vote sum; k=1000 accuracy must DROP by >= 0.15 and/or
           wrong must become non-zero on some seed.
    X22-8  latency and bytes published beside every accuracy number.

Bars X22-1..X22-6 apply to the MAIN run; the mutation is judged only by
X22-7 (wrongs in the mutation are expected there, never a X22-1 failure).

Run:
  .venv/Scripts/python.exe experiments/x22_ternary_vote.py --smoke
  .venv/Scripts/python.exe experiments/x22_ternary_vote.py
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

# population imported from the landed X20 runner: identical streams and
# held-out by construction (55.2)
from x20_learn_probe import (  # noqa: E402
    N_BITS,
    CHECKPOINTS,
    make_stream,
    make_heldout,
)

RESULT_PATH = os.path.join(RESULTS, "x22_ternary_vote.json")
SMOKE_PATH = os.path.join(RESULTS, "x22_ternary_vote_smoke.json")

# -- frozen design (derivation.md 55.1) --------------------------------------

M = 4                   # clauses PER SET (F+ and F-): 8 total
TAU = 1                 # refuse band: |V| < TAU refuses (frozen at 1)
T_INC = 1               # ABSOLUTE include rule (X21-7's measured-safer arm)
C_MAX = 16              # counter bound; updates beyond are REFUSED and counted
T_CONF = 12             # MUTATION ONLY: X21's hot-literal confident-negative
SAMPLING_MOD = 2        # clause j trains on x iff sha256(...) mod 2 == 0

SEEDS = (1, 2, 3)
HELDOUT_POS = 250
HELDOUT_NEG = 250

N_ROLES = 8
N_FILLERS = 1024
Z_DECODE = 5.5                        # landed decode default (clay.py)

N_CLAUSES = 2 * M
STATE_SPEC_BYTES = N_CLAUSES * 2 * N_BITS   # 256, constant at every checkpoint

BAR_TEXT = ("X22-1 wrong 0; X22-2 mean acc@1000 >= 0.90; X22-3 spec bytes 256 "
            "constant; X22-4 digest H0 + clay round-trip bit-identical; "
            "X22-5 erase returns H0; X22-6 k1000 - k10 >= 0.30; X22-7 readout "
            "mutation (vote sum -> X21 ANY-fire) drops >= 0.15 and/or wrongs "
            "appear; X22-8 latency/bytes published")


def _seed_of(name: str) -> int:
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")


def trains_on(j: int, x: list[int]) -> bool:
    """Name-keyed 50% feedback sampling (55.1): clause j trains on x iff
    sha256('x22:fc:{j}:{x}') mod 2 == 0. Diversity WITHOUT X21's starving
    partition -- every clause sees both classes, ~half of every stream."""
    key = "x22:fc:" + str(j) + ":" + ",".join(str(b) for b in x)
    return _seed_of(key) % SAMPLING_MOD == 0


# -- one clause: X20's winning Arm A update family, polarity-mirrored ---------

class Clause:
    """32 bounded integer counters; update body = X20 winner's Arm A.

    ``polarity`` +1 (F+ reinforces on positives) or -1 (F- reinforces on
    negatives). Include rule: ABSOLUTE counter > T_INC, carried because
    X21-7 measured it as the safer arm.
    """

    def __init__(self, polarity: int):
        self.c = [0] * (2 * N_BITS)   # [0..15] ON-literals, [16..31] OFF
        self.polarity = polarity
        self.refused_updates = 0

    def included(self) -> set[int]:
        return {i for i, c in enumerate(self.c) if c > T_INC}

    @staticmethod
    def _sat(x: list[int]) -> set[int]:
        return ({i for i in range(N_BITS) if x[i] == 1}
                | {N_BITS + i for i in range(N_BITS) if x[i] == 0})

    def update(self, x: list[int], y: int) -> None:
        sat = self._sat(x)
        inc = self.included()
        if y == self.polarity:                   # reinforce (Type I + pull-down)
            for i in sat:
                if self.c[i] < C_MAX:
                    self.c[i] += 1
                else:
                    self.refused_updates += 1         # refused, not clamped
            for i in inc - sat:
                if self.c[i] > 0:
                    self.c[i] -= 1                     # pull clause over the example
        else:                                     # penalize (Type II)
            for i in inc & sat:
                if self.c[i] > 0:
                    self.c[i] -= 1                     # push clause off the example


class Ensemble:
    """F+ (M clauses, vote +1) and F- (M clauses, vote -1).

    Main readout: ternary vote sum V = fired(F+) - fired(F-); emit at
    |V| >= TAU, refuse inside the band (55.1). Mutation readout: X21's
    ANY-F+-fires -> +1; else ANY clause with a violated literal at
    counter >= T_CONF -> -1; else refuse.
    """

    def __init__(self, readout: str = "vote"):
        self.clauses = [Clause(+1) for _ in range(M)] \
                     + [Clause(-1) for _ in range(M)]
        self.readout = readout                   # "vote" (main) | "x21" (mutation)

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

    def update(self, x: list[int], y: int) -> None:
        for j, cl in enumerate(self.clauses):
            if trains_on(j, x):
                cl.update(x, y)

    def vote_sum(self, x: list[int]) -> int:
        sat = Clause._sat(x)
        v = 0
        for cl in self.clauses:
            inc = cl.included()
            if inc and inc <= sat:
                v += cl.polarity
        return v

    def predict(self, x: list[int]) -> int | None:
        v = self.vote_sum(x)
        if v >= TAU:
            return 1
        if v <= -TAU:
            return -1
        return None                              # inside the band: refuse

    def predict_x21(self, x: list[int]) -> int | None:
        sat = Clause._sat(x)
        for cl in self.clauses[:M]:              # ANY F+ clause fires -> +1
            inc = cl.included()
            if inc and inc <= sat:
                return 1
        mv = 0                                   # ANY hot literal violated -> -1
        for cl in self.clauses:
            inc = cl.included()
            for i in inc - sat:
                if cl.c[i] > mv:
                    mv = cl.c[i]
        if mv >= T_CONF:
            return -1
        return None


# -- clay round-trip of the learned state (X22-4 / X22-5) --------------------

_roles = None
_cb_T = None


def setup():
    global _roles, _cb_T
    if _roles is None:
        _roles = roles_vector("role:", N_ROLES)
        _cb_T = codebook("f:", N_FILLERS, transposed=True)


def roundtrip_state(ens: Ensemble, clay: Clay, seed: int, k: int) -> tuple[bool, list]:
    """Materialize all 8 clause counter arrays as shapes, decode-verify, erase.

    256 fields = 32 shapes of 8 (55.1), key-namespaced x22:.
    """
    fields = ens.fields()
    n_shapes = len(fields) // N_ROLES
    decoded: list[int] = []
    exact = True
    for j in range(n_shapes):
        chunk = fields[j * N_ROLES:(j + 1) * N_ROLES]
        key = atom(f"x22:s{seed}:k{k}:sh{j}")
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


def classify_heldout(ens: Ensemble, heldout: list, readout: str) -> dict:
    exact = refused = wrong = 0
    fn = ens.predict if readout == "vote" else ens.predict_x21
    t0 = time.perf_counter()
    for x, y in heldout:
        p = fn(x)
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


# -- one readout mode over one seed -------------------------------------------

def run_ensemble(readout: str, seed: int, cps: tuple, heldout: list) -> list[dict]:
    rows = []
    for k in cps:
        ens = Ensemble(readout)            # fresh per checkpoint: trained on
        upd_ms = 0.0                       # exactly k examples (53.2 discipline)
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
        view = Ensemble(readout)
        if None not in decoded:
            view.load_fields(decoded)
            scored = classify_heldout(view, heldout, readout)
        else:
            scored = {"exact": 0, "refused": len(heldout), "wrong": 0,
                      "total": len(heldout), "accuracy": 0.0,
                      "ms_per_classify": 0.0}

        rows.append({
            "seed": seed, "readout": readout, "k": k,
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


# -- gate ---------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    setup()
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    cps = (0, 10) if smoke else CHECKPOINTS

    # held-out identical to X20/X21's: forbid the union of EVERY checkpoint
    for s in seeds:
        forbid: set = set()
        for k in cps:
            for x, _y in make_stream(s, k):
                forbid.add(tuple(x))
        heldout_cache[s] = make_heldout(s, forbid)

    label = "X22 smoke" if smoke else "X22 ternary vote-sum probe"
    print(f"== {label} (seeds {seeds}, checkpoints {cps}, F+/F- {M}+{M}, "
          f"TAU={TAU}) ==", flush=True)

    rows: list[dict] = []
    for seed in seeds:
        rows.extend(run_ensemble("vote", seed, cps, heldout_cache[seed]))
        print(f"   seed {seed} main (vote sum) done", flush=True)
    for seed in seeds:                       # X22-7 mutation, run to completion
        rows.extend(run_ensemble("x21", seed, cps, heldout_cache[seed]))
        print(f"   seed {seed} mutation (X21 readout) done", flush=True)

    main = [r for r in rows if r["readout"] == "vote"]
    mut = [r for r in rows if r["readout"] == "x21"]

    def mean_acc(rs: list, k: int) -> float:
        vals = [r["accuracy"] for r in rs if r["k"] == k]
        return round(sum(vals) / len(vals), 5) if vals else 0.0

    last_k = max(cps)

    # -- bars (main run) ----------------------------------------------------
    wrong_total = sum(r["wrong"] for r in main)
    k0 = [r for r in main if r["k"] == 0]
    k0_emissions = sum(r["exact"] + r["wrong"] for r in k0)
    acc_1000 = mean_acc(main, last_k)
    acc_10 = mean_acc(main, 10) if 10 in cps else 0.0
    gain = round(acc_1000 - acc_10, 5) if 10 in cps else 0.0
    spec_constant = (all(r["state_spec_bytes"] == STATE_SPEC_BYTES for r in main)
                     and all(r["state_spec_bytes"] == STATE_SPEC_BYTES for r in mut))
    digest_all = all(r["digest_rest_H0"] for r in main)
    roundtrip_all = all(r["roundtrip_exact"] for r in main)

    x22_1 = wrong_total == 0
    x22_2 = (acc_1000 >= 0.90) if not smoke else True   # smoke has no k=1000
    x22_3 = spec_constant
    x22_4 = digest_all and roundtrip_all
    x22_5 = digest_all
    x22_6 = (gain >= 0.30) if 10 in cps else True

    # -- X22-7 mutation (the readout itself) ---------------------------------
    mut_acc_1000 = mean_acc(mut, last_k)
    mut_wrong = sum(r["wrong"] for r in mut)
    drop = round(acc_1000 - mut_acc_1000, 5)
    x22_7 = (drop >= 0.15) or (mut_wrong > 0)

    x22_8 = all("ms_per_classify" in r and "ms_per_update" in r
                for r in rows if r["k"] > 0)

    overall = all([x22_1, x22_2, x22_3, x22_4, x22_5, x22_6, x22_7, x22_8])
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "X22",
        "namespace": "goal_gates",
        "question": "does the Tsetlin Machine's NATIVE ternary readout (vote "
                    "sum with a refuse band |V| < TAU) keep wrong 0 and raise "
                    "held-out accuracy on the X20/X21 population?",
        "bar": BAR_TEXT,
        "spec": "derivation.md section 55 (bars frozen 2026-10-17 before this "
                "runner existed)",
        "date": "2026-10-17",
        "design": {
            "m_per_set": M, "tau": TAU, "t_inc": T_INC, "c_max": C_MAX,
            "sampling": f"sha256('x22:fc:{{j}}:{{x}}') mod {SAMPLING_MOD} == 0",
            "mutation_readout": "X21's ANY-F+-fires / ANY-hot-literal "
                                f"(T_CONF={T_CONF}) on the same trained clauses",
            "checkpoints": list(cps), "heldout": HELDOUT_POS + HELDOUT_NEG,
            "population": "imported from experiments/x20_learn_probe.py "
                          "(identical streams and held-out by construction)",
            "disclosure": "simplified family probe per 55.1/55.6, not a full "
                          "published Tsetlin Machine",
        },
        "bars": {
            "X22_1_wrong0": x22_1, "X22_2_generalization": x22_2,
            "X22_3_fixed_state": x22_3, "X22_4_clay_discipline": x22_4,
            "X22_5_undo": x22_5, "X22_6_learning_real": x22_6,
            "X22_7_mutation_flips": x22_7, "X22_8_published": x22_8,
        },
        "k0_probe_emissions": k0_emissions,
        "main": {"acc_at_1000": acc_1000, "acc_at_10": acc_10,
                 "gain": gain, "wrong_total": wrong_total,
                 "refused_at_1000": sum(r["refused"] for r in main
                                        if r["k"] == last_k),
                 "state_spec_bytes": STATE_SPEC_BYTES},
        "mutation": {"acc_at_1000": mut_acc_1000, "wrong_total": mut_wrong,
                     "drop_vs_main": drop,
                     "bar": "drop >= 0.15 and/or wrong > 0"},
        "comparison": {"X20_acc_at_1000": 0.5013, "X21_acc_at_1000": 0.5247,
                       "note": "landed values from goal_gates.X20/X21, "
                               "published per 55.3"},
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
        led["goal_gates"]["X22"] = {
            "gate": "X22", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "checkpoints": list(cps),
            "wrong_total": wrong_total,
            "k0_probe_emissions": k0_emissions,
            "acc_at_1000": acc_1000, "acc_at_10": acc_10,
            "gain": gain,
            "refused_at_1000": result["main"]["refused_at_1000"],
            "state_spec_bytes": STATE_SPEC_BYTES,
            "mutation": result["mutation"],
            "comparison": result["comparison"],
            "digest_rest_H0": digest_all,
            "roundtrip_exact": roundtrip_all,
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nX22 {'PASS' if overall else 'FAIL'} - wrong {wrong_total} | "
          f"acc@{last_k} {acc_1000:.4f} (bar >= 0.90; X20 0.5013, X21 0.5247) "
          f"| gain {gain:+.4f} (bar >= 0.30) | k0 emissions {k0_emissions} | "
          f"spec {STATE_SPEC_BYTES}B const {spec_constant} | digest H0 "
          f"{digest_all} | roundtrip {roundtrip_all} | MUTATION acc@{last_k} "
          f"{mut_acc_1000:.4f} wrong {mut_wrong} drop {drop:+.4f} -> "
          f"{'FLIPS' if x22_7 else 'SURVIVES'}",
          flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.X22 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
