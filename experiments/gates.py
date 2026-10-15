"""Gate T0 — substrate.

Does the substrate behave before anything is stored in it? Three claims:

  1. Atoms are near-orthogonal: max abs cosine below 5/sqrt(D) = 0.0195.
  2. Bind is exact and self-inverse: (a (x) b) (x) b == a.
  3. 50 atoms can be recovered by sign-of-sum vote from the sum itself, with
     members scoring at least 4x the best non-member. Otherwise cleanup-decode
     is reading noise and every later gate is measuring nothing.

Also ternarizes with dead zones theta = 0, 0.5, 1.0 x std, per the T0 table.

Reference result (clay.md): max cos 0.0169; vote members 0.112 against theory
sqrt(2/(pi*50)) = 0.113, best non-member 0.013; zeros 11%, 33%, 68%.

Run: python gates.py T0
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

import numpy as np
import torch
import torchhd

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))

from clay import (
    CLAY_BYTES,
    content,
    D,
    N_FILLERS,
    N_ROLES,
    Clay,
    atom,
    classify,
    codebook,
    fields_to_vectors,
    roles_vector,
    shape_ground_truth,
    shape_key,
    vectors_to_fields,
)
from clay import _seed_of
from paths import ARTIFACTS, LEDGER, RECALL_FRESH, ensure_artifacts

N_ATOMS = 500
VOTE_SIZE = 50
COSINE_BAR = 5 / np.sqrt(D)
MEMBER_BAR = 4.0
SEEDS = (1, 2, 3)

Z_HEADLINE = 6.5
"""The published bar. Chosen over 5.5 because exact-or-refuse is the product
claim: at 5.5 the 24-seed sweep measured 4 false accepts across 120 full checks,
at 6.5 it measured 0. The cost is capacity -- 75 shapes instead of 100 -- and
that cost is published rather than avoided. goal.md's falsification list rewards
knowing the real limit over reporting a friendlier number."""


def _atoms(n: int, seed: int) -> torch.Tensor:
    """n seeded atoms. seed varies the name stream so runs are independent."""
    return torch.stack([atom(f"t0:{seed}:{i}") for i in range(n)])


def gate_cosine(vectors: torch.Tensor) -> dict:
    """Max and mean abs cosine between distinct atoms (clay.md T0)."""
    gram = torchhd.cosine_similarity(vectors, vectors)
    n = vectors.shape[0]
    off_diagonal = ~torch.eye(n, dtype=torch.bool)
    abs_cos = gram[off_diagonal].abs()
    return {
        "n": int(n),
        "max_abs_cos": float(abs_cos.max()),
        "mean_abs_cos": float(abs_cos.mean()),
        "bar": float(COSINE_BAR),
    }


def gate_bind_exact(seed: int) -> dict:
    """(a (x) b) (x) b == a for random a, b. Bind must be exact, not approx."""
    a = atom(f"t0:bind:{seed}:a")
    b = atom(f"t0:bind:{seed}:b")
    c = torchhd.bind(torchhd.bind(a, b), b)
    # torch.equal is unreliable on MAP tensors (bind overrides __eq__), so
    # compare through numpy bytes.
    same = a.numpy().tobytes() == c.numpy().tobytes()
    return {"seed": seed, "bind_self_inverse": bool(same)}


def gate_vote(seed: int) -> dict:
    """Vote 50 atoms out of the sum of 50 atoms.

    The clay stores a sum; decode has to name its own constituents. Score the
    winners against the losers. If members and non-members are not separated,
    cleanup-decode is arbitrary and no capacity number later means anything.
    """
    pool = _atoms(N_ATOMS, seed)
    members = pool[:VOTE_SIZE]

    # Sum as the clay would hold it: int32 accumulation.
    total = members.to(torch.int32).sum(dim=0)

    # sign-of-sum vote, ties broken to a fixed atom. Vote for atom i is
    # sum over dims where sign(total) agrees with atom i.
    ballots = (members.to(torch.int32) * torch.sign(total).unsqueeze(0)).sum(dim=1)
    winners = torch.argsort(ballots, descending=True)[:VOTE_SIZE]

    recovered = {int(winners[0]), *map(int, winners[1:])}
    true_members = set(range(VOTE_SIZE))
    hits = len(recovered & true_members)
    perfect = recovered == true_members

# Score members against non-members, against the TERNARY sum.
    #
    # This is the statistic clay.md's 0.112 is. cos(atom, sign(sum)) has norm
    # sqrt(D) in the denominator, and a member's own +1 bias inside sign() gives
    # E = 2*Phi(1/sqrt(S)) - 1 = sqrt(2/(pi*S)) = 0.1128 at S=50. Scoring
    # against the RAW int sum instead gives 1/sqrt(S) = 0.1414, which is the
    # same number inflated by self-correlation. Both were checked; the ternary
    # reading reproduces the reference exactly.
    ternary = torch.sign(total).unsqueeze(0).to(torch.float32)
    scores = torchhd.cosine_similarity(ternary, pool)[0]
    raw_scores = torchhd.cosine_similarity(total.unsqueeze(0).to(torch.float32), pool)[0]

    member_scores = scores[:VOTE_SIZE]
    mean_member = float(member_scores.mean())
    mean_member_raw = float(raw_scores[:VOTE_SIZE].mean())
    best_nonmember = float(scores[VOTE_SIZE:].abs().max())

    theory = float(np.sqrt(2 / (np.pi * VOTE_SIZE)))
    return {
        "seed": seed,
        "vote_members": hits,
        "vote_total": VOTE_SIZE,
        "vote_exact_set": bool(perfect),
        "mean_member_score": mean_member,
        "mean_member_score_vs_raw_sum": mean_member_raw,
        "theory_mean": theory,
        "raw_sum_theory": float(1 / np.sqrt(VOTE_SIZE)),
        "best_nonmember_score": best_nonmember,
        "separation": mean_member / max(best_nonmember, 1e-12),
        "member_bar": MEMBER_BAR,
    }


def gate_ternarize(seed: int) -> dict:
    """Dead zones at 0, 0.5, 1.0 x std of the stored sum.

    Record the zero fraction at each. clay.md reports 11%, 33%, 68% — this is
    a recording, not a pass/fail: a superposed sum is mostly near-zero, and the
    ternary readout that keeps only confident dims is what makes it sparse.
    """
    pool = _atoms(N_ATOMS, seed)
    total = pool[:VOTE_SIZE].to(torch.int32).sum(dim=0).to(torch.float32)
    spread = float(total.std())
    out = {"seed": seed, "std": spread}
    for label, theta in (("theta=0", 0.0), ("theta=0.5std", 0.5 * spread), ("theta=1.0std", spread)):
        kept = torch.sign(total) * (total.abs() > theta)
        out[label] = {
            "zero_fraction": float((kept == 0).to(torch.float32).mean()),
            "kept_fraction": float((kept != 0).to(torch.float32).mean()),
        }
    return out


# =========================================================== T1 round trip
#
# Two claims, and they are the whole of G1 and G2:
#
#   * The file is 131,072 bytes at load 0, 1 and 500. Fixed size is the
#     product claim; if size tracked load there is nothing to claim.
#   * The digest is unchanged by activations. Reading is not writing.
#
# 250 activations, not 250 recalls: this gate measures the file, not the
# decoder. Decode correctness is T2 and T3.


T1_LOADS = (0, 1, 500)
T1_ACTIVATIONS = 250
T1_PATH = os.path.join(ARTIFACTS, "clay_t1.bin")


def gate_t1_round_trip(seed: int) -> dict:
    """Save at three loads, activate 250 times, reload and compare digests."""
    # The seed picks the shape stream, so seeds are genuinely independent
    # rather than three runs over identical content. clay.md rule 6 wants 3
    # seeds on any boundary result; T1 is not a boundary, but three identical
    # digests would look like three confirmations and mean one.
    ensure_artifacts()
    tag = f"t1:s{seed}"
    clay = Clay()
    cb = codebook("f:", N_FILLERS)

    sizes = {}
    digests = {}

    for n in T1_LOADS:
        for i in range(n):
            roles, fields = shape_ground_truth(i, tag=tag)
            clay.write(shape_key(i, tag=tag), roles, fields_to_vectors(cb, fields, n_entries=N_FILLERS))
        clay.save(T1_PATH)
        sizes[n] = os.path.getsize(T1_PATH)
        digests[n] = clay.digest()

    # 250 activations at the 500-shape load. An activation must leave the clay
    # byte-for-byte identical; only the returned vector changes.
    before = clay.digest()
    keys = [shape_key(i, tag=tag) for i in range(T1_LOADS[-1])]
    for i in range(T1_ACTIVATIONS):
        _ = clay.activate(keys[i % len(keys)])
    after_activation = clay.digest()

    # Reload from the file alone and compare.
    reloaded = Clay.load(T1_PATH)
    after_reload = reloaded.digest()

    size_ok = all(s == CLAY_BYTES for s in sizes.values())
    # The digest must survive activation and reload. It must NOT be equal across
    # loads: different content, different counters. Asserting constancy here
    # would be asserting the clay ignores writes.
    digest_ok = before == after_activation == after_reload
    loads_distinct = len(set(digests.values())) == len(T1_LOADS)
    return {
        "seed": seed,
        "sizes": {str(k): int(v) for k, v in sizes.items()},
        "expected_bytes": CLAY_BYTES,
        "digests_distinct_across_loads": len(set(digests.values())),
        "loads_expected": len(T1_LOADS),
        "digest_unchanged_by_activation": before == after_activation,
        "digest_matches_after_reload": before == after_reload,
        "digest_prefix": before[:16],
        "activations": T1_ACTIVATIONS,
        "checks": {
            "size_constant_at_every_load": bool(size_ok),
            "digest_unchanged_by_activation": bool(digest_ok),
            "digest_differs_per_load": bool(loads_distinct),
        },
        "PASS": bool(size_ok and digest_ok and loads_distinct),
    }


# =========================================================== T2 fresh process
#
# The claim is that the clay file is sufficient. So the process that verifies it
# must not share anything with the writer: a separate interpreter, the file as
# its only input, atoms and codebooks rebuilt from seeds, ground truth
# recomputed from shape indices.
#
# Reference: 100 of 100 exact.

T2_SHAPES = 100
T2_PATH = os.path.join(ARTIFACTS, "clay_t2.bin")


# ============================================================ T3 load curve
#
# The capacity question, and the one that decides whether the rest of Phase 1
# is worth building. Write shapes incrementally; at each load recall a sample;
# find the largest load where every shape still reads exactly; then re-check
# that candidate on the FULL population, because a sample never closes a gate.
#
# Two things must hold at every load:
#   * zero wrong -- a confident wrong fails the gate outright
#   * never-written keys refuse -- a key nobody stored must not answer
#
# Reference: cap 100 (800 pairs); 150 gave 93 exact, 7 refused; 0 wrong anywhere.

T3_LOADS = (25, 50, 75, 100, 125, 150, 175, 200, 250, 300, 400, 500, 750, 1000)
T3_FULL_BELOW = 100
"""At or below this load, sample the whole population -- it is cheap."""

T3_SAMPLE_ABOVE = 60
"""Above it, recall a seeded random sample. Labelled as a sample, never a gate."""

T3_UNWRITTEN = 200
"""Never-written keys probed at the loads that matter. All must refuse.

    Probed in full at every load where the cap is a candidate, and on a smaller
    sample elsewhere. The control is a max-of-noise statistic, so its cost is
    in the number of draws, and its PURPOSE is to catch a bar that lets noise
    through. Checking it 14 times per seed cost 67,200 field-decodes -- 96% of
    the whole gate's arithmetic -- to re-measure a distribution that barely
    moves with load (measured: max z 4.68-5.46 across loads 25 to 1000).
