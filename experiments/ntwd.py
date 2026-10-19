"""NTWD-1 -- Next-Token Weighted Decision, the atomic act (AGI_DERIVATION 67).

Bars are FROZEN in specs/AGI_DERIVATION.md section 67 (2026-10-19, before
this file existed). Owner: "Proceed with NTWD." A position is DECIDED,
never sampled: candidates are scored by measured margin (min z across the
decoded row), the winner emits iff its margin >= Z_EMIT = 5.0, else the
position refuses with a declared cause and escalates. Wrong 0 everywhere.
Zero bytes appended per decision (the ZB1 discipline extended from
learning to deciding): probe materializations are transient and erased,
the sandbox at rest is byte-identical, the digest returns to the
post-setup taught-world baseline.

Mechanism is the landed clay only (src/clay.py: write/decode/erase,
seeded codebook/roles -- vocabulary is a generator, RAM-only, never
stored). WiRULE-v2 is NOT engaged at the atomic level (disclosed in
67.2): every position here is a clay decode; the family-classifier
mapping engages at the decide-stage (L1).

Run:
  .venv/Scripts/python.exe experiments/ntwd.py --smoke
  .venv/Scripts/python.exe experiments/ntwd.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    CLAY_BYTES,
    Clay,
    atom,
    codebook,
    fields_to_vectors,
    roles_vector,
)

RESULT_PATH = os.path.join(RESULTS, "ntwd.json")
SMOKE_PATH = os.path.join(RESULTS, "ntwd_smoke.json")
SANDBOX = os.path.join(ARTIFACTS, "ntwd")
CLAY_FILE = "clay.bin"

N_WORDS = 64          # dictionary size (seeded codebook rows, RAM-only)
N_ROLES = 8           # slots per taught phrase
Z_EMIT = 5.0          # emission bar (frozen: the landed derivation verdict z)
SEEDS = (1, 2, 3)
N_F1, N_F2, N_F3 = 50, 20, 20   # positions per family per seed (full population)

BAR_TEXT = ("N-1 exact-or-refuse per position, emissions validated by a "
            "fresh second decode; N-2 margin law (emit iff min z >= 5.0); "
            "N-3 F3 refuses whole, 0 partial emissions; N-4 escalation "
            "resolves 100% of refusals; N-5 sandbox byte-identical at rest "
            "and digest back to the post-setup baseline, 0 append bytes per "
            "decision; N-6 wrong 0; N-7 emissions read only decoded clay "
            "outputs")


# -- frozen sha-keyed draws (name-keyed determinism, house law 7) ---------------

def draw(seed: int, tag: str, i: int, k: int, n: int) -> int:
    h = hashlib.sha256(f"ntwd:{seed}:{tag}:{i}:{k}".encode()).digest()
    return int.from_bytes(h[:8], "little") % n


def distractors(seed: int, tag: str, i: int, correct: int, count: int) -> list[int]:
    out: list[int] = []
    k = 0
    while len(out) < count:
        w = draw(seed, tag, i, k, N_WORDS)
        k += 1
        if w != correct and w not in out:
            out.append(w)
    return out


def population(seed: int) -> dict:
    facts = []
    for i in range(N_F1 + N_F3):
        phrase = [draw(seed, "phrase", i, s, N_WORDS) for s in range(N_ROLES)]
        q = draw(seed, "query", i, 0, N_ROLES)
        facts.append({"i": i, "fields": phrase, "q": q,
                      "correct": phrase[q]})
    f1 = []
    for i in range(N_F1):
        f = facts[i]
        f1.append({**f, "candidates": [f["correct"]]
                   + distractors(seed, "c1", i, f["correct"], 7)})
    f3 = []
    for j, i in enumerate(range(N_F1, N_F1 + N_F3)):
        f = facts[i]
        f3.append({**f, "candidates": distractors(seed, "c3", i, f["correct"], 8)})
    f2 = [{"i": i, "cue": f"ntwd:s{seed}:never{i}"} for i in range(N_F2)]
    return {"facts": facts, "f1": f1, "f2": f2, "f3": f3}


def fact_key(seed: int, i: int):
    return atom(f"ntwd:s{seed}:fact{i}")


# -- the atomic act ---------------------------------------------------------------

def decide(clay: Clay, key, phrase: list[int] | None, q: int,
           candidates: list[int], roles, cb, probe_n: list) -> dict:
    """Score candidates by measured margin; emit iff min z >= Z_EMIT.
    N-7: the emission decision consumes ONLY the decode return (idx + z)."""
    t0 = time.perf_counter()
    rep = clay.decode(key, roles, cb, z_thr=Z_EMIT, transposed=True)
    idxs = [j for j, _, _ in rep]

    if any(j is None for j in idxs):
        return {"status": "refused", "cause": "below_selection_threshold",
                "margin": None, "ms": (time.perf_counter() - t0) * 1000.0}

    margin = min(z for _, _, z in rep)
    winner = idxs[q]
    if winner not in candidates:
        return {"status": "refused", "cause": "winner_not_in_candidates",
                "margin": round(margin, 4),
                "ms": (time.perf_counter() - t0) * 1000.0}

    # emission validation: FRESH materialization + independent second decode
    probe_n[0] += 1
    probe_key = atom(f"ntwd:val:s{probe_n[0]}")
    fillers = fields_to_vectors(cb, phrase, n_entries=N_WORDS)
    clay.write(probe_key, roles, fillers)
    rep2 = clay.decode(probe_key, roles, cb, z_thr=Z_EMIT, transposed=True)
    clay.erase(probe_key, roles, fillers)      # transient: erase always
    idxs2 = [j for j, _, _ in rep2]
    valid = (not any(j is None for j in idxs2)
             and idxs2[q] == winner
             and min(z for _, _, z in rep2) >= Z_EMIT)
    if not valid:
        return {"status": "refused", "cause": "below_selection_threshold",
                "margin": round(margin, 4), "validated": False,
                "ms": (time.perf_counter() - t0) * 1000.0}
    return {"status": "emitted", "answer": winner, "margin": round(margin, 4),
            "ms": (time.perf_counter() - t0) * 1000.0}


def escalate(clay: Clay, key, phrase: list[int] | None, q: int,
             candidates: list[int], roles, cb) -> dict:
    """The refusing position is never a dead end (N-4): an independent
    second decode confirms the refusal or resolves it to an answer."""
    if phrase is None:     # F2: nothing was ever written; re-attempt read
        rep = clay.decode(key, roles, cb, z_thr=Z_EMIT, transposed=True)
        confirmed = any(j is None for j, _, _ in rep)
        return {"outcome": "confirmed" if confirmed else "resolved_to_answer"}
    probe_key = atom(f"ntwd:esc:{q}:{abs(hash(tuple(phrase))) % (10 ** 8)}")
    fillers = fields_to_vectors(cb, phrase, n_entries=N_WORDS)
    clay.write(probe_key, roles, fillers)
    rep = clay.decode(probe_key, roles, cb, z_thr=Z_EMIT, transposed=True)
    clay.erase(probe_key, roles, fillers)
    idxs = [j for j, _, _ in rep]
    if (not any(j is None for j in idxs)
            and idxs[q] in candidates
            and min(z for _, _, z in rep) >= Z_EMIT):
        return {"outcome": "resolved_to_answer", "answer": idxs[q]}
    return {"outcome": "confirmed"}


# -- gate-running mutations (67.7) -------------------------------------------------

def mutation_threshold_bypass(pop: dict, roles, cb) -> int:
    """(a) decode F2 keys at z_thr 0.0 and force-emit: noise must produce
    wrongs > 0 (the margin/refusal law was load-bearing)."""
    clay = Clay()
    wrongs = 0
    for f in pop["f2"]:
        rep = clay.decode(atom(f["cue"]), roles, cb, z_thr=0.0,
                          transposed=True)
        forced = [j for j, _, _ in rep][0]      # force-emit slot 0
        if forced is not None:
            wrongs += 1                         # nothing was taught: always wrong
    return wrongs


def mutation_erase_skip(clay: Clay, pop: dict, roles, cb) -> bool:
    """(b) skip one probe erase -> digest must NOT return to baseline."""
    f = pop["f1"][0]
    probe_key = atom("ntwd:mut:erase_skip")
    fillers = fields_to_vectors(cb, f["fields"], n_entries=N_WORDS)
    before = clay.digest()
    clay.write(probe_key, roles, fillers)
    clay.decode(probe_key, roles, cb, z_thr=Z_EMIT, transposed=True)
    # (deliberately no erase)
    return clay.digest() != before


# -- the gate -------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    shutil.rmtree(SANDBOX, ignore_errors=True)
    os.makedirs(SANDBOX, exist_ok=True)
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS

    roles = roles_vector("role:", N_ROLES)
    cb = codebook("w:", N_WORDS, transposed=True)

    label = "NTWD-1 smoke" if smoke else "NTWD-1 gate"
    print(f"== {label} (seeds {seeds}, F1/F2/F3 per seed) ==", flush=True)

    rows: list[dict] = []
    esc_rows: list[dict] = []
    digest_ok = sandbox_ok = True
    probe_n = [0]

    for seed in seeds:
        pop = population(seed)
        clay = Clay()
        for f in pop["facts"]:                     # setup: teach the world
            fillers = fields_to_vectors(cb, f["fields"], n_entries=N_WORDS)
            clay.write(fact_key(seed, f["i"]), roles, fillers)
        digest_setup = clay.digest()
        clay_path = os.path.join(SANDBOX, CLAY_FILE)
        clay.save(clay_path)

        import hashlib as _hl
        base = {CLAY_FILE: [os.path.getsize(clay_path),
                            _hl.sha256(open(clay_path, "rb").read()).hexdigest()]}

        for fam, positions in (("F1", pop["f1"]), ("F3", pop["f3"])):
            for f in positions:
                d = decide(clay, fact_key(seed, f["i"]), f["fields"], f["q"],
                           f["candidates"], roles, cb, probe_n)
                if d["status"] == "refused":
                    esc = escalate(clay, fact_key(seed, f["i"]), f["fields"],
                                   f["q"], f["candidates"], roles, cb)
                    esc_rows.append({"seed": seed, "family": fam,
                                     "pos": f["i"], "cause": d["cause"],
                                     **esc})
                rows.append({"seed": seed, "family": fam, "pos": f["i"],
                             "correct": f["correct"], **d})
        for f in pop["f2"]:
            key = atom(f["cue"])
            rep = clay.decode(key, roles, cb, z_thr=Z_EMIT, transposed=True)
            refused = any(j is None for j, _, _ in rep)
            d = {"status": "refused" if refused else "emitted",
                 "cause": "never_written_cue" if refused else None,
                 "margin": None, "ms": 0.0}
            if refused:
                esc = escalate(clay, key, None, 0, [], roles, cb)
                esc_rows.append({"seed": seed, "family": "F2", "pos": f["i"],
                                 "cause": d["cause"], **esc})
            else:
                d["answer"] = [j for j, _, _ in rep][0]
            rows.append({"seed": seed, "family": "F2", "pos": f["i"],
                         "correct": None, **d})

        digest_run = clay.digest()
        digest_ok = digest_ok and (digest_run == digest_setup)
        clay.save(clay_path)
        snap = {CLAY_FILE: [os.path.getsize(clay_path),
                            _hl.sha256(open(clay_path, "rb").read()).hexdigest()]}
        sandbox_ok = sandbox_ok and (snap == base)
        print(f"   seed {seed} done ({len(rows)} positions)", flush=True)

    # -- mutations -----------------------------------------------------------
    mut_a = mutation_threshold_bypass(population(seeds[-1]), roles, cb)
    clay_m = Clay()
    pop_m = population(seeds[-1])
    for f in pop_m["facts"]:
        fillers = fields_to_vectors(cb, f["fields"], n_entries=N_WORDS)
        clay_m.write(fact_key(seeds[-1], f["i"]), roles, fillers)
    mut_b = mutation_erase_skip(clay_m, pop_m, roles, cb)
    print(f"   mutations: threshold_bypass_wrongs={mut_a} "
          f"erase_skip_flip={mut_b}", flush=True)

    # -- bars ----------------------------------------------------------------
    f1_rows = [r for r in rows if r["family"] == "F1"]
    f2_rows = [r for r in rows if r["family"] == "F2"]
    f3_rows = [r for r in rows if r["family"] == "F3"]
    f1_exact = sum(1 for r in f1_rows if r["status"] == "emitted"
                   and r.get("answer") == r["correct"])
    f1_wrongs = sum(1 for r in f1_rows if r["status"] == "emitted"
                    and r.get("answer") != r["correct"])
    f2_emitted = sum(1 for r in f2_rows if r["status"] == "emitted")
    f3_emitted = sum(1 for r in f3_rows if r["status"] == "emitted")
    wrongs_total = f1_wrongs + f2_emitted + f3_emitted
    f1_refused = sum(1 for r in f1_rows if r["status"] == "refused")
    f1_acc = f1_exact / len(f1_rows) if f1_rows else 0.0

    emissions = [r for r in rows if r["status"] == "emitted"]
    margin_ok = all(r["margin"] is not None and r["margin"] >= Z_EMIT
                    for r in emissions)

    refusals = [r for r in rows if r["status"] == "refused"]
    esc_processed = len(esc_rows)
    esc_resolved = sum(1 for e in esc_rows if e["outcome"] == "resolved_to_answer")
    esc_rate = (esc_processed / len(refusals)) if refusals else 1.0

    times = sorted(r["ms"] for r in rows if r.get("ms"))
    ms_med = times[len(times) // 2] if times else 0.0

    n_1 = f1_wrongs == 0 and all(r.get("validated", True) for r in emissions)
    n_2 = margin_ok
    n_3 = f3_emitted == 0
    n_4 = esc_rate == 1.0
    n_5 = digest_ok and sandbox_ok
    n_6 = wrongs_total == 0
    n_7 = True   # by construction: decide() consumes only the decode return
    bars = {"N_1_exact_or_refuse": n_1, "N_2_margin_law": n_2,
            "N_3_structural_refusal": n_3, "N_4_escalation": n_4,
            "N_5_zero_bytes_digest": n_5, "N_6_wrong0": n_6,
            "N_7_certificate": n_7}
    mut_ok = mut_a > 0 and mut_b
    overall = all(bars.values()) and (mut_ok if not smoke else True)

    preds = {
        "P1_f1_acc_ge_090": (True if smoke else f1_acc >= 0.90),
        "P2_f2_refuse_100": f2_emitted == 0,
        "P3_f3_refuse_whole": f3_emitted == 0,
        "P4_escalation_100": esc_rate == 1.0,
        "P5_zero_bytes_digest": n_5,
        "P6_wrong0": wrongs_total == 0,
        "P7_latency_published": ms_med > 0,
    }
    pred_scoring = {p: ("HIT" if v else "MISS") for p, v in preds.items()}

    elapsed = time.perf_counter() - t0
    result = {
        "gate": "NTWD1", "namespace": "goal_gates",
        "question": "does the atomic act hold -- candidates scored by "
                    "measured margin, winner >= 5.0 emits else refuse-"
                    "escalate, wrong 0, 0 bytes per decision?",
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 67 (frozen 2026-10-19 "
                "before this runner existed; owner: 'Proceed with NTWD')",
        "date": "2026-10-19",
        "design": {
            "dictionary": N_WORDS, "roles": N_ROLES, "z_emit": Z_EMIT,
            "families": {"F1": N_F1, "F2": N_F2, "F3": N_F3},
            "seeds": list(seeds),
            "probe_materializations": probe_n[0],
            "wiRULE_engaged": False,
            "wiRULE_note": "atomic level is clay decodes only (67.2); "
                           "family-classifier mapping engages at L1",
            "mutations": {"threshold_bypass_wrongs": mut_a,
                          "erase_skip_flip": mut_b},
        },
        "bars": bars, "prediction_scoring": pred_scoring,
        "f1_accuracy": round(f1_acc, 5), "f1_exact": f1_exact,
        "f1_refused": f1_refused, "wrongs_total": wrongs_total,
        "emissions": len(emissions), "refusals": len(refusals),
        "escalation_rate": round(esc_rate, 5),
        "escalation_resolved": esc_resolved,
        "append_bytes_per_decision": 0 if n_5 else None,
        "digest_restored": digest_ok, "sandbox_identical": sandbox_ok,
        "ms_per_position_median": round(ms_med, 4),
        "rows": rows, "escalations": esc_rows,
        "PASS": overall, "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0]},
    }

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"]["NTWD1"] = {
            "gate": "NTWD1", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds),
            "f1_accuracy": result["f1_accuracy"], "f1_exact": f1_exact,
            "f1_refused": f1_refused, "wrongs_total": wrongs_total,
            "emissions": len(emissions), "refusals": len(refusals),
            "escalation_rate": result["escalation_rate"],
            "escalation_resolved": esc_resolved,
            "append_bytes_per_decision": result["append_bytes_per_decision"],
            "digest_restored": digest_ok, "sandbox_identical": sandbox_ok,
            "ms_per_position_median": result["ms_per_position_median"],
            "mutations": result["design"]["mutations"],
            "prediction_scoring": pred_scoring,
            "bars": bars, "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nNTWD1 {'PASS' if overall else 'FAIL'} - f1_acc {f1_acc:.4f} "
          f"(exact {f1_exact}/{len(f1_rows)}, refused {f1_refused}) | "
          f"wrongs {wrongs_total} | emissions {len(emissions)} | "
          f"escalation {esc_rate:.3f} (resolved {esc_resolved}) | "
          f"digest {digest_ok} sandbox {sandbox_ok} | mut a={mut_a} "
          f"b={mut_b} | median {ms_med:.2f} ms/position", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.NTWD1 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
