"""G-R5 — DCT graduation, from the frozen table in TRAINING.md section 4.

The bars were written 2026-10-06; the pre-registration table (commit
645c6ee) froze the runner-level choices on 2026-10-08, BEFORE this file
existed. This docstring repeats them and freezes the choices the table
still leaves to the implementation — also before this runner first runs:

  bars    PASS <=> ALL FOUR prose conditions, together:
            1. >= 90% of battery-bearing concepts reach graduated
               (DCT >= 0.95 AND GC = 1.0) within 50 loops, measured on
               EVERY seed (the table does not say pooled; house rule:
               one failing seed fails the gate).  Sealed concepts are
               excluded from the numerator; the denominator is every
               concept with a non-empty battery (battery_empty excluded
               and published).
            2. sealed concepts reported separately and never counted as
               graduated (asserted disjoint, published).
            3. graduated cores never re-tilted: the ternary core at
               graduation re-derived from the accumulator at end of run,
               byte-compared, for every graduated concept.
            4. purge: the written artifact contains no exemplar text —
               audited mechanically (below) and published.
          DCT >= 0.95 (fraction of battery items exact) and GC = 1.0
          (verdict distribution uniform — GC = 1 - H(p)/ln N, natural
          log, N = 1 -> 1.0) are the per-concept graduation
          conjunction; together they mean every item exact, as the
          table states.

  what one answer is  one battery item = one surface mutation of the
          concept's gloss, re-extracted through the G-R0 path and read
          back through the concept's TRAINED state: probe = role(w,t) x
          ternarize(acc) for each in-vocab constituent of the mutant,
          verdict = G-R4's query-level exact-or-refused/wrong (fold
          imported from gr4_composition) at z* = 5.0.

  trained state      ONE float32 accumulator per concept, initialized to
          the protocol-A bundle of the ORIGINAL definition (R-DEF roles,
          band t = ceil(m0/4), m0 = the original in-vocab edge count,
          frozen per concept), ternarized after every harvest. The
          compiled core and the scored probe bytes are the same
          representation G-R1/G-R4 measured, so z* = 5.0 carries
          (asserted from G-R1's result file) and A-9.1 is untouched —
          the accumulator is a bundle, never a bind product.

  battery (frozen constructions; built once per seed, immutable)
          REORDER  4 seeded permutations of the FULL gloss token multiset,
                   generated only at m0 >= 2; mutants are re-extracted
                   through the real pipeline, so this is a set-invariance
                   test of extraction itself.
          DROP     one item per in-vocab constituent OCCURRENCE removed
                   (by token position), generated only at m0 >= 2.
          SYNONYM  one item per in-vocab constituent: the lexicographically
                   smallest single-token synonym (from the synset lemmas of
                   the senses the token resolves to) that is not already in
                   the gloss and that resolves through the lemma index —
                   the WordNet reading of section 1's excluded "s" field.
                   Skips published by reason: no_candidate,
                   not_single_token, in_gloss, unresolved, empty_mutant.
          Seeds: rng = default_rng(first 8 bytes, big-endian, of
          SHA-256("gr5|{seed}|{wid}|{kind}|{i}")) — E1's digest law;
          deterministic, never tuned after data.

  harvest (frozen in the table; feasibility validated pre-runner by
  experiments/gr5_harvest_check.py)
          for every constituent of every FAILING item of a
          non-graduated concept:
            V_target = highest-scoring row among that constituent's
                       in-vocab target columns (the table freezes
                       V_wrong precisely and leaves V_target implicit;
                       for a multi-sense token the best-scoring target
                       is the row that would make the probe exact —
                       frozen here, before any run)
            V_wrong  = argmax row when it is not a target, else the
                       strongest non-target row (the table's wording;
                       equivalently argmax over non-targets)
            dV       = role(w,t) x (V_target - V_wrong)   (int8 rows,
                       nonzero exactly on the disagreement dims)
          concept acc += (1 - DCT) * sum(dV), where DCT is that
          concept's own fraction-exact taken BEFORE the harvest; then
          core = ternarize(acc, m0).

  loops    max 50. Each loop: snapshot active cores into the SEAL
          majority counters, batch-score the FULL battery of every
          non-graduated concept in ONE score_probes call, fold
          verdicts, graduate the conjunction-holders (cores frozen and
          byte-recorded), harvest the rest — no harvest after the 50th
          scoring, the cap is a cap. SEAL at the cap: per-dim strict
          majority over the trajectory of scored cores (count >
          n_snap/2), else 0. Every cap-loser is sealed (the cap's
          procedure is unconditional), so non_graduating == sealed by
          construction; both counts published, disclosed.

  cross-checks (raise — no verdict from a wrong runner)
          - z* asserted = 5.0 from results/gr1_codebook.json.
          - per seed, the concept population AND original constituent
            count asserted EQUAL to G-R4's published population rows
            (results/gr4_composition.json) — the paired-data claim.
          - per vocab word, full extraction from its gloss asserted
            equal to gr1.load_edges' (used, targets) sequence.

  purge audit (condition 4; mechanical; published)
          (a) leaf-string whitelist: every string leaf outside
              {question, bars, protocol, disclosures, environment,
              notes} must match a label or the WID regex — a persisted
              gloss or mutant would be a non-label leaf;
          (b) sequence scan: every >=2-token gloss and mutant text must
              NOT appear in the serialized DATA subtrees (narrative
              keys exempt — this runner's own prose cannot false-positive
              an audit of the data). Single-token texts excluded from
              (b) and disclosed: one word cannot carry an exemplar
              sequence; if persisted as a value it is still caught by
              (a).
          purge_ok = both clean. Glosses and mutants live in run()'s
          locals for the audit only; run() returns, that state dies,
          and only then does main() write — nothing textual is written.

  record   per seed: population, battery counts (+ every skip reason),
          battery_empty, graduated/sealed/non-graduating, grad rate,
          loops to graduation mean+median, DCT and GC distributions
          (full per_concept values plus quartiles — distributions, not
          means), residual profile (final verdict counts, overall and
          by kind) for every non-graduating concept, per-loop ms,
          scoring device.

Run:
  .venv/Scripts/python.exe experiments/gr5_dct.py --smoke    # <1 min
  .venv/Scripts/python.exe experiments/gr5_dct.py            # ~5-15 min
      (two corpus loads + up to 50 batched scoring loops per seed;
      background it and read the log.)

House pattern: main() writes results/gr5_dct.json, updates the ledger
under goal_gates.G-R5, prints, exits 0 on PASS / 1 on FAIL.
"""

