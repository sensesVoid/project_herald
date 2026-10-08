"""G-R1 — codebook sizing, the blocking gate (TRAINING.md section 4).

Pre-registered BEFORE this runner exists. The decision table is frozen in
TRAINING.md section 4 (2026-10-07, before this file); this docstring freezes
the implementation choices that table leaves open:

  bars    PASS <=> some K within the 4 GiB budget has
            top-1 >= 95%   (correct / all in-vocab-target probes;
                            refusals count against accuracy)
          AND field-FP <= 1%
          AND wrong == 0    (layer-1 law 2: exact-or-refuse, never wrong)
          measured per K over ALL 3 seeds — one failing vocabulary fails the
          K point.  K* = largest passing K.  z bar comes from the
          recalibration rule below; z = 6.5 published alongside only.

  calib   smallest z in {4.0, 4.5, ..., 8.0} with wrong == 0 and fp <= 1%
          on the pooled calibration population (seeds 91, 92, 93 at
          K = 4,096, full population).  Calibration seeds are disjoint from
          verdict seeds (1, 2, 3), so no verdict point is also a calibration
          point.  If no candidate satisfies the rule, the gate FAILs loudly.

  FP note (disclosed, not hidden): under protocol A every non-target row is
          a never-written row for that probe, so "accepted non-target
          winner" (wrong) and "false positive" are the same event — fp =
          wrong / n.  Both bars are published as the spec words them;
          wrong == 0 is the binding one.  A stricter per-row z statistic
          (max non-target z per probe) is published as the ternary-probe
          noise ceiling, informational only.

  bundle  word w's bundle = its IN-VOCAB-TARGET edges only (the induced
          subgraph at K: the top-K codebook defines the world it measures).
          Edges whose token resolves to no in-vocab sense are COUNTED and
          never written — naming them is the deferred "must answer"
          arm (hash-shard / hierarchical / refuse), gated separately.
          bundle = sum over edges of role(w,t) ⊗ F_t   (int16 counters)
          role(w,t) = atom(f"{w_id}:{used_lemma}")      (R-DEF, §2.1)
          F_t       = sum of atom(sense) over in-vocab senses of t
                      (POS-agnostic lemma index, as published by G-R0)
          core(w)   = ternarize(bundle, t = ⌈m/4⌉), m = #edges  (§2's "K
                      edges" — written m so it cannot collide with
                      codebook-K).  Probe for edge t = role(w,t) ⊗ core(w),
                      ternary by construction; NO snap of a bind product
                      (A-9.1).  Score = dot/D against the union codebook;
                      z = (best − mean of rest)/std of rest per probe.

  vocab   nested prefix: per seed, one permutation of the full word set;
          K = first K of it.  Sampled (WordNet has no frequencies), 3 seeds.

  device  scoring runs on the GPU (RTX 3050, 4 GiB) when present — K points
          whose codebook exceeds ~60% of VRAM stream in 4,096-row blocks;
          falls back to CPU for a point on OOM.  ATOMS ARE ALWAYS GENERATED
          ON THE CPU: they are SHA-256 → seed → torch CPU generator, frozen
          byte-for-byte by E1's digests; CUDA RNG produces different values
          and must never touch an atom.  Device, strategy, and torch build
          are published in every result.  CUBLAS_WORKSPACE_CONFIG is set for
          deterministic GEMMs.  No timing bar: G-R1 has none.

Run:
  .venv/Scripts/python.exe experiments/gr1_codebook.py --smoke    # seconds
  .venv/Scripts/python.exe experiments/gr1_codebook.py           # ~1-1.5 h
      (atom generation is the CPU floor: ~3.4 ms × ~40k calls; the max-K
      point holds ~67k probes and ~4.4 GB of scores, so both buffers are
      disk-backed memmaps in .artifacts.  Background it and read the log.)

Amendment 2026-10-08 (disclosed): the first launch was hard-killed by an
    OS process teardown mid K=8192 seed=2 (no traceback, `finally` never
    ran) and, because results are written only at the end, left zero
    artifact behind.  A per-point crash checkpoint
    (.artifacts/gr1_partial.json, atomic write) was added so a relaunch
    resumes instead of re-scoring.  PROGRESS PERSISTENCE ONLY: points are
    deterministic (seeded vocab permutation, CPU atoms frozen by E1), so a
    resumed run equals an uninterrupted one; no bar, seed, protocol, or
    measurement changed.  main() deletes it once results are written.

House pattern: main() writes results/gr1_codebook.json, updates the ledger
under goal_gates.G-R1, prints, exits 0 on PASS / 1 on FAIL.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from e0_registry import DETERMINERS, PRONOUNS, REGISTRY_PATH  # noqa: E402
from gr0_dictionary import load_definitions, resolve_token  # noqa: E402

import clay  # noqa: E402  (imports torch — after the CUBLAS env var)

D = clay.D
PRIM_ROWS = 1024
ROW_BYTES = D * 4                     # 262,144 float32
RAM_BAR_BYTES = 4 * 2**30             # 4 GiB, decided 2026-10-07 (TRAINING §4)
K_POINTS = (1024, 2048, 4096, 8192, 15360)   # 15,360 = budget cap
SEEDS = (1, 2, 3)
CALIB_SEEDS = (91, 92, 93)
CALIB_K = 4096
Z_GRID = tuple(round(4.0 + 0.5 * i, 1) for i in range(9))   # 4.0 .. 8.0
TOP1_BAR = 0.95
FP_BAR = 0.01
WRONG_BAR = 0
LAYER1_Z = 6.5                         # published for comparison, never verdict
BATCH = 256
BLOCK_COLS = 4096                      # GPU streaming block for big codebooks

# Big points hold ~67k probes and ~4.4 GB of scores — far past what the box
# can keep in heap — so both buffers are disk-backed memmaps, trimmed to the
# actual probe count (core-empty words are dropped after the count pass).
PROBES_PATH = os.path.join(ARTIFACTS, "gr1_probes.tmp.npy")
SCORES_PATH = os.path.join(ARTIFACTS, "gr1_scores.tmp.npy")
PARTIAL_PATH = os.path.join(ARTIFACTS, "gr1_partial.json")


# ------------------------------------------------------------------- loaders

def load_edges() -> tuple:
    """(edges, stats): edges[wid] = [(used_lemma, [target sense ids]), ...].

    Same resolution path as G-R0 (stop-class tokens dropped, resolve tiers
    unchanged) so the two gates cannot disagree about what an edge is.
    """
    defs = load_definitions()["defs"]
    with open(REGISTRY_PATH, encoding="utf-8") as fh:
        lemma_index = json.load(fh)["lemma_index"]
    stop = set(PRONOUNS) | set(DETERMINERS)
    edges = {}
    stats = {"tokens_resolved": 0, "tokens_stop": 0, "tokens_oov": 0}
    for wid, entry in defs.items():
        out = []
        for tok in _tokens(entry["gloss"]):
            low = tok.lower()
            if low in stop or tok.isdigit():
                stats["tokens_stop"] += 1
                continue
            tier, targets, used = resolve_token(tok, lemma_index)
            if targets:
                out.append((used, targets))
                stats["tokens_resolved"] += 1
            else:
                stats["tokens_oov"] += 1
        edges[wid] = out
    return edges, stats


def _tokens(gloss: str) -> list:
    import re
    return re.findall(r"[A-Za-z0-9]+(?:[-'’][A-Za-z0-9]+)*", gloss)


def sample_vocab(n_words: int, k: int, seed: int) -> np.ndarray:
    """Nested prefix: one permutation per seed, first k of it."""
    return np.random.default_rng(seed).permutation(n_words)[:k]


# ------------------------------------------------------------ representation

def ternarize(bundle: np.ndarray, m: int) -> np.ndarray:
    """core = sign with zero band, threshold t = ceil(m/4) (§2). int8 out."""
    t = math.ceil(m / 4)
    core = np.where(np.abs(bundle) >= t, np.sign(bundle), 0)
    return core.astype(np.int8)


def row_z(scores: np.ndarray) -> np.ndarray:
    """z for every row: (s_r − mean of rest)/std of rest. f64 math."""
    r = scores.shape[0]
    s1 = scores.sum(dtype=np.float64)
    s2 = np.square(scores).sum(dtype=np.float64)
    s = scores.astype(np.float64)
    rest_n = r - 1
    mean_r = (s1 - s) / rest_n
    var_r = (s2 - s * s) / rest_n - mean_r * mean_r
    var_r = np.maximum(var_r, 1e-12)
    return (s - mean_r) / np.sqrt(var_r)


# ------------------------------------------------------------- codebook + GPU

def build_codebook_i8(vocab_ids: list) -> np.ndarray:
    """(D, PRIM+k) int8: primitives f:0..f:1023 then vocab atoms. CPU atoms."""
    k = len(vocab_ids)
    cb = np.empty((D, PRIM_ROWS + k), dtype=np.int8)
    for i in range(PRIM_ROWS):
        a = clay.atom(f"f:{i}")
        cb[:, i] = np.sign(a.numpy()).astype(np.int8)
    for j, wid in enumerate(vocab_ids):
        a = clay.atom(wid)
        cb[:, PRIM_ROWS + j] = np.sign(a.numpy()).astype(np.int8)
    return cb


def _gpu():
    """(torch, device) or (None, 'cpu')."""
    import torch
    if torch.cuda.is_available():
        return torch, torch.device("cuda")
    return None, "cpu"


def score_probes(probes, cb_i8: np.ndarray, log: str = "") -> tuple:
    """(scores f32 (n,R) memmap, device_used, strategy).

    probes int8 (n, D) built on CPU; cb int8 host.  GPU when available:
    full upload if the f32 codebook fits ~60% of VRAM, else 4,096-column
    blocks with all probes batched through each block.  CPU fallback on OOM.
    Scores land in a memmap: a max-K point is ~4.4 GB, too big for heap.
    """
    import torch
    n = probes.shape[0]
    r = cb_i8.shape[1]
    if os.path.exists(SCORES_PATH):       # crash leftover; may be locked
        try:
            os.remove(SCORES_PATH)
        except OSError:
            pass
    scores = np.lib.format.open_memmap(SCORES_PATH, mode="w+",
                                       dtype=np.float32, shape=(n, r))
    cb_bytes = r * D * 4
    do_gpu = torch.cuda.is_available()
    strategy = "cpu"
    if do_gpu:
        vram = torch.cuda.get_device_properties(0).total_memory
        strategy = "gpu-full" if cb_bytes <= 0.60 * vram else "gpu-blocks"

    def run(mode: str) -> None:
        if mode == "gpu-full":
            cb_g = torch.from_numpy(np.ascontiguousarray(cb_i8)).to(
                device="cuda", dtype=torch.float32)
            for i in range(0, n, BATCH):
                pb = torch.from_numpy(
                    probes[i:i + BATCH].astype(np.float32)).to("cuda")
                scores[i:i + BATCH] = (pb @ cb_g).cpu().numpy()
            del cb_g
            torch.cuda.empty_cache()
        elif mode == "gpu-blocks":
            for b0 in range(0, r, BLOCK_COLS):
                b1 = min(b0 + BLOCK_COLS, r)
                blk = torch.from_numpy(np.ascontiguousarray(cb_i8[:, b0:b1])).to(
                    device="cuda", dtype=torch.float32)
                for i in range(0, n, BATCH):
                    pb = torch.from_numpy(
                        probes[i:i + BATCH].astype(np.float32)).to("cuda")
                    scores[i:i + BATCH, b0:b1] = (pb @ blk).cpu().numpy()
                del blk
            torch.cuda.empty_cache()
        else:  # cpu
            cb_c = torch.from_numpy(np.ascontiguousarray(cb_i8)).float()
            for i in range(0, n, BATCH):
                pb = torch.from_numpy(probes[i:i + BATCH].astype(np.float32))
                scores[i:i + BATCH] = (pb @ cb_c).numpy()
            del cb_c

    if do_gpu:
        try:
            run(strategy)
            return scores, "cuda", strategy
        except (RuntimeError, torch.cuda.OutOfMemoryError) as exc:
            print(f"    GPU {strategy} failed ({exc}); falling back to CPU",
                  flush=True)
            torch.cuda.empty_cache()
    run("cpu")
    return scores, "cpu", "cpu"


# ------------------------------------------------------------------- points

def _in_edges(wid: str, edges: dict, vocab_pos: dict) -> tuple:
    """(in_edges, out_count): the single source of truth for what counts as
    an in-vocab edge — used identically by the count pass and the fill pass."""
    in_e = []
    out = 0
    for used, sense_ids in edges.get(wid, ()):
        cols = [PRIM_ROWS + vocab_pos[s] for s in sense_ids
                if s in vocab_pos]
        if cols:
            in_e.append((used, cols))
        else:
            out += 1
    return in_e, out


def build_probes(word_ids: list, edges: dict, cb_i8: np.ndarray,
                 vocab_pos: dict) -> tuple:
    """Phase 1: every in-vocab edge -> probe, into a disk-backed memmap.

    Returns (probes_memmap, n_actual, targets, counts).  Pass 1 counts the
    upper bound without touching an atom; pass 2 fills.  Counts: out-of-vocab
    edges, words with no in-vocab edge, empty cores (dropped, published).
    """
    counts = {"probes": 0, "edges_out_of_vocab": 0,
              "words_no_probe": 0, "core_empty": 0}
    n_max = 0
    for wid in word_ids:
        in_e, out = _in_edges(wid, edges, vocab_pos)
        counts["edges_out_of_vocab"] += out
        if not in_e:
            counts["words_no_probe"] += 1
            continue
        n_max += len(in_e)
    probes = np.lib.format.open_memmap(PROBES_PATH, mode="w+",
                                       dtype=np.int8, shape=(n_max, D))
    targets = []
    fill = 0
    for wid in word_ids:
        in_e, _ = _in_edges(wid, edges, vocab_pos)
        if not in_e:
            continue
        bundle = np.zeros(D, dtype=np.int16)
        roles = []
        for used, cols in in_e:
            role = np.sign(clay.atom(f"{wid}:{used}").numpy()).astype(np.int8)
            roles.append(role)
            f_sum = cb_i8[:, cols].sum(axis=1, dtype=np.int16)
            bundle += (role.astype(np.int16) * f_sum)
        core = ternarize(bundle, len(in_e))
        if not core.any():
            counts["core_empty"] += 1
            continue
        for (used, cols), role in zip(in_e, roles):
            probes[fill] = (role * core).astype(np.int8)  # ternary, no snap
            targets.append(cols)
            fill += 1
    counts["probes"] = fill
    probes.flush()
    return probes, fill, targets, counts


def _close_mm(mm) -> None:
    """Close a memmap's file handle so Windows will let us delete it."""
    if mm is not None and hasattr(mm, "_mmap") and mm._mmap is not None:
        mm._mmap.close()


