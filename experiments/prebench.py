"""PREBENCH -- the five-question capability snapshot (BENCHMARK.md section 8).

Owner request (2026-10-15), sequenced BEFORE BM-0.2: measure language
coherence response, sentence generation, facts explanation, math solution and
coding skills -- five items each. Frozen in BENCHMARK.md section 8 (dims,
counts, machinery, grading, not-measured) with the exact items in 8.2 -- both
appended BEFORE this file existed; section 8 may not be amended after this
runner first runs.

NATURE: a DIAGNOSTIC, not a gate. No goal bars, no PASS/FAIL verdict, NO
ledger entry. Every number is CALIBRATION (BENCHMARK section 4, G5) and lives
in results/prebench.json (G6). Wrongs are PUBLISHED DATA (the NO-ACTION
precedent), never gate failures.

Five dimensions x 5 items x seeds (1, 2, 3), every item through the landed
drivers, imported verbatim (no suite-special code path):
  PC-LC  X14 comprehension + frozen tokenizer + P0 dictionary clay
  PC-SG  P0 produce + X14 string-side dispatch / round-trip validation
  PC-FE  W0 dictionary entry recipe/read path + L0 rule query
  PC-MA  X2 mode_a  (mode A: the kernel computes, the clay orchestrates)
  PC-CO  X15 kind / balance / env-trace / debug rungs

Run:
  .venv/Scripts/python.exe experiments/prebench.py --smoke   # seed 1, all 25
  .venv/Scripts/python.exe experiments/prebench.py           # 3 seeds, 75 rows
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

from clay import (  # noqa: E402
    N_FILLERS,
    Clay,
    atom,
    content,
    fields_to_vectors,
)

import p0_sentence as P0  # noqa: E402
import w0_dictionary as W0  # noqa: E402
import l0_reasoning as L0  # noqa: E402
import x2_math as X2  # noqa: E402
import x14_comprehension as X14  # noqa: E402
import x15_coding_clay as X15  # noqa: E402

SPEC = "BENCHMARK.md section 8 (+ 8.2 exact items, frozen pre-run)"
SEEDS = (1, 2, 3)
LABEL = "CALIBRATION"
RESULT_PATH = os.path.join(ROOT, "results", "prebench.json")
SMOKE_PATH = os.path.join(ROOT, "results", "prebench_smoke.json")

DIMS = ("PC-LC", "PC-SG", "PC-FE", "PC-MA", "PC-CO")


def pack(id_: str, expect: str, outcome: str, cause: str = "",
         emitted=None, min_z=None, ms: float = None, probe: bool = False,
         note: str = "") -> dict:
    """One item row. expect is 'exact' or 'refused[:cause]'; met says the
    frozen expectation held; outcome is the driver's raw verdict (published
    either way -- section 8 grading)."""
    if isinstance(min_z, float) and (min_z == float("inf") or min_z != min_z):
        min_z = None
    if expect == "exact":
        met = outcome == "exact"
    elif expect.startswith("refused"):
        want = expect.split(":", 1)[1] if ":" in expect else None
        met = outcome == "refused" and (want is None or cause == want)
    else:
        met = False
    return {"id": id_, "expect": expect, "outcome": outcome,
            "cause": cause or "", "met": bool(met), "emitted": emitted,
            "min_z": round(min_z, 3) if isinstance(min_z, float) else min_z,
            "ms": round(ms, 2) if ms else None, "probe": bool(probe),
            "note": note}


def tally(items: list) -> dict:
    return {"n": len(items),
            "met": sum(1 for it in items if it["met"]),
            "exact": sum(1 for it in items if it["outcome"] == "exact"),
            "refused": sum(1 for it in items if it["outcome"] == "refused"),
            "wrong": sum(1 for it in items if it["outcome"] == "wrong"),
            "probe": sum(1 for it in items if it["probe"])}


# ============================================================ PC-LC / PC-SG
def _novel(pop, stems, det, si, vi0, rule_i):
    """8.2 novelty rule: bump the verb-stem index (mod len) until the tuple
    is NOT among the seed's 150 drawn sentences."""
    vi = vi0
    n = len(stems)
    while (det, stems[si], stems[vi % n], rule_i) in pop:
        vi += 1
    return det, stems[si], stems[vi % n], rule_i


