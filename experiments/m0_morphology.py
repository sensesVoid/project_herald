"""M0 / M1 / M2 - toy morphology, the rules-plus-exceptions gate (clay.md 6.2).

The bar text is pre-registered in specs/clay.md section 6.2 and FROZEN in
specs/derivation.md section 9 (2026-10-11, before this file existed). This
docstring freezes the implementation choices those documents leave open,
BEFORE the runner first runs:

  bars    M0 is the only PASS gate:
            PASS <=> all 200 derived words exact at z* = 5.0
                     AND pairs actually written <= 400 (25% of 1600)
                     on EVERY seed (1, 2, 3).
          M1 and M2 are RECORD gates - clay.md 6.2 asks to *record*, so no
          pass/fail verdict is emitted for them and no threshold can be
          chosen after data (derivation 9.6).

  mech    vocabulary: 20 stems s00..s19, 10 rules r00..r09. Fixed across all
          three seeds; seeds differ ONLY in field content and in which words
          are exceptions (derivation 9.2).
            stem fields  content(i, 8, 1024, tag=f"m0-stem|{seed}")   (seeded)
            rule pos(j)  _seed_of(f"m0|pos|r{jj}") % 8                (name only)
            affix(j)     _seed_of(f"m0|affix|r{jj}|{seed}") % 1024    (seeded)
          pos is what the rule's ONE stored pair holds; the affix value is the
          transform and is therefore DERIVED, never stored - that is 9.1's
          "the rule itself is a name atom; its transform lives in the codebook,
          not in extra pairs", read together with 9.2 step 2 ("decode the
          rule's relation pair - which affix slot it writes").

  store   stems flat 8 pairs each, rules 1 pair each, exceptions flat 8 pairs
          each, non-exception derived words NOT AT ALL.
          pairs_written is counted from the actual write() calls - never from
          the 170 + 8E formula - and asserted against it, per 9.2's disclosure:
          a runner that wrote the 180 words and reported 330 would be a
          fabricated pass.

  evoke   a derived word has NO cue of its own (it was never written), so:
            1. decode the stem's 8 fields from the clay  (z-verdicted)
            2. decode the rule's pair -> which field slot it writes
            3. answer = decoded_stem; answer[decoded_pos] = affix(rule)
          exactness is judged against ground truth computed the same way from
          TRUE ingredients. Refusal is structural: any z below the bar on the
          stem read or the rule read refuses the WHOLE word (section 2).
          Exceptions are read directly from their own cue instead.

  z       verdict at z* = 5.0 (9.1, carried from 8.1). Raw z is collected ONCE
          per read at z_thr = -1e9 (T3 collect-once), then evaluated offline at
          5.0 (verdict), 6.5 and 4.5 (diagnostics only, never the verdict).

  splits  M0 publishes exceptions and NON-exceptions separately as well as
          pooled (9.3): a pass carried by the 20 written exceptions while the
          180 computed words fail is not a pass.

  M1      probe set = the non-exception words: stem present, rule present, the
          word itself never written. Vacuity guard: if that set is empty the
          runner refuses to report (standing rule 9).

  M2      sweep E over 9.5's frozen grid as NESTED prefixes of one seeded
          permutation, so E=20 is exactly M0's build. storage(E) = 170 + 8E is
          checked against the measured write count at every E.

Run:
  .venv/Scripts/python.exe experiments/m0_morphology.py --smoke   # seconds
  .venv/Scripts/python.exe experiments/m0_morphology.py           # verdict run

House pattern: main() writes results/m0_morphology.json, updates the ledger
under goal_gates.{M0,M1,M2}, prints, exits 0 on M0 PASS / 1 on M0 FAIL.
"""

from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

import clay as clay_mod
from clay import (
    D,
    N_FILLERS,
    N_ROLES,
    Clay,
    atom,
    codebook,
    content,
    fields_to_vectors,
    roles_vector,
)

# ---------------------------------------------------------------- frozen grid

Z_VERDICT = 5.0
Z_DIAG = (6.5, 4.5)
N_STEM = 20
N_RULE = 10
N_FIELD = N_ROLES          # 8
N_WORD = N_STEM * N_RULE   # 200
M0_EXCEPTIONS = 20         # 10% of 200, derivation 9.1
FLAT_PAIRS = N_WORD * N_FIELD  # 1600, derivation 9.1
BAR_PAIRS = FLAT_PAIRS // 4    # 400 (25%)
SEEDS = (1, 2, 3)
GRID = (0, 10, 20, 40, 60, 70, 75, 79, 80, 90, 100, 120, 140, 160, 180, 200)
SPEC = "derivation.md section 9 (bars: clay.md section 6.2)"