from __future__ import annotations

import hashlib
import json
import math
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
    row_z, score_probes, _close_mm, _tokens, SCORES_PATH,
)
from gr4_composition import fold_query  # noqa: E402

import clay  # noqa: E402  (imports torch — after the CUBLAS env var)

K_WORDS = 1024                       # G-R1's K* operating point (table)
SEEDS = (1, 2, 3)
Z_STAR = 5.0                         # asserted from G-R1's result file
MAX_LOOPS = 50                       # frozen cap
N_PERMUTATIONS = 4                   # REORDER items per concept
GRAD_NUM, GRAD_DEN = 90, 100         # >= 90% graduated, EVERY seed
DCT_NUM, DCT_DEN = 95, 100           # per-concept DCT >= 0.95
GC_BAR = 1.0

_STOP = set(PRONOUNS) | set(DETERMINERS)
WID_RE = re.compile(r"^EN-W-[NVAR]-[0-9A-Z]{6}$")
KINDS = ("reorder", "drop", "synonym")
VERDICTS = ("exact", "refused", "wrong")
STATUS = ("graduated", "sealed", "non_graduating", "battery_empty")
REASONS = ("no_candidate", "not_single_token", "in_gloss",
           "unresolved", "empty_mutant")
LEAF_LABELS = {"G-R5", "goal_gates", "2026-10-08", "cuda", "cpu", "none",
               "gpu-full", "gpu-blocks", *KINDS, *VERDICTS, *STATUS,
               *REASONS}
NARRATIVE_KEYS = {"question", "bars", "protocol", "disclosures",
                  "environment", "notes"}


# ---------------------------------------------------------------- extraction
def _extract(wid: str, toks: list, lemma_index: dict) -> list:
    """[(token_position, used, targets)] in gloss order — G-R0's path
    (stop-class dropped first, resolve tiers unchanged)."""
    out = []
    for pos, tok in enumerate(toks):
        low = tok.lower()
        if low in _STOP or tok.isdigit():
            continue
        tier, targets, used = resolve_token(tok, lemma_index)
        if targets:
            out.append((pos, used, targets))
    return out


def _in_vocab(ext: list, vocab_pos: dict) -> list:
    """[(used, cols, pos)]: constituents with >=1 in-vocab sense (G-R1's
    eligibility rule; position kept for DROP)."""
    out = []
    for pos, used, targets in ext:
        cols = [PRIM_ROWS + vocab_pos[s] for s in targets if s in vocab_pos]
        if cols:
            out.append((used, cols, pos))
    return out


# ------------------------------------------------------------------ battery
def _rng(seed: int, wid: str, kind: str, i: int) -> np.random.Generator:
    h = hashlib.sha256(f"gr5|{seed}|{wid}|{kind}|{i}".encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "big"))


def _single_token(c: str) -> bool:
    return len(_tokens(c)) == 1 and _tokens(c)[0] == c


def _synonym_for(tok: str, targets: list, gloss_low: set, defs: dict,
                 lemma_index: dict) -> tuple:
    """(synonym | None, reason | None): lexicographically smallest
    single-token synset-lemma synonym of tok's senses that is not in the
    gloss and resolves through the lemma index."""
    cands = set()
    for s in targets:
        cands.update(defs.get(s, {}).get("lemmas", ()))
    if not cands:
        return None, "no_candidate"
    singles = [c for c in sorted(cands) if _single_token(c)]
    if not singles:
        return None, "not_single_token"
    non_gloss = [c for c in singles if c != tok.lower() and c not in gloss_low]
    if not non_gloss:
        return None, "in_gloss"
    for c in non_gloss:
        tier, tset, used = resolve_token(c, lemma_index)
        if tset:
            return c, None
    return None, "unresolved"


def build_battery(wid: str, toks: list, lemma_index: dict, vocab_pos: dict,
                  defs: dict, seed: int) -> tuple:
    """(items, counts): items immutable for the run; counts publish the
    generated battery and every skip reason."""
    orig = _in_vocab(_extract(wid, toks, lemma_index), vocab_pos)
    m0 = len(orig)
    counts = {"reorder": 0, "drop": 0, "synonym": 0, "total": 0,
              "synonym_skipped": 0, "concepts_m0_ge2": int(m0 >= 2),
              **{f"skipped_{r}": 0 for r in REASONS}}
    items = []
    if m0 == 0:                     # not in population; belt-and-braces
        return items, counts
    gloss_low = {t.lower() for t in toks}

    if m0 >= 2:
        for i in range(N_PERMUTATIONS):
            perm = _rng(seed, wid, "reorder", i).permutation(len(toks))
            mt = [toks[j] for j in perm]
            cs = _in_vocab(_extract(wid, mt, lemma_index), vocab_pos)
            items.append({"kind": "reorder", "i": i,
                          "cons": [(u, c) for u, c, _ in cs],
                          "text": " ".join(mt)})
            counts["reorder"] += 1
        for k, (used, cols, pos) in enumerate(orig):
            mt = toks[:pos] + toks[pos + 1:]
            cs = _in_vocab(_extract(wid, mt, lemma_index), vocab_pos)
            items.append({"kind": "drop", "i": k,
                          "cons": [(u, c) for u, c, _ in cs],
                          "text": " ".join(mt)})
            counts["drop"] += 1

    for k, (used, cols, pos) in enumerate(orig):
        tok = toks[pos]
        tier, targets, used_r = resolve_token(tok, lemma_index)
        cand, reason = _synonym_for(tok, targets, gloss_low, defs, lemma_index)
        if cand is None:
            counts["synonym_skipped"] += 1
            counts[f"skipped_{reason}"] += 1
            continue
        mt = list(toks)
        mt[pos] = cand
        cs = _in_vocab(_extract(wid, mt, lemma_index), vocab_pos)
        if not cs:
            counts["synonym_skipped"] += 1
            counts["skipped_empty_mutant"] += 1
            continue
        items.append({"kind": "synonym", "i": k,
                      "cons": [(u, c) for u, c, _ in cs],
                      "text": " ".join(mt)})
        counts["synonym"] += 1

    counts["total"] = len(items)
    return items, counts


# ----------------------------------------------------------------- verdicts
def _gc(verdicts: list) -> float:
    """1 - H(p)/ln N over the verdict distribution (N = 1 -> 1.0).
    GC = 1.0 exactly iff every item shares one verdict."""
    n = len(verdicts)
    if n <= 1:
        return 1.0
    p = np.array([verdicts.count(v) for v in VERDICTS if verdicts.count(v)],
                 dtype=np.float64) / n
    h = float(-(p * np.log(p)).sum())
    return 1.0 - h / math.log(n)


