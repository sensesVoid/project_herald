"""X27 -- VOTE-W, the purpose-built mechanism (derivation.md section 60).

One trained state, TWO readouts (60.2):

  vote   -- X26's VOTE rule verbatim (barrier + |s| >= 8): the built-in
            control that must reproduce X26's landed VOTE rows
            bit-identically (X27-4).
  vote-w -- the engineered emission: (s >= 8) OR (s >= 4 AND >= 3 of 4
            name-keyed strata concur), mirrored for -1, zero stratum
            cannot concurring. The ONE new constant is A_MIN = 3 of 4.

Training state is x26_probe.ArmP imported, NOT copied -- byte-identical
training by construction, so the control's X26 wrong-0 training result
carries over and any conversion is unambiguously the readout's effect.

Bars are copied from derivation 60.3 verbatim. Population is imported
from the X20 runner (60.3: identical to X20-X26 by construction).
X27-3's implication by X27-2 was disclosed pre-data in 60.3.

Run:
  .venv/Scripts/python.exe experiments/x27_witness.py --smoke
  .venv/Scripts/python.exe experiments/x27_witness.py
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

import torch  # noqa: E402

from paths import RESULTS, LEDGER, ensure_dirs  # noqa: E402
from clay import Clay, CLAY_BYTES  # noqa: E402

from x20_learn_probe import N_BITS, CHECKPOINTS, make_stream, make_heldout  # noqa: E402

from x26_probe import (  # noqa: E402
    ArmP,
    E_MIN,
    SPEC_BYTES,
    WBAR_SCALE,
    gen,
    setup,
    roundtrip,
    sat_lits,
)

RESULT_PATH = os.path.join(RESULTS, "x27_witness.json")
SMOKE_PATH = os.path.join(RESULTS, "x27_witness_smoke.json")
X26_RESULT = os.path.join(RESULTS, "x26_probe.json")

# -- frozen constants (60.1) ------------------------------------------------------
TAU_HI = 8.0                    # X26's 2xTAU_P: inherited wrong-0 band
TAU_LO = 4.0                    # X26's native TAU_P: the conversion band
A_MIN = 3                       # THE one new constant: 3 of 4 strata
N_STRATA = 4
GATE = E_MIN                    # 500: G1 barrier kept (60.1)

# name-keyed strata (60.1): permutation of the 32 literal features, NEVER
# stored -- a published seed constant, 0 bytes of state.
STRATA: list[list[int]] = []
PERM = torch.randperm(2 * N_BITS, generator=gen("x27:vote-w:perm")).tolist()
for g in range(N_STRATA):
    STRATA.append(sorted(PERM[N_STRATA * g:N_STRATA * g + N_STRATA]))
FEATURE_STRATUM = [0] * (2 * N_BITS)
for g, members in enumerate(STRATA):
    for i in members:
        FEATURE_STRATUM[i] = g

READOUTS = ("vote", "vote-w")
ARM_NAME = "VOTE"
MODES = ("main", "flip")
SEEDS = (1, 2, 3)
HELDOUT_POS = HELDOUT_NEG = 250
N_ROLES, N_FILLERS, Z_DECODE = 8, 1024, 5.5

BAR_TEXT = ("X27-1 wrong 0 in mains, either readout; X27-2 VOTE-W acc@1000 "
            ">= 0.90 (control 0.6060 beside); X27-3 CONVERSION: VOTE-W "
            "exact@1000 >= control + 100 (>= 1009/1500) and refusals <= 491; "
            "X27-4 control reproduces X26 VOTE rows bit-identically "
            "(exact/refused/wrong per row, both modes all checkpoints); "
            "X27-5 spec 260 constant + digest H0 + roundtrip + undo; "
            "X27-6 flip <= 0.10 or drop >= 0.15; X27-7 k in {0,10,100} "
            "emissions 0 both readouts; X27-8 medians published per readout")


def _vote_score(raw: list[int], x: list[int]) -> float:
    """s = wbar.x over active literals, from the DECODED state (60.1)."""
    act = sat_lits(x)
    return sum((raw[32 + i] - 512) / WBAR_SCALE for i in act)


def predict_vote(raw: list[int] | None, x: list[int]) -> int | None:
    """X26's VOTE rule verbatim -- the control (X27-4)."""
    if raw is None or None in raw:
        return None
    if raw[64] < GATE:                    # G1 barrier, field t at index 64
        return None
    s = _vote_score(raw, x)
    if s >= TAU_HI:
        return 1
    if s <= -TAU_HI:
        return -1
    return None