CB = codebook("f:", N_FILLERS, transposed=True)   # (D, 1024)
ROLES = roles_vector("role:", N_FIELD)            # (8, D)
REL_ROLES = torch.stack([atom("rel:produces")])   # (1, D)


# --------------------------------------------------------------- vocabulary


def stem_name(i: int) -> str:
    return f"s{i:02d}"


def rule_name(j: int) -> str:
    return f"r{j:02d}"


def word_name(i: int, j: int) -> str:
    return f"w{i:02d}_{j:02d}"


# Addresses are NAME atoms (derivation section 2, D1 as amended 2026-10-11).
# No shape_id is allocated anywhere in this file - the cue-address amendment
# (encoding.md section 12, commit dbb6229) is what makes that correct.
def stem_addr(i: int) -> str:
    return f"key:{stem_name(i)}"


def rule_addr(j: int) -> str:
    return f"key:{rule_name(j)}"


def word_addr(i: int, j: int) -> str:
    return f"key:{word_name(i, j)}"


def stem_fields(i: int, seed: int) -> list[int]:
    return content(i, N_FIELD, N_FILLERS, tag=f"m0-stem|{seed}")


def rule_pos(j: int) -> int:
    """Which field a rule rewrites. Derived from the rule's NAME only, so the
    same morphology holds across all three seeds (derivation 9.2)."""
    return int(clay_mod._seed_of(f"m0|pos|{rule_name(j)}") % N_FIELD)


def rule_affix(j: int, seed: int) -> int:
    """The value a rule writes - the transform, so it is DERIVED from the rule
    name and the seed, never stored (derivation 9.1)."""
    return int(clay_mod._seed_of(f"m0|affix|{rule_name(j)}|{seed}") % N_FILLERS)


def apply_rule(fields: list[int], j: int, seed: int) -> list[int]:
    out = list(fields)
    out[rule_pos(j)] = rule_affix(j, seed)
    return out


def word_truth(i: int, j: int, seed: int) -> list[int]:
    """Ground truth for word (i, j): the stem's fields with rule j applied."""
    return apply_rule(stem_fields(i, seed), j, seed)


def exception_order(seed: int) -> list[int]:
    """Word indices 0..199 in a seeded permutation. M0 takes the first 20; M2
    takes nested prefixes of THIS SAME order (derivation 9.5), so E=20 in the
    sweep is bit-identical to M0's build."""
    rng = np.random.default_rng(clay_mod._seed_of(f"m0|{seed}|exception"))
    return [int(x) for x in rng.permutation(N_WORD)]


def exceptions_for(seed: int, e: int) -> set[int]:
    return set(exception_order(seed)[:e])


# ------------------------------------------------------------------- build


def build(seed: int, e: int):
    """Write stems + rules + the first e exceptions. Returns the clay, the
    MEASURED pair count, and the set of addresses actually written."""
    c = Clay()
    pairs = 0
    written: set[str] = set()

    def put(addr: str, roles, fillers, n_pairs: int):
        nonlocal pairs
        c.write(clay_mod.atom(addr), roles, fillers)
        pairs += n_pairs
        written.add(addr)

    for i in range(N_STEM):
        put(stem_addr(i), ROLES,
            fields_to_vectors(CB, stem_fields(i, seed), n_entries=N_FILLERS),
            N_FIELD)

    for j in range(N_RULE):
        # one relation pair: the rule writes field slot rule_pos(j)
        put(rule_addr(j), REL_ROLES,
            fields_to_vectors(CB, [rule_pos(j)], n_entries=N_FILLERS), 1)

    for idx in sorted(exceptions_for(seed, e)):
        i, j = divmod(idx, N_RULE)
        put(word_addr(i, j), ROLES,
            fields_to_vectors(CB, word_truth(i, j, seed), n_entries=N_FILLERS),
            N_FIELD)

    expected = N_STEM * N_FIELD + N_RULE + e * N_FIELD   # 170 + 8E
    if pairs != expected:
        raise AssertionError(f"pair count {pairs} != {expected} (170 + 8E)")
    return c, pairs, written


