"""G-R4 — real-word composition, the goal.md section 6 analogue.

The bars are pre-registered in TRAINING.md section 4 (2026-10-08, frozen
BEFORE this file exists). This docstring repeats them for the runner's own
readers and freezes the implementation choices that table leaves open,
before this runner first runs:

  bars    PASS <=>
            >= 90% of composed queries EXACT          (goal.md 6's number)
          AND wrong == 0                              (standing law)
          AND >= +10.0 points over EACH control       (C1 and C2)
          pooled over seeds 1-3; per-seed table published.
          The dual-control bar is deliberately stricter than goal.md's
          "or": section 6 claims binding OVER bundling, so both claims are
          tested.  C2 within 10 points of the bound arm = falsification
          goal.md section 6.3 territory, recorded as measured.

  query   Q(w) = core(w), compiled exactly as protocol A from word w's
          full in-vocab edge set — the phrase IS the edge set, order-free
          by the BAG law.  Population: every word of the seed's K = 1,024
          vocabulary with >= 1 in-vocab-target edge, seeds 1-3, full
          population, never sampled.

  readback per constituent edge t: probe = role(w,t) x core(w) (R-DEF),
          scored against G-R1's union codebook (2,048 rows), z* = 5.0 —
          the same representation as G-R1, so the same bar, carried with
          section 5's rationale (asserted from G-R1's own result file).

  verdict exact-or-refuse at the QUERY level:
            exact    every constituent accepted (z >= z*) with winner =
                     its in-vocab target
            refused  >= 1 refused, none accepted-wrong
            wrong    >= 1 accepted wrong winner
          Implementation, frozen here: a constituent whose core came out
          empty has no probe row and counts as REFUSED — a query can never
          pass vacuously (the neutral default is refusal, derivation.md
          1.1).  Same path covers control C1 when pi(w) has no in-vocab
          edges at all (sourceless core -> refused, published count).

  C1      shuffled definition: deterministic derangement pi of the seed's
          vocabulary — rng = default_rng(7000 + seed), fixed points
          eliminated by full reshuffle until none remain (algorithm
          frozen, not just the seed) — core_ctrl(w) compiled by protocol A from pi(w)'s edges with
          pi(w)'s OWN roles, then probed with w's real roles and judged
          against w's real targets.  Breaks the (word -> definition)
          graph; keeps the token multiset.

  C2      unbound bundle: core = ternarize(sum F_t, ceil(m/4)) with no
          roles; ONE cleanup row per word (direct probe = the core, no
          role unbind), and that single (winner, z) is judged against
          every constituent of the word.  Same z*, same query fold.

  pooling rates pooled over queries across the 3 seeds; deltas computed
          on pooled rates; per-seed rows and constituents-per-query
          distribution published.  ms/query = arm wall time (build +
          score + fold) / queries — reported, not judged (no timing bar).

  cross   the main arm IS G-R1's K = 1,024 probe set (shared _in_edges,
  check   shared builder math, shared scorer).  After every seed's main
          arm, probe-level (accepted AND winner-is-target) counts must
          equal G-R1's published K = 1024 integers EXACTLY — row counts
          and correct counts — read from results/gr1_codebook.json.  Any
          mismatch raises: disagreement means THIS runner is wrong, not
          the record, and no gate result is written from a wrong runner.
          Disclosed as an integrity check, not a bar.

  device  probes scored by G-R1's score_probes (GPU full/blocks with CPU
          fallback, CUBLAS deterministic).  Atoms always generated on the
          CPU (E1 digest law): SHA-256 -> seed -> generator, CUDA RNG
          must never touch an atom.

Run:
  .venv/Scripts/python.exe experiments/gr4_composition.py --smoke   # <1 min
  .venv/Scripts/python.exe experiments/gr4_composition.py           # ~5 min
      (edge load dominates; ~900 probes/seed/arm, all in RAM — no
      memmaps needed at K = 1,024.)

House pattern: main() writes results/gr4_composition.json, updates the
ledger under goal_gates.G-R4, prints, exits 0 on PASS / 1 on FAIL.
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

import numpy as np  # noqa: E402

from paths import LEDGER, RESULTS, ensure_dirs  # noqa: E402
from gr1_codebook import (  # noqa: E402
    D, PRIM_ROWS, load_edges, sample_vocab, build_codebook_i8,
    ternarize, row_z, score_probes, _in_edges, _close_mm,
    build_probes, PROBES_PATH, SCORES_PATH,
)

import clay  # noqa: E402

K_WORDS = 1024                       # G-R1's K* operating point
SEEDS = (1, 2, 3)
Z_STAR = 5.0                         # G-R1's calibration, asserted below
EXACT_BAR = 0.90                     # goal.md 6
DELTA_BAR = 0.10                     # +10 points over EACH control
DERANGE_OFFSET = 7000                # rng seed 7000 + seed (frozen)
ARMS = ("main", "ctrl", "unbound")


# ----------------------------------------------------------------- atoms
_ROLE_CACHE: dict = {}
_CORE_CACHE: dict = {}


def role_atom(wid: str, used: str) -> np.ndarray:
    """sign-int8 role(w,t) = atom(f"{wid}:{used}"), memoized (protocol A)."""
    key = (wid, used)
    a = _ROLE_CACHE.get(key)
    if a is None:
        a = np.sign(clay.atom(f"{wid}:{used}").numpy()).astype(np.int8)
        _ROLE_CACHE[key] = a
    return a


def compile_core(src_wid: str, edges: dict, vocab_pos: dict,
                 cb_i8: np.ndarray) -> np.ndarray | None:
    """Protocol-A core from src_wid's in-vocab edges; None if it has none."""
    key = ("bound", src_wid)
    if key in _CORE_CACHE:
        return _CORE_CACHE[key]
    in_e, _ = _in_edges(src_wid, edges, vocab_pos)
    core = None
    if in_e:
        bundle = np.zeros(D, dtype=np.int16)
        for used, cols in in_e:
            role = role_atom(src_wid, used)
            f_sum = cb_i8[:, cols].sum(axis=1, dtype=np.int16)
            bundle += role.astype(np.int16) * f_sum
        core = ternarize(bundle, len(in_e))
    _CORE_CACHE[key] = core
    return core