def _dct(verdicts: list) -> float:
    return verdicts.count("exact") / len(verdicts) if verdicts else 0.0


def _graduates(verdicts: list) -> bool:
    """Frozen conjunction: DCT >= 0.95 (integer-exact) AND GC = 1.0."""
    n = len(verdicts)
    if n == 0:
        return False
    dct_ok = verdicts.count("exact") * DCT_DEN >= DCT_NUM * n
    gc_ok = len(set(verdicts)) == 1
    return bool(dct_ok and gc_ok)


def _vt_vw(row: np.ndarray, cols: list) -> tuple:
    """(V_target, V_wrong) row indices — the frozen rules: best-scoring
    target; argmax when it is not a target, else strongest non-target
    (equivalently: argmax over non-targets)."""
    cols = list(cols)
    vt = int(cols[int(np.argmax(row[cols]))])
    masked = np.asarray(row, dtype=np.float64).copy()
    masked[cols] = -np.inf
    vw = int(np.argmax(masked))
    return vt, vw


def _harvest_delta(role: np.ndarray, vt_row: np.ndarray,
                   vw_row: np.ndarray) -> np.ndarray:
    """role x (V_target - V_wrong) as float32 — nonzero exactly on the
    disagreement dims (the frozen probe-space oriented difference)."""
    diff = vt_row.astype(np.int16) - vw_row.astype(np.int16)
    return role.astype(np.float32) * diff.astype(np.float32)


def _seal(c_pos: np.ndarray, c_neg: np.ndarray, n_snap: int) -> np.ndarray:
    """Per-dim strict majority over the scored-core trajectory; no strict
    majority -> 0 (noisy dim, sealed off)."""
    return np.where(c_pos * 2 > n_snap, np.int8(1),
                    np.where(c_neg * 2 > n_snap, np.int8(-1), np.int8(0)))


# -------------------------------------------------------------------- roles
_ROLE_CACHE: dict = {}


def role_atom(wid: str, used: str) -> np.ndarray:
    key = (wid, used)
    a = _ROLE_CACHE.get(key)
    if a is None:
        a = np.sign(clay.atom(f"{wid}:{used}").numpy()).astype(np.int8)
        _ROLE_CACHE[key] = a
    return a


# -------------------------------------------------------------- cross-checks
def g1_z_star() -> float:
    with open(os.path.join(RESULTS, "gr1_codebook.json"),
              encoding="utf-8") as fh:
        z = json.load(fh)["calibration"]["z_star"]
    if z != Z_STAR:
        raise RuntimeError(
            f"G-R1 z* is {z}, runner assumes {Z_STAR}: the record moved, "
            "not this runner")
    return z


def g4_population() -> dict:
    with open(os.path.join(RESULTS, "gr4_composition.json"),
              encoding="utf-8") as fh:
        g4 = json.load(fh)
    return {r["seed"]: r for r in g4["population"]}


def cross_check_population(seed: int, pop_words: int, constituents: int,
                           expected: dict) -> dict:
    if (pop_words != expected["population_words"]
            or constituents != expected["constituents"]):
        raise RuntimeError(
            f"G-R4 population cross-check FAILED at seed {seed}: words "
            f"{pop_words} vs published {expected['population_words']}, "
            f"constituents {constituents} vs published "
            f"{expected['constituents']} — this runner is wrong, no gate "
            "result may be written")
    return {"seed": seed, "population_words": pop_words,
            "constituents": constituents, "match": True}


# --------------------------------------------------------------- purge audit
def audit_result(result: dict, glosses: list, mutants: list) -> dict:
    """Condition 4, mechanical. (a) leaf-string whitelist outside the
    narrative keys; (b) >=2-token sequence scan of the serialized data
    subtrees. Single-token texts excluded from (b), disclosed."""
    bad = []
    n_leaf = 0

    def walk(node, path):
        nonlocal n_leaf
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, path + (k,))
        elif isinstance(node, list):
            for v in node:
                walk(v, path)
        elif isinstance(node, str):
            n_leaf += 1
            if path and path[0] in NARRATIVE_KEYS:
                return
            if not (node in LEAF_LABELS or WID_RE.match(node)):
                bad.append({"path": "/".join(path), "value": node[:60]})

    walk(result, ())
    seq = [t for t in glosses + mutants if len(t.split()) >= 2]
    payload = json.dumps({k: v for k, v in result.items()
                          if k not in NARRATIVE_KEYS}, ensure_ascii=False)
    found = [t for t in seq if t in payload]
    single = sum(1 for t in glosses + mutants if len(t.split()) < 2)
    return {"leaf_strings_checked": n_leaf, "leaf_non_label": len(bad),
            "leaf_examples": bad[:5],
            "sequence_texts_checked": len(seq), "sequence_found": len(found),
            "sequence_found_examples": found[:3],
            "single_token_texts_excluded_from_sequence_scan": single,
            "narrative_keys_exempt": sorted(NARRATIVE_KEYS),
            "note": ("a single-token text cannot carry an exemplar "
                     "sequence and would collide with field vocabulary; "
                     "if persisted as a value the leaf whitelist still "
                     "catches it")}


# ---------------------------------------------------------------------- run
def _quartiles(vals: list) -> dict:
    if not vals:
        return {"min": None, "p25": None, "median": None, "p75": None,
                "max": None}
    a = np.asarray(vals, dtype=np.float64)
    return {"min": round(float(a.min()), 4),
            "p25": round(float(np.percentile(a, 25)), 4),
            "median": round(float(np.median(a)), 4),
            "p75": round(float(np.percentile(a, 75)), 4),
            "max": round(float(a.max()), 4)}


def _by_kind(c: dict) -> dict:
    out = {k: {v: 0 for v in VERDICTS} for k in KINDS}
    for it, v in zip(c["items"], c["final_verdicts"]):
        out[it["kind"]][v] += 1
    return out


def _zero_instance(denoms: list) -> bool:
    return any(d == 0 for d in denoms)


