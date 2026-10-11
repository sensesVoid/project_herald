"""Diagnostic: where do M2's post-break refusals come from? (non-binding)

M2 (derivation section 9.5, landed 2026-10-11) recorded that past its break
at E = 79 exactness degrades by REFUSAL only - first refusal at E = 100
(970 pairs), E = 200 exact 62-69 of 200, wrong 0 everywhere. The landing
tick noted the onset "sits just above the flat reference's own capacity".
This probe localizes the mechanism. It is a DIAGNOSTIC: it reads no new
bar, moves no landed number, never writes the ledger, and its findings are
published as interpretation only (handoff section 5, law 1: labelled).

Hypotheses stated BEFORE running (2026-10-11, this docstring):
  H1  degradation is pure substrate load - the M2 record's refusal counts
      are fully reproduced by re-decoding the same builds (determinism
      cross-check against results/m0_morphology.json :: m2).
  H2  derived-word refusals are carried by the STEM reads, not the rule
      reads: every derived word depends on its stem's 8-field decode, and
      stems are re-read by 10 words each, so stem margin collapse multiplies
      across words; the 10 rule reads are each a single pair and are shared
      20 ways. Measured per-ingredient min-z margins against the bar.
  H3  exceptions (written flat, read directly) refuse at the same load
      region as derived words - if they refuse MUCH later, the mechanism is
      derived-read compounding, not a global load wall.

Mechanism (unchanged from the landed runner - this file imports its build,
collect and verdict, so any number here is the same measurement re-cut):
  at each E in {20, 60, 79, 90, 100, 120, 140, 160, 180, 200} x seeds 1-3,
  build(170 + 8E pairs), collect every read ONCE at z_thr = -1e9, then
  offline at z* = 5.0:
    - per-kind tallies (exception / derived / all), asserted equal to the
      landed M2 row for the same (seed, E) - any mismatch FAILS the probe.
    - refusal attribution for derived words: stem-only / rule-only / both.
    - min-z margin per ingredient class: stem (min over 8 fields), rule,
      exception (min over 8 fields) - published as the full margin ladder.

Run:
  .venv/Scripts/python.exe experiments/diag_m2_onset.py --smoke   # seconds
  .venv/Scripts/python.exe experiments/diag_m2_onset.py           # ~2 min
Output: .artifacts/diag_m2_onset.json (diagnostic artifact, never a ledger).
"""

from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

import m0_morphology as m0          # the landed runner - same machinery
import clay as clay_mod

Z = m0.Z_VERDICT                   # 5.0, the landed verdict bar
E_GRID = (20, 60, 79, 90, 100, 120, 140, 160, 180, 200)
SEEDS = m0.SEEDS                   # (1, 2, 3)


def margins(recs: list[dict]) -> dict:
    """Per-ingredient min-z margins, measured from the raw reads."""
    stem_min = {}    # stem i -> min z over its 8 fields
    rule_z = {}      # rule j -> z of its single pair
    exc_min = {}     # exception idx -> min z over its 8 fields
    for r in recs:
        if r["kind"] == "derived":
            i, j = divmod(r["idx"], m0.N_RULE)
            stem_min[i] = min(stem_min.get(i, float("inf")),
                              min(zz for _f, _s, zz in r["stem"]))
            rule_z[j] = r["rule"][2]
        else:
            exc_min[r["idx"]] = min(zz for _f, _s, zz in r["read"])
    return {"stem": stem_min, "rule": rule_z, "exception": exc_min}


def attribute(recs: list[dict], mg: dict, z: float) -> dict:
    """For every refused derived word: which ingredient read fell below bar.
    Cross-checks the attribution sum against verdict()'s own refusal count."""
    stem_fail = {i: mn < z for i, mn in mg["stem"].items()}
    rule_fail = {j: zz < z for j, zz in mg["rule"].items()}
    out = {"stem_only": 0, "rule_only": 0, "both": 0,
           "exc_refused": 0, "exc_total": 0}
    for r in recs:
        i, j = divmod(r["idx"], m0.N_RULE)
        if r["kind"] == "derived":
            sf, rf = stem_fail[i], rule_fail[j]
            if sf and rf:
                out["both"] += 1
            elif sf:
                out["stem_only"] += 1
            elif rf:
                out["rule_only"] += 1
        else:
            out["exc_total"] += 1
            if mg["exception"][r["idx"]] < z:
                out["exc_refused"] += 1
    out["derived_refused_from_margins"] = (out["stem_only"]
                                           + out["rule_only"] + out["both"])
    return out


