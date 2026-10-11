"""D4-1 -- sig-erase: does erase-by-decoded-fields restore the digest? (derivation.md section 10.4).

Pre-registered in derivation.md section 10 BEFORE this file existed; bars
copied here verbatim so the run cannot negotiate them. ADOPTED 2026-10-11.

This is the gate that exercises D4's one real limitation -- "erase capacity ==
recall capacity" -- on the sig-addressed path. In D4 there is no id->fields
map, so erase must DECODE the shape at its sig address and subtract exactly
what it read. That path is only sound if (a) decode returns the true fields at
the operating cap, and (b) erasing those decoded fields returns the clay to
its baseline digest, trial after trial. T4 proved this for shape_key(i)
addresses; D4-1 proves it for signature addresses.

Shapes are addressed by SIGNATURE, per section 10.2:

    canonical payload = f"{tag}:{i}|" + ",".join(map(str, fields))
    sig               = hex(SHA-256(canonical payload))
    address           = atom("sig:" + sig)

Keying the sig on the actual field vector (not just an index) is the honest
form: same payload -> same sig (the duplicate law), different payload ->
different sig (uniqueness), and a digest of content rather than an allocated
name is the whole point of D4.

Bars (frozen in derivation.md section 10.4, copied verbatim):
  population  seeds 1-3; load N = 75 shapes by sig (T3's unanimous headline
              cap); 50 trials per seed (T4's number).
  z           verdict at the layer-1 headline 6.5 -- write/erase/decode is a
              layer-1 operation, so T4's own bar carries; 5.5 and 5.0
              published as diagnostics only.
  PASS        (1) every trial: sig-write a new shape, decode by sig, erase by
              the DECODED fields, M byte-identical to the pre-load digest H0;
              (2) wrong 0; (3) duplicate-sig write refused 100% (full
              manifest, never sampled); (4) a synthetic collision-guard case
              (decode-and-compare mismatch) refused with the clay byte-
              identical.

H0 is the digest AFTER the 75-shape load -- the baseline each trial's
write+erase must restore. The bar's "pre-load digest" means pre-the-TRIAL's
own write; the 75-shape live set is the standing background, restored to H0
after every trial, exactly as T4's base load was. Each trial is independent
because the erase returns the clay to H0, so the background never drifts.

The erase uses ONLY the decoded fields (T4's rule): a refused field is not
erased, a wrong field is erased wrong, and either way the digest moves. That
is the claim being tested -- the erase gets no help from ground truth. After
each digest is compared and recorded, any residue (true write minus whatever
the decoded erase removed) is subtracted to restore H0 so a single failure
cannot cascade; repair is reported and never counted as success (T4's
disclosed-repair policy).

Honest scope: the WRITE-path collision guard (section 10.2) is exercised here
by its two laws, each isolated -- duplicate-sig (T6 manifest) refuses a re-
write of a live sig with the SAME payload; the collision guard refuses a
write at a live address holding a DIFFERENT payload (decode-and-compare
mismatch). The trial loop uses a raw write for its genuinely-fresh sigs (as
T4 did) so the ERASE-BY-DECODE claim is measured cleanly, and the guard laws
get dedicated full-population tests below.

House pattern (m0_morphology.py): main() writes results/d4_erase.json,
updates the ledger under goal_gates.D4-1, prints, exits 0 on PASS / 1 on FAIL.

Run:
  .venv/Scripts/python.exe experiments/d4_erase.py --smoke    # seconds
  .venv/Scripts/python.exe experiments/d4_erase.py            # ~1-2 min
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from paths import RESULTS, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    D,
    N_FILLERS,
    N_ROLES,
    Clay,
    atom,
    classify,
    codebook,
    content,
    fields_to_vectors,
    roles_vector,
)

RESULT_PATH = os.path.join(RESULTS, "d4_erase.json")

SIG_PREFIX = "sig:"
LOAD = 75            # T3's unanimous headline cap (frozen)
TRIALS = 50          # T4's number (frozen)
SEEDS = (1, 2, 3)
Z_VERDICT = 6.5      # layer-1 headline (frozen)
Z_DIAG = (5.5, 5.0)  # diagnostics only, published not verdict

_roles = roles_vector("role:", N_ROLES)
_cb = None


def cb() -> torch.Tensor:
    """One shared codebook (seed-independent: prefix 'f:')."""
    global _cb
    if _cb is None:
        _cb = codebook("f:", N_FILLERS, transposed=True)
    return _cb


# ---------------------------------------------------------- signature address

_sig_cache: dict = {}


def shape_fields(tag: str, i: int) -> list:
    """Deterministic ground-truth fields for shape i under a tag."""
    return content(i, N_ROLES, N_FILLERS, tag=tag)


def shape_sig(tag: str, i: int, fields: list) -> str:
    """hex(SHA-256(canonical payload)). The payload is the shape's own field
    vector, so the sig is a digest of content -- the honest D4 address."""
    canon = f"{tag}:{i}|" + ",".join(map(str, fields))
    return hashlib.sha256(canon.encode()).hexdigest()


def sig_key(sig: str) -> torch.Tensor:
    """atom('sig:' + sig), memoized (atoms are deterministic)."""
    if sig not in _sig_cache:
        _sig_cache[sig] = atom(SIG_PREFIX + sig)
    return _sig_cache[sig]


# ----------------------------------------------------------------- write/erase

def guarded_write(clay: Clay, key: torch.Tensor, new_fields: list,
                  *, z_thr: float) -> str:
    """Decode-and-compare write guard (section 10.2), then write if the
    address is empty. Returns:
        'refused_same'      address holds THIS payload  -> duplicate (T6)
        'refused_mismatch'  address holds a DIFFERENT payload -> collision
        'written'           address was empty -> write proceeds
    Refusals never mutate the clay. The comparison is against the FULL decoded
    field vector (full manifest, never sampled).
    """
    reported = clay.decode(key, _roles, cb(), z_thr=z_thr, transposed=True)
    current = [j for j, _, _ in reported]
    if any(j is not None for j in current):
        if current == new_fields:
            return "refused_same"
        return "refused_mismatch"
    clay.write(key, _roles,
               fields_to_vectors(cb(), new_fields, n_entries=N_FILLERS))
    return "written"


def erase_by_decoded(clay: Clay, key: torch.Tensor, reported: list) -> None:
    """Erase using ONLY the decoded fields (T4's rule). Refused fields are not
    erased; the erase gets no help from ground truth."""
    keep = [(r, idx) for r, (idx, _, _) in zip(_roles, reported)
            if idx is not None]
    if keep:
        clay.erase(
            key,
            torch.stack([r for r, _ in keep]),
            fields_to_vectors(cb(), [j for _, j in keep], n_entries=N_FILLERS),
        )


def repair_residue(clay: Clay, key: torch.Tensor, truth: list,
                   decoded: list) -> bool:
    """Subtract residue (true write minus whatever the decoded erase removed)
    so one failure cannot cascade. Called AFTER the digest is recorded; never
    counted as success (T4's disclosed-repair policy)."""
    true_vec = fields_to_vectors(cb(), truth, n_entries=N_FILLERS)
    dec_vec = torch.stack([
        fields_to_vectors(cb(), [j], n_entries=N_FILLERS)[0]
        if j is not None else torch.zeros(D, dtype=torch.int32)
        for j in decoded
    ])
    clay.erase(key, _roles, (true_vec - dec_vec).to(torch.int32))
    return True


# ------------------------------------------------------------------ one seed

def run_seed(seed: int, *, z_thr: float) -> dict:
    tag = f"d4-1-s{seed}"
    c = Clay()

    # load LOAD shapes by sig (the standing live set at T3's cap)
    loaded = []
    for i in range(LOAD):
        fields = shape_fields(tag, i)
        sig = shape_sig(tag, i, fields)
        c.write(sig_key(sig), _roles,
                fields_to_vectors(cb(), fields, n_entries=N_FILLERS))
        loaded.append({"i": i, "sig": sig, "fields": fields})
    h0 = c.digest()  # baseline each trial must restore

    # recall side: decode all LOAD loaded shapes by sig (load is readable)
    recall = {"exact": 0, "refused": 0, "wrong": 0}
    for e in loaded:
        rep = c.decode(sig_key(e["sig"]), _roles, cb(), z_thr=z_thr,
                       transposed=True)
        recall[classify(rep, e["fields"])] += 1

    # erase trials: write a fresh sig-shape, decode, erase-by-decoded, digest==h0
    trials = []
    matched = 0
    wrong_total = 0
    for t in range(TRIALS):
        i = LOAD + t
        fields = shape_fields(tag, i)
        sig = shape_sig(tag, i, fields)
        key = sig_key(sig)
        c.write(key, _roles, fields_to_vectors(cb(), fields, n_entries=N_FILLERS))

        rep = c.decode(key, _roles, cb(), z_thr=z_thr, transposed=True)
        decoded = [j for j, _, _ in rep]
        erase_by_decoded(c, key, rep)
        digest_ok = c.digest() == h0
        verdict = classify(rep, fields)
        wrong_total += verdict == "wrong"
        min_z = round(min(z for _, _, z in rep), 3)

        repaired = False
        if not digest_ok:
            repaired = repair_residue(c, key, fields, decoded)
        matched += digest_ok
        trials.append({"trial": t, "shape": i, "digest_match": digest_ok,
                       "verdict": verdict, "min_z": min_z,
                       "repaired_to_h0": repaired})

    # duplicate-sig manifest refusal: re-write EVERY live sig with its OWN
    # payload -> refused_same, clay byte-identical (full manifest, never sampled)
    dup_refused = 0
    dup_clay_intact = 0
    for e in loaded:
        before = c.digest()
        status = guarded_write(c, sig_key(e["sig"]), e["fields"], z_thr=z_thr)
        if status == "refused_same":
            dup_refused += 1
        if c.digest() == before:
            dup_clay_intact += 1

    # synthetic collision-guard: write a DIFFERENT payload at a live address
    # -> decode-and-compare mismatch -> refused, clay byte-identical
    collide_fields = shape_fields(tag, LOAD + TRIALS)  # a fresh, distinct payload
    live = loaded[0]
    assert collide_fields != live["fields"], "collision payload must differ"
    before = c.digest()
    collide_status = guarded_write(c, sig_key(live["sig"]), collide_fields,
                                   z_thr=z_thr)
    collide_intact = c.digest() == before

    return {
        "seed": seed,
        "z_thr": z_thr,
        "loaded": LOAD,
        "trials": TRIALS,
        "h0_digest": h0,
        "recall": recall,
        "matched": matched,
        "verdicts": {v: sum(1 for t in trials if t["verdict"] == v)
                     for v in ("exact", "refused", "wrong")},
        "wrong_total": wrong_total,
        "repaired": sum(1 for t in trials if t["repaired_to_h0"]),
        "digest_equals_h0_every_trial": matched == TRIALS,
        "duplicate_refused": dup_refused,
        "duplicate_clay_intact": dup_clay_intact,
        "collision_status": collide_status,
        "collision_clay_intact": collide_intact,
        "trial_log": trials,
    }


# ---------------------------------------------------------------- mutation check

def mutation_check() -> dict:
    """Smoke-level proof the digest bar is not vacuous: an erase that
    subtracts the WRONG fields must FAIL the digest check, never pass it."""
    tag = "d4-1-mut"
    c = Clay()
    for i in range(LOAD):
        f = shape_fields(tag, i)
        c.write(sig_key(shape_sig(tag, i, f)), _roles,
                fields_to_vectors(cb(), f, n_entries=N_FILLERS))
    h0 = c.digest()

    i = LOAD
    truth = shape_fields(tag, i)
    sig = shape_sig(tag, i, truth)
    key = sig_key(sig)
    c.write(key, _roles, fields_to_vectors(cb(), truth, n_entries=N_FILLERS))

    wrong_fields = [(j + 1) % N_FILLERS for j in truth]  # every field wrong
    c.erase(key, _roles, fields_to_vectors(cb(), wrong_fields, n_entries=N_FILLERS))
    wrong_digest_ok = c.digest() == h0  # MUST be False

    # restore baseline for cleanliness
    repair_residue(c, key, truth, wrong_fields)
    return {"wrong_erase_digest_matches_h0": wrong_digest_ok,
            "mutation_caught": wrong_digest_ok is False}


# ---------------------------------------------------------------------- run

def run() -> dict:
    ensure_dirs()
    t_start = time.perf_counter()
    print("== D4-1: sig-erase (erase-from-decode) at cap 75 ==", flush=True)
    mut = mutation_check()
    print(f"   mutation check: wrong-field erase {'CAUGHT' if mut['mutation_caught'] else 'MISSED'} "
          f"(digest moved)", flush=True)

    verdict = [run_seed(s, z_thr=Z_VERDICT) for s in SEEDS]
    diag = {str(z): [run_seed(s, z_thr=z) for s in SEEDS] for z in Z_DIAG}

    erase_matched = sum(r["matched"] for r in verdict)
    erase_trials = sum(r["trials"] for r in verdict)
    wrong = sum(r["wrong_total"] for r in verdict)
    dup_refused = sum(r["duplicate_refused"] for r in verdict)
    dup_total = sum(r["loaded"] for r in verdict)
    dup_intact = sum(r["duplicate_clay_intact"] for r in verdict)
    collide_ok = all(r["collision_status"] == "refused_mismatch"
                     and r["collision_clay_intact"] for r in verdict)
    recall_exact = sum(r["recall"]["exact"] for r in verdict)
    recall_wrong = sum(r["recall"]["wrong"] for r in verdict)

    checks = {
        "mutation_caught": mut["mutation_caught"],
        "erase_restores_h0_every_trial": erase_matched == erase_trials,
        "wrong_zero": wrong == 0 and recall_wrong == 0,
        "duplicate_refused_100pct": dup_refused == dup_total and dup_intact == dup_total,
        "collision_guard_refused_intact": collide_ok,
        "recall_at_cap_exact": recall_exact == dup_total,  # load-by-sig readable
    }
    d41_pass = all(checks.values())

    elapsed = time.perf_counter() - t_start
    result = {
        "gate": "D4-1",
        "namespace": "goal_gates",
        "spec": "derivation.md section 10.4 (ADOPTED 2026-10-11)",
        "question": ("on the signature-addressed path, does erase using ONLY "
                     "the decoded fields restore the exact baseline digest, "
                     "trial after trial at the operating cap, with the "
                     "duplicate-sig and collision guards refusing writes and "
                     "leaving the clay intact?"),
        "protocol": {
            "population": f"seeds {list(SEEDS)}; load {LOAD} shapes by sig (T3 cap); {TRIALS} trials/seed (T4 number)",
            "address": "atom('sig:' + hex(SHA-256(canonical payload))); payload = the shape's own field vector",
            "z_verdict": Z_VERDICT,
            "z_diagnostics": list(Z_DIAG),
            "h0": "digest after the 75-shape load; each trial restores it (erase==recall path)",
            "erase": "uses ONLY decoded fields; refused fields not erased; no ground-truth help",
            "repair": "residue subtracted AFTER digest recorded, never counted as success (T4 policy)",
        },
        "bars": {
            "erase_digest_identical": f"{erase_trials}/{erase_trials} at z {Z_VERDICT}",
            "wrong_max": 0,
            "duplicate_refused": "100% (full manifest, never sampled)",
            "collision_guard": "refused, clay byte-identical",
        },
        "measurements": {
            "mutation_check": mut,
            "verdict_runs": verdict,
            "erase_matched_at_verdict": erase_matched,
            "erase_trials_at_verdict": erase_trials,
            "wrong_total_at_verdict": wrong,
            "recall_exact_at_verdict": recall_exact,
            "recall_wrong_at_verdict": recall_wrong,
            "duplicate_refused": dup_refused,
            "duplicate_total": dup_total,
            "duplicate_clay_intact": dup_intact,
            "collision_guard_all_seeds": collide_ok,
            "diagnostics": {
                z: {
                    "erase_matched": sum(r["matched"] for r in runs),
                    "erase_trials": sum(r["trials"] for r in runs),
                    "wrong": sum(r["wrong_total"] for r in runs),
                    "recall_exact": sum(r["recall"]["exact"] for r in runs),
                }
                for z, runs in diag.items()
            },
        },
        "checks": checks,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__, "D": D},
    }

    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    ledger = os.path.join(RESULTS, "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["D4-1"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    print(f"\nD4-1 {'PASS' if d41_pass else 'FAIL'} - "
          f"erase {erase_matched}/{erase_trials} digests to H0 at z {Z_VERDICT}, "
          f"wrong {wrong}, duplicate refused {dup_refused}/{dup_total}, "
          f"collision {'refused+intact' if collide_ok else 'BREACH'}")
    for z, runs in diag.items():
        print(f"  diag z {z}: erase {sum(r['matched'] for r in runs)}/"
              f"{sum(r['trials'] for r in runs)}, wrong {sum(r['wrong_total'] for r in runs)}")
    print(f"wrote {RESULT_PATH} and ledger goal_gates.D4-1 in {elapsed:.1f}s")
    return 0 if d41_pass else 1


# --------------------------------------------------------------------- smoke

def smoke() -> int:
    """Seconds: exercise every D4-1 mechanism on a small load + trial count."""
    ensure_dirs()
    print("== D4-1 smoke ==", flush=True)
    mut = mutation_check()
    assert mut["mutation_caught"], "mutation check FAILED: wrong erase passed"
    print(f"   mutation check CAUGHT (wrong-field erase moved digest)", flush=True)

    # shrink load/trials for speed via a local tag and short loops
    global LOAD, TRIALS
    orig = (LOAD, TRIALS)
    LOAD, TRIALS = 20, 8
    try:
        r = run_seed(99, z_thr=Z_VERDICT)
    finally:
        LOAD, TRIALS = orig

    ok = (r["matched"] == r["trials"] and r["wrong_total"] == 0
          and r["duplicate_refused"] == r["loaded"]
          and r["duplicate_clay_intact"] == r["loaded"]
          and r["collision_status"] == "refused_mismatch"
          and r["collision_clay_intact"]
          and r["recall"]["exact"] == r["loaded"])
    print(f"   seed 99: erase {r['matched']}/{r['trials']}, wrong {r['wrong_total']}, "
          f"dup refused {r['duplicate_refused']}/{r['loaded']}, "
          f"collision {r['collision_status']}, recall exact {r['recall']['exact']}",
          flush=True)
    print(f"   smoke {'OK' if ok else 'BROKEN'}", flush=True)
    return 0 if ok else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    sys.exit(main())