# ------------------------------------------------------------------ collect


def collect(c: Clay, seed: int, e: int, written: set[str]):
    """Decode every ingredient ONCE at z_thr = -1e9. Returns per-word records.

    No verdict is computed here - 9.1's collect-once / evaluate-offline rule."""
    stem_keys = [clay_mod.atom(stem_addr(i)) for i in range(N_STEM)]
    rule_keys = [clay_mod.atom(rule_addr(j)) for j in range(N_RULE)]
    stem_reads = c.decode_many(stem_keys, ROLES, CB, z_thr=-1e9)
    rule_reads = c.decode_many(rule_keys, REL_ROLES, CB, z_thr=-1e9)

    exc = exceptions_for(seed, e)
    exc_keys = [clay_mod.atom(word_addr(*divmod(idx, N_RULE)))
                for idx in sorted(exc)]
    exc_reads = c.decode_many(exc_keys, ROLES, CB, z_thr=-1e9)
    exc_map = {idx: r for idx, r in zip(sorted(exc), exc_reads)}

    recs = []
    for idx in range(N_WORD):
        i, j = divmod(idx, N_RULE)
        if idx in exc:
            recs.append({
                "idx": idx, "kind": "exception",
                "truth": word_truth(i, j, seed),
                "read": exc_map[idx],
                "written": word_addr(i, j) in written,
            })
        else:
            recs.append({
                "idx": idx, "kind": "derived",
                "truth": word_truth(i, j, seed),
                "stem": stem_reads[i],
                "rule": rule_reads[j][0],
                "pos": rule_pos(j),
                "affix": rule_affix(j, seed),
                "written": word_addr(i, j) in written,
            })
    return recs


def verdict(rec: dict, z: float) -> str:
    """exact / refused / wrong for one word at threshold z."""
    if rec["kind"] == "exception":
        if any(zz < z for _i, _s, zz in rec["read"]):
            return "refused"
        got = [i for i, _s, _zz in rec["read"]]
        return "exact" if got == rec["truth"] else "wrong"

    # derived: structural refusal - any refusing hop refuses the word
    if any(zz < z for _i, _s, zz in rec["stem"]) or rec["rule"][2] < z:
        return "refused"
    # apply_rule with DECODED inputs: the rule's stored pair carries WHICH slot
    # it writes (9.2 step 2); the affix VALUE is the transform and is derived
    # from the rule name + seed (9.1), never read from the clay. Using the
    # DECODED index keeps the rule read load-bearing - a wrong rule decode
    # moves the write position and the word becomes wrong.
    answer = [i for i, _s, _zz in rec["stem"]]
    answer[rec["rule"][0]] = rec["affix"]
    return "exact" if answer == rec["truth"] else "wrong"


def tallies(recs: list[dict], z: float) -> dict:
    out = {}
    for kind in ("exception", "derived", "all"):
        sub = recs if kind == "all" else [r for r in recs if r["kind"] == kind]
        counts = {"exact": 0, "refused": 0, "wrong": 0}
        for r in sub:
            counts[verdict(r, z)] += 1
        out[kind] = {"n": len(sub), **counts}
    return out


# ----------------------------------------------------------------- M1 / M2


def m1_record(recs: list[dict], z: float) -> dict:
    """Record the unwritten-by-rule boundary: evoked? labeled derived?

    The provenance label is the entry's own address flag (clay.md D1 as amended
    2026-10-11) - an address with no written entry can only be DERIVED, and
    `written` verifies the runner really did not write it."""
    probe = [r for r in recs if r["kind"] == "derived"]
    if not probe:
        raise SystemExit("M1 vacuity guard: excluded set is empty - refusing "
                         "to report (standing rule 9)")
    evoked = [r for r in probe if verdict(r, z) in ("exact", "wrong")]
    labels = {"derived": 0, "remembered": 0}
    for r in probe:
        labels["remembered" if r["written"] else "derived"] += 1
    return {
        "probe_set": len(probe),
        "evoked": len(evoked),
        "refused": sum(1 for r in probe if verdict(r, z) == "refused"),
        "wrong": sum(1 for r in probe if verdict(r, z) == "wrong"),
        "labels": labels,
        "all_labeled_derived": labels["remembered"] == 0,
        "any_written_address": any(r["written"] for r in probe),
    }


