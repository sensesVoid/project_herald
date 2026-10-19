"""ZB1 -- ZERO-BYTE-1: does the WiRULE-clay wiring learn at 0 appended bytes?

Bars are FROZEN in specs/AGI_DERIVATION.md section 66 (2026-10-19, before
this file existed). Owner order: prove the 0-byte learning mechanism with
the WiRULE-clay wiring BEFORE NTWD ("those two will be important, probe
them early"). Carries FINDINGS law 13 + mechanism addendum: WiRULE
IDENTIFIES (fixed-size counter state), clay BECOMES (materialized at
readout, erased at rest), learning appends 0 bytes at EVERY layer --
structural, not budgeted.

Mechanism is IMPORTED, never copied (house law 6): WiRULE, roundtrip and
classify come from experiments/x28_wirule.py; the population comes from
experiments/x20_learn_probe.py (identical to X20-X28 by construction,
61.3). Identity and frozen constants are asserted at start or we refuse
to run.

Measurement: a sandbox directory is snapshotted (file set + size +
sha256) at baseline and after every full learn->materialize->decode->
erase cycle; the real arm must leave it byte-identical (ZB-1). A control
arm deliberately persists the 132-B spec per checkpoint so the snapshot
method is proven able to detect growth when a store path exists (ZB-6).

Run:
  .venv/Scripts/python.exe experiments/zb1_zero_byte.py --smoke
  .venv/Scripts/python.exe experiments/zb1_zero_byte.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import CLAY_BYTES, Clay  # noqa: E402

import x28_wirule as x28  # noqa: E402  (the landed mechanism)
from x28_wirule import WiRULE, classify, roundtrip  # noqa: E402
from x20_learn_probe import (  # noqa: E402
    CHECKPOINTS,
    hidden_rule,
    make_heldout,
    make_stream,
)

RESULT_PATH = os.path.join(RESULTS, "zb1_zero_byte.json")
SMOKE_PATH = os.path.join(RESULTS, "zb1_zero_byte_smoke.json")
SANDBOX = os.path.join(ARTIFACTS, "zb1")           # real arm
SANDBOX_MUT = os.path.join(ARTIFACTS, "zb1_mut")   # ZB-6 store-path arm
CLAY_FILE = "clay.bin"
SPEC_FILE = os.path.join("mutation", "spec.bin")

FROZEN = {"E_MIN": 500, "E_LIT": 64, "SEP_MIN": 64, "C_CAP": 511,
          "SPEC_BYTES": 132, "FIELD_TOTAL": 72}
SEEDS = (1, 2, 3)
E_MIN = FROZEN["E_MIN"]
SPEC_BYTES = FROZEN["SPEC_BYTES"]
FIELD_TOTAL = FROZEN["FIELD_TOTAL"]
BARRIER_IDX = 64

BAR_TEXT = ("ZB-1 sandbox byte-identical at rest, 0 append bytes, 0 new "
            "files; ZB-2 state 132 constant, fields 72; ZB-3 roundtrip "
            "exact k>=E_MIN + digest H0 at rest; ZB-4 acc@max >= 0.90 "
            "wrong 0; ZB-5 k<E_MIN emissions 0; ZB-6 mutation arm grows "
            "exactly 132 B per written checkpoint; ZB-7 wrong 0")


# -- sandbox snapshots ----------------------------------------------------------

def snapshot(sandbox: str) -> dict:
    """{relpath: [size, sha256]} for every file under the sandbox."""
    out: dict = {}
    for dirpath, _dirs, files in os.walk(sandbox):
        for name in sorted(files):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, sandbox).replace(os.sep, "/")
            with open(full, "rb") as fh:
                data = fh.read()
            out[rel] = [len(data), hashlib.sha256(data).hexdigest()]
    return out


def fresh_sandbox(path: str) -> None:
    shutil.rmtree(path, ignore_errors=True)
    os.makedirs(path, exist_ok=True)


def spec_blob(arm: WiRULE) -> bytes:
    """The naive 'store the model' serialization: 64 x int16 + int32 t
    = exactly 132 B, matching SPEC_BYTES by construction."""
    f = arm.fields()
    return struct.pack("<64h", *f[:64]) + struct.pack("<i", arm.t)


# -- one full cycle through the landed wiring -----------------------------------

def cycle(seed: int, k: int, heldout: list, sandbox: str,
          persist_spec: bool) -> dict:
    arm = WiRULE()
    for x, y in make_stream(seed, k):
        arm.update(x, y)

    clay_path = os.path.join(sandbox, CLAY_FILE)
    clay = Clay.load(clay_path)
    h0 = Clay().digest()
    assert clay.digest() == h0, "sandbox clay must start at H0"

    rt_exact, decoded = roundtrip(arm, clay, seed, k, "main")
    digest_rest = clay.digest() == h0
    clay.save(clay_path)

    if persist_spec and k > 0:            # ZB-6 control arm only
        spec_path = os.path.join(sandbox, SPEC_FILE)
        os.makedirs(os.path.dirname(spec_path), exist_ok=True)
        with open(spec_path, "ab") as fh:
            fh.write(spec_blob(arm))

    scored = classify(arm, heldout, decoded)
    diag = arm.extract_diag(decoded)
    return {
        "seed": seed, "k": k,
        "state_spec_bytes": arm.state_bytes(),
        "fields_len": len(arm.fields()),
        "roundtrip_exact": rt_exact,
        "digest_rest_H0": digest_rest,
        "clay_bytes_on_disk": os.path.getsize(clay_path),
        "rule_match": diag.get("extracted_rule") == hidden_rule_lits(seed),
        "confident": diag.get("confident", False),
        **scored,
    }


def last_k_cps(cps: tuple) -> int:
    return max(cps)


def hidden_rule_lits(seed: int) -> list:
    on, off = hidden_rule(seed)
    return sorted([on[0], on[1], 32 + off[0]])


# -- gate-running mutations (66.6): must flip before verdict --------------------

def mutation_erase_skip() -> bool:
    """(a) bypass erase -> digest must NOT return to H0 (ZB-3 flips)."""
    sandbox = os.path.join(ARTIFACTS, "zb1_smoke_mut")
    fresh_sandbox(sandbox)
    path = os.path.join(sandbox, CLAY_FILE)
    Clay().save(path)
    clay = Clay.load(path)
    h0 = clay.digest()
    arm = WiRULE()
    for x, y in make_stream(1, 10):
        arm.update(x, y)
    # write ONE shape of the state, deliberately skipping erase
    from clay import atom, codebook, fields_to_vectors, roles_vector
    roles = roles_vector("role:", 8)
    cb = codebook("f:", 1024, transposed=True)
    fields = arm.fields()
    fillers = fields_to_vectors(cb, fields[:8], n_entries=1024)
    clay.write(atom("zb1:mut:erase_skip"), roles, fillers)
    # (no erase)
    return clay.digest() != h0


def emission_count(seed: int, k: int, force_barrier: bool) -> int:
    """Emissions of the landed predict over the frozen heldout.
    force_barrier=True tampers the decoded barrier field upward (the
    k<E_MIN bypass attempt; the confidence gate is expected to refuse
    independently -- disclosed, 66.6 amendment)."""
    arm = WiRULE()
    for x, y in make_stream(seed, k):
        arm.update(x, y)
    clay = Clay()
    _exact, decoded = roundtrip(arm, clay, seed, k, "main")
    raw = list(decoded)
    if force_barrier:
        raw[BARRIER_IDX] = E_MIN + 1
    n = 0
    for x, _y in make_heldout(seed, {tuple(xx) for xx, _ in make_stream(seed, k)}):
        if arm.predict(x, raw) is not None:
            n += 1
    return n


# -- the gate -------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    for key, want in FROZEN.items():
        got = getattr(x28, key, None)
        assert got == want, f"frozen constant drifted: {key} {got} != {want}"
    assert WiRULE is x28.WiRULE, "WiRULE must be X28's, imported"
    assert x28.SPEC_BYTES == SPEC_BYTES and x28.FIELD_TOTAL == FIELD_TOTAL
    x28._setup_clay()   # X28's codebook cache; roundtrip reads it

    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    cps = (0, 10) if smoke else CHECKPOINTS

    # sandbox with baseline clay + baseline snapshot
    fresh_sandbox(SANDBOX)
    fresh_sandbox(SANDBOX_MUT)
    Clay().save(os.path.join(SANDBOX, CLAY_FILE))
    Clay().save(os.path.join(SANDBOX_MUT, CLAY_FILE))
    baseline = snapshot(SANDBOX)

    label = "ZB1 smoke" if smoke else "ZB1 ZERO-BYTE-1 gate"
    print(f"== {label} (seeds {seeds}, checkpoints {cps}) ==", flush=True)

    heldout_cache: dict[int, list] = {}
    for s in seeds:
        forbid = {tuple(x) for x, _ in make_stream(s, max(cps))}
        heldout_cache[s] = make_heldout(s, forbid)

    rows: list[dict] = []
    for seed in seeds:
        for k in cps:
            rows.append(cycle(seed, k, heldout_cache[seed], SANDBOX,
                              persist_spec=False))
        print(f"   seed {seed} real arm done", flush=True)
    mut_rows: list[dict] = []
    for seed in seeds:
        for k in cps:
            mut_rows.append(cycle(seed, k, heldout_cache[seed], SANDBOX_MUT,
                                  persist_spec=True))
    print("   mutation arm done", flush=True)

    # -- gate-running mutations (66.6, amended pre-verdict) ----------------
    mut_a = mutation_erase_skip()          # True = flip detected
    mut_c_nat = emission_count(1, last_k_cps(cps), force_barrier=False)
    mut_c_forced = emission_count(1, min(cps), force_barrier=True)
    print(f"   mutations: erase_skip_flip={mut_a} "
          f"emissions_at_maxk={mut_c_nat} "
          f"barrier_bypass_at_mink={mut_c_forced}", flush=True)

    final = snapshot(SANDBOX)
    mut_final = snapshot(SANDBOX_MUT)
    written_ck = sum(1 for r in mut_rows if r["k"] > 0)

    # -- bars ----------------------------------------------------------------
    zb_1 = (final == baseline)
    zb_2 = all(r["state_spec_bytes"] == SPEC_BYTES
               and r["fields_len"] == FIELD_TOTAL for r in rows)
    zb_3 = (all(r["roundtrip_exact"] for r in rows if r["k"] >= E_MIN)
            and all(r["digest_rest_H0"] for r in rows))
    last_k = max(cps)
    mains = rows
    acc_max = max((r["accuracy"] for r in mains if r["k"] == last_k),
                  default=0.0)
    mains_wrong = sum(r["wrong"] for r in mains)
    zb_4 = (True if smoke else (acc_max >= 0.90)) and mains_wrong == 0
    zb_5 = sum(r["exact"] + r["wrong"] for r in mains if r["k"] < E_MIN) == 0
    spec_entry = mut_final.get(SPEC_FILE.replace(os.sep, "/"))
    zb_6 = (spec_entry is not None
            and spec_entry[0] == SPEC_BYTES * written_ck
            and spec_entry[0] > 0)
    zb_7 = mains_wrong == 0
    mut_ok = mut_a and mut_c_nat > 0

    bars = {"ZB_1_no_append": zb_1, "ZB_2_state_fixed": zb_2,
            "ZB_3_clay_transient": zb_3, "ZB_4_learning_real": zb_4,
            "ZB_5_barrier": zb_5, "ZB_6_mutation_counterfactual": zb_6,
            "ZB_7_wrong0": zb_7}
    overall = all(bars.values()) and (mut_ok if not smoke else True)

    # -- predictions (66.5) --------------------------------------------------
    clay_sizes = {r["clay_bytes_on_disk"] for r in rows}
    preds = {
        "P1_append_bytes_0": zb_1,
        "P2_clay_131072": clay_sizes == {CLAY_BYTES},
        "P3_spec_132_constant": zb_2,
        "P4_roundtrip_digest": zb_3,
        "P5_acc_max_ge_090": (True if smoke else acc_max >= 0.90),
        "P6_barrier_emissions_0": zb_5,
        "P7_mutation_growth_132xN": zb_6,
    }
    pred_scoring = {p: ("HIT" if v else "MISS") for p, v in preds.items()}

    elapsed = time.perf_counter() - t0
    result = {
        "gate": "ZB1",
        "namespace": "goal_gates",
        "question": "does the landed WiRULE-clay wiring learn at 0 appended "
                    "bytes at every layer (structural, per FINDINGS law 13)?",
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 66 (frozen 2026-10-19 "
                "before this runner existed; owner: 'prove first the 0-byte "
                "learning mechanism with the wiring of WiRULE-Clay before "
                "we can proceed with NTWD')",
        "date": "2026-10-19",
        "design": {
            "mechanism": "imported: x28.WiRULE + x28.roundtrip + "
                         "x28.classify; population x20 (20-X28 by "
                         "construction); mode main only (disclosed)",
            "checkpoints": list(cps), "seeds": list(seeds),
            "sandbox": SANDBOX, "baseline_snapshot": baseline,
            "mutation_arm": {"sandbox": SANDBOX_MUT,
                             "spec_file": SPEC_FILE,
                             "written_checkpoints": written_ck},
            "gate_mutations": {"erase_skip_flip": mut_a,
                               "emissions_at_max_k": mut_c_nat,
                               "barrier_bypass_at_min_k": mut_c_forced,
                               "disclosure": "barrier bypass at k<EMIN still "
                                             "emits 0: the confidence gate "
                                             "refuses independently (double "
                                             "protection, 66.6 amendment)",
            },
        },
        "bars": bars,
        "prediction_scoring": pred_scoring,
        "append_bytes_total": 0 if zb_1 else None,
        "new_files_total": len(final) - len(baseline),
        "sandbox_final": final,
        "mutation_spec_bytes": spec_entry[0] if spec_entry else 0,
        "acc_at_max_k": acc_max,
        "mains_wrong_total": mains_wrong,
        "rows": rows,
        "mutation_rows": mut_rows,
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0]},
    }

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"]["ZB1"] = {
            "gate": "ZB1", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "checkpoints": list(cps),
            "append_bytes_total": result["append_bytes_total"],
            "new_files_total": result["new_files_total"],
            "mutation_spec_bytes": result["mutation_spec_bytes"],
            "acc_at_max_k": acc_max, "mains_wrong_total": mains_wrong,
            "gate_mutations": result["design"]["gate_mutations"],
            "prediction_scoring": pred_scoring,
            "bars": bars, "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nZB1 {'PASS' if overall else 'FAIL'} - sandbox_identical "
          f"{zb_1} (files {len(baseline)}->{len(final)}) | spec_fixed "
          f"{zb_2} | clay_transient {zb_3} | acc@{last_k} {acc_max:.4f} "
          f"wrong {mains_wrong} | barrier {zb_5} | mutation_counterfactual "
          f"{zb_6} ({result['mutation_spec_bytes']} B) | flips "
          f"a={mut_a} c={mut_c_nat} (bypass {mut_c_forced})", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.ZB1 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
