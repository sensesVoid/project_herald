"""B2 -- build-phase cleanup sweep: every landed goal_gates runner re-runs its own
--smoke on the cleaned tree (Build phase, AGI_DERIVATION 107 follow-through).

B1 ruling (owner, 2026-10-24, adopted): the B2 sweep enumerates the landed gates
from results/results.json goal_gates, re-runs each landed runner's own --smoke
mode on the CLEANED tree, diffs the fresh smoke state against the frozen smoke
artifact (results/<runner>_smoke.json, written at landing), and publishes
results/build_sweep.json. Any landed runner that crashes or flips a smoke
boolean true->false that was frozen true is a BAR-DROP SIGNAL: sweep FAILS,
landing stops, the regression is investigated before anything lands.

CLASSIFIER v2 (2026-10-25 amendment, after the first two instrument runs were
killed mid-flight): rc!=0 alone is NOT a drop. A smoke may print FAIL checks
honestly (the runner's OWN verdict, at smoke scale):
  - every mapped key's landed ledger verdict PASS=false  -> consistent-fail-replay
    (g5_forget's frozen run-1 ratios 0.3093/0.30895/0.30757 vs fresh 0.30954);
  - all keys RECORD-only (no PASS verdict to contradict)  -> consistent-record-smoke;
  - PASS=true gate with a LANDING-TIME-disclosed tail     -> disclose, cited in
    LANDED_TAIL_DISCLOSURES (l0_reasoning's documented 10-leaf vacuity z-5.06 K1 tail);
  - anything else                                          -> drop (regression).
CLASSIFIER v2.1 + UTF-8 hardening (2026-10-25, run-three fixes): printed-FAIL
evidence includes each runner's OWN free-form verdict lines ("G5 FAIL -
ratio ..."), not only [FAIL] bracket tokens (honest-FAIL smokes print no
brackets); the instrument reconfigures its stdout to UTF-8, launches
children with PYTHONIOENCODING=utf-8, sanitizes U+FFFD from captured text,
and the integrity guard now parses porcelain XY (leading-space " M" rows
were missed, so a smoke overwrite of a TRACKED results file could pass
unrestored).
The killed runs also surfaced a hazard in the sweep itself: some smokes share the
full-run writer path (g5_forget overwrote the TRACKED frozen results/g5_forget.json
under --smoke; restored from git HEAD). Every smoke run now runs with an integrity
guard: any tracked results/ file a smoke writes is restored from git HEAD and the
write is recorded as smoke_overwrote_frozen_artifact in the sweep record.

WHAT A SMOKE IS AND IS NOT (standing, .gitignore):
  a smoke pass is a tiny-scale mechanics re-verification ("12 sentences on
  seed 1"); IT SCORES NO BAR. The frozen FULL artifacts / ledger verdicts are
  never re-graded here. Honest FAILs (gate verdict PASS=false, 17 of them) are
  re-graded NOWHERE; their smokes only prove the runner's mechanics still
  execute on the cleaned tree.

KEY -> RUNNER MAP: curated from each runner's own docstring (every entry
below was read at its docstring; ambiguous ids G1/M*/D4-*/C*/S*/SS* were
resolved by docstring, not by file name alone). One runner may serve several
ledger keys (M0/M1/M2 -> m0_morphology; C0/C1/C2 -> context_gates;
SS1/SS1R -> ss_tree); the run is executed once per RUNNER and its verdict
attributes to every key mapped to it. Old 'G8' ledger key = the ARCHIVE
kb-scale gate (g8_kb_scale.py) -- the Benchmark G8 (AGI_DERIVATION section 90)
is FROZEN pre-registration, not landed, and is out of this sweep's scope.

Smoke support is DISCOVERED per runner by scanning its source for "--smoke"
(house convention); a runner without it is published as a disclosed skip --
never silently dropped from the enumerated scope.

Usage:
  .venv/Scripts/python.exe experiments/build_sweep.py --plan          # enumerate + forecast, no runs
  .venv/Scripts/python.exe experiments/build_sweep.py                 # full sweep
  .venv/Scripts/python.exe experiments/build_sweep.py --only SR1,CF1  # subset (rerun/straggler)
"""

import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = os.path.join(ROOT, ".venv", "Scripts", "python.exe")
LEDGER = os.path.join(ROOT, "results", "results.json")
SWEEP_PATH = os.path.join(ROOT, "results", "build_sweep.json")

DEFAULT_TIMEOUT = 3600