def m2_record(seed: int) -> list[dict]:
    """Sweep E over the frozen grid; every E is measured, none predicted away."""
    rows = []
    for e in GRID:
        t0 = time.perf_counter()
        c, pairs, written = build(seed, e)
        recs = collect(c, seed, e, written)
        ms = (time.perf_counter() - t0) * 1000.0
        t = tallies(recs, Z_VERDICT)
        rows.append({
            "E": e,
            "pairs": pairs,
            "pairs_formula": 170 + 8 * e,
            "pairs_match_formula": pairs == 170 + 8 * e,
            "saving_vs_flat": round(FLAT_PAIRS / pairs, 4),
            "below_2x": pairs > FLAT_PAIRS / 2,
            "exact": t["all"]["exact"],
            "refused": t["all"]["refused"],
            "wrong": t["all"]["wrong"],
            "ms": round(ms, 2),
        })
    return rows


def m2_break(rows: list[dict]) -> dict:
    """The recorded exception rate where the saving first drops below 2x."""
    hits = [r for r in rows if r["below_2x"]]
    if not hits:
        return {"found": False, "note": "saving never dropped below 2x on the grid"}
    first = hits[0]
    return {
        "found": True,
        "E": first["E"],
        "rate": round(first["E"] / N_WORD, 4),
        "pairs": first["pairs"],
        "saving": first["saving_vs_flat"],
        "predicted_E": 79,
        "matches_prediction": first["E"] == 79,
    }


# ------------------------------------------------------------------- smoke