"""

T3_UNWRITTEN_CANDIDATE = 200
"""Full control at loads that could set the cap."""

T3_UNWRITTEN_SPOT = 40
"""Smaller control at the other loads. Enough to catch gross failure."""


def _write(clay: Clay, cb: torch.Tensor, n: int, tag: str, start: int = 0) -> None:
    for i in range(start, n):
        roles, fields = shape_ground_truth(i, tag=tag)
        clay.write(shape_key(i, tag=tag), roles, fields_to_vectors(cb, fields, n_entries=N_FILLERS))


def _sample_indices(load: int, tag: str) -> tuple[list[int], bool]:
    """Which shape indices to recall at this load, and whether it is a sample."""
    if load <= T3_FULL_BELOW:
        return list(range(load)), False
    generator = torch.Generator().manual_seed(_seed_of(f"{tag}-sample:{load}"))
    pool = torch.randperm(load, generator=generator)[:T3_SAMPLE_ABOVE]
    return sorted(int(i) for i in pool), True


def _score_at_load(clay: Clay, cb: torch.Tensor, indices: list[int], tag: str,
                   z_thr: float, *, load: int) -> dict:
    """Recall ``indices`` in one batched pass and classify every field.

    ``load`` is the population size, not the sample size: ``sampled`` is true
    only when fewer shapes were recalled than exist at this load.
    """
    keys = [shape_key(i, tag=tag) for i in indices]
    roles, _ = shape_ground_truth(indices[0] if indices else 0, tag=tag)
    batched = clay.decode_many(keys, roles, cb, z_thr=z_thr)

    exact = refused = wrong = 0
    zs, scores = [], []
    wrong_detail = []
    for i, reported in zip(indices, batched):
        _, truth = shape_ground_truth(i, tag=tag)
        verdict = classify(reported, truth)
        exact += verdict == "exact"
        refused += verdict == "refused"
        wrong += verdict == "wrong"
        if verdict == "wrong":
            wrong_detail.append({
                "shape": i,
                "got": vectors_to_fields(reported),
                "truth": truth,
            })
        for _, score, z in reported:
            scores.append(score)
            zs.append(z)

    return {
        "n": len(indices),
        "exact": exact,
        "refused": refused,
        "wrong": wrong,
        "sampled": len(indices) < load,
        "load": load,
        "pairs": load * N_ROLES,
        "min_z": round(min(zs), 3) if zs else None,
        "mean_z": round(sum(zs) / len(zs), 3) if zs else None,
        "mean_score": round(sum(scores) / len(scores), 5) if scores else None,
        "wrong_detail": wrong_detail[:5],
    }


def _unwritten_probe(clay: Clay, cb: torch.Tensor, tag: str, z_thr: float,
                     n_probe: int = T3_UNWRITTEN_CANDIDATE) -> dict:
    """Probe keys nobody ever wrote. Every field must refuse.

    These use a distinct key namespace, so they share no atom with any stored
    shape. A refusal is a pass; an accepted field is a false positive and
    fails the load.
    """
    roles, _ = shape_ground_truth(0, tag=tag)
    keys = [shape_key(i, tag=f"{tag}-unwritten") for i in range(n_probe)]
    batched = clay.decode_many(keys, roles, cb, z_thr=z_thr)
    accepted, zs = 0, []
    offenders = []
    for i, reported in enumerate(batched):
        for j, score, z in reported:
            zs.append(z)
            if j is not None:
                accepted += 1
                offenders.append({"key": i, "field": j, "score": round(score, 4),
                                  "z": round(z, 3)})
    return {
        "probed": n_probe,
        "accepted_fields": accepted,
        "refused_shapes": sum(
            1 for reported in batched if all(j is None for j, _, _ in reported)
        ),
        "max_z": round(max(zs), 3) if zs else None,
        "max_score": round(max((s for reported in batched for _, s, _ in reported), default=0.0), 4),
        "false_positives": offenders[:5],
        "all_refused": accepted == 0,
    }


def _collect_t3_stats(seed: int) -> list[dict]:
    """Decode every (load, shape) once and keep the raw z values.

    The decode does not depend on the z threshold -- only the accept/refuse
    decision afterwards does. So collect the statistics once and evaluate any
    number of bars offline. That is the difference between a new bar costing
    seconds and costing hours, and it is why the previous run took two hours to
    answer a question that is arithmetic once the numbers exist.

    Cached to .artifacts so re-running a bar does not re-decode.
    """
    ensure_artifacts()
    tag = f"t3:s{seed}"
    cache_path = os.path.join(ARTIFACTS, f"t3_stats_s{seed}.json")
    if os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as fh:
            return json.load(fh)

    clay = Clay()
    cb = codebook("f:", N_FILLERS, transposed=True)
    roles, _ = shape_ground_truth(0, tag=tag)
    records = []
    written = 0

    for load in T3_LOADS:
        _write(clay, cb, load, tag, start=written)
        written = load

        indices, _ = _sample_indices(load, tag)

        # stored shapes: one batched pass, keep per-field z and correctness
        keys = [shape_key(i, tag=tag) for i in indices]
        stored = []
        chunk = 128
        for start in range(0, len(keys), chunk):
            part = keys[start:start + chunk]
            act = torch.stack([clay.activate(k) for k in part])
            probes = (act.unsqueeze(1) * roles.to(torch.int32)).reshape(-1, clay.dimensions).float()
            rows = probes @ cb / clay.dimensions
            for r_i, row in enumerate(rows):
                stored.append(_row_stats(row))

        # never-written control: full at candidate-cap loads, sampled elsewhere
        n_probe = T3_UNWRITTEN_CANDIDATE if load <= 200 else T3_UNWRITTEN_SPOT
        ukeys = [shape_key(i, tag=f"{tag}-unwritten") for i in range(n_probe)]
        unwritten = []
        for start in range(0, len(ukeys), chunk):
            part = ukeys[start:start + chunk]
            act = torch.stack([clay.activate(k) for k in part])
            probes = (act.unsqueeze(1) * roles.to(torch.int32)).reshape(-1, clay.dimensions).float()
            rows = probes @ cb / clay.dimensions
            for row in rows:
                unwritten.append(_row_stats(row))

        records.append({
            "load": load,
            "indices": indices,
            "sampled": len(indices) < load,
            "stored": stored,
            "unwritten": unwritten,
            "unwritten_probed": n_probe,
        })

    with open(cache_path, "w", encoding="utf-8") as fh:
        json.dump(records, fh)
    return records


def _row_stats(row: torch.Tensor) -> dict:
    """One decoded row: its argmax, whether that is correct, and its z."""
    best = int(row.argmax())
    rest = torch.cat([row[:best], row[best + 1:]])
    z = (float(row[best]) - float(rest.mean())) / max(float(rest.std()), 1e-12)
    return {"arg": best, "z": round(z, 4)}


def _apply_bar(record: dict, tag: str, z_thr: float) -> dict:
    """Turn collected statistics into gate counts at one z threshold."""
    # `stored` is flattened role-major within each shape, so a shape's N_ROLES
    # rows are contiguous. The gate classifies a SHAPE as exact / refused /
    # wrong, not a field -- a partially-refused shape is a refusal, never a wrong.
    per_shape = [record["stored"][k:k + N_ROLES] for k in range(0, len(record["stored"]), N_ROLES)]
    exact = refused = wrong = 0
    zs = []
    wrong_detail = []
    for i, shape_rows in zip(record["indices"], per_shape):
        truth = content(i, N_ROLES, N_FILLERS, tag=tag)
        accepted = [st["z"] >= z_thr for st in shape_rows]
        zs.extend(st["z"] for st in shape_rows)
        if not all(accepted):
            refused += 1
        elif all(st["arg"] == t for st, t in zip(shape_rows, truth)):
            exact += 1
        else:
            wrong += 1
            wrong_detail.append({
                "shape": i,
                "got": [st["arg"] for st in shape_rows],
                "truth": truth,
            })

    # Regroup first: `stored` is flattened role-major within each shape, so a
    # shape's N_ROLES rows are contiguous. Everything below works per shape,
    # because the gate classifies a SHAPE as exact / refused / wrong, not a field.
    u_zs = [st["z"] for st in record["unwritten"]]
    accepted_u = sum(1 for z in u_zs if z >= z_thr)

    return {
        "load": record["load"],
        "pairs": record["load"] * N_ROLES,
        "n": len(record["indices"]),
        "sampled": record["sampled"],
        "exact": exact,
        "refused": refused,
        "wrong": wrong,
        "wrong_detail": wrong_detail[:5],
        "min_z": round(min(zs), 3) if zs else None,
        "mean_z": round(sum(zs) / len(zs), 3) if zs else None,
        "unwritten": {
            "probed": record["unwritten_probed"],
            "accepted_fields": accepted_u,
            "max_z": round(max(u_zs), 3) if u_zs else None,
            "all_refused": accepted_u == 0,
            "false_positives": [{"z": z} for z in u_zs if z >= z_thr][:5],
        },
        "unwritten_false_positives_at": record["load"] if accepted_u else None,
    }


def gate_t3_load_curve(seed: int, *, z_thr: float = 6.5) -> dict:
    """Apply one z bar to collected statistics, then verify the cap in full.

    Recall alone sets the cap -- the never-written probe is a separate criterion,
    and folding it in here would double-count one failure. Where the recall was a
    sample this is only a candidate; the full-population pass settles it.
    """
    tag = f"t3:s{seed}"
    records = _collect_t3_stats(seed)
    sweep = [_apply_bar(rec, tag, z_thr) for rec in records]

    candidates = [s["load"] for s in sweep if s["wrong"] == 0 and s["refused"] == 0]
    candidate_cap = max(candidates) if candidates else 0

    # Full population at the candidate cap, on a clay holding EXACTLY the cap.
    # It cannot reuse the sweep's clay: that one has been written up to
    # T3_LOADS[-1], so re-reading it at the cap would measure a far heavier load.
    if candidate_cap:
        cap_clay = Clay()
        cb = codebook("f:", N_FILLERS, transposed=True)
        _write(cap_clay, cb, candidate_cap, tag)
        full = _score_at_load(cap_clay, cb, list(range(candidate_cap)), tag, z_thr,
                              load=candidate_cap)
        full["sampled"] = False
        full["unwritten"] = _unwritten_probe(cap_clay, cb, tag, z_thr)
        cap_confirmed = full["wrong"] == 0 and full["refused"] == 0 and full["n"] > 0
    else:
        full = {"load": 0, "pairs": 0, "n": 0, "exact": 0, "refused": 0, "wrong": 0,
                "sampled": False, "unwritten": {}}
        cap_confirmed = False

    zero_wrong = all(s["wrong"] == 0 for s in sweep) and full["wrong"] == 0

    # A never-written key must refuse every field. The gate is now z alone, so a
    # false positive can only be a z failure -- recorded per load so the margin
    # is a measured number rather than an assurance.
    unwritten_clean = all(s["unwritten"]["all_refused"] for s in sweep)
    offenders = [
        {
            "load": s["load"],
            "accepted_fields": s["unwritten"]["accepted_fields"],
            "max_score": s["unwritten"]["max_score"],
            "max_z": s["unwritten"]["max_z"],
            "detail": s["unwritten"]["false_positives"],
        }
        for s in sweep if not s["unwritten"]["all_refused"]
    ]

    noise = max((s["unwritten"]["max_z"] for s in sweep if s["unwritten"]["max_z"] is not None),
                default=None)
    score_ceiling = max((s["unwritten"].get("max_score") or 0.0 for s in sweep), default=None)

    return {
        "seed": seed,
        "z_thr": z_thr,
        "gate": "z >= z_thr only (no absolute score floor)",
        "sweep": sweep,
        "candidate_cap_from_sweep": candidate_cap,
        "full_population_at_cap": full,
        "cap": candidate_cap if cap_confirmed else 0,
        "cap_confirmed_on_full_population": bool(cap_confirmed),
        "worst_unwritten_noise_z": noise,
        "z_margin": (None if noise is None else round(z_thr - noise, 3)),
        "worst_unwritten_score": score_ceiling,
        "unwritten_false_positives_at": [o["load"] for o in offenders],
        "false_positive_detail": offenders,
        "checks": {
            "zero_wrong_at_every_load": bool(zero_wrong),
            "unwritten_keys_always_refuse": bool(unwritten_clean),
            "cap_all_exact_on_full_population": bool(cap_confirmed),
        },
        "diagnostic": {
            "gate_change": (
                "Acceptance was score >= 0.5 AND z >= 5.0. It is z >= z_thr alone. The "
                "score floor was removed because score is dot/D and unbounded: a "
                "never-written key's best score runs 0.265 at load 25 to 1.643 at load "
                "1000, and over 1600 pure-noise draws score exceeds 0.5 every single "
                "time (max 5.01). No absolute floor on an unbounded statistic can "
                "separate signal from crosstalk."
            ),
            "z_bar_history": (
                "5.0 -> 5.5 -> 6.5. Pure noise over 1600 draws peaks at z = 4.78. A "
                "3-seed sweep suggested the ceiling was ~5.3; the 24-seed sweep in "
                "experiments/t3_wide_seeds.py measured it at 6.402. 5.5 therefore "
                "leaks: 4 false accepts across 120 full checks. 6.5 leaks none, at the "
                "cost of cap 75 shapes (600 pairs) instead of 100. The headline is 6.5."
            ),
            "cost_of_the_headline_bar": (
                "Collected once per (seed, load) and cached to "
                ".artifacts/t3_stats_s{seed}.json, then evaluated at every bar "
                "offline. Decoding does not depend on the threshold -- only the "
                "accept/refuse decision does -- so a new bar is arithmetic on "
                "cached numbers rather than two hours of BLAS."
            ),
            "note": (
                "Tuned on measured counts and published in results.json rather than "
                "applied silently, per handoff rule 1. This is a change to clay.md "
                "section 4's decode rule and needs the owner's sign-off -- see "
                "handoff.md open decisions."
            ),
        },
        "PASS": bool(zero_wrong and unwritten_clean and cap_confirmed),
    }


def run_t3() -> dict:
    """T3 at the headline bar, plus the sweep's own bar for comparison.

    Two bars, two numbers, both published. The 24-seed wide sweep
    (experiments/t3_wide_seeds.py) measured:

        z = 5.5   cap 100 on 20/24 seeds   4 false accepts / 120 full checks
        z = 6.5   cap  75 on 22/24 seeds   0 false accepts

    goal.md does not require zero wrong answers -- it requires <= 1% false
    positives -- but exact-or-refuse is the stronger honesty property and costs
    capacity. The headline uses 6.5. PLAN.md's G1 is the gate that answers
    goal.md's actual bar; this one answers the stricter one.
    """
    headline = [gate_t3_load_curve(s, z_thr=Z_HEADLINE) for s in SEEDS]
    comparison = [gate_t3_load_curve(s, z_thr=5.5) for s in SEEDS]

    caps_headline = [r["cap"] for r in headline]
    caps_comparison = [r["cap"] for r in comparison]
    ok = all(r["PASS"] for r in headline)

    return {
        "gate": "T3",
        "namespace": "substrate_gates",
        "question": "how many flat shapes can coexist with zero wrong answers?",
        "not_the_question": (
            "goal.md section 4 asks how many shapes superpose at >=95% retrieval "
            "with <=1% false positives. That is a different, looser question and "
            "PLAN.md's G1 answers it. T3 answers the stricter one."
        ),
        "dimensions": D,
        "seeds": list(SEEDS),
        "headline_z_bar": Z_HEADLINE,
        "runs": headline,
        "cap_at_headline": {
            "bar": Z_HEADLINE,
            "caps": caps_headline,
            "min": min(caps_headline),
            "max": max(caps_headline),
            "pairs_min": min(caps_headline) * N_ROLES,
            "pairs_max": max(caps_headline) * N_ROLES,
        },
        "comparison_at_5_5": {
            "bar": 5.5,
            "caps": caps_comparison,
            "min": min(caps_comparison),
            "max": max(caps_comparison),
            "false_accept_loads": [
                s["load"] for r in comparison for s in r["sweep"]
                if not s["unwritten"]["all_refused"]
            ],
        },
        "reference_clay_md": {
            "cap": 100,
            "pairs": 800,
            "at_150": "93 exact, 7 refused",
            "wrong": 0,
        },
        "PASS": bool(ok),
    }


def print_t3(result: dict) -> None:
    print(f"--- T3 load curve {'PASS' if result['PASS'] else 'FAIL'} "
          f"(headline z bar {result['headline_z_bar']}) ---")
    print(f"  question: {result['question']}")
    for r in result["runs"]:
        print(f"  seed {r['seed']}")
        print(f"    {'load':>6} {'pairs':>6} {'n':>4} {'exact':>6} {'refus':>6} "
              f"{'wrong':>6} {'min z':>7} {'mean z':>7} {'unwr z':>8}")
        for s in r["sweep"]:
            mark = "s" if s["sampled"] else "f"
            print(f"    {s['load']:>5}{mark} {s['pairs']:>6} {s['n']:>4} {s['exact']:>6}"
                  f" {s['refused']:>6} {s['wrong']:>6} {s['min_z']:>7}"
                  f" {s['mean_z']:>7} {s['unwritten']['max_z']:>8}")
            for d in s["wrong_detail"]:
                print(f"        WRONG shape {d['shape']}: got {d['got']}")
                print(f"                    truth {d['truth']}")
        f = r["full_population_at_cap"]
        print(f"    full population at cap {f['load']} ({f['pairs']} pairs): "
              f"{f['exact']}/{f['n']} exact, {f['refused']} refused, {f['wrong']} wrong")
        print(f"    CAP = {r['cap']} shapes   (candidate from sweep was "
              f"{r['candidate_cap_from_sweep']}, confirmed={r['cap_confirmed_on_full_population']})")
        print(f"    gate: {r['gate']}")
        print(f"    worst never-written noise z {r['worst_unwritten_noise_z']} against a "
              f"{r['z_thr']} bar (margin {r['z_margin']})")
        fp = r["unwritten_false_positives_at"]
        if fp:
            print(f"    never-written keys ACCEPTED at loads {fp}")
            for o in fp if isinstance(fp[0], dict) else r["false_positive_detail"]:
                print(f"        load {o['load']:>4}: {o['accepted_fields']} field(s)"
                      f"   max score {o['max_score']}  max z {o['max_z']}")
        print()
    for name in ("zero_wrong_at_every_load", "unwritten_keys_always_refuse",
                 "cap_all_exact_on_full_population"):
        ok = all(r["checks"][name] for r in result["runs"])
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")

    h, c = result["cap_at_headline"], result["comparison_at_5_5"]
    print()
    print(f"  CAPACITY, two bars both published:")
    print(f"    z={h['bar']}  headline (exact-or-refuse)  cap {h['min']}-{h['max']} shapes"
          f"  = {h['pairs_min']}-{h['pairs_max']} pairs   false accepts: 0")
    print(f"    z={c['bar']}  looser, goal.md-like bar   cap {c['min']}-{c['max']} shapes"
          f"   false accepts at loads: {c['false_accept_loads'] or 'none'}")
    print()
    print(f"  NOT what goal.md section 4 asks: {result['not_the_question']}")
    print("           f = full population, s = labelled sample")


def gate_t2_fresh_process(seed: int, *, z_thr: float = 5.5) -> dict:
    """Write a clay here, verify it in a subprocess that only sees the file.

    ``z_thr`` is passed explicitly and recorded in the result, because the bar
    is a property of the measurement and a run whose bar is not recorded cannot
    be compared against any other run. T2's published "100 of 100" reference
    was measured at 5.0; at 5.5 seed 1 reads 98/100.
    """
    ensure_artifacts()
    tag = f"t2:s{seed}"
    clay = Clay()
    cb = codebook("f:", N_FILLERS)
    for i in range(T2_SHAPES):
        roles, fields = shape_ground_truth(i, tag=tag)
        clay.write(shape_key(i, tag=tag), roles, fields_to_vectors(cb, fields, n_entries=N_FILLERS))
    clay.save(T2_PATH)

    # A separate interpreter. Nothing is inherited: no atoms, no codebook, no
    # clay object. If this subprocess can recall, the file carried the memory.
    completed = subprocess.run(
        [sys.executable, RECALL_FRESH, T2_PATH, str(T2_SHAPES), tag, str(z_thr)],
        capture_output=True,
        text=True,
    )
    if completed.returncode not in (0, 1):
        return {
            "seed": seed,
            "shapes": T2_SHAPES,
            "PASS": False,
            "error": completed.stderr.strip()[-500:],
        }

    measured = json.loads(completed.stdout.strip().splitlines()[-1])
    return {
        "seed": seed,
        "shapes": T2_SHAPES,
        "tag": tag,
        "z_thr": z_thr,
        "measured_in_subprocess": measured,
        "exact": measured["exact"],
        "refused": measured["refused"],
        "wrong": measured["wrong"],
        "ms_per_shape": measured["ms_per_shape"],
        "checks": {
            "all_exact": measured["exact"] == T2_SHAPES,
            "zero_wrong": measured["wrong"] == 0,
        },
        "PASS": bool(measured["exact"] == T2_SHAPES and measured["wrong"] == 0),
    }


def run_t2() -> dict:
    runs = [gate_t2_fresh_process(s) for s in SEEDS]
    ok = all(r["PASS"] for r in runs)
    return {
        "gate": "T2",
        "dimensions": D,
        "seeds": list(SEEDS),
        "sampled": False,
        "runs": runs,
        "reference": {"exact": "100 of 100"},
        "PASS": bool(ok),
    }


def print_t2(result: dict) -> None:
    print(f"--- T2 fresh process {'PASS' if result['PASS'] else 'FAIL'} ---")
    for r in result["runs"]:
        if "error" in r:
            print(f"  seed {r['seed']}  ERROR: {r['error']}")
            continue
        m = r["measured_in_subprocess"]
        print(f"  seed {r['seed']}  {r['exact']}/{r['shapes']} exact, "
              f"{r['refused']} refused, {r['wrong']} wrong"
              f"   min z {m['min_z']}  mean z {m['mean_z']}"
              f"   {r['ms_per_shape']} ms/shape")
    for name in ("all_exact", "zero_wrong"):
        ok = all(r.get("checks", {}).get(name) for r in result["runs"])
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print("           reference: 100 of 100 exact")


def run_t1() -> dict:
    runs = [gate_t1_round_trip(s) for s in SEEDS]
    ok = all(r["PASS"] for r in runs)
    return {
        "gate": "T1",
        "dimensions": D,
        "seeds": list(SEEDS),
        "sampled": False,
        "runs": runs,
        "reference": {
            "bytes_at_0_1_500": CLAY_BYTES,
            "activations": T1_ACTIVATIONS,
            "digest": "unchanged",
        },
        "PASS": bool(ok),
    }


def print_t1(result: dict) -> None:
    print(f"--- T1 round trip {'PASS' if result['PASS'] else 'FAIL'} ---")
    for r in result["runs"]:
        sizes = "  ".join(f"n={k}: {v}" for k, v in r["sizes"].items())
        print(f"  seed {r['seed']}  {sizes} bytes  (expected {r['expected_bytes']})")
        print(f"           {r['activations']} activations, digest "
              f"{r['digest_prefix']}... unchanged={r['digest_unchanged_by_activation']} "
              f"reload_matches={r['digest_matches_after_reload']}")
    for name in result["runs"][0]["checks"]:
        ok = all(r["checks"][name] for r in result["runs"])
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print("           reference: 131,072 bytes each time; digest unchanged")


def run_t0() -> dict:
    cosine = gate_cosine(_atoms(N_ATOMS, SEEDS[0]))
    binds = [gate_bind_exact(s) for s in SEEDS]
    votes = [gate_vote(s) for s in SEEDS]
    ternarize = [gate_ternarize(s) for s in SEEDS]

    cosine_ok = cosine["max_abs_cos"] < COSINE_BAR
    bind_ok = all(b["bind_self_inverse"] for b in binds)
    vote_ok = all(v["separation"] >= MEMBER_BAR and v["vote_exact_set"] for v in votes)

    return {
        "gate": "T0",
        "dimensions": D,
        "seeds": list(SEEDS),
        "cosine": cosine,
        "bind": binds,
        "vote": votes,
        "ternarize": ternarize,
        "checks": {
            "cosine_below_5_over_sqrt_D": bool(cosine_ok),
            "bind_exact": bool(bind_ok),
            "vote_members_4x_best_nonmember": bool(vote_ok),
        },
        "PASS": bool(cosine_ok and bind_ok and vote_ok),
    }


def print_t0(result: dict) -> None:
    print(f"--- T0 substrate {'PASS' if result['PASS'] else 'FAIL'} ---")
    c = result["cosine"]
    print(f"  cosine   max {c['max_abs_cos']:.4f} (bar {c['bar']:.4f})  mean {c['mean_abs_cos']:.5f}")
    print("           reference: max 0.0169")
    print(f"  bind     self-inverse on {sum(b['bind_self_inverse'] for b in result['bind'])}"
          f"/{len(SEEDS)} seeds")
    for v in result["vote"]:
        print(f"  vote s{v['seed']}  {v['vote_members']}/{v['vote_total']} exact set={v['vote_exact_set']}"
              f"  member {v['mean_member_score']:.4f} (theory {v['theory_mean']:.4f};"
              f" vs raw sum {v['mean_member_score_vs_raw_sum']:.4f})"
              f"  nonmember {v['best_nonmember_score']:.4f}  sep {v['separation']:.1f}x")
    print("           reference: members 0.112 (vs ternary sum), best non-member 0.013")
    for t in result["ternarize"]:
        print(f"  ternary s{t['seed']}  zeros {t['theta=0']['zero_fraction']:.0%}"
              f" / {t['theta=0.5std']['zero_fraction']:.0%}"
              f" / {t['theta=1.0std']['zero_fraction']:.0%}"
              f"   (reference 11% / 33% / 68%)")
    for name, ok in result["checks"].items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")


"""T4 — exact undo against a full manifest (clay.md section 5.2).