def _stratum_scores(raw: list[int], x: list[int], act: set[int]) -> list[float]:
    """s_g per stratum from the decoded state (60.1; zero stratum kept)."""
    wbar = [None] * (2 * N_BITS)
    for i in act:
        wbar[i] = (raw[32 + i] - 512) / WBAR_SCALE
    out = []
    for members in STRATA:
        out.append(sum(wbar[i] or 0.0 for i in members))
    return out


def predict_votew(raw: list[int] | None, x: list[int]) -> int | None:
    """The engineered rule (60.1): (s>=8) OR (s>=4 AND >=3-of-4 concur)."""
    if raw is None or None in raw:
        return None
    if raw[64] < GATE:                    # G1 barrier kept
        return None
    act = set(sat_lits(x))
    s = _vote_score(raw, x)
    if s >= TAU_HI:
        return 1
    if s <= -TAU_HI:
        return -1
    sg = _stratum_scores(raw, x, act)
    if s >= TAU_LO and sum(1 for v in sg if v > 0) >= A_MIN:
        return 1
    if s <= -TAU_LO and sum(1 for v in sg if v < 0) >= A_MIN:
        return -1
    return None


PREDICT = {"vote": predict_vote, "vote-w": predict_votew}


def classify_dual(arm, heldout: list, raw: list[int] | None) -> dict:
    """One pass, both readouts: per-readout counters + medians + the
    transition counts X27-3 diagnoses (refusals -> exact / wrong)."""
    counts = {r: {"exact": 0, "refused": 0, "wrong": 0} for r in READOUTS}
    times = {r: [] for r in READOUTS}
    trans = {"vote_refused__votew_exact": 0,   # the conversion
             "vote_refused__votew_wrong": 0,   # the failure mode (must be 0)
             "vote_exact__votew_refused": 0,   # impossible by superset
             "both_emit__disagree": 0}         # impossible: |s|>=8 branch
    for x, y in heldout:
        preds = {}
        for r in READOUTS:
            t0 = time.perf_counter()
            preds[r] = None if raw is None or None in raw else PREDICT[r](raw, x)
            times[r].append((time.perf_counter() - t0) * 1000.0)
            p = preds[r]
            if p is None:
                counts[r]["refused"] += 1
            elif p == y:
                counts[r]["exact"] += 1
            else:
                counts[r]["wrong"] += 1
        pv, pw = preds["vote"], preds["vote-w"]
        if pv is None and pw is not None:
            if pw == y:
                trans["vote_refused__votew_exact"] += 1
            else:
                trans["vote_refused__votew_wrong"] += 1
        elif pv is not None and pw is None:
            trans["vote_exact__votew_refused"] += 1
        elif pv is not None and pw is not None and pv != pw:
            trans["both_emit__disagree"] += 1
    out = {}
    for r in READOUTS:
        times[r].sort()
        med = times[r][len(times[r]) // 2] if times[r] else 0.0
        out[r] = {**counts[r], "total": len(heldout),
                  "accuracy": round(counts[r]["exact"] / len(heldout), 5),
                  "ms_per_classify": round(med, 5)}
    out["transitions"] = trans
    return out


def run_arm(mode: str, seed: int, cps: tuple, heldout: list) -> list[dict]:
    rows = []
    for k in cps:
        arm = ArmP()                      # X26's class, imported (60.1)
        upd_times: list[float] = []
        for x, y in (make_stream(seed, k) if k else []):
            t0 = time.perf_counter()
            arm.update(x, -y if mode == "flip" else y)   # 60.3 flip
            upd_times.append((time.perf_counter() - t0) * 1000.0)
        upd_times.sort()
        upd_ms = upd_times[len(upd_times) // 2] if upd_times else 0.0

        h0 = Clay().digest()
        clay = Clay()
        rt_exact, decoded = roundtrip(arm, clay, seed, k, mode)
        digest_rest = clay.digest() == h0

        scored = classify_dual(arm, heldout, decoded)
        shared = {
            "seed": seed, "arm": ARM_NAME, "mode": mode, "k": k,
            "state_spec_bytes": arm.state_bytes(),
            "roundtrip_exact": rt_exact,
            "digest_rest_H0": digest_rest,
            "clay_bytes": CLAY_BYTES,
            "ms_per_update": round(upd_ms, 6),
            "refused_updates": getattr(arm, "refused_updates", 0),
        }
        for r in READOUTS:
            rows.append({**shared, "readout": r,
                         **{kk: vv for kk, vv in scored[r].items()},
                         "transitions": scored["transitions"]})
    return rows


heldout_cache: dict[int, list] = {}


def _load_x26_vote() -> dict:
    """(seed, mode, k) -> (exact, refused, wrong) from X26's VOTE rows."""
    try:
        with open(X26_RESULT, encoding="utf-8") as fh:
            x26 = json.load(fh)
    except OSError:
        return {}
    return {(r["seed"], r["mode"], r["k"]):
            (r["exact"], r["refused"], r["wrong"])
            for r in x26["rows"] if r["arm"] == "VOTE"}


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    setup()
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    cps = (0, 10) if smoke else CHECKPOINTS

    for s in seeds:
        forbid: set = set()
        for k in cps:
            for x, _y in make_stream(s, k):
                forbid.add(tuple(x))
        heldout_cache[s] = make_heldout(s, forbid)

    label = "X27 smoke" if smoke else "X27 VOTE-W witness gate"
    print(f"== {label} (seeds {seeds}, checkpoints {cps}, readouts {READOUTS}) ==",
          flush=True)

    rows: list[dict] = []
    for mode in MODES:
        for seed in seeds:
            rows.extend(run_arm(mode, seed, cps, heldout_cache[seed]))
        print(f"   {mode} done", flush=True)

    mains = [r for r in rows if r["mode"] == "main" and r["k"] == max(cps)]
    flips = [r for r in rows if r["mode"] == "flip" and r["k"] == max(cps)]

    def mean(rs: list, r: str, field: str) -> float:
        vals = [x[field] for x in rs if x["readout"] == r]
        return round(sum(vals) / len(vals), 5) if vals else 0.0

    last_k = max(cps)
    ctrl = {"acc": mean(mains, "vote", "accuracy"),
            "exact": sum(x["exact"] for x in mains if x["readout"] == "vote"),
            "refused": sum(x["refused"] for x in mains
                           if x["readout"] == "vote"),
            "wrong": sum(x["wrong"] for x in mains if x["readout"] == "vote")}
    cand = {"acc": mean(mains, "vote-w", "accuracy"),
            "exact": sum(x["exact"] for x in mains if x["readout"] == "vote-w"),
            "refused": sum(x["refused"] for x in mains
                           if x["readout"] == "vote-w"),
            "wrong": sum(x["wrong"] for x in mains
                         if x["readout"] == "vote-w")}
    cand_flip = mean(flips, "vote-w", "accuracy")
    ctrl_flip = mean(flips, "vote", "accuracy")

    # -- conversion breakdown (owner followup: per-seed table) ----------
    per_seed = []
    for s in seeds:
        cv = {"seed": s}
        for r in READOUTS:
            row = [x for x in mains if x["seed"] == s and x["readout"] == r]
            cv[r] = {"exact": sum(x["exact"] for x in row),
                     "refused": sum(x["refused"] for x in row),
                     "wrong": sum(x["wrong"] for x in row)}
        trs = [x["transitions"] for x in mains
               if x["seed"] == s and x["readout"] == "vote-w"]
        merged = {}
        for t in trs:
            for kk, vv in t.items():
                merged[kk] = merged.get(kk, 0) + vv
        cv["converted_refused_to_exact"] = merged.get(
            "vote_refused__votew_exact", 0)
        cv["broken_refused_to_wrong"] = merged.get(
            "vote_refused__votew_wrong", 0)
        cv["lost_exact_to_refused"] = merged.get(
            "vote_exact__votew_refused", 0)
        per_seed.append(cv)

    conversion = {
        "per_seed": per_seed,
        "totals": {
            "control_exact_at_1000": ctrl["exact"],
            "votew_exact_at_1000": cand["exact"],
            "gained_exact": cand["exact"] - ctrl["exact"],
            "control_refused_at_1000": ctrl["refused"],
            "votew_refused_at_1000": cand["refused"],
            "broken_to_wrong": sum(c["broken_refused_to_wrong"]
                                   for c in per_seed),
            "lost_exact": sum(c["lost_exact_to_refused"]
                              for c in per_seed),
        },
    }

    # -- control fidelity (X27-4): bit-identical vs X26 VOTE rows ---------
    x26_vote = _load_x26_vote()
    control_mismatches = []
    if not x26_vote:
        control_mismatches.append("X26 result file missing/unreadable")
    else:
        for r in rows:
            if r["readout"] != "vote":
                continue
            key = (r["seed"], r["mode"], r["k"])
            exp = x26_vote.get(key)
            if exp is None:
                control_mismatches.append(f"no X26 row for {key}")
            elif exp != (r["exact"], r["refused"], r["wrong"]):
                control_mismatches.append(
                    f"{key}: X26 {exp} != {(r['exact'], r['refused'], r['wrong'])}")
        x26_keys = {k for k in x26_vote
                    if k[0] in seeds and k[2] in cps
                    and k[1] in MODES}
        ours = {(r["seed"], r["mode"], r["k"]) for r in rows
                if r["readout"] == "vote"}
        for key in sorted(x26_keys - ours):
            control_mismatches.append(f"X26 row not reproduced: {key}")

    mains_wrong = sum(x["wrong"] for x in mains)
    early = [r for r in rows if r["mode"] == "main" and r["k"] < GATE]
    early_emissions = sum(r["exact"] + r["wrong"] for r in early)

    spec_constant = all(r["state_spec_bytes"] == SPEC_BYTES[ARM_NAME]
                        for r in rows)
    digest_all = all(r["digest_rest_H0"] for r in rows)
    roundtrip_all = all(r["roundtrip_exact"] for r in rows)

    x27_1 = mains_wrong == 0
    x27_2 = True if smoke else (cand["acc"] >= 0.90)
    x27_3 = True if smoke else (cand["exact"] >= ctrl["exact"] + 100
                                and cand["refused"] <= 491)
    x27_4 = len(control_mismatches) == 0
    x27_5 = spec_constant and digest_all and roundtrip_all
    x27_6 = bool(cand_flip <= 0.10
                 or round(cand["acc"] - cand_flip, 5) >= 0.15)
    x27_7 = (early_emissions == 0)
    x27_8 = all("ms_per_classify" in r and "ms_per_update" in r
                for r in rows)

    overall = all([x27_1, x27_2, x27_3, x27_4, x27_5, x27_6, x27_7, x27_8])
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "X27",
        "namespace": "goal_gates",
        "question": "does VOTE-W's witness-gated emission convert VOTE's "
                    "591 refusals into correct emissions while holding "
                    "wrong 0 -- and reach 0.90?",
        "bar": BAR_TEXT,
        "spec": "derivation.md section 60 (bars and mechanism frozen "
                "2026-10-17 before any runner existed; owner: 'Design the "
                "purpose-built mechanism for §60'; stratum review logged "
                "pre-run, no change)",
        "date": "2026-10-17",
        "design": {
            "mechanism": "VOTE-W: X26 VOTE state+training byte-identical "
                         "(imported ArmP), emission = (s >= 8) OR (s >= 4 "
                         "AND >=3-of-4 strata concur); strata = name-keyed "
                         "perm 'x27:vote-w:perm', never stored",
            "constants": {"TAU_HI": TAU_HI, "TAU_LO": TAU_LO,
                          "A_MIN": A_MIN, "G1_E_MIN": GATE},
            "readouts": list(READOUTS),
            "checkpoints": list(cps), "heldout": HELDOUT_POS + HELDOUT_NEG,
            "population": "imported from experiments/x20_learn_probe.py",
            "mutation": "label flip y -> -y on training (60.3)",
            "disclosure": "X27-3 implied by X27-2 pre-data (60.3)",
        },
        "bars": {
            "X27_1_wrong0": x27_1, "X27_2_generalization": x27_2,
            "X27_3_conversion": x27_3, "X27_4_control_reproduces": x27_4,
            "X27_5_clay_discipline": x27_5, "X27_6_label_flip_reads": x27_6,
            "X27_7_barrier_compliance": x27_7, "X27_8_published": x27_8,
        },
        "control": ctrl, "votew": cand,
        "votew_flip_acc_at_1000": cand_flip,
        "vote_flip_acc_at_1000": ctrl_flip,
        "conversion": conversion,
        "control_mismatches": control_mismatches,
        "probe_emissions_k_lt_500": early_emissions,
        "strata": [sorted(m) for m in STRATA],
        "comparison": {"X20": 0.5013, "X21": 0.5247, "X22": 0.0027,
                       "X23": 0.0073, "X24": 0.3353,
                       "X25_DWN": 0.4420, "X25_WINNOW": 0.3647,
                       "X25_BLOOM": 0.2093, "X25_TM": 0.3353,
                       "X26_VOTE": 0.6060,
                       "note": "landed acc@1000 values, published per 60.3"},
        "exception": "none: no gradient method anywhere in this gate",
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
        led["goal_gates"]["X27"] = {
            "gate": "X27", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "checkpoints": list(cps),
            "mains_wrong_total": mains_wrong,
            "control": ctrl, "votew": cand,
            "conversion": conversion,
            "control_mismatches": control_mismatches,
            "probe_emissions_k_lt_500": early_emissions,
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    # -- conversion table (owner followup #2) -------------------------------
    print(f"\nconversion table (k={last_k}, main):", flush=True)
    print(f"{'seed':>4} | {'vote e/r/w':>16} | {'vote-w e/r/w':>16} "
          f"| {'conv':>5} | {'broken':>6} | {'lost':>4}", flush=True)
    for c in per_seed:
        v, w = c["vote"], c["vote-w"]
        print(f"{c['seed']:>4} | {v['exact']:>5}/{v['refused']:>5}/"
              f"{v['wrong']:>5} | {w['exact']:>5}/{w['refused']:>5}/"
              f"{w['wrong']:>5} | {c['converted_refused_to_exact']:>5} | "
              f"{c['broken_refused_to_wrong']:>6} | "
              f"{c['lost_exact_to_refused']:>4}", flush=True)
    t = conversion["totals"]
    print(f"totals: control exact {t['control_exact_at_1000']} -> VOTE-W "
          f"{t['votew_exact_at_1000']} (+{t['gained_exact']}), refusals "
          f"{t['control_refused_at_1000']} -> {t['votew_refused_at_1000']}, "
          f"broken {t['broken_to_wrong']}, lost {t['lost_exact']}",
          flush=True)

    print(f"\nX27 {'PASS' if overall else 'FAIL'} - mains wrong {mains_wrong} "
          f"| control {ctrl['acc']:.4f} (e {ctrl['exact']} r {ctrl['refused']}) "
          f"| VOTE-W {cand['acc']:.4f} (e {cand['exact']} r {cand['refused']} "
          f"w {cand['wrong']}) | flip VOTE-W {cand_flip:.4f} | control "
          f"{'MATCH' if x27_4 else 'MISMATCH'} | k<500 emissions "
          f"{early_emissions} | spec {spec_constant} | digest {digest_all} "
          f"| roundtrip {roundtrip_all}", flush=True)
    if not smoke and control_mismatches:
        for m in control_mismatches[:10]:
            print(f"   control mismatch: {m}", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.X27 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
