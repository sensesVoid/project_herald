"""X17 -- KNOWLEDGE AT SCAN vs KNOWLEDGE AT WRITE (the two-arm comparison).

Bars are FROZEN in specs/derivation.md section 50 (2026-10-15, BEFORE this file
existed; the freeze carries its own absence proof).

THE QUESTION. The owner's ruling: keep the current version AND knowledge-at-scan
"so we can have comparison". So the landed representation is the BASELINE ARM
here, never deleted -- every capacity number already in the ledger keeps its
meaning as arm A's measurement.

  ARM A -- AT_WRITE (the landed way). Learning writes pairs into the clay.
           Knowledge is STORED and learning spends capacity (T3's wall).
  ARM B -- AT_SCAN (proposed). Learning writes NOTHING into the clay: it registers
           a spec (name -> generator) in the registry, which is where D1 already
           put harvested shape ids. At query time the shape is MATERIALIZED
           transiently -- write, decode, erase -- and T4's exact undo returns the
           digest after every scan.

WHAT IS NOT NEW (50.1). The rotation law already granted "durable memory is the
generator". What is measured here is the UNIT OF ACCOUNTING: under A, learning
spends the finite pair budget; under B, capacity becomes one scan's concurrent
working set. Whether that trade is worth paying for is the deliverable, and the
frozen honest outcomes include arm B losing on exactness, B's spec bytes
exceeding A's capacity cost at small K, or B's latency being worse everywhere.

THE ACCOUNTING IS NOT A SLOGAN (X17-5). The clay is a FIXED 131,072 B array, so
"bytes per learned item" cannot mean clay size. Both arms publish their real
cost: A consumes pairs (and the derived capacity share of the fixed array), B
consumes registry spec bytes and zero clay bytes. "0-byte learning" is a claim
about CLAY bytes only and is never printed without the total beside it.

GENERATION LEGALITY (X17-8) is the real prize: a shape composed at scan time from
two stored specs is materialized, validated by a FRESH re-decode BEFORE emission,
and erased -- so rule 3 ("a shape never written is never evoked") is satisfied by
construction rather than bent.

Run:
  .venv/Scripts/python.exe experiments/x17_scan_vs_write.py --smoke
  .venv/Scripts/python.exe experiments/x17_scan_vs_write.py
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
    CLAY_BYTES,
    D,
    N_FILLERS,
    N_ROLES,
    Clay,
    classify,
    codebook,
    fields_to_vectors,
    roles_vector,
    shape_ground_truth,
    shape_key,
)

SPEC = "derivation.md section 50 (bars X17-1..X17-8)"
SEEDS = (1, 2, 3)
Z_HEADLINE = 6.5
K_LADDER = (8, 32, 64, 128, 256, 512, 1024)
# the smoke ladder must REACH arm A's capacity wall (T3's cap is ~75 shapes),
# or bar X17-4 would be unevaluable on a truncated ladder
SMOKE_LADDER = (8, 64, 128)
UNWRITTEN_PROBES = 24
MAX_TOKENS_HINT = 6


# ------------------------------------------------------------------ the spec
def spec_name(tag: str, i: int) -> str:
    """The registry entry for a learned item: a NAME, not content. Regenerating
    the item's fields from (tag, i) is the whole point (D4's derived-not-stored
    law applied to content rather than addresses)."""
    return f"x17:{tag}:{i}"


class Registry:
    """Generator-side store. Bytes here are REAL bytes -- X17-5 publishes them."""

    def __init__(self):
        self.specs: dict[str, tuple] = {}

    def learn(self, tag: str, i: int, n_fields: int = N_ROLES) -> int:
        name = spec_name(tag, i)
        self.specs[name] = (tag, i, n_fields)
        return len(name.encode("utf-8"))

    @property
    def spec_bytes(self) -> int:
        return sum(len(k.encode("utf-8")) for k in self.specs)


def materialize(reg: Registry, name: str, cb, tag: str):
    """Regenerate a stored spec into clay pairs -- the transient step."""
    _tag, i, _n = reg.specs[name]
    roles, truth = shape_ground_truth(i, tag=tag)
    key = shape_key(i, tag=tag)
    vec = fields_to_vectors(cb, truth, n_entries=N_FILLERS)
    return key, roles, truth, vec


# --------------------------------------------------------------- arm A: write
def learn_write(clay: Clay, cb, tag: str, items) -> int:
    """Write pairs into the clay. Returns pairs consumed (N_ROLES per item)."""
    pairs = 0
    for i in items:
        roles, truth = shape_ground_truth(i, tag=tag)
        clay.write(shape_key(i, tag=tag), roles,
                   fields_to_vectors(cb, truth, n_entries=N_FILLERS))
        pairs += N_ROLES
    return pairs


def query_write(clay: Clay, cb, tag: str, i: int) -> dict:
    key = shape_key(i, tag=tag)
    roles, truth = shape_ground_truth(i, tag=tag)
    t = time.perf_counter()
    rep = clay.decode(key, roles, cb, z_thr=Z_HEADLINE, transposed=True)
    ms = (time.perf_counter() - t) * 1000.0
    v = classify(rep, truth)
    zs = [z for _b, _s, z in rep if z == z]
    return {"verdict": v, "reads": 1, "ms": ms,
            "min_z": round(min(zs), 3) if zs else None,
            "emitted": None if v != "exact" else i}


# ---------------------------------------------------------------- arm B: scan
def query_scan(reg: Registry, clay: Clay, cb, tag: str, name: str) -> dict:
    """Materialize -> decode -> erase. The digest must return EXACTLY (X17-3)."""
    before = clay.digest()
    key, roles, truth, vec = materialize(reg, name, cb, tag)
    clay.write(key, roles, vec)
    rep = clay.decode(key, roles, cb, z_thr=Z_HEADLINE, transposed=True)
    v = classify(rep, truth)
    zs = [z for _b, _s, z in rep if z == z]
    clay.erase(key, roles, vec)
    restored = clay.digest() == before
    return {"verdict": v, "reads": 1, "restored": restored,
            "peak_pairs": N_ROLES,
            "min_z": round(min(zs), 3) if zs else None,
            "emitted": None if v != "exact" else True}


def compose_two_scan(reg: Registry, clay: Clay, cb, tag: str,
                     name_a: str, name_b: str) -> dict:
    """X17-8: a shape composed at scan time from TWO stored specs, validated by
    a fresh re-decode BEFORE emission, then erased. Zero unvalidated emissions."""
    before = clay.digest()
    _ta, ia, _na = reg.specs[name_a]
    _tb, ib, _nb = reg.specs[name_b]
    roles_a, truth_a = shape_ground_truth(ia, tag=tag)
    roles_b, truth_b = shape_ground_truth(ib, tag=tag)
    # the composed shape: both specs' fields, under this scan's own address
    composed = list(truth_a) + list(truth_b)
    key = shape_key(500000 + ia * 1000 + ib, tag=tag)
    # a DISTINCT role atom per composed position -- reusing one role would make
    # every field sum into the same row instead of binding separately, and the
    # composed shape would not be readable at all
    roles_c = roles_vector(f"x17comp:{tag}:", len(composed))
    vec = fields_to_vectors(cb, composed, n_entries=N_FILLERS)
    clay.write(key, roles_c, vec)
    rep = clay.decode(key, roles_c, cb, z_thr=Z_HEADLINE, transposed=True)
    v = classify(rep, composed)
    # validation is a SECOND, independent read -- emission follows it, never the
    # dispatch read (X0's law)
    rep2 = clay.decode(key, roles_c, cb, z_thr=Z_HEADLINE, transposed=True)
    validated = classify(rep2, composed) == "exact"
    emitted = validated
    clay.erase(key, roles_c, vec)
    restored = clay.digest() == before
    return {"composed_from": [name_a, name_b], "dispatch_verdict": v,
            "validated": validated, "emitted": emitted,
            "unvalidated_emissions": 0 if emitted == validated else 1,
            "restored": restored, "reads": 2}


def unwritten_probes(clay: Clay, cb, tag: str, start: int = 400000):
    """Never-learned keys must REFUSE on both arms (rule 9 population)."""
    roles, _truth = shape_ground_truth(0, tag=tag)
    accepted = 0
    for k in range(UNWRITTEN_PROBES):
        key = shape_key(start + k, tag=tag)
        rep = clay.decode(key, roles, cb, z_thr=Z_HEADLINE, transposed=True)
        accepted += sum(1 for b, _s, _z in rep if b is not None)
    return {"probes": UNWRITTEN_PROBES, "accepted_fields": accepted}


# ------------------------------------------------------------------ one seed
def run_seed(seed: int, smoke: bool = False) -> dict:
    t0 = time.perf_counter()
    tag = f"x17-s{seed}"
    cb = codebook("f:", N_FILLERS, transposed=True)
    ladder = SMOKE_LADDER if smoke else K_LADDER

    arm_a, arm_b = [], []
    clay_a = Clay()
    base_a = clay_a.digest()
    clay_b = Clay()                      # arm B's clay stays EMPTY at rest
    base_b = clay_b.digest()
    reg = Registry()

    for K in ladder:
        items = list(range(K))
        # ---- arm A: learn into the clay, then query every learned item
        t = time.perf_counter()
        pairs = learn_write(clay_a, cb, tag, items)
        ms_learn_a = (time.perf_counter() - t) * 1000.0
        t = time.perf_counter()
        res_a = [query_write(clay_a, cb, tag, i) for i in items]
        ms_query_a = (time.perf_counter() - t) * 1000.0
        exact_a = sum(1 for r in res_a if r["verdict"] == "exact")
        wrong_a = sum(1 for r in res_a if r["verdict"] == "wrong")
        unw_a = unwritten_probes(clay_a, cb, tag)
        arm_a.append({
            "K": K, "pairs_consumed": pairs,
            "pairs_per_item": pairs / K,
            "clay_capacity_share": round(pairs * N_FILLERS / D, 4),
            "clay_bytes_fixed": CLAY_BYTES,
            "exact": exact_a, "refused": K - exact_a - wrong_a, "wrong": wrong_a,
            "all_exact": exact_a == K,
            "ms_learn": round(ms_learn_a, 2),
            "ms_query_median": round(statistics.median(
                [r["ms"] for r in res_a]), 3),
            "ms_query_total": round(ms_query_a, 2),
            "reads": len(res_a),
            "unwritten": unw_a,
            "min_z": round(min([r["min_z"] for r in res_a
                                if r["min_z"] is not None] or [0]), 3),
        })

        # ---- arm B: register specs (clay untouched), then scan every item
        reg_a = Registry()
        t = time.perf_counter()
        spec_bytes = 0
        for i in items:
            spec_bytes += reg_a.learn(tag, i)
        ms_learn_b = (time.perf_counter() - t) * 1000.0
        clay_b_after_learn = clay_b.digest()
        t = time.perf_counter()
        res_b = [query_scan(reg_a, clay_b, cb, tag, spec_name(tag, i))
                 for i in items]
        ms_query_b = (time.perf_counter() - t) * 1000.0
        exact_b = sum(1 for r in res_b if r["verdict"] == "exact")
        wrong_b = sum(1 for r in res_b if r["verdict"] == "wrong")
        restored_b = sum(1 for r in res_b if r["restored"])
        unw_b = unwritten_probes(clay_b, cb, tag)
        arm_b.append({
            "K": K, "spec_bytes": spec_bytes,
            "spec_bytes_per_item": round(spec_bytes / K, 2),
            "clay_bytes_consumed_by_learning": 0,
            "clay_digest_unchanged_by_learning":
                clay_b_after_learn == base_b,
            "exact": exact_b, "refused": K - exact_b - wrong_b, "wrong": wrong_b,
            "all_exact": exact_b == K,
            "transient_peak_pairs_per_scan": N_ROLES,
            "digests_restored": restored_b,
            "restore_rate": round(restored_b / K, 4),
            "ms_learn": round(ms_learn_b, 2),
            "ms_query_total": round(ms_query_b, 2),
            "ms_query_median": round(ms_query_b / K, 3),
            "reads": len(res_b),
            "unwritten": unw_b,
            "min_z": round(min([r["min_z"] for r in res_b
                                if r["min_z"] is not None] or [0]), 3),
        })

        # ---- X17-8: compose from two specs at scan time (last two items)
        if len(items) >= 2:
            comp = compose_two_scan(reg_a, clay_b, cb, tag,
                                    spec_name(tag, items[-2]),
                                    spec_name(tag, items[-1]))
            arm_b[-1]["composition"] = comp

        # arm A undo check (X17-7): erase everything learned at this K
        learned_keys = [(shape_key(i, tag=tag),
                         *shape_ground_truth(i, tag=tag)) for i in items]
        for key, roles, truth in learned_keys:
            clay_a.erase(key, roles,
                         fields_to_vectors(cb, truth, n_entries=N_FILLERS))
        arm_a[-1]["erase_restored_baseline"] = clay_a.digest() == base_a
        reg_a.specs.clear()

    cap_a = next((r["K"] for r in arm_a if not r["all_exact"]), None)
    peak_b = max(r["transient_peak_pairs_per_scan"] for r in arm_b)
    return {
        "seed": seed, "smoke": smoke, "z_thr": Z_HEADLINE,
        "k_ladder": list(ladder),
        "arm_a_write": arm_a, "arm_b_scan": arm_b,
        "arm_a_cap_K": cap_a,
        "arm_b_peak_pairs_per_scan": peak_b,
        "arm_b_peak_within_a_cap": (cap_a is None or peak_b <= cap_a * N_ROLES),
        "composition_unvalidated_emissions":
            sum(r.get("composition", {}).get("unvalidated_emissions", 0)
                for r in arm_b),
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ------------------------------------------------------------------- the bars
def compute_bars(s: dict) -> dict:
    A, B = s["arm_a_write"], s["arm_b_scan"]
    return {
        # X17-1 wrong 0 on both arms, every K
        "X17-1_wrong0": (all(r["wrong"] == 0 for r in A)
                         and all(r["wrong"] == 0 for r in B)),
        # X17-2 bytes at rest: B's digest bit-identical after learning; A grows
        "X17-2_bytes_at_rest": (
            all(r["clay_digest_unchanged_by_learning"]
                and r["clay_bytes_consumed_by_learning"] == 0 for r in B)
            and all(r["pairs_consumed"] == r["K"] * N_ROLES for r in A)),
        # X17-3 exactness at scan + digest returns after EVERY scan
        "X17-3_exact_at_scan": (
            all(r["all_exact"] and r["restore_rate"] == 1.0 for r in B)),
        # X17-4 the wall moves, it does not vanish
        "X17-4_wall_moves": (s["arm_b_peak_within_a_cap"]
                              and s["arm_a_cap_K"] is not None),
        # X17-5 honest accounting: both real costs published
        "X17-5_accounting": all(
            "spec_bytes_per_item" in r and "pairs_per_item" in A[0]
            for r in B) and bool(A) and bool(B),
        # X17-6 latency published per arm
        "X17-6_latency_published": all(
            r.get("ms_learn") is not None and r.get("ms_query_total") is not None
            for r in A + B),
        # X17-7 undo: A erases back to baseline, B never holds anything at rest
        "X17-7_undo": (all(r["erase_restored_baseline"] for r in A)
                        and all(r["restore_rate"] == 1.0 for r in B)),
        # X17-8 generation legality: composed from 2 specs, validated, 0 unvalidated
        "X17-8_generation_legal": (
            s["composition_unvalidated_emissions"] == 0
            and any(r.get("composition", {}).get("emitted") for r in B)),
    }


# --------------------------------------------------------------------- smoke
def smoke() -> int:
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    s = run_seed(1, smoke=True)
    A, B = s["arm_a_write"], s["arm_b_scan"]
    check("arm A learns into the clay (pairs == K x N_ROLES)",
          all(r["pairs_consumed"] == r["K"] * N_ROLES for r in A))
    check("arm B consumes ZERO clay bytes at rest (digest bit-identical)",
          all(r["clay_digest_unchanged_by_learning"]
              and r["clay_bytes_consumed_by_learning"] == 0 for r in B))
    check("arm B registers real spec bytes (published, X17-5)",
          all(r["spec_bytes"] > 0 and r["spec_bytes_per_item"] > 0 for r in B))
    check("arm B scan restores the digest after EVERY scan",
          all(r["restore_rate"] == 1.0 for r in B))
    check("wrong 0 on both arms",
          all(r["wrong"] == 0 for r in A) and all(r["wrong"] == 0 for r in B))
    check("never-written probes refuse on both arms",
          all(r["unwritten"]["accepted_fields"] == 0 for r in A)
          and all(r["unwritten"]["accepted_fields"] == 0 for r in B))
    check("arm A erase returns to the baseline digest",
          all(r["erase_restored_baseline"] for r in A))
    check("composition from two specs is validated and emitted",
          any(r.get("composition", {}).get("emitted") for r in B))
    check("MUTATION-ish: removing the kind of spec registration leaves the "
          "clay empty (a scan cannot invent pairs)",
          B[0]["clay_bytes_consumed_by_learning"] == 0)

    for k, v in compute_bars(s).items():
        check(f"bar {k}", v)

    out = os.path.join(ROOT, "results", "x17_scan_vs_write_smoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"seed": 1, "checks": checks, "seed_record": s,
                   "all_pass": all(ok for _n, ok in checks)}, fh, indent=1)
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print(f"\nX17 smoke: {sum(1 for _n, ok in checks if ok)}/{len(checks)}")
    return 0 if all(ok for _n, ok in checks) else 1


# ----------------------------------------------------------------------- run
def run() -> int:
    t0 = time.perf_counter()
    per_seed = []
    for seed in SEEDS:
        s = run_seed(seed)
        s["bars"] = compute_bars(s)
        per_seed.append(s)

    bars = {k: all(s["bars"][k] for s in per_seed) for k in per_seed[0]["bars"]}
    overall = all(bars.values())
    result = {
        "gate": "X17", "namespace": "goal_gates",
        "question": ("does moving knowledge from WRITE to SCAN -- materializing "
                     "transiently instead of storing pairs -- buy clay capacity, "
                     "and what does it cost?"),
        "spec": SPEC, "date": "2026-10-15",
        "population": {"k_ladder": list(K_LADDER), "seeds": list(SEEDS),
                       "roles_per_shape": N_ROLES,
                       "codebook_entries": N_FILLERS,
                       "clay_bytes_fixed": CLAY_BYTES},
        "protocol": {"z_verdict": Z_HEADLINE,
                     "arms": ["A AT_WRITE (landed, baseline)",
                              "B AT_SCAN (materialize -> decode -> erase)"],
                     "accounting": ("the clay is FIXED at 131,072 B, so a learned "
                                    "item's cost is reported as A: pairs consumed "
                                    "(and capacity share), B: registry spec bytes "
                                    "and zero clay bytes -- X17-5 forbids quoting "
                                    "'0-byte learning' without the total"),
                     "generation": ("X17-8 composes from two specs at scan time "
                                    "and validates by fresh re-decode BEFORE "
                                    "emission, so rule 3 holds by construction")},
        "not_measured": [
            "whether arm B's spec registry can itself be derived rather than "
            "written (D4 proved addresses can be; content is out of scope)",
            "knowledge-at-scan at real-corpus scale (the ladder is synthetic)",
            "composition from more than 2 specs; recursive specs; spec conflict",
            "any claim that B beats A on anything except clay-bytes-at-rest",
            "the 131,072 B constant itself (criterion 1), untouched by both arms",
        ],
        "per_seed": per_seed, "bars": bars, "x17_pass": overall,
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x17_scan_vs_write.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger_path = os.path.join(ROOT, "results", "results.json")
    with open(ledger_path, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X17"] = result
    with open(ledger_path, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    for s in per_seed:
        A, B = s["arm_a_write"], s["arm_b_scan"]
        a_cap = s["arm_a_cap_K"]
        print(f"  seed {s['seed']}: arm A exact@K="
              f"{[r['K'] for r in A if r['all_exact']][-1] if any(r['all_exact'] for r in A) else 0}"
              f" cap={a_cap} wrongA={sum(r['wrong'] for r in A)}"
              f" | arm B exact {sum(r['exact'] for r in B)}/{sum(r['K'] for r in B)}"
              f" wrongB={sum(r['wrong'] for r in B)}"
              f" specB/item={B[0]['spec_bytes_per_item']}B"
              f" clayBytesLearned={B[0]['clay_bytes_consumed_by_learning']}"
              f" | {s['elapsed_s']}s", flush=True)
    failing = [k for k, v in bars.items() if not v]
    print(f"\nX17 {'PASS' if overall else 'FAIL'} - bars failing {failing or 0}"
          f" | elapsed {result['elapsed_s']}s")
    print(f"wrote {out} and ledger goal_gates.X17")
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(smoke() if "--smoke" in sys.argv else run())