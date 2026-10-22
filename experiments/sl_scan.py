"""SL - scan-time learning (board card G4 / AGI_PROPOSAL Task 1).

Bars are FROZEN in specs/AGI_DERIVATION.md section 89 (2026-10-23, before
this file existed). Scan IS the learning:

  scan      one pass over the arrival stream; every arrival gets ONE cheap
            single-source check (arrival fields == the source value derived
            from the seed+key tag -- C3's planted-truth pattern, never
            stored). NO multi-source voting exists anywhere in the scan path.
  store     first sight stores tentatively: 0.4 on check-pass, 0.1 on fail
            (owner-ruled initial confidence; the arrived fields are stored
            either way -- "tentative, likely wrong").
  re-encounter
            match -> +0.2 (cap 1.0); mismatch -> exact correction
            (erase+rewrite) + reset 0.3; check-fail -> nothing. At most ONE
            transition per concept per scan (the first qualifying arrival),
            so arrival multiplicity (~417/scan/concept) cannot double-count
            boosts (declared 89.2.3).
  decay     absent from a scan -> -0.05 at that scan's close (owner-ruled),
            quantized to 2 dp so band edges stay exact (declared 89.2.5).
  query     confidence FIRST (a refused query costs 0 clay reads): >= 0.7
            emit (only if the decode is exact), [0.3, 0.7) refuse
            low_confidence, < 0.3 or no slot refuse unvalidated. No
            decide-stage coupling (declared 89.2.6).

Population (89.3, probe-pinned by .artifacts/diag_sl_probe.py pre-draft):
60 concepts x 5 classes (clean 24 / transient 9 / persistent 9 / young 9 /
stale 9), 4 scans x 25,000 arrivals, 10 never-written probes, 6 checkpoints
(setup + 4 scan closes + run end).

Run:
  .venv/Scripts/python.exe experiments/sl_scan.py --smoke
  .venv/Scripts/python.exe experiments/sl_scan.py

House pattern: writes results/sl_scan.json, updates ledger goal_gates.SL1,
exits 0 on PASS / 1 on FAIL. Fresh process per seed (89.3): the default run
spawns `--seed N` subprocesses and aggregates their records.

Pre-verdict repair (smoke stage, BEFORE any gate data; disclosed per house
law 5, no bar text moved): first-sight did not consume the concept's
per-scan transition slot (89.2.3), so same-scan re-arrivals added a second
transition in scan 1 (initial 0.6 vs frozen 0.4, boosts 141 vs frozen 99,
young-class at 0.70 instead of 0.50). Fixed by marking `seen` at the
first-sight store -- scan 1's transition IS the store. All frozen
predictions unchanged; found by `--smoke`, fixed before the first gate run.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from clay import CLAY_BYTES, Clay  # noqa: E402

import c3_context as c3ctx  # noqa: E402  (landed M3/C3 machinery)

SPEC = "AGI_DERIVATION.md section 89 (bars SL-1..SL-8)"
SEEDS = (1, 2, 3)
C = 60                    # resident concepts (89.3)
A_SCAN = 25_000           # arrivals per scan (89.3, probe-pinned)
N_SCAN = 4
N_PROBE = 10
Z = c3ctx.Z_VERDICT       # 5.0
EMIT_TH = 0.7
LOW_TH = 0.3
CLASS_NAMES = ("clean", "transient", "persistent", "young", "stale")
CLASS_N = {"clean": 24, "transient": 9, "persistent": 9, "young": 9,
           "stale": 9}
PRESENT_SCANS = {"clean": (0, 1, 2, 3), "transient": (0, 1, 2, 3),
                 "persistent": (0, 1, 2, 3), "young": (0, 1), "stale": (0,)}
EXPECT_FINAL = {"clean": 1.0, "transient": 0.7, "young": 0.50,
                "stale": 0.25, "persistent": 0.1}
# frozen predictions (89.5): exact outcome counts of the clean run
P_INITIAL_PASS, P_INITIAL_FAIL = 42, 18      # 0.4 / 0.1 after scan 1
P_BOOSTS, P_MISMATCH = 99, 9
P_EMIT, P_LOW, P_UNVAL = 33, 9, 18
SANDBOX = os.path.join(ROOT, ".artifacts", "sl_sandbox")
CLAY_FILE = "sl_clay.bin"


# --------------------------------------------------------------- population
def _h(tag: str) -> int:
    return int(hashlib.sha256(tag.encode()).hexdigest(), 16)


def q(x: float) -> float:
    """2-dp quantization (declared 89.2.5): band edges stay exact."""
    return round(x, 2)


def name_of(i: int) -> str:
    return f"key:sl:{i}"


def build_pop(seed: int):
    order = sorted(range(C), key=lambda i: _h(f"slscan|{seed}|cls|{i}"))
    cls: dict[int, str] = {}
    pos = 0
    for cname in CLASS_NAMES:
        for i in order[pos:pos + CLASS_N[cname]]:
            cls[i] = cname
        pos += CLASS_N[cname]
    truths = {i: c3ctx.truth(seed, 0, i, 0) for i in range(C)}
    tamped = {i: c3ctx.truth(seed, 1, i, 0) for i in range(C)}
    streams: list[list[int]] = []
    for s in range(N_SCAN):
        present = sorted(i for i in range(C)
                         if s in PRESENT_SCANS[cls[i]])
        stream = [present[_h(f"slscan|{seed}|arr|{s}|{j}") % len(present)]
                  for j in range(A_SCAN)]
        missing = [i for i in present if i not in set(stream)]
        if missing:   # astronomically impossible; a population defect if hit
            raise SystemExit(f"seed {seed} scan {s}: absent arrivals {missing}")
        streams.append(stream)
    return cls, truths, tamped, streams


def carried(i: int, s: int, cls, truths, tamped) -> list[int]:
    """The fields this arrival carries (89.3 schedules)."""
    if cls[i] == "persistent" or (s == 0 and cls[i] == "transient"):
        return tamped[i]
    return truths[i]


# ---------------------------------------------------------------- sandbox
def snap() -> list:
    out = []
    for root, _dirs, files in os.walk(SANDBOX):
        for fn in sorted(files):
            p = os.path.join(root, fn)
            out.append((os.path.relpath(p, SANDBOX), os.path.getsize(p)))
    return sorted(out)


def ckpt_save(clay: Clay) -> list:
    clay.save(os.path.join(SANDBOX, CLAY_FILE))
    return snap()


def sandbox_setup(clay: Clay) -> list:
    shutil.rmtree(SANDBOX, ignore_errors=True)
    os.makedirs(SANDBOX, exist_ok=True)
    return ckpt_save(clay)


# ---------------------------------------------------------------- the scan
def run_scan(cls, truths, tamped, streams, clay, sesh, *,
             check_on=True, reencounter_on=True, decay_on=True,
             flat05=False, on_close=None) -> dict:
    state: dict[int, dict] = {}
    audit_total = {"first_sight": 0, "transition": 0, "consistency": 0,
                   "check_fail": 0}
    boosts = mismatches = 0
    scan_metrics = []
    initial = None
    for s in range(N_SCAN):
        present = set(i for i in range(C) if s in PRESENT_SCANS[cls[i]])
        seen: set[int] = set()
        audit = {k: 0 for k in audit_total}
        t0 = time.perf_counter()
        for i in streams[s]:
            fields = carried(i, s, cls, truths, tamped)
            ok = (not check_on) or (fields == truths[i])   # single-source
            if i not in state:
                conf = 0.5 if flat05 else (0.4 if ok else 0.1)
                sesh.write(name_of(i), fields)
                state[i] = {"conf": q(conf), "stored": list(fields)}
                audit["first_sight"] += 1
                # 89.2.3: the first-sight STORE is this scan's one transition
                # for the concept; later in-scan arrivals are consistency
                # re-confirmations, never boosts (pre-verdict repair, 89.8).
                seen.add(i)
                continue
            st = state[i]
            if not ok:
                audit["check_fail"] += 1
                continue
            if fields == st["stored"]:
                if i in seen or not reencounter_on:
                    audit["consistency"] += 1
                else:
                    st["conf"] = q(min(1.0, st["conf"] + 0.2))
                    audit["transition"] += 1
                    boosts += 1
                    seen.add(i)
            else:
                if i in seen or not reencounter_on:
                    audit["consistency"] += 1
                else:
                    sesh.undo(name_of(i), st["stored"])     # exact correction
                    sesh.write(name_of(i), fields)
                    st["stored"] = list(fields)
                    st["conf"] = 0.3
                    audit["transition"] += 1
                    mismatches += 1
                    seen.add(i)
        wall = time.perf_counter() - t0
        if sum(audit.values()) != A_SCAN:
            raise SystemExit(f"scan {s}: audit {sum(audit.values())} != "
                             f"{A_SCAN} (undefined outcomes)")
        for k in audit:
            audit_total[k] += audit[k]
        if decay_on:
            for i, st in state.items():
                if i not in present:
                    st["conf"] = q(max(0.0, st["conf"] - 0.05))
        if s == 0:
            initial = {i: st["conf"] for i, st in state.items()}
        scan_metrics.append({"scan": s + 1, "arrivals": len(streams[s]),
                             "wall_s": round(wall, 4),
                             "rate": round(len(streams[s]) / wall, 1),
                             "us_per_arrival": round(wall / len(streams[s])
                                                     * 1e6, 2),
                             "audit": dict(audit)})
        if on_close is not None:
            on_close()
    return {"state": state, "initial": initial, "audit": audit_total,
            "boosts": boosts, "mismatches": mismatches,
            "scans": scan_metrics}


# ----------------------------------------------------------------- queries
def run_query(seed, cls, state, truths, tamped, clay, *, probes=True) -> dict:
    order = sorted(range(C), key=lambda i: _h(f"slscan|{seed}|qry|{i}"))
    eligible = [i for i in order if state[i]["conf"] >= EMIT_TH]
    low = [i for i in order
           if LOW_TH <= state[i]["conf"] < EMIT_TH]
    unval = [i for i in order if state[i]["conf"] < LOW_TH]
    t0 = time.perf_counter()
    reads = (c3ctx.read(clay, [name_of(i) for i in eligible], Z)
             if eligible else [])
    read_ms = (time.perf_counter() - t0) * 1000
    emitted = exact = wrong = decode_refused = 0
    min_z_emit = None
    emitted_rows = []
    for i, g in zip(eligible, reads):
        if "v" in g:
            decode_refused += 1
            continue
        ok = g["idxs"] == truths[i]
        emitted += 1
        exact += int(ok)
        wrong += int(not ok)
        min_z_emit = g["zmax"] if min_z_emit is None else min(min_z_emit,
                                                              g["zmax"])
        emitted_rows.append({"i": i, "class": cls[i], "exact": ok,
                             "z": round(g["zmax"], 3)})
    out = {"eligible": len(eligible), "low_conf": len(low),
           "unvalidated": len(unval), "emitted": emitted, "exact": exact,
           "wrong": wrong, "decode_refused": decode_refused,
           "min_z_emit": None if min_z_emit is None
           else round(min_z_emit, 3),
           "read_ms": round(read_ms, 2),
           "eligible_persistent":
               sum(1 for i in eligible if cls[i] == "persistent"),
           "emitted_rows": emitted_rows}
    if probes:
        pn = [f"key:sl:p{j}" for j in range(N_PROBE)]
        t1 = time.perf_counter()
        pr = c3ctx.read(clay, pn, Z)
        out["probe_ms"] = round((time.perf_counter() - t1) * 1000, 2)
        out["probe_accepted"] = sum(1 for g in pr if "v" not in g)
        out["probe_zmax"] = round(max(g["zmax"] for g in pr), 3)
    return out


# --------------------------------------------------------------- one seed
def run_seed(seed: int) -> dict:
    t_seed = time.perf_counter()
    cls, truths, tamped, streams = build_pop(seed)
    clay = Clay()
    h0 = clay.digest()
    sesh = c3ctx.Session(clay)

    snaps = [sandbox_setup(clay)]                     # checkpoint 1: setup
    scan = run_scan(cls, truths, tamped, streams, clay, sesh,
                    on_close=lambda: snaps.append(ckpt_save(clay)))

    initial = scan["initial"]
    init04 = sum(1 for c in initial.values() if c == 0.4)
    init01 = sum(1 for c in initial.values() if c == 0.1)
    state = scan["state"]
    finals_ok = all(state[i]["conf"] == EXPECT_FINAL[cls[i]]
                    for i in range(C))
    class_finals = {cn: sorted({state[i]["conf"] for i in range(C)
                                if cls[i] == cn}) for cn in CLASS_NAMES}

    qry = run_query(seed, cls, state, truths, tamped, clay)

    # lifecycle: session close -> H0, leak probes, final checkpoint
    sesh.close()
    end_digest = clay.digest() == h0
    snaps.append(ckpt_save(clay))                     # checkpoint 6: run end
    disk = Clay.load(os.path.join(SANDBOX, CLAY_FILE))
    disk_ok = disk.digest() == h0
    all_names = [name_of(i) for i in range(C)] + \
        [f"key:sl:p{j}" for j in range(N_PROBE)]
    lk = c3ctx.read(clay, all_names, Z)
    leak_accepted = sum(1 for g in lk if "v" not in g)
    leak_zmax = round(max(g["zmax"] for g in lk), 3)

    ckpt_ok = (len(snaps) == 6 and all(s == snaps[0] for s in snaps)
               and snaps[0] == [(CLAY_FILE, CLAY_BYTES)])

    # ---- SL-1..SL-8 (frozen §89.4)
    sl1 = all(m["rate"] >= 10_000 for m in scan["scans"])
    audit = scan["audit"]
    sl2 = (len(initial) == C and init04 == P_INITIAL_PASS
           and init01 == P_INITIAL_FAIL and audit["first_sight"] == C
           and sum(audit.values()) == N_SCAN * A_SCAN
           and all(m["arrivals"] == A_SCAN for m in scan["scans"]))
    sl3 = (scan["boosts"] == P_BOOSTS and finals_ok)
    sl4 = (scan["mismatches"] == P_MISMATCH
           and all(state[i]["stored"] == truths[i]
                   for i in range(C) if cls[i] == "transient")
           and qry["eligible_persistent"] == 0 and qry["wrong"] == 0)
    stale_unval = sum(1 for i in state if cls[i] == "stale"
                      and state[i]["conf"] < LOW_TH)
    young_low = sum(1 for i in state if cls[i] == "young"
                    and LOW_TH <= state[i]["conf"] < EMIT_TH)
    persist_unval = sum(1 for i in state if cls[i] == "persistent"
                        and state[i]["conf"] < LOW_TH)
    sl5 = (stale_unval == CLASS_N["stale"] and young_low == CLASS_N["young"]
           and persist_unval == CLASS_N["persistent"]
           and qry["unvalidated"] == P_UNVAL)
    sl6 = ckpt_ok
    sl7 = end_digest and disk_ok and leak_accepted == 0 and ckpt_ok
    sl8 = (qry["wrong"] == 0 and qry["exact"] == P_EMIT
           and qry["emitted"] == P_EMIT
           and qry["low_conf"] == P_LOW
           and qry["unvalidated"] == P_UNVAL
           and qry["decode_refused"] == 0
           and qry.get("probe_accepted", 1) == 0)

    bars = {"SL-1_rate": sl1, "SL-2_initial_audit": sl2,
            "SL-3_boosts": sl3, "SL-4_correction": sl4,
            "SL-5_decay_bands": sl5, "SL-6_zero_bytes": sl6,
            "SL-7_lifecycle": sl7, "SL-8_wrong0": sl8}

    preds = {
        "P1_rate": sl1,
        "P2_initial_audit": init04 == P_INITIAL_PASS
        and init01 == P_INITIAL_FAIL and sum(audit.values())
        == N_SCAN * A_SCAN,
        "P3_boosts_finals": scan["boosts"] == P_BOOSTS and finals_ok,
        "P4_corrections": scan["mismatches"] == P_MISMATCH
        and qry["wrong"] == 0,
        "P5_decay_values": class_finals["stale"] == [0.25]
        and class_finals["young"] == [0.50],
        "P6_query": (qry["emitted"] == P_EMIT and qry["exact"] == P_EMIT
                     and qry["wrong"] == 0 and qry["low_conf"] == P_LOW
                     and qry["unvalidated"] == P_UNVAL
                     and qry["probe_accepted"] == 0
                     and (qry["min_z_emit"] or 0) >= Z),
        "P7_bytes_lifecycle": sl6 and sl7,
        "P8_latency_published": all("rate" in m for m in scan["scans"])
        and "read_ms" in qry,
    }

    # ---- mutations (89.6, must flip)
    muts = {}
    for kind in ("a", "b", "c"):
        kw = {"a": dict(check_on=False, flat05=True),
              "b": dict(reencounter_on=False),
              "c": dict(decay_on=False)}[kind]
        mclay = Clay()
        msesh = c3ctx.Session(mclay)
        mscan = run_scan(cls, truths, tamped, streams, mclay, msesh, **kw)
        mqry = run_query(seed, cls, mscan["state"], truths, tamped, mclay,
                         probes=False)
        mstate = mscan["state"]
        if kind == "a":
            value = mqry["wrong"]                 # predicted 9
            flip = value >= 1                     # clean run: wrong 0
        elif kind == "b":
            value = mqry["emitted"]               # predicted 0 (clean 33)
            flip = value == 0
        else:
            value = sum(1 for i in mstate if cls[i] == "stale"
                        and mstate[i]["conf"] < LOW_TH)   # clean 9 -> 0
            flip = value == 0
        muts[kind] = {"value": value, "flip": flip,
                      "emitted": mqry["emitted"], "wrong": mqry["wrong"],
                      "low_conf": mqry["low_conf"],
                      "unvalidated": mqry["unvalidated"]}

    return {
        "seed": seed,
        "population": {"C": C, "classes": CLASS_N,
                       "arrivals_per_scan": A_SCAN,
                       "arrivals_total": N_SCAN * A_SCAN},
        "initial": {"conf_0.4": init04, "conf_0.1": init01},
        "audit": audit,
        "boosts": scan["boosts"], "mismatches": scan["mismatches"],
        "class_finals": {k: v for k, v in class_finals.items()},
        "scans": scan["scans"],
        "query": {k: v for k, v in qry.items() if k != "emitted_rows"},
        "stale_unvalidated": stale_unval,
        "lifecycle": {"end_digest_h0": end_digest, "disk_digest_h0": disk_ok,
                      "leak_accepted": leak_accepted,
                      "leak_zmax": leak_zmax,
                      "checkpoints": len(snaps),
                      "ckpt_identical": ckpt_ok,
                      "bytes": snaps[0][0][1] if snaps[0] else 0,
                      "session_writes": sesh.writes_total,
                      "session_undos": sesh.undos_total},
        "bars": bars, "predictions": preds, "mutations": muts,
        "elapsed_s": round(time.perf_counter() - t_seed, 1),
    }


# ----------------------------------------------------------------- output
def summarize(r: dict) -> str:
    bars_bad = [k for k, v in r["bars"].items() if not v]
    rates = [m["rate"] for m in r["scans"]]
    mu = r["mutations"]
    return (f"  seed {r['seed']}: rate min {min(rates):,.0f}/s | "
            f"initial {r['initial']['conf_0.4']}/"
            f"{r['initial']['conf_0.1']} | boosts {r['boosts']} | "
            f"mismatch {r['mismatches']} | "
            f"query e/l/u {r['query']['emitted']}/"
            f"{r['query']['low_conf']}/{r['query']['unvalidated']} "
            f"wrong {r['query']['wrong']} | "
            f"leak {r['lifecycle']['leak_accepted']} | "
            f"ckpt {r['lifecycle']['checkpoints']}/6 | "
            f"mut a={mu['a']['value']}/{'F' if mu['a']['flip'] else '-'}"
            f" b={mu['b']['value']}/{'F' if mu['b']['flip'] else '-'}"
            f" c={mu['c']['value']}/{'F' if mu['c']['flip'] else '-'} | "
            f"bars failing {bars_bad or 0} | {r['elapsed_s']}s")


def smoke() -> int:
    print("SL smoke -- full frozen population, seed 1, no writes")
    r = run_seed(1)
    checks = []

    def check(label, ok):
        checks.append((label, bool(ok)))

    for k, v in r["bars"].items():
        check(k, v)
    check("P1..P8 all HIT", all(r["predictions"].values()))
    for kind in "abc":
        check(f"mutation ({kind}) flips", r["mutations"][kind]["flip"])
    check("rate bar values", all(m["rate"] >= 10_000 for m in r["scans"]))
    print(summarize(r))
    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


def child(seed: int) -> int:
    r = run_seed(seed)
    out = os.path.join(ROOT, ".artifacts", f"sl_seed{seed}.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(r, fh, indent=1)
    print(summarize(r), flush=True)
    return 0


def run() -> int:
    t_start = time.perf_counter()
    per_seed = []
    for s in SEEDS:
        tmp = os.path.join(ROOT, ".artifacts", f"sl_seed{s}.json")
        if os.path.exists(tmp):
            os.remove(tmp)
        rc = subprocess.call([sys.executable, os.path.abspath(__file__),
                              "--seed", str(s)])
        if rc != 0 or not os.path.exists(tmp):
            print(f"SL FAIL -- seed {s} subprocess died (rc={rc})")
            return 1
        with open(tmp, encoding="utf-8") as fh:
            per_seed.append(json.load(fh))

    overall = all(all(r["bars"].values()) for r in per_seed) and \
        all(r["mutations"][k]["flip"] for r in per_seed for k in "abc")
    result = {
        "gate": "SL", "namespace": "goal_gates",
        "question": "can learning happen DURING scanning -- one pass, one "
                    "single-source check per arrival, confidence accumulated "
                    "only on re-encounter -- at >= 10,000 concepts/s, wrong "
                    "0, 0 bytes appended, sandbox byte-identical?",
        "spec": SPEC, "date": "2026-10-23",
        "claims": {
            "SL1_rate": "every scan >= 10,000 arrivals/s (stores included)",
            "SL2_initial": "60/60 initial confidences (42@0.4, 18@0.1), "
                           "100,000 arrivals all classified",
            "SL3_boosts": "matching transitions +0.2, finals per class exact",
            "SL4_correction": "mismatches corrected exactly, tampered never "
                              "emitted",
            "SL5_decay": "stale < 0.3, young in [0.3,0.7) by scan end",
            "SL6_zero_bytes": "0 append, 6 checkpoints byte-identical",
            "SL7_lifecycle": "run end digest == H0, leak probes 0",
            "SL8_wrong0": "33/33 emissions exact, refusals cause-exact"},
        "protocol": {"seeds": list(SEEDS), "C": C, "scans": N_SCAN,
                     "arrivals_per_scan": A_SCAN, "probes": N_PROBE,
                     "z": Z, "classes": CLASS_N,
                     "fresh_process_per_seed": True},
        "per_seed": per_seed,
        "sl_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0],
                "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "sl_scan.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["SL1"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    for r in per_seed:
        bars_bad = [k for k, v in r["bars"].items() if not v]
        if bars_bad:
            print(f"  seed {r['seed']} failing: {bars_bad}")
    print(f"\nSL {'PASS' if overall else 'FAIL'} - bars "
          f"{sum(sum(r['bars'].values()) for r in per_seed)}/"
          f"{8 * len(SEEDS)} | wrong "
          f"{sum(r['query']['wrong'] for r in per_seed)} | rates min "
          f"{min(min(m['rate'] for m in r['scans']) for r in per_seed):,.0f}"
          f"/s | mutations flipped "
          f"{sum(int(r['mutations'][k]['flip']) for r in per_seed for k in 'abc')}"
          f"/{3 * len(SEEDS)}")
    print(f"wrote {out} and ledger goal_gates.SL1")
    return 0 if overall else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    if "--seed" in sys.argv:
        return child(int(sys.argv[sys.argv.index("--seed") + 1]))
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