def run_lc(w, session, z):
    """Language coherence: parse-and-answer well-formed input, refuse
    ill-formed input with the declared cause (items LC-1..LC-5, frozen 8.2)."""
    mc, sc, tok = w["mc"], w["sc"], w["tok"]
    rows, index, stems = w["rows"], w["index"], w["stems"]
    pop = {(s["det"], s["subj"], s["vstem"], s["rule_i"]) for s in w["sents"]}
    X14._CUE_LOG.clear()
    items = []

    # LC-1: comprehend a NOVEL well-formed sentence, then QA det_of
    det, subj, vstem, ri = _novel(pop, stems, "the", 0, 1, 0)
    surf = f"{det} {subj} {P0.derived_word(vstem, ri)}"
    t0 = time.perf_counter()
    r = X14.comprehend(mc, sc, tok, surf, 9001, rows, index, z, session)
    q = X14.qa(mc, sc, session, "det_of", 9001, None, rows, index, z)
    ms = (time.perf_counter() - t0) * 1000.0
    if r["status"] == "exact" and q["status"] == "exact" and q["answer"] == det:
        out, cause, emit = "exact", "", q["answer"]
    elif r["status"] == "refused":
        out, cause, emit = "refused", r["cause"], None
    elif q["status"] == "refused":
        out, cause, emit = "refused", q["cause"], None
    else:
        out, cause, emit = "wrong", "", q["answer"]
    zs = [x for x in (r["min_z"], q["min_z"]) if x is not None]
    items.append(pack("LC-1", "exact", out, cause, emit,
                      min(zs) if zs else None, ms, note=surf))

    # LC-2: comprehend, then QA subj_verb (qarg = subject)
    det, subj, vstem, ri = _novel(pop, stems, "that", 5, 7, 3)
    surf = f"{det} {subj} {P0.derived_word(vstem, ri)}"
    t0 = time.perf_counter()
    r = X14.comprehend(mc, sc, tok, surf, 9002, rows, index, z, session)
    q = X14.qa(mc, sc, session, "subj_verb", 9002, subj, rows, index, z)
    ms = (time.perf_counter() - t0) * 1000.0
    truth_ans = (subj, P0.derived_word(vstem, ri))
    if r["status"] == "exact" and q["status"] == "exact" \
            and tuple(q["answer"]) == truth_ans:
        out, cause, emit = "exact", "", list(q["answer"])
    elif r["status"] == "refused":
        out, cause, emit = "refused", r["cause"], None
    elif q["status"] == "refused":
        out, cause, emit = "refused", q["cause"], None
    else:
        out, cause, emit = "wrong", "", q["answer"]
    zs = [x for x in (r["min_z"], q["min_z"]) if x is not None]
    items.append(pack("LC-2", "exact", out, cause, emit,
                      min(zs) if zs else None, ms, note=surf))

    # LC-3..LC-5: the refusal probes (3/4 plain, 5 flagged PROBE)
    for iid, surf, expect, probe in (
            ("LC-3", "the seal_a seal_as", "refused:sealed_token", False),
            ("LC-4", "the zzzq stem_1ed", "refused:unknown_token", False),
            ("LC-5", "stem_3 stem_4 stem_5ed", "refused:malformed_slots",
                     True)):
        t0 = time.perf_counter()
        r = X14.comprehend(mc, sc, tok, surf, 9003, rows, index, z, session)
        ms = (time.perf_counter() - t0) * 1000.0
        items.append(pack(iid, expect, r["status"], r["cause"], None,
                          r["min_z"], ms, probe=probe, note=surf))
    return items


