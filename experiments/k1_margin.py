"""K1 -- margin (clay.md section 6.4).

Pre-registration: the BAR lives in clay.md section 6.4 and the DESIGN is
frozen in derivation.md section 16 (2026-10-12), written BEFORE this file
existed. Bars are copied here verbatim so the run cannot negotiate them.

Gate: The T5 noise z was 4.73 against 5.0.

Bar (clay.md section 6.4, verbatim):
    z threshold of at least 5.5 with the same cap, or the trade-off
    documented.
Concretely (section 16): at z 5.5, cap >= cap at 5.0 on EVERY seed (no
capacity cost) AND wrong at 5.5 = 0; the full trade-off table is
published either way, with the headline 6.5 row included.

Design frozen in derivation.md section 16 (copied here):
    data        the T3 collect-once cache .artifacts/t3_stats_s{1..8}.json
                (8 seeds x 14 loads, stored-field and unwritten-key field
                z records, collected 2026-10-06). Offline re-evaluation
                only: nothing is re-decoded (the collect-once law).
    evaluation  thresholds {5.0, 5.5, 6.5}; per seed and threshold: max
                unwritten z (noise ceiling), false accepts (unwritten
                fields with z >= threshold, all loads), wrong (stored
                fields accepted with a wrong argmax), cap = largest load
                whose stored shapes are all exact. Truth reconstructed
                from content(index, 8, 1024, tag="t3:s{seed}") exactly as
                gates.py T3 wrote it.
    seeds       8 (PLAN section 4: 8+ seeds for any max-of-noise
                statistic). Loads above 200 are T3-sampled (60 shapes);
                cap determination is full-population below that and the
                sampled flag is carried through.

House pattern: main() writes results/k1_margin.json, updates the ledger
under substrate_gates.K1, prints, exits 0 on PASS / 1 on FAIL.

Run:
  .venv/Scripts/python.exe experiments/k1_margin.py    # seconds (offline)
"""

from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from paths import ARTIFACTS, RESULTS, LEDGER, ensure_dirs  # noqa: E402
from clay import N_FILLERS, N_ROLES, content  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "k1_margin.json")

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
THRESHOLDS = (5.0, 5.5, 6.5)
T3_TAG = "t3:s{seed}"

BAR_TEXT = ("z threshold of at least 5.5 with the same cap (cap@5.5 >= "
            "cap@5.0 every seed, wrong@5.5 = 0), or the trade-off "
            "documented (clay.md section 6.4)")


def truth_of(seed: int, index: int) -> list[int]:
    return content(index, N_ROLES, N_FILLERS, tag=T3_TAG.format(seed=seed))


def evaluate_seed(seed: int, thr: float) -> dict:
    path = os.path.join(ARTIFACTS, f"t3_stats_s{seed}.json")
    with open(path, encoding="utf-8") as fh:
        records = json.load(fh)

    cap = 0
    wrong = 0
    exact_by_load = {}
    max_noise_z = 0.0
    fa = 0
    for rec in records:
        load = rec["load"]
        indices = rec["indices"]
        stored = rec["stored"]
        assert len(stored) == len(indices) * N_ROLES, "cache shape mismatch"

        exact = 0
        for j, idx in enumerate(indices):
            rows = stored[j * N_ROLES:(j + 1) * N_ROLES]
            truth = truth_of(seed, idx)
            if any(r["z"] < thr for r in rows):
                continue                    # refused
            if all(r["arg"] == t for r, t in zip(rows, truth)):
                exact += 1
                if rec.get("sampled"):
                    pass
            else:
                wrong += 1
        exact_by_load[load] = (exact, len(indices), bool(rec.get("sampled")))
        if exact == len(indices):
            cap = max(cap, load)

        for r in rec["unwritten"]:
            if r["z"] > max_noise_z:
                max_noise_z = r["z"]
            if r["z"] >= thr:
                fa += 1

    return {"cap": cap, "wrong": wrong, "fa": fa,
            "max_noise_z": round(max_noise_z, 4),
            "exact_by_load": {str(k): v for k, v in exact_by_load.items()}}