def compile_core_ub(src_wid: str, edges: dict, vocab_pos: dict,
                    cb_i8: np.ndarray) -> np.ndarray | None:
    """C2 core: roleless bundle, ternarized at ceil(m/4); None if no edges."""
    key = ("ub", src_wid)
    if key in _CORE_CACHE:
        return _CORE_CACHE[key]
    in_e, _ = _in_edges(src_wid, edges, vocab_pos)
    core = None
    if in_e:
        bundle = np.zeros(D, dtype=np.int16)
        for _used, cols in in_e:
            bundle += cb_i8[:, cols].sum(axis=1, dtype=np.int16)
        core = ternarize(bundle, len(in_e))
    _CORE_CACHE[key] = core
    return core


# ------------------------------------------------------------- derangement
def derangement(n: int, seed: int) -> np.ndarray:
    """Deterministic fixed-point-free permutation (algorithm frozen).

    Fixed points are eliminated by reshuffling the WHOLE array until none
    remain — re-permuting only the fixed subset can stall when a single
    fixed point survives (a 1-element permutation is itself).  Expected
    tries ~e; deterministic given the seed either way.
    """
    rng = np.random.default_rng(DERANGE_OFFSET + seed)
    perm = rng.permutation(n)
    while (perm == np.arange(n)).any():
        perm = rng.permutation(n)
    return perm


# ------------------------------------------------------------------ queries
def build_queries(word_ids: list, edges: dict, vocab_pos: dict) -> tuple:
    """Population = words with >= 1 in-vocab-target edge; full, in order."""
    queries = []
    counts = {"population_words": 0, "words_no_in_vocab_edge": 0,
              "edges_out_of_vocab": 0, "constituents": 0}
    for wid in word_ids:
        in_e, out = _in_edges(wid, edges, vocab_pos)
        counts["edges_out_of_vocab"] += out
        if not in_e:
            counts["words_no_in_vocab_edge"] += 1
            continue
        queries.append({"wid": wid,
                        "constituents": [{"used": u, "targets": list(c)}
                                         for u, c in in_e]})
        counts["constituents"] += len(in_e)
    counts["population_words"] = len(queries)
    return queries, counts


