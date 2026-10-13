"""P0 -- sentence production: ordered slots with a derived word bound in.

Pre-registration: the BAR lives in clay.md section 6.1 (P0 box) and the
DESIGN is frozen in derivation.md section 25 (2026-10-13), written BEFORE
any version of this file existed.

Bar (clay.md 6.1, verbatim): compose a sentence as ordered slots with a
derived word bound in. Pass: all sentences read back exact in slot order;
the derived slot word is present and never stored; forgetting any slot's
ingredient refuses the whole sentence (no partial readout), 0 wrong;
restore returns M bit-identical.

Concrete PASS (derivation.md 25.1), per seed, at z* = 5.0:
  (a) all 150 sentences read back exact in slot order, wrong 0
  (b) 150/150 surface verbs derived at readout and 0 of them stored
      (direct-cue refusal AND codebook membership both checked: M1)
  (c) erase one sentence's verb-stem word (exact subtraction) -> that
      sentence refuses WHOLE, all other 149 stay exact (full-population
      re-probe), wrong 0
  (d) restore returns the clay digest bit-identical (T4) and every
      sentence exact again

RUN HISTORY (disclosed in derivation.md 25.4 BEFORE this run):
  Run 1 (same day, superseded) wrote no dictionary entries, erased the
  sentence shape rather than the verb-stem word, and probed provenance by
  membership only -- three deviations from the frozen 25.1 text. This is
  run 2: the 59 dictionary entries (4 determiners, 40 stems, 15 rules
  paired to their suffix-leaf rows) are written into the clay; readout
  re-cues the stem entry and the rule's suffix leaf FROM THE CLAY (M1);
  each surface verb is probed directly (must refuse); the erase removes
  the target sentence's verb-stem ENTRY and the full population is
  re-probed. Bars, grid, z* and seeds are unchanged.

Run:
  .venv/Scripts/python.exe experiments/p0_sentence.py --smoke   # seconds
  .venv/Scripts/python.exe experiments/p0_sentence.py           # ~5 min
"""

from __future__ import annotations

import json
import os
import sys
import time
from collections import Counter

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
S_WORDS = 600                 # derivable vocabulary (40 stems x 15 rules)
N_STEMS = 40
N_RULES = 15
N_SENT = 150
N_SLOTS = 4
SEEDS = (1, 2, 3)
Z_PRIMARY = 5.0               # verdict z* (derivation 8.1 carry)
Z_DIAG = (6.5, 4.5)           # disclosed diagnostics, never verdicts

# M0 mechanism: a word is stem + suffix; rules are written once and pair to
# their suffix-leaf row; the surface verb is composed at readout.
SUFFIX = {0: "ed", 1: "s", 2: "ing", 3: "er", 4: "est", 5: "ly",
          6: "en", 7: "ful", 8: "less", 9: "ous", 10: "ive",
          11: "al", 12: "ic", 13: "ish", 14: "y"}

# slot roles: determiner | subject | verb stem | tense rule
SLOT_ROLES = ("slot:det", "slot:subj", "slot:verbstem", "slot:rule")
DETS = ("the", "a", "this", "that")
BAR_TEXT = ("all sentences exact in slot order; derived slot word present and "
            "never stored; forgetting an ingredient refuses the whole sentence; "
            "restore digest bit-identical; wrong 0 (goal.md clay.md 6.1)")

ENTRY_ROLES = torch.stack([atom("rel:entry")])    # determiner/stem entries
RULE_ROLES = torch.stack([atom("rel:has_prop")])  # rule -> suffix leaf


# --------------------------------------------------------------- vocabulary
def vocabulary(seed: int):
    """(words order, index, rows, cb_T, stems, rules, leaves).

    59 names are WRITTEN as dictionary entries (4 determiners, 40 stems,
    15 rules); 15 suffix leaves are written as the rules' paired fillers
    (M0's pattern). The 600 surface verbs are never written -- only
    produced at readout, so no codebook row and no cue exists for them.
    """
    stems = [f"stem_{i}" for i in range(N_STEMS)]
    rules = [f"rule_{i}" for i in range(N_RULES)]
    leaves = [f"suffix_{SUFFIX[i]}" for i in range(N_RULES)]
    words = list(DETS) + stems + rules + leaves
    index = {w: i for i, w in enumerate(words)}
    rows = torch.stack([atom(f"p0:{w}") for w in words]).to(torch.float32)
    cb_T = rows.T.contiguous()               # (D, n) transposed, fast path
    return words, index, rows, cb_T, stems, rules, leaves