def run() -> int:
    ensure_dirs()
    t0 = time.perf_counter()
    print("== K1 margin (offline re-evaluation of the T3 z-cache) ==",
          flush=True)

    per_seed = []
    for seed in SEEDS:
        row = {"seed": seed}
        for thr in THRESHOLDS:
            r = evaluate_seed(seed, thr)
            row[f"cap@{thr}"] = r["cap"]
            row[f"wrong@{thr}"] = r["wrong"]
            row[f"fa@{thr}"] = r["fa"]
            row[f"max_noise_z" if thr == THRESHOLDS[0]
                else f"max_noise_z@{thr}"] = r["max_noise_z"]
        row["no_cap_cost_55"] = row["cap@5.5"] >= row["cap@5.0"]
        row["PASS"] = (row["no_cap_cost_55"] and row["wrong@5.5"] == 0)
        per_seed.append(row)
        print(f"   seed {seed}: cap 5.0/5.5/6.5 = {row['cap@5.0']}/"
              f"{row['cap@5.5']}/{row['cap@6.5']} · FA {row['fa@5.0']}/"
              f"{row['fa@5.5']}/{row['fa@6.5']} · wrong "
              f"{row['wrong@5.0']}/{row['wrong@5.5']}/{row['wrong@6.5']} · "
              f"noise z max {row['max_noise_z']} "
              f"{'PASS' if row['PASS'] else 'FAIL'}", flush=True)

    overall = all(r["PASS"] for r in per_seed)
    noise_ceiling = max(r["max_noise_z"] for r in per_seed)

    tradeoff = []
    for thr in THRESHOLDS:
        tradeoff.append({
            "threshold": thr,
            "caps": [r[f"cap@{thr}"] for r in per_seed],
            "false_accepts_total": sum(r[f"fa@{thr}"] for r in per_seed),
            "wrong_total": sum(r[f"wrong@{thr}"] for r in per_seed),
        })

    elapsed = time.perf_counter() - t0
    result = {
        "gate": "K1",
        "namespace": "substrate_gates",
        "question": "does raising the noise z threshold to >= 5.5 cost any "
                    "capacity, and what is the trade-off?",
        "bar": BAR_TEXT,
        "spec": "clay.md section 6.4 (bar) + derivation.md section 16 "
                "(design, frozen 2026-10-12 before this runner existed)",
        "date": "2026-10-12",
        "data": ".artifacts/t3_stats_s{1..8}.json (T3 collect-once cache; "
                "offline re-evaluation, nothing re-decoded)",
        "noise_ceiling_over_8_seeds": noise_ceiling,
        "tradeoff_table": tradeoff,
        "seeds": per_seed,
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
    }

    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    with open(LEDGER, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("substrate_gates", {})
    led["substrate_gates"]["K1"] = {
        "gate": "K1",
        "namespace": "substrate_gates",
        "question": result["question"],
        "bar": BAR_TEXT,
        "seeds": len(SEEDS),
        "noise_ceiling_8_seeds": noise_ceiling,
        "caps_5.0": [r["cap@5.0"] for r in per_seed],
        "caps_5.5": [r["cap@5.5"] for r in per_seed],
        "caps_6.5": [r["cap@6.5"] for r in per_seed],
        "fa_5.5_total": sum(r["fa@5.5"] for r in per_seed),
        "wrong_5.5_total": sum(r["wrong@5.5"] for r in per_seed),
        "PASS": overall,
    }
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    print(f"\nK1 {'PASS' if overall else 'FAIL'} - noise ceiling "
          f"{noise_ceiling} over 8 seeds; caps@5.5 "
          f"{[r['cap@5.5'] for r in per_seed]} vs caps@5.0 "
          f"{[r['cap@5.0'] for r in per_seed]}")
    print(f"wrote {RESULT_PATH} and ledger substrate_gates.K1 "
          f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run()


if __name__ == "__main__":
    sys.exit(main())
