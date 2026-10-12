"""G5 -- selective forgetting (goal.md section 7; PLAN section 3).

Pre-registration: the BAR lives in goal.md section 7 and the DESIGN is
frozen in derivation.md section 18 (2026-10-12), written BEFORE this file
existed. Bars are copied here verbatim so the run cannot negotiate them.

Bar (goal.md section 7, verbatim targets):
    after removing B: A >= 95%, C >= 95%, B below the false-positive
    threshold; forgetting_ratio = similarity(B_before)/similarity(B_after)
    with target >= 90% reduction (ratio <= 0.10).
Concrete PASS (section 18): every trial on every seed -- retained (A+C,
the other 74) >= 95% exact, B refused after erase, wrong 0, post-erase
digest bit-identical to a never-had-B reference clay, and
forgetting_ratio <= 0.10 (similarity = mean raw field score dot/D).

Design frozen in derivation.md section 18 (copied here):
    population  75 shapes (the exact-or-refuse cap at z 6.5), tag
                "g5-s{seed}", seeds 1, 2, 3.
    trials      50 per seed; trial t erases B = shape (t mod 75) -- a
                spread across the population; A + C = the other 74.
    procedure   fresh clay per trial: write 75, decode B (before),
                erase(B), digest, decode B (after), decode all 74
                retained; digest-compare against a reference clay that
                never had B written (T4/D4-1 bit-identity witness).
    similarity  mean raw field score dot/D (clay.md 5.1); z published
                alongside but the ratio bar is scored on scores.

House pattern: main() writes results/g5_forget.json, updates the ledger
under substrate_gates.G5, prints, exits 0 on PASS / 1 on FAIL.

Run:
  .venv/Scripts/python.exe experiments/g5_forget.py --smoke    # seconds
  .venv/Scripts/python.exe experiments/g5_forget.py            # ~3 min
"""

from __future__ import annotations

import json
import os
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
    atom,
    codebook,
    content,
    fields_to_vectors,
    roles_vector,
)

RESULT_PATH = os.path.join(RESULTS, "g5_forget.json")

# -- frozen constants (derivation.md section 18, copied verbatim) -----------
LOAD = 75                       # the exact-or-refuse cap at z 6.5
TRIALS = 50
SEEDS = (1, 2, 3)
Z_VERDICT = 6.5
RETAINED_BAR = 0.95             # A + C >= 95% exact
RATIO_BAR = 0.10                # >= 90% reduction in B's resonance

BAR_TEXT = ("retained (A+C) >= 95% exact, B below the FP threshold, "
            "forgetting_ratio <= 0.10 (>= 90% reduction), wrong 0, "
            "digest bit-identical after erase (goal.md section 7)")

_roles = None
_cb_T = None


def setup():
    global _roles, _cb_T
    if _roles is None:
        _roles = roles_vector("role:", N_ROLES)
        _cb_T = codebook("f:", N_FILLERS, transposed=True)


def write_shapes(clay: Clay, keys, seed: int, skip: int = -1) -> None:
    for i, k in enumerate(keys):
        if i == skip:
            continue
        truth = content(i, N_ROLES, N_FILLERS, tag=f"g5-s{seed}")
        fillers = fields_to_vectors(_cb_T, truth, n_entries=N_FILLERS)
        clay.write(k, _roles, fillers)