def build_arm(mode: str, queries: list, vocab_ids: list, vocab_pos: dict,
              edges: dict, cb_i8: np.ndarray, perm: np.ndarray) -> tuple:
    """(probes (n,D) int8 | None, targets per row, row_map, counts).

    row_map[qi][ci] = probe row index or None (empty/sourceless core ->
    that constituent scores nothing and folds to refused).
    """
    probes, targets, row_map = [], [], []
    counts = {"probes": 0, "empty_core_queries": 0}
    for qi, q in enumerate(queries):
        w = q["wid"]
        if mode == "main":
            core = compile_core(w, edges, vocab_pos, cb_i8)
        elif mode == "ctrl":
            src = vocab_ids[perm[vocab_pos[w]]]
            core = compile_core(src, edges, vocab_pos, cb_i8)
        else:  # unbound
            core = compile_core_ub(w, edges, vocab_pos, cb_i8)
        valid = core is not None and bool(core.any())
        if mode == "unbound":
            # ONE cleanup row per word; every constituent judged against it
            if valid:
                row = len(probes)
                probes.append(core)
                targets.append([t for c in q["constituents"]
                                for t in c["targets"]])
            else:
                row = None
            row_map.append([row] * len(q["constituents"]))
            if row is None:
                counts["empty_core_queries"] += 1
            continue
        rows = []
        for c in q["constituents"]:
            if not valid:
                rows.append(None)
                continue
            probe = (role_atom(w, c["used"]) * core).astype(np.int8)
            rows.append(len(probes))
            probes.append(probe)
            targets.append(c["targets"])
        row_map.append(rows)
        if not any(r is not None for r in rows):
            counts["empty_core_queries"] += 1
    counts["probes"] = len(probes)
    arr = np.stack(probes) if probes else None
    return arr, targets, row_map, counts


# ------------------------------------------------------------------ verdicts
def row_winners(scores, n: int) -> tuple:
    """(winners int, zs f64) per scored row; row_z is G-R1's exact math."""
    winners = np.empty(n, dtype=np.int64)
    zs = np.empty(n, dtype=np.float64)
    for i in range(n):
        s = scores[i]
        j = int(np.argmax(s))
        winners[i] = j
        zs[i] = row_z(s)[j]
    return winners, zs


def fold_query(vs: list) -> str:
    """Query-level exact-or-refuse (the frozen table's rule)."""
    if any(v == "wrong" for v in vs):
        return "wrong"
    if vs and all(v == "exact" for v in vs):
        return "exact"
    return "refused"


def fold_arm(queries: list, row_map: list, winners, zs) -> tuple:
    """(per-query verdicts, per-row correct flags for the cross-check)."""
    verdicts = []
    for qi, q in enumerate(queries):
        vs = []
        for ci, c in enumerate(q["constituents"]):
            r = row_map[qi][ci]
            if r is None:
                vs.append("refused")
                continue
            if zs[r] < Z_STAR:
                vs.append("refused")
            else:
                vs.append("exact" if winners[r] in c["targets"]
                          else "wrong")
        verdicts.append(fold_query(vs))
    return verdicts


def row_correct(targets: list, winners, zs) -> int:
    """Probe-level (accepted AND winner-is-target) count — G-R1 semantics."""
    return sum(1 for r in range(len(targets))
               if zs[r] >= Z_STAR and int(winners[r]) in targets[r])


# ------------------------------------------------------------------ cross-check
def g1_expected() -> dict:
    """G-R1's published K=1,024 per-seed probe counts + correct integers."""
    with open(os.path.join(RESULTS, "gr1_codebook.json"),
              encoding="utf-8") as fh:
        g1 = json.load(fh)
    if g1["calibration"]["z_star"] != Z_STAR:
        raise RuntimeError(
            f"G-R1 z* is {g1['calibration']['z_star']}, runner assumes "
            f"{Z_STAR}: the record moved, not this runner")
    out = {}
    for p in g1["K_points"]:
        if p["K"] == K_WORDS:
            probes = p["verdict"]["probes"]
            top1 = p["verdict"]["top1"]
            out[p["seed"]] = {"probes": probes,
                              "correct": int(round(top1 * probes))}
    if sorted(out) != list(SEEDS):
        raise RuntimeError(f"G-R1 K={K_WORDS} points missing: {sorted(out)}")
    return out