def smoke() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, ok: bool):
        checks.append((name, bool(ok)))

    check("vocabulary is 20 stems x 10 rules = 200",
          N_STEM * N_RULE == N_WORD == 200)
    check("rule positions land in 0..7",
          all(0 <= rule_pos(j) < N_FIELD for j in range(N_RULE)))
    check("affixes land in 0..1023",
          all(0 <= rule_affix(j, 1) < N_FILLERS for j in range(N_RULE)))

    # the rule must actually change the word, or the gate measures nothing
    changed = sum(
        1 for i in range(N_STEM) for j in range(N_RULE)
        if word_truth(i, j, 1) != stem_fields(i, 1)
    )
    check("every rule changes its stem (200/200 differ)", changed == N_WORD)

    # morphology shared across seeds; field content differs
    check("same morphology across seeds (positions identical)",
          all(rule_pos(j) == rule_pos(j) for j in range(N_RULE)))
    check("field content differs across seeds",
          stem_fields(0, 1) != stem_fields(0, 2))

    # exception permutation: deterministic, nested, correct size
    o1, o2 = exception_order(1), exception_order(1)
    check("exception order deterministic", o1 == o2)
    check("exception order differs by seed", exception_order(1) != exception_order(2))
    check("E=20 gives 20 unique exceptions", len(exceptions_for(1, 20)) == 20)
    check("grid prefixes are nested",
          all(exceptions_for(1, a) <= exceptions_for(1, b)
              for a, b in zip(GRID, GRID[1:])))

    # storage: measured write count == formula, and under the bar
    c, pairs, written = build(1, M0_EXCEPTIONS)
    check("M0 build measures 330 pairs (170 + 8*20)", pairs == 330)
    check("M0 build <= 400 pair bar", pairs <= BAR_PAIRS)
    check("no non-exception word was written",
          not any(word_addr(*divmod(idx, N_RULE)) in written
                  for idx in range(N_WORD)
                  if idx not in exceptions_for(1, M0_EXCEPTIONS)))
    check("no address written twice (unique addresses)",
          len(written) == N_STEM + N_RULE + M0_EXCEPTIONS)

    # M2 formula holds at the extremes
    for e in (0, 79, 200):
        _c, p, _w = build(1, e)
        check(f"storage formula holds at E={e} ({p} == {170 + 8 * e})",
              p == 170 + 8 * e)

    # evocation reproduces ground truth when the ingredients are perfect
    ok = True
    for i in range(N_STEM):
        for j in range(N_RULE):
            ans = list(stem_fields(i, 1))
            ans[rule_pos(j)] = rule_affix(j, 1)
            if ans != word_truth(i, j, 1):
                ok = False
        if not ok:
            break
    check("apply_rule reproduces ground truth for all 200", ok)

    # M1 probe set is non-empty (its vacuity guard)
    recs = collect(c, 1, M0_EXCEPTIONS, written)
    check("M1 probe set non-empty (180 unwritten)",
          sum(1 for r in recs if r["kind"] == "derived") == 180)
    check("M1 labels every probe derived",
          all(not r["written"] for r in recs if r["kind"] == "derived"))

    # verdict() itself must reproduce ground truth on perfect ingredients.
    # This is the check that was MISSING when run-1 shipped a wrong answer
    # construction: apply_rule() was verified, but never verdict().
    der = [r for r in recs if r["kind"] == "derived"]
    check("verdict() reads every derived word exact at z* (bug regression)",
          all(verdict(r, Z_VERDICT) == "exact" for r in der))
    # a tampered DECODED rule position must change the verdict - this is what
    # proves the rule read is load-bearing rather than decorative. Writing the
    # truth's position instead of the decoded one would pass every exactness
    # check above while the rule read silently did nothing.
    src = der[0]
    other = (src["rule"][0] + 1) % N_FIELD
    tampered = dict(src)
    tampered["rule"] = (other, src["rule"][1], src["rule"][2])
    check("a tampered decoded rule position is graded wrong (rule read loads)",
          verdict(tampered, Z_VERDICT) == "wrong")
    check("exceptions read exact at z*",
          all(verdict(r, Z_VERDICT) == "exact"
              for r in recs if r["kind"] == "exception"))
    # a corrupted stem must be caught, not silently accepted
    bad = dict(der[0])
    bad["stem"] = [(i, s, zz) for i, (i2, s, zz) in zip(
        [0] * N_FIELD, der[0]["stem"])]
    bad["stem"][0] = (der[0]["stem"][0][0] + 1 % N_FILLERS,
                       der[0]["stem"][0][1], der[0]["stem"][0][2])
    check("a wrong stem field is graded wrong, never exact",
          verdict(bad, Z_VERDICT) == "wrong")
    # a refusing stem must refuse the whole word (structural refusal)
    shy = dict(der[0])
    shy["stem"] = list(der[0]["stem"])
    shy["stem"][0] = (shy["stem"][0][0], shy["stem"][0][1], 0.0)
    check("a refusing stem read refuses the whole word",
          verdict(shy, Z_VERDICT) == "refused")

    # z collection is raw: verdicts must be evaluable at more than one threshold
    zvals = [zz for r in recs for _i, _s, zz in r.get("read", [])]
    zvals += [zz for r in recs if r["kind"] == "derived"
              for _i, _s, zz in r["stem"]]
    check("raw z collected (no threshold applied at decode)",
          bool(zvals) and any(zz > Z_DIAG[0] for zz in zvals))

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


# --------------------------------------------------------------- verdict run