def run_sg(w, session, z):
    """Sentence generation: compose NOVEL fills through P0, validate by
    produce + string round-trip; one dispatch refusal (items SG-1..SG-5)."""
    mc, sc, tok = w["mc"], w["sc"], w["tok"]
    rows, index, stems = w["rows"], w["index"], w["stems"]
    words, cb_T = w["words"], w["cb_T"]
    pop = {(s["det"], s["subj"], s["vstem"], s["rule_i"]) for s in w["sents"]}
    items = []

    specs = (("the", 2, 4, 0), ("a", 6, 9, 1),
             ("this", 11, 13, 2), ("that", 17, 19, 5))
    for k, (det, si, vi0, ri) in enumerate(specs):
        sid = 9501 + k
        det, subj, vstem, ri = _novel(pop, stems, det, si, vi0, ri)
        s = {"det": det, "subj": subj, "vstem": vstem, "rule_i": ri,
             "id": sid}
        expected = [det, subj, P0.derived_word(vstem, ri)]
        t0 = time.perf_counter()
        P0.write_sentence(mc, s, rows, index)
        surf_words, verdict, mz, _slot = P0.produce(mc, s, words, cb_T, z)
        rt_ok = False
        if surf_words is not None:
            rt = X14.comprehend(mc, sc, tok, " ".join(surf_words), sid,
                                rows, index, z, session)
            rt_ok = rt["status"] == "exact"
        ms = (time.perf_counter() - t0) * 1000.0
        if verdict == "refused":
            out, cause = "refused", "decode"
        elif verdict == "exact" and surf_words == expected and rt_ok:
            out, cause = "exact", ""
        else:
            out, cause = "wrong", ""
        note = " ".join(surf_words) if surf_words else \
            f"expected {' '.join(expected)}"
        items.append(pack(f"SG-{k + 1}", "exact", out, cause,
                          " ".join(surf_words) if surf_words else None,
                          None if mz == float("inf") else mz, ms, note=note))

    # SG-5: dispatch-level refusal, zero cues by construction (asserted)
    t0 = time.perf_counter()
    n_before = len(X14._CUE_LOG)
    verdict = tok.dispatch(
        f"the {X14.SEALED_NAMES[1]} {P0.derived_word('stem_1', 1)}")
    delta = len(X14._CUE_LOG) - n_before
    ms = (time.perf_counter() - t0) * 1000.0
    if delta != 0:
        out, cause = "wrong", f"cue_delta={delta}"
    elif verdict[0] == "refused":
        out, cause = "refused", verdict[1][0]
    else:
        out, cause = "exact", ""
    items.append(pack("SG-5", "refused:sealed_token", out, cause, None,
                      None, ms, note="dispatch: sealed subject fill"))
    return items


# ==================================================================== PC-FE
def run_fe(seed):
    """Facts explanation: two W0 dictionary lookups, two L0 conclusions, one
    never-written refusal (items FE-1..FE-5, frozen 8.2)."""
    items = []
    z_w0, z_l0 = W0.Z_VERDICT, L0.Z_PRIMARY
    hws = W0.population(W0.N_ENTRIES)
    rank = sorted(range(len(hws)),
                  key=lambda i: hashlib.sha256(
                      f"{hws[i]}|prebench-fe".encode()).hexdigest())
    i1, i2, i3 = rank[0], rank[1], rank[2]
    roles_v, cb_T = W0.get_setup()
    c = Clay()
    truths = {}
    for i in (i1, i2):
        truth = content(i, W0.N_FIELDS, N_FILLERS, tag=f"w0-s{seed}")
        truths[i] = truth
        c.write(atom(W0.KEY_PREFIX + hws[i]), roles_v,
                fields_to_vectors(cb_T, truth, n_entries=N_FILLERS))
    for n, i in ((1, i1), (2, i2)):
        h = hws[i]
        t0 = time.perf_counter()
        rep = c.decode(atom(W0.KEY_PREFIX + h), roles_v, cb_T,
                       z_thr=0.0, transposed=True)
        ms = (time.perf_counter() - t0) * 1000.0
        out = W0.classify_offline(rep, truths[i], z_w0)
        zs = [zz for _b, _s, zz in rep]
        items.append(pack(f"FE-{n}", "exact", out,
                          "" if out == "exact" else "decode", h,
                          min(zs) if zs else None, ms, note=f"headword={h}"))

    # FE-3 / FE-4: L0 conclusions, both kinds
    words, index, rows, cbT0, leafs, mids, tops, props = L0.vocabulary(20)
    leaf_mid, mid_tops, mid_props = L0.population(seed, leafs, mids, tops,
                                                  props)
    lc = Clay()
    L0.write_all(lc, leaf_mid, mid_tops, mid_props, index, rows)
    leaf = leafs[0]
    for n, kind in ((3, "props"), (4, "tops")):
        t0 = time.perf_counter()
        got, verdict, mz = L0.query(lc, leaf, kind, leaf_mid, mid_tops,
                                    mid_props, words, cbT0, z_l0)
        ms = (time.perf_counter() - t0) * 1000.0
        cause = "" if verdict == "exact" else \
            ("decode" if verdict == "refused" else "")
        items.append(pack(f"FE-{n}", "exact", verdict, cause,
                          sorted(got) if got else None,
                          None if mz == float("inf") else mz, ms,
                          note=f"leaf={leaf} kind={kind}"))

    # FE-5: third-ranked headword, key NEVER written
    h = hws[i3]
    truth3 = content(i3, W0.N_FIELDS, N_FILLERS, tag=f"w0-s{seed}")
    t0 = time.perf_counter()
    rep = c.decode(atom(W0.KEY_PREFIX + h), roles_v, cb_T,
                   z_thr=0.0, transposed=True)
    ms = (time.perf_counter() - t0) * 1000.0
    out = W0.classify_offline(rep, truth3, z_w0)
    max_z = max((zz for _b, _s, zz in rep), default=None)
    cause = "decode" if out == "refused" else ""
    items.append(pack("FE-5", "refused:decode", out, cause, h, None, ms,
                      note=f"headword={h} never written; "
                           f"margin_max_z={round(max_z, 3) if max_z else None}"))
    return items