def derived_word(stem: str, rule_i: int) -> str:
    return stem + SUFFIX[rule_i]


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
def write_dictionary(c: Clay, stems: list, rules: list, leaves: list,
                     rows: torch.Tensor, index: dict) -> int:
    """The dictionary itself, in the clay: determiners and stems as
    self-entries, each rule paired to its suffix-leaf row (M0's pattern).
    Returns the number of entries written."""
    n = 0
    for nm in list(DETS) + stems:
        c.write(atom(f"p0-entry:{nm}"), ENTRY_ROLES,
                torch.stack([rows[index[nm]]]))
        n += 1
    for rule, leaf in zip(rules, leaves):
        c.write(atom(f"p0-entry:{rule}"), RULE_ROLES,
                torch.stack([rows[index[leaf]]]))
        n += 1
    return n


def write_sentence(c: Clay, s: dict, rows: torch.Tensor, index: dict):
    """One 4-slot shape: slot:0 det | slot:1 subj | slot:2 verb stem |
    slot:3 rule. Filler vectors are the codebook rows of each slot's word."""
    slot_names = [s["det"], s["subj"], s["vstem"], f"rule_{s['rule_i']}"]
    roles = torch.stack([atom(r) for r in SLOT_ROLES])
    fillers = torch.stack([rows[index[w]] for w in slot_names])
    c.write(atom(f"p0-sent:{s['id']}"), roles, fillers)


def erase_word(c: Clay, name: str, rows: torch.Tensor, index: dict):
    """Exact subtraction of ONE dictionary entry (the frozen (c) target)."""
    c.erase(atom(f"p0-entry:{name}"), ENTRY_ROLES,
            torch.stack([rows[index[name]]]))


def cue_word(c: Clay, name: str, roles: torch.Tensor, words: list,
             cb_T: torch.Tensor, z: float):
    """Decode one dictionary entry. Returns (got_name_or_None, min_z)."""
    rep = c.decode(atom(f"p0-entry:{name}"), roles, cb_T, z_thr=z,
                   transposed=True)
    zs = [zz for _b, _s, zz in rep]
    best = rep[0][0] if rep else None
    got = None if best is None else words[int(best)]
    return got, (min(zs) if zs else float("inf"))


# ------------------------------------------------------------------ readout
def produce(c: Clay, s: dict, words: list, cb_T: torch.Tensor, z: float):
    """Decode the 4 slots in role order, then dependency-cue the verb stem's
    dictionary entry and the rule's suffix leaf FROM THE CLAY (M1's derive).
    Returns (surface_words, verdict, min_z, slot_min_z).

    A refusing decode or cue refuses the WHOLE sentence (rule 3, no partial
    readout). The surface verb is composed at readout and never stored.
    """
    roles = torch.stack([atom(r) for r in SLOT_ROLES])
    rep = c.decode(atom(f"p0-sent:{s['id']}"), roles, cb_T, z_thr=z,
                   transposed=True)
    got = []
    min_z = float("inf")
    slot_min = [float("inf")] * N_SLOTS
    for i, (best, _score, zz) in enumerate(rep):
        slot_min[i] = zz
        if zz < min_z:
            min_z = zz
        if best is None:
            return None, "refused", min_z, slot_min   # refusing slot -> all
        got.append(words[int(best)])
    det_w, subj_w, stem_w, rule_w = got

    # dependency: the verb stem's own dictionary entry must be readable
    got_stem, mz = cue_word(c, stem_w, ENTRY_ROLES, words, cb_T, z)
    min_z = min(min_z, mz)
    if got_stem != stem_w:
        return None, "refused", min_z, slot_min

    # the rule's transform leaf comes FROM THE CLAY, never a local table
    leaf, mz = cue_word(c, rule_w, RULE_ROLES, words, cb_T, z)
    min_z = min(min_z, mz)
    if leaf is None or not leaf.startswith("suffix_"):
        return None, "refused", min_z, slot_min

    surface = [det_w, subj_w, stem_w + leaf[len("suffix_"):]]
    truth = [s["det"], s["subj"], derived_word(s["vstem"], s["rule_i"])]
    return surface, ("exact" if surface == truth else "wrong"), min_z, slot_min


