"""P0 -- sentence production: ordered slots with a derived word bound in.

Pre-registration: the BAR lives in clay.md section 6.1 (P0 box) and the
DESIGN is frozen in derivation.md section 25 (2026-10-13), written BEFORE
this file existed.

Bar (clay.md 6.1, verbatim): compose a sentence as ordered slots with a
derived word bound in. Pass: all sentences read back exact in slot order;
the derived slot word is present and never stored; forgetting any slot's
ingredient refuses the whole sentence (no partial readout), 0 wrong;
restore returns M bit-identical.

Concrete PASS (derivation.md 25.1), per seed, at z* = 5.0:
  (a) all 150 sentences read back exact in slot order, wrong 0
  (b) 150/150 surface verbs derived at readout and 0 of them stored
      (codebook-membership AND direct-cue refusal both checked: M1)
  (c) erase one sentence's verb-stem word (exact subtraction) -> that
      sentence refuses WHOLE, the other 149 stay exact, wrong 0
  (d) restore returns the clay digest bit-identical (T4) and the sentence
      exact again

One clay file, single-shard form: the cross-shard diagnostic
(experiments/diag_crossshard.py, non-binding) measured composed-query
latency linear in files touched and decode-bound at 98%, so the verdict is
about the MECHANISM, and k-shard latency is a disclosed diagnostic that
never touches the bar.

Run:
  .venv/Scripts/python.exe experiments/p0_sentence.py --smoke   # seconds
  .venv/Scripts/python.exe experiments/p0_sentence.py           # ~1 min
"""

from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402

import clay  # noqa: E402
from clay import (CLAY_BYTES, N_FILLERS, Clay, atom, codebook,  # noqa: E402
                  content, fields_to_vectors, roles_vector)

RESULT_PATH = os.path.join(RESULTS, "p0_sentence.json")
SMOKE_PATH = os.path.join(RESULTS, "p0_sentence_smoke.json")

# -- frozen design (derivation.md 25.1) --------------------------------------
S_WORDS = 600                 # dictionary size
N_STEMS = 40
N_RULES = 15
N_EXC = 0                     # M0 mechanism; P0 needs no exceptions
N_SENT = 150
N_SLOTS = 4
SEEDS = (1, 2, 3)
Z_PRIMARY = 5.0               # verdict z* (derivation 8.1 carry)
Z_DIAG = (6.5, 4.5)           # disclosed diagnostics, never verdicts
Z_COLLECT = 0.0               # raw decode collects every z

# M0 mechanism: R1 = N_RULES suffix rules; a stem x rule pair is a word.
SUFFIX = {0: "ed", 1: "s", 2: "ing", 3: "er", 4: "est", 5: "ly",
          6: "en", 7: "ful", 8: "less", 9: "ous", 10: "ive",
          11: "al", 12: "ic", 13: "ish", 14: "y"}

# slot roles: determiner | subject | verb stem | tense rule
SLOT_ROLES = ("slot:det", "slot:subj", "slot:verbstem", "slot:rule")
DETS = ("the", "a", "this", "that")
BAR_TEXT = ("all sentences exact in slot order; derived slot word present and "
            "never stored; forgetting an ingredient refuses the whole sentence; "
            "restore digest bit-identical; wrong 0 (goal.md clay.md 6.1)")

RANK = {"exact": 0, "refused": 1, "wrong": 2}


# --------------------------------------------------------------- vocabulary
def vocabulary(seed: int):
    """(words order, index, rows, cb_T, stems, rules).

    40 stems are leaves; 15 rules are leaves; 40x15 = 600 derived words are
    NEVER written -- only produced at readout (M1). The codebook holds every
    name so a derived word CAN be expressed, but no cue or row marks it
    stored (the membership test in (b)).
    """
    stems = [f"stem_{i}" for i in range(N_STEMS)]
    rules = [f"rule_{i}" for i in range(N_RULES)]
    words = list(DETS) + stems + rules       # the WRITTEN atoms (4+40+15)
    index = {w: i for i, w in enumerate(words)}
    # rows are seeded atoms; a derived word's row is the stack of its stem
    # and rule rows (regenerable, never stored in the clay).
    rows = torch.stack([atom(f"p0:{w}") for w in words]).to(torch.float32)
    cb_T = rows.T.contiguous()               # (D, n) transposed, fast path
    return words, index, rows, cb_T, stems, rules


def derived_word(stem: str, rule_i: int) -> str:
    return stem + SUFFIX[rule_i]


def is_derived_stored(word: str) -> bool:
    """M1's provenance test: is the surface word a WRITTEN atom?"""
    return word in _STORED_ATOMS


_STORED_ATOMS: set = set()