def score_records(scores, targets: list) -> dict:
    """Per-probe records: winner z, winner-is-target, max non-target z."""
    n = len(targets)
    r = scores.shape[1]
    z_w = np.empty(n, dtype=np.float32)
    z_nt = np.empty(n, dtype=np.float32)
    is_t = np.empty(n, dtype=bool)
    for i in range(n):
        s = scores[i]
        winner = int(np.argmax(s))
        z = row_z(s)
        z_w[i] = z[winner]
        mask = np.zeros(r, dtype=bool)
        mask[targets[i]] = True
        is_t[i] = mask[winner]
        z_nt[i] = z[~mask].max()
    return {"z_winner": z_w, "winner_is_target": is_t, "z_nontarget_max": z_nt}


def run_point(k: int, seed: int, word_ids_all: list, edges: dict) -> tuple:
    t0 = time.time()
    vocab = sample_vocab(len(word_ids_all), k, seed)
    word_ids = [word_ids_all[i] for i in vocab]
    vocab_pos = {w: j for j, w in enumerate(word_ids)}
    cb_i8 = build_codebook_i8(word_ids)
    probes, n_actual, targets, counts = build_probes(
        word_ids, edges, cb_i8, vocab_pos)
    t_build = time.time() - t0
    t1 = time.time()
    device, strategy = "none", "none"
    try:
        if n_actual:
            scores, device, strategy = score_probes(probes[:n_actual], cb_i8)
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
    finally:
        _close_mm(probes)
        try:
            os.remove(PROBES_PATH)
        except OSError:
            pass
    meta = {
        "K": k, "seed": seed,
        "codebook_rows": PRIM_ROWS + k,
        "codebook_bytes": (PRIM_ROWS + k) * ROW_BYTES,
        "within_ram_bar": (PRIM_ROWS + k) * ROW_BYTES <= RAM_BAR_BYTES,
        "words_in_vocab": k,
        **counts,
        "scoring_device": device, "scoring_strategy": strategy,
        "build_seconds": round(t_build, 1),
        "score_seconds": round(time.time() - t1, 1),
    }
    print(f"    K={k} seed={seed}: {counts['probes']} probes, "
          f"{counts['edges_out_of_vocab']} out-of-vocab edges, "
          f"{device}/{strategy}, build {t_build:.0f}s score "
          f"{meta['score_seconds']}s", flush=True)
    return rec, meta