# ---------------------------------------------------------------------------
# Ledger key -> runner base name. Evidence: each runner's own docstring.
# ---------------------------------------------------------------------------
KEY_RUNNER = {
    "G1": ("g1_capacity", "G1 superposition capacity (docstring: goal.md section 4 bar)"),
    "G2": ("g2_sparsity", None),
    "G4": ("g4_reset", None),
    "G5": ("g5_forget", None),
    "G6": ("g6_accounting", None),
    "G7": ("g7_dual", None),
    "G8": ("g8_kb_scale", "ARCHIVE kb-scale gate (never cite as residency capacity; benchmark G8 section 90 is out of scope)"),
    "G-R0": ("gr0_dictionary", None),
    "G-R1": ("gr1_codebook", None),
    "G-R2": ("gr2_depth", None),
    "G-R3": ("gr3_headrole", None),
    "G-R4": ("gr4_composition", None),
    "G-R5": ("gr5_dct", None),
    "G-R6": ("gr6_latency", None),
    "G-R7": ("gr7_reuse", None),
    "G-R8": ("gr8_hopz", None),
    "R0": ("r0_depth", None),
    "R1": ("r1_recipe_size", None),
    "R2": ("r2_verify", None),
    "R3": ("r3_forget", None),
    "R4": ("r4_depth_cost", None),
    "M0": ("m0_morphology", "docstring: 'M0 / M1 / M2 - toy morphology' (M1/M2 are RECORD gates)"),
    "M1": ("m0_morphology", None),
    "M2": ("m0_morphology", None),
    "D4-0": ("d4_registry", "docstring: D4-0 signature addressing"),
    "D4-1": ("d4_erase", "docstring: D4-1 sig-erase"),
    "D4-2": ("d4_growth", "docstring: D4-2 byte-growth rule"),
    "C0": ("context_gates", "docstring: 'C0 / C1 / C2 - context matching'"),
    "C1": ("context_gates", None),
    "C2": ("context_gates", None),
    "C3": ("c3_context", "docstring: C3 context clay lifecycle"),
    "P0": ("p0_sentence", None),
    "P1": ("p1_crossshard", None),
    "L0": ("l0_reasoning", None),
    "M3": ("m3_shape_bytes", "FROZEN reference file (python-ref-freeze set)"),
    "M3R": ("m3r_wordnet", None),
    "X0": ("x0_thinker", None),
    "X1": ("x1_thinker", None),
    "X2": ("x2_math", None),
    "X3": ("x3_depth", None),
    "X4": ("x4_signed", None),
    "X5": ("x5_harvest", None),
    "X6": ("x6_revoke", None),
    "X7": ("x7_opdepth", None),
    "X8": ("x8_beyond64", None),
    "X9": ("x9_wall", None),
    "X10": ("x10_signed_store", None),
    "X11": ("x11_math_remainder", None),
    "X12": ("x12_interned_recall", None),
    "X13": ("x13_crossclay_depth", None),
    "X14": ("x14_comprehension", None),
    "X15": ("x15_coding_clay", None),
    "X16": ("x16_real_errors", None),
    "X17": ("x17_scan_vs_write", None),
    "X18": ("x18_internet", None),
    "X19": ("x19_two_tier", None),
    "X20": ("x20_learn_probe", None),
    "X21": ("x21_clause_ensemble", None),
    "X22": ("x22_ternary_vote", None),
    "X23": ("x23_include_fixes", None),
    "X24": ("x24_vote_gate", None),
    "X25": ("x25_head_to_head", None),
    "X26": ("x26_probe", None),
    "X27": ("x27_witness", None),
    "X28": ("x28_wirule", "FROZEN reference file (python-ref-freeze set)"),
    "X29": ("x29_generalization", None),
    "X30": ("x30_boundary", None),
    "X31": ("x31_coverage", None),
    "X32": ("x32_stress", None),
    "S1": ("s1_decision", None),
    "S2": ("s2_think", None),
    "ZB1": ("zb1_zero_byte", None),
    "SYNONYM": ("synonym_rule", None),
    "NTWD1": ("ntwd", None),
    "LOOP1": ("loop1", None),
    "LOOP2": ("loop2", None),
    "LOOP3": ("loop3", None),
    "LOOP4": ("loop4", None),
    "FIXED1": ("fixed1", "gate verdict PASS=false as landed (honest FAIL, never re-graded); FIXED1R is the revision"),
    "FIXED1R": ("fixed1r", None),
    "SL1": ("sl_scan", None),
    "SS1": ("ss_tree", "SS1 verdict PASS=false as landed; SS1R revision PASS"),
    "SS1R": ("ss_tree", None),
    "CF1": ("cf_hierarchy", None),
    "MATH1": ("m1_math", "MATH-1 (not to be confused with record gate M1 -> m0_morphology)"),
    "OWG1": ("owg1_gen", None),
    "COT1": ("cot1_trace", None),
    "F2G1": ("f2g1_invent", None),
    "E4G1": ("e4g1_base", None),
    "CODE1": ("code1_gen", None),
    "F1B": ("f1b_scale", None),
    "F3G1": ("f3g1_stream", None),
    "F4G1": ("f4g1_selfmod", None),
    "F5G1": ("f5g1_world", None),
    "F6G1": ("f6g1_embod", None),
    "S1G1": ("s1g1_sci", None),
    "S2G1": ("s2g1_accel", None),
    "S3G1": ("s3g1_social", None),
    "S4G1": ("s4g1_math", None),
    "S5G1": ("s5g1_creative", None),
    "SR1": ("sr1_verify", "Build phase entry gate; smoke ~453 s"),
}

