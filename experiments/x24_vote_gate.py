"""X24 -- the vote-gated feedback probe (derivation.md section 57).

The last TM gate, owner-ruled: 56.8's post-mortem named the cause all four
prior gates share -- the UNCONDITIONAL Type I update (counters saturate, the
noise ratchet climbs into the include zone, clauses go silent) -- and named
the classic-TM mechanism that fixes it: vote-scaled feedback frequency.
X24 implements it in deterministic form:

    BEFORE feedback for (x, y): V = ensemble vote sum on x.
    If y * V >= GATE (GATE = 1): SKIP ALL feedback for that example.
    Else: apply X22's update normally.

Everything else is X22's exact configuration, including the `x22:fc`
sampling namespace -- deliberately reused so the gate-removed REVERT-MUTATION
is a bit-identical reproduction of X22's landed run (a witness stronger than
X23's approximate revert).

Bars are copied here verbatim from derivation 57.3 so the run cannot
negotiate them. Population is imported from the X20 runner itself, so 57.2's
"IDENTICAL to X20-X23" is structural, not a copy that could drift.

Bars (derivation.md 57.3, verbatim):
    X24-1  wrong 0 in the MAIN run (mutation wrongs expected, not barred)
    X24-2  main mean acc@1000 >= 0.90; published beside X20 0.5013 /
           X21 0.5247 / X22 0.0027 / X23 0.0073
    X24-3  spec bytes 256 constant, main and mutation
    X24-4  digest H0 after every erase; clay fixed; round-trip exact
    X24-5  erase returns digest to H0 (T4 every checkpoint)
    X24-6  main k1000 - k10 >= 0.30
    X24-7  NON-VACUOUS REVERT-MUTATION: gate removed must reproduce X22
           (acc@1000 within 0.001 of 0.0027 AND k=10 wrongs within 5 of 89)
           AND main must beat the mutation by >= 0.15 at k=1000.
    X24-8  latency and bytes published beside every accuracy number

Owner conditional (57.4): if X24-2 fails, the next probe is the DWN
head-to-head, gated on an explicit owner exception (NOT granted here).

Run:
  .venv/Scripts/python.exe experiments/x24_vote_gate.py --smoke
  .venv/Scripts/python.exe experiments/x24_vote_gate.py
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

# population imported from the landed X20 runner (57.2)
from x20_learn_probe import (  # noqa: E402
    N_BITS,
    CHECKPOINTS,
    make_stream,
    make_heldout,
)

RESULT_PATH = os.path.join(RESULTS, "x24_vote_gate.json")
SMOKE_PATH = os.path.join(RESULTS, "x24_vote_gate_smoke.json")

# -- frozen design (derivation.md 57.1) --------------------------------------

M = 4                   # clauses PER SET (F+ and F-): 8 total
TAU = 1                 # refuse band: |V| < TAU refuses (X22's, unchanged)
GATE = 1                # THE mechanism: skip ALL feedback when y*V >= GATE
T_INC = 1               # absolute include rule (X22's, unchanged)
C_MAX = 16              # counter bound; updates beyond REFUSED and counted
SAMPLING_MOD = 2        # name-keyed 1/2 feedback sampling
SAMPLE_NS = "x22:fc"    # X22's namespace, REUSED so the mutation reproduces X22

SEEDS = (1, 2, 3)
HELDOUT_POS = 250
HELDOUT_NEG = 250

N_ROLES = 8
N_FILLERS = 1024
Z_DECODE = 5.5                        # landed decode default (clay.py)

N_CLAUSES = 2 * M
STATE_SPEC_BYTES = N_CLAUSES * 2 * N_BITS   # 256, constant at every checkpoint

# X22's landed values the mutation must reproduce (57.3, X24-7)
X22_ACC_AT_1000 = 0.0027
X22_K10_WRONG = 89

BAR_TEXT = ("X24-1 wrong 0 in main; X24-2 main acc@1000 >= 0.90; X24-3 spec "
            "256 constant; X24-4 digest H0 + round-trip; X24-5 undo; X24-6 "
            "main gain >= 0.30; X24-7 mutation reproduces X22 (within 0.001 "
            "acc / 5 wrongs) AND main beats it by >= 0.15; X24-8 "
            "latency/bytes published")


def _seed_of(name: str) -> int:
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")


def trains_on(j: int, x: list[int]) -> bool:
    """Name-keyed 50% feedback sampling -- X22's namespace, X22's formula."""
    key = SAMPLE_NS + ":" + str(j) + ":" + ",".join(str(b) for b in x)
    return _seed_of(key) % SAMPLING_MOD == 0


# -- one clause: X22's Arm A update family, polarity-mirrored ------------------

class Clause:
    """32 bounded integer counters; X22's update body verbatim.

    No gate lives here -- the vote gate is an ENSEMBLE-level skip (57.1),
    applied before any clause sees the example.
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
    """F+ / F- clause sets, ternary vote-sum readout (X22's, unchanged).

    gate=True  (main): skip ALL feedback when y*V >= GATE (57.1's mechanism)
    gate=False (mutation): X22's config, bit-identical by construction
    """

    def __init__(self, gate: bool):
        self.gate = gate
        self.clauses = [Clause(+1) for _ in range(M)] \
                     + [Clause(-1) for _ in range(M)]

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
        if self.gate:
            v = self.vote_sum(x)             # current V, PRE-feedback
            if y * v >= GATE:                # already correct and confident:
                return                       # SKIP ALL feedback (57.1)
        for j, cl in enumerate(self.clauses):
            if trains_on(j, x):
                cl.update(x, y)

    def predict(self, x: list[int]) -> int | None:
        v = self.vote_sum(x)
        if v >= TAU:
            return 1
        if v <= -TAU:
            return -1
        return None                              # inside the band: refuse


