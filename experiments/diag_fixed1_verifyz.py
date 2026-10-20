"""DIAGNOSTIC (not a gate): FIXED-1's ACCEPT-side z distribution.

Evidence for §71's recalibrated bars (owner ruling R1, 2026-10-20:
"order §71 recalibration"). §70's refusal-side distribution is already
measured (.artifacts/diag_fixed1_residue.json: evicted max z 5.0214,
0/960 >= 5.5, retained floor 11.8901 at load-32, never max 4.8902);
this script measures the MISSING side: every WRITE-VERIFY decode's min-z
over its 8 fields at its gate-time load (learn writes at loads 1..64,
relearn writes at loads 33..64), so §71 can freeze an accept bar that
rests on measurement rather than on T3's cap reference.

Replays the gate's exact dom-clay sequence via imported draws from
fixed1 (decode verifications are READS -- they do not alter the
superposition, so state matches the gate bit-for-bit).

Output: .artifacts/diag_fixed1_verifyz.json (no ledger entry).
Run:
  .venv/Scripts/python.exe experiments/diag_fixed1_verifyz.py
"""
from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from clay import Clay, fields_to_vectors, roles_vector, codebook  # noqa
import fixed1 as F1  # noqa: E402


def minz(rep) -> float:
    zs = [z for i, _, z in rep if i is not None]
    return float(min(zs)) if zs else 0.0


def maxz(rep) -> float:
    zs = [z for _, _, z in rep if z is not None]
    return float(max(zs)) if zs else 0.0


def pct(sorted_vals: list[float], p: float) -> float:
    return sorted_vals[min(len(sorted_vals) - 1, int(p * len(sorted_vals)))]


def main() -> int:
    t0 = time.perf_counter()
    roles = roles_vector("fx1r:", 8)
    cb = codebook("fx1v:", F1.N_VOCAB, transposed=True)

    verify: list[float] = []      # every write-verify min-z (accept side)
    retained: list[float] = []    # retained check min-z at load-32
    evicted: list[float] = []     # evicted probe max-z post-erase
    never: list[float] = []       # never-written max-z at load-64
    verify_meta_bad: list[dict] = []

    for seed in F1.SEEDS:
        dom = Clay()
        for w in range(F1.WAVES):
            names = [F1.name_of(seed, w, i) for i in range(F1.WAVE)]
            for nm in names:                      # LEARN + verify
                dom.write(F1.key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
                rep = dom.decode(F1.key_atom(nm), roles, cb,
                                 z_thr=F1.Z_RES, transposed=True)
                mz = minz(rep)
                verify.append(mz)
                if any(i != r for (i, _, _), r in zip(rep,
                                                      F1.row_of(nm))):
                    verify_meta_bad.append({"seed": seed, "wave": w,
                                            "name": nm, "min_z": mz})
            for j in range(5):                     # never at LOAD-64
                nm = f"fx1:s{seed}:probez{w}{j}"
                rep = dom.decode(F1.key_atom(nm), roles, cb,
                                 z_thr=F1.Z_RES, transposed=True)
                never.append(maxz(rep))
            order = sorted(range(F1.WAVE),
                           key=lambda i: F1.draw64(seed, "evict", w, i))
            evict_idx = set(order[:F1.EVICT])
            evict_names = [names[i] for i in sorted(evict_idx)]
            retain_names = [names[i] for i in range(F1.WAVE)
                            if i not in evict_idx]
            for nm in evict_names:
                dom.erase(F1.key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
            for nm in retain_names:               # retained at load-32
                rep = dom.decode(F1.key_atom(nm), roles, cb,
                                 z_thr=F1.Z_RES, transposed=True)
                retained.append(minz(rep))
            for nm in evict_names:                # evicted post-erase
                rep = dom.decode(F1.key_atom(nm), roles, cb,
                                 z_thr=F1.Z_RES, transposed=True)
                evicted.append(maxz(rep))
            for i in sorted(evict_idx):           # RELEARN + verify
                nm = names[i]
                dom.write(F1.key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
                rep = dom.decode(F1.key_atom(nm), roles, cb,
                                 z_thr=F1.Z_RES, transposed=True)
                verify.append(minz(rep))
            for nm in names:                      # CLEAR
                dom.erase(F1.key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
        print(f"   seed {seed} done ({len(verify)} verify decodes)",
              flush=True)

    vs = sorted(verify)
    rs = sorted(retained)
    es = sorted(evicted)
    ns = sorted(never)
    summary = {
        "gate": "FIXED1-DIAG-VERIFY (no bar, no ledger)",
        "n_verify": len(vs), "verify_min": vs[0],
        "verify_p01": pct(vs, 0.01), "verify_p50": pct(vs, 0.50),
        "verify_below_6_5": sum(1 for z in vs if z < 6.5),
        "verify_below_5_5": sum(1 for z in vs if z < 5.5),
        "verify_below_5_0": sum(1 for z in vs if z < 5.0),
        "n_retained": len(rs), "retained_min": rs[0],
        "retained_below_6_5": sum(1 for z in rs if z < 6.5),
        "n_evicted": len(es), "evicted_max": es[-1],
        "evicted_ge_5_0": sum(1 for z in es if z >= 5.0),
        "evicted_ge_6_5": sum(1 for z in es if z >= 6.5),
        "n_never": len(ns), "never_max": ns[-1],
        "never_ge_6_5": sum(1 for z in ns if z >= 6.5),
        "wrong_idx_decodes": len(verify_meta_bad),
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }
    out = os.path.join(ROOT, ".artifacts", "diag_fixed1_verifyz.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"summary": summary,
                   "verify_min_z": vs,
                   "retained_min_z": rs,
                   "evicted_max_z": es,
                   "never_max_z": ns,
                   "wrong_idx": verify_meta_bad}, fh, indent=1)
    print(json.dumps(summary, indent=1))
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