# --------------------------------------------------------------- evaluation

def evaluate(rec: dict, z_star: float | None) -> dict:
    z, t = rec["z_winner"], rec["winner_is_target"]
    n = len(z)
    if n == 0 or z_star is None:
        return {"probes": n, "correct": 0, "refused": 0, "wrong": 0,
                "top1": None, "fp_rate": None}
    accepted = z >= z_star
    correct = int(np.sum(accepted & t))
    wrong = int(np.sum(accepted & ~t))
    refused = int(np.sum(~accepted))
    return {"probes": n, "correct": correct, "refused": refused,
            "wrong": wrong, "top1": correct / n, "fp_rate": wrong / n}


def calibrate(pooled: list) -> dict:
    z = np.concatenate([p["z_winner"] for p in pooled])
    t = np.concatenate([p["winner_is_target"] for p in pooled])
    sweep = {}
    chosen = None
    for c in Z_GRID:
        accepted = z >= c
        wrong = int(np.sum(accepted & ~t))
        fp = wrong / len(z)
        sweep[f"{c:.1f}"] = {"wrong": wrong, "fp_rate": fp}
        if chosen is None and wrong == WRONG_BAR and fp <= FP_BAR:
            chosen = c
    ceiling = float(max(p["z_nontarget_max"].max() for p in pooled)) \
        if pooled else None
    return {"z_star": chosen, "sweep": sweep,
            "calibration_probes": int(len(z)),
            "calibration_seeds": list(CALIB_SEEDS),
            "calibration_K": CALIB_K,
            "ternary_noise_ceiling_z": ceiling,
            "note": ("smallest grid z with wrong==0 and fp<=1% on pooled "
                     "calibration; layer-1 z=6.5 never used as verdict")}