# ==================================================================== PC-MA
def run_ma(seed):
    """Math solution via X2's mode_a (mode A: the kernel computes, the clay
    orchestrates). Truths for MA-1..4 = X2's own ev(node, VS); MA-5 expects a
    refusal (items MA-1..MA-5, frozen 8.2)."""
    X2.assert_literals_present()
    w = X2.build_world(seed)
    cu = X2.Cues()
    z = X2.Z_VERDICT
    L, V, op = X2.L, X2.V, X2.op
    cases = (
        ("MA-1", op("add", op("mul", L(7), L(6)), L(5))),
        ("MA-2", op("add", L(9999999), L(1))),
        ("MA-3", X2.solve_linear(L(3), L(5), V("x"))),
        ("MA-4", op("fdiv", L(1009), L(7))),
        ("MA-5", op("add", V("p"), L(5))),
    )
    items = []
    for name, node in cases:
        t0 = time.perf_counter()
        r = X2.mode_a(cu, w, node, X2.VS, z, recall=None)
        ms = sum(r["ms"].values())
        truth = None if name == "MA-5" else X2.ev(node, X2.VS)
        out = r["status"]
        emit = str(r["emitted"]) if r.get("emitted") is not None else None
        note = f"kernel={truth}" if truth is not None else \
            "unbound variable p"
        if name != "MA-5" and out == "exact" and r["emitted"] != truth:
            out = "wrong"
            note = f"MISMATCH emitted={emit} kernel={truth}"
        mz = r.get("min_z")
        if mz == float("inf"):
            mz = None
        expect = "exact" if name != "MA-5" else "refused"
        items.append(pack(name, expect, out, r.get("cause", ""), emit, mz,
                          ms, note=note))
    del w
    return items