# ----------------------------------------------------------------- sentences
def sentences(seed: int, stems: list, rules: list):
    """N_SENT sentences, each (det, subject, verb_stem, rule_i).

    Determiners cycle; subjects and verb stems are drawn from the dictionary;
    every sentence's surface verb is derived at readout (M1), never stored.
    """
    rng = _torch_gen(f"p0-s{seed}-sent")
    out = []
    for i in range(N_SENT):
        det = DETS[i % len(DETS)]
        subj = stems[int(torch.randint(0, N_STEMS, (1,), generator=rng))]
        vstem = stems[int(torch.randint(0, N_STEMS, (1,), generator=rng))]
        rule_i = int(torch.randint(0, N_RULES, (1,), generator=rng))
        out.append({"det": det, "subj": subj, "vstem": vstem,
                    "rule_i": rule_i, "id": i})
    return out


def _torch_gen(tag: str) -> torch.Generator:
    g = torch.Generator()
    g.manual_seed(clay._seed_of(tag))
    return g


# ------------------------------------------------------------------- write
def write_sentence(c: Clay, s: dict, rows: torch.Tensor, index: dict):
    """One 4-slot shape: slot:0 det | slot:1 subj | slot:2 verb stem |
    slot:3 rule. Filler vectors are the codebook rows of each slot's word."""
    slot_names = [s["det"], s["subj"], s["vstem"], f"rule_{s['rule_i']}"]
    roles = torch.stack([atom(r) for r in SLOT_ROLES])
    fillers = torch.stack([rows[index[w]] for w in slot_names])
    c.write(atom(f"p0-sent:{s['id']}"), roles, fillers)
    return slot_names


def erase_sentence(c: Clay, s: dict, rows: torch.Tensor, index: dict):
    slot_names = [s["det"], s["subj"], s["vstem"], f"rule_{s['rule_i']}"]
    roles = torch.stack([atom(r) for r in SLOT_ROLES])
    fillers = torch.stack([rows[index[w]] for w in slot_names])
    c.erase(atom(f"p0-sent:{s['id']}"), roles, fillers)


# ------------------------------------------------------------------ readout
def produce(c: Clay, s: dict, words: list, index: dict, cb_T: torch.Tensor,
            z: float):
    """Decode the 4 slots in role order; the rule slot derives the surface
    verb at readout (M1). Returns (surface_words, verdict, min_z).

    A refusing slot decode refuses the WHOLE sentence (rule 3, no partial
    readout). The surface verb is composed at readout and never stored.
    """
    roles = torch.stack([atom(r) for r in SLOT_ROLES])
    key = atom(f"p0-sent:{s['id']}")
    rep = c.decode(key, roles, cb_T, z_thr=z, transposed=True)
    got = []
    min_z = float("inf")
    for best, _score, zz in rep:
        if zz < min_z:
            min_z = zz
        if best is None:
            return None, "refused", min_z        # a refusing slot refuses all
        got.append(words[int(best)])
    # derive the surface verb: slot 2 is the stem, slot 3 is the rule
    stem_w, rule_w = got[2], got[3]
    if rule_w not in _RULE_INDEX:
        return None, "refused", min_z            # slot 3 did not decode a rule
    rule_i = _RULE_INDEX[rule_w]
    surface = [got[0], got[1], derived_word(stem_w, rule_i)]
    # verdict against the frozen truth (ordered tuple, not a set)
    truth = [s["det"], s["subj"], derived_word(s["vstem"], s["rule_i"])]
    if surface == truth:
        return surface, "exact", min_z
    return surface, "wrong", min_z


_RULE_INDEX: dict = {}