def run_trial(seed: int, b: int, keys) -> dict:
    truth_b = content(b, N_ROLES, N_FILLERS, tag=f"g5-s{seed}")
    fillers_b = fields_to_vectors(_cb_T, truth_b, n_entries=N_FILLERS)

    clay = Clay()
    write_shapes(clay, keys, seed)

    before = clay.decode(keys[b], _roles, _cb_T, z_thr=0.0, transposed=True)
    clay.erase(keys[b], _roles, fillers_b)
    after = clay.decode(keys[b], _roles, _cb_T, z_thr=0.0, transposed=True)

    retained = clay.decode_many([k for i, k in enumerate(keys) if i != b],
                                _roles, _cb_T, z_thr=Z_VERDICT,
                                transposed=True)

    ref = Clay()
    write_shapes(ref, keys, seed, skip=b)
    digest_ok = clay.digest() == ref.digest()

    retained_exact = 0
    retained_wrong = 0
    for j, reported in enumerate(retained):
        idx = b0 = j if j < b else j + 1          # original shape index
        truth = content(idx, N_ROLES, N_FILLERS, tag=f"g5-s{seed}")
        if any(z < Z_VERDICT for _, _, z in reported):
            continue                              # refused (allowed)
        if all(r[0] == t for r, t in zip(reported, truth)):
            retained_exact += 1
        else:
            retained_wrong += 1
    n_retained = LOAD - 1

    b_refused = any(z < Z_VERDICT for _, _, z in after)
    b_wrong = (not b_refused
               and not all(r[0] == t for r, t in zip(after, truth_b)))
    score_before = sum(s for _, s, _ in before) / N_ROLES
    score_after = sum(s for _, s, _ in after) / N_ROLES
    ratio = score_after / score_before if score_before else float("inf")
    z_before = sum(z for _, _, z in before) / N_ROLES
    z_after = max(z for _, _, z in after)

    trial_pass = (retained_exact / n_retained >= RETAINED_BAR
                  and b_refused and not b_wrong and retained_wrong == 0
                  and digest_ok and ratio <= RATIO_BAR)
    return {"B": b, "retained_exact": retained_exact,
            "retained_wrong": retained_wrong, "n_retained": n_retained,
            "b_refused": b_refused, "b_wrong": b_wrong,
            "digest_identical": digest_ok,
            "score_before": round(score_before, 5),
            "score_after": round(score_after, 6),
            "forgetting_ratio": round(ratio, 5),
            "z_before_mean": round(z_before, 3),
            "z_after_max": round(z_after, 3),
            "PASS": trial_pass}


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    setup()
    t0 = time.perf_counter()
    trials = 4 if smoke else TRIALS
    seeds = (1,) if smoke else SEEDS
    label = "G5 smoke" if smoke else "G5 selective forgetting"
    print(f"== {label} (load {LOAD}, {trials} trials, seeds {seeds}) ==",
          flush=True)

    rows = []
    seed_summary = []
    for seed in seeds:
        keys = [atom(f"g5-key:{i}") for i in range(LOAD)]
        for t in range(trials):
            rows.append({"seed": seed, **run_trial(seed, t % LOAD, keys)})
        srows = [r for r in rows if r["seed"] == seed]
        ratios = [r["forgetting_ratio"] for r in srows]
        seed_pass = all(r["PASS"] for r in srows)
        seed_summary.append({
            "seed": seed,
            "trials": len(srows),
            "retained_exact_rate": round(
                sum(r["retained_exact"] for r in srows)
                / sum(r["n_retained"] for r in srows), 5),
            "b_refused": sum(r["b_refused"] for r in srows),
            "b_wrong": sum(r["b_wrong"] for r in srows),
            "digest_identical": sum(r["digest_identical"] for r in srows),
            "forgetting_ratio_mean": round(sum(ratios) / len(ratios), 5),
            "forgetting_ratio_max": max(ratios),
            "wrong_retained_total": sum(r["retained_wrong"] for r in srows),
            "PASS": seed_pass,
        })
        print(f"   seed {seed}: retained {seed_summary[-1]['retained_exact_rate']} "
              f"B refused {seed_summary[-1]['b_refused']}/{len(srows)} "
              f"digest {seed_summary[-1]['digest_identical']}/{len(srows)} "
              f"ratio mean/max {seed_summary[-1]['forgetting_ratio_mean']}/"
              f"{seed_summary[-1]['forgetting_ratio_max']} "
              f"{'PASS' if seed_pass else 'FAIL'}", flush=True)

    overall = all(s["PASS"] for s in seed_summary)
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "G5",
        "namespace": "goal_gates",
        "question": "can a concept be removed from the active clay by "
                    "exact subtraction without harming the rest?",
        "bar": BAR_TEXT,
        "spec": "goal.md section 7 (bar) + derivation.md section 18 "
                "(design, frozen 2026-10-12 before this runner existed)",
        "date": "2026-10-12",
        "design": {"load": LOAD, "trials_per_seed": trials,
                   "z_verdict": Z_VERDICT,
                   "similarity": "mean raw field score dot/D"},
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
        led.setdefault("goal_gates", {})
        led["goal_gates"]["G5"] = {
            "gate": "G5",
            "namespace": "goal_gates",
            "question": result["question"],
            "bar": BAR_TEXT,
            "seeds": len(seeds),
            "trials_per_seed": trials,
            "retained_exact_rate": [s["retained_exact_rate"]
                                    for s in seed_summary],
            "b_refused": sum(s["b_refused"] for s in seed_summary),
            "digest_identical": sum(s["digest_identical"]
                                    for s in seed_summary),
            "forgetting_ratio_mean": [s["forgetting_ratio_mean"]
                                      for s in seed_summary],
            "forgetting_ratio_max": max(s["forgetting_ratio_max"]
                                        for s in seed_summary),
            "wrong_total": sum(s["b_wrong"] + s["wrong_retained_total"]
                               for s in seed_summary),
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nG5 {'PASS' if overall else 'FAIL'} - ratio mean/max "
          f"{max(s['forgetting_ratio_mean'] for s in seed_summary)}/"
          f"{max(s['forgetting_ratio_max'] for s in seed_summary)} "
          f"(bar <= {RATIO_BAR}), wrong "
          f"{sum(s['b_wrong'] + s['wrong_retained_total'] for s in seed_summary)}")
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.G5 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
