"""C0 / C1 / C2 — context matching (derivation.md section 11, pre-registered 2026-10-11).

Pre-registered in derivation.md section 11 BEFORE this file existed; bars copied
here verbatim so the run cannot negotiate them. The distance mechanism, splits,
populations and runners were frozen there first — this file only executes them.

Three gates (clay.md section 6.3):

  C0  similarity from shared structure — related pairs (sharing 4 of 8 fillers
      at the same roles) score at least 5x unrelated pairs (sharing none),
      z-scores reported. The sharing curve k=0..6 is published.
  C1  noisy context lookup — flip 10/20/30% of a concept vector and find it
      among 1,000 candidates; top-1 >= 95% at 20% noise, 0 false accepts for
      contexts that match nothing. Wall time to score 1,000 is recorded.
  C2  fuzzy headword — a misspelled headword finds the right entry or refuses;
      0 wrong across 500 misspellings (exact-or-refuse edit-distance NN).

Bars (frozen in derivation.md section 11, copied verbatim):
  population  C0 seeds 1-3 x 200 shapes, 8 roles, fillers from 1024 (codebook
              "f:" -> argmax IS cosine, so cosine is a legitimate similarity);
              C1 1,000 fixed concepts, seeds 1-3 x 200 trials per noise;
              C2 all E0 lemmas (149,229) as the vocabulary, 500 misspellings.
  split       C0 related = 4/8 fillers shared at same roles, unrelated = 0/8
              (fresh); C1 null queries never match a concept.
  threshold   C1 top-1 argmax cosine; false accept if max cosine >= 0.30
              (margin between min true-signal cosine and max null cosine is
              published so 0.30 is shown non-load-bearing).
  PASS        C0 ratio >= 5.0 (pooled); C1 pooled top-1 at 20% >= 95% AND 0
              false accepts; C2 wrong == 0 (exact-or-refuse).

Honest scope: C0's cosine similarity is legitimate because the codebook is
dense +-1 (the decode argmax in clay.py IS cosine — see its note "the cosine
of codebook row j and query j IS argmax_j dot"); "score" and "argmax cosine"
are the same ranking. C2 refuses rather than guesses: a misspelling that is
itself a word, is ambiguous (2+ lemmas one edit away), or is too far is a
REFUSAL, never a wrong. wrong == 0 is measured, not assumed — an accepted
match that differs from the drawn target would count as wrong.

The edit alphabet is the vocabulary's OWN character inventory (69 chars incl.
uppercase, digits, '-', '_', ''', '.', '(', ')'), not a-z. WordNet lemmas
contain those symbols (57% of lemmas), so a '-'/'_' edit must be invertible
or the drawn target falls outside the one-edit ball and a spurious wrong
appears. Deriving the alphabet from the vocabulary closes the mechanism over
the script the headwords are written in; the population stays all E0 lemmas
of length >= 4 exactly as section 11 froze it.

House pattern (m0_morphology.py, d4_erase.py): main() writes
results/context_gates.json, updates the ledger under goal_gates.{C0,C1,C2},
prints, exits 0 on PASS / 1 on FAIL.

Run:
  .venv/Scripts/python.exe experiments/context_gates.py --smoke    # seconds
  .venv/Scripts/python.exe experiments/context_gates.py           # ~1 min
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

from paths import ARTIFACTS, RESULTS, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    D,
    N_FILLERS,
    N_ROLES,
    atom,
    codebook,
    content,
    roles_vector,
    _seed_of,
)

RESULT_PATH = os.path.join(RESULTS, "context_gates.json")
REGISTRY_PATH = os.path.join(ARTIFACTS, "e0_registry.json")

SEEDS = (1, 2, 3)

# -- C0 ----------------------------------------------------------------------
C0_BASES = 200                 # shapes per seed (frozen)
C0_RATIO_BAR = 5.0             # related >= 5x unrelated (frozen)
C0_K = (0, 1, 2, 3, 4, 6)      # sharing curve: k of 8 fillers shared

# -- C1 ----------------------------------------------------------------------
C1_CONCEPTS = 1_000            # candidate concepts (frozen)
C1_TRIALS = 200                # trials per noise level per seed (frozen)
C1_NULLS = 200                 # never-matching queries per seed (frozen)
C1_NOISE = (0.10, 0.20, 0.30)  # fraction of bits flipped (frozen)
C1_TOP1_BAR = 0.95             # top-1 >= 95% at 20% noise (frozen)
C1_ACCEPT_COS = 0.30           # false-accept threshold (frozen)

# -- C2 ----------------------------------------------------------------------
C2_N_TYPOS = 500               # misspellings (frozen)
C2_TARGET_SEED = 20261011      # deterministic sample of 500 lemmas (frozen)
C2_MIN_LEN = 4                 # target lemmas of length >= 4 (frozen)

_roles = roles_vector("role:", N_ROLES)
_cb = None
_concepts_cache = None


def cb() -> torch.Tensor:
    """One shared (N_FILLERS, D) codebook (prefix "f:", seed-independent)."""
    global _cb
    if _cb is None:
        _cb = codebook("f:", N_FILLERS)
    return _cb


# --------------------------------------------------------------------- C0

def _bound_vec(fillers: list[int], roles: torch.Tensor, codebook_: torch.Tensor) -> torch.Tensor:
    """sum_i role_i (x) filler_i, in float32. The projection a shape writes."""
    v = torch.zeros(D, dtype=torch.float32)
    for r, f in enumerate(fillers):
        v += roles[r] * codebook_[f]
    return v


def _cos(a: torch.Tensor, b: torch.Tensor) -> float:
    return float(torch.dot(a, b) / (a.norm() * b.norm()))


def _make_partner(base_f: list[int], k: int, rng) -> list[int]:
    """A partner shape sharing exactly k of 8 fillers at the SAME roles.

    Shared roles keep the base filler; the other 8-k roles get fresh fillers
    drawn disjoint from the base and from each other (k=0 -> fully unrelated,
    k=8 -> identical; k=8 never used).
    """
    shared = set(int(x) for x in rng.choice(N_ROLES, k, replace=False))
    forbidden = set(base_f)
    p = list(base_f)
    for r in range(N_ROLES):
        if r not in shared:
            x = int(rng.integers(0, N_FILLERS))
            while x in forbidden:
                x = int(rng.integers(0, N_FILLERS))
            forbidden.add(x)
            p[r] = x
    return p


def _describe(vals: list[float]) -> dict:
    a = np.asarray(vals, dtype=float)
    return {
        "n": int(a.size),
        "mean": float(a.mean()),
        "std": float(a.std(ddof=1)) if a.size > 1 else 0.0,
        "min": float(a.min()),
        "max": float(a.max()),
    }


def run_c0(smoke: bool = False) -> dict:
    roles, codebook_ = _roles, cb()
    bases = 20 if smoke else C0_BASES
    ks = (0, 4) if smoke else C0_K
    pooled_rel, pooled_unrel = [], []
    curve = {k: [] for k in ks}
    per_seed = []
    for seed in SEEDS:
        rel, unrel = [], []
        for i in range(bases):
            base_f = content(i, N_ROLES, N_FILLERS, tag=f"c0-s{seed}")
            vb = _bound_vec(base_f, roles, codebook_)
            rng = np.random.default_rng(_seed_of(f"c0:{seed}:{i}"))
            for k in ks:
                vp = _bound_vec(_make_partner(base_f, k, rng), roles, codebook_)
                c = _cos(vb, vp)
                curve[k].append(c)
                if k == 0:
                    unrel.append(c)
                if k == 4:
                    rel.append(c)
        pooled_rel += rel
        pooled_unrel += unrel
        per_seed.append({
            "seed": seed,
            "related_mean": float(np.mean(rel)),
            "unrelated_mean": float(np.mean(unrel)),
            "ratio": (float(np.mean(rel) / np.mean(unrel))
                      if np.mean(unrel) > 0 else float("inf")),
        })
    rel_d, unrel_d = _describe(pooled_rel), _describe(pooled_unrel)
    ratio = (rel_d["mean"] / unrel_d["mean"]) if unrel_d["mean"] > 0 else float("inf")
    pooled_std = float(np.sqrt(0.5 * (rel_d["std"] ** 2 + unrel_d["std"] ** 2)))
    z_sep = ((rel_d["mean"] - unrel_d["mean"]) / pooled_std) if pooled_std > 0 else float("inf")
    checks = {"ratio_at_least_5x": rel_d["mean"] >= C0_RATIO_BAR * unrel_d["mean"]}
    passed = all(checks.values())
    return {
        "gate": "C0",
        "question": ("related pairs (sharing 4 of 8 fillers at the same roles) "
                     "score at least 5x unrelated pairs (sharing none)?"),
        "population": f"seeds {list(SEEDS)} x {bases} shapes, 8 roles, fillers from {N_FILLERS}",
        "related": rel_d,
        "unrelated": unrel_d,
        "ratio": ratio,
        "z_separation": z_sep,
        "sharing_curve_mean": {str(k): float(np.mean(v)) for k, v in curve.items()},
        "per_seed": per_seed,
        "bars": {"ratio_min": C0_RATIO_BAR},
        "checks": checks,
        "PASS": passed,
    }


# --------------------------------------------------------------------- C1

def _concepts() -> torch.Tensor:
    global _concepts_cache
    if _concepts_cache is None:
        _concepts_cache = torch.stack(
            [atom(f"c1-concept:{i}") for i in range(C1_CONCEPTS)]
        ).to(torch.float32)
    return _concepts_cache


def run_c1(smoke: bool = False) -> dict:
    cons = _concepts()
    trials = 20 if smoke else C1_TRIALS
    nulls = 20 if smoke else C1_NULLS
    noises = C1_NOISE
    score_seconds = 0.0
    n_scored = 0
    hits = {p: [] for p in noises}
    true_c, null_c = [], []
    false_accepts = 0

    for seed in SEEDS:
        for p in noises:
            queries, true_idx = [], []
            for i in range(trials):
                t = int(np.random.default_rng(
                    _seed_of(f"c1-pick:{seed}:{i}")).integers(0, C1_CONCEPTS))
                rng = np.random.default_rng(_seed_of(f"c1-noise:{seed}:{p}:{i}"))
                k = round(p * D)
                flip = rng.choice(D, size=k, replace=False)
                q = cons[t].clone()
                q[torch.from_numpy(flip.astype(np.int64))] *= -1
                queries.append(q)
                true_idx.append(t)
            Q = torch.stack(queries)
            ti = torch.tensor(true_idx, dtype=torch.long)
            t0 = time.perf_counter()
            scores = Q @ cons.T                      # (trials, C1_CONCEPTS) dots
            score_seconds += time.perf_counter() - t0
            n_scored += trials
            top1 = scores.argmax(dim=1)
            hits[p].append(int((top1 == ti).sum()))
            if abs(p - 0.20) < 1e-9:                 # margin measured at 20% only
                true_c.append(float(scores.gather(1, ti.unsqueeze(1)).squeeze(1).min() / D))
        # never-matching null queries: count those at/over the accept threshold
        nq = torch.stack([atom(f"c1-null:{seed}:{i}") for i in range(nulls)])
        t0 = time.perf_counter()
        nscores = nq @ cons.T
        score_seconds += time.perf_counter() - t0
        n_scored += nulls
        ntop = nscores.max(dim=1).values / D
        null_c.append(float(ntop.max()))
        false_accepts += int((ntop >= C1_ACCEPT_COS).sum())

    def _pooled(p):
        return sum(hits[p]) / (len(hits[p]) * trials)

    top1_20 = None
    for p in noises:
        if abs(p - 0.20) < 1e-9:
            top1_20 = _pooled(p)
    ms_per_query = (score_seconds / n_scored * 1000.0) if n_scored else 0.0
    checks = {
        "top1_20_at_least_95pct": top1_20 is not None and top1_20 >= C1_TOP1_BAR,
        "zero_false_accepts": false_accepts == 0,
    }
    passed = all(checks.values())
    return {
        "gate": "C1",
        "question": ("does a concept remain findable among 1,000 candidates "
                     "when 20% of its context vector is flipped, and are "
                     "never-matching contexts never falsely accepted?"),
        "population": f"{C1_CONCEPTS} concepts; seeds {list(SEEDS)} x {trials} trials/noise; {nulls} nulls/seed",
        "top1_by_noise": {str(p): _pooled(p) for p in noises},
        "top1_at_20pct": top1_20,
        "false_accepts": false_accepts,
        "null_queries_total": nulls * len(SEEDS),
        "accept_cos_threshold": C1_ACCEPT_COS,
        "margin": {
            "min_true_signal_cos_at_20pct": min(true_c) if true_c else None,
            "max_null_cos": max(null_c) if null_c else None,
        },
        "score_time_ms_per_query": ms_per_query,
        "score_seconds_total": round(score_seconds, 3),
        "bars": {"top1_20_min": C1_TOP1_BAR, "false_accepts_max": 0},
        "checks": checks,
        "PASS": passed,
    }


# --------------------------------------------------------------------- C2

def neighbors1(s: str, alphabet) -> set:
    """Every string one edit (sub/del/ins/adjacent-transpose) from ``s``.

    ``alphabet`` is the vocabulary's character inventory, so the edit ball is
    closed over the script the headwords use. This is the inverse of make_typo:
    the drawn target is always reachable by one edit, so it is always in this
    ball. Checking membership of each ball point in the vocabulary finds ALL
    lemmas at edit distance exactly 1.
    """
    L = len(s)
    out = set()
    for i in range(L):
        out.add(s[:i] + s[i + 1:])                       # delete
        for ch in alphabet:                              # substitute
            if ch != s[i]:
                out.add(s[:i] + ch + s[i + 1:])
        for ch in alphabet:                              # insert before i
            out.add(s[:i] + ch + s[i:])
    for ch in alphabet:                                  # insert at end
        out.add(s + ch)
    for i in range(L - 1):                               # transpose
        if s[i] != s[i + 1]:
            out.add(s[:i] + s[i + 1] + s[i] + s[i + 2:])
    return out


def make_typo(src: str, rng, alphabet) -> str:
    """Exactly one edit of the drawn lemma; guaranteed to differ from it.

    ``alphabet`` is the vocabulary's character inventory (matches neighbors1),
    so the edit is always invertible by one edit of the typo.
    """
    for _ in range(100):
        kind = int(rng.integers(0, 4))
        L = len(src)
        if kind == 0 and L >= 1:                       # substitute
            pos = int(rng.integers(0, L))
            repl = alphabet[int(rng.integers(0, len(alphabet)))]
            if repl == src[pos]:
                continue
            cand = src[:pos] + repl + src[pos + 1:]
        elif kind == 1 and L >= 2:                     # delete
            pos = int(rng.integers(0, L))
            cand = src[:pos] + src[pos + 1:]
        elif kind == 2:                                # insert
            pos = int(rng.integers(0, L + 1))
            ch = alphabet[int(rng.integers(0, len(alphabet)))]
            cand = src[:pos] + ch + src[pos:]
        elif kind == 3 and L >= 2:                     # transpose
            pos = int(rng.integers(0, L - 1))
            if src[pos] == src[pos + 1]:
                continue
            cand = src[:pos] + src[pos + 1] + src[pos] + src[pos + 2:]
        else:
            continue
        if cand != src:
            return cand
    raise RuntimeError("could not generate a distinct typo")


def c2_lookup(typo: str, vocab_set: set, alphabet) -> tuple:
    """exact-or-refuse edit-distance NN. Returns (verdict, matched, cause).

    verdict in {"exact", "refused", "wrong"}; cause set only on refusal.
    """
    if typo in vocab_set:
        return "refused", None, "typo-is-a-word"
    matches = [w for w in neighbors1(typo, alphabet) if w in vocab_set]
    if len(matches) == 0:
        return "refused", None, "too-far"
    if len(matches) >= 2:
        return "refused", None, "ambiguous"
    return "accepted", matches[0], None


def _load_vocab() -> list:
    if not os.path.exists(REGISTRY_PATH):
        raise FileNotFoundError(
            f"E0 registry not found at {REGISTRY_PATH}; run experiments/e0_registry.py first")
    with open(REGISTRY_PATH, encoding="utf-8") as fh:
        lemma_index = json.load(fh)["lemma_index"]
    return sorted(lemma_index.keys())


def run_c2(smoke: bool = False) -> dict:
    vocab = _load_vocab()
    vocab_set = set(vocab)
    alphabet = sorted(set("".join(vocab)))   # the vocabulary's char inventory
    if smoke:
        targets = ["apple", "banana", "cherry", "grape", "melon"]
        targets = [t for t in targets if t in vocab_set][:3]
        n_typos = len(targets)
        picks = targets
    else:
        eligible = [l for l in vocab if len(l) >= C2_MIN_LEN]
        rng = np.random.default_rng(C2_TARGET_SEED)
        idx = rng.choice(len(eligible), C2_N_TYPOS, replace=False)
        picks = [eligible[j] for j in idx]
        n_typos = len(picks)

    exact = refused = wrong = 0
    causes = {"typo-is-a-word": 0, "too-far": 0, "ambiguous": 0}
    for i, target in enumerate(picks):
        rng_edit = np.random.default_rng(_seed_of(f"c2-edit:{i}"))
        typo = make_typo(target, rng_edit, alphabet)
        verdict, matched, cause = c2_lookup(typo, vocab_set, alphabet)
        if verdict == "refused":
            refused += 1
            causes[cause] += 1
        elif verdict == "accepted":
            if matched == target:
                exact += 1
            else:
                wrong += 1
        else:
            wrong += 1
    checks = {"wrong_zero": wrong == 0}
    passed = all(checks.values())
    return {
        "gate": "C2",
        "question": ("does a misspelled headword find the right entry or "
                     "refuse, with 0 wrong across 500 misspellings?"),
        "population": f"vocabulary {len(vocab)} E0 lemmas; {n_typos} misspellings (1 edit each)",
        "exact": exact,
        "refused": refused,
        "wrong": wrong,
        "exact_rate": exact / n_typos if n_typos else 0.0,
        "refusal_causes": causes,
        "bars": {"wrong_max": 0},
        "checks": checks,
        "PASS": passed,
    }


# ----------------------------------------------------------------- assembly

def run() -> int:
    ensure_dirs()
    t_start = time.perf_counter()
    print("== C0 / C1 / C2 context matching ==", flush=True)

    print("   C0 similarity from shared structure ...", flush=True)
    c0 = run_c0()
    print(f"   C0 {'PASS' if c0['PASS'] else 'FAIL'}: ratio {c0['ratio']:.1f}x "
          f"(bar {C0_RATIO_BAR}), z {c0['z_separation']:.1f}", flush=True)

    print("   C1 noisy context lookup ...", flush=True)
    c1 = run_c1()
    print(f"   C1 {'PASS' if c1['PASS'] else 'FAIL'}: top1@20% "
          f"{c1['top1_at_20pct']:.4f} (bar {C1_TOP1_BAR}), "
          f"false accepts {c1['false_accepts']}, "
          f"{c1['score_time_ms_per_query']:.2f} ms/query", flush=True)

    print("   C2 fuzzy headword ...", flush=True)
    c2 = run_c2()
    print(f"   C2 {'PASS' if c2['PASS'] else 'FAIL'}: exact {c2['exact']}, "
          f"refused {c2['refused']}, wrong {c2['wrong']} "
          f"(bar 0 wrong)", flush=True)

    overall = c0["PASS"] and c1["PASS"] and c2["PASS"]
    elapsed = time.perf_counter() - t_start

    result = {
        "gate": "C0-C2",
        "namespace": "goal_gates",
        "spec": "derivation.md section 11 (pre-registered 2026-10-11)",
        "date": "2026-10-11",
        "C0": c0,
        "C1": c1,
        "C2": c2,
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {
            "python": sys.version.split()[0],
            "torch": torch.__version__,
            "numpy": np.__version__,
            "D": D,
        },
    }

    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    ledger = os.path.join(RESULTS, "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["C0"] = c0
    led["goal_gates"]["C1"] = c1
    led["goal_gates"]["C2"] = c2
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    print(f"\nC0-C2 {'PASS' if overall else 'FAIL'} - "
          f"C0 {c0['ratio']:.1f}x (>= {C0_RATIO_BAR}) · "
          f"C1 top1@20% {c1['top1_at_20pct']:.4f} false-accept {c1['false_accepts']} · "
          f"C2 wrong {c2['wrong']}")
    print(f"wrote {RESULT_PATH} and ledger goal_gates.{{C0,C1,C2}} in {elapsed:.1f}s")
    return 0 if overall else 1


# --------------------------------------------------------------------- smoke

def smoke() -> int:
    """Seconds: exercise every C0/C1/C2 mechanism on a small population."""
    ensure_dirs()
    print("== C0-C2 smoke ==", flush=True)
    c0 = run_c0(smoke=True)
    print(f"   C0 ratio {c0['ratio']:.1f}x, related>unrelated "
          f"{c0['related']['mean'] > c0['unrelated']['mean']}", flush=True)
    c1 = run_c1(smoke=True)
    print(f"   C1 top1@20% {c1['top1_at_20pct']:.3f}, false accepts "
          f"{c1['false_accepts']}, margin min-sig "
          f"{c1['margin']['min_true_signal_cos_at_20pct']:.3f} > max-null "
          f"{c1['margin']['max_null_cos']:.3f}", flush=True)
    c2 = run_c2(smoke=True)
    print(f"   C2 exact {c2['exact']}, refused {c2['refused']}, wrong {c2['wrong']}",
          flush=True)

    ok = (c0["related"]["mean"] > c0["unrelated"]["mean"]
          and c1["top1_at_20pct"] is not None
          and c1["margin"]["min_true_signal_cos_at_20pct"]
              > c1["margin"]["max_null_cos"]
          and c2["wrong"] == 0)
    print(f"   smoke {'OK' if ok else 'BROKEN'}", flush=True)
    return 0 if ok else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    sys.exit(main())
