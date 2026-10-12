"""K2 -- ternary readout (clay.md section 6.4).

Pre-registration: the BAR lives in clay.md section 6.4 and the DESIGN is
frozen in derivation.md section 16 (2026-10-12), written BEFORE this file
existed. Bars are copied here verbatim so the run cannot negotiate them.

Gate: Ternary readout. Give it its own calibrated gate.

Bar (clay.md section 6.4, verbatim):
    exact-or-refuse at the same load as the integer readout, or document
    the loss and drop it.
Concretely (section 16): at the calibrated z (smallest grid z with
wrong = 0 AND unwritten-key FA <= 1%), cap_ternary >= 75 (the integer
readout cap, T3/K1-measured at the headline) on EVERY seed, wrong = 0.

Design frozen in derivation.md section 16 (copied here):
    readout     M3 = sign(M) elementwise (-1/0/+1, ties -> 0) replacing
                M before activation; everything else identical (key
                atoms, roles, codebook, z-only verdicts). This is clay.md
                5.3 item 9 with refusal switched ON.
    population  standard shapes tag "k2-s{seed}", seeds 1, 2, 3; loads
                {25, 50, 75, 100} bracketing the integer cap 75.
    calibration z grid {4.5, 5.0, 5.5, 6.0, 6.5}; operating point =
                smallest grid z with wrong = 0 AND unwritten-key FA
                <= 1% (G-R1 / G-R8 rule), evaluated offline from one raw
                decode per (seed, load) plus 200 never-written key
                probes per (seed, load).
    published   per-load stored-field z distributions (ternary signal
                cost), not barred.

House pattern: main() writes results/k2_ternary.json, updates the ledger
under substrate_gates.K2, prints, exits 0 on PASS / 1 on FAIL.

Run:
  .venv/Scripts/python.exe experiments/k2_ternary.py --smoke    # seconds
  .venv/Scripts/python.exe experiments/k2_ternary.py            # ~1 min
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
)

RESULT_PATH = os.path.join(RESULTS, "k2_ternary.json")

# -- frozen constants (derivation.md section 16, copied verbatim) ------------
LOADS = (25, 50, 75, 100)
SEEDS = (1, 2, 3)
Z_GRID = (4.5, 5.0, 5.5, 6.0, 6.5)
FA_BAR_PCT = 1.0                    # unwritten-key false accepts <= 1%
N_UNWRITTEN = 200
INTEGER_CAP = 75                    # T3/K1-measured cap at the headline z
CHUNK = 128

BAR_TEXT = ("exact-or-refuse at the same load as the integer readout "
            "(cap_ternary >= 75 at the calibrated z, wrong 0), or "
            "document the loss and drop it (clay.md section 6.4)")

_roles = None
_cb_T = None


def setup():
    global _roles, _cb_T
    if _roles is None:
        _roles = roles_vector("role:", N_ROLES)
        _cb_T = codebook("f:", N_FILLERS, transposed=True)


def score_acts(acts: list) -> list:
    out = []
    for start in range(0, len(acts), CHUNK):
        batch = torch.stack(acts[start:start + CHUNK])
        probes = (batch.unsqueeze(1) * _roles.to(torch.int32))
        probes = probes.reshape(-1, D).to(torch.float32)
        scores = (probes @ _cb_T) / D
        out.extend(_verdicts(scores, z_thr=0.0))
    n = N_ROLES
    return [out[i * n:(i + 1) * n] for i in range(len(acts))]


def collect_point(load: int, seed: int) -> dict:
    """One clay per (seed, load); raw-z records for stored + unwritten."""
    clay = Clay()
    for i in range(load):
        truth = content(i, N_ROLES, N_FILLERS, tag=f"k2-s{seed}")
        fillers = fields_to_vectors(_cb_T, truth, n_entries=N_FILLERS)
        clay.write(atom(f"k2-key:{i}"), _roles, fillers)

    m3 = torch.sign(clay.M.to(torch.int32)).to(torch.int32)   # -1/0/+1
    del clay

    stored_acts = [m3 * atom(f"k2-key:{i}").to(torch.int32)
                   for i in range(load)]
    stored = score_acts(stored_acts)

    unwritten_acts = [m3 * atom(f"k2-unw:{seed}:{i}").to(torch.int32)
                      for i in range(N_UNWRITTEN)]
    unwritten = score_acts(unwritten_acts)

    truth_cache = [content(i, N_ROLES, N_FILLERS, tag=f"k2-s{seed}")
                   for i in range(load)]
    return {"load": load, "stored": stored, "unwritten": unwritten,
            "truth": truth_cache}


def evaluate(point: dict, thr: float) -> dict:
    exact = refused = wrong = 0
    zs = []
    for reported, truth in zip(point["stored"], point["truth"]):
        for _, _, z in reported:
            zs.append(z)
        if any(z < thr for _, _, z in reported):
            refused += 1
        elif all(r[0] == t for r, t in zip(reported, truth)):
            exact += 1
        else:
            wrong += 1
    fa_fields = sum(1 for r in point["unwritten"] for _, _, z in r
                    if z >= thr)
    n_unw_fields = len(point["unwritten"]) * N_ROLES
    return {"exact": exact, "refused": refused, "wrong": wrong,
            "fa_fields": fa_fields,
            "fa_pct": round(100.0 * fa_fields / n_unw_fields, 4),
            "stored_z_median": round(statistics.median(zs), 3) if zs else None,
            "stored_z_min": round(min(zs), 3) if zs else None}


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    setup()
    t0 = time.perf_counter()
    loads = (25,) if smoke else LOADS
    seeds = (1,) if smoke else SEEDS
    label = "K2 smoke" if smoke else "K2 ternary readout"
    print(f"== {label} (loads {loads}, seeds {seeds}) ==", flush=True)

    points = []
    for seed in seeds:
        for load in loads:
            tt = time.perf_counter()
            points.append({"seed": seed, **collect_point(load, seed)})
            print(f"   collected seed {seed} load {load} "
                  f"({time.perf_counter() - tt:.0f}s)", flush=True)

    rows = []
    for p in points:
        for thr in Z_GRID:
            ev = evaluate(p, thr)
            rows.append({"seed": p["seed"], "load": p["load"], "z": thr,
                         **ev})

    # calibration: smallest grid z with wrong = 0 and FA <= 1%, pooled
    cal_z = None
    for thr in Z_GRID:
        sub = [r for r in rows if r["z"] == thr]
        if (sum(r["wrong"] for r in sub) == 0
                and max(r["fa_pct"] for r in sub) <= FA_BAR_PCT):
            cal_z = thr
            break

    per_seed = []
    for seed in seeds:
        sub = [r for r in rows if r["seed"] == seed and r["z"] == cal_z]
        cap = max((r["load"] for r in sub
                   if r["exact"] == r["load"] and r["wrong"] == 0),
                  default=0)
        wrong = sum(r["wrong"] for r in sub)
        seed_pass = cap >= INTEGER_CAP and wrong == 0
        per_seed.append({"seed": seed, "cap_ternary": cap, "wrong": wrong,
                         "PASS": seed_pass})
        print(f"   seed {seed} @z{cal_z}: cap {cap} (bar {INTEGER_CAP}) "
              f"wrong {wrong} {'PASS' if seed_pass else 'FAIL'}", flush=True)

    overall = cal_z is not None and all(s["PASS"] for s in per_seed)
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "K2",
        "namespace": "substrate_gates",
        "question": "does the ternary readout hold exact-or-refuse at the "
                    "integer readout's load, at its own calibrated z?",
        "bar": BAR_TEXT,
        "spec": "clay.md section 6.4 (bar) + derivation.md section 16 "
                "(design, frozen 2026-10-12 before this runner existed)",
        "date": "2026-10-12",
        "design": {
            "loads": list(loads), "z_grid": list(Z_GRID),
            "calibration": "smallest grid z with wrong 0 and FA <= 1% "
                           "(G-R1/G-R8 rule)",
            "integer_cap_reference": INTEGER_CAP,
        },
        "calibrated_z": cal_z,
        "rows": rows,
        "seeds": per_seed,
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
        led["substrate_gates"]["K2"] = {
            "gate": "K2",
            "namespace": "substrate_gates",
            "question": result["question"],
            "bar": BAR_TEXT,
            "seeds": len(seeds),
            "calibrated_z": cal_z,
            "caps_ternary": [s["cap_ternary"] for s in per_seed],
            "wrong_total": sum(s["wrong"] for s in per_seed),
            "integer_cap_reference": INTEGER_CAP,
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nK2 {'PASS' if overall else 'FAIL'} - calibrated z {cal_z}, "
          f"caps {[s['cap_ternary'] for s in per_seed]} vs integer "
          f"{INTEGER_CAP}")
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger substrate_gates.K2 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
