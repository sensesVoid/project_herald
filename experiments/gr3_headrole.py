"""G-R3 — head-role upgrade (R-CTX), from the frozen table in TRAINING.md section 4.

The table is pre-registered 2026-10-08 (commit 4a26da0), BEFORE this file
existed.  It freezes the gate; this docstring repeats its bars and freezes
the implementation choices the table leaves open — also before this runner
first runs:

  bars    PASS <=> delta = top1(R-CTX) - top1(R-DEF) >= +5.0 points,
                  pooled over seeds 1-3
          AND wrong == 0 in BOTH arms (standing law: wrong = accepted with
              a non-target winner; refusals are NOT wrongs)
          Per-seed delta published.  Fail => R-CTX dropped, the negative
          result recorded — both outcomes are results (gate text).
          z* = 5.0 both arms, carried from G-R1 (intra-representation
          carry, argued in the table: the compiled probe and the dot/D
          decode are unchanged; role choice changes what is bound, not the
          decode scale).

  arms    R-DEF  role = atom(f"{w}:{t}")   G-R1's scheme, computed FRESH
                                          here (paired, identical data)
          R-CTX  role = atom(f"ctx:{h}")   h = head of t's clause
          Protocol A has exactly two role slots — the bundle sum that
          compiles core(w), and the probe's role — and "the role scheme is
          the ONLY variable" is implemented as: each arm's scheme fills
          BOTH slots, everything else byte-identical across arms.  (A mixed
          reading — an R-CTX probe unbinding an R-DEF core — is not
          "protocol A ... under each arm's scheme" and could not unbind
          anything; frozen here so the choice cannot drift after data.)
          R-DEF must therefore reproduce G-R1's probes byte for byte.

  head    gloss split at literal , ; : —  (comma, semicolon, colon, U+2014
          em dash) BEFORE tokenization; head of a clause = its LAST token
          surviving G-R0's frozen stop test (lowercase in PRONOUNS union
          DETERMINERS, or tok.isdigit() — the P/D/# lists, the exact test
          load_edges applies), written into the atom LOWERCASED (the stop
          test is case-folded and cross-word sharing is R-CTX's whole
          point, so "Animal" and "animal" must be one head).  Head is a
          property of gloss position, decided BEFORE resolution: it never
          looks at whether a token resolved.  All four split characters
          sit outside the token regex, so concatenated clause tokens equal
          gr1._tokens(gloss) exactly — the loader asserts this per word,
          so the split cannot reorder or drop an edge.
          Frozen-table fallback, implemented literally: a clause whose
          tokens are ALL stop names h = the word's own ID.  For readers:
          such a clause contributes no edges (an edge token is itself
          non-stop), so the fallback never names a real probe role — it is
          kept because the table froze it.

  load    G-R1's operating point: K = 1,024 (K*), seeds 1, 2, 3, same
          nested-prefix permutations (sample_vocab), union codebook
          2,048 rows.  Full eligible population per arm, never sampled.
          Eligibility is G-R1's own rule applied per arm: a word whose
          core ternarizes to all-zero is dropped with its edges and the
          count is published.  Arms share vocab/edges/codebook/targets
          byte-identically (asserted) — probe counts can differ only
          through core_empty, published per arm.

  cross   R-DEF arm: (a) probe rows byte-compared against
          gr1.build_probes on the same seed's data, AND (b) probe/correct
          integers asserted against results/gr1_codebook.json's published
          K = 1,024 points (read from the file, not copied here) — any
          mismatch RAISES before a verdict is written: disagreement means
          THIS runner is wrong, not the record.  z* = 5.0 is asserted
          from that same file.  Disclosed as an integrity check, not a
          bar.

  metric  G-R1's exact top-1 semantics: accepted = z >= z*, correct =
          accepted AND winner in the edge's in-vocab targets, refusals
          count against; wrong = accepted AND winner not a target.

  disclosures (carried from the table, not added after data)
          single-clause note: clause-shared roles mean every edge of a
          single-clause word probes identically, so non-dominant
          constituents can pass only if cleanup names them — that is
          exactly what the +-5 points measures.  The extractor is a
          heuristic (no parser in this repo); a negative result indicts it
          as much as R-CTX.

Run:
  .venv/Scripts/python.exe experiments/gr3_headrole.py --smoke   # <1 min
  .venv/Scripts/python.exe experiments/gr3_headrole.py           # ~2-4 min
      (two full edge loads + ~6 scorings of ~1k probes against 2,048
      rows; background it and read the log.)

House pattern: main() writes results/gr3_headrole.json, updates the ledger
under goal_gates.G-R3, prints, exits 0 on PASS / 1 on FAIL.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

from paths import LEDGER, RESULTS, ensure_dirs  # noqa: E402
from e0_registry import DETERMINERS, PRONOUNS, REGISTRY_PATH  # noqa: E402
from gr0_dictionary import load_definitions, resolve_token  # noqa: E402
from gr1_codebook import (  # noqa: E402
    D, PRIM_ROWS, load_edges, sample_vocab, build_codebook_i8, ternarize,
    score_probes, score_records, evaluate, _close_mm, _tokens,
    build_probes, PROBES_PATH, SCORES_PATH,
)

import clay  # noqa: E402  (imports torch — after the CUBLAS env var)

K_WORDS = 1024                       # G-R1's K* operating point (table)
SEEDS = (1, 2, 3)
Z_STAR = 5.0                         # G-R1's calibration, asserted below
DELTA_BAR = 5.0                      # pooled top-1 points, R-CTX minus R-DEF
WRONG_BAR = 0                        # standing law, both arms
ARMS = ("rdef", "rctx")

# Frozen clause split: literal , ; : — (U+2014 em dash).  All four sit
# outside gr1._tokens' regex, so no token can straddle a split.
CLAUSE_SPLIT_RE = re.compile(r"[,;:\u2014]")

# G-R0's frozen P/D/# stoplists — the exact test load_edges applies.
_STOP = set(PRONOUNS) | set(DETERMINERS)


# ------------------------------------------------------------ head extractor
def clause_heads(gloss: str, wid: str) -> list:
    """[(token, head)] for every token of gloss, in gr1._tokens order.

    Head = last non-stop token of the token's clause (frozen table);
    clause = split at literal , ; : — .  All-stop clause with >=1 token:
    head = wid (table: "the word's own ID").  Head lowercased into the
    atom.  Asserts the split-vs-whole-gloss token identity per call, so a
    split bug raises instead of silently reordering edges.
    """
    pairs = []
    for part in CLAUSE_SPLIT_RE.split(gloss):
        toks = _tokens(part)
        head = None
        for t in toks:
            low = t.lower()
            if low in _STOP or t.isdigit():
                continue
            head = low
        if head is None and toks:
            head = wid
        for t in toks:
            pairs.append((t, head))
    if [t for t, _ in pairs] != _tokens(gloss):
        raise RuntimeError(f"clause split reordered tokens for {wid}")
    return pairs


def load_edges_ctx(defs: dict | None = None,
                   lemma_index: dict | None = None) -> tuple:
    """(edges_ctx, edges_ref, stats).

    edges_ctx[wid] = [(used, targets, head), ...]  G-R1's edges + clause head
    edges_ref[wid] = [(used, targets), ...]        G-R1's edges, nothing else
    stats has EXACTLY gr1.load_edges' keys — run() asserts both dicts equal
    to gr1's own output, so this loader cannot drift from the record's edge
    definition (stop-class dropped first, then resolve tiers, truthy
    targets = edge).
    """
    if defs is None:
        defs = load_definitions()["defs"]
    if lemma_index is None:
        with open(REGISTRY_PATH, encoding="utf-8") as fh:
            lemma_index = json.load(fh)["lemma_index"]
    edges_ctx, edges_ref = {}, {}
    stats = {"tokens_resolved": 0, "tokens_stop": 0, "tokens_oov": 0}
    for wid, entry in defs.items():
        out_c, out_r = [], []
        for tok, head in clause_heads(entry["gloss"], wid):
            low = tok.lower()
            if low in _STOP or tok.isdigit():
                stats["tokens_stop"] += 1
                continue
            tier, targets, used = resolve_token(tok, lemma_index)
            if targets:
                out_c.append((used, targets, head))
                out_r.append((used, targets))
                stats["tokens_resolved"] += 1
            else:
                stats["tokens_oov"] += 1
        edges_ctx[wid] = out_c
        edges_ref[wid] = out_r
    return edges_ctx, edges_ref, stats


# ------------------------------------------------------------------- arms
_ROLE_CACHE: dict = {}


def role_atom(kind: str, wid: str, used: str, head: str | None) -> np.ndarray:
    """sign-int8 role under the arm's scheme, memoized.

    rdef  atom(f"{wid}:{used}")  (G-R1's role, section 2.1)
    rctx  atom(f"ctx:{head}")    (frozen table; the ctx: namespace keeps
                                  roles out of the codebook-row namespace —
                                  G-R2 measured shared-namespace cost)
    """
    key = (kind, wid, used, head)
    a = _ROLE_CACHE.get(key)
    if a is None:
        s = f"{wid}:{used}" if kind == "rdef" else f"ctx:{head}"
        a = np.sign(clay.atom(s).numpy()).astype(np.int8)
        _ROLE_CACHE[key] = a
    return a


def _in_edges_ctx(wid: str, edges_ctx: dict, vocab_pos: dict) -> tuple:
    """gr1._in_edges' exact semantics, carrying the head through: (in_e, out)."""
    in_e = []
    out = 0
    for used, sense_ids, head in edges_ctx.get(wid, ()):
        cols = [PRIM_ROWS + vocab_pos[s] for s in sense_ids if s in vocab_pos]
        if cols:
            in_e.append((used, cols, head))
        else:
            out += 1
    return in_e, out


def build_arm(kind: str, word_ids: list, edges_ctx: dict,
              cb_i8: np.ndarray, vocab_pos: dict) -> tuple:
    """(probes (n,D) int8 | None, targets, counts) — protocol A with the
    arm's scheme in BOTH role slots (bundle sum and probe), G-R1's builder
    math otherwise (int16 bundle, ternarize at ceil(m/4), no snap — A-9.1)."""
    counts = {"probes": 0, "edges_out_of_vocab": 0,
              "words_no_probe": 0, "core_empty": 0}
    probes, targets = [], []
    for wid in word_ids:
        in_e, out = _in_edges_ctx(wid, edges_ctx, vocab_pos)
        counts["edges_out_of_vocab"] += out
        if not in_e:
            counts["words_no_probe"] += 1
            continue
        bundle = np.zeros(D, dtype=np.int16)
        roles = []
        for used, cols, head in in_e:
            role = role_atom(kind, wid, used, head)
            roles.append(role)
            f_sum = cb_i8[:, cols].sum(axis=1, dtype=np.int16)
            bundle += role.astype(np.int16) * f_sum
        core = ternarize(bundle, len(in_e))
        if not core.any():
            counts["core_empty"] += 1
            continue
        for (used, cols, head), role in zip(in_e, roles):
            probes.append((role * core).astype(np.int8))  # ternary, no snap
            targets.append(cols)
    counts["probes"] = len(probes)
    arr = np.stack(probes) if probes else None
    return arr, targets, counts


# -------------------------------------------------------------- cross-check
def g1_expected() -> dict:
    """G-R1's published K=1,024 per-seed probe + correct integers (read)."""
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


def cross_check(seed: int, expected: dict, n_rows: int, correct: int,
                byte_equal: bool) -> dict:
    exp = expected[seed]
    if not byte_equal or n_rows != exp["probes"] or correct != exp["correct"]:
        raise RuntimeError(
            f"G-R1 cross-check FAILED at seed {seed}: probes {n_rows} vs "
            f"published {exp['probes']}, correct {correct} vs published "
            f"{exp['correct']}, byte-equal {byte_equal} — this runner is "
            "wrong, no gate result may be written")
    return {"seed": seed, "probes": n_rows, "correct": correct,
            "published_probes": exp["probes"],
            "published_correct": exp["correct"],
            "byte_equal_g1_builder": byte_equal, "match": True}


def g1_probe_bytes(word_ids: list, edges_g1: dict, cb_i8: np.ndarray,
                   vocab_pos: dict) -> tuple:
    """G-R1's own builder on this seed's data: (probes array, n, targets, counts)."""
    if os.path.exists(PROBES_PATH):       # crash leftover; may be locked
        try:
            os.remove(PROBES_PATH)
        except OSError:
            pass
    mm, n, targets, counts = build_probes(word_ids, edges_g1, cb_i8, vocab_pos)
    arr = np.array(mm[:n]) if n else np.zeros((0, D), dtype=np.int8)
    _close_mm(mm)
    try:
        os.remove(PROBES_PATH)
    except OSError:
        pass
    return arr, n, targets, counts


# ------------------------------------------------------------- verdict fold
def pool_and_judge(per_seed: list) -> dict:
    """Pooled per-arm top-1, delta points, per-seed delta, checks, passed."""
    pooled = {}
    for arm in ARMS:
        rows = [p for p in per_seed if p["arm"] == arm]
        agg = {k: sum(p[k] for p in rows)
               for k in ("probes", "correct", "refused", "wrong")}
        agg["top1"] = (agg["correct"] / agg["probes"]) if agg["probes"] else None
        pooled[arm] = agg

    def _delta(ctx, dfr):
        if ctx is None or dfr is None:
            return None
        return round((ctx - dfr) * 100, 2)

    delta = _delta(pooled["rctx"]["top1"], pooled["rdef"]["top1"])
    per_seed_delta = []
    for seed in SEEDS:
        rd = next((p for p in per_seed
                   if p["seed"] == seed and p["arm"] == "rdef"), None)
        rc = next((p for p in per_seed
                   if p["seed"] == seed and p["arm"] == "rctx"), None)
        d = _delta(rc["top1"], rd["top1"]) if rd and rc else None
        per_seed_delta.append({"seed": seed, "delta_points": d})
    checks = {
        "delta_ge_5": delta is not None and delta >= DELTA_BAR,
        "wrong_zero_rdef": pooled["rdef"]["wrong"] == WRONG_BAR,
        "wrong_zero_rctx": pooled["rctx"]["wrong"] == WRONG_BAR,
    }
    return {"pooled": pooled, "delta_points": delta,
            "per_seed_delta": per_seed_delta, "checks": checks,
            "passed": all(checks.values())}


def _zero_instance(pooled: dict) -> bool:
    return pooled["rdef"]["probes"] == 0 or pooled["rctx"]["probes"] == 0


# --------------------------------------------------------------------- run
def run() -> dict:
    ensure_dirs()
    t0 = time.time()
    print("== G-R3: load edges (clause-aware + G-R1 path) ==", flush=True)
    edges_ctx, edges_ref, cstats = load_edges_ctx()
    edges_g1, g1stats = load_edges()
    if edges_ref != edges_g1:
        raise RuntimeError(
            "clause-aware loader disagrees with gr1.load_edges edge-for-edge "
            "— this runner is wrong, no gate result may be written")
    if cstats != g1stats:
        raise RuntimeError(
            f"loader stats disagree with G-R1: {cstats} vs {g1stats}")
    expected = g1_expected()
    print(f"   {len(edges_ctx)} words; edge list + stats byte-equal to "
          f"G-R1's loader; K={K_WORDS} cross-check targets loaded",
          flush=True)

    env = {"python": sys.version.split()[0], "numpy": np.__version__,
           "atoms_generated_on": "cpu (E1 digest law)"}
    import torch
    env["torch"] = torch.__version__
    env["cuda"] = torch.cuda.is_available()
    env["gpu"] = (torch.cuda.get_device_name(0)
                  if torch.cuda.is_available() else None)

    word_ids_all = list(edges_ctx)
    per_seed, cross, pop_rows = [], [], []
    for seed in SEEDS:
        vocab = sample_vocab(len(word_ids_all), K_WORDS, seed)
        word_ids = [word_ids_all[i] for i in vocab]
        vocab_pos = {w: j for j, w in enumerate(word_ids)}
        cb_i8 = build_codebook_i8(word_ids)
        g1_arr, g1_n, g1_t, g1_c = g1_probe_bytes(
            word_ids, edges_g1, cb_i8, vocab_pos)
        seed_cross = None
        arm_counts: dict = {}
        for arm in ARMS:
            t_arm = time.perf_counter()
            probes, targets, bcounts = build_arm(
                arm, word_ids, edges_ctx, cb_i8, vocab_pos)
            n_rows = 0 if probes is None else int(probes.shape[0])
            byte_equal = None
            if arm == "rdef":
                byte_equal = (probes is not None and n_rows == g1_n
                              and np.array_equal(probes, g1_arr)
                              and targets == g1_t and bcounts == g1_c)
                del g1_arr
            if n_rows:
                scores, dev, strat = score_probes(probes, cb_i8)
                rec = score_records(scores, targets)
                _close_mm(scores)
                del scores
                try:
                    os.remove(SCORES_PATH)
                except OSError:
                    pass
            else:
                rec = {"z_winner": np.zeros(0, np.float32),
                       "winner_is_target": np.zeros(0, bool),
                       "z_nontarget_max": np.zeros(0, np.float32)}
                dev, strat = "none", "none"
            v = evaluate(rec, Z_STAR)
            for k in ("edges_out_of_vocab", "words_no_probe"):
                if k in arm_counts and bcounts[k] != arm_counts[k]:
                    raise RuntimeError(
                        f"arms are not paired at seed {seed}: {k} "
                        f"{bcounts[k]} vs {arm_counts[k]}")
                arm_counts.setdefault(k, bcounts[k])
            if arm == "rdef":
                seed_cross = cross_check(seed, expected, n_rows,
                                         v["correct"], byte_equal)
            secs = time.perf_counter() - t_arm
            per_seed.append({"seed": seed, "arm": arm, **v,
                             "core_empty": bcounts["core_empty"],
                             "seconds": round(secs, 2),
                             "scoring_device": dev,
                             "scoring_strategy": strat})
            print(f"   seed {seed} arm {arm:<4}  probes {n_rows:>5}  "
                  f"correct {v['correct']:>4} refused {v['refused']:>4} "
                  f"wrong {v['wrong']:>3}  {dev}/{strat}  {secs:.1f}s",
                  flush=True)
            del probes
        pop_rows.append({"seed": seed, "words_in_vocab": K_WORDS,
                         "words_no_probe": arm_counts["words_no_probe"],
                         "edges_out_of_vocab":
                             arm_counts["edges_out_of_vocab"]})
        cross.append(seed_cross)
        del cb_i8
        _ROLE_CACHE.clear()      # keep RAM flat across seeds

    verdict = pool_and_judge(per_seed)
    if _zero_instance(verdict["pooled"]):
        raise RuntimeError("zero-instance gate — nothing to measure")
    pooled, delta = verdict["pooled"], verdict["delta_points"]
    print(f"   pooled delta {delta:+.2f} pts "
          f"(bar +{DELTA_BAR:.1f}); wrong rdef "
          f"{pooled['rdef']['wrong']}, rctx {pooled['rctx']['wrong']}",
          flush=True)

    result = {
        "gate": "G-R3",
        "namespace": "goal_gates",
        "date": "2026-10-08",
        "question": ("does swapping R-DEF for clause-head R-CTX roles gain "
                     ">= +5.0 top-1 points at equal load?"),
        "bars": {"delta_points_pooled": DELTA_BAR, "wrong": WRONG_BAR,
                 "z": Z_STAR, "arms": ["R-DEF", "R-CTX"],
                 "note": ("frozen 2026-10-08 in TRAINING.md section 4 "
                          "before this runner existed; fail => R-CTX "
                          "dropped, negative recorded")},
        "protocol": {
            "K": K_WORDS, "seeds": list(SEEDS),
            "codebook_rows": PRIM_ROWS + K_WORDS,
            "roles": {"R-DEF": 'atom(f"{w}:{t}")',
                      "R-CTX": 'atom(f"ctx:{h}")'},
            "scheme_position": ("each arm's scheme fills BOTH role slots of "
                                "protocol A (bundle sum and probe); "
                                "everything else byte-identical across arms"),
            "core": "bundle = sum role ⊗ F_t over in-vocab edges; ternarize at ceil(m/4)",
            "probe": "role ⊗ core(w), ternary, no snap (A-9.1)",
            "metric": ("G-R1 exact top-1: accepted = z >= 5.0, correct = "
                       "accepted AND winner in targets, refusals count "
                       "against; full eligible population, never sampled"),
            "eligibility": ("per-arm G-R1 rule: word dropped if core empty "
                            "(published per arm)"),
            "clauses": ("split at literal , ; : — (U+2014); head = last "
                        "non-stop token (frozen P/D/#), lowercased; "
                        "all-stop clause -> word's own ID"),
            "head_is_pre_resolution": True,
            "carry": ("z*=5.0 carried from G-R1 (intra-representation, "
                      "argued in the table)"),
        },
        "environment": env,
        "loader": {"edge_list_equals_gr1_load_edges": True,
                   "stats_equals_gr1_load_edges": True, "stats": cstats},
        "per_seed": per_seed,
        "per_seed_delta": verdict["per_seed_delta"],
        "pooled": pooled,
        "delta_points": delta,
        "population": pop_rows,
        "checks": verdict["checks"],
        "g1_cross_check": {"z_star": Z_STAR, "per_seed": cross},
        "disclosures": [
            "single-clause note (frozen table): clause-shared roles make "
            "every edge of a single-clause word probe identically, so "
            "non-dominant constituents pass only if cleanup names them",
            "extractor is a heuristic (no parser); a negative result "
            "indicts it as much as R-CTX (frozen table)",
        ],
        "edge_stats": cstats,
        "seconds_total": round(time.time() - t0, 1),
        "PASS": verdict["passed"],
    }
    return result


# ---------------------------------------------------------------- printing
def _f(v, spec=".4f") -> str:
    return "—" if v is None else format(v, spec)


def _print(r: dict) -> None:
    print("\n== G-R3 head-role upgrade - "
          f"{r['environment'].get('gpu') or 'CPU'} ==")
    print(f"   z* = {r['bars']['z']}, K = {r['protocol']['K']}, "
          f"seeds {r['protocol']['seeds']}")
    print(f"   {'seed':>4} {'arm':<5} {'probes':>7} {'correct':>8} "
          f"{'refused':>8} {'wrong':>6} {'top1':>8} {'sec':>6}")
    for row in r["per_seed"]:
        print(f"   {row['seed']:>4} {row['arm']:<5} {row['probes']:>7} "
              f"{row['correct']:>8} {row['refused']:>8} {row['wrong']:>6} "
              f"{_f(row['top1']):>8} {row['seconds']:>6}")
    p, d = r["pooled"], r["delta_points"]
    print(f"   pooled: R-DEF {p['rdef']['correct']}/{p['rdef']['probes']} "
          f"({_f(p['rdef']['top1'], '.2%')})   R-CTX "
          f"{p['rctx']['correct']}/{p['rctx']['probes']} "
          f"({_f(p['rctx']['top1'], '.2%')})")
    print(f"   delta (pooled): {_f(d, '+.2f')} pts "
          f"(bar +{r['bars']['delta_points_pooled']:.1f})")
    print("   per-seed delta: " + ", ".join(
        f"s{x['seed']} {_f(x['delta_points'], '+.2f')}"
        for x in r["per_seed_delta"]))
    ck = r["checks"]
    print(f"   checks: delta>=+5 {ck['delta_ge_5']} - wrong0 R-DEF "
          f"{ck['wrong_zero_rdef']} - wrong0 R-CTX {ck['wrong_zero_rctx']}")
    x = r["g1_cross_check"]["per_seed"]
    print("   G-R1 cross-check: " + ", ".join(
        f"seed{c['seed']}:{c['probes']}p/{c['correct']}c "
        f"{'OK' if c['match'] else 'MISMATCH'}" for c in x))
    print("   disclosures: " + "; ".join(r["disclosures"]))
    print(f"   -> {'PASS' if r['PASS'] else 'FAIL'}")


# -------------------------------------------------------------------- smoke
def smoke() -> bool:
    print("--- smoke: gr3_headrole plumbing ---")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        mark = "PASS" if cond else "FAIL"
        print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
        ok = ok and bool(cond)
        return bool(cond)

    W = [f"EN-W-N-{i:06d}" for i in range(1, 6)]
    defs = {
        W[0]: {"lemmas": ["dog"], "gloss": "a domestic animal, kept as a pet"},
        W[1]: {"lemmas": ["creature"], "gloss": "an animal and domestic creature"},
        W[2]: {"lemmas": ["thing"], "gloss": "the, a, animal"},
        W[3]: {"lemmas": ["animal"], "gloss": "a domestic Animal"},
        W[4]: {"lemmas": ["canine"], "gloss": "a canine 5"},
    }
    lemma_index = {"domestic": [W[1]], "animal": [W[3]], "kept": [W[2]],
                   "pet": [W[1]], "creature": [W[0]], "canine": [W[3]]}

    # ---- extractor hand cases ----------------------------------------
    pairs = clause_heads(defs[W[0]]["gloss"], W[0])
    check("head: last non-stop token per clause (comma split)",
          pairs == [("a", "animal"), ("domestic", "animal"),
                    ("animal", "animal"), ("kept", "pet"), ("as", "pet"),
                    ("a", "pet"), ("pet", "pet")], str(pairs))
    pairs3 = clause_heads(defs[W[2]]["gloss"], W[2])
    check("head: all-stop clause falls back to the word's own ID",
          pairs3 == [("the", W[2]), ("a", W[2]), ("animal", "animal")],
          str(pairs3))
    pairs4 = clause_heads(defs[W[3]]["gloss"], W[3])
    check("head: case-folded into the atom",
          pairs4 == [("a", "animal"), ("domestic", "animal"),
                     ("Animal", "animal")], str(pairs4))
    pairs5 = clause_heads(defs[W[4]]["gloss"], W[4])
    check("head: digit tokens skipped in head selection",
          pairs5 == [("a", "canine"), ("canine", "canine"), ("5", "canine")],
          str(pairs5))
    gnarly = "a cat—feline animal, a pet"
    pg = clause_heads(gnarly, W[0])
    check("clause split cannot reorder tokens (em-dash + comma)",
          [t for t, _ in pg] == _tokens(gnarly)
          and len(pg) == 6 and pg[0][1] == "cat" and pg[-1][1] == "pet",
          str(pg))
    check("clause_heads deterministic", clause_heads(gnarly, W[0]) == pg)

    # ---- loader -------------------------------------------------------
    edges_ctx, edges_ref, stats = load_edges_ctx(defs, lemma_index)
    check("loader: G-R1 edge shape (used, targets)",
          edges_ref[W[0]] == [("domestic", [W[1]]), ("animal", [W[3]]),
                              ("kept", [W[2]]), ("pet", [W[1]])],
          str(edges_ref[W[0]]))
    check("loader: stop/OOV/resolved counts hand-checked",
          stats == {"tokens_resolved": 11, "tokens_stop": 8,
                    "tokens_oov": 2}, str(stats))
    check("loader: heads ride along on every edge",
          edges_ctx[W[0]] == [("domestic", [W[1]], "animal"),
                              ("animal", [W[3]], "animal"),
                              ("kept", [W[2]], "pet"),
                              ("pet", [W[1]], "pet")]
          and edges_ctx[W[2]] == [("animal", [W[3]], "animal")],
          str(edges_ctx[W[0]]))
    check("loader: lower tier reported as G-R0 does (Animal -> animal)",
          ("animal", [W[3]]) in edges_ref[W[3]], str(edges_ref[W[3]]))

    # ---- roles --------------------------------------------------------
    r_ctx = role_atom("rctx", W[0], "animal", "animal")
    check("R-CTX role = sign(atom(ctx:{h}))",
          np.array_equal(r_ctx, np.sign(
              clay.atom("ctx:animal").numpy()).astype(np.int8)))
    check("ctx: namespace keeps roles out of the codebook-row namespace",
          not np.array_equal(r_ctx, np.sign(
              clay.atom("animal").numpy()).astype(np.int8)))
    r_def = role_atom("rdef", W[0], "animal", "animal")
    check("R-DEF role byte-equal to G-R1's formula",
          np.array_equal(r_def, np.sign(
              clay.atom(f"{W[0]}:animal").numpy()).astype(np.int8)))
    check("roles memoized", role_atom("rdef", W[0], "animal", "animal") is r_def)

    # ---- builders, paired arms ---------------------------------------
    vocab_pos = {w: j for j, w in enumerate(W)}
    cb = build_codebook_i8(W)
    pd_, td_, cd_ = build_arm("rdef", W, edges_ctx, cb, vocab_pos)
    pc, tc, cc = build_arm("rctx", W, edges_ctx, cb, vocab_pos)
    check("both arms: same probe population (11 edges, no empty core)",
          cd_["probes"] == 11 and cc["probes"] == 11
          and cd_["core_empty"] == 0 and cc["core_empty"] == 0, str(cd_))
    check("paired data: targets identical across arms", td_ == tc)
    check("paired data: edge/word counts identical across arms",
          {k: cd_[k] for k in ("edges_out_of_vocab", "words_no_probe")}
          == {k: cc[k] for k in ("edges_out_of_vocab", "words_no_probe")}
          and cd_["edges_out_of_vocab"] == 0
          and cd_["words_no_probe"] == 0, str(cd_))

    # byte-equal to G-R1's builder on the same fixture
    g1p, g1n, g1t, g1c = build_probes(W, edges_ref, cb, vocab_pos)
    try:
        same = (g1n == cd_["probes"]
                and np.array_equal(np.array(g1p[:g1n]), pd_)
                and g1t == td_ and g1c == cd_)
        check("R-DEF arm byte-equal to G-R1's build_probes (fixture)", same,
              f"g1 {g1n} vs mine {cd_['probes']}")
    finally:
        _close_mm(g1p)
        if os.path.exists(PROBES_PATH):
            os.remove(PROBES_PATH)

    # ---- structural identities ---------------------------------------
    col = PRIM_ROWS + vocab_pos[W[3]]
    row_w3 = 7                      # W1: 4 rows, W2: 3 rows, W3: 1 row
    check("m=1 probe is the exact target column (R-DEF)",
          np.array_equal(pd_[row_w3], cb[:, col]))
    check("m=1 probe is the exact target column (R-CTX)",
          np.array_equal(pc[row_w3], cb[:, col]))
    check("single-clause runs: R-CTX probes identical (disclosed mechanism)",
          np.array_equal(pc[0], pc[1]) and np.array_equal(pc[2], pc[3])
          and np.array_equal(pc[4], pc[5]) and np.array_equal(pc[5], pc[6]),
          str(pc.shape))
    check("R-DEF probes of the same word are NOT identical",
          not np.array_equal(pd_[4], pd_[5])
          and not np.array_equal(pd_[0], pd_[1]))
    check("multi-clause word: R-CTX probes differ across clauses",
          not np.array_equal(pc[0], pc[2])
          and not np.array_equal(pd_[0], pc[0]))

    # ---- scoring ------------------------------------------------------
    scores, dev, strat = score_probes(pd_, cb)
    try:
        rec = score_records(scores, td_)
        check("scoring returns finite z", np.isfinite(rec["z_winner"]).all(),
              f"{dev}/{strat}")
        check("m=1 row wins its own column at z >= 5",
              bool(rec["winner_is_target"][row_w3])
              and rec["z_winner"][row_w3] >= Z_STAR,
              f"z={rec['z_winner'][row_w3]:.2f}")
        v = evaluate(rec, Z_STAR)
        check("evaluate: G-R1 top-1 semantics partition the population",
              v["probes"] == 11
              and v["correct"] + v["refused"] + v["wrong"] == 11, str(v))
    finally:
        _close_mm(scores)
        del scores
        if os.path.exists(SCORES_PATH):
            os.remove(SCORES_PATH)

    rec_t = {"z_winner": np.array([7.0, 7.0, 3.0, 7.0]),
             "winner_is_target": np.array([True, False, False, True]),
             "z_nontarget_max": np.array([6.9, 6.9, 3.0, 6.0])}
    v_t = evaluate(rec_t, 6.0)
    check("evaluate hand case: correct 2 / refused 1 / wrong 1",
          (v_t["correct"], v_t["refused"], v_t["wrong"]) == (2, 1, 1),
          str(v_t))

    # ---- cross-check --------------------------------------------------
    exp = g1_expected()
    check("g1_expected: 3 seeds, positive integers within bounds",
          sorted(exp) == list(SEEDS)
          and all(0 <= exp[s]["correct"] <= exp[s]["probes"] < 10 * K_WORDS
                  for s in SEEDS), str(exp))
    fake = {1: {"probes": 11, "correct": 9}}
    check("cross_check passes on exact match",
          cross_check(1, fake, 11, 9, True)["match"] is True)
    raised = False
    try:
        cross_check(1, fake, 10, 9, True)
    except RuntimeError:
        raised = True
    check("cross_check raises on integer mismatch", raised)
    raised = False
    try:
        cross_check(1, fake, 11, 9, False)
    except RuntimeError:
        raised = True
    check("cross_check raises on byte mismatch", raised)

    # ---- pooling + verdict -------------------------------------------
    def rows(rd, rc, wrong_r=0, wrong_c=0):
        out = []
        for i, seed in enumerate(SEEDS):
            out.append({"seed": seed, "arm": "rdef", "probes": 100,
                        "correct": rd[i], "refused": 100 - rd[i] - wrong_r,
                        "wrong": wrong_r, "top1": rd[i] / 100})
            out.append({"seed": seed, "arm": "rctx", "probes": 100,
                        "correct": rc[i], "refused": 100 - rc[i] - wrong_c,
                        "wrong": wrong_c, "top1": rc[i] / 100})
        return out

    v1 = pool_and_judge(rows([90, 91, 92], [95, 96, 97]))   # exactly +5.0
    check("pool: delta exactly +5.0 passes the >= bar",
          v1["delta_points"] == 5.0 and v1["checks"]["delta_ge_5"]
          and v1["passed"], str(v1["delta_points"]))
    v2 = pool_and_judge(rows([90, 91, 92], [94, 95, 96]))   # +4.0
    check("pool: +4.0 fails the bar",
          v2["delta_points"] == 4.0 and not v2["passed"],
          str(v2["delta_points"]))
    v3 = pool_and_judge(rows([90, 91, 92], [85, 86, 87]))   # negative
    check("pool: negative delta fails (negative result recorded)",
          v3["delta_points"] == -5.0 and not v3["passed"],
          str(v3["delta_points"]))
    v4 = pool_and_judge(rows([90, 91, 92], [95, 96, 97], wrong_c=2))
    check("pool: wrong in R-CTX arm fails despite passing delta",
          not v4["checks"]["wrong_zero_rctx"] and not v4["passed"])
    v5 = pool_and_judge(rows([90, 91, 92], [95, 96, 97], wrong_r=2))
    check("pool: wrong in R-DEF arm fails too",
          not v5["checks"]["wrong_zero_rdef"] and not v5["passed"])
    check("per-seed delta published",
          [d["seed"] for d in v1["per_seed_delta"]] == list(SEEDS)
          and all(d["delta_points"] == 5.0 for d in v1["per_seed_delta"]))
    check("zero-instance detector",
          _zero_instance({"rdef": {"probes": 0}, "rctx": {"probes": 1}})
          and not _zero_instance({"rdef": {"probes": 1},
                                  "rctx": {"probes": 1}}))

    # ---- printer ------------------------------------------------------
    synth = {"environment": {"gpu": "synthetic GPU"},
             "bars": {"z": 5.0, "delta_points_pooled": 5.0},
             "protocol": {"K": 1024, "seeds": [1, 2, 3]},
             "per_seed": [{"seed": s, "arm": a, "probes": 100,
                           "correct": 50, "refused": 49, "wrong": 1,
                           "top1": 0.5, "seconds": 1.0}
                          for s in SEEDS for a in ARMS],
             "pooled": {"rdef": {"probes": 300, "correct": 273,
                                 "refused": 27, "wrong": 0, "top1": 0.91},
                        "rctx": {"probes": 300, "correct": 258,
                                 "refused": 38, "wrong": 4, "top1": 0.86}},
             "delta_points": -5.0,
             "per_seed_delta": [{"seed": s, "delta_points": -5.0}
                                for s in SEEDS],
             "checks": {"delta_ge_5": False, "wrong_zero_rdef": True,
                        "wrong_zero_rctx": False},
             "g1_cross_check": {"per_seed": [
                 {"seed": 1, "probes": 748, "correct": 731, "match": True}]},
             "disclosures": ["single-clause roles shared",
                             "heuristic extractor"],
             "PASS": False}
    try:
        _print(synth)
        check("printer survives FAIL-shaped input", True)
    except Exception as exc:
        check("printer survives FAIL-shaped input", False, repr(exc))
    synth["delta_points"] = None
    synth["per_seed_delta"] = [{"seed": s, "delta_points": None}
                               for s in SEEDS]
    synth["per_seed"][0]["top1"] = None
    synth["pooled"]["rdef"]["top1"] = None
    try:
        _print(synth)
        check("printer survives None-shaped (zero-instance) input", True)
    except Exception as exc:
        check("printer survives None-shaped (zero-instance) input", False,
              repr(exc))
    return ok


def main() -> int:
    result = run()
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    ledger.setdefault("goal_gates", {})["G-R3"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(os.path.join(RESULTS, "gr3_headrole.json"), "w",
              encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    _print(result)
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())