def run() -> dict:
    ensure_dirs()
    t0 = time.time()
    print("== G-R5: load edges (G-R1 path) + glosses ==", flush=True)
    edges_ref, estats = load_edges()
    defs = load_definitions()["defs"]
    z_star = g1_z_star()
    g4_pop = g4_population()
    with open(REGISTRY_PATH, encoding="utf-8") as fh:
        lemma_index = json.load(fh)["lemma_index"]
    word_ids_all = list(edges_ref)
    print(f"   {len(edges_ref)} words; z* = {z_star} asserted; "
          "G-R4 population cross-check targets loaded", flush=True)

    env = {"python": sys.version.split()[0], "numpy": np.__version__,
           "atoms_generated_on": "cpu (E1 digest law)"}
    import torch
    env["torch"] = torch.__version__
    env["cuda"] = torch.cuda.is_available()
    env["gpu"] = (torch.cuda.get_device_name(0)
                  if torch.cuda.is_available() else None)

    all_glosses, all_mutants = [], []
    per_seed, cross = [], []

    for seed in SEEDS:
        t_seed = time.time()
        vocab = sample_vocab(len(word_ids_all), K_WORDS, seed)
        word_ids = [word_ids_all[i] for i in vocab]
        vocab_pos = {w: j for j, w in enumerate(word_ids)}
        cb_i8 = build_codebook_i8(word_ids)

        # concepts = words with >= 1 in-vocab edge (G-R4's population)
        concepts, n_constituents = [], 0
        for wid in word_ids:
            gloss = defs[wid]["gloss"]
            ext = _extract(wid, _tokens(gloss), lemma_index)
            if [(u, t) for _p, u, t in ext] != edges_ref[wid]:
                raise RuntimeError(
                    f"extraction disagrees with gr1.load_edges at {wid} — "
                    "this runner is wrong, no gate result may be written")
            orig = _in_vocab(ext, vocab_pos)
            if not orig:
                continue
            n_constituents += len(orig)
            concepts.append({"wid": wid, "m0": len(orig), "gloss": gloss})
        cross.append(cross_check_population(seed, len(concepts),
                                            n_constituents, g4_pop[seed]))
        print(f"   seed {seed}: {len(concepts)} concepts, "
              f"{n_constituents} original constituents (G-R4 equal)",
              flush=True)

        # ---- battery (built once, immutable) + accumulators -----------
        bat = {"reorder": 0, "drop": 0, "synonym": 0, "total": 0,
               "synonym_skipped": 0, "concepts_m0_ge2": 0,
               **{f"skipped_{r}": 0 for r in REASONS}}
        for c in concepts:
            toks = _tokens(c["gloss"])
            items, bc = build_battery(c["wid"], toks, lemma_index,
                                      vocab_pos, defs, seed)
            c["items"] = items
            for k in bat:
                bat[k] += bc[k]
            all_glosses.append(c["gloss"])
            all_mutants.extend(it["text"] for it in items)
            if not items:
                c["status"] = "battery_empty"
                continue
            c["status"] = "non_graduating"
            acc = np.zeros(D, dtype=np.float32)
            ext = _extract(c["wid"], toks, lemma_index)
            for pos, used, targets in ext:
                cols = [PRIM_ROWS + vocab_pos[s]
                        for s in targets if s in vocab_pos]
                if not cols:
                    continue
                role = role_atom(c["wid"], used)
                f_sum = cb_i8[:, cols].sum(axis=1, dtype=np.int16)
                acc += role.astype(np.float32) * f_sum
            c["acc"] = acc
            c["t"] = math.ceil(c["m0"] / 4)
            c["core"] = ternarize(acc, c["m0"])
            c["c_pos"] = np.zeros(D, dtype=np.int16)
            c["c_neg"] = np.zeros(D, dtype=np.int16)
            c["loops"] = 0
        active = [c for c in concepts if c["status"] == "non_graduating"]
        n_empty = sum(1 for c in concepts if c["status"] == "battery_empty")
        print(f"   seed {seed}: battery {bat['total']} items "
              f"(reorder {bat['reorder']} drop {bat['drop']} synonym "
              f"{bat['synonym']}, {bat['synonym_skipped']} skips), "
              f"{n_empty} battery_empty", flush=True)

        # ---- DCT loops -------------------------------------------------
        loop_ms, n_snap, device, strategy = [], 0, "none", "none"
        for loop in range(1, MAX_LOOPS + 1):
            if not active:
                break
            t_loop = time.perf_counter()
            for c in active:                    # SEAL trajectory snapshot
                c["c_pos"] += (c["core"] == 1)
                c["c_neg"] += (c["core"] == -1)
            n_snap = loop

            pre_active = active                  # ci indexes THIS list
            probes, row_used, it_targets, ranges = [], [], [], []
            for ci, c in enumerate(pre_active):
                core = c["core"]
                for ii, it in enumerate(c["items"]):
                    start = len(probes)
                    for used, cols in it["cons"]:
                        probes.append((role_atom(c["wid"], used) * core)
                                      .astype(np.int8))
                        row_used.append(used)
                        it_targets.append(cols)
                    ranges.append((ci, ii, start, len(probes)))
            if not probes:
                break
            probes = np.stack(probes)
            scores, dev, strat = score_probes(probes, cb_i8)
            device, strategy = dev, strat

            row_v = []
            for i in range(probes.shape[0]):
                s = scores[i]
                w = int(np.argmax(s))
                z = row_z(s)[w]
                row_v.append("refused" if z < Z_STAR
                             else ("exact" if w in it_targets[i] else "wrong"))

            item_v: dict = {}
            fail_rows: dict = {}
            for ci, ii, start, end in ranges:
                v = fold_query([row_v[i] for i in range(start, end)])
                item_v[(ci, ii)] = v
                if v != "exact":
                    fail_rows.setdefault(ci, []).extend(range(start, end))

            keepers = []
            for ci, c in enumerate(pre_active):
                c["loops"] = loop
                vs = [item_v[(ci, ii)] for ii in range(len(c["items"]))]
                c["final_verdicts"] = vs
                if _graduates(vs):
                    c["status"] = "graduated"
                    c["grad_loop"] = loop
                    c["grad_bytes"] = ternarize(c["acc"], c["m0"]).tobytes()
                    c["dct"] = _dct(vs)
                    c["gc"] = _gc(vs)
                else:
                    keepers.append(c)

            if loop < MAX_LOOPS and fail_rows:
                for ci, rows in fail_rows.items():
                    c = pre_active[ci]
                    if c["status"] != "non_graduating":
                        continue                 # graduated this loop
                    gain = 1.0 - _dct(c["final_verdicts"])
                    dsum = np.zeros(D, dtype=np.float32)
                    for i in rows:
                        vt, vw = _vt_vw(scores[i], it_targets[i])
                        role = role_atom(c["wid"], row_used[i])
                        dsum += _harvest_delta(role, cb_i8[:, vt],
                                               cb_i8[:, vw])
                    c["acc"] += np.float32(gain) * dsum
                    c["core"] = ternarize(c["acc"], c["m0"])
            active = keepers
            loop_ms.append(round((time.perf_counter() - t_loop) * 1e3, 1))
            _close_mm(scores)
            del scores, probes
            try:
                os.remove(SCORES_PATH)
            except OSError:
                pass

        # ---- SEAL at the cap ------------------------------------------
        n_sealed = 0
        for c in concepts:
            if c["status"] == "non_graduating":
                c["sealed_core"] = _seal(c["c_pos"], c["c_neg"], n_snap)
                c["status"] = "sealed"
                c["dct"] = _dct(c["final_verdicts"])
                c["gc"] = _gc(c["final_verdicts"])
                n_sealed += 1

        # ---- condition 3: graduated cores never re-tilted --------------
        grad = [c for c in concepts if c["status"] == "graduated"]
        sealed = [c for c in concepts if c["status"] == "sealed"]
        empty = [c for c in concepts if c["status"] == "battery_empty"]
        nrt = all(
            np.array_equal(ternarize(c["acc"], c["m0"]).tobytes(),
                           c["grad_bytes"]) for c in grad)
        disjoint = not ({c["wid"] for c in grad}
                        & {c["wid"] for c in sealed})
        denom = len(concepts) - len(empty)
        if denom == 0:
            raise RuntimeError(
                "zero-instance gate — no concept has a battery")

        per_concept = []
        for c in concepts:
            e = {"wid": c["wid"], "status": c["status"],
                 "items": len(c.get("items", []))}
            if c["status"] != "battery_empty":
                e["dct"] = round(c["dct"], 4)
                e["gc"] = round(c["gc"], 4)
                e["loops"] = c["loops"]
            if c["status"] == "sealed":
                fv = c["final_verdicts"]
                e["final_verdicts"] = {v: fv.count(v) for v in VERDICTS}
                e["by_kind"] = _by_kind(c)
            per_concept.append(e)

        graded_loops = [c["grad_loop"] for c in grad]
        dct_vals = [c["dct"] for c in concepts
                    if c["status"] != "battery_empty"]
        gc_vals = [c["gc"] for c in concepts
                   if c["status"] != "battery_empty"]
        per_seed.append({
            "seed": seed,
            "concepts": len(concepts),
            "population_words": len(concepts),
            "original_constituents": n_constituents,
            "battery": bat,
            "battery_empty": len(empty),
            "denominator": denom,
            "graduated": len(grad),
            "sealed": len(sealed),
            "non_graduating": len(sealed),
            "grad_rate": round(len(grad) / denom, 6),
            "loops_to_graduation": {
                "mean": round(float(np.mean(graded_loops)), 2)
                if graded_loops else None,
                "median": round(float(np.median(graded_loops)), 2)
                if graded_loops else None},
            "dct_distribution": _quartiles(dct_vals),
            "gc_distribution": _quartiles(gc_vals),
            "per_loop_ms": loop_ms,
            "loops_run": n_snap,
            "never_retilt": bool(nrt),
            "graduated_sealed_disjoint": bool(disjoint),
            "per_concept": per_concept,
            "scoring_device": device, "scoring_strategy": strategy,
            "seconds": round(time.time() - t_seed, 1),
        })
        print(f"   seed {seed}: graduated {len(grad)}/{denom} "
              f"({100 * len(grad) / denom:.1f}%), sealed {len(sealed)}, "
              f"loops {n_snap}, {per_seed[-1]['seconds']}s, "
              f"never-re-tilt {nrt}", flush=True)

        del cb_i8
        _ROLE_CACHE.clear()

    # ---- pooled verdicts --------------------------------------------------
    if _zero_instance([r["denominator"] for r in per_seed]):
        raise RuntimeError("zero-instance gate — nothing to measure")
    pooled_grad = sum(r["graduated"] for r in per_seed)
    pooled_denom = sum(r["denominator"] for r in per_seed)
    pooled_rate = round(pooled_grad / pooled_denom, 6)
    checks = {
        "grad_ge_90_every_seed": all(
            r["graduated"] * GRAD_DEN >= GRAD_NUM * r["denominator"]
            for r in per_seed),
        "graduated_sealed_disjoint": all(
            r["graduated_sealed_disjoint"] for r in per_seed),
        "never_retilt": all(r["never_retilt"] for r in per_seed),
    }
    disclosures = [
        "G-R5 measures robustness to surface mutation, never rule "
        "extraction — the gate's own disclaimer (TRAINING section 4), "
        "stated before data so the result cannot later be read wider.",
        "battery mutants and glosses exist only in this run's memory: "
        "the purge audit below proves the written artifact carries no "
        "exemplar text.",
        "every cap-loser is sealed (the cap's seal procedure is "
        "unconditional), so non_graduating equals sealed by construction; "
        "both counts are published as the record row requires.",
        "SYNONYM skips are published by reason; a low SYNONYM score is "
        "the archived 0/5 job, not evidence against the representation.",
    ]
    result = {
        "gate": "G-R5",
        "namespace": "goal_gates",
        "date": "2026-10-08",
        "question": ("does the DCT regime graduate >= 90% of "
                     "battery-bearing concepts within 50 loops at "
                     "K = 1,024?"),
        "bars": {"graduated": 0.90, "graduated_rule": "every seed",
                 "dct": 0.95, "gc": 1.0, "loops": 50, "z": Z_STAR,
                 "note": ("frozen 2026-10-06 prose bars + 2026-10-08 "
                          "pre-registration table (commit 645c6ee), before "
                          "this runner existed")},
        "protocol": {
            "K": K_WORDS, "seeds": list(SEEDS), "loops": MAX_LOOPS,
            "trained_state": ("one float32 accumulator per concept from "
                              "the protocol-A original bundle; band "
                              "ceil(m0/4); re-ternarized each loop"),
            "battery": ("REORDER 4 seeded gloss permutations (m0>=2), "
                        "DROP one item per in-vocab constituent (m0>=2), "
                        "SYNONYM smallest eligible single-token synset "
                        "lemma; SHA-256 E1 digest seeds"),
            "answer": ("G-R4 verdict per mutant query (exact/ refused/ "
                       "wrong) at z* = 5.0"),
            "graduation": ("DCT >= 0.95 (integer-exact) AND GC = 1 - "
                           "H(verdicts)/ln N = 1.0 exactly"),
            "harvest": ("dV = role(w,t) x (V_target - V_wrong) on "
                        "disagreement dims x (1-DCT) into the float32 "
                        "state; V_target = best target row; V_wrong = "
                        "argmax unless target then strongest non-target"),
            "seal": ("per-dim strict majority over the scored-core "
                     "trajectory at the cap; no majority -> 0"),
        },
        "environment": env,
        "loader": {"extraction_equals_gr1_load_edges": True,
                   "stats": estats},
        "cross_checks": {"z_star": z_star, "g4_population": cross},
        "per_seed": per_seed,
        "pooled": {"graduated": pooled_grad, "denominator": pooled_denom,
                   "grad_rate": pooled_rate,
                   "sealed": sum(r["sealed"] for r in per_seed),
                   "battery_empty": sum(r["battery_empty"]
                                        for r in per_seed)},
        "disclosures": disclosures,
        "edge_stats": estats,
        "seconds_total": round(time.time() - t0, 1),
    }
    audit = audit_result(result, all_glosses, all_mutants)
    checks["purge_ok"] = (audit["leaf_non_label"] == 0
                          and audit["sequence_found"] == 0)
    result["purge_audit"] = audit
    result["checks"] = checks
    result["PASS"] = all(checks.values())
    return result


