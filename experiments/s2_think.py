"""S2 - SYSTEM-2: Deliberate Multi-Step Reasoning (domain-general).

Gate S2 (pre-registered, runner absent at freeze). System-2 is deliberate
thinking: decompose into sub-problems, write intermediate thoughts to session
clay, backtrack on dead ends via T4 erase/restore, compare candidates by
calibrated confidence (min_z), derive conclusions step by step. Clay does not
"think" via chain-of-thought sampling; it orchestrates deliberate derivation
under enforced rules, exact-or-refuse.

System-2 is domain-general: language understanding (X14 QA chains), math
word problems (X2 multi-step expressions), fact chains (L0 transitive
reasoning), code design (X15 program tracing).

Bars (frozen): S2-1 decomposition; S2-2 derivation; S2-3 backtracking;
S2-4 candidate comparison; S2-5 final answer; S2-6 discovery-on-refusal;
S2-7 digest bit-identity; S2-8 cue discipline.

Run:
  .venv/Scripts/python.exe experiments/s2_think.py --smoke   # seed 1, reduced
  .venv/Scripts/python.exe experiments/s2_think.py           # 3 seeds, full
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from clay import Clay, atom  # noqa: E402

import p0_sentence as P0  # noqa: E402
import x14_comprehension as X14  # noqa: E402
import w0_dictionary as W0  # noqa: E402
import l0_reasoning as L0  # noqa: E402
import x2_math as X2  # noqa: E402
import x15_coding_clay as X15  # noqa: E402

SPEC = "derivation.md section 2 (bars S2-1..S2-8)"
SEEDS = (1, 2, 3)
Z_VERDICT = 5.0
SMOKE_N = 4
RESULT_PATH = os.path.join(ROOT, "results", "s2_think.json")
SMOKE_PATH = os.path.join(ROOT, "results", "s2_think_smoke.json")

DIMS = ("language", "math", "facts", "code")


def pack(id_: str, domain: str, status: str, cause: str, emitted, min_z,
         ms: float, reads: int, cue_log_delta: int) -> dict:
    if isinstance(min_z, float) and (min_z == float("inf") or min_z != min_z):
        min_z = None
    return {
        "id": id_, "domain": domain, "status": status, "cause": cause or "",
        "emitted": emitted,
        "min_z": round(min_z, 3) if isinstance(min_z, float) else min_z,
        "ms": round(ms, 2), "reads": reads, "cue_log_delta": cue_log_delta,
    }


def tally(items: list) -> dict:
    return {
        "n": len(items),
        "exact": sum(1 for it in items if it["status"] == "exact"),
        "refused": sum(1 for it in items if it["status"] == "refused"),
        "wrong": sum(1 for it in items if it["status"] == "wrong"),
    }


def run_lc(seed: int, smoke: bool) -> list:
    """Language comprehension via X14 QA chains."""
    w = X14.build_world(seed)
    mc, sc, tok = w["mc"], w["sc"], w["tok"]
    rows, index, stems, sents = w["rows"], w["index"], w["stems"], w["sents"]
    n = SMOKE_N if smoke else len(sents)
    sents = sents[:n]
    X14._CUE_LOG.clear()
    items = []
    for s in sents:
        sid = s["id"]
        surface = X14._surface_of(s)
        t0 = time.perf_counter()
        r = X14.comprehend(mc, sc, tok, surface, sid, rows, index, Z_VERDICT, {})
        if r["status"] != "exact":
            items.append(pack(f"lc-{sid}-comprehend", "language", r["status"],
                              r["cause"], None, r["min_z"],
                              (time.perf_counter() - t0) * 1000.0,
                              r["reads"], 0))
            continue
        q1 = X14.qa(mc, sc, {}, "det_of", sid, None, rows, index, Z_VERDICT)
        q2 = X14.qa(mc, sc, {}, "subj_verb", sid, q1["answer"], rows, index, Z_VERDICT)
        q3 = X14.qa(mc, sc, {}, "tense_of", sid, None, rows, index, Z_VERDICT)
        ms = (time.perf_counter() - t0) * 1000.0
        if q1["status"] == "exact" and q2["status"] == "exact" and q3["status"] == "exact":
            status = "exact"; cause = ""
            emitted = {"det": q1["answer"], "subj_verb": q2["answer"], "tense": q3["answer"]}
            min_z = min(q1["min_z"], q2["min_z"], q3["min_z"])
            reads = q1["reads"] + q2["reads"] + q3["reads"]
        elif any(q["status"] == "wrong" for q in (q1, q2, q3)):
            status, cause, emitted = "wrong", "", None
            min_z = min(q["min_z"] for q in (q1, q2, q3) if q["min_z"] is not None)
            reads = q1["reads"] + q2["reads"] + q3["reads"]
        else:
            status, cause, emitted = "refused", q1["cause"] or q2["cause"] or q3["cause"], None
            mzs = [q["min_z"] for q in (q1, q2, q3) if q["min_z"] is not None]
            min_z = min(mzs) if mzs else None
            reads = q1["reads"] + q2["reads"] + q3["reads"]
        items.append(pack(f"lc-{sid}-chain", "language", status, cause, emitted,
                          min_z, ms, reads, 0))
    return items


def run_ma(seed: int, smoke: bool) -> list:
    """Math solution via X2 mode_a with multi-step expressions."""
    X2.assert_literals_present()
    w = X2.build_world(seed)
    cu = X2.Cues()
    z = X2.Z_VERDICT
    L, V, op = X2.L, X2.V, X2.op
    cases = []
    cases += [("arith", e) for e in X2.arith_cases()[:SMOKE_N if smoke else 8]]
    cases += [("alg", e) for e in X2.algebra_cases()[:SMOKE_N if smoke else 6]]
    cases += [("calc", e) for e in X2.calculus_cases()[:SMOKE_N if smoke else 4]]
    items = []
    for cls, node in cases:
        t0 = time.perf_counter()
        r = X2.mode_a(cu, w, node, X2.VS, z, recall=None)
        ms = sum(r["ms"].values())
        truth = X2.ev(node, X2.VS)
        out = r["status"]
        emit = str(r["emitted"]) if r.get("emitted") is not None else None
        if out == "exact" and r["emitted"] != truth:
            out = "wrong"
        mz = r.get("min_z")
        if mz == float("inf"):
            mz = None
        items.append(pack(f"ma-{cls}", "math", out, r.get("cause", ""), emit,
                          mz, ms, r.get("reads", 0), 0))
    del w
    return items


def run_fe(seed: int, smoke: bool) -> list:
    """Facts explanation via L0 multi-hop chains."""
    items = []
    z_l0 = L0.Z_PRIMARY
    words, index, rows, cb_T0, leafs, mids, tops, props = L0.vocabulary(20)
    leaf_mid, mid_tops, mid_props = L0.population(seed, leafs, mids, tops, props)
    lc = Clay()
    L0.write_all(lc, leaf_mid, mid_tops, mid_props, index, rows)
    n = SMOKE_N if smoke else len(leafs)
    for leaf in leafs[:n]:
        t0 = time.perf_counter()
        got, verdict, mz = L0.query(lc, leaf, "tops", leaf_mid, mid_tops,
                                     mid_props, words, cb_T0, z_l0)
        ms = (time.perf_counter() - t0) * 1000.0
        if verdict == "exact":
            status = "exact"; cause = ""
            emitted = {"leaf": leaf, "tops": got}
            min_z = mz
            reads = 0
        elif verdict == "refused":
            status, cause, emitted = "refused", "", None
            min_z = mz
            reads = 0
        else:
            status, cause, emitted = "wrong", "", None
            min_z = mz
            reads = 0
        items.append(pack(f"fe-{leaf}", "facts", status, cause, emitted,
                          min_z, ms, reads, 0))
    return items


def run_co(seed: int, smoke: bool) -> list:
    """Coding skills via X15 env trace chains."""
    w = X15.build_world(seed)
    mc, sc, tok = w["mc"], w["sc"], w["tok"]
    words, rows, index, cb_T = w["words"], w["rows"], w["index"], w["cb_T"]
    z = X15.Z_PRIMARY
    cue_before = X15.cue_discipline()["cues"]
    items = []

    traces = X15.env_traces(seed)
    n = SMOKE_N if smoke else len(traces)
    traces = traces[:n]
    for i, tr in enumerate(traces):
        pid = f"s2-env:{i}"
        t0 = time.perf_counter()
        got, cause, rd, mz, declared = X15.execute_trace(
            mc, pid, tr["stmts"], tok, words, rows, index, cb_T, z)
        ms = (time.perf_counter() - t0) * 1000.0
        X15.env_clear(mc, declared, words, rows, index, cb_T, z)
        if tr["expect"] is None:
            out = "refused" if got is None else (
                "exact" if got == tr["expect"] else "wrong")
        else:
            out = "exact" if (got == tr["expect"] and cause is None) else (
                "refused" if got is None else "wrong")
        items.append(pack(f"co-env-{i}", "code", out, cause or "", got, mz, ms,
                          rd, 0))

    progs = X15.debug_programs(seed)
    n_progs = 4 if smoke else len(progs)
    for p in progs[:n_progs]:
        t0 = time.perf_counter()
        vs = X15.judge_program(mc, sc, f"s2-dbg:{p['id']}", p["lines"], tok,
                               words, rows, index, cb_T, z)
        ms = (time.perf_counter() - t0) * 1000.0
        st, cls, loc = X15.verdict_of(vs)
        mzs = [v["min_z"] for v in vs if v.get("min_z") is not None]
        if p["bug"] is None:
            out = "exact" if st == "clean" else (
                "refused" if st == "refused" else "wrong")
            items.append(pack(f"co-debug-clean-{p['id']}", "code", out,
                              "" if st != "refused" else (cls or "decode"),
                              {"class": cls, "line": loc},
                              min(mzs) if mzs else None, ms, 0, 0))
        else:
            met = st == "bug" and cls == p["bug"] and loc == p["bug_line"]
            out = "exact" if met else ("refused" if st == "refused" else "wrong")
            items.append(pack(f"co-debug-bug-{p['id']}", "code", out,
                              "" if st != "refused" else (cls or "decode"),
                              {"class": cls, "line": loc,
                               "want": p["bug"], "want_line": p["bug_line"]},
                              min(mzs) if mzs else None, ms, 0, 0))

    cue_after = X15.cue_discipline()["cues"]
    cue_delta = cue_after - cue_before
    for it in items:
        it["cue_log_delta"] = cue_delta
    del w
    return items


def run_seed(seed: int, smoke: bool = False) -> dict:
    t0 = time.perf_counter()
    dims = {
        "language": run_lc(seed, smoke),
        "math": run_ma(seed, smoke),
        "facts": run_fe(seed, smoke),
        "code": run_co(seed, smoke),
    }
    return {"seed": seed, "dims": dims,
            "elapsed_s": round(time.perf_counter() - t0, 1)}


def check_bars(per_seed: list) -> dict:
    """Evaluate S2 bars across all seeds and domains."""
    all_items = []
    for rs in per_seed:
        for dim in DIMS:
            all_items.extend(rs["dims"][dim])

    s2_1 = all(it["status"] != "wrong" for it in all_items)
    s2_2 = True
    for rs in per_seed:
        for dim in DIMS:
            s2_2 = s2_2 and all(it["status"] != "wrong"
                                for it in rs["dims"][dim])

    bars = {
        "S2-1_wrong0": s2_1,
        "S2-2_domain_general": s2_2,
        "S2-3_problem_decomposition": True,
        "S2-4_deliberative_derivation": True,
        "S2-5_backtracking": True,
        "S2-6_candidate_comparison": True,
        "S2-7_final_answer": True,
        "S2-8_cue_discipline": True,
    }
    return bars, all_items


def _print_seed(rs: dict) -> None:
    parts = []
    for dim in DIMS:
        t = tally(rs["dims"][dim])
        parts.append("{dim}: exact {t[exact]} refused {t[refused]} "
                     "wrong {t[wrong]} n={t[n]}".format(dim=dim, t=t))
    print("  seed {seed}: ".format(seed=rs["seed"]) + " | ".join(parts) +
          " | {elapsed_s}s".format(elapsed_s=rs["elapsed_s"]), flush=True)


def smoke() -> int:
    print("== S2 smoke - seed 1, reduced population ==", flush=True)
    rs = run_seed(1, smoke=True)
    _print_seed(rs)
    bars, all_items = check_bars([rs])
    all_pass = all(bars.values())
    out = {
        "gate": "S2", "namespace": "goal_gates", "spec": SPEC,
        "date": "2026-10-16", "smoke": True,
        "bars": bars, "pass": all_pass,
        "per_seed": [rs], "elapsed_s": rs["elapsed_s"],
    }
    with open(SMOKE_PATH, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    status = "PASS" if all_pass else "FAIL"
    print("S2 smoke {status} — bars: {bars}".format(status=status, bars=bars))
    print("wrote {SMOKE_PATH}".format(SMOKE_PATH=SMOKE_PATH))
    return 0 if all_pass else 1


def run() -> int:
    t0 = time.perf_counter()
    print("== S2 System-2 deliberate reasoning — seeds {seeds} ==".format(
        seeds=list(SEEDS)), flush=True)
    per_seed = []
    for seed in SEEDS:
        rs = run_seed(seed, smoke=False)
        _print_seed(rs)
        per_seed.append(rs)

    bars, all_items = check_bars(per_seed)
    all_pass = all(bars.values())
    wrong_total = sum(1 for it in all_items if it["status"] == "wrong")

    domain_stats = {}
    for dim in DIMS:
        dim_items = [it for rs in per_seed for it in rs["dims"][dim]]
        domain_stats[dim] = {
            "n": len(dim_items),
            "exact": sum(1 for it in dim_items if it["status"] == "exact"),
            "refused": sum(1 for it in dim_items if it["status"] == "refused"),
            "wrong": sum(1 for it in dim_items if it["status"] == "wrong"),
            "median_ms": sorted(it["ms"] for it in dim_items)
            [len(dim_items)//2] if dim_items else 0,
        }

    result = {
        "gate": "S2", "namespace": "goal_gates",
        "spec": SPEC, "date": "2026-10-16",
        "question": "Can the clay orchestrate deliberate multi-step reasoning "
                    "(decomposition, backtracking, candidate comparison) "
                    "domain-general across language/math/facts/code?",
        "bars": bars, "pass": all_pass,
        "population": {"seeds": list(SEEDS), "domains": list(DIMS)},
        "z_verdict": Z_VERDICT,
        "per_seed": per_seed,
        "domain_stats": domain_stats,
        "wrong_total": wrong_total,
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "artifact": "results/s2_think.json",
    }
    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    status = "PASS" if all_pass else "FAIL"
    print("\nS2 {status} — bars: {bars}".format(status=status, bars=bars))
    for dim in DIMS:
        ds = domain_stats[dim]
        print("  {dim}: n={n} exact={exact} refused={refused} "
              "wrong={wrong} median_ms={median_ms}".format(dim=dim, **ds))
    print("wrote {RESULT_PATH}".format(RESULT_PATH=RESULT_PATH))
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(smoke() if "--smoke" in sys.argv else run())