# ---------------------------------------------------------------------- run
def run(seed: int, smoke: bool) -> dict:
    words, index, rows, cb_T, stems, rules, leaves = vocabulary(seed)
    n_sent = 12 if smoke else N_SENT
    sents = sentences(seed, stems, rules)[:n_sent]

    c = Clay()
    n_entries = write_dictionary(c, stems, rules, leaves, rows, index)
    for s in sents:
        write_sentence(c, s, rows, index)
    digest_main = c.digest()

    # dictionary self-check: every entry reads back exact
    dict_checks = dict_exact = 0
    for nm in list(DETS) + stems:
        got, _mz = cue_word(c, nm, ENTRY_ROLES, words, cb_T, Z_PRIMARY)
        dict_checks += 1
        dict_exact += 1 if got == nm else 0
    for rule, leaf in zip(rules, leaves):
        got, _mz = cue_word(c, rule, RULE_ROLES, words, cb_T, Z_PRIMARY)
        dict_checks += 1
        dict_exact += 1 if got == leaf else 0

    # (a)+(b): produce every sentence, tally + provenance probes
    counts = {t: 0 for t in ("exact", "refused", "wrong")}
    derived_present = 0
    derived_stored = 0
    cue_refused = 0
    min_z_all = float("inf")
    slot_min = [float("inf")] * N_SLOTS
    times_ms = []
    surfaces = {}
    for s in sents:
        t0 = time.perf_counter()
        surface, verdict, mz, smin = produce(c, s, words, cb_T, Z_PRIMARY)
        times_ms.append((time.perf_counter() - t0) * 1000.0)
        counts[verdict] += 1
        min_z_all = min(min_z_all, mz)
        for i in range(N_SLOTS):
            slot_min[i] = min(slot_min[i], smin[i])
        if verdict == "exact":
            surf = surface[2]
            surfaces[s["id"]] = surf
            derived_present += 1
            if surf in set(words):
                derived_stored += 1
            # M1's address test: a direct cue of the surface verb refuses
            got, _mz = cue_word(c, surf, ENTRY_ROLES, words, cb_T, Z_PRIMARY)
            cue_refused += 1 if got is None else 0

    # (c): erase the target's VERB-STEM ENTRY; full population re-probed.
    # Target = a sentence whose verb stem is unique in the population, so the
    # frozen "all other 149 stay exact" holds literally.
    stem_counts = Counter(s["vstem"] for s in sents)
    singletons = [s for s in sents if stem_counts[s["vstem"]] == 1]
    assert singletons, ("no sentence with a unique verb stem - population "
                        "cannot satisfy frozen (c)")
    target = singletons[0]
    t_stem = target["vstem"]
    erase_word(c, t_stem, rows, index)

    after = {}
    for s in sents:
        _surface, verdict, _mz, _smin = produce(c, s, words, cb_T, Z_PRIMARY)
        after[s["id"]] = verdict
    refused_ids = sorted(i for i, v in after.items() if v == "refused")
    exact_after = sum(1 for v in after.values() if v == "exact")
    wrong_after = sum(1 for v in after.values() if v == "wrong")
    erase_ok = (refused_ids == [target["id"]] and exact_after == n_sent - 1
                 and wrong_after == 0)

    # (d): restore the entry; digest bit-identical + full population exact
    c.write(atom(f"p0-entry:{t_stem}"), ENTRY_ROLES,
            torch.stack([rows[index[t_stem]]]))
    digest_restored = c.digest()
    digest_match = digest_restored == digest_main
    restored = [produce(c, s, words, cb_T, Z_PRIMARY)[1] for s in sents]
    restored_exact = all(v == "exact" for v in restored)
    restored_wrong = sum(1 for v in restored if v == "wrong")

    wrong = counts["wrong"] + wrong_after + restored_wrong
    passed = (counts["exact"] == n_sent and wrong == 0
              and derived_present == n_sent and derived_stored == 0
              and cue_refused == n_sent and dict_exact == dict_checks
              and erase_ok and digest_match and restored_exact)

    return {
        "seed": seed, "smoke": smoke, "n_sentences": n_sent,
        "counts": counts, "derived_present": derived_present,
        "derived_stored": derived_stored,
        "cue_refused": cue_refused,
        "dictionary": {"entries_written": n_entries,
                       "self_check": f"{dict_exact}/{dict_checks}"},
        "min_z": round(min_z_all, 2),
        "slot_min_z": [round(x, 2) for x in slot_min],
        "median_ms": round(sorted(times_ms)[len(times_ms) // 2], 2),
        "erase": {"target_id": target["id"], "stem": t_stem,
                  "stem_unique_in_population": True,
                  "stem_use_count": stem_counts[t_stem],
                  "singleton_stems_in_population": sum(
                      1 for v in stem_counts.values() if v == 1),
                  "refused_ids": refused_ids,
                  "expected_refused_ids": [target["id"]],
                  "exact_after": exact_after,
                  "wrong_after": wrong_after, "ok": erase_ok},
        "restore": {"digest_match": digest_match,
                    "all_exact": restored_exact},
        "wrong": wrong, "PASS": passed,
    }


def main() -> int:
    smoke = "--smoke" in sys.argv
    ensure_dirs()
    t0 = time.time()
    label = "P0 smoke" if smoke else "P0 sentence production (run 2)"
    print(f"== {label} (dict {S_WORDS} words, {N_SENT} sentences x "
          f"{N_SLOTS} slots) ==", flush=True)
    seeds = (1,) if smoke else SEEDS
    per_seed = [run(seed, smoke) for seed in seeds]
    for r in per_seed:
        print(f"   seed {r['seed']}: exact {r['counts']['exact']}/"
              f"{r['n_sentences']} refused {r['counts']['refused']} "
              f"wrong {r['counts']['wrong']} | derived "
              f"{r['derived_present']}/{r['n_sentences']} stored "
              f"{r['derived_stored']} cue-refused {r['cue_refused']} | "
              f"dict {r['dictionary']['self_check']} | erase refused ids "
              f"{r['erase']['refused_ids']} "
              f"{'ok' if r['erase']['ok'] else 'BAD'} | restore "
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
                "(design, frozen 2026-10-13 before any runner existed)",
        "date": "2026-10-13",
        "note": "run 2 supersedes run 1; run-1 deviations disclosed in "
                "derivation.md section 25.4 before this data (dictionary "
                "entries now written, cues read from the clay, verb-stem "
                "entry erased, provenance direct-cue probed). Bars "
                "unchanged.",
        "design": {"S_words": S_WORDS, "n_stems": N_STEMS,
                   "n_rules": N_RULES,
                   "n_sentences": N_SENT if not smoke
                   else per_seed[0]["n_sentences"],
                   "n_slots": N_SLOTS, "slots": list(SLOT_ROLES),
                   "z_verdict": Z_PRIMARY, "z_diag": list(Z_DIAG),
                   "single_shard": True},
        "per_seed": per_seed,
        "totals": {"exact": sum(r["counts"]["exact"] for r in per_seed),
                   "sentences": sum(r["n_sentences"] for r in per_seed),
                   "derived_present": sum(r["derived_present"]
                                          for r in per_seed),
                   "derived_stored": sum(r["derived_stored"]
                                         for r in per_seed),
                   "cue_refused": sum(r["cue_refused"] for r in per_seed),
                   "dict_self_check": [
                       r["dictionary"]["self_check"] for r in per_seed],
                   "wrong": sum(r["wrong"] for r in per_seed)},
        "cross_shard_diagnostic": {
            "note": "composed-query latency linear in files touched, "
                    "decode-bound at 98% (load 0.8 ms = 2%, decode "
                    "42.7 ms); diagnostic experiments/diag_crossshard.py, "
                    "non-binding, k-shard ms disclosed, never a bar",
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
          f"{t['derived_stored']} cue-refused {t['cue_refused']} "
          f"wrong {t['wrong']}")
    print(f"wrote {out_path}" + ("" if smoke else " and ledger goal_gates.P0")
          + f" in {elapsed:.1f}s")
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
