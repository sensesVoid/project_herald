"""B0 -- block-code sparsity (clay.md section 6.4).

Pre-registration: the BAR lives in clay.md section 6.4 and the DESIGN is
frozen in derivation.md section 13 (2026-10-12), written BEFORE this file
existed. Bars are copied here verbatim so the run cannot negotiate them.

Gate: fixed blocks, binding by shift inside a block.

Bar (clay.md section 6.4, verbatim):
    capacity at least 1.3x dense at the same D. Otherwise drop it and
    record the negative result.
House rules on top: wrong must be 0 at every grid point; the exact-or-
refuse cap is measured on the full population at each N; no bar moves
after data. PASS = cap_block >= 1.3 x cap_dense on EVERY seed.

Design frozen in derivation.md section 13 (copied here):
    grid        N in {50, 75, 100, 125, 150, 200, 256, 300, 400}, both
                arms, same shape prefixes (shapes 0..N-1).
    shapes      content(i, 8, 1024, tag="b0-s{seed}"), roles role:0..7,
                codebook f:0..1023, D = 65,536.
    cap         largest grid N with all N shapes EXACT at z 6.5 and
                wrong 0 at that point; wrong must be 0 at EVERY point.
    seeds       1, 2, 3 (payload stream only).
    dense arm   M += key (x) sum_i role_i (x) filler_i, key =
                atom("b0-key:"+i); standard full-D activation.
    block arm   D = 64 fixed blocks of d = 1,024 coords; shape i written
                ONLY into block b_i = i mod 64, bound by a nonzero cyclic
                shift s_i (deterministic from the shape name); decode
                reads that block, unshifts by -s_i, scores the same 8
                fields against the SAME codebook over the full D.
    z           verdict at the headline 6.5, applied offline from one raw
                decode per grid point (z_thr=0 collection; D4-1/S0/B0
                house pattern) -- both arms score through the SAME
                chunked scorer, so only the binding differs.
    PASS        cap_block >= ceil(1.3 x cap_dense) on every seed. A FAIL
                is the negative result the bar invites: drop the scheme,
                annotate the box, change no bar.

Prediction stated before data (derivation.md section 13): ideal crosstalk
noise gives S/N = sqrt(D/N) for BOTH arms (block: signal d, noise
sqrt((N/64) d); dense: signal D, noise sqrt(N D)), so the null is EQUAL
capacity and the 1.3x bar can only come from second-order structure.

House pattern (s0_shard.py, context_gates.py): main() writes
results/b0_blockcode.json, updates the ledger under substrate_gates.B0,
prints, exits 0 on PASS / 1 on FAIL.

Run:
  .venv/Scripts/python.exe experiments/b0_blockcode.py --smoke    # seconds
  .venv/Scripts/python.exe experiments/b0_blockcode.py            # ~8 min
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

import torch  # noqa: E402

from paths import RESULTS, LEDGER, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    D,
    N_FILLERS,
    N_ROLES,
    Clay,
    _verdicts,
    atom,
    codebook,
    content,
    fields_to_vectors,
    roles_vector,
    _seed_of,
)

RESULT_PATH = os.path.join(RESULTS, "b0_blockcode.json")

# -- frozen constants (derivation.md section 13, copied verbatim) ------------
GRID = (50, 75, 100, 125, 150, 200, 256, 300, 400)
SEEDS = (1, 2, 3)
Z_VERDICT = 6.5
B_BLOCKS = 64
D_BLOCK = D // B_BLOCKS          # 1,024 = N_FILLERS by choice (section 13)
CAPACITY_RATIO_BAR = 1.3
CHUNK = 80                       # decode chunk: bounds peak RAM

BAR_TEXT = ("cap_block >= 1.3 x cap_dense at the same D, every seed "
            "(clay.md section 6.4); wrong 0 at every grid point")

# -- shared setup (built once) -----------------------------------------------
_roles = None
_cb_rows = None
_cb_T = None


def get_roles():
    global _roles
    if _roles is None:
        _roles = roles_vector("role:", N_ROLES)
    return _roles


def get_codebooks():
    global _cb_rows, _cb_T
    if _cb_rows is None:
        _cb_rows = codebook("f:", N_FILLERS)
        _cb_T = _cb_rows.T.contiguous()
    return _cb_rows, _cb_T


def shift_of(i: int) -> int:
    """Deterministic nonzero cyclic shift for shape i (frozen rule)."""
    return 1 + _seed_of(f"b0-shift:{i}") % (D_BLOCK - 1)


def score_activated(acts: list, roles_v, cb_T) -> list:
    """Batched raw-z scoring, shared by both arms (only binding differs)."""
    out = []
    for start in range(0, len(acts), CHUNK):
        batch = torch.stack(acts[start:start + CHUNK])               # (b, D)
        probes = (batch.unsqueeze(1) * roles_v.to(torch.int32))
        probes = probes.reshape(-1, D).to(torch.float32)
        scores = (probes @ cb_T) / D
        out.extend(_verdicts(scores, z_thr=0.0))
    n = roles_v.shape[0]
    return [out[i * n:(i + 1) * n] for i in range(len(acts))]


def classify_offline(reported, truth: list[int], thr: float = Z_VERDICT) -> str:
    """exact / refused / wrong from raw z; a partially refused read is a
    refusal, never a wrong (clay.md rule 2)."""
    for _, _, z in reported:
        if z < thr:
            return "refused"
    idx = [j for j, _, _ in reported]
    return "exact" if idx == list(truth) else "wrong"


# -- arms --------------------------------------------------------------------

def run_dense_point(n: int, seed: int, keys, roles_v, cb_rows, cb_T) -> dict:
    clay = Clay()
    for i in range(n):
        truth = content(i, N_ROLES, N_FILLERS, tag=f"b0-s{seed}")
        fillers = fields_to_vectors(cb_rows, truth, n_entries=N_FILLERS)
        clay.write(keys[i], roles_v, fillers)          # standard dense write
    m_int32 = clay.M.to(torch.int32)
    acts = [m_int32 * k.to(torch.int32) for k in keys[:n]]
    return tally(acts, seed, n, cb_T, roles_v)


def run_block_point(n: int, seed: int, roles_v, cb_rows, cb_T) -> dict:
    clay = Clay()
    for i in range(n):
        truth = content(i, N_ROLES, N_FILLERS, tag=f"b0-s{seed}")
        fillers = fields_to_vectors(cb_rows, truth, n_entries=N_FILLERS)
        shape = Clay._project(roles_v, fillers)        # (D,) int32
        b = i % B_BLOCKS
        s = b * D_BLOCK
        vec = torch.roll(shape[s:s + D_BLOCK], shifts=shift_of(i))
        clay.M[s:s + D_BLOCK] = (clay.M[s:s + D_BLOCK].to(torch.int32)
                                 + vec).to(clay.M.dtype)
    acts = []
    for i in range(n):
        b = i % B_BLOCKS
        s = b * D_BLOCK
        x = torch.zeros(D, dtype=torch.int32)
        x[s:s + D_BLOCK] = torch.roll(clay.M[s:s + D_BLOCK].to(torch.int32),
                                      shifts=-shift_of(i))
        acts.append(x)
    return tally(acts, seed, n, cb_T, roles_v)


def tally(acts, seed: int, n: int, cb_T, roles_v) -> dict:
    reported = score_activated(acts, roles_v, cb_T)
    counts = {"exact": 0, "refused": 0, "wrong": 0}
    for i in range(n):
        truth = content(i, N_ROLES, N_FILLERS, tag=f"b0-s{seed}")
        counts[classify_offline(reported[i], truth)] += 1
    counts["N"] = n
    return counts


# -- run ---------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    t_start = time.perf_counter()
    grid = (50,) if smoke else GRID
    seeds = (1,) if smoke else SEEDS
    label = "B0 smoke" if smoke else "B0 block-code sparsity"
    print(f"== {label} (grid {grid}, seeds {seeds}) ==", flush=True)

    roles_v = get_roles()
    cb_rows, cb_T = get_codebooks()

    rows = []
    seed_summary = []
    for seed in seeds:
        keys = [atom(f"b0-key:{i}") for i in range(max(grid))]
        for n in grid:
            t0 = time.perf_counter()
            d_row = run_dense_point(n, seed, keys, roles_v, cb_rows, cb_T)
            b_row = run_block_point(n, seed, roles_v, cb_rows, cb_T)
            dt = time.perf_counter() - t0
            rows.append({"seed": seed, "arm": "dense", **d_row})
            rows.append({"seed": seed, "arm": "block", **b_row})
            print(f"   seed {seed} N={n}: dense exact {d_row['exact']} "
                  f"refused {d_row['refused']} wrong {d_row['wrong']} | "
                  f"block exact {b_row['exact']} "
                  f"refused {b_row['refused']} wrong {b_row['wrong']} "
                  f"({dt:.0f}s)", flush=True)

        def cap(arm):
            ok_rows = [r["N"] for r in rows
                       if r["seed"] == seed and r["arm"] == arm
                       and r["exact"] == r["N"] and r["wrong"] == 0]
            return max(ok_rows) if ok_rows else 0

        cap_dense = cap("dense")
        cap_block = cap("block")
        needed = math.ceil(CAPACITY_RATIO_BAR * cap_dense)
        wrong_any = sum(r["wrong"] for r in rows if r["seed"] == seed)
        seed_pass = cap_block >= needed and wrong_any == 0
        seed_summary.append({
            "seed": seed,
            "cap_dense": cap_dense,
            "cap_block": cap_block,
            "needed_block": needed,
            "ratio": round(cap_block / cap_dense, 3) if cap_dense else None,
            "wrong_any_grid_point": wrong_any,
            "PASS": seed_pass,
        })
        print(f"   seed {seed}: cap dense {cap_dense} -> block {cap_block} "
              f"(need >= {needed}) {'PASS' if seed_pass else 'FAIL'}",
              flush=True)

    overall = all(s["PASS"] for s in seed_summary)
    elapsed = time.perf_counter() - t_start

    result = {
        "gate": "B0",
        "namespace": "substrate_gates",
        "question": "does fixed-block shift binding raise capacity at least "
                    "1.3x over dense binding at the same D?",
        "bar": BAR_TEXT,
        "spec": "clay.md section 6.4 (bar) + derivation.md section 13 "
                "(design, frozen 2026-10-12 before this runner existed)",
        "date": "2026-10-12",
        "design": {
            "grid": list(grid),
            "blocks": B_BLOCKS,
            "block_dims": D_BLOCK,
            "z_verdict": Z_VERDICT,
            "note": "both arms score through the same chunked scorer; only "
                    "the binding differs (section 13)",
        },
        "rows": rows,
        "seeds": seed_summary,
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__,
                "D": D},
    }

    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("substrate_gates", {})
        led["substrate_gates"]["B0"] = {
            "gate": "B0",
            "namespace": "substrate_gates",
            "question": result["question"],
            "bar": BAR_TEXT,
            "seeds": len(seeds),
            "caps_dense": [s["cap_dense"] for s in seed_summary],
            "caps_block": [s["cap_block"] for s in seed_summary],
            "ratios": [s["ratio"] for s in seed_summary],
            "wrong_total": sum(s["wrong_any_grid_point"]
                               for s in seed_summary),
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nB0 {'PASS' if overall else 'FAIL'} - "
          + " · ".join(f"s{s['seed']} dense {s['cap_dense']} "
                       f"block {s['cap_block']} ratio {s['ratio']}"
                       for s in seed_summary))
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger substrate_gates.B0 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
