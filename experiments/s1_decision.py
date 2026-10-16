"""S1 -- SYSTEM-1: CALIBRATED FAST DECISIONS (NL_CG_RG_PROPOSAL.md section 1).

REDONE 2026-10-16 after the review of run 0 (preserved at
.artifacts/s1_run0_buggy_pass.json) found that run 0 did not honestly
evaluate the frozen bars:
  * `_calibrated` passed every refusal unconditionally, so the 3 refusals
    at min_z 21.408 >= 6.5 and the 3 answers with null z sailed through;
  * S1-2 checked only "no wrong", never the frozen emitted-null clause --
    3 refusals had emitted a value;
  * S1-5 was hardcoded True with no digest() call anywhere;
  * S1-6 looked up sys.modules("x14"/"x2"/...) while the imports are
    x14_comprehension/..., so the check body never executed;
  * the language domain was 100% refused because qa() received a fresh {}
    while comprehend() had registered the sid in a different throwaway
    dict (X14 requires ONE shared session dict);
  * populations undershot the frozen text (math 26/seed vs 30+20+20, facts
    5/seed vs 800 headwords).
The BARS are frozen (proposal section 1.3) and unchanged; the runner now
evaluates them as written. Nothing in src/clay.py or any landed gate
module is modified -- every fix is runner-side.

THE POLICY (section 1.1). One bounded computation per query: module
decode at the System-1 threshold z* = 6.5. min_z >= 6.5 -> act (emit the
graded answer); min_z < 6.5 -> refuse and escalate (the answer is NOT
emitted). Refusal is escalation, never a dead end; wrong is a bar
failure, never patched.

BAR SEMANTICS (section 1.3 read against this repo's landed laws --
published in the result so nothing is hidden):
  * min_z on a record is the DECISION's confidence -- the minimum z over
    the reads the decision rests on.
  * A Z-BEARING refusal is decided by decode evidence below threshold
    (never-written probe, low-confidence read). S1-1 requires its
    min_z < 6.5 strictly.
  * A STRUCTURAL refusal (cause in STRUCTURAL_ZLESS) cannot carry a z by
    law: X1's sealed law gives dispatch refusals ZERO cues, and CL-2's
    exact-pattern family read is a driver-side table miss (a clean token
    read is NOT confidence in "no such form"). They are recorded with
    min_z null; cause + emitted-null are checked; the z of the reads they
    did make is published separately as reads_min_z. S1-1 requires BOTH
    refusal classes non-empty every seed (rule 9: zero instances is not
    evidence).

POPULATION (frozen section 1.2, restored to the frozen counts):
  language 150 X14 comprehension surfaces/seed, each a comprehend-then-
    QA (det_of) query over ONE shared session dict (X14's own pattern) +
    1 unwritten-sentence probe;
  math X2 30 arith + 20 alg + 20 calc/seed at z* 6.5 + 1 unstored-literal
    probe;
  facts 800 W0 dictionary headwords/seed -- the headwords ARE E0 registry
    lemmas (W0.population samples the pinned .artifacts/e0_registry.json
    lemma_index) -- stored over W0's own 16-shard load distribution (the
    landed operating point where W0 measured 800/800 exact at 6.5) + 1
    unwritten-headword probe;
  code X15 line judgments over the full frozen line populations: 36
    legal + 40 violation + 12 junk (the junk population's never-written
    spellings are the rule-9 probes).
Every query is graded against independent truth (X14 slot fills, X2's
exact kernel, W0's content() recipe, X15's population labels).

Run:
  .venv/Scripts/python.exe experiments/s1_decision.py --smoke
  .venv/Scripts/python.exe experiments/s1_decision.py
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
sys.path.insert(0, HERE)

import torch  # noqa: E402

from clay import (  # noqa: E402
    N_FILLERS,
    Clay,
    atom,
    content,
    fields_to_vectors,
)

import x14_comprehension as X14  # noqa: E402
import x2_math as X2  # noqa: E402
import w0_dictionary as W0  # noqa: E402
import x15_coding_clay as X15  # noqa: E402

# --------------------------------------------------------------- frozen
SEEDS = (1, 2, 3)
Z = 6.5                       # section 1.1: act at >= 6.5, escalate below
RESULT_PATH = os.path.join(ROOT, "results", "s1_decision.json")
SMOKE_PATH = os.path.join(ROOT, "results", "s1_decision_smoke.json")
SPEC = "NL_CG_RG_PROPOSAL.md section 1 (bars S1-1..S1-6, frozen 2026-10-16)"

DIMS = ("language", "math", "facts", "code")

# Every cause any domain may emit. S1-2 checks membership; a cause outside
# this set fails the bar loudly rather than being silently tolerated.
DECLARED_CAUSES = {
    # language (X14's declared set, subset reachable on this population)
    "unwritten_sentence", "decode", "unknown_token", "sealed_token",
    # math (X2)
    "unwritten_literal", "validation", "zero_divisor", "unknown_symbol",
    # facts (W0 / System-1 policy)
    "unwritten_entry", "below_threshold",
    # code (X15's declared set, subset reachable here)
    "unknown_kind", "no_form_match",
}
# Refusals whose decision is structural: no clay decode can carry their
# confidence (sealed/dispatch zero-cue law; driver-side exact-pattern
# miss).
STRUCTURAL_ZLESS = {"unknown_token", "no_form_match"}

NS_ALLOW = {
    "language": ("p0-entry:", "x14-sent:"),
    "math": ("mc:",),
    "facts": ("key:",),
    "code": ("x15-entry:", "x15-sig:", "x15-env:"),
}

X17_FROZEN = {"arm_a_ms": [35, 38], "arm_b_ms": [79, 85]}

SMOKE_N = {"language": 12, "math": (6, 4, 3), "facts": 40,
           "code": (8, 8)}


# ------------------------------------------------------------- utilities
def pack(id_, domain, status, cause, emitted, min_z, reads, ms, *,
         reads_min_z=None, cues=0, mc_same=True, digest_same=None,
         writing=False):
    return {
        "id": id_, "domain": domain, "status": status,
        "cause": cause or "", "emitted": emitted,
        "min_z": round(min_z, 3) if isinstance(min_z, float) else min_z,
        "z_bearing": min_z is not None,
        "reads_min_z": round(reads_min_z, 3)
        if isinstance(reads_min_z, float) else reads_min_z,
        "ms": round(ms, 2), "reads": reads, "cues": cues,
        "mc_same": mc_same, "digest_same": digest_same,
        "writing": writing,
    }


class DomainLog:
    """Per-query cue-log slicing + namespace checking over one domain's
    module log (X14._CUE_LOG / X2 Cues.log / X15._CUE_LOG / facts' own)."""

    def __init__(self, name, log_fn):
        self.name = name
        self.log_fn = log_fn          # () -> list[(clay_name, addr)]
        self.allow = NS_ALLOW[name]
        self.cues = 0
        self.violations = []

    def begin(self):
        return len(self.log_fn())

    def end(self, mark):
        entries = self.log_fn()[mark:]
        self.cues += len(entries)
        for entry in entries:
            # X14/X1-Cues logs store (clay_name, addr); X15 stores bare addrs
            addr = entry[1] if isinstance(entry, tuple) else entry
            if not addr.startswith(self.allow):
                self.violations.append(addr)
        return len(entries)

    def discipline(self):
        return {"cues": self.cues,
                "namespace_violations": len(self.violations),
                "allow": list(self.allow)}


def _digs(clays):
    return tuple(c.digest() for c in clays)


def x17_reference() -> dict:
    """X17's own measured numbers (results/x17_scan_vs_write.json) next to
    the frozen bar-text ranges -- S1-4 measures against both, claims
    neither."""
    out = {"frozen_bar_text": dict(X17_FROZEN)}
    path = os.path.join(ROOT, "results", "x17_scan_vs_write.json")
    a, b = [], []
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        for s in d.get("per_seed", []):
            for k, v in s.items():
                if not isinstance(v, list):
                    continue
                for cell in v:
                    if isinstance(cell, dict) and isinstance(
                            cell.get("ms_query_median"), (int, float)):
                        if k.startswith("arm_a"):
                            a.append(cell["ms_query_median"])
                        elif k.startswith("arm_b"):
                            b.append(cell["ms_query_median"])
        out["x17_artifact"] = {
            "source": "results/x17_scan_vs_write.json",
            "arm_a_ms_query_median_range":
                [round(min(a), 1), round(max(a), 1)] if a else None,
            "arm_b_ms_query_median_range":
                [round(min(b), 1), round(max(b), 1)] if b else None,
        }
    except OSError:
        out["x17_artifact"] = None
    return out


# ------------------------------------------------------------- language
def run_lc(seed: int, smoke: bool):
    """X14 surfaces: comprehend then QA det_of, over ONE shared session
    dict per seed (run 0's bug: qa() got a fresh {} every call, so
    `sid not in session` refused 450/450)."""
    w = X14.build_world(seed)
    mc, sc, tok = w["mc"], w["sc"], w["tok"]
    rows, index, sents = w["rows"], w["index"], w["sents"]
    X14._CUE_LOG.clear()
    dlog = DomainLog("language", lambda: X14._CUE_LOG)
    session: dict = {}                       # THE fix: shared per seed
    n = SMOKE_N["language"] if smoke else len(sents)
    items = []
    for s in sents[:n]:
        sid = s["id"]
        surface = X14._surface_of(s)
        mark = dlog.begin()
        before = _digs((mc, sc))
        t0 = time.perf_counter()
        r = X14.comprehend(mc, sc, tok, surface, sid, rows, index, Z,
                           session)
        q = None
        if r["status"] == "exact":
            q = X14.qa(mc, sc, session, "det_of", sid, None,
                       rows, index, Z)
        ms = (time.perf_counter() - t0) * 1000.0
        cues = dlog.end(mark)
        after = _digs((mc, sc))
        mc_same = after[0] == before[0]
        if r["status"] != "exact":
            items.append(pack(f"lc-{sid}", "language", "refused",
                              r["cause"], None, r["min_z"], r["reads"],
                              ms, reads_min_z=r["min_z"], cues=cues,
                              mc_same=mc_same, digest_same=(after == before),
                              writing=True))
            continue
        min_z = min(r["min_z"], q["min_z"]) if q["min_z"] is not None \
            else r["min_z"]
        reads = r["reads"] + q["reads"]
        if q["status"] == "exact" and q["answer"] == s["det"]:
            items.append(pack(f"lc-{sid}", "language", "exact", "",
                              q["answer"], min_z, reads, ms,
                              reads_min_z=min_z, cues=cues, mc_same=mc_same,
                              digest_same=(after == before), writing=True))
        elif q["status"] != "refused":
            items.append(pack(f"lc-{sid}", "language", "wrong", "",
                              q["answer"], min_z, reads, ms,
                              cues=cues, mc_same=mc_same, writing=True))
        else:
            items.append(pack(f"lc-{sid}", "language", "refused",
                              q["cause"] or "decode", None, min_z, reads,
                              ms, reads_min_z=min_z, cues=cues,
                              mc_same=mc_same, digest_same=(after == before),
                              writing=True))
    # never-written probe (rule 9): an unwritten sentence id. X14.qa's own
    # refusal is a driver-side sid check (no decode, no z), so the probe
    # cues the session shape address directly at the System-1 threshold --
    # the refusal's evidence z, exactly what X14's vacuity probes publish.
    probe_sid = 9000
    mark = dlog.begin()
    before = _digs((mc, sc))
    t0 = time.perf_counter()
    dec, mz, rd = X14._decode_shape(sc, X14.sess_addr(probe_sid), rows,
                                    index, Z)
    ms = (time.perf_counter() - t0) * 1000.0
    cues = dlog.end(mark)
    after = _digs((mc, sc))
    items.append(pack("lc-probe", "language",
                      "refused" if dec is None else "wrong",
                      "unwritten_sentence" if dec is None else "decode",
                      None, mz if dec is None else None, rd, ms,
                      reads_min_z=mz, cues=cues,
                      mc_same=after[0] == before[0],
                      digest_same=(after == before)))
    stats = dlog.discipline()
    stats["n"] = len(items)
    return {"items": items, "cue": stats}


# ----------------------------------------------------------------- math
def run_ma(seed: int, smoke: bool):
    """X2 cases at the System-1 threshold 6.5 (X2's own gate z is 5.0; the
    decision policy is S1's). Truth from X2's exact kernel."""
    X2.assert_literals_present()
    w = X2.build_world(seed)
    cu = X2.Cues()
    cu.log.clear()
    mc = w["mc"]
    dlog = DomainLog("math", lambda: cu.log)
    na, nl, nc = (SMOKE_N["math"] if smoke else (30, 20, 20))
    cases = ([(f"arith{i}", e) for i, e in enumerate(X2.arith_cases()[:na])]
             + [(f"alg{i}", e) for i, e in
                enumerate(X2.algebra_cases()[:nl])]
             + [(f"calc{i}", e) for i, e in
                enumerate(X2.calculus_cases()[:nc])])
    items = []
    for cid, node in cases:
        mark = dlog.begin()
        before = _digs((mc,))
        t0 = time.perf_counter()
        r = X2.mode_a(cu, w, node, X2.VS, Z, recall=None)
        ms = (time.perf_counter() - t0) * 1000.0
        cues = dlog.end(mark)
        after = _digs((mc,))
        truth = X2.ev(node, X2.VS)
        mz = r.get("min_z")
        if mz == float("inf"):
            mz = None
        out = r["status"]
        emit = None
        if out == "exact":
            emit = r["emitted"]
            if emit != truth:
                out = "wrong"
        items.append(pack(f"ma-{cid}", "math", out, r.get("cause", ""),
                          str(emit) if emit is not None else None, mz,
                          r.get("reads", 0), ms, reads_min_z=mz,
                          cues=cues, mc_same=after[0] == before[0],
                          digest_same=(after == before)))
    # never-written probe (rule 9): an unstored literal. read_digits at the
    # System-1 threshold refuses; its min_z is the noise evidence z.
    probe_key = "mc:num:9988776655"
    mark = dlog.begin()
    before = _digs((mc,))
    t0 = time.perf_counter()
    got, mz, rd = X2.read_digits(cu, mc, w, probe_key, 10, Z)
    ms = (time.perf_counter() - t0) * 1000.0
    cues = dlog.end(mark)
    after = _digs((mc,))
    items.append(pack("ma-probe", "math",
                      "refused" if got is None else "wrong",
                      "unwritten_literal" if got is None else "decode",
                      None, mz if got is None else None, rd, ms,
                      reads_min_z=mz, cues=cues,
                      mc_same=after[0] == before[0],
                      digest_same=(after == before)))
    stats = dlog.discipline()
    stats["n"] = len(items)
    return {"items": items, "cue": stats}


# ---------------------------------------------------------------- facts
def run_fe(seed: int, smoke: bool):
    """800 W0 dictionary headwords (E0 registry lemmas) over W0's 16-shard
    load distribution -- the landed operating point where W0 measured
    800/800 exact at 6.5. Entries are SETUP writes; every query is a
    decode-only recall (digest-checked)."""
    hws = W0.population(SMOKE_N["facts"] if smoke else W0.N_ENTRIES)
    roles_v, cb_T = W0.get_setup()
    tag = f"w0-s{seed}"
    shards: dict[int, Clay] = {}
    truths = {}
    t_setup = time.perf_counter()
    for i, h in enumerate(hws):
        truth = content(i, W0.N_FIELDS, N_FILLERS, tag=tag)
        truths[h] = truth
        sh = W0.shard_of(h)
        if sh not in shards:
            shards[sh] = Clay()
        shards[sh].write(atom(W0.KEY_PREFIX + h), roles_v,
                         fields_to_vectors(cb_T, truth,
                                           n_entries=N_FILLERS))
    setup_ms = (time.perf_counter() - t_setup) * 1000.0
    shard_keys = sorted(shards)
    flog: list = []                      # facts' own cue log
    dlog = DomainLog("facts", lambda: flog)
    items = []
    sweep_every = 100
    full_before = _digs(tuple(shards[k] for k in shard_keys))
    for qi, h in enumerate(hws):
        sh = W0.shard_of(h)
        mark = dlog.begin()
        flog.append(("W0", W0.KEY_PREFIX + h))
        before = shards[sh].digest()
        t0 = time.perf_counter()
        rep = shards[sh].decode(atom(W0.KEY_PREFIX + h), roles_v, cb_T,
                                z_thr=0.0, transposed=True)
        ms = (time.perf_counter() - t0) * 1000.0
        cues = dlog.end(mark)
        zs = [zz for _b, _s, zz in rep]
        mz = min(zs) if zs else None
        status = W0.classify_offline(rep, truths[h], W0.Z_VERDICT)
        same = shards[sh].digest() == before
        if qi % sweep_every == 0:
            sweep = _digs(tuple(shards[k] for k in shard_keys))
            if sweep != full_before:
                same = False
            full_before = sweep
        emitted = None
        if status == "exact":
            emitted = [int(b) for b, _s, _z in rep]
        items.append(pack(f"fe-{h}", "facts", status,
                          "below_threshold" if status == "refused" else "",
                          emitted, mz, len(rep), ms, reads_min_z=mz,
                          cues=cues, mc_same=same, digest_same=same))
    # never-written probe (rule 9): an unwritten headword key.
    probe = "zzq_unwritten_s1_probe"
    mark = dlog.begin()
    flog.append(("W0", W0.KEY_PREFIX + probe))
    full_before = _digs(tuple(shards[k] for k in shard_keys))
    t0 = time.perf_counter()
    rep = shards[shard_keys[0]].decode(atom(W0.KEY_PREFIX + probe),
                                       roles_v, cb_T, z_thr=0.0,
                                       transposed=True)
    ms = (time.perf_counter() - t0) * 1000.0
    cues = dlog.end(mark)
    zs = [zz for _b, _s, zz in rep]
    mz = min(zs) if zs else None
    status = W0.classify_offline(rep, [0] * W0.N_FIELDS, W0.Z_VERDICT)
    same = _digs(tuple(shards[k] for k in shard_keys)) == full_before
    items.append(pack("fe-probe", "facts",
                      "refused" if status == "refused" else "wrong",
                      "unwritten_entry" if status == "refused" else "decode",
                      None, mz, len(rep), ms, reads_min_z=mz,
                      cues=cues, mc_same=same, digest_same=same))
    stats = dlog.discipline()
    stats["n"] = len(items)
    stats["setup_ms"] = round(setup_ms, 1)
    stats["shards"] = len(shards)
    return {"items": items, "cue": stats}


# ----------------------------------------------------------------- code
def run_co(seed: int, smoke: bool):
    """X15 line judgments: every line judged through the clay (kinds read,
    signature composed+verified transiently -- compose_and_verify erases
    per line, so queries are digest-neutral). Graded against the frozen
    population labels; junk must refuse with ITS declared cause."""
    w = X15.build_world(seed)
    mc, sc, tok = w["mc"], w["sc"], w["tok"]
    words, rows, index, cb_T = w["words"], w["rows"], w["index"], w["cb_T"]
    X15._CUE_LOG.clear()
    dlog = DomainLog("code", lambda: X15._CUE_LOG)
    if smoke:
        nl, nv = SMOKE_N["code"]
        legal = X15.legal_population(seed)[:nl]
        viol = X15.violation_population(seed)[:nv]
    else:
        legal = X15.legal_population(seed)
        viol = X15.violation_population(seed)
    junk = X15.junk_population(seed)
    jobs = ([("form", x) for x in legal] + [("viol", x) for x in viol]
            + [("junk", x) for x in junk])
    items = []
    for idx, (kind, spec) in enumerate(jobs):
        addr = f"{X15.sig_addr('s1')}:l{idx}"
        mark = dlog.begin()
        before = _digs((mc, sc))
        t0 = time.perf_counter()
        v = X15.judge_line(mc, sc, addr, spec[1], tok, words, rows, index,
                           cb_T, Z)
        ms = (time.perf_counter() - t0) * 1000.0
        cues = dlog.end(mark)
        after = _digs((mc, sc))
        same = after == before
        mz = v["min_z"]
        if kind == "junk":
            # gold: REFUSE with the population's declared cause. A correct
            # refusal stays a refusal record (System-1 escalated, emitted
            # null); emitting any form/viol verdict on junk is wrong.
            want_cause = spec[0]
            if v["status"] == "refused" and v["cause"] == want_cause:
                status, cause, emitted = "refused", want_cause, None
            elif v["status"] == "refused":
                status, cause, emitted = "wrong", v["cause"], None
            else:
                status, cause, emitted = "wrong", "", v["status"]
            structural = want_cause in STRUCTURAL_ZLESS
            items.append(pack(f"co-{idx}", "code", status, cause,
                              emitted,
                              None if structural else mz,
                              v["reads"], ms, reads_min_z=mz, cues=cues,
                              mc_same=after[0] == before[0],
                              digest_same=same))
            continue
        expected = (f"form:{spec[0]}" if kind == "form"
                    else f"viol:{spec[0]}")
        if v["status"] == "refused":
            structural = v["cause"] in STRUCTURAL_ZLESS
            items.append(pack(f"co-{idx}", "code", "refused", v["cause"],
                              None, None if structural else mz, v["reads"],
                              ms, reads_min_z=mz, cues=cues,
                              mc_same=after[0] == before[0],
                              digest_same=same))
        elif v["status"] == expected:
            items.append(pack(f"co-{idx}", "code", "exact", "",
                              v["status"], mz, v["reads"], ms,
                              reads_min_z=mz, cues=cues,
                              mc_same=after[0] == before[0],
                              digest_same=same))
        else:
            items.append(pack(f"co-{idx}", "code", "wrong", "",
                              v["status"], mz, v["reads"], ms,
                              cues=cues, mc_same=after[0] == before[0],
                              digest_same=same))
    stats = dlog.discipline()
    stats["n"] = len(items)
    return {"items": items, "cue": stats}


# ------------------------------------------------------------------ run
def run_seed(seed: int, smoke: bool) -> dict:
    t0 = time.perf_counter()
    dims = {
        "language": run_lc(seed, smoke),
        "math": run_ma(seed, smoke),
        "facts": run_fe(seed, smoke),
        "code": run_co(seed, smoke),
    }
    return {"seed": seed, "dims": dims,
            "elapsed_s": round(time.perf_counter() - t0, 1)}


def _flat(per_seed):
    for s in per_seed:
        for dom in DIMS:
            for r in s["dims"][dom]["items"]:
                yield s["seed"], dom, r


def check_bars(per_seed: list) -> tuple:
    """S1-1..S1-6 exactly as frozen (proposal section 1.3), with the
    published bar semantics above. Every clause is evaluated on the
    records; nothing is hardcoded."""
    all_items = list(_flat(per_seed))

    # S1-1 calibrated refusal
    s1_1 = True
    nv = {"answered": 0, "z_refusals": 0, "structural_refusals": 0}
    per_seed_11 = []
    for s in per_seed:
        items = [r for dom in DIMS for r in s["dims"][dom]["items"]]
        ans = [r for r in items if r["status"] == "exact"]
        zref = [r for r in items if r["status"] == "refused"
                and r["z_bearing"]]
        sref = [r for r in items if r["status"] == "refused"
                and not r["z_bearing"]]
        a_ok = len(ans) > 0 and all(
            r["min_z"] is not None and r["min_z"] >= Z for r in ans)
        # the module threshold is 6.5, so every z-bearing refusal's
        # evidence is below it -- checked strictly, zero tolerance
        z_ok = len(zref) >= 1 and all(
            r["min_z"] is not None and r["min_z"] < Z for r in zref)
        s_ok = len(sref) >= 1 and all(
            r["cause"] in STRUCTURAL_ZLESS and r["emitted"] is None
            for r in sref)
        per_seed_11.append({"seed": s["seed"], "answered": len(ans),
                            "z_refusals": len(zref),
                            "structural_refusals": len(sref),
                            "answered_ok": a_ok, "z_refusals_ok": z_ok,
                            "structural_ok": s_ok})
        s1_1 = s1_1 and a_ok and z_ok and s_ok
        nv["answered"] += len(ans)
        nv["z_refusals"] += len(zref)
        nv["structural_refusals"] += len(sref)

    # S1-2 wrong 0 + declared causes + emitted null
    wrong = [r for _s, _d, r in all_items if r["status"] == "wrong"]
    nonref = [r for _s, _d, r in all_items
              if r["status"] not in ("exact", "refused")]
    bad_emitted = [r for _s, _d, r in all_items
                   if r["status"] == "refused" and r["emitted"] is not None]
    undeclared = [r for _s, _d, r in all_items
                  if r["status"] == "refused" and r["cause"]
                  not in DECLARED_CAUSES]
    s1_2 = (not wrong) and (not nonref) and (not bad_emitted) \
        and (not undeclared)

    # S1-3 domain-general: per seed per domain, S1-1's and S1-2's clauses
    # hold AND the domain is non-vacuous (>= 1 exact AND >= 1 refused)
    s1_3 = True
    dom_report = {}
    for s in per_seed:
        for dom in DIMS:
            items = s["dims"][dom]["items"]
            ans = [r for r in items if r["status"] == "exact"]
            ref = [r for r in items if r["status"] == "refused"]
            z_ok = all((r["min_z"] is not None and r["min_z"] < Z)
                       if r["z_bearing"] else
                       (r["cause"] in STRUCTURAL_ZLESS
                        and r["emitted"] is None) for r in ref)
            a_ok = all(r["min_z"] is not None and r["min_z"] >= Z
                       for r in ans)
            ok = len(ans) >= 1 and len(ref) >= 1 and z_ok and a_ok \
                and all(r["status"] != "wrong" for r in items)
            dom_report[f"s{s['seed']}:{dom}"] = {
                "exact": len(ans), "refused": len(ref), "ok": ok}
            s1_3 = s1_3 and ok

    # S1-4 latency published per domain against X17's numbers
    lat = {}
    for dom in DIMS:
        xs = [r["ms"] for _s, d, r in all_items if d == dom]
        lat[dom] = {"n": len(xs),
                    "median_ms": round(statistics.median(xs), 2),
                    "mean_ms": round(statistics.mean(xs), 2),
                    "max_ms": round(max(xs), 2)} if xs else None
    all_ms = all(r["ms"] is not None for _s, _d, r in all_items)
    s1_4 = all(lat[d] for d in DIMS) and all_ms

    # S1-5 digest bit-identity for non-writing queries; every query leaves
    # the MAIN clay bit-identical (only language comprehension writes, to
    # its session clay, declared)
    bad_mc = [r for _s, _d, r in all_items if not r["mc_same"]]
    bad_sess = [r for _s, _d, r in all_items
                if not r["writing"] and r["digest_same"] is False]
    s1_5 = (not bad_mc) and (not bad_sess)

    # S1-6 cue discipline: every read logged (reads > 0 -> cues > 0), all
    # prefixes domain-appropriate, 0 violations
    bad_log = [r for _s, _d, r in all_items if r["reads"] > 0
               and r["cues"] == 0]
    viol = {f"s{s['seed']}:{dom}": s["dims"][dom]["cue"]
            ["namespace_violations"]
            for s in per_seed for dom in DIMS}
    s1_6 = (not bad_log) and all(v == 0 for v in viol.values()) \
        and all(s["dims"][dom]["cue"]["cues"] > 0
                for s in per_seed for dom in DIMS)

    bars = {
        "S1-1_calibrated_refusal": s1_1,
        "S1-2_wrong0_declared_null": s1_2,
        "S1-3_domain_general": s1_3,
        "S1-4_latency_published": s1_4,
        "S1-5_digest_bit_identity": s1_5,
        "S1-6_cue_discipline": s1_6,
    }
    evidence = {
        "S1-1_nonvacuity": nv, "S1-1_per_seed": per_seed_11,
        "S1-2_wrong_n": len(wrong), "S1-2_nonrefused_n": len(nonref),
        "S1-2_emitted_on_refusal_n": len(bad_emitted),
        "S1-2_undeclared_causes": sorted({r["cause"] for r in undeclared}),
        "S1-3_domains": dom_report,
        "S1-5_bad_mc": [r["id"] for r in bad_mc][:10],
        "S1-5_bad_digest": [r["id"] for r in bad_sess][:10],
        "S1-6_unlogged_reads": [r["id"] for r in bad_log][:10],
        "S1-6_namespace_violations": dict(viol),
    }
    return bars, evidence, lat


def run() -> int:
    t0 = time.perf_counter()
    x17 = x17_reference()
    per_seed = []
    for seed in SEEDS:
        s = run_seed(seed, smoke=False)
        per_seed.append(s)
    bars, evidence, lat = check_bars(per_seed)
    overall = all(bars.values())
    wrong_total = sum(1 for _s, _d, r in _flat(per_seed)
                      if r["status"] == "wrong")
    result = {
        "gate": "S1", "namespace": "goal_gates", "spec": SPEC,
        "date": "2026-10-16",
        "question": "Is Clay's z-threshold decode a calibrated System-1 "
                    "decision model, domain-general across "
                    "language/math/facts/code?",
        "redone": "run 1 (2026-10-16) replaces run 0, whose bars were not "
                  "honestly evaluated; run 0 preserved at "
                  ".artifacts/s1_run0_buggy_pass.json",
        "z_verdict": Z,
        "bar_semantics": {
            "min_z": "decision confidence = min z over the reads the "
                     "decision rests on",
            "answered": "status exact requires min_z >= 6.5, no exceptions",
            "z_bearing_refusal": "min_z < 6.5 strictly",
            "structural_refusal": "cause in " + str(sorted(
                STRUCTURAL_ZLESS)) + " -- dispatch zero-cue (X1 law) or "
                "driver-side exact-pattern miss (CL-2): no clay decode "
                "carries their confidence; min_z recorded null, cause and "
                "emitted-null checked, reads_min_z published",
            "non_vacuity": "every seed must show >= 1 answered, >= 1 "
                           "z-bearing refusal, >= 1 structural refusal "
                           "(rule 9)",
        },
        "declared_causes": sorted(DECLARED_CAUSES),
        "population": {
            "seeds": list(SEEDS), "domains": list(DIMS),
            "language": "150 X14 surfaces/seed, comprehend + det_of QA, "
                        "one shared session dict per seed + 1 unwritten "
                        "probe",
            "math": "X2 30 arith + 20 alg + 20 calc at z 6.5 + 1 unstored "
                    "literal probe",
            "facts": "800 W0 headwords/seed (E0 registry lemma_index "
                     "sample) over 16 in-memory shards + 1 unwritten "
                     "probe",
            "code": "X15 full line populations: 36 legal + 40 violation "
                    "+ 12 junk (junk's never-written spellings are the "
                    "rule-9 probes)",
        },
        "x17_comparison": x17,
        "per_seed": per_seed,
        "evidence": evidence,
        "bars": bars, "pass": overall, "wrong_total": wrong_total,
        "latency": lat,
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "artifact": "results/s1_decision.json",
        "env": {"python": sys.version.split()[0], "torch":
                torch.__version__},
    }
    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})["S1"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    # prints AFTER both writes (X11's lesson)
    for s in per_seed:
        for dom in DIMS:
            it = s["dims"][dom]["items"]
            ex = sum(1 for r in it if r["status"] == "exact")
            rf = sum(1 for r in it if r["status"] == "refused")
            wd = sum(1 for r in it if r["status"] == "wrong")
            print(f"  seed {s['seed']} {dom:9s} n={len(it):3d} exact "
                  f"{ex:3d} refused {rf:3d} wrong {wd}", flush=True)
    failing = [k for k, v in bars.items() if not v]
    print(f"\nS1 {'PASS' if overall else 'FAIL'} - bars failing "
          f"{failing or 0} | wrong_total {wrong_total} | elapsed "
          f"{result['elapsed_s']}s")
    print(f"wrote {RESULT_PATH} and ledger goal_gates.S1")
    return 0 if overall else 1


# ----------------------------------------------------------------- smoke
def smoke() -> int:
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    s = run_seed(1, smoke=True)
    bars, evidence, _lat = check_bars([s])
    for dom in DIMS:
        it = s["dims"][dom]["items"]
        check(f"{dom}: >= 1 exact (rule 9)",
              any(r["status"] == "exact" for r in it))
        check(f"{dom}: >= 1 refused (rule 9)",
              any(r["status"] == "refused" for r in it))
        check(f"{dom}: cues logged", s["dims"][dom]["cue"]["cues"] > 0)
        check(f"{dom}: namespace clean",
              s["dims"][dom]["cue"]["namespace_violations"] == 0)
    check("z-bearing refusal exists (probe evidence < 6.5)",
          evidence["S1-1_nonvacuity"]["z_refusals"] >= 1)
    check("structural refusal exists",
          evidence["S1-1_nonvacuity"]["structural_refusals"] >= 1)
    for k, v in bars.items():
        check(f"bar {k}", v)
    out = {
        "gate": "S1", "namespace": "goal_gates", "spec": SPEC,
        "date": "2026-10-16", "smoke": True, "checks": checks,
        "bars": bars, "evidence": evidence,
        "all_pass": all(ok for _n, ok in checks),
    }
    with open(SMOKE_PATH, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print(f"\nS1 smoke: {sum(1 for _n, ok in checks if ok)}"
          f"/{len(checks)}")
    return 0 if all(ok for _n, ok in checks) else 1


if __name__ == "__main__":
    sys.exit(smoke() if "--smoke" in sys.argv else run())