# --------------------------------------------------------------------- run

def _load_partial() -> dict:
    """Crash-resume state: finished calibration + finished curve points."""
    empty = {"calib": None, "points": []}
    if not os.path.exists(PARTIAL_PATH):
        return empty
    try:
        with open(PARTIAL_PATH, encoding="utf-8") as fh:
            state = json.load(fh)
        return {"calib": state.get("calib"),
                "points": list(state.get("points") or [])}
    except (OSError, ValueError, TypeError):
        return empty


def _save_partial(state: dict) -> None:
    """Atomic persist so a kill mid-write cannot corrupt the checkpoint."""
    tmp = PARTIAL_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh)
    os.replace(tmp, PARTIAL_PATH)


def run() -> dict:
    ensure_dirs()
    t0 = time.time()
    print("== G-R1: load edges (G-R0 path) ==", flush=True)
    edges, estats = load_edges()
    import torch
    gpu_name = (torch.cuda.get_device_name(0)
                if torch.cuda.is_available() else None)
    env = {"python": sys.version.split()[0], "numpy": np.__version__,
           "torch": torch.__version__, "cuda": torch.cuda.is_available(),
           "gpu": gpu_name,
           "vram_bytes": (torch.cuda.get_device_properties(0).total_memory
                          if torch.cuda.is_available() else None),
           "atoms_generated_on": "cpu (E1 digest law)"}

    n_words = len(edges)
    word_ids_all = list(edges)

    state = _load_partial()
    print("== calibration (seeds 91-93 at K=4096) ==", flush=True)
    if state["calib"] is not None:
        calib = state["calib"]
        print("   checkpoint: calibration restored, not re-scored", flush=True)
    else:
        calib_recs = []
        for seed in CALIB_SEEDS:
            rec, _meta = run_point(CALIB_K, seed, word_ids_all, edges)
            calib_recs.append(rec)
        calib = calibrate(calib_recs)
        state["calib"] = calib
        _save_partial(state)
    z_star = calib["z_star"]
    print(f"   z* = {z_star} (noise ceiling z {calib['ternary_noise_ceiling_z']})",
          flush=True)

    print("== K curve (seeds 1-3) ==", flush=True)
    points = state["points"]
    done = {(p["K"], p["seed"]) for p in points}
    for k in K_POINTS:
        for seed in SEEDS:
            if (k, seed) in done:
                print(f"    K={k} seed={seed}: checkpoint hit, skipped",
                      flush=True)
                continue
            rec, meta = run_point(k, seed, word_ids_all, edges)
            v = evaluate(rec, z_star)
            v65 = evaluate(rec, LAYER1_Z)
            meta["verdict"] = v
            meta["verdict_at_layer1_z_6_5"] = v65
            meta["meets_bars"] = bool(
                z_star is not None and v["top1"] is not None
                and v["top1"] >= TOP1_BAR and v["wrong"] <= WRONG_BAR
                and v["fp_rate"] <= FP_BAR)
            meta["within_ram_bar"] = meta["within_ram_bar"]
            points.append(meta)
            _save_partial(state)

    # per-K verdict: ALL seeds must meet the bars at that K
    per_k = {}
    for k in K_POINTS:
        ps = [p for p in points if p["K"] == k]
        per_k[str(k)] = {
            "all_seeds_meet": all(p["meets_bars"] for p in ps),
            "seed_top1": [p["verdict"]["top1"] for p in ps],
            "seed_wrong": [p["verdict"]["wrong"] for p in ps],
            "codebook_bytes": ps[0]["codebook_bytes"],
            "codebook_gib": round(ps[0]["codebook_bytes"] / 2**30, 3),
        }
    passing = [k for k in K_POINTS if per_k[str(k)]["all_seeds_meet"]]
    k_star = max(passing) if passing else 0
    passed = z_star is not None and k_star > 0

    result = {
        "gate": "G-R1",
        "namespace": "goal_gates",
        "date": "2026-10-07",
        "question": ("how large a word codebook reconstructs edge-target "
                     "identity at >=95% top-1, <=1% FP, wrong 0, inside a "
                     "4 GiB RAM budget?"),
        "bars": {
            "top1": TOP1_BAR, "fp": FP_BAR, "wrong": WRONG_BAR,
            "ram_budget_bytes": RAM_BAR_BYTES,
            "z_bar": "recalibrated on ternary probes (see calibration)",
        },
        "calibration": calib,
        "environment": env,
        "edge_stats": estats,
        "K_points": points,
        "per_K": per_k,
        "K_star": k_star,
        "passing_K": passing,
        "seconds_total": round(time.time() - t0, 1),
        "PASS": passed,
    }
    return result


