"""X21 -- the clause-ensemble probe (derivation.md section 54).

The pre-committed fix for X20's 0.501 ceiling: the X20 diagnosis (53.9
correction row) showed the single clause absorbs 11 noise literals at
counters 2-4 (above absolute T_INC=1, below T_CONF=12), so held-out
POSITIVES are refused (violating a noise literal) while all negatives stay
exact -- and no fixed absolute threshold separates signal from noise at any
k. X21 replaces the include rule with a RELATIVE threshold (a literal is
included iff its counter >= max(2, ceil(0.5 x the clause's own max
counter))) and runs M = 4 clauses over a deterministic sha256 mod-M
partition of the stream, voting: +1 if any clause fires; -1 only if the
max violated-literal counter over ALL clauses >= T_CONF; else refuse.

Bars are copied here verbatim from derivation 54.3 so the run cannot
negotiate them. Population is imported from the X20 runner itself
(make_stream / make_heldout / hidden_rule), so 54.2's "IDENTICAL to X20's"
is structural, not a copy that could drift.

Bars (derivation.md 54.3, verbatim):
    X21-1  wrong 0: no confident misclassification on any held-out vector,
           any checkpoint; refusals allowed, counted, emitted null.
    X21-2  generalization: mean held-out accuracy at k=1000 >= 0.90.
    X21-3  FIXED-STATE: spec bytes = 128 at every checkpoint, 0 growth.
    X21-4  0 clay bytes at rest: digest H0 after every erase; clay fixed
           131,072 B; state round-trips bit-identically.
    X21-5  undo: erasing the state shapes returns the digest to H0.
    X21-6  learning is real: k=1000 accuracy exceeds k=10 by >= 0.30.
    X21-7  GATE-RUNNING MUTATION: re-run with the RELATIVE threshold
           replaced by X20's absolute T_INC=1 (every other line
           identical); k=1000 accuracy must DROP by >= 0.30 and/or wrong
           must become non-zero on some seed.
    X21-8  latency and bytes published beside every accuracy number.

Bars X21-1..X21-6 apply to the MAIN run; the mutation's numbers are
published and judged only by X21-7 (wrongs in the mutation are expected
there, never a X21-1 failure).

Run:
  .venv/Scripts/python.exe experiments/x21_clause_ensemble.py --smoke
  .venv/Scripts/python.exe experiments/x21_clause_ensemble.py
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

# population imported from the landed X20 runner: identical streams, identical
# held-out, by construction (54.2)
from x20_learn_probe import (  # noqa: E402
    N_BITS,
    CHECKPOINTS as X20_CHECKPOINTS,
    make_stream,
    make_heldout,
)

RESULT_PATH = os.path.join(RESULTS, "x21_clause_ensemble.json")
SMOKE_PATH = os.path.join(RESULTS, "x21_clause_ensemble_smoke.json")

# -- frozen design (derivation.md 54.1) --------------------------------------

M = 4                   # clauses (54.7: frozen, no sweep)
C_MAX = 16              # counter bound; updates beyond are REFUSED and counted
REL = 0.5               # relative include threshold (frozen from the 53.9 diag)
INC_FLOOR = 2           # absolute floor: included iff counter >= max(2, ceil(REL*max))
T_CONF = 12             # confident-negative threshold, carried from X20
T_INC_ABS = 1           # MUTATION ONLY: X20's absolute include rule (c > 1)

CHECKPOINTS = X20_CHECKPOINTS          # (0, 10, 100, 1000) -- identical ladder
HELDOUT_POS = 250
HELDOUT_NEG = 250
SEEDS = (1, 2, 3)

N_ROLES = 8
N_FILLERS = 1024
Z_DECODE = 5.5                        # landed decode default (clay.py)

STATE_SPEC_BYTES = M * 2 * N_BITS      # 128, constant at every checkpoint

BAR_TEXT = ("X21-1 wrong 0; X21-2 mean acc@1000 >= 0.90; X21-3 spec bytes 128 "
            "constant; X21-4 digest H0 + clay round-trip bit-identical; "
            "X21-5 erase returns H0; X21-6 k1000 - k10 >= 0.30; X21-7 mutation "
            "(relative -> absolute threshold) drops >= 0.30 and/or wrongs "
            "appear; X21-8 latency/bytes published")


def _seed_of(name: str) -> int:
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")


# -- deterministic clause partition (54.1) ------------------------------------

def clause_of(x: list[int]) -> int:
    """Which clause trains on example x: sha256 rank mod M, name-keyed.

    Ranking the VECTOR (not the stream position) makes the partition a
    property of example space -- stream order cannot move an example
    between clauses, same discipline as every other sha256-keyed draw here.
    """
    key = "x21:part:" + ",".join(str(b) for b in x)
    return _seed_of(key) % M


# -- one clause (X20's Arm A update family, relative include rule) -----------

class Clause:
    """32 bounded integer counters; update body = X20 winner's Arm A.

    The ONLY change from X20's arm is the include rule (relative threshold,
    54.1); the update family (Type I reinforce + pull-down, penalize
    satisfied included literals on negatives, refuse beyond +-C_MAX) is
    carried verbatim.
    """

    def __init__(self, mode: str):
        self.c = [0] * (2 * N_BITS)   # [0..15] ON-literals, [16..31] OFF
        self.mode = mode              # "relative" (main) | "absolute" (mutation)
        self.refused_updates = 0

    def included(self) -> set[int]:
        if self.mode == "absolute":
            return {i for i, c in enumerate(self.c) if c > T_INC_ABS}
        mx = max(self.c)
        thr = max(INC_FLOOR, math.ceil(REL * mx))
        return {i for i, c in enumerate(self.c) if c >= thr}

    @staticmethod
    def _sat(x: list[int]) -> set[int]:
        return ({i for i in range(N_BITS) if x[i] == 1}
                | {N_BITS + i for i in range(N_BITS) if x[i] == 0})

    def update(self, x: list[int], y: int) -> None:
        sat = self._sat(x)
        inc = self.included()
        if y == 1:
            for i in sat:
                if self.c[i] < C_MAX:
                    self.c[i] += 1
                else:
                    self.refused_updates += 1         # refused, not clamped
            for i in inc - sat:
                if self.c[i] > 0:
                    self.c[i] -= 1                     # pull clause over the positive
        else:
            for i in inc & sat:
                if self.c[i] > 0:
                    self.c[i] -= 1                     # push clause off the negative


class Ensemble:
    """M clauses over the frozen partition; refuse-first voting (54.1)."""

    def __init__(self, mode: str = "relative"):
        self.clauses = [Clause(mode) for _ in range(M)]

    def state_bytes(self) -> int:
        return STATE_SPEC_BYTES                 # 128, constant in k

    def fields(self) -> list[int]:
        out: list[int] = []
        for cl in self.clauses:
            out.extend(c + C_MAX for c in cl.c)   # 0..2*C_MAX into codebook
        return out

    def load_fields(self, fields: list[int]) -> None:
        for j, cl in enumerate(self.clauses):
            chunk = fields[j * (2 * N_BITS):(j + 1) * (2 * N_BITS)]
            cl.c = [f - C_MAX for f in chunk]

    def update(self, x: list[int], y: int) -> None:
        self.clauses[clause_of(x)].update(x, y)

    def predict(self, x: list[int]) -> int | None:
        sat = Clause._sat(x)
        for cl in self.clauses:                  # +1: ANY clause fires
            inc = cl.included()
            if inc and inc <= sat:
                return 1
        mv = 0                                   # -1: a HIGH counter violated
        for cl in self.clauses:
            inc = cl.included()
            for i in inc - sat:
                if cl.c[i] > mv:
                    mv = cl.c[i]
        if mv >= T_CONF:
            return -1
        return None                              # low-evidence miss: refuse


# -- clay round-trip of the learned state (X21-4 / X21-5) --------------------

_roles = None
_cb_T = None


def setup():
    global _roles, _cb_T
    if _roles is None:
        _roles = roles_vector("role:", N_ROLES)
        _cb_T = codebook("f:", N_FILLERS, transposed=True)


def roundtrip_state(ens: Ensemble, clay: Clay, seed: int, k: int,
                    mode: str) -> tuple[bool, list]:
    """Materialize all M clause counters as shapes, decode-verify, erase.

    128 fields = 16 shapes of 8 (54.1), key-namespaced per mode so the
    mutation run cannot collide with the main run's atoms.
    """
    fields = ens.fields()
    n_shapes = len(fields) // N_ROLES
    decoded: list[int] = []
    exact = True
    for j in range(n_shapes):
        chunk = fields[j * N_ROLES:(j + 1) * N_ROLES]
        key = atom(f"x21:{mode}:s{seed}:k{k}:sh{j}")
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


# -- one mode over one seed ---------------------------------------------------

def run_ensemble(mode: str, seed: int, cps: tuple, heldout: list) -> list[dict]:
    rows = []
    for k in cps:
        ens = Ensemble(mode)                # fresh per checkpoint: trained on
        upd_ms = 0.0                        # exactly k examples, 53.2 discipline
        n_upd = 0
        for x, y in (make_stream(seed, k) if k else []):
            t0 = time.perf_counter()
            ens.update(x, y)
            upd_ms += (time.perf_counter() - t0) * 1000.0
            n_upd += 1

        # clay round-trip of the CURRENT state, fresh clay, erase to H0
        h0 = Clay().digest()
        clay = Clay()
        rt_exact, decoded = roundtrip_state(ens, clay, seed, k, mode)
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


# -- gate ---------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    setup()
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    cps = (0, 10) if smoke else CHECKPOINTS

    # held-out identical to X20's: forbid the union of EVERY checkpoint stream
    for s in seeds:
        forbid: set = set()
        for k in cps:
            for x, _y in make_stream(s, k):
                forbid.add(tuple(x))
        heldout_cache[s] = make_heldout(s, forbid)

    label = "X21 smoke" if smoke else "X21 clause-ensemble probe"
    print(f"== {label} (seeds {seeds}, checkpoints {cps}, M={M}, REL={REL}) ==",
          flush=True)

    rows: list[dict] = []
    for seed in seeds:
        rows.extend(run_ensemble("relative", seed, cps, heldout_cache[seed]))
        print(f"   seed {seed} main done", flush=True)
    for seed in seeds:                       # X21-7 mutation, run to completion
        rows.extend(run_ensemble("absolute", seed, cps, heldout_cache[seed]))
        print(f"   seed {seed} mutation done", flush=True)

    main = [r for r in rows if r["mode"] == "relative"]
    mut = [r for r in rows if r["mode"] == "absolute"]

    def mean_acc(rs: list, k: int) -> float:
        vals = [r["accuracy"] for r in rs if r["k"] == k]
        return round(sum(vals) / len(vals), 5) if vals else 0.0

    last_k = max(cps)
    first_k = min(cps)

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

    x21_1 = wrong_total == 0
    x21_2 = (acc_1000 >= 0.90) if not smoke else True   # smoke has no k=1000
    x21_3 = spec_constant
    x21_4 = digest_all and roundtrip_all
    x21_5 = digest_all
    x21_6 = (gain >= 0.30) if 10 in cps else True

    # -- X21-7 mutation ------------------------------------------------------
    mut_acc_1000 = mean_acc(mut, last_k)
    mut_wrong = sum(r["wrong"] for r in mut)
    drop = round(acc_1000 - mut_acc_1000, 5)
    x21_7 = (drop >= 0.30) or (mut_wrong > 0)

    x21_8 = all("ms_per_classify" in r and "ms_per_update" in r
                for r in rows if r["k"] > 0)

    overall = all([x21_1, x21_2, x21_3, x21_4, x21_5, x21_6, x21_7, x21_8])
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "X21",
        "namespace": "goal_gates",
        "question": "does a clause ensemble with a RELATIVE include threshold "
                    "keep wrong 0 and reach >= 0.90 held-out accuracy on the "
                    "X20 population (the pre-registered fix for X20's 0.50 "
                    "ceiling)?",
        "bar": BAR_TEXT,
        "spec": "derivation.md section 54 (bars frozen 2026-10-17 before this "
                "runner existed)",
        "date": "2026-10-17",
        "design": {
            "m_clauses": M, "rel": REL, "inc_floor": INC_FLOOR,
            "t_conf": T_CONF, "c_max": C_MAX,
            "mutation_include_rule": f"counter > {T_INC_ABS} (X20 absolute)",
            "partition": "sha256('x21:part:' + vector) mod M, name-keyed",
            "checkpoints": list(cps), "heldout": HELDOUT_POS + HELDOUT_NEG,
            "population": "imported from experiments/x20_learn_probe.py "
                          "(identical streams and held-out by construction)",
            "disclosure": "simplified family probe per 54.1/54.6, not a full "
                          "published Tsetlin Machine",
        },
        "bars": {
            "X21_1_wrong0": x21_1, "X21_2_generalization": x21_2,
            "X21_3_fixed_state": x21_3, "X21_4_clay_discipline": x21_4,
            "X21_5_undo": x21_5, "X21_6_learning_real": x21_6,
            "X21_7_mutation_flips": x21_7, "X21_8_published": x21_8,
        },
        "k0_probe_emissions": k0_emissions,
        "main": {"acc_at_1000": acc_1000, "acc_at_10": acc_10,
                 "gain": gain, "wrong_total": wrong_total,
                 "refused_at_1000": sum(r["refused"] for r in main
                                        if r["k"] == last_k),
                 "state_spec_bytes": STATE_SPEC_BYTES},
        "mutation": {"acc_at_1000": mut_acc_1000, "wrong_total": mut_wrong,
                     "drop_vs_main": drop,
                     "bar": "drop >= 0.30 and/or wrong > 0"},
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
        led["goal_gates"]["X21"] = {
            "gate": "X21", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "checkpoints": list(cps),
            "wrong_total": wrong_total,
            "k0_probe_emissions": k0_emissions,
            "acc_at_1000": acc_1000, "acc_at_10": acc_10,
            "gain": gain,
            "refused_at_1000": result["main"]["refused_at_1000"],
            "state_spec_bytes": STATE_SPEC_BYTES,
            "mutation": result["mutation"],
            "digest_rest_H0": digest_all,
            "roundtrip_exact": roundtrip_all,
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nX21 {'PASS' if overall else 'FAIL'} - wrong {wrong_total} | "
          f"acc@{last_k} {acc_1000:.4f} (bar >= 0.90) | gain {gain:+.4f} "
          f"(bar >= 0.30) | k0 emissions {k0_emissions} | spec {STATE_SPEC_BYTES}B "
          f"const {spec_constant} | digest H0 {digest_all} | roundtrip "
          f"{roundtrip_all} | MUTATION acc@{last_k} {mut_acc_1000:.4f} "
          f"wrong {mut_wrong} drop {drop:+.4f} -> {'FLIPS' if x21_7 else 'SURVIVES'}",
          flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.X21 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