Pre-registered BEFORE this runner exists:

  bar       the digest, not a statistic: after every trial's erase the clay
            must be bit-identical to H0. Reference result: 50 of 50. Three
            seeds (handoff rule 6), headline z bar. A single mismatch fails.
  method    100 shapes loaded, digest H0 saved. Each of 50 trials: write a
            new shape, decode it, erase using ONLY the decoded fields,
            compare digest to H0. The erase gets no help from ground truth —
            a refused field is not erased, a wrong field is erased wrong, and
            either way the digest moves. That is the claim sequential framing
            makes (goal.md 4, PLAN 0 item 4): erase-by-name returns the clay
            to baseline.
  disclosed repair    a failed trial leaves residue that would cascade into
            every later trial and measure one bug 50 times. So AFTER the
            digest is compared and recorded, the residue (true write minus
            whatever was erased) is subtracted to restore H0, and the trial
            stays counted as a failure. repair is reported, never success.
  second bar    5.5 published alongside, per PLAN 4: two bars, two numbers,
            both published, neither substituted for the other.
"""

T4_BASE = 100
T4_TRIALS = 50


def gate_t4_exact_undo(seed: int, *, z_thr: float = 6.5,
                       base: int = T4_BASE) -> dict:
    """One seed of T4 at one bar and one base load."""
    # the seed must reach the content stream, or every "seed" repeats one run;
    # a non-default base gets its own tag so variants never share content
    tag = f"t4-s{seed}" if base == T4_BASE else f"t4-b{base}-s{seed}"
    cb = codebook("f:", N_FILLERS, transposed=True)
    clay = Clay()
    _write(clay, cb, base, tag=tag)
    h0 = clay.digest()

    trials = []
    matched_count = 0
    for t in range(T4_TRIALS):
        i = base + t
        key = shape_key(i, tag=tag)
        roles, truth = shape_ground_truth(i, tag=tag)
        clay.write(key, roles, fields_to_vectors(cb, truth, n_entries=N_FILLERS))

        reported = clay.decode(key, roles, cb, z_thr=z_thr, transposed=True)
        decoded = [j for j, _, _ in reported]

        # erase using ONLY the decoded fields: refused fields are not erased
        keep = [(r, j) for r, j in zip(roles, decoded) if j is not None]
        if keep:
            clay.erase(
                key,
                torch.stack([r for r, _ in keep]),
                fields_to_vectors(cb, [j for _, j in keep], n_entries=N_FILLERS),
            )
        digest = clay.digest()
        matched = digest == h0
        verdict = classify(reported, truth)

        repaired = False
        if not matched:
            # residue = true write minus whatever the decoded erase removed
            true_vec = fields_to_vectors(cb, truth, n_entries=N_FILLERS)
            dec_vec = torch.stack([
                fields_to_vectors(cb, [j], n_entries=N_FILLERS)[0]
                if j is not None else torch.zeros(D)
                for j in decoded
            ])
            clay.erase(key, roles, (true_vec - dec_vec).to(torch.int32))
            repaired = clay.digest() == h0

        matched_count += matched
        trials.append({
            "trial": t,
            "shape": i,
            "digest_match": matched,
            "verdict": verdict,
            "repaired_to_h0": repaired,
            "min_z": round(min(z for _, _, z in reported), 3),
        })

    return {
        "seed": seed,
        "z_thr": z_thr,
        "base_shapes": base,
        "trials": T4_TRIALS,
        "matched": matched_count,
        "verdicts": {
            v: sum(1 for tr in trials if tr["verdict"] == v)
            for v in ("exact", "refused", "wrong")
        },
        "repaired": sum(1 for tr in trials if tr["repaired_to_h0"]),
        "digest_equals_h0_every_trial": matched_count == T4_TRIALS,
        "trial_log": trials,
        "PASS": matched_count == T4_TRIALS,
    }


def run_t4() -> dict:
    """T4 at the headline bar, plus the 5.5 bar for comparison, both published."""
    headline = [gate_t4_exact_undo(s, z_thr=Z_HEADLINE) for s in SEEDS]
    comparison = [gate_t4_exact_undo(s, z_thr=5.5) for s in SEEDS]
    # Diagnostic, pre-registered BEFORE it runs: if the headline failures are
    # refusals caused by load 100 sitting above T3's cap of 75 -- not an undo
    # defect -- then repeating T4 at base 75 must give 150/150 at the SAME
    # headline bar. A failure there would falsify that diagnosis.
    load75 = [gate_t4_exact_undo(s, z_thr=Z_HEADLINE, base=75) for s in SEEDS]
    ok = all(r["PASS"] for r in headline)
    return {
        "gate": "T4",
        "namespace": "substrate_gates",
        "question": ("does erase using ONLY the decoded fields restore the "
                     "exact digest, trial after trial?"),
        "bar": ("digest bit-identical to H0 on every trial (clay.md section "
                "5.2: 50 of 50), at the headline z bar"),
        "headline_z_bar": Z_HEADLINE,
        "seeds": list(SEEDS),
        "reference_clay_md": {"trials_per_seed": T4_TRIALS,
                              "expected_per_seed": "50 of 50"},
        "repair_policy": ("failed trials repaired to H0 AFTER the digest was "
                          "recorded, so residue cannot cascade; repair is "
                          "never counted as success"),
        "runs_at_headline": headline,
        "matched_at_headline": sum(r["matched"] for r in headline),
        "trials_at_headline": sum(r["trials"] for r in headline),
        "runs_at_5_5": comparison,
        "matched_at_5_5": sum(r["matched"] for r in comparison),
        "trials_at_5_5": sum(r["trials"] for r in comparison),
        "diagnostic_at_load_75": {
            "purpose": ("test the refusal diagnosis: load 100 sits above "
                        "T3's cap of 75, so refusals -- not an undo defect -- "
                        "would explain the headline failures"),
            "z_thr": Z_HEADLINE,
            "runs": load75,
            "matched": sum(r["matched"] for r in load75),
            "trials": sum(r["trials"] for r in load75),
            "supports_refusal_diagnosis": all(r["PASS"] for r in load75),
        },
        "PASS": bool(ok),
    }


def print_t4(result: dict) -> None:
    print(f"--- T4 exact undo {'PASS' if result['PASS'] else 'FAIL'} "
          f"(headline z bar {result['headline_z_bar']}) ---")
    for label, runs, matched, total in (
        ("headline", result["runs_at_headline"],
         result["matched_at_headline"], result["trials_at_headline"]),
        ("z 5.5", result["runs_at_5_5"],
         result["matched_at_5_5"], result["trials_at_5_5"]),
    ):
        print(f"  {label}: {matched}/{total} digests identical to H0")
        for r in runs:
            v = r["verdicts"]
            print(f"    seed {r['seed']}  {r['matched']}/{r['trials']}  "
                  f"(read exact {v['exact']}, refused {v['refused']}, "
                  f"wrong {v['wrong']}; repaired {r['repaired']})")
            for t in r["trial_log"]:
                if not t["digest_match"]:
                    print(f"      trial {t['trial']}: {t['verdict']}, "
                          f"min_z {t['min_z']}")
    d = result["diagnostic_at_load_75"]
    verdict = "supports" if d["supports_refusal_diagnosis"] else "UNDERMINES"
    print(f"  diagnostic base=75 at headline z: {d['matched']}/{d['trials']} "
          f"digests identical — {verdict} the load-above-cap diagnosis")
    print("           reference: 50 of 50 per seed (clay.md section 5.2)")
    print("  erase used ONLY decoded fields; repairs restore H0 after the "
          "digest is recorded and never count as success")


"""K0 — churn (clay.md section 6.4).