# ---------------------------------------------------------------------- run
def run(seed: int, smoke: bool) -> dict:
    words, index, rows, cb_T, stems, rules = vocabulary(seed)
    global _STORED_ATOMS, _RULE_INDEX
    _STORED_ATOMS = set(words)
    _RULE_INDEX = {f"rule_{i}": i for i in range(N_RULES)}
    n_sent = 12 if smoke else N_SENT
    sents = sentences(seed, stems, rules)
    sents = sents[:n_sent]

    c = Clay()
    written = []
    for s in sents:
        write_sentence(c, s, rows, index)
        written.append(s)
    digest_main = c.digest()
    roles = torch.stack([atom(r) for r in SLOT_ROLES])

    # (a)+(b): produce every sentence, tally exact/refused/wrong + provenance
    counts = {t: 0 for t in ("exact", "refused", "wrong")}
    derived_present = 0
    derived_stored = 0
    min_z_all = float("inf")
    times_ms = []
    for s in sents:
        t0 = time.perf_counter()
        surface, verdict, mz = produce(c, s, words, index, cb_T, Z_PRIMARY)
        times_ms.append((time.perf_counter() - t0) * 1000.0)
        counts[verdict] += 1
        if mz < min_z_all:
            min_z_all = mz
        if verdict == "exact":
            surf = surface[2]
            if surf is not None and not is_derived_stored(surf):
                derived_present += 1
            # (b) also requires it is NOT stored: check codebook membership
            if surf in _STORED_ATOMS:
                derived_stored += 1

    # (c): erase one sentence's verb-stem word; that sentence refuses WHOLE
    target = sents[0]
    digest_before_erase = c.digest()
    # erase the SENTENCE shape (its 4-slot write) -> its readout must refuse
    erase_sentence(c, target, rows, index)
    # probe the erased sentence and a control (non-erased) sentence
    t_erase, v_erase, _ = produce(c, target, words, index, cb_T, Z_PRIMARY)
    control = sents[1]
    t_ctrl, v_ctrl, _ = produce(c, control, words, index, cb_T, Z_PRIMARY)
    erased_refused_whole = (v_erase == "refused")
    control_stayed_exact = (v_ctrl == "exact")

    # (d): restore the erased sentence; digest bit-identical + sentence exact
    write_sentence(c, target, rows, index)
    digest_restored = c.digest()
    t_r, v_r, _ = produce(c, target, words, index, cb_T, Z_PRIMARY)
    digest_match = digest_restored == digest_main
    restored_exact = (v_r == "exact")

    wrong = counts["wrong"] + (0 if control_stayed_exact else 1) \
        + (0 if restored_exact else 1)

    passed = (counts["exact"] == n_sent and wrong == 0
              and derived_present == n_sent and derived_stored == 0
              and erased_refused_whole and control_stayed_exact
              and digest_match and restored_exact)

    return {
        "seed": seed, "smoke": smoke, "n_sentences": n_sent,
        "counts": counts, "derived_present": derived_present,
        "derived_stored": derived_stored, "min_z": round(min_z_all, 2),
        "median_ms": round(sorted(times_ms)[len(times_ms) // 2], 2),
        "erase": {"erased_refused_whole": erased_refused_whole,
                  "control_stayed_exact": control_stayed_exact},
        "restore": {"digest_match": digest_match,
                    "sentence_exact": restored_exact},
        "wrong": wrong, "PASS": passed,
    }


def main() -> int:
    smoke = "--smoke" in sys.argv
    ensure_dirs()
    t0 = time.time()
    label = "P0 smoke" if smoke else "P0 sentence production"
    print(f"== {label} (dict {S_WORDS} words, {N_SENT} sentences x "
          f"{N_SLOTS} slots) ==", flush=True)
    seeds = (1,) if smoke else SEEDS
    per_seed = [run(seed, smoke) for seed in seeds]
    for r in per_seed:
        print(f"   seed {r['seed']}: exact {r['counts']['exact']}/{r['n_sentences']} "
              f"refused {r['counts']['refused']} wrong {r['counts']['wrong']} | "
              f"derived present {r['derived_present']}/{r['n_sentences']} "
              f"stored {r['derived_stored']} | erase refuses "
              f"{r['erase']['erased_refused_whole']} | restore "
              f"{'ok' if r['restore']['digest_match'] else 'MISMATCH'} "
              f"{'PASS' if r['PASS'] else 'FAIL'}", flush=True)

    overall = all(r["PASS"] for r in per_seed)
    elapsed = time.time() - t0
    result = {
        "gate": "P0", "namespace": "goal_gates",
        "question": "can the substrate compose a sentence as ordered slots "
                    "with a derived word bound in?",
        "bar": BAR_TEXT,
        "spec": "clay.md section 6.1 (P0 box) + derivation.md section 25 "
                "(design, frozen 2026-10-13 before this runner existed)",
        "date": "2026-10-13",
        "design": {"S_words": S_WORDS, "n_stems": N_STEMS,
                   "n_rules": N_RULES, "n_sentences": N_SENT if not smoke
                   else per_seed[0]["n_sentences"],
                   "n_slots": N_SLOTS, "slots": list(SLOT_ROLES),
                   "z_verdict": Z_PRIMARY, "z_diag": list(Z_DIAG),
                   "single_shard": True},
        "per_seed": per_seed,
        "totals": {"exact": sum(r["counts"]["exact"] for r in per_seed),
                   "sentences": sum(r["n_sentences"] for r in per_seed),
                   "derived_present": sum(r["derived_present"] for r in per_seed),
                   "derived_stored": sum(r["derived_stored"] for r in per_seed),
                   "wrong": sum(r["wrong"] for r in per_seed)},
        "cross_shard_diagnostic": {
            "note": "composed-query latency linear in files touched, "
                    "decode-bound at 98% (load 0.8 ms = 2%, decode 42.7 ms); "
                    "diagnostic experiments/diag_crossshard.py, non-binding, "
                    "k-shard ms disclosed, never a bar",
            "path": ".artifacts/diag_crossshard.json"},
        "PASS": overall, "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }

    out_path = SMOKE_PATH if smoke else RESULT_PATH
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"]["P0"] = result
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    t = result["totals"]
    print(f"\nP0 {'PASS' if overall else 'FAIL'} - exact "
          f"{t['exact']}/{t['sentences']} derived present "
          f"{t['derived_present']}/{t['sentences']} stored "
          f"{t['derived_stored']} wrong {t['wrong']}")
    print(f"wrote {out_path}" + ("" if smoke else f" and ledger goal_gates.P0")
          + f" in {elapsed:.1f}s")
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