# ------------------------------------------------------------------ printing
def _f(v, spec=".4f") -> str:
    return "—" if v is None else format(v, spec)


def _print(r: dict) -> None:
    print("\n== G-R5 DCT graduation - "
          f"{r['environment'].get('gpu') or 'CPU'} ==")
    print(f"   z* = {r['bars']['z']}, K = {r['protocol']['K']}, seeds "
          f"{r['protocol']['seeds']}, cap {r['protocol']['loops']} loops")
    print(f"   {'seed':>4} {'pop':>5} {'items':>6} {'empty':>6} "
          f"{'grad':>5} {'seal':>5} {'grad%':>7} {'dct med':>8} "
          f"{'gc med':>8} {'ms/loop':>8}")
    for s in r["per_seed"]:
        gr = s["grad_rate"]
        gr_pct = _f(100 * gr if gr is not None else None, ".1f")
        ms_loop = _f(np.mean(s["per_loop_ms"]) if s["per_loop_ms"]
                     else None, ".0f")
        print(f"   {s['seed']:>4} {s['concepts']:>5} "
              f"{s['battery']['total']:>6} {s['battery_empty']:>6} "
              f"{s['graduated']:>5} {s['sealed']:>5} "
              f"{gr_pct:>7} "
              f"{_f(s['dct_distribution']['median']):>8} "
              f"{_f(s['gc_distribution']['median']):>8} "
              f"{ms_loop:>8}")
    p = r["pooled"]
    p_pct = _f(100 * p["grad_rate"] if p["grad_rate"] is not None
               else None, ".1f")
    print(f"   pooled: {p['graduated']}/{p['denominator']} graduated "
          f"({p_pct}%, bar >= 90% every seed), "
          f"sealed {p['sealed']}, battery_empty {p['battery_empty']}")
    ck = r["checks"]
    print(f"   checks: grad>=90 all seeds {ck['grad_ge_90_every_seed']} "
          f"- disjoint {ck['graduated_sealed_disjoint']} - "
          f"never-re-tilt {ck['never_retilt']} - purge {ck['purge_ok']}")
    x = r["cross_checks"]["g4_population"]
    print("   G-R4 population cross-check: " + ", ".join(
        f"seed{c['seed']}:{c['population_words']}w/{c['constituents']}c "
        f"{'OK' if c['match'] else 'MISMATCH'}" for c in x))
    a = r["purge_audit"]
    print(f"   purge audit: {a['leaf_strings_checked']} leaves "
          f"({a['leaf_non_label']} non-label), {a['sequence_texts_checked']} "
          f"sequences ({a['sequence_found']} found), "
          f"{a['single_token_texts_excluded_from_sequence_scan']} "
          "single-token texts covered by the leaf whitelist")
    print("   disclosures: " + "; ".join(r["disclosures"]))
    print(f"   -> {'PASS' if r['PASS'] else 'FAIL'}")