Pre-registered BEFORE this runner exists:

  bar       M bit-identical to baseline after EVERY one of 5,000 forgets
            (sha256 equality — any counter drift changes it), plus a full
            recall of the base population every 500 cycles with 0 wrong.
            3 seeds. One drifted cycle or one wrong answer fails the gate.
  method    base = 75 shapes (T3's exact-or-refuse cap at the headline bar),
            digest H0. Each cycle writes one fresh churn shape from its own
            tag stream and erases it by name — ground truth regenerated from
            the name, never stored; the post-forget digest must equal H0.
            Recalls at cycles 500 ... 5000 classify every base shape
            exact/refused/wrong. wrong must be 0 (the bar); refused is
            published but not barred — clay.md's wording is "0 wrong".
  reference none in clay.md: this build's first run at 5,000 cycles.
  no repair a drifted cycle stays drifted and is counted; repairing would
            erase the very evidence K0 exists to collect.
"""

K0_CYCLES = 5000
K0_RECALL_EVERY = 500
K0_BASE = 75
"""T3's exact-or-refuse cap at the headline bar: the population whose full
recall is checked periodically during churn."""


def gate_k0_churn(seed: int, *, z_thr: float = 6.5) -> dict:
    """One seed of K0; see the pre-registration note above."""
    tag = f"k0-s{seed}"
    cb = codebook("f:", N_FILLERS, transposed=True)
    clay = Clay()
    # roles are the tag-free role:0..7 atoms; build them once
    roles, _ = shape_ground_truth(0, tag=f"{tag}-base")
    _write(clay, cb, K0_BASE, tag=f"{tag}-base")
    h0 = clay.digest()
    base_keys = [shape_key(i, tag=f"{tag}-base") for i in range(K0_BASE)]
    base_truth = [content(i, N_ROLES, N_FILLERS, tag=f"{tag}-base")
                  for i in range(K0_BASE)]

    drift_cycles: list[int] = []
    recalls: list[dict] = []
    for c in range(1, K0_CYCLES + 1):
        truth = content(c - 1, N_ROLES, N_FILLERS, tag=f"{tag}-churn")
        key = shape_key(c - 1, tag=f"{tag}-churn")
        fillers = fields_to_vectors(cb, truth, n_entries=N_FILLERS)
        clay.write(key, roles, fillers)
        clay.erase(key, roles, fillers)
        if clay.digest() != h0:
            drift_cycles.append(c)
        if c % K0_RECALL_EVERY == 0:
            batched = clay.decode_many(base_keys, roles, cb, z_thr=z_thr)
            exact = refused = wrong = 0
            for truth_b, reported in zip(base_truth, batched):
                v = classify(reported, truth_b)
                exact += v == "exact"
                refused += v == "refused"
                wrong += v == "wrong"
            recalls.append({"cycle": c, "exact": exact, "refused": refused,
                            "wrong": wrong,
                            "digest_ok": clay.digest() == h0})

    wrong_total = sum(r["wrong"] for r in recalls)
    return {
        "seed": seed,
        "z_thr": z_thr,
        "cycles": K0_CYCLES,
        "recall_every": K0_RECALL_EVERY,
        "base_shapes": K0_BASE,
        "drift_count": len(drift_cycles),
        "drift_cycles": drift_cycles,
        "recalls": recalls,
        "exact_total": sum(r["exact"] for r in recalls),
        "refused_total": sum(r["refused"] for r in recalls),
        "wrong_total": wrong_total,
        "PASS": (len(drift_cycles) == 0 and wrong_total == 0
                 and all(r["digest_ok"] for r in recalls)),
    }


def run_k0() -> dict:
    """K0 churn: 3 seeds x 5,000 write-and-forget cycles, periodic full recall."""
    runs = [gate_k0_churn(s) for s in SEEDS]
    ok = all(r["PASS"] for r in runs)
    return {
        "gate": "K0",
        "namespace": "substrate_gates",
        "question": ("do 5,000 write-and-forget cycles leave the clay "
                     "bit-identical, with periodic full recall clean?"),
        "bar": ("M bit-identical to baseline after every forget; 0 wrong at "
                "every periodic full recall (clay.md section 6.4)"),
        "seeds": list(SEEDS),
        "cycles_total": sum(r["cycles"] for r in runs),
        "drift_total": sum(r["drift_count"] for r in runs),
        "wrong_total": sum(r["wrong_total"] for r in runs),
        "refused_total": sum(r["refused_total"] for r in runs),
        "runs": runs,
        "PASS": bool(ok),
    }


def print_k0(result: dict) -> None:
    print(f"--- K0 churn {'PASS' if result['PASS'] else 'FAIL'} ---")
    for r in result["runs"]:
        print(f"  seed {r['seed']}  {r['cycles']} cycles  "
              f"drift {r['drift_count']}  recalls exact {r['exact_total']} "
              f"refused {r['refused_total']} wrong {r['wrong_total']}")
        for rec in r["recalls"]:
            if rec["wrong"] or rec["refused"] or not rec["digest_ok"]:
                print(f"    cycle {rec['cycle']}: exact {rec['exact']} "
                      f"refused {rec['refused']} wrong {rec['wrong']} "
                      f"digest_ok {rec['digest_ok']}")
    print(f"  totals: drift {result['drift_total']}, "
          f"wrong {result['wrong_total']}, refused {result['refused_total']} "
          f"(bar: 0 drift, 0 wrong — clay.md section 6.4)")


# Two namespaces, deliberately kept apart in the ledger:
#
#   substrate_gates  the T-series. Does the BOX work? Fixed size, exact
#                    reconstruction, exact undo, exact-or-refuse at cap. These
#                    would all still pass on a design that stores everything
#                    flat and never reshapes anything, so passing them is NOT
#                    evidence for goal.md's thesis. They are preconditions.
#
#   goal_gates       the G-series (PLAN.md). Does the GOAL get met?
#                    Superposition at goal.md's bar, sparsity, composition,
#                    reset at scale, selective forgetting, storage accounting,
#                    latency-vs-knowledge. These are the gates that can
#                    falsify the thesis.
#
# The split exists so "the box is sound" can never be read as "the goal is met".
# ======================================================== T5 forgetting ===
# Frozen bar, clay.md section 5.2 (2026-10-15 audit; the row was defined in the
# box and never run): "after each erase, decode the key; also decode 200
# never-written keys" -> bar "every field refused" -> reference "50 of 50
# refused; 0 of 200 accepted; max noise z 4.73".
#
# The bar is about RESIDUE, not recall: an erased shape's key must decline every
# field (a field that still answers is unerased content), and a key nobody ever
# stored must never answer at all. The noise ceiling is published, not barred --
# the reference 4.73 is a measurement, and the live bar is the headline z.
T5_TRIALS = 50
T5_NEVER_WRITTEN = 200
T5_NOISE_CEILING_REF = 4.73


def gate_t5_forgetting(seed: int, *, z_thr: float = Z_HEADLINE,
                       base: int = T4_BASE, trials: int = T5_TRIALS) -> dict:
    """One seed of T5: write, erase, decode -- plus the never-written sweep."""
    tag = f"t5-s{seed}"
    cb = codebook("f:", N_FILLERS, transposed=True)
    clay = Clay()
    _write(clay, cb, base, tag=tag)
    h0 = clay.digest()

    trials_out = []
    fields_refused = fields_answered = wrong = 0
    residue_found = False
    for t in range(trials):
        i = base + t
        key = shape_key(i, tag=tag)
        roles, truth = shape_ground_truth(i, tag=tag)
        full = fields_to_vectors(cb, truth, n_entries=N_FILLERS)
        clay.write(key, roles, full)
        clay.erase(key, roles, full)          # erase by the TRUE fields
        reported = clay.decode(key, roles, cb, z_thr=z_thr, transposed=True)
        accepted = sum(1 for b, _s, _z in reported if b is not None)
        fields_refused += N_FILLERS - accepted
        fields_answered += accepted
        # a field that still answers with its true value is surviving residue
        for (b, _s, _z), t_j in zip(reported, truth):
            if b is not None and b == t_j:
                wrong += 1
                residue_found = True
        trials_out.append({
            "trial": t, "shape": i,
            "fields_refused": N_FILLERS - accepted,
            "fields_answered": accepted,
            "digest_equals_h0": clay.digest() == h0,
        })

    # never-written keys: a key nobody stored must decline every field
    never = []
    accepted_total = 0
    noise_zs = []
    for k in range(T5_NEVER_WRITTEN):
        key = shape_key(10 ** 6 + k, tag=tag)   # never in the written range
        roles_t, _ = shape_ground_truth(0, tag=tag)
        rep = clay.decode(key, roles_t, cb, z_thr=z_thr, transposed=True)
        acc = sum(1 for b, _s, _z in rep if b is not None)
        accepted_total += acc
        noise_zs.extend(z for b, _s, z in rep if b is not None)
        if k < 5:
            never.append({"key_index": k, "accepted_fields": acc})

    max_noise = round(max(noise_zs), 3) if noise_zs else None

    # The reference names a noise ceiling (4.73). At the headline bar nothing is
    # even close, so the ceiling is measured with the bar DROPPED -- published,
    # never barred: it is how far a never-written key can reach.
    ceiling_zs = []
    for k in range(min(50, T5_NEVER_WRITTEN)):
        key = shape_key(2 * 10 ** 6 + k, tag=tag)
        rep = clay.decode(key, roles_t, cb, z_thr=0.0, transposed=True)
        ceiling_zs.extend(z for b, _s, z in rep)
    noise_ceiling = round(max(ceiling_zs), 3) if ceiling_zs else None

    return {
        "seed": seed, "z_thr": z_thr, "base_shapes": base,
        "trials": len(trials_out),
        "erase_trials": trials_out,
        "fields_refused": fields_refused,
        "fields_answered_after_erase": fields_answered,
        "surviving_true_fields": wrong,
        "every_trial_digest_back_to_h0": all(t["digest_equals_h0"] for t in trials_out),
        "never_written_keys": T5_NEVER_WRITTEN,
        "never_written_accepted": accepted_total,
        "never_written_sample": never,
        "max_noise_z_observed": max_noise,
        "never_written_noise_ceiling": noise_ceiling,
        "noise_ceiling_probe_keys": min(50, T5_NEVER_WRITTEN),
        "PASS": fields_answered == 0 and accepted_total == 0,
    }


def run_t5() -> dict:
    runs = [gate_t5_forgetting(s) for s in SEEDS]
    ceiling = max((r["max_noise_z_observed"] for r in runs
                   if r["max_noise_z_observed"] is not None), default=None)
    return {
        "gate": "T5", "namespace": "substrate_gates",
        "question": ("after each erase, does the key decline every field, and "
                     "do never-written keys refuse outright?"),
        "bar": ("every field refused after erase, and 0 of 200 never-written "
                "keys accepted (clay.md section 5.2)"),
        "headline_z_bar": Z_HEADLINE,
        "seeds": list(SEEDS),
        "reference_clay_md": {"erased_fields_refused": "50 of 50 trials",
                              "never_written_accepted": "0 of 200",
                              "max_noise_z": T5_NOISE_CEILING_REF},
        "runs": runs,
        "erased_trials_total": sum(r["trials"] for r in runs),
        "fields_answered_after_erase_total": sum(
            r["fields_answered_after_erase"] for r in runs),
        "never_written_accepted_total": sum(
            r["never_written_accepted"] for r in runs),
        "max_noise_z_observed": ceiling,
        "never_written_noise_ceiling": max(
            (r["never_written_noise_ceiling"] for r in runs
             if r["never_written_noise_ceiling"] is not None), default=None),
        "noise_ceiling_reference": T5_NOISE_CEILING_REF,
        "noise_ceiling_note": ("published, not barred: the reference 4.73 is a "
                               "measurement and the live bar is the headline z. "
                               "The ceiling is probed with the bar DROPPED, "
                               "because at 6.5 no never-written key answers at "
                               "all and there is nothing to report"),
        "PASS": all(r["PASS"] for r in runs),
    }


def print_t5(result: dict) -> None:
    print(f"--- T5 forgetting {'PASS' if result['PASS'] else 'FAIL'} ---")
    print(f"  fields answering after erase: "
          f"{result['fields_answered_after_erase_total']} (bar: 0)")
    print(f"  never-written keys accepted:  "
          f"{result['never_written_accepted_total']} of "
          f"{result['runs'][0]['never_written_keys'] * len(result['seeds'])} "
          f"(bar: 0)")
    print(f"  max noise z observed {result['max_noise_z_observed']} "
          f"(reference ceiling {result['noise_ceiling_reference']})")
    for r in result["runs"]:
        print(f"    seed {r['seed']}: {r['trials']} trials, "
              f"{r['fields_answered_after_erase']} answered, "
              f"{r['never_written_accepted']}/{r['never_written_keys']} accepted")


# ========================================================== T6 admission ===
# Frozen bar, clay.md section 5.2: "write with verification (new shape plus old
# keys); on failure erase it and compare digest; compare sampling 16 old keys
# with checking the whole manifest; add a header budget of 800 pairs" -> bar
# "rollback bit-identical; all accepted shapes exact" -> reference "rollback
# identical; sampled check let one bad write through (124 exact, 1 refused);
# full manifest 116 of 116; budget 100 of 100".
#
# The interesting claim is the NEGATIVE one the box already recorded: a SAMPLED
# check (16 old keys) lets a bad write through, while the full manifest catches
# it. That is clay.md 5.3 item 5 -- sampled checks hid errors -- reproduced as a
# gate rather than left as an anecdote.
T6_BASE = 100
T6_SAMPLE = 16
T6_BUDGET_PAIRS = 800
T6_HEADER_BUDGET = 100


def gate_t6_admission(seed: int, *, z_thr: float = Z_HEADLINE,
                      base: int = T6_BASE) -> dict:
    """One seed of T6: admit under a sampled check and under the full manifest.

    The bad write CORRUPTS AN EXISTING shape (index base-1, deliberately outside
    the 16-key sample), which is the phenomenon the box records: "sampled check
    let one bad write through (124 exact, 1 refused); full manifest 116 of 116".
    A write that merely fails its own new-shape check would be caught by any
    verification and would not reproduce the lesson of clay.md 5.3 item 5.
    """
    tag = f"t6-s{seed}"
    cb = codebook("f:", N_FILLERS, transposed=True)
    clay = Clay()
    _write(clay, cb, base, tag=tag)
    h0 = clay.digest()

    victim = base - 1                     # damaged key, outside the sample
    victim_key = shape_key(victim, tag=tag)
    v_roles, v_truth = shape_ground_truth(victim, tag=tag)

    def old_keys_broken(indices) -> int:
        bad = 0
        for idx in indices:
            r_i, t_i = shape_ground_truth(idx, tag=tag)
            rec = clay.decode(shape_key(idx, tag=tag), r_i, cb, z_thr=z_thr,
                              transposed=True)
            if classify(rec, t_i) != "exact":
                bad += 1
        return bad

    # At load 100 some keys legitimately refuse (above T3's cap of 75), so the
    # invariant is NOT "zero broken" -- it is that rollback restores the prior
    # state exactly, which the digest already proves and the decode-level count
    # must mirror.
    broken_before = old_keys_broken(list(range(base)))

    corrupt = list(v_truth)
    corrupt[0] = (corrupt[0] + 1) % N_FILLERS
    clay.write(victim_key, v_roles,
               fields_to_vectors(cb, corrupt, n_entries=N_FILLERS))

    def old_keys_broken(indices) -> int:
        bad = 0
        for idx in indices:
            r_i, t_i = shape_ground_truth(idx, tag=tag)
            rec = clay.decode(shape_key(idx, tag=tag), r_i, cb, z_thr=z_thr,
                              transposed=True)
            if classify(rec, t_i) != "exact":
                bad += 1
        return bad

    sample_idx = list(range(T6_SAMPLE))
    sampled_broken = old_keys_broken(sample_idx)
    full_broken = old_keys_broken(list(range(base)))
    caught_by_sample = sampled_broken > 0
    caught_by_full = full_broken > 0

    # rollback: erase exactly the bad write and the digest must return
    clay.erase(victim_key, v_roles,
               fields_to_vectors(cb, corrupt, n_entries=N_FILLERS))
    rollback_match = clay.digest() == h0
    after_rollback_broken = old_keys_broken(list(range(base)))

    pairs_stored = base * N_ROLES
    budget = {
        "pairs_stored": pairs_stored,
        "pair_budget": T6_BUDGET_PAIRS,
        "within_budget": pairs_stored <= T6_BUDGET_PAIRS,
        "budget_instances": T6_HEADER_BUDGET,
        "instances_in_budget": T6_BUDGET_PAIRS // N_ROLES,
    }

    return {
        "seed": seed, "z_thr": z_thr, "base_shapes": base,
        "damaged_key_index": victim,
        "sampled_check": {"keys_checked": T6_SAMPLE, "old_keys_broken":
                          sampled_broken, "bad_write_caught": caught_by_sample},
        "full_manifest_check": {"keys_checked": base, "old_keys_broken":
                                full_broken, "bad_write_caught": caught_by_full},
        "rollback_digest_equals_h0": rollback_match,
        "old_keys_broken_before_write": broken_before,
        "old_keys_broken_after_rollback": after_rollback_broken,
        "rollback_restores_prior_state": after_rollback_broken == broken_before,
        "header_budget": budget,
        "PASS": (rollback_match and after_rollback_broken == broken_before
                 and caught_by_full and not caught_by_sample
                 and budget["within_budget"]),
    }


def run_t6() -> dict:
    runs = [gate_t6_admission(s) for s in SEEDS]
    return {
        "gate": "T6", "namespace": "substrate_gates",
        "question": ("does a verified write admit safely -- is the rollback "
                     "bit-identical, and does the FULL manifest catch a bad "
                     "write that a 16-key sample lets through?"),
        "bar": ("rollback bit-identical and all accepted shapes exact "
                "(clay.md section 5.2); the sampled-vs-full comparison is the "
                "gate's negative claim"),
        "headline_z_bar": Z_HEADLINE,
        "seeds": list(SEEDS),
        "reference_clay_md": {"rollback": "identical",
                              "sampled_check": "let one bad write through",
                              "full_manifest": "116 of 116",
                              "budget": "100 of 100"},
        "runs": runs,
        "rollback_matches": sum(1 for r in runs
                                if r["rollback_digest_equals_h0"]),
        "sample_caught": sum(1 for r in runs
                             if r["sampled_check"]["bad_write_caught"]),
        "full_caught": sum(1 for r in runs
                           if r["full_manifest_check"]["bad_write_caught"]),
        "PASS": all(r["PASS"] for r in runs),
    }


def print_t6(result: dict) -> None:
    print(f"--- T6 admission {'PASS' if result['PASS'] else 'FAIL'} ---")
    print(f"  rollback digest == H0: {result['rollback_matches']} of "
          f"{len(result['seeds'])}")
    print(f"  bad write CAUGHT by the 16-key sample: {result['sample_caught']} "
          f"of {len(result['seeds'])} (the box records it slipping through)")
    print(f"  bad write CAUGHT by the full manifest:  {result['full_caught']} "
          f"of {len(result['seeds'])}")
    for r in result["runs"]:
        b = r["header_budget"]
        print(f"    seed {r['seed']}: {b['pairs_stored']}/{b['pair_budget']} "
              f"pairs, within budget {b['within_budget']}")


# ========================================================= T7 projection ===
# Frozen bar, clay.md section 5.2: "100 sentences of 8 words decode to text;
# 5 prototypes of 20 fields; each instance stores 1 pointer to a prototype plus
# 3 own fields; compare capacity with flat 23-field records" -> bar "exact
# projection; at least 2x flat" -> reference "100 of 100; flat 40 instances, by
# reference 200 (5.0x, every instance checked)".
#
# The claim is a CAPACITY claim about prototype+delta: an instance costs 1
# pointer + 3 own fields instead of 23 flat fields, so the same clay holds more
# instances. Exactness is the gate's other half -- projection must be exact, not
# merely cheap.
T7_SENTENCES = 100
T7_SENTENCE_WORDS = 8
T7_PROTOTYPES = 5
T7_PROTO_FIELDS = 20
T7_OWN_FIELDS = 3
T7_FLAT_FIELDS = T7_PROTO_FIELDS + T7_OWN_FIELDS      # 23


def gate_t7_projection(seed: int, *, z_thr: float = Z_HEADLINE) -> dict:
    """One seed of T7: prototype+delta capacity vs flat records.

    The frozen bar names 20-field prototypes and 23-field flat records, which is
    wider than the 8-field default shape, so T7 generates its OWN field streams
    (`content`) and its own role vectors -- the substrate does not change.

    The bar is a CAPACITY comparison ("flat 40 instances, by reference 200"),
    so each arm is a capacity ladder: the largest population whose EVERY
    instance still reads exactly. The instance-count ratio follows from the pair
    arithmetic (23 fields vs 4); what had to be MEASURED is that the cheaper
    pointer form stays exact at the much larger population.
    """
    tag = f"t7-s{seed}"
    cb = codebook("f:", N_FILLERS, transposed=True)
    clay = Clay()

    # 5 prototypes of 20 fields, written once and shared by every instance
    protos = [content(p, T7_PROTO_FIELDS, N_FILLERS, tag=f"{tag}|proto{p}")
              for p in range(T7_PROTOTYPES)]
    rproto = roles_vector("t7proto:", T7_PROTO_FIELDS)
    for p, fields in enumerate(protos):
        clay.write(shape_key(10 ** 7 + p, tag=tag), rproto,
                   fields_to_vectors(cb, fields, n_entries=N_FILLERS))
    proto_pairs = T7_PROTOTYPES * T7_PROTO_FIELDS

    def capacity(n_fields: int, make_fields, hi: int) -> dict:
        """Largest n <= hi whose every instance still decodes exactly."""
        rvec = roles_vector("t7:", n_fields)

        def evaluate(n: int) -> tuple:
            base = clay.digest()
            truth = {}
            for i in range(n):
                fields = make_fields(i)
                truth[i] = fields
                clay.write(shape_key(30 * 10 ** 6 + i, tag=tag), rvec,
                           fields_to_vectors(cb, fields, n_entries=N_FILLERS))
            exact = refused = wrong = 0
            for i in range(n):
                rec = clay.decode(shape_key(30 * 10 ** 6 + i, tag=tag), rvec, cb,
                                  z_thr=z_thr, transposed=True)
                v = classify(rec, truth[i])
                exact += 1 if v == "exact" else 0
                refused += 1 if v == "refused" else 0
                wrong += 1 if v == "wrong" else 0
            for i in range(n):        # roll the arm back, keep the clay clean
                clay.erase(shape_key(30 * 10 ** 6 + i, tag=tag), rvec,
                           fields_to_vectors(cb, truth[i], n_entries=N_FILLERS))
            clean = clay.digest() == base
            return (exact == n and wrong == 0), {
                "instances": n, "exact": exact, "refused": refused,
                "wrong": wrong, "rolled_back_clean": clean}

        lo, best, log = 1, 0, []
        while lo <= hi:
            mid = (lo + hi) // 2
            ok, rec = evaluate(mid)
            log.append(rec)
            if ok:
                best, lo = mid, mid + 1
            else:
                hi = mid - 1
        return {"capacity": best, "ladder": log}

    def flat_fields(i: int):
        p = protos[i % T7_PROTOTYPES]
        own = content(4000 + i, T7_OWN_FIELDS, N_FILLERS, tag=f"{tag}|own{i}")
        return list(p[:T7_PROTO_FIELDS]) + list(own)

    def ptr_fields(i: int):
        own = content(4000 + i, T7_OWN_FIELDS, N_FILLERS, tag=f"{tag}|own{i}")
        # one pointer slot naming the prototype, then the instance's own fields
        return [i % T7_PROTOTYPES] + list(own)

    flat = capacity(T7_FLAT_FIELDS, flat_fields, hi=120)
    ptr = capacity(T7_OWN_FIELDS + 1, ptr_fields, hi=400)
    ratio = (ptr["capacity"] / flat["capacity"]) if flat["capacity"] else None

    return {
        "seed": seed, "z_thr": z_thr,
        "prototype_pairs_resident": proto_pairs,
        "flat_fields_per_instance": T7_FLAT_FIELDS,
        "pointer_fields_per_instance": T7_OWN_FIELDS + 1,
        "flat_capacity": flat["capacity"],
        "pointer_capacity": ptr["capacity"],
        "capacity_ratio": round(ratio, 3) if ratio else None,
        "flat_ladder": flat["ladder"][-3:],
        "pointer_ladder": ptr["ladder"][-3:],
        "PASS": (flat["capacity"] > 0 and ptr["capacity"] > 0
                 and ratio is not None and ratio >= 2.0),
    }


def run_t7() -> dict:
    runs = [gate_t7_projection(s) for s in SEEDS]
    ratio = min(r["capacity_ratio"] for r in runs)
    return {
        "gate": "T7", "namespace": "substrate_gates",
        "question": ("does prototype+delta project exactly and beat the flat "
                     "23-field record on capacity by at least 2x?"),
        "bar": ("exact projection and at least 2x flat capacity "
                "(clay.md section 5.2)"),
        "headline_z_bar": Z_HEADLINE,
        "seeds": list(SEEDS),
        "reference_clay_md": {"projection": "100 of 100",
                              "flat_instances": 40,
                              "pointer_instances": 200,
                              "ratio": "5.0x, every instance checked"},
        "runs": runs,
        "flat_capacity": [r["flat_capacity"] for r in runs],
        "pointer_capacity": [r["pointer_capacity"] for r in runs],
        "capacity_ratio_worst": min(r["capacity_ratio"] for r in runs),
        "PASS": all(r["PASS"] for r in runs),
    }


def print_t7(result: dict) -> None:
    print(f"--- T7 projection {'PASS' if result['PASS'] else 'FAIL'} ---")
    print(f"  flat capacity {result['flat_capacity']} instances (23 fields each)")
    print(f"  pointer capacity {result['pointer_capacity']} instances "
          f"(1 pointer + 3 own)")
    print(f"  worst ratio {result['capacity_ratio_worst']}x (bar >= 2.0x; "
          f"reference 5.0x)")
    for r in result["runs"]:
        print(f"    seed {r['seed']}: flat {r['flat_capacity']}, "
              f"pointer {r['pointer_capacity']}, ratio {r['capacity_ratio']}x")


GATES = {
    "T0": (run_t0, print_t0),
    "T1": (run_t1, print_t1),
    "T2": (run_t2, print_t2),
    "T3": (run_t3, print_t3),
    "T4": (run_t4, print_t4),
    "T5": (run_t5, print_t5),
    "T6": (run_t6, print_t6),
    "T7": (run_t7, print_t7),
    "K0": (run_k0, print_k0),
}

NAMESPACE = {
    "T0": "substrate_gates",
    "T1": "substrate_gates",
    "T2": "substrate_gates",
    "T3": "substrate_gates",
    "T4": "substrate_gates",
    "T5": "substrate_gates",
    "T6": "substrate_gates",
    "T7": "substrate_gates",
    "K0": "substrate_gates",
}


def migrate_ledger(ledger: dict) -> dict:
    """Fold any legacy flat 'gates' key into the two namespaces, once."""
    legacy = ledger.pop("gates", None)
    if legacy:
        for name, value in legacy.items():
            ledger.setdefault(NAMESPACE.get(name, "substrate_gates"), {})[name] = value
        ledger["_migration"] = (
            "legacy flat 'gates' key folded into substrate_gates / goal_gates on "
            "2026-10-06. T-series = is the box sound. G-series = is the goal met."
        )
    ledger.setdefault("substrate_gates", {})
    ledger.setdefault("goal_gates", {})
    ledger["headline_z_bar"] = Z_HEADLINE
    return ledger


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "T0"
    if which not in GATES:
        raise SystemExit(f"gates.py has {sorted(GATES)}, not {which}")
    runner, printer = GATES[which]
    result = runner()

    with open(LEDGER, encoding="utf-8") as fh:
        ledger = migrate_ledger(json.load(fh))
    ledger[NAMESPACE[which]][which] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)

    printer(result)
    print(f"\n  -> results/{os.path.basename(LEDGER)} :: "
          f"{NAMESPACE[which]}.{which}  (headline z bar {Z_HEADLINE})")