# ------------------------------------------------------------------ printing

def _print(r: dict) -> None:
    cal = r["calibration"]
    print("\n== G-R1 codebook sizing -- "
          f"{r['environment']['gpu'] or 'CPU only'} ==")
    print(f"   calibration: z* {cal['z_star']} on {cal['calibration_probes']} "
          f"probes (seeds {cal['calibration_seeds']}), ternary noise ceiling "
          f"z {cal['ternary_noise_ceiling_z']}")
    print(f"   {'K':>6} {'rows':>6} {'GiB':>6} {'probes/seed':>12} "
          f"{'top-1 by seed':>28} {'wrong':>10}  meets")
    for k in K_POINTS:
        pk = r["per_K"][str(k)]
        ps = [p for p in r["K_points"] if p["K"] == k]
        tops = "/".join(
            ("—" if v["top1"] is None else f"{v['top1']:.3f}")
            for v in (p["verdict"] for p in ps))
        wrong = sum(p["verdict"]["wrong"] for p in ps)
        print(f"   {k:>6} {pk['codebook_bytes'] // ROW_BYTES and (1024 + k):>6} "
              f"{pk['codebook_gib']:>6.3f} {ps[0]['verdict']['probes']:>12} "
              f"{tops:>28} {wrong:>10}  "
              f"{'YES' if pk['all_seeds_meet'] else 'no'}")
    print(f"   K* = {r['K_star']} words "
          f"({r['per_K'].get(str(r['K_star']), {}).get('codebook_gib', 0)} GiB "
          f"with primitives) against a 4.000 GiB bar")
    print(f"   layer-1 z=6.5 comparison (not the verdict bar): "
          + ", ".join(
              f"K{k}:{sum(p['verdict_at_layer1_z_6_5']['wrong'] for p in r['K_points'] if p['K'] == k)}w"
              for k in K_POINTS))
    print(f"   -> {'PASS' if r['PASS'] else 'FAIL'}")