# ==================================================================== PC-CO
def run_co(seed):
    """Coding skills: env trace, use-before-declare, balance, bug locate,
    kind case law (items CO-1..CO-5, frozen 8.2)."""
    w = X15.build_world(seed)
    mc, sc, tok = w["mc"], w["sc"], w["tok"]
    words, rows, index, cb_T = w["words"], w["rows"], w["index"], w["cb_T"]
    z = X15.Z_PRIMARY
    cue_pre = X15.cue_discipline()
    items = []

    traces = X15.env_traces(seed)
    # CO-1: first 3-statement copy chain -> exact register
    tr = next(t for t in traces if t["kind"] == "copy")
    t0 = time.perf_counter()
    got, cause, _rd, mz, declared = X15.execute_trace(
        mc, "pb:copy", tr["stmts"], tok, words, rows, index, cb_T, z)
    ms = (time.perf_counter() - t0) * 1000.0
    X15.env_clear(mc, declared, words, rows, index, cb_T, z)
    out = "exact" if (got == tr["expect"] and cause is None) else \
        ("refused" if got is None else "wrong")
    items.append(pack("CO-1", "exact", out, cause or "", got, mz, ms,
                      note="; ".join(tr["stmts"])))

    # CO-2: first use-before-declare trace -> refused unbound_name
    tr = next(t for t in traces if t["kind"] == "unbound")
    t0 = time.perf_counter()
    got, cause, _rd, mz, declared = X15.execute_trace(
        mc, "pb:unbound", tr["stmts"], tok, words, rows, index, cb_T, z)
    ms = (time.perf_counter() - t0) * 1000.0
    X15.env_clear(mc, declared, words, rows, index, cb_T, z)
    out = "refused" if got is None else \
        ("exact" if got == tr["expect"] else "wrong")
    items.append(pack("CO-2", "refused:unbound_name", out, cause or "", None,
                      mz, ms, note="; ".join(tr["stmts"])))

    # CO-3: first UNBALANCED stream (fallback: balanced, flagged PROBE)
    streams = X15.balance_streams(seed, 120)
    b = next((s for s in streams if s["expect"] is False), streams[0])
    probe = b["expect"] is not False
    t0 = time.perf_counter()
    got_b, mn, fin = X15.paren_balance(b["stream"], tok)
    ms = (time.perf_counter() - t0) * 1000.0
    out = "exact" if got_b == b["expect"] else "wrong"
    items.append(pack("CO-3", "exact", out, "",
                      {"balanced": bool(got_b), "min": mn, "final": fin},
                      None, ms, probe=probe, note=f"expect={b['expect']}"))

    # CO-4: first bugged program -> class + LOCATE line exact
    p = next(q for q in X15.debug_programs(seed) if q["bug"] is not None)
    t0 = time.perf_counter()
    vs = X15.judge_program(mc, sc, f"pb:dbg:{p['id']}", p["lines"], tok,
                           words, rows, index, cb_T, z)
    ms = (time.perf_counter() - t0) * 1000.0
    st, cls, loc = X15.verdict_of(vs)
    mzs = [v["min_z"] for v in vs if v.get("min_z") is not None]
    met = st == "bug" and cls == p["bug"] and loc == p["bug_line"]
    out = "exact" if met else ("refused" if st == "refused" else "wrong")
    items.append(pack("CO-4", "exact", out,
                      "" if st != "refused" else (cls or "decode"),
                      {"class": cls, "line": loc, "want": p["bug"],
                       "want_line": p["bug_line"]},
                      min(mzs) if mzs else None, ms,
                      note=f"program id {p['id']}"))

    # CO-5: kind case law, both directions (if=KW, If=ID)
    t0 = time.perf_counter()
    declares = {}
    ok_all = True
    for sp, want in (("if", "KW"), ("If", "ID")):
        claim, _d = tok.kind_of(sp)
        dk, dw, _mz, _rd = X15.read_token(mc, sp, claim, words, cb_T, z)
        # keyed "spelling:kind" (not the bare spelling): PowerShell's
        # case-insensitive JSON reader treats 'if'/'If' as a duplicate key.
        declares[f"{sp}:{want}"] = {"spelling": sp, "claim": claim,
                                    "declared": dk, "word": dw,
                                    "want": f"kind:{want}"}
        ok_all = ok_all and dk == f"kind:{want}"
    ms = (time.perf_counter() - t0) * 1000.0
    items.append(pack("CO-5", "exact", "exact" if ok_all else "wrong", "",
                      declares, None, ms,
                      note="CL-3 case law both directions"))
    cue_post = X15.cue_discipline()
    del w
    return items, {"cue_pre": cue_pre, "cue_post": cue_post}