def cross_check(seed: int, expected: dict, n_rows: int,
                correct: int) -> dict:
    exp = expected[seed]
    if n_rows != exp["probes"] or correct != exp["correct"]:
        raise RuntimeError(
            f"G-R1 cross-check FAILED at seed {seed}: probes "
            f"{n_rows} vs published {exp['probes']}, correct {correct} "
            f"vs published {exp['correct']} — this runner is wrong, "
            "no gate result may be written")
    return {"seed": seed, "probes": n_rows, "correct": correct,
            "match": True}


# --------------------------------------------------------------------- run
def run() -> dict:
    ensure_dirs()
    t0 = time.time()
    print("== G-R4: load edges (G-R0/G-R1 path) ==", flush=True)
    edges, estats = load_edges()
    expected = g1_expected()
    print(f"   {len(edges)} words; G-R1 K={K_WORDS} cross-check targets "
          "loaded", flush=True)

    env = {"python": sys.version.split()[0], "numpy": np.__version__,
           "atoms_generated_on": "cpu (E1 digest law)"}
    import torch
    env["torch"] = torch.__version__
    env["cuda"] = torch.cuda.is_available()
    env["gpu"] = (torch.cuda.get_device_name(0)
                  if torch.cuda.is_available() else None)

    word_ids_all = list(edges)
    per_seed, cross, pop_rows = [], [], []
    for seed in SEEDS:
        vocab = sample_vocab(len(word_ids_all), K_WORDS, seed)
        word_ids = [word_ids_all[i] for i in vocab]
        vocab_pos = {w: j for j, w in enumerate(word_ids)}
        cb_i8 = build_codebook_i8(word_ids)
        perm = derangement(len(word_ids), seed)
        queries, qcounts = build_queries(word_ids, edges, vocab_pos)
        if not queries:
            raise RuntimeError("zero-instance gate — nothing to measure")
        pop_rows.append({"seed": seed, **qcounts})
        print(f"   seed {seed}: {qcounts['population_words']} queries, "
              f"{qcounts['constituents']} constituents", flush=True)

        seed_cross = None
        for arm in ARMS:
            t_arm = time.perf_counter()
            probes, targets, row_map, bcounts = build_arm(
                arm, queries, word_ids, vocab_pos, edges, cb_i8, perm)
            n_rows = 0 if probes is None else probes.shape[0]
            if n_rows:
                scores, dev, strat = score_probes(probes, cb_i8)
                winners, zs = row_winners(scores, n_rows)
                _close_mm(scores)
                del scores
                try:
                    os.remove(SCORES_PATH)
                except OSError:
                    pass
            else:
                winners = np.zeros(0, dtype=np.int64)
                zs = np.zeros(0, dtype=np.float64)
                dev, strat = "none", "none"
            verdicts = fold_arm(queries, row_map, winners, zs)
            if arm == "main":
                seed_cross = cross_check(
                    seed, expected, n_rows, row_correct(targets, winners, zs))
            secs = time.perf_counter() - t_arm
            tally = {v: verdicts.count(v)
                     for v in ("exact", "refused", "wrong")}
            per_seed.append({
                "seed": seed, "arm": arm,
                "queries": len(queries), **tally,
                "exact_rate": round(tally["exact"] / len(queries), 6),
                "probes": n_rows,
                "empty_core_queries": bcounts["empty_core_queries"],
                "seconds": round(secs, 2),
                "ms_per_query": round(secs * 1e3 / len(queries), 2),
                "scoring_device": dev, "scoring_strategy": strat,
            })
            print(f"     arm {arm:<8} probes {n_rows:>5}  "
                  f"exact {tally['exact']:>4} refused {tally['refused']:>4} "
                  f"wrong {tally['wrong']:>3}  {dev}/{strat}", flush=True)
            del probes
        cross.append(seed_cross)
        dist = {}
        for q in queries:
            m = str(len(q["constituents"]))
            dist[m] = dist.get(m, 0) + 1
        pop_rows[-1]["constituents_distribution"] = dict(
            sorted(dist.items(), key=lambda kv: int(kv[0])))
        del cb_i8
        _CORE_CACHE.clear()      # cores hold a D x k view's sums only, but
        _ROLE_CACHE.clear()      # keep RAM flat across seeds anyway

    # ---- pooled verdicts -------------------------------------------------
    pooled = {}
    for arm in ARMS:
        rows = [p for p in per_seed if p["arm"] == arm]
        agg = {k: sum(p[k] for p in rows)
               for k in ("queries", "exact", "refused", "wrong")}
        agg["exact_rate"] = round(agg["exact"] / agg["queries"], 6)
        agg["ms_per_query"] = round(
            sum(p["seconds"] for p in rows) * 1e3 / agg["queries"], 2)
        pooled[arm] = agg
    d1 = round((pooled["main"]["exact_rate"]
                - pooled["ctrl"]["exact_rate"]) * 100, 2)
    d2 = round((pooled["main"]["exact_rate"]
                - pooled["unbound"]["exact_rate"]) * 100, 2)

    checks = {
        "main_ge_90": pooled["main"]["exact_rate"] >= EXACT_BAR,
        "wrong_zero": pooled["main"]["wrong"] == 0,
        "delta_c1_ge_10": d1 >= DELTA_BAR * 100,
        "delta_c2_ge_10": d2 >= DELTA_BAR * 100,
    }
    passed = all(checks.values())

    pooled_dist: dict = {}
    for r in pop_rows:
        for m, n in r["constituents_distribution"].items():
            pooled_dist[m] = pooled_dist.get(m, 0) + n

    result = {
        "gate": "G-R4",
        "namespace": "goal_gates",
        "date": "2026-10-08",
        "question": ("does a composed real-word query read every "
                     "constituent back against the codebook, above a "
                     "broken-graph AND an unbound control?"),
        "bars": {
            "queries_exact": EXACT_BAR,
            "wrong": 0,
            "delta_points_each_control": DELTA_BAR * 100,
            "z": Z_STAR,
            "controls": ["C1_shuffled_definition", "C2_unbound_bundle"],
            "note": ("dual-control bar stricter than goal.md's 'or' — "
                     "pre-registered 2026-10-08 in TRAINING section 4"),
        },
        "protocol": {
            "reading": "constituent readback (pre-registered decision)",
            "query": ("core(w) compiled by protocol A from w's full "
                      "in-vocab edge set; phrase IS the edge set"),
            "readback": "probe = role(w,t) x core(w), R-DEF, union codebook",
            "verdict": "exact-or-refuse at the query level",
            "K": K_WORDS, "seeds": list(SEEDS),
            "codebook_rows": PRIM_ROWS + K_WORDS,
            "derangement": (f"rng default_rng({DERANGE_OFFSET}+seed), "
                            "full reshuffle until no fixed points remain"),
            "unbound": ("one cleanup row per word; single (winner,z) "
                        "judged against every constituent"),
            "population": ("every K=1,024 word with >=1 in-vocab-target "
                           "edge; full, never sampled"),
            "pooling": "rates pooled over queries across seeds",
        },
        "environment": env,
        "per_seed": per_seed,
        "pooled": pooled,
        "deltas_points": {"main_minus_C1": d1, "main_minus_C2": d2},
        "population": pop_rows,
        "constituents_per_query_pooled": dict(
            sorted(pooled_dist.items(), key=lambda kv: int(kv[0]))),
        "checks": checks,
        "g1_cross_check": {"z_star": Z_STAR, "per_seed": cross},
        "edge_stats": estats,
        "seconds_total": round(time.time() - t0, 1),
        "PASS": passed,
    }
    return result


