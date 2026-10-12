"""D0 -- scale with D (clay.md section 6.4).

Pre-registration: the BAR lives in clay.md section 6.4 and the DESIGN is
frozen in derivation.md section 15 (2026-10-12), written BEFORE this file
existed. Bars are copied here verbatim so the run cannot negotiate them.

Gate: repeat T3 at D = 131,072 and 262,144.

Bar (clay.md section 6.4, verbatim):
    cap within 15% of linear (about 2x and 4x).
Concretely (section 15, from T3's cap of 75 at D = 65,536 under the
headline z 6.5): cap_131k >= 128 and cap_262k >= 255, on EVERY seed.
House rules on top: wrong must be 0 at every grid point; caps are
measured on the full population at each N; no bar moves after data.

Design frozen in derivation.md section 15 (copied here):
    machinery   clay.py dimensions parameter end to end (atom, codebook,
                roles_vector, Clay); name-keyed seeds are D-agnostic by
                construction. Same 8-field shapes content(i, 8, 1024,
                tag="d0-s{seed}"), roles role:0..7, codebook f:0..1023
                generated at the gate D.
    grids       D = 131,072: N in {100, 125, 150, 175, 200};
                D = 262,144: N in {200, 250, 275, 300, 325, 350}.
    cap         largest grid N with all N shapes EXACT at z 6.5 and
                wrong 0 (full population at every point).
    seeds       1, 2, 3 (payload stream only).
    z           verdict at the headline 6.5, applied offline from one raw
                decode per grid point (z_thr=0 collection). Scoring uses
                the contiguous (D, n_entries) codebook path (clay.md
                5.3 item 2), chunked to bound RAM.
    PASS        both bars on every seed; a FAIL is published as measured.
Published, not barred: per-shape decode median at each D -- the first
data point on the bigger-D speed question of derivation section 10.7.

House pattern: main() writes results/d0_scale.json, updates the ledger
under substrate_gates.D0, prints, exits 0 on PASS / 1 on FAIL.

Run:
  .venv/Scripts/python.exe experiments/d0_scale.py --smoke    # ~1 min
  .venv/Scripts/python.exe experiments/d0_scale.py            # ~25 min
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

import torch  # noqa: E402

from paths import RESULTS, LEDGER, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    N_FILLERS,
    N_ROLES,
    Clay,
    _verdicts,
    atom,
    codebook,
    content,
    fields_to_vectors,
    roles_vector,
)

RESULT_PATH = os.path.join(RESULTS, "d0_scale.json")

# -- frozen constants (derivation.md section 15, copied verbatim) ------------
D_SMALL = 131_072
D_LARGE = 262_144
GRIDS = {D_SMALL: (100, 125, 150, 175, 200),
         D_LARGE: (200, 250, 275, 300, 325, 350)}
BARS = {D_SMALL: 128, D_LARGE: 255}      # ceil(0.85 x linear expectation)
SEEDS = (1, 2, 3)
Z_VERDICT = 6.5
REF_CAP_D65K = 75                        # T3 reference cap (handoff table)
PROBE_BUDGET_BYTES = 250_000_000         # chunk RAM bound (~250 MB)

BAR_TEXT = ("cap_131k >= 128 and cap_262k >= 255 (within 15% of linear "
            "from T3 cap 75 at D=65,536), every seed; wrong 0 at every "
            "grid point (clay.md section 6.4)")

_cache: dict = {}


def setup(d: int):
    """Roles + contiguous (D, n_entries) codebook at dimension d, cached."""
    if d not in _cache:
        t0 = time.perf_counter()
        roles = roles_vector("role:", N_ROLES, dimensions=d)
        cb_T = codebook("f:", N_FILLERS, dimensions=d, transposed=True)
        _cache[d] = (roles, cb_T)
        print(f"   setup D={d}: codebook in "
              f"{time.perf_counter() - t0:.1f}s", flush=True)
    return _cache[d]


def classify_offline(reported, truth, thr: float = Z_VERDICT) -> str:
    for _, _, z in reported:
        if z < thr:
            return "refused"
    idx = [j for j, _, _ in reported]
    return "exact" if idx == list(truth) else "wrong"


def run_point(n: int, d: int, seed: int) -> dict:
    roles_v, cb_T = setup(d)
    clay = Clay(dimensions=d)
    keys = [atom(f"d0-key:{i}", dimensions=d) for i in range(n)]
    for i in range(n):
        truth = content(i, N_ROLES, N_FILLERS, tag=f"d0-s{seed}")
        fillers = fields_to_vectors(cb_T, truth, n_entries=N_FILLERS)
        clay.write(keys[i], roles_v, fillers)

    chunk = max(2, int(PROBE_BUDGET_BYTES / (N_ROLES * d * 4)))
    m_int32 = clay.M.to(torch.int32)
    counts = {"exact": 0, "refused": 0, "wrong": 0}
    times_ms = []
    for start in range(0, n, chunk):
        batch = keys[start:start + chunk]
        t0 = time.perf_counter()
        acts = torch.stack([m_int32 * k.to(torch.int32) for k in batch])
        probes = (acts.unsqueeze(1) * roles_v.to(torch.int32))
        probes = probes.reshape(-1, d).to(torch.float32)
        scores = (probes @ cb_T) / d
        verdicts = _verdicts(scores, z_thr=0.0)
        times_ms.append((time.perf_counter() - t0) * 1000.0 / len(batch))
        for j, k in enumerate(batch):
            reported = verdicts[j * N_ROLES:(j + 1) * N_ROLES]
            truth = content(start + j, N_ROLES, N_FILLERS, tag=f"d0-s{seed}")
            counts[classify_offline(reported, truth)] += 1
    return {"N": n, **counts,
            "median_decode_ms_per_shape": round(statistics.median(times_ms), 2)}


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    t_start = time.perf_counter()
    grids = {d: (g[0],) for d, g in GRIDS.items()} if smoke else GRIDS
    seeds = (1,) if smoke else SEEDS
    label = "D0 smoke" if smoke else "D0 scale with D"
    print(f"== {label} (seeds {seeds}) ==", flush=True)

    rows = []
    seed_summary = []
    for seed in seeds:
        for d in sorted(grids):
            for n in grids[d]:
                t0 = time.perf_counter()
                r = run_point(n, d, seed)
                rows.append({"seed": seed, "D": d, **r})
                print(f"   seed {seed} D={d} N={n}: exact {r['exact']} "
                      f"refused {r['refused']} wrong {r['wrong']} "
                      f"({r['median_decode_ms_per_shape']} ms/shape, "
                      f"{time.perf_counter() - t0:.0f}s)", flush=True)

        caps = {}
        for d in sorted(grids):
            ok = [r["N"] for r in rows
                  if r["seed"] == seed and r["D"] == d
                  and r["exact"] == r["N"] and r["wrong"] == 0]
            caps[d] = max(ok) if ok else 0
        wrong_any = sum(r["wrong"] for r in rows if r["seed"] == seed)
        seed_pass = (caps[D_SMALL] >= BARS[D_SMALL]
                     and caps[D_LARGE] >= BARS[D_LARGE]
                     and wrong_any == 0)
        seed_summary.append({
            "seed": seed,
            "cap_131k": caps[D_SMALL],
            "cap_262k": caps[D_LARGE],
            "bar_131k": BARS[D_SMALL],
            "bar_262k": BARS[D_LARGE],
            "ratio_131k_vs_ref": round(caps[D_SMALL] / REF_CAP_D65K, 3),
            "ratio_262k_vs_ref": round(caps[D_LARGE] / REF_CAP_D65K, 3),
            "wrong_any_grid_point": wrong_any,
            "PASS": seed_pass,
        })
        print(f"   seed {seed}: cap 131k {caps[D_SMALL]} (bar "
              f"{BARS[D_SMALL]}) / cap 262k {caps[D_LARGE]} (bar "
              f"{BARS[D_LARGE]}) {'PASS' if seed_pass else 'FAIL'}",
              flush=True)

    overall = all(s["PASS"] for s in seed_summary)
    elapsed = time.perf_counter() - t_start

    result = {
        "gate": "D0",
        "namespace": "substrate_gates",
        "question": "does capacity scale linearly with D (2x and 4x at "
                    "131,072 and 262,144)?",
        "bar": BAR_TEXT,
        "spec": "clay.md section 6.4 (bar) + derivation.md section 15 "
                "(design, frozen 2026-10-12 before this runner existed)",
        "date": "2026-10-12",
        "design": {
            "grids": {str(d): list(g) for d, g in grids.items()},
            "reference_cap_d65k": REF_CAP_D65K,
            "z_verdict": Z_VERDICT,
        },
        "rows": rows,
        "seeds": seed_summary,
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }

    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("substrate_gates", {})
        led["substrate_gates"]["D0"] = {
            "gate": "D0",
            "namespace": "substrate_gates",
            "question": result["question"],
            "bar": BAR_TEXT,
            "seeds": len(seeds),
            "caps_131k": [s["cap_131k"] for s in seed_summary],
            "caps_262k": [s["cap_262k"] for s in seed_summary],
            "ratios_vs_ref": [s["ratio_262k_vs_ref"] for s in seed_summary],
            "wrong_total": sum(s["wrong_any_grid_point"]
                               for s in seed_summary),
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nD0 {'PASS' if overall else 'FAIL'} - "
          + " · ".join(f"s{s['seed']} 131k {s['cap_131k']} 262k "
                       f"{s['cap_262k']}" for s in seed_summary))
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger substrate_gates.D0 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