# --------------------------------------------------------------------- smoke
def smoke() -> bool:
    print("--- smoke: gr5_dct plumbing ---")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        mark = "PASS" if cond else "FAIL"
        print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
        ok = ok and bool(cond)
        return bool(cond)

    W = [f"EN-W-N-{i:06d}" for i in range(1, 7)]
    defs = {
        W[0]: {"gloss": "a domestic animal, kept as a pet",
               "lemmas": ["dog"]},
        W[1]: {"gloss": "an animal and domestic creature",
               "lemmas": ["domestic creature"]},
        W[2]: {"gloss": "the, a, animal", "lemmas": ["thing"]},
        W[3]: {"gloss": "a domestic Animal",
               "lemmas": ["animal", "animate being"]},
        W[4]: {"gloss": "a canine 5", "lemmas": ["watcher"]},
        W[5]: {"gloss": "a small dog", "lemmas": ["small dog"]},
    }
    lemma_index = {"domestic": [W[1]], "animal": [W[3]], "kept": [W[2]],
                   "pet": [W[1]], "creature": [W[0]], "canine": [W[4]],
                   "thing": [W[2]], "watcher": [W[2]], "dog": [W[5]],
                   "small": [W[5]]}
    vocab_pos = {w: j for j, w in enumerate(W)}

    # ---- extraction ----------------------------------------------------
    ext0 = _extract(W[0], _tokens(defs[W[0]]["gloss"]), lemma_index)
    check("extraction: G-R0 path, positions kept, OOV dropped",
          [(p, u) for p, u, _t in ext0]
          == [(1, "domestic"), (2, "animal"), (3, "kept"), (6, "pet")]
          and ext0[1][2] == [W[3]], str(ext0))
    orig0 = _in_vocab(ext0, vocab_pos)
    check("in-vocab filter keeps constituents with >=1 sense",
          len(orig0) == 4 and orig0[0][1] == [PRIM_ROWS + vocab_pos[W[1]]],
          str(orig0[:1]))
    ext3 = _extract(W[3], _tokens(defs[W[3]]["gloss"]), lemma_index)
    check("resolve tiers: Animal -> lower tier, lemma animal",
          [(u, t) for _p, u, t in ext3]
          == [("domestic", [W[1]]), ("animal", [W[3]])], str(ext3))

    # ---- synonym selection --------------------------------------------
    check("_synonym_for: lexicographically smallest eligible",
          _synonym_for("kept", [W[2]], {"a"}, defs, lemma_index)
          == ("thing", None))
    check("_synonym_for: multi-word-only lemmas -> not_single_token",
          _synonym_for("domestic", [W[1]], {"a"}, defs, lemma_index)
          == (None, "not_single_token"))
    check("_synonym_for: all single candidates in gloss -> in_gloss",
          _synonym_for("animal", [W[3]],
                       {"domestic", "animal", "kept", "as", "a", "pet"},
                       defs, lemma_index) == (None, "in_gloss"))
    check("_synonym_for: unresolved candidate -> unresolved",
          _synonym_for("kept", [W[2]], set(),
                       {**defs, W[2]: {"lemmas": ["ghostword"]}},
                       lemma_index) == (None, "unresolved"))
    check("_synonym_for: zero candidates -> no_candidate",
          _synonym_for("x", [W[2]], set(), {W[2]: {"lemmas": []}},
                       lemma_index) == (None, "no_candidate"))

    # ---- battery -------------------------------------------------------
    items0, bc0 = build_battery(W[0], _tokens(defs[W[0]]["gloss"]),
                                lemma_index, vocab_pos, defs, 1)
    check("battery: m0=4 -> 4 reorder + 4 drop + 1 synonym",
          (bc0["reorder"], bc0["drop"], bc0["synonym"], bc0["total"])
          == (4, 4, 1, 9), str(bc0))
    check("battery: skip reasons hand-counted",
          bc0["skipped_in_gloss"] == 1
          and bc0["skipped_not_single_token"] == 2
          and bc0["synonym_skipped"] == 3, str(bc0))
    syn0 = [it for it in items0 if it["kind"] == "synonym"][0]
    check("battery: SYNONYM substitutes kept -> thing in-vocab",
          ("thing", [PRIM_ROWS + vocab_pos[W[2]]]) in syn0["cons"],
          str(syn0["cons"]))
    reo0 = [it for it in items0 if it["kind"] == "reorder"]
    orig_set = [(u, tuple(c)) for u, c, _p in orig0]
    check("battery: REORDER mutants extract to the same constituent set",
          all(sorted((u, tuple(c)) for u, c in it["cons"]) ==
              sorted(orig_set) for it in reo0))
    drop0 = [it for it in items0 if it["kind"] == "drop"]
    check("battery: DROP k removes exactly that constituent",
          all(len(it["cons"]) == 3 for it in drop0)
          and ("domestic", tuple(drop0[0]["cons"][0][1])) not in
          [(u, tuple(c)) for u, c, _p in orig0[:0]]
          and drop0[0]["cons"][0][0] == "animal", str(drop0[0]["cons"]))
    items2, bc2 = build_battery(W[2], _tokens(defs[W[2]]["gloss"]),
                                lemma_index, vocab_pos, defs, 1)
    check("battery: m0=1 with only in-gloss synonym -> battery_empty",
          items2 == [] and bc2["total"] == 0
          and bc2["skipped_in_gloss"] == 1, str(bc2))
    items4, bc4 = build_battery(W[4], _tokens(defs[W[4]]["gloss"]),
                                lemma_index, vocab_pos, defs, 1)
    check("battery: m0=1 concept graduates via a single SYNONYM item",
          bc4["total"] == 1 and items4[0]["kind"] == "synonym"
          and items4[0]["cons"][0][0] == "watcher", str(items4))
    again, _ = build_battery(W[0], _tokens(defs[W[0]]["gloss"]),
                             lemma_index, vocab_pos, defs, 1)
    check("battery deterministic (same seed, same items)",
          again == items0)
    other, _ = build_battery(W[0], _tokens(defs[W[0]]["gloss"]),
                             lemma_index, vocab_pos, defs, 2)
    check("battery differs across seeds (seed actually used)",
          other != items0)
    p1 = _rng(1, "w", "reorder", 0).permutation(6)
    check("rng derivation deterministic + seed-keyed",
          np.array_equal(p1, _rng(1, "w", "reorder", 0).permutation(6))
          and not np.array_equal(p1, _rng(2, "w", "reorder", 0).permutation(6)))

    # ---- DCT / GC / graduation ----------------------------------------
    check("GC = 1.0 iff all verdicts identical",
          _gc(["exact"] * 5) == 1.0 and _gc(["exact"]) == 1.0
          and _gc(["exact"] * 3 + ["refused"]) < 1.0
          and _gc(["wrong"] * 4) == 1.0,
          f"{_gc(['exact'] * 3 + ['refused']):.4f}")
    check("DCT = fraction exact",
          abs(_dct(["exact", "exact", "refused", "wrong"]) - 0.5) < 1e-9)
    check("graduation: 19/20 exact but mixed verdicts -> NOT graduated",
          _graduates(["exact"] * 19 + ["refused"]) is False)
    check("graduation: 18/20 exact (DCT below bar) -> NOT graduated",
          _graduates(["exact"] * 18 + ["refused"] * 2) is False)
    check("graduation: all exact -> graduated",
          _graduates(["exact"] * 20) is True)
    check("graduation: consistently wrong (GC=1, DCT=0) -> NOT graduated",
          _graduates(["wrong"] * 20) is False)

    # ---- harvest mechanics --------------------------------------------
    row = np.array([5.0, 9.0, 3.0, -2.0])
    vt, vw = _vt_vw(row, [0, 2])
    check("_vt_vw: best target, argmax non-target",
          (vt, vw) == (0, 1), f"{vt},{vw}")
    vt2, vw2 = _vt_vw(row, [1, 3])
    check("_vt_vw: argmax is target -> strongest non-target",
          (vt2, vw2) == (1, 0), f"{vt2},{vw2}")
    role_t = np.array([1, -1, 1], dtype=np.int8)
    d = _harvest_delta(role_t, np.array([1, -1, 1], dtype=np.int8),
                       np.array([-1, -1, -1], dtype=np.int8))
    check("_harvest_delta = role x (Vt - Vw), hand case",
          list(d) == [2.0, 0.0, 2.0], str(list(d)))

    # end-to-end harvest through the real functions: a probe reading the
    # wrong row must flip to the target after harvests + re-ternarize.
    rng = np.random.default_rng(7)
    vt_row = rng.choice([-1, 1], size=D).astype(np.int8)
    vw_row = rng.choice([-1, 1], size=D).astype(np.int8)
    role_r = rng.choice([-1, 1], size=D).astype(np.int8)
    acc = np.float32(4) * (role_r.astype(np.float32)
                           * vw_row.astype(np.float32))
    m0 = 4
    for _ in range(5):
        acc = acc + 1.0 * _harvest_delta(role_r, vt_row, vw_row)
        core = ternarize(acc, m0)
    probe = (role_r * core).astype(np.int32)
    # int32 dots: an int8 np.dot would wrap 65,536 to 0 (mod 256) —
    # the gate itself never does this (score_probes is float32).
    dot_t = int(probe @ vt_row.astype(np.int32))
    dot_w = int(probe @ vw_row.astype(np.int32))
    check("harvest loop flips the probe to the target (real functions)",
          dot_t > dot_w, f"{dot_t} vs {dot_w}")

    # accumulator path byte-equal to G-R1's int16 bundle path
    cb = np.sign(rng.standard_normal((D, PRIM_ROWS + 2))).astype(np.int8)
    cols_ex = [[PRIM_ROWS, PRIM_ROWS + 1], [PRIM_ROWS + 1]]
    roles_ex = [np.sign(rng.standard_normal(D)).astype(np.int8)
                for _ in range(2)]
    b16 = np.zeros(D, dtype=np.int16)
    accf = np.zeros(D, dtype=np.float32)
    for role, cols in zip(roles_ex, cols_ex):
        fs = cb[:, cols].sum(axis=1, dtype=np.int16)
        b16 += role.astype(np.int16) * fs
        accf += role.astype(np.float32) * fs
    check("float32 accumulator ternarizes byte-equal to G-R1's int16 path",
          np.array_equal(ternarize(accf, 2), ternarize(b16, 2)))

    # ---- SEAL ----------------------------------------------------------
    c_pos = np.array([30, 10, 25, 0], dtype=np.int16)
    c_neg = np.array([10, 30, 25, 30], dtype=np.int16)
    sealed = _seal(c_pos, c_neg, 50)
    check("SEAL: strict majority kept, tie/noise -> 0",
          list(sealed) == [1, -1, 0, -1], str(list(sealed)))

    # ---- fold (shared with G-R4) --------------------------------------
    check("fold_query shared with G-R4",
          fold_query(["exact", "exact"]) == "exact"
          and fold_query(["exact", "refused"]) == "refused"
          and fold_query(["wrong", "refused"]) == "wrong")

    # ---- cross-checks --------------------------------------------------
    fake = {"population_words": 471, "constituents": 748}
    check("population cross-check passes on match",
          cross_check_population(1, 471, 748, fake)["match"] is True)
    raised = False
    try:
        cross_check_population(1, 471, 747, fake)
    except RuntimeError:
        raised = True
    check("population cross-check raises on mismatch", raised)

    # ---- purge audit ---------------------------------------------------
    glosses = ["a domestic animal, kept as a pet"]
    mutants = ["animal pet domestic a kept as a", "thing"]
    base = {"gate": "G-R5", "namespace": "goal_gates", "date": "2026-10-08",
            "question": "narrative", "bars": {"note": "narrative"},
            "protocol": {"battery": "narrative"},
            "environment": {"gpu": "NVIDIA GeForce thing"},
            "per_seed": [{"seed": 1, "wid_ok": W[0],
                          "status": "graduated"}],
            "disclosures": ["a domestic animal, kept as a pet"]}
    a1 = audit_result(base, glosses, mutants)
    check("purge audit clean on label-shaped result",
          a1["leaf_non_label"] == 0 and a1["sequence_found"] == 0,
          str(a1["leaf_examples"]))
    dirty = json.loads(json.dumps(base))
    dirty["per_seed"][0]["oops"] = "animal pet domestic a kept as a"
    a2 = audit_result(dirty, glosses, mutants)
    check("purge audit catches a mutant sequence in a data field",
          a2["sequence_found"] == 1, str(a2["sequence_found_examples"]))
    dirty2 = json.loads(json.dumps(base))
    dirty2["per_seed"][0]["oops"] = "some gloss text here"
    a3 = audit_result(dirty2, glosses, mutants)
    check("purge audit catches a non-label leaf in a data field",
          a3["leaf_non_label"] == 1, str(a3["leaf_examples"]))
    check("purge audit exempts narrative keys (no false positive)",
          a1["sequence_found"] == 0)

    # ---- zero-instance + printer --------------------------------------
    check("zero-instance detector",
          _zero_instance([0, 5]) and not _zero_instance([5, 5]))
    synth = {
        "environment": {"gpu": "synthetic GPU"},
        "bars": {"z": 5.0, "note": "n"},
        "protocol": {"K": 1024, "seeds": [1, 2, 3], "loops": 50},
        "per_seed": [
            {"seed": s, "concepts": 470, "battery": {"total": 3000},
             "battery_empty": 10, "denominator": 460, "graduated": 400,
             "sealed": 60, "non_graduating": 60, "grad_rate": 0.8696,
             "dct_distribution": {"median": 1.0},
             "gc_distribution": {"median": 1.0},
             "per_loop_ms": [100.0, 110.0]}
            for s in SEEDS],
        "pooled": {"graduated": 1200, "denominator": 1380,
                   "grad_rate": 0.8696, "sealed": 180,
                   "battery_empty": 30},
        "checks": {"grad_ge_90_every_seed": False,
                   "graduated_sealed_disjoint": True,
                   "never_retilt": True, "purge_ok": False},
        "cross_checks": {"g4_population": [
            {"seed": 1, "population_words": 471, "constituents": 748,
             "match": True}]},
        "purge_audit": {"leaf_strings_checked": 100, "leaf_non_label": 2,
                        "sequence_texts_checked": 3000,
                        "sequence_found": 1,
                        "single_token_texts_excluded_from_sequence_scan": 40},
        "disclosures": ["d1"],
        "PASS": False,
    }
    try:
        _print(synth)
        check("printer survives FAIL-shaped input", True)
    except Exception as exc:
        check("printer survives FAIL-shaped input", False, repr(exc))
    synth["per_seed"][0]["grad_rate"] = None
    synth["per_seed"][0]["dct_distribution"]["median"] = None
    synth["per_seed"][0]["per_loop_ms"] = []
    synth["pooled"]["grad_rate"] = None
    try:
        _print(synth)
        check("printer survives None-shaped input", True)
    except Exception as exc:
        check("printer survives None-shaped input", False, repr(exc))
    return ok


def main() -> int:
    result = run()
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    ledger.setdefault("goal_gates", {})["G-R5"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(os.path.join(RESULTS, "gr5_dct.json"), "w",
              encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    _print(result)
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())