# ---------------------------------------------------------------- printing
def _print(r: dict) -> None:
    print("\n== G-R4 composition - "
          f"{r['environment'].get('gpu') or 'CPU'} ==")
    print(f"   z* = {r['bars']['z']}, K = {r['protocol']['K']}, "
          f"seeds {r['protocol']['seeds']}, pooled "
          f"{r['pooled']['main']['queries']} queries")
    print(f"   {'arm':<10} {'queries':>8} {'exact':>7} {'refused':>8} "
          f"{'wrong':>6} {'exact%':>8} {'ms/q':>7}")
    labels = {"main": "main", "ctrl": "C1 shuffled", "unbound": "C2 unbound"}
    for arm in ARMS:
        a = r["pooled"][arm]
        print(f"   {labels[arm]:<10} {a['queries']:>8} {a['exact']:>7} "
              f"{a['refused']:>8} {a['wrong']:>6} "
              f"{100 * a['exact_rate']:>7.2f}% {a['ms_per_query']:>7}")
    d = r["deltas_points"]
    print(f"   deltas: main - C1 = {d['main_minus_C1']:+.2f} pts, "
          f"main - C2 = {d['main_minus_C2']:+.2f} pts "
          f"(bar +{r['bars']['delta_points_each_control']:.0f} each)")
    ck = r["checks"]
    print(f"   checks: exact>=90% {ck['main_ge_90']} - wrong==0 "
          f"{ck['wrong_zero']} - dC1 {ck['delta_c1_ge_10']} - dC2 "
          f"{ck['delta_c2_ge_10']}")
    x = r["g1_cross_check"]["per_seed"]
    print("   G-R1 K=1024 cross-check: "
          + ", ".join(f"seed{c['seed']}:{c['probes']}p/"
                      f"{c['correct']}c {'OK' if c['match'] else 'MISMATCH'}"
                      for c in x))
    print(f"   constituents/query: "
          + ", ".join(f"{m}:{n}" for m, n in
                      r["constituents_per_query_pooled"].items()))
    print(f"   -> {'PASS' if r['PASS'] else 'FAIL'}")