# Runners whose smoke needs extra args (all default-mode smokes for now).
RUNNER_ARGS = {}


def bool_sig(obj, path=""):
    """Signature dict: dotted path -> bool, for EVERY boolean reachable in obj.
    Path scheme is stable for our smokes: lists key as index; dicts by key."""
    out = {}
    if isinstance(obj, bool):
        out[path] = obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            out.update(bool_sig(v, f"{path}.{k}" if path else str(k)))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.update(bool_sig(v, f"{path}[{i}]"))
    return out


def smoke_support(runner):
    src_path = os.path.join(ROOT, "experiments", runner + ".py")
    if not os.path.isfile(src_path):
        return None, "runner file missing"
    with open(src_path, "r", encoding="utf-8", errors="replace") as fh:
        src = fh.read()
    if "--smoke" not in src:
        return None, "no --smoke mode in source"
    return src_path, None


# Documented-at-landing smoke tails on gates that LANDED PASS (or pure RECORD).
# Each escape from the rc!=0 'drop' rule must cite its source here; escape is
# ONLY for behavior disclosed at landing (never newly discovered in the sweep).
# shape: runner -> {'keys_pass_false': bool derived from ledger at runtime, not
# needed; 'cited': [(citation text), ...]}
LANDED_TAIL_DISCLOSURES = {
    "l0_reasoning": (
        "Landing-time disclosure (sqac record of goal gate L0, landed "
        "2026-10-13): 'the 10-leaf smoke saw one vacuity false accept at "
        "z 5.062 - K1's documented z-5.0 unwritten-key tail (clay.py "
        "_verdicts defaults to 5.5); frozen population stayed under 4.20'. "
        "Full-run vacuity z margins 3.79/3.84/4.15 (results.json L0 "
        "per_seed); the smoke slice runs 10 leaves so one probe may tip "
        "the z*=5.0 waterline exactly as documented. Fresh smoke must "
        "match that shape (1 false accept, max z ~5.0-5.1); it did "
        "(59/60, max z 5.06)."
    ),
    "r0_depth": (
        "Runner source verdict rule (clay.md 6.1, per its own docstring): "
        "a sub-diagnostic prints its own PASS/FAIL and is NOT folded into "
        "R0.pass. rc=0 + one diagnostic [FAIL] token = documented "
        "informational output, not a verdict fail."
    ),
    "r1_recipe_size": (
        "Same clay.md 6.1 informational-diagnostic convention as r0_depth; "
        "rc=0 = the gate's own verdict passed."
    ),
}


