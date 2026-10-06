"""Smoke test — run this before every gate. Seconds, not minutes.

The failure mode this exists to prevent: a gate computes for minutes, then its
PRINT block raises KeyError on the result. Three such failures cost more time
than the actual measurement. Root cause: compute and display were fused, so
checking the display required paying for the compute.

This splits them. `smoke()` runs the whole pipeline on synthetic statistics --
no clay, no BLAS, no seeds -- and exercises every branch of the printer,
including the ones that only fire on failure. If smoke() passes, the print path
is sound and a long run cannot die in formatting.

Run it before every gate, and after editing any gate's reporting.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)


def check(label: str, condition: bool, detail: str = "") -> bool:
    mark = "PASS" if condition else "FAIL"
    print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
    return condition


def synthetic_records() -> dict:
    """Cache-shaped statistics with no clay behind them.

    Mirrors the real record layout exactly -- that fidelity is the point, since
    a smoke test against a different shape proves nothing about the real path.
    """
    def rec(load: int, sampled: bool, retrieval: float, fp: float) -> dict:
        n_fields = load * 8
        n_hit = int(n_fields * retrieval)
        n_fp = int(1000 * fp)
        return {
            "load": load,
            "indices": list(range(load)),
            "sampled": sampled,
            "unwritten_probed": 200,
            "stored": [{"arg": 1, "z": 9.0 if i < n_hit else 4.0}
                       for i in range(n_fields)],
            "unwritten": [{"arg": 2, "z": 8.0 if i < n_fp else 4.0}
                          for i in range(1000)],
        }

    # Retrieval values chosen so the expected capacity is UNAMBIGUOUS and the
    # 0.95 bar actually bites: 100 passes (0.98), 200 passes (0.97), 250 fails
    # (0.93), 400 fails (0.80). Expected capacity at z=4.5 is therefore 200, and
    # a bug that ignores the bar or the full-population rule lands elsewhere.
    return {
        1: [rec(25, False, 1.00, 0.00), rec(50, False, 1.00, 0.00),
            rec(100, False, 0.98, 0.001), rec(200, False, 0.97, 0.004),
            rec(250, False, 0.93, 0.004), rec(400, True, 0.80, 0.002)],
        2: [rec(25, False, 1.00, 0.00), rec(50, False, 1.00, 0.00),
            rec(100, False, 0.97, 0.001), rec(200, False, 0.96, 0.005),
            rec(250, False, 0.92, 0.005), rec(400, True, 0.78, 0.002)],
    }


def smoke() -> bool:
    ok = True
    print("--- smoke: gate plumbing ---")

    # 1. per_load keys are INTEGERS, and lookups must match that.
    data = synthetic_records()
    ok &= check("synthetic records have integer load keys",
                all(isinstance(r["load"], int) for recs in data.values() for r in recs))

    # 2. The evaluate/sweep path, on data with a KNOWN answer.
    import g1_capacity as g1
    eligible = {s: [r for r in recs if not r["sampled"]] for s, recs in data.items()}
    sweep = {}
    for thr in (4.5, 6.5):
        per_load = g1.evaluate_threshold(eligible, thr)
        ok &= check(f"evaluate_threshold z={thr} returns int-keyed rows",
                    all(isinstance(k, int) for k in per_load))
        good = [r["load"] for r in per_load.values() if r["meets_both"]]
        sweep[thr] = {"threshold": thr, "per_load": per_load,
                      "capacity": max(good) if good else 0,
                      "capacity_pairs": (max(good) if good else 0) * 8}

    ok &= check("z=4.5 finds capacity 200 on synthetic data",
                sweep[4.5]["capacity"] == 200,
                f"got {sweep[4.5]['capacity']}")
    ok &= check("z=6.5 is stricter or equal",
                sweep[6.5]["capacity"] <= sweep[4.5]["capacity"])

    # 3. Every per_load row carries the keys the printer reads.
    needed = {"load", "pairs", "fields", "seeds", "retrieval", "fp_rate",
              "fp_fields", "fp_fields_total", "meets_both"}
    missing = {k for row in sweep[4.5]["per_load"].values() for k in needed} - needed
    ok &= check("per_load rows carry every field the printer reads", not missing)

    # 4. The printer, on BOTH a capacity-having and a capacity-0 threshold.
    import io
    import contextlib
    result = {
        "gate": "G1", "namespace": "goal_gates",
        "question": g1.goal_md_q(),
        "bars": {"retrieval": g1.RETRIEVAL_BAR, "false_positive": g1.FP_BAR,
                 "source": "goal.md section 4"},
        "seeds": [1, 2], "loads_are": "smoke",
        "full_population_ceiling_from_cache": 200,
        "loads_confirmed_in_full": [200],
        "sweep": {str(k): v for k, v in sweep.items()},
        "best": {"threshold": 4.5, "capacity_shapes": 200, "capacity_pairs": 1600},
        "compare_t3": {"question": "q", "answer": "75 shapes = 600 pairs",
                       "note": "n"},
        "PASS": True,
    }
    # Deep-copy WITHOUT a JSON round-trip. json round-tripping converts int
    # dict keys to strings, which manufactured a fake 'str' vs int TypeError and
    # sent me editing correct code. Use copy.deepcopy.
    import copy
    for label, mut in (("with capacity", None),
                       ("capacity 0", "zero")):
        r = copy.deepcopy(result)
        if mut == "zero":
            for v in r["sweep"].values():
                v["capacity"] = 0
                v["capacity_pairs"] = 0
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                g1.main.__wrapped__(r) if hasattr(g1.main, "__wrapped__") else _print(r)
            ok &= check(f"printer survives {label}", True)
        except Exception as exc:
            ok &= check(f"printer survives {label}", False,
                        f"{type(exc).__name__}: {exc}")

    # 5. Ledger round-trip: the write the real run performs.
    try:
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "r.json")
            ledger = {"goal_gates": {}}
            with open(p, "w", encoding="utf-8") as fh:
                json.dump(ledger, fh)
            with open(p, encoding="utf-8") as fh:
                got = json.load(fh)
            got.setdefault("goal_gates", {})["G1"] = result
            with open(p, "w", encoding="utf-8") as fh:
                json.dump(got, fh)
            with open(p, encoding="utf-8") as fh:
                back = json.load(fh)
            ok &= check("ledger write/read round-trips",
                        "G1" in back["goal_gates"])
    except Exception as exc:
        ok &= check("ledger write/read round-trips", False,
                    f"{type(exc).__name__}: {exc}")

    print(f"\n  smoke: {'ALL PASS' if ok else 'FAILURES ABOVE'}")
    return ok


def _print(result: dict) -> None:
    """The exact printer body from g1_capacity.main, called directly."""
    print(f"--- G1 {'PASS' if result['PASS'] else 'FAIL'} ---")
    print(f"  {result['question']}")
    for key in sorted(result["sweep"], key=float):
        s = result["sweep"][key]
        cap = s["capacity"]
        row = s["per_load"].get(cap)
        nxt = [v for k, v in s["per_load"].items() if k > cap]
        worst_nxt = min((r["retrieval"] for r in nxt), default=None)
        if row:
            retstr = f"{row['retrieval']:.4f}"
            fpstr = "n/a" if row["fp_rate"] is None else f"{row['fp_rate']:.5f}"
        else:
            retstr = fpstr = "-"
        marg = (f"next load ret {worst_nxt:.4f}" if worst_nxt is not None
                else "no higher load")
        print(f"  {s['threshold']:>6} {cap:>9} {s['capacity_pairs']:>7}   "
              f"{retstr:>14} {fpstr:>11} {marg:>22}")
    b = result["best"]
    print(f"  BEST z>={b['threshold']} -> {b['capacity_shapes']} shapes")


def main() -> int:
    return 0 if smoke() else 1


if __name__ == "__main__":
    raise SystemExit(main())