def probe_point(seed: int, e: int, landed: dict) -> dict:
    c, pairs, written = m0.build(seed, e)
    recs = m0.collect(c, seed, e, written)
    tall = m0.tallies(recs, Z)
    mg = margins(recs)
    attr = attribute(recs, mg, Z)

    # H1 determinism cross-check: same build + same reads must reproduce the
    # landed M2 row exactly. A mismatch means the landed record or this probe
    # is wrong - FAIL loudly, never average it away.
    row = landed[str(seed)]["rows"][[r["E"] for r in landed[str(seed)]["rows"]].index(e)]
    check = {"landed_exact": row["exact"], "probe_exact": tall["all"]["exact"],
             "landed_refused": row["refused"], "probe_refused": tall["all"]["refused"],
             "landed_wrong": row["wrong"], "probe_wrong": tall["all"]["wrong"]}
    check["match"] = (check["landed_exact"] == check["probe_exact"]
                      and check["landed_refused"] == check["probe_refused"]
                      and check["landed_wrong"] == check["probe_wrong"])
    if not check["match"]:
        raise SystemExit(f"H1 VIOLATED at seed={seed} E={e}: {check}")

    # attribution must account for every refusal verdict saw (and no more)
    if attr["derived_refused_from_margins"] != tall["derived"]["refused"]:
        raise SystemExit(f"attribution mismatch seed={seed} E={e}: "
                         f"{attr['derived_refused_from_margins']} != "
                         f"{tall['derived']['refused']}")
    if attr["exc_refused"] != tall["exception"]["refused"]:
        raise SystemExit(f"exception attribution mismatch seed={seed} E={e}")

    def lad(d):
        vals = list(d.values())
        return {"n": len(vals), "min": round(min(vals), 4),
                "median": round(sorted(vals)[len(vals) // 2], 4)} if vals else None

    return {
        "pairs": pairs, "tallies": tall, "attribution": attr,
        "margins": {"stem": lad(mg["stem"]), "rule": lad(mg["rule"]),
                    "exception": lad(mg["exception"])},
        "margin_ladders": {
            "stem": {str(i): round(v, 4) for i, v in sorted(mg["stem"].items())},
            "rule": {str(j): round(v, 4) for j, v in sorted(mg["rule"].items())},
            "exception": {str(k): round(v, 4)
                          for k, v in sorted(mg["exception"].items())},
        },
        "cross_check": check,
    }


def run() -> int:
    t0 = time.time()
    landed_path = os.path.join(ROOT, "results", "m0_morphology.json")
    with open(landed_path, encoding="utf-8") as fh:
        landed = json.load(fh)["m2"]

    out = {"gate": "diag M2 refusal onset", "kind": "DIAGNOSTIC (non-binding)",
           "spec": "derivation.md section 9.5 record; probe hypotheses in this "
                   "file's docstring, stated before the run",
           "z": Z, "seeds": list(SEEDS), "E_grid": list(E_GRID),
           "per_seed": {}}
    for seed in SEEDS:
        out["per_seed"][str(seed)] = {
            str(e): probe_point(seed, e, landed) for e in E_GRID}
        print(f"seed {seed}: " + " ".join(
            f"E={e}:{out['per_seed'][str(seed)][str(e)]['tallies']['all']['exact']}"
            f"/{out['per_seed'][str(seed)][str(e)]['tallies']['all']['refused']}"
            f"/{out['per_seed'][str(seed)][str(e)]['tallies']['all']['wrong']}"
            for e in E_GRID))

    # onset summary: first E per seed per ingredient class whose min margin
    # crosses below the bar
    onset = {}
    for seed in SEEDS:
        onset[str(seed)] = {}
        for cls in ("stem", "rule", "exception"):
            first = None
            for e in E_GRID:
                lad = out["per_seed"][str(seed)][str(e)]["margins"][cls]
                if lad and lad["min"] < Z:
                    first = e
                    break
            onset[str(seed)][cls] = first
    out["onset_first_E_below_bar"] = onset
    out["elapsed_s"] = round(time.time() - t0, 1)
    out["checks"] = {
        "all_cross_checks_match": all(
            out["per_seed"][str(s)][str(e)]["cross_check"]["match"]
            for s in SEEDS for e in E_GRID),
    }
    assert out["checks"]["all_cross_checks_match"]

    art = os.path.join(ROOT, ".artifacts", "diag_m2_onset.json")
    with open(art, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(f"\nonset (first E with min margin < {Z}): {json.dumps(onset)}")
    print(f"artifact: {art}  elapsed {out['elapsed_s']} s")
    return 0


def smoke() -> int:
    """Fast: one seed, one E at the landed onset (100), plus the attribution
    machinery and the landed-row cross-check."""
    landed_path = os.path.join(ROOT, "results", "m0_morphology.json")
    with open(landed_path, encoding="utf-8") as fh:
        landed = json.load(fh)["m2"]
    r = probe_point(1, 100, landed)
    t = r["tallies"]
    ok = (r["cross_check"]["match"]
          and t["all"]["exact"] + t["all"]["refused"] + t["all"]["wrong"] == 200
          and t["all"]["wrong"] == 0)
    print(f"  [{'PASS' if ok else 'FAIL'}] seed 1 E=100 reproduces landed row "
          f"({t['all']['exact']}/{t['all']['refused']}/{t['all']['wrong']}), "
          f"attribution {json.dumps(r['attribution'])}")
    print(f"  margins stem={r['margins']['stem']} rule={r['margins']['rule']} "
          f"exc={r['margins']['exception']}")
    return 0 if ok else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    sys.exit(main())
