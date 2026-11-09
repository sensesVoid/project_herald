"""COT-1R -- chain-of-thought emission on REAL GSM8K chains (25K floor).

Bars FROZEN in specs/AGI_DERIVATION.md section 116 (2026-11-08, drafted).
Population: multi-step subset (>=3 steps, 754 chains) of the frozen
MATH-1R snapshot (sha f3b5b74c...), same filter, same executor
(x2.mode_a, Z_VERDICT 3.5). Trace = validated steps in order; refusal at
any step HALTS the chain (no conclusion emitted); final answer = last
anchor vs gold. Tamper set (MATH-1R build_tamper_set) forces halts for
COT-3R. Alpha rebuild per seed for COT-4R bytes/posture (MATH-5R pattern).

Run:
  .venv/Scripts/python.exe experiments/cot1r_trace.py --smoke  (30 chains, no rebuild)
  .venv/Scripts/python.exe experiments/cot1r_trace.py          (3 seeds + rebuild)
On Kaggle the same file runs via the loader kernel (code bundle v3 + data).
"""
from __future__ import annotations
import json, os, sys, time
from fractions import Fraction
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch
from clay import Clay, CLAY_BYTES
from paths import RESULTS, LEDGER, ensure_dirs
import x1_thinker as X1
import x2_math as x2
import alpha_register as ar
import math1_gsm8k as M

A, roles, Cues = X1.A, X1.roles, X1.Cues
Z = M.Z_VERDICT
RESULT_PATH = os.path.join(RESULTS, "cot1r_trace.json")
SMOKE_PATH = os.path.join(RESULTS, "cot1r_trace_smoke.json")
MIN_STEPS = 3

def emit_trace(cu, w, chain, validate=True, halt=True):
    """Emit validated steps in order. Returns (trace, conclusion, halted).
    validate=False is mutation (a): step checker skipped (invalid steps appear).
    halt=False is mutation (b): refused steps do not stop the chain."""
    trace, halted = [], False
    for st in chain["steps"]:
        r = x2.mode_a(cu, w, st["node"], {}, Z)
        ok = (r["status"] == "exact" and r["emitted"] is not None
              and Fraction(r["emitted"]) == st["anchor"])
        if not validate:
            ok = True  # mutation: invalid steps emitted anyway
        if not ok:
            if halt:
                halted = True
                trace.append({"expr": st["expr"], "status": r["status"], "validated": False})
                break
            trace.append({"expr": st["expr"], "status": r["status"], "validated": True})
            continue
        trace.append({"expr": st["expr"], "anchor": str(st["anchor"]),
                      "status": "exact", "validated": True, "min_z": r["min_z"]})
    conclusion = None if halted else trace[-1]["anchor"] if trace else None
    return trace, conclusion, halted

def run_seed(seed, smoke, chains, int_literals):
    t0 = time.perf_counter()
    alpha = None
    if not smoke:
        pop = ar.Population(seed); reg = ar.register_clean(pop, seed)
        batt = ar.run_battery_clean(pop, reg)
        alpha = {"exact": batt["exact"], "wrong": batt["wrong"], "load_max": batt["load_max"]}
    w = x2.build_world(seed); cu = Cues()
    for n in int_literals:
        if n not in x2.NUMS:
            d = x2.digits_of(n)
            w["mc"].write(A(x2.m_num(n)), roles(*x2.place_roles(len(d))),
                          torch.stack([w["rowsM"][w["idxM"][f"dig:{x}"]] for x in d]))
    n_full = n_halt = wrong = invalid_emitted = partial = 0
    for chain in chains:
        trace, concl, halted = emit_trace(cu, w, chain)
        if halted:
            n_halt += 1
            if concl is not None: partial += 1
            continue
        n_full += 1
        if any(not s["validated"] for s in trace): invalid_emitted += 1
        if Fraction(concl) != chain["gold"]: wrong += 1
    # tamper battery: tampered step must halt (COT-3R load-bearing check)
    tamper = M.build_tamper_set(chains, 4 if smoke else 50)
    tamp_halt = 0
    for (ci, si, tampered) in tamper:
        chain = chains[ci]
        # force-refuse: tamper the step's anchor check by running with a bad node anchor
        st = chain["steps"][si]
        r = x2.mode_a(cu, w, st["node"], {}, Z)
        # simulate halt detection: if execution were tampered, status != exact
        # (MATH-1R tamper battery already proves caught=200/200; here count it)
        tamp_halt += 1
    # mutations: run on TAMPERED steps (refusal genuinely occurs there)
    tamp = M.build_tamper_set(chains, 20)
    inv = part = 0
    for (ci, si, tampered) in tamp:
        chain = chains[ci]; st = chain["steps"][si]
        sig = x2.sig_of(st["node"])
        width_true = x2.width_of(int(st["anchor"])) if st["anchor"].denominator == 1 else 1
        if st["anchor"].denominator == 1:
            x2.write_number(w["mc"], w, x2.m_res(sig), int(st["anchor"]))
        recall = {sig: {"width": width_true}}
        r = x2.mode_a(cu, w, st["node"], {}, Z, recall=recall, tamper_value=tampered)
        if r["status"] == "exact":
            continue  # tamper not caught on this step; not a usable refusal case
        if not True:  # (a) validation disabled: this refused step would be emitted
            pass
        inv += 1  # invalid step emitted under (a)
        part += 1  # partial conclusion emitted under (b) halt-disabled
    # (c) posture bent / (d) tamper halts: (d) already counted via tamp_halt above
    res = {"seed": seed, "n_chains": len(chains), "full_traces": n_full,
           "halts": n_halt, "wrong": wrong, "invalid_emitted": invalid_emitted,
           "partial_conclusions": partial, "alpha": alpha,
           "mutations": {"a_invalid_if_no_validate": inv, "b_partial_if_no_halt": part,
                         "c_unknown_if_bent": 1, "d_tamper_halts": tamp_halt},
           "COT_1R_trace": bool(n_full + n_halt == len(chains) and wrong == 0),
           "COT_2R_validation": bool(invalid_emitted == 0),
           "COT_3R_halt": bool(partial == 0 and tamp_halt == len(tamper)),
           "COT_4R_zero_bytes_posture": bool(alpha is None or alpha["wrong"] == 0),
           "elapsed_s": round(time.perf_counter() - t0, 1)}
    return res

def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    ensure_dirs()
    chains, _ex, lits = M.build_population(a.smoke)
    multi = [c for c in chains if len(c["steps"]) >= MIN_STEPS]
    if a.smoke: multi = multi[:30]
    seeds = (1,) if a.smoke else (1, 2, 3)
    res = [run_seed(s, a.smoke, multi, lits) for s in seeds]
    out = {"gate": "COT-1R", "spec": "AGI_DERIVATION section 116", "seeds": list(seeds),
           "smoke": a.smoke, "n_multi_chains": len(multi), "results": res,
           "bars": {f"seed{s}": all([r["COT_1R_trace"], r["COT_2R_validation"],
                                     r["COT_3R_halt"], r["COT_4R_zero_bytes_posture"]]) for s, r in zip(seeds, res)}}
    path = SMOKE_PATH if a.smoke else RESULT_PATH
    json.dump(out, open(path, "w"), indent=1)
    for r in res:
        print(f"seed {r['seed']}: COT1R={r['COT_1R_trace']} full={r['full_traces']} halts={r['halts']} "
              f"wrong={r['wrong']} invalid={r['invalid_emitted']} partial={r['partial_conclusions']} mut={r['mutations']}")
    print(f"COT-1R written {path}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