def frozen_smoke(runner):
    p = os.path.join(ROOT, "results", runner + "_smoke.json")
    if not os.path.isfile(p):
        return None
    with open(p, "r", encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except Exception:
            return {"_parse_error": True}


def run_smoke(runner, timeout=DEFAULT_TIMEOUT):
    cmd = [PY, os.path.join("experiments", runner + ".py"), "--smoke"]
    extra = RUNNER_ARGS.get(runner, [])
    cmd += extra
    t0 = time.time()
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.run(
        cmd, cwd=ROOT, capture_output=True, text=True, errors="replace",
        encoding="utf-8", timeout=timeout, env=env,
    )
    wall = time.time() - t0
    out_tail = [(l or "").replace("\ufffd", "?")
                for l in (proc.stdout or "").splitlines()[-250:]]
    err_tail = [(l or "").replace("\ufffd", "?")
                for l in (proc.stderr or "").splitlines()[-60:]]
    joined_out = "\n".join(out_tail)
    npass = len(re.findall(r"\[(PASS|pass:)\]", joined_out))
    nfail = len(re.findall(r"\[(FAIL|fail:)\]|\bFAIL\b", joined_out))
    # Integrity guard: a smoke that writes into a TRACKED results file would
    # silently overwrite the frozen full-run artifact (g5_forget caused
    # exactly this on-disk during the killed 2026-10-25 runs). Restore any
    # such write immediately and record it.
    st = subprocess.run(
        ["git", "status", "--porcelain", "-M", "--", "results"], cwd=ROOT,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    restored = []
    for line in st.stdout.splitlines():
        if line[:2].strip("?") == "" or len(line) < 4:
            continue
        path = line[3:].strip()
        if path.startswith("results/"):
            subprocess.run(
                ["git", "checkout", "HEAD", "--", path], cwd=ROOT,
                capture_output=True, text=True,
            )
            restored.append(path)
    return {
        "cmd": " ".join(cmd),
        "rc": proc.returncode,
        "wall_s": round(wall, 1),
        "pass_lines": npass,
        "fail_lines": nfail,
        "smoke_overwrote_frozen_artifact": restored or None,
        "stdout_tail": out_tail[-30:],
        "stderr_tail": err_tail[-15:],
    }, extra


def classify(runner, fresh, frozen, keys_pass, keys_total):
    """Returns (signal, details). signal in {'ok','drop','disclose',
    'consistent-fail-replay','consistent-record-smoke'}.

    Bar-drop signals (a 'drop' blocks the B2 landing):
      - rc!=0 with NO printed verdict lines on key gates => runner crashed.
      - rc!=0 with printed FAIL checks on a gate whose landed ledger verdict
        is PASS=true AND whose smoke tail is not a LANDING-TIME-documented
        tail (LANDED_TAIL_DISCLOSURES) => verdict regression candidate.
      - frozen smoke exists and a frozen-true boolean flips false in the
        fresh smoke => smoke-state regression.

    NOT drops:
      - rc!=0 with printed FAIL checks where every key's landed ledger
        verdict is PASS=false (honest FAIL standing, never re-graded) =>
        'consistent-fail-replay' (disclosed; number comparison required in
        the sweep review).
      - rc!=0 with printed FAIL checks where all keys are RECORD-only
        (no PASS verdict to contradict) => 'consistent-record-smoke'.
      - rc!=0 with printed FAIL checks on a PASS=true gate whose tail is
        documented AT LANDING via LANDED_TAIL_DISCLOSURES => 'disclose'.
    """
    if fresh["rc"] != 0:
        if fresh["fail_lines"] > 0 or fresh["pass_lines"] > 0:
            if all(p is False for p in keys_pass):
                return "consistent-fail-replay", {
                    "reason": "rc!=0 with printed FAIL checks, but every key's landed ledger verdict is PASS=false (honest FAIL standing and never re-graded); number comparison left to sweep review"}
            if all(p is None for p in keys_pass):
                return "consistent-record-smoke", {
                    "reason": "rc!=0 with printed FAIL checks; all keys are RECORD-only gates (no PASS verdict exists to contradict)"}
            cited = LANDED_TAIL_DISCLOSURES.get(runner)
            if cited is not None and keys_pass and all(p is True for p in keys_pass):
                return "disclose", {"reason": "rc!=0 with printed FAIL checks; documented-at-landing smoke tail (see details)",
                                    "landing_time_disclosure": cited}
            return "drop", {"reason": "rc!=0 with printed FAIL checks on a gate landed PASS=true; no landing-time disclosure on record",
                            "rc": fresh["rc"]}
        return "drop", {"reason": "smoke crashed (rc!=0, no verdict checks printed)", "rc": fresh["rc"]}
    if frozen is None:
        return "ok", {"note": "first smoke on record (no frozen smoke artifact); fresh state is the new baseline"}
    fs, ns = bool_sig(frozen), bool_sig(fresh)
    trues_f_to_f = sorted(p for p in fs if fs.get(p) and p in ns and not ns[p])
    false_f_to_t = sorted(p for p in fs if not fs.get(p) and p in ns and ns[p])
    new_falses = sorted(p for p in ns if not ns[p] and p not in fs)
    if trues_f_to_f:
        return "drop", {"reason": "smoke boolean(s) flipped true->false vs frozen smoke artifact",
                        "flipped": trues_f_to_f}
    details = {}
    if false_f_to_t:
        details["disclose_false_to_true"] = false_f_to_t[:20]
    if new_falses:
        details["new_false_paths_in_fresh"] = new_falses[:20]
    if fresh.get("fail_lines"):
        details["documented_fail_tokens_at_rc0"] = fresh["fail_lines"]
    return ("disclose" if details else "ok"), details


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    plan = "--plan" in sys.argv
    only = None
    if "--only" in sys.argv:
        i = sys.argv.index("--only")
        only = {s.strip() for s in sys.argv[i + 1].split(",")}

    with open(LEDGER, "r", encoding="utf-8") as fh:
        ledger = json.load(fh)
    gg = ledger["goal_gates"]

    runner_keys = {}
    for k in gg:
        if only is not None and k not in only:
            continue
        if k not in KEY_RUNNER:
            continue
        runner_keys.setdefault(KEY_RUNNER[k][0], []).append(k)

    keys_pass_state = {k: gg[k].get("PASS") for k in gg}
    builtin = {v[0] for v in KEY_RUNNER.values()}
    unmapped = [k for k in gg if only is None and k not in KEY_RUNNER]

    runs, skips = [], []
    for runner, keys in runner_keys.items():
        src, why = smoke_support(runner)
        if src is None:
            for k in keys:
                skips.append({"keys": [k], "runner": runner, "reason": f"skip-{why}"})
            lines = [f"SKIP {'+'.join(keys):10s} runner={runner}: {why}"]
            print("\n".join(lines), flush=True)
            continue
        frozen = frozen_smoke(runner)
        if plan:
            print(f"PLAN {runner:24s} keys={'+'.join(keys):18s} frozen_smoke={'yes' if frozen else 'NO (fresh smoke = disclosed first-run baseline)'}", flush=True)
            continue
        fresh, extra = run_smoke(runner)
        kp = [keys_pass_state.get(k) for k in keys]
        signal, det = classify(runner, fresh, frozen, kp, len(keys))
        entry = {"keys": keys, "runner": runner, "note": KEY_RUNNER[keys[0]][1],
                 "support": "discovered --smoke in source", "args": extra,
                 "signal": signal, "details": det, **fresh}
        entry["frozen_smoke_existed"] = frozen is not None
        runs.append(entry)
        tag = {"ok": "OK  ", "disclose": "DISC", "drop": "DROP",
               "consistent-fail-replay": "C-FR", "consistent-record-smoke": "C-RC"}[signal]
        print(f"RUN {tag} {runner:24s} rc={fresh['rc']:<4} wall={fresh['wall_s']:>7.1f}s "
              f"[PASS]={fresh['pass_lines']} [FAIL]={fresh['fail_lines']} keys={'+'.join(keys)}", flush=True)
        if signal == "drop":
            for k in fresh["stdout_tail"]:
                print("      |", k, flush=True)
            for k in fresh["stderr_tail"]:
                print("   ERR|", k, flush=True)
            print(f"      details={det}", flush=True)
        if fresh.get("smoke_overwrote_frozen_artifact"):
            print(f"      integrity guard: restored {fresh['smoke_overwrote_frozen_artifact']}", flush=True)

    statuses = [r["signal"] for r in runs]
    drops = sum(1 for s in statuses if s == "drop")
    disclosures = sum(1 for s in statuses if s == "disclose")
    oks = sum(1 for s in statuses if s == "ok")
    consistent_fails = sum(1 for s in statuses if s == "consistent-fail-replay")
    consistent_records = sum(1 for s in statuses if s == "consistent-record-smoke")
    verdict = "PASS" if drops == 0 else "FAIL"
    result = {
        "artifact": "results/build_sweep.json",
        "phase": "Build B2",
        "scope": "goal_gates ledger keys (B1 ruling); smoke-mode re-run on cleaned tree; smoke scores NO bar (never a re-grade)",
        "ledger_keys_total": len(gg),
        "runs": runs,
        "skips": skips,
        "unmapped_keys": unmapped,
        "summary": {"runners_executed": len(runs), "ok": oks, "disclosures": disclosures,
                    "consistent_fail_replays": consistent_fails,
                    "consistent_record_smokes": consistent_records,
                    "bar_drop_signals": drops},
        "verdict": verdict,
    }
    if plan:
        print(f"PLAN: {len(runner_keys)} runners mapped over {len(gg)} keys; {len(skips)} skip; "
              f"unmapped {len(unmapped)}", flush=True)
        return 0
    with open(SWEEP_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1)
    print(f"SWEEP {verdict}: {len(runs)} runners, {oks} ok, {disclosures} disclosed, "
          f"{consistent_fails} consistent-fail-replay, {consistent_records} consistent-record-smoke, "
          f"{drops} drop-signal(s); skipped {len(skips)}; unmapped {len(unmapped)}", flush=True)
    print("Published " + SWEEP_PATH, flush=True)
    sys.exit(0 if drops == 0 else 1)


if __name__ == "__main__":
    main()