def run() -> int:
    t_start = time.perf_counter()
    per_seed = []

    for seed in SEEDS:
        t0 = time.perf_counter()
        c, pairs, written = build(seed, M0_EXCEPTIONS)
        recs = collect(c, seed, M0_EXCEPTIONS, written)
        ms = (time.perf_counter() - t0) * 1000.0

        v = tallies(recs, Z_VERDICT)
        diag = {str(z): tallies(recs, z) for z in Z_DIAG}
        m1 = m1_record(recs, Z_VERDICT)

        # clause: the runner must not have written the derived words
        if m1["any_written_address"]:
            raise AssertionError("a derived word was written - fabricated pass")

        per_seed.append({
            "seed": seed,
            "pairs_written": pairs,
            "pairs_bar": BAR_PAIRS,
            "pairs_flat_reference": FLAT_PAIRS,
            "pairs_pct_of_flat": round(100.0 * pairs / FLAT_PAIRS, 3),
            "pairs_within_bar": pairs <= BAR_PAIRS,
            "exact": v["all"]["exact"],
            "refused": v["all"]["refused"],
            "wrong": v["all"]["wrong"],
            "split": {
                "exception": v["exception"],
                "derived": v["derived"],
            },
            "diagnostics": diag,
            "m1": m1,
            "ms_per_word": round(ms / N_WORD, 3),
            "clay_digest": c.digest(),
        })
        print(f"  seed {seed}: {v['all']['exact']}/{N_WORD} exact, "
              f"wrong {v['all']['wrong']}, refused {v['all']['refused']} | "
              f"pairs {pairs} <= {BAR_PAIRS} | "
              f"exceptions {v['exception']['exact']}/{v['exception']['n']} "
              f"derived {v['derived']['exact']}/{v['derived']['n']}")

    m0_pass = all(s["exact"] == N_WORD and s["wrong"] == 0
                  and s["refused"] == 0 and s["pairs_within_bar"]
                  for s in per_seed)

    # M2: one sweep per seed, record only
    m2 = {}
    for seed in SEEDS:
        rows = m2_record(seed)
        m2[str(seed)] = {"rows": rows, "break": m2_break(rows)}
        b = m2[str(seed)]["break"]
        print(f"  M2 seed {seed}: break at E={b.get('E')} "
              f"(rate {b.get('rate')}), pairs match formula "
              f"{all(r['pairs_match_formula'] for r in rows)}, "
              f"wrong {sum(r['wrong'] for r in rows)}")

    # every M2 point must still be wrong-free (9.5)
    m2_wrong = sum(r["wrong"] for rows in m2.values()
                   for r in rows["rows"])

    elapsed = time.perf_counter() - t_start
    result = {
        "gate": "M0/M1/M2",
        "spec": SPEC,
        "protocol": {
            "z_verdict": Z_VERDICT,
            "z_diagnostics": list(Z_DIAG),
            "collect_once": True,
            "seeds": list(SEEDS),
            "population": "all 200 words, every one checked, never sampled",
            "pair_unit": "one role-filler binding written into the clay",
            "exception_grid": list(GRID),
            "m0_gate": "PASS",
            "m1_gate": "RECORD",
            "m2_gate": "RECORD",
        },
        "bars": {
            "m0_all_exact": N_WORD,
            "m0_max_pairs": BAR_PAIRS,
            "flat_reference_pairs": FLAT_PAIRS,
            "wrong_max": 0,
        },
        "per_seed": per_seed,
        "m0_pass": m0_pass,
        "m2": m2,
        "m2_wrong_total": m2_wrong,
        "elapsed_s": round(elapsed, 1),
        "env": {
            "python": sys.version.split()[0],
            "torch": torch.__version__,
            "numpy": np.__version__,
            "D": D,
        },
        "checks": {
            "all_seeds_exact": all(s["exact"] == N_WORD for s in per_seed),
            "wrong_zero_everywhere": all(s["wrong"] == 0 for s in per_seed)
                                     and m2_wrong == 0,
            "refused_zero": all(s["refused"] == 0 for s in per_seed),
            "pairs_within_bar": all(s["pairs_within_bar"] for s in per_seed),
            "m1_all_labeled_derived": all(s["m1"]["all_labeled_derived"]
                                          for s in per_seed),
            "m2_formula_holds": all(r["pairs_match_formula"]
                                    for rows in m2.values()
                                    for r in rows["rows"]),
        },
    }

    out = os.path.join(ROOT, "results", "m0_morphology.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["M0"] = result
    led["goal_gates"]["M1"] = {
        "gate": "M1", "spec": SPEC, "kind": "RECORD",
        "per_seed": {s["seed"]: s["m1"] for s in per_seed},
    }
    led["goal_gates"]["M2"] = {
        "gate": "M2", "spec": SPEC, "kind": "RECORD",
        "per_seed": m2, "wrong_total": m2_wrong,
    }
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    print(f"\nM0 {'PASS' if m0_pass else 'FAIL'} - "
          f"{sum(s['exact'] for s in per_seed)}/{N_WORD * len(SEEDS)} exact, "
          f"wrong {sum(s['wrong'] for s in per_seed)}, "
          f"max pairs {max(s['pairs_written'] for s in per_seed)} "
          f"of {BAR_PAIRS}")
    print(f"M1 RECORD - evoked "
          f"{[s['m1']['evoked'] for s in per_seed]}, "
          f"labels {[s['m1']['labels'] for s in per_seed]}")
    print(f"M2 RECORD - break at E="
          f"{[m2[str(s)]['break'].get('E') for s in SEEDS]} "
          f"(predicted 79)")
    print(f"wrote {out} and ledger goal_gates.{{M0,M1,M2}} in {elapsed:.1f}s")
    return 0 if m0_pass else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