# -------------------------------------------------------------------- smoke

def smoke() -> bool:
    print("--- smoke: gr1_codebook plumbing ---")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        mark = "PASS" if cond else "FAIL"
        print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
        ok = ok and bool(cond)
        return bool(cond)

    # ternarize: hand-computed
    b = np.array([3, -3, 2, -2, 1, -1, 0], dtype=np.int16)
    core = ternarize(b, 8)          # t = ceil(8/4) = 2
    check("ternarize threshold ceil(m/4)",
          list(core) == [1, -1, 1, -1, 0, 0, 0], str(list(core)))
    core1 = ternarize(np.array([1, -1], dtype=np.int16), 1)  # t = 1
    check("ternarize m=1 keeps both", list(core1) == [1, -1])

    # z: hand-computed for [3,1,0,0]: rest of row 0 = mean .3333 std .9428
    z = row_z(np.array([3.0, 1.0, 0.0, 0.0]))
    expect0 = (3 - 1 / 3) / math.sqrt(((1 + 0 + 0) / 3) - (1 / 3) ** 2)
    check("row_z winner matches hand computation",
          abs(z[0] - expect0) < 1e-9, f"{z[0]:.6f} vs {expect0:.6f}")
    check("row_z row equal to rest-mean is exactly 0",
          abs(z[1]) < 1e-9, str(z.round(3)))

    # vocab sampling: deterministic, nested prefix, disjoint seeds
    v1 = sample_vocab(1000, 100, 1)
    check("sample_vocab deterministic",
          (v1 == sample_vocab(1000, 100, 1)).all())
    check("sample_vocab nested prefix",
          (sample_vocab(1000, 50, 1) == v1[:50]).all())
    check("sample_vocab seeds differ",
          not (v1 == sample_vocab(1000, 100, 2)).all())
    check("sample_vocab no repeats", len(set(v1)) == 100)

    # evaluation + calibration on synthetic records
    rec = {"z_winner": np.array([7.0, 7.0, 3.0, 7.0]),
           "winner_is_target": np.array([True, False, False, True]),
           "z_nontarget_max": np.array([6.9, 6.9, 3.0, 6.0])}
    v = evaluate(rec, 6.0)
    check("evaluate: correct/refused/wrong split",
          v["correct"] == 2 and v["wrong"] == 1 and v["refused"] == 1,
          str(v))
    cal = calibrate([rec])
    check("calibrate picks smallest grid z that refuses the wrong accept",
          cal["z_star"] == 7.5, str(cal["z_star"]))  # 7.0 accepts z=7 wrong;
    # 7.5 refuses every 7.0 -> wrong 0, fp 0
    cal_none = calibrate([{"z_winner": np.array([9.0]),   # wrong above the
                           "winner_is_target": np.array([False]),  # whole grid
                           "z_nontarget_max": np.array([9.0])}])
    check("calibrate fails loudly when a confident wrong survives all z",
          cal_none["z_star"] is None)

    # scoring end-to-end through whatever device is present: a basis-vector
    # probe must return exactly row 0 of the codebook (int-valued dot).
    rng = np.random.default_rng(0)
    cb_t = rng.integers(-1, 2, size=(32, 64)).astype(np.int8)
    pr_t = np.zeros((4, 32), dtype=np.int8)
    pr_t[:, 0] = 1
    sc_t, dev_t, strat_t = score_probes(pr_t, cb_t)
    check("scoring: basis probe == codebook row 0, exact",
          np.allclose(sc_t, cb_t[0].astype(np.float32)),
          f"device {dev_t}/{strat_t}")
    check("scoring returns finite scores", np.isfinite(sc_t).all())
    _close_mm(sc_t)          # Windows locks the file until the mmap closes
    del sc_t
    if os.path.exists(SCORES_PATH):
        os.remove(SCORES_PATH)

    # full point path on a hand-built mini corpus: count pass -> memmap fill
    # -> score -> records -> cleanup (the path that crashed once already).
    fake_edges = {"w1": [("dog", ["EN-W-N-000001"]),
                         ("cat", ["EN-W-N-999999"])],
                  "w2": [("dog", ["EN-W-N-000001"])]}
    fake_pos = {"EN-W-N-000001": 0}
    cb_f = rng.integers(-1, 2, size=(D, PRIM_ROWS + 1)).astype(np.int8)
    prb, n_act, tgt, cnt = build_probes(
        ["w1", "w2"], fake_edges, cb_f, fake_pos)
    try:
        check("build_probes count+fill agree",
              n_act == 2 and cnt["probes"] == 2
              and cnt["edges_out_of_vocab"] == 1,
              str(cnt))
        sc2, dev2, st2 = score_probes(prb[:n_act], cb_f)
        rec2 = score_records(sc2, tgt)
        check("records aligned with probes",
              len(rec2["z_winner"]) == 2
              and np.isfinite(rec2["z_winner"]).all()
              and len(rec2["z_nontarget_max"]) == 2)
        _close_mm(sc2)
    finally:
        _close_mm(prb)
        for pth in (PROBES_PATH, SCORES_PATH):
            if os.path.exists(pth):
                os.remove(pth)
    check("temp memmaps cleaned up",
          not os.path.exists(PROBES_PATH) and not os.path.exists(SCORES_PATH))

    # printer on FAIL-shaped synthetic result
    synth = {"environment": {"gpu": "synthetic GPU"},
             "calibration": {"z_star": 4.5, "calibration_probes": 10,
                             "calibration_seeds": [91],
                             "ternary_noise_ceiling_z": 5.2},
             "K_points": [
                 {"K": k, "verdict": {"probes": 10, "top1": 0.9, "wrong": 0},
                  "verdict_at_layer1_z_6_5": {"wrong": 1}} for k in K_POINTS],
             "per_K": {str(k): {"all_seeds_meet": False,
                                "codebook_bytes": (1024 + k) * ROW_BYTES,
                                "codebook_gib": (1024 + k) * ROW_BYTES / 2**30}
                       for k in K_POINTS},
             "K_star": 0, "PASS": False}
    try:
        _print(synth)
        check("printer survives FAIL-shaped input", True)
    except Exception as exc:
        check("printer survives FAIL-shaped input", False, repr(exc))
        return False
    return ok


def main() -> int:
    result = run()
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    ledger.setdefault("goal_gates", {})["G-R1"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(os.path.join(RESULTS, "gr1_codebook.json"), "w",
              encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    try:
        os.remove(PARTIAL_PATH)      # results landed; checkpoint served its purpose
    except OSError:
        pass
    _print(result)
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())