# -- clay round-trip of the learned state (X24-4 / X24-5) --------------------

_roles = None
_cb_T = None


def setup():
    global _roles, _cb_T
    if _roles is None:
        _roles = roles_vector("role:", N_ROLES)
        _cb_T = codebook("f:", N_FILLERS, transposed=True)


def roundtrip_state(ens: Ensemble, clay: Clay, seed: int, k: int) -> tuple[bool, list]:
    """256 fields = 32 shapes of 8, key-namespaced x24: (57.1)."""
    fields = ens.fields()
    n_shapes = len(fields) // N_ROLES
    decoded: list[int] = []
    exact = True
    for j in range(n_shapes):
        chunk = fields[j * N_ROLES:(j + 1) * N_ROLES]
        key = atom(f"x24:s{seed}:k{k}:sh{j}")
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

def run_ensemble(gate: bool, seed: int, cps: tuple, heldout: list) -> list[dict]:
    mode = "gated" if gate else "ungated"
    rows = []
    for k in cps:
        ens = Ensemble(gate)             # fresh per checkpoint: trained on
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
        view = Ensemble(gate)
        if None not in decoded:
            view.load_fields(decoded)
            scored = classify_heldout(view, heldout)
        else:
            scored = {"exact": 0, "refused": len(heldout), "wrong": 0,
                      "total": len(heldout), "accuracy": 0.0,
                      "ms_per_classify": 0.0}

        rows.append({
            "seed": seed, "mode": mode, "k": k,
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


# -- gate -----------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    setup()
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    cps = (0, 10) if smoke else CHECKPOINTS

    # held-out identical to X20-X23's: forbid the union of EVERY checkpoint
    for s in seeds:
        forbid: set = set()
        for k in cps:
            for x, _y in make_stream(s, k):
                forbid.add(tuple(x))
        heldout_cache[s] = make_heldout(s, forbid)

    label = "X24 smoke" if smoke else "X24 vote-gated feedback probe"
    print(f"== {label} (seeds {seeds}, checkpoints {cps}, F+/F- {M}+{M}, "
          f"TAU={TAU}, GATE={GATE}) ==", flush=True)

    rows: list[dict] = []
    for seed in seeds:
        rows.extend(run_ensemble(True, seed, cps, heldout_cache[seed]))
        print(f"   seed {seed} main (gated) done", flush=True)
    for seed in seeds:                       # X24-7 revert-mutation
        rows.extend(run_ensemble(False, seed, cps, heldout_cache[seed]))
        print(f"   seed {seed} mutation (gate off = X22 config) done",
              flush=True)

    main = [r for r in rows if r["mode"] == "gated"]
    mut = [r for r in rows if r["mode"] == "ungated"]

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
    spec_constant = all(r["state_spec_bytes"] == STATE_SPEC_BYTES for r in rows)
    digest_all = all(r["digest_rest_H0"] for r in main)
    roundtrip_all = all(r["roundtrip_exact"] for r in main)

    x24_1 = wrong_total == 0
    x24_2 = (acc_1000 >= 0.90) if not smoke else True   # smoke has no k=1000
    x24_3 = spec_constant
    x24_4 = digest_all and roundtrip_all
    x24_5 = digest_all
    x24_6 = (gain >= 0.30) if 10 in cps else True

    # -- X24-7: mutation reproduces X22 AND main beats it by >= 0.15 ----------
    mut_acc_1000 = mean_acc(mut, last_k)
    mut_wrong_total = sum(r["wrong"] for r in mut)
    mut_k10_wrong = sum(r["wrong"] for r in mut if r["k"] == 10)
    reproduces = (abs(mut_acc_1000 - X22_ACC_AT_1000) <= 0.001
                  and abs(mut_k10_wrong - X22_K10_WRONG) <= 5) if not smoke \
        else True
    beats = round(acc_1000 - mut_acc_1000, 5) if not smoke else True
    x24_7 = bool(reproduces) and (bool(beats) if not smoke else True) \
        and (beats >= 0.15 if not smoke else True)

    x24_8 = all("ms_per_classify" in r and "ms_per_update" in r
                for r in rows if r["k"] > 0)

    overall = all([x24_1, x24_2, x24_3, x24_4, x24_5, x24_6, x24_7, x24_8])
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "X24",
        "namespace": "goal_gates",
        "question": "does VOTE-GATED FEEDBACK (skip all reinforcement when "
                    "the ensemble already votes correctly, 56.8's named "
                    "classic-TM mechanism) keep wrong 0 and reach >= 0.90 "
                    "held-out accuracy on the X20-X23 population?",
        "bar": BAR_TEXT,
        "spec": "derivation.md section 57 (bars frozen 2026-10-17 before this "
                "runner existed)",
        "date": "2026-10-17",
        "design": {
            "m_per_set": M, "tau": TAU, "gate": GATE, "t_inc": T_INC,
            "c_max": C_MAX,
            "mechanism": "skip ALL feedback for (x,y) when y*V >= GATE, "
                         "V = pre-update ensemble vote sum",
            "sampling": f"sha256('{SAMPLE_NS}:{{j}}:{{x}}') mod "
                        f"{SAMPLING_MOD} == 0 (X22's namespace reused, "
                        "57.1)",
            "mutation": "gate off; must reproduce X22's landed numbers "
                        "bit-identically (X24-7)",
            "checkpoints": list(cps), "heldout": HELDOUT_POS + HELDOUT_NEG,
            "population": "imported from experiments/x20_learn_probe.py "
                          "(identical streams and held-out by construction)",
            "disclosure": "simplified family probe per 57.1/57.6, not a full "
                          "published Tsetlin Machine; gate is deterministic",
        },
        "bars": {
            "X24_1_wrong0": x24_1, "X24_2_generalization": x24_2,
            "X24_3_fixed_state": x24_3, "X24_4_clay_discipline": x24_4,
            "X24_5_undo": x24_5, "X24_6_learning_real": x24_6,
            "X24_7_mutation_reproduces_and_beats": x24_7,
            "X24_8_published": x24_8,
        },
        "k0_probe_emissions": k0_emissions,
        "main": {"acc_at_1000": acc_1000, "acc_at_10": acc_10,
                 "gain": gain, "wrong_total": wrong_total,
                 "refused_at_1000": sum(r["refused"] for r in main
                                        if r["k"] == last_k),
                 "state_spec_bytes": STATE_SPEC_BYTES},
        "mutation": {"acc_at_1000": mut_acc_1000,
                     "wrong_total": mut_wrong_total,
                     "k10_wrong": mut_k10_wrong,
                     "x22_reference": {"acc_at_1000": X22_ACC_AT_1000,
                                       "k10_wrong": X22_K10_WRONG},
                     "reproduces_x22": bool(reproduces) if not smoke else None,
                     "main_minus_mutation": beats,
                     "bar": "reproduce X22 (within 0.001 acc / 5 wrongs) AND "
                            "main beats mutation by >= 0.15"},
        "comparison": {"X20_acc_at_1000": 0.5013, "X21_acc_at_1000": 0.5247,
                       "X22_acc_at_1000": 0.0027, "X23_acc_at_1000": 0.0073,
                       "note": "landed values from goal_gates.X20-X23, "
                               "published per 57.3"},
        "conditional": "57.4: if X24-2 fails, next probe = DWN head-to-head "
                       "under an explicit owner exception (NOT granted here)",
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
        led["goal_gates"]["X24"] = {
            "gate": "X24", "namespace": "goal_gates",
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
            "conditional": result["conditional"],
            "digest_rest_H0": digest_all,
            "roundtrip_exact": roundtrip_all,
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nX24 {'PASS' if overall else 'FAIL'} - main wrong {wrong_total} | "
          f"main acc@{last_k} {acc_1000:.4f} (bar >= 0.90) | gain "
          f"{gain:+.4f} (bar >= 0.30) | k0 {k0_emissions} | spec const "
          f"{spec_constant} | digest H0 {digest_all} | roundtrip "
          f"{roundtrip_all} | MUTATION acc@{last_k} {mut_acc_1000:.4f} "
          f"(X22 ref {X22_ACC_AT_1000}) k10 wrong {mut_k10_wrong} (X22 ref "
          f"{X22_K10_WRONG}) reproduces "
          f"{'yes' if reproduces else 'NO'} | main-minus-mutation {beats}",
          flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.X24 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