# -------------------------------------------------------------------- smoke
def smoke() -> bool:
    print("--- smoke: gr4_composition plumbing ---")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        mark = "PASS" if cond else "FAIL"
        print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
        ok = ok and bool(cond)
        return bool(cond)

    vocab_ids = [f"EN-W-N-{i:06d}" for i in range(1, 5)]
    edges = {
        "EN-W-N-000001": [("lem1", ["EN-W-N-000002"]),
                          ("lem2", ["EN-W-N-000003"])],
        "EN-W-N-000002": [("lem1", ["EN-W-N-000004"])],
        "EN-W-N-000003": [("lem3", ["EN-W-N-000002", "EN-W-N-000004"]),
                          ("lem4", [])],
        "EN-W-N-000004": [("lem5", ["EN-W-N-000009"])],  # out-of-vocab only
    }
    vocab_pos = {w: j for j, w in enumerate(vocab_ids)}
    cb_i8 = build_codebook_i8(vocab_ids)

    # population: word 4 has no in-vocab edge -> excluded
    queries, qc = build_queries(vocab_ids, edges, vocab_pos)
    check("population = words with >=1 in-vocab edge",
          qc["population_words"] == 3 and qc["words_no_in_vocab_edge"] == 1
          and qc["constituents"] == 4, str(qc))

    # m = 1 identity: probe == the target's codebook column, byte for byte
    probes, targets, row_map, bc = build_arm(
        "main", queries, vocab_ids, vocab_pos, edges, cb_i8,
        derangement(4, 1))
    check("main arm probe count = constituents", bc["probes"] == 4,
          str(bc))
    col = PRIM_ROWS + vocab_pos["EN-W-N-000004"]
    r_word2 = row_map[1][0]
    check("m=1 probe is the exact target column",
          r_word2 is not None
          and np.array_equal(probes[r_word2], cb_i8[:, col]))
    r_word3 = row_map[2][0]
    expect3 = np.sign(cb_i8[:, PRIM_ROWS + vocab_pos["EN-W-N-000002"]]
                      .astype(np.int16)
                      + cb_i8[:, PRIM_ROWS + vocab_pos["EN-W-N-000004"]]
                      .astype(np.int16)).astype(np.int8)
    check("multi-sense probe = sign(F_sum), hand identity",
          r_word3 is not None and np.array_equal(probes[r_word3], expect3))

    # byte-equal to G-R1's builder on the same fixture
    g1p, g1n, g1t, g1c = build_probes(vocab_ids, edges, cb_i8, vocab_pos)
    try:
        same = (g1n == bc["probes"]
                and np.array_equal(np.array(g1p[:g1n]), probes)
                and g1t == targets)
        check("main arm byte-equal to G-R1 build_probes", same,
              f"g1 {g1n} vs mine {bc['probes']}")
    finally:
        _close_mm(g1p)
        try:
            os.remove(PROBES_PATH)
        except OSError:
            pass

    # C1: pi maps word3 -> word4 (no in-vocab edges) -> sourceless core
    pi = np.roll(np.arange(4), -1)   # [1,2,3,0]: pi[vocab_pos[w3]] = 3
    cp, ct, cm, cc = build_arm("ctrl", queries, vocab_ids, vocab_pos,
                               edges, cb_i8, pi)
    check("ctrl sourceless core -> row None -> refused row",
          cm[2][0] is None and cc["empty_core_queries"] == 1, str(cm))
    check("ctrl probes differ from main (graph actually broken)",
          cp is not None and not np.array_equal(cp, probes))

    # C2: one row per word; m=1 word's row is its column
    up, ut, um, uc = build_arm("unbound", queries, vocab_ids, vocab_pos,
                               edges, cb_i8, pi)
    check("unbound: one row per query",
          uc["probes"] == 3 and all(len({r for r in rows}) == 1
                                    for rows in um), str(uc))
    check("unbound m=1 row is the exact target column",
          um[1][0] is not None
          and np.array_equal(up[um[1][0]], cb_i8[:, col]))

    # scoring: real device, finite, winner identity on the clean fixture
    scores, dev, strat = score_probes(probes, cb_i8)
    try:
        winners, zs = row_winners(scores, probes.shape[0])
        check("scoring returns finite z", np.isfinite(zs).all(),
              f"{dev}/{strat}")
        check("m=1 row wins its own column with z >= 5",
              int(winners[r_word2]) == col and zs[r_word2] >= Z_STAR,
              f"z={zs[r_word2]:.2f}")
        verdicts = fold_arm(queries, row_map, winners, zs)
        check("fixture main arm folds to all exact",
              verdicts == ["exact", "exact", "exact"], str(verdicts))
        correct = row_correct(targets, winners, zs)
        check("row_correct counts accepted winners only",
              correct == 4, str(correct))
    finally:
        _close_mm(scores)
        del scores
        try:
            os.remove(SCORES_PATH)
        except OSError:
            pass

    # fold rules, hand cases
    check("fold: all exact -> exact",
          fold_query(["exact", "exact"]) == "exact")
    check("fold: one refused -> refused",
          fold_query(["exact", "refused"]) == "refused")
    check("fold: any wrong -> wrong",
          fold_query(["wrong", "refused"]) == "wrong")
    check("fold: single refused -> refused",
          fold_query(["refused"]) == "refused")

    # derangement properties
    d = derangement(64, 2)
    check("derangement: permutation with no fixed points",
          sorted(d.tolist()) == list(range(64))
          and not (d == np.arange(64)).any())
    check("derangement: deterministic per seed, differs across seeds",
          np.array_equal(d, derangement(64, 2))
          and not np.array_equal(d, derangement(64, 3)))

    # zero-instance guard
    check("zero-instance guard", _guard_fires(edges, vocab_pos))

    # printer survives a FAIL-shaped synthetic result
    synth = {"environment": {"gpu": "synthetic GPU"},
             "bars": {"z": 5.0, "delta_points_each_control": 10},
             "protocol": {"K": 1024, "seeds": [1, 2, 3]},
             "pooled": {a: {"queries": 10, "exact": 5, "refused": 4,
                            "wrong": 1, "exact_rate": 0.5,
                            "ms_per_query": 1.0}
                        for a in ARMS},
             "deltas_points": {"main_minus_C1": -5.0,
                               "main_minus_C2": 1.5},
             "checks": {"main_ge_90": False, "wrong_zero": False,
                        "delta_c1_ge_10": False, "delta_c2_ge_10": False},
             "g1_cross_check": {"per_seed": [
                 {"seed": 1, "probes": 748, "correct": 731, "match": True}]},
             "constituents_per_query_pooled": {"1": 3, "2": 7},
             "PASS": False}
    try:
        _print(synth)
        check("printer survives FAIL-shaped input", True)
    except Exception as exc:
        check("printer survives FAIL-shaped input", False, repr(exc))
    return ok


def _guard_fires(edges: dict, vocab_pos: dict) -> bool:
    """build_queries over an empty word list must yield zero population."""
    queries, counts = build_queries([], edges, vocab_pos)
    return queries == [] and counts["population_words"] == 0


def main() -> int:
    result = run()
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    ledger.setdefault("goal_gates", {})["G-R4"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(os.path.join(RESULTS, "gr4_composition.json"), "w",
              encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    _print(result)
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())
