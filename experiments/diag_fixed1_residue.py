"""DIAGNOSTIC (not a gate): FIXED-1's residue refusal distribution.

Run-1 landed FAIL-as-measured on FS-5 (959/960 evicted probes refused at
z 5.0; one seed-3 accept; results/fixed1.json, ledger goal_gates.FIXED1
PASS=false -- NEVER re-graded, this script measures no bar). It replays
the gate's exact dom-clay sequence (imported draws from fixed1 -- same
names, rows, eviction picks, integer-exact writes/erases, no roundtrip or
file I/O touches dom, so the superposition state is bit-identical) and
records, for every evicted probe, the MAX z over its 8 decoded fields
after its exact erase -- plus retained min-z and never-written max-z at
the same loads. Evidence for any owner ruling on the refusal threshold
(G-R2 vehicle: a recalibrated bar arrives as its own pre-registration
using THIS run's refusal distribution).

Output: .artifacts/diag_fixed1_residue.json (no ledger entry).
Run:
  .venv/Scripts/python.exe experiments/diag_fixed1_residue.py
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
import x28_wirule as x28  # noqa: E402
import fixed1 as F1  # noqa: E402  (imported draws -- same population)

Z = F1.Z_RES


def main() -> int:
    t0 = time.perf_counter()
    roles = roles_vector("fx1r:", 8)
    cb = codebook("fx1v:", F1.N_VOCAB, transposed=True)

    evicted: list[dict] = []
    retained_z: list[float] = []
    never: list[dict] = []

    for seed in F1.SEEDS:
        dom = Clay()
        for w in range(F1.WAVES):
            names = [F1.name_of(seed, w, i) for i in range(F1.WAVE)]
            for nm in names:                       # LEARN (no verify)
                dom.write(F1.key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
            # never-written cross-talk at LOAD (64 resident)
            for j in range(5):
                nm = f"fx1:s{seed}:probe{w}{j}"
                rep = dom.decode(F1.key_atom(nm), roles, cb, z_thr=Z,
                                 transposed=True)
                maxz = max((z for _, _, z in rep if z is not None),
                           default=0.0)
                never.append({"seed": seed, "wave": w, "max_z":
                              round(float(maxz), 4),
                              "accepted": any(i is not None
                                              for i, _, _ in rep)})
            # EVICT sha-32 (same draw as the gate)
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
            # retained min-z (margin evidence) at load 32
            for nm in retain_names:
                rep = dom.decode(F1.key_atom(nm), roles, cb, z_thr=Z,
                                 transposed=True)
                zs = [z for i, _, z in rep if i is not None]
                retained_z.append(round(float(min(zs)), 4)
                                  if zs else 0.0)
            # evicted probe: max z over the 8 fields post-erase
            for nm in evict_names:
                rep = dom.decode(F1.key_atom(nm), roles, cb, z_thr=Z,
                                 transposed=True)
                maxz = max((z for _, _, z in rep if z is not None),
                           default=0.0)
                any_idx = any(i is not None for i, _, _ in rep)
                evicted.append({"seed": seed, "wave": w, "name": nm,
                                "max_z": round(float(maxz), 4),
                                "accepted_at_5_0": any_idx})
            # RELEARN + CLEAR (state must match the gate's sequence)
            for i in sorted(evict_idx):
                nm = names[i]
                dom.write(F1.key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
            for nm in names:
                dom.erase(F1.key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
        print(f"   seed {seed} done", flush=True)

    zs = sorted(e["max_z"] for e in evicted)
    accepts = [e for e in evicted if e["accepted_at_5_0"]]
    summary = {
        "gate": "FIXED1-DIAG (no bar, no ledger)",
        "what": "post-erase max-z over 8 decoded fields, evicted probes",
        "n_evicted": len(evicted), "n_accepted_at_5_0": len(accepts),
        "accepted": accepts,
        "max_z": zs[-1], "p99": zs[int(0.99 * len(zs))],
        "p50": zs[len(zs) // 2],
        "ge_5_0": sum(1 for z in zs if z >= 5.0),
        "ge_5_5": sum(1 for z in zs if z >= 5.5),
        "ge_6_5": sum(1 for z in zs if z >= 6.5),
        "retained_min_z_floor": min(retained_z),
        "retained_min_z_p50": sorted(retained_z)[len(retained_z) // 2],
        "never_max_z": max(n["max_z"] for n in never),
        "never_accepted": sum(1 for n in never if n["accepted"]),
        "n_never": len(never),
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }
    out = os.path.join(F1.ARTIFACTS if hasattr(F1, "ARTIFACTS")
                       else os.path.join(ROOT, ".artifacts"),
                       "diag_fixed1_residue.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"summary": summary, "evicted": evicted,
                   "never": never}, fh, indent=1)
    print(f"evicted {summary['n_evicted']} accepted@5.0 "
          f"{summary['n_accepted_at_5_0']} | max_z {summary['max_z']} "
          f"p99 {summary['p99']} | >=5.5 {summary['ge_5_5']} "
          f">=6.5 {summary['ge_6_5']} | retained floor "
          f"{summary['retained_min_z_floor']} | never max "
          f"{summary['never_max_z']} accept {summary['never_accepted']}/"
          f"{summary['n_never']} | {summary['elapsed_s']}s")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