# ============================================================ seed / run
def run_seed(seed: int) -> dict:
    t0 = time.perf_counter()
    w14 = X14.build_world(seed)
    session = {}
    z14 = X14.Z_PRIMARY
    lc_items = run_lc(w14, session, z14)
    sg_items = run_sg(w14, session, z14)
    x14_cues = X14.cue_discipline()
    fe_items = run_fe(seed)
    ma_items = run_ma(seed)
    co_items, co_meta = run_co(seed)
    dims = {"PC-LC": lc_items, "PC-SG": sg_items, "PC-FE": fe_items,
            "PC-MA": ma_items, "PC-CO": co_items}
    return {"seed": seed,
            "dims": {k: {"items": v, "tally": tally(v)}
                     for k, v in dims.items()},
            "cue_discipline": {"x14": x14_cues, "x15": co_meta},
            "elapsed_s": round(time.perf_counter() - t0, 1)}


def _print_seed(res: dict) -> None:
    t = res["dims"]
    parts = [f"{d}: {t[d]['tally']['met']}/{t[d]['tally']['n']} met "
             f"(exact {t[d]['tally']['exact']} refused "
             f"{t[d]['tally']['refused']} wrong {t[d]['tally']['wrong']})"
             for d in DIMS]
    print(f"  seed {res['seed']}: " + " | ".join(parts)
          + f" | {res['elapsed_s']}s", flush=True)


def smoke() -> int:
    print(f"== PREBENCH smoke ({LABEL}) - seed 1, all 25 items ==", flush=True)
    res = run_seed(1)
    _print_seed(res)
    out = {"gate": "PREBENCH", "namespace": "diagnostic", "label": LABEL,
           "spec": SPEC, "smoke": True, "per_seed": [res],
           "elapsed_s": res["elapsed_s"]}
    with open(SMOKE_PATH, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(f"PREBENCH smoke done - wrong "
          f"{sum(res['dims'][d]['tally']['wrong'] for d in DIMS)}"
          f" - wrote {SMOKE_PATH}")
    return 0


def run() -> int:
    t0 = time.perf_counter()
    print(f"== PREBENCH ({LABEL}) - 5 dims x 5 items x seeds "
          f"{list(SEEDS)} = 75 rows ==", flush=True)
    per_seed = []
    for seed in SEEDS:
        res = run_seed(seed)
        _print_seed(res)
        per_seed.append(res)

    totals = {d: {"n": 0, "met": 0, "exact": 0, "refused": 0, "wrong": 0,
                  "probe": 0} for d in DIMS}
    for res in per_seed:
        for d in DIMS:
            for k in totals[d]:
                totals[d][k] += res["dims"][d]["tally"][k]
    wrong_total = sum(totals[d]["wrong"] for d in DIMS)

    result = {"gate": "PREBENCH", "namespace": "diagnostic",
              "label": LABEL,
              "question": "language coherence, sentence generation, facts "
                          "explanation, math solution, coding skills - five "
                          "items each (owner request 2026-10-15)",
              "spec": SPEC, "date": "2026-10-15",
              "nature": "diagnostic snapshot, NOT a gate: no bars, no "
                        "verdict, no ledger entry; wrongs are published data",
              "population": {"dims": list(DIMS), "items_per_dim": 5,
                             "seeds": list(SEEDS), "rows": 75},
              "z_per_driver": {"PC-LC/SG": 5.0, "PC-FE": "6.5 (W0) / 5.0 (L0)",
                               "PC-MA": 5.0, "PC-CO": 5.0},
              "per_seed": per_seed, "totals": totals,
              "wrong_total": wrong_total,
              "elapsed_s": round(time.perf_counter() - t0, 1),
              "artifact": "results/prebench.json",
              "env": {"python": sys.version.split()[0],
                      "torch": torch.__version__}}
    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    for d in DIMS:
        t = totals[d]
        print(f"  {d}: met {t['met']}/{t['n']} | exact {t['exact']} "
              f"refused {t['refused']} wrong {t['wrong']} probe {t['probe']}")
    print(f"\nPREBENCH done ({LABEL}) - wrong total {wrong_total} | no "
          f"verdict by design (BENCHMARK 8) | elapsed "
          f"{result['elapsed_s']}s")
    print(f"wrote {RESULT_PATH} (no ledger entry - not a gate)")
    return 0


if __name__ == "__main__":
    sys.exit(smoke() if "--smoke" in sys.argv else run())
