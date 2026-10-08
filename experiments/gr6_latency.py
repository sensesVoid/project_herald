"""G-R6 — regeneration and cost: latency vs activated shapes and vocabulary.

Pre-registered BEFORE this runner exists. The decision table is frozen in
TRAINING.md section 4 (2026-10-08, before any experiments/gr6_* file); this
docstring freezes the implementation choices that table leaves open.

AMENDMENT 2026-10-08 (logged in TRAINING section 7 BEFORE this version ran):
    the timing schedule and N grid were cut to a user-directed wall-clock
    budget of < 10 minutes per gate. The original uniform schedule (50
    warmups + >= 500 timed at each of nine N values) measured ~8.5 h wall.
    Decided after 7 timing points had been observed under the old protocol
    (seed 1, K = 1,024, N <= 64, no verdict, no results artifact) and with
    the old-protocol partial deleted so no mixed-protocol point can enter
    the record. Bars are UNCHANGED. The flatness direction was already
    fixed by arithmetic (reconstruct ~= 6 ms per uncached shape, so the
    N = 256 / N = 1 ratio lands in the hundreds against a 1.5x bar) and
    observed p95/median <= 1.1, so thinner sampling cannot flip a verdict
    with a 100x effect; N = 8 keeps the densest schedule because the
    100 ms vocabulary crossing sits near the budget.

  bars    flatness: at EVERY (seed x K) point,
              median total latency at activated N = 256
                  <= 1.5 x median total latency at N = 1.
          One failing point fails the gate (G-R1's all-points rule).
          budget: 100 ms median end-to-end query — the vocabulary curve's
          crossing against it is PUBLISHED, never a bar ("no crossing
          <= K = 15,360" is a valid report).

  workload    one full layer-1 query = goal.md's pipeline, timed in six
          stages that WRAP the existing layer-1 utilities (this runner
          times them, it does not reimplement them):

            1 reconstruct   clay.shape_key(i, tag) + clay.content(i, 8,
                            1024+K, tag) + clay.fields_to_vectors(cb, ...)
                            for EVERY one of the N named shapes, EVERY
                            cycle — keys are regenerated from their names
                            each query (E1: atoms always CPU), never
                            cached. The atom-call count per point is
                            counted from the actual calls and asserted
                            against cycles x N in smoke.
            2 bundle        clay.write(key, roles, fillers) for each of
                            the N shapes — goal.md section 4's "bundle N
                            concept shapes" superposed into the workspace
                            clay (the write path G4 timed). Device
                            transfer of this cycle's inputs happens here.
            3 bind          clay.activate(query_key) x roles — the first
                            half of clay.decode: one layer-1 query reads
                            ONE constituent (8 field probes), g4's
                            decode path split at the probe boundary.
            4 sparsify      pipe_budget.sparsify(probe, theta),
                            theta = THETA_FRAC x probe.std() — the
                            T-series harness's dead-zone ternariser.
            5 resonance     probes @ union codebook (decode's dot,
                            f16-resident GEMM on GPU) then gr1.row_z —
                            the z-gated readout; verdicts are computed
                            but never scored (timing only, per table).
            6 reset         clay.erase(key, roles, fillers) for each of
                            the N shapes — G4's exact-undo reset path;
                            the workspace returns to zeros (audited).

          total = wall of the whole cycle (all six + Python overhead),
          measured separately; sum-of-stage-medians and median overhead
          (total - sum, per query) are both published beside it.

  vocabulary  filler vocabulary = union of the 1,024 primitive rows and
          the K nested-prefix word atoms (gr1.build_codebook_i8 over
          gr1.sample_vocab — G-R1's own vocabulary, same word list in the
          same order; load_edges preserves defs order by construction, so
          list(load_definitions()["defs"]) is G-R1's list without paying
          for token resolution). At K = 15,360 the union is 16,384 rows =
          exactly the 4 GiB budget cap the K grid names. Shape i's
          fillers are drawn from this union: the knowledge base grows,
          the activated subset does not.

  shapes       the N named shapes of a (seed, K) point are the first N of
          one permutation of [0, K), seeded by SHA-256 of
          "gr6|{seed}|{K}" (E1's digest law) — nested across N so the
          N = 256 set contains the N = 1 set. Shape names carry the seed
          (tag "gr6:s{seed}") so the streams are disjoint across seeds.
          The same set is rebuilt from generators and re-superposed every
          cycle; M returns to zeros after every reset (audited after
          warmups and after the timed loop, outside the timers). roles
          (role:0..7) is the fixed role layout, generated ONCE at setup —
          it is not one of the N named shapes and its 13 ms per-query
          regeneration would tax a constant; disclosed rather than hidden.

  device      clay ops and the readout run on CUDA when present: the
          union codebook stays f16-RESIDENT on the GPU per (seed, K)
          (at max K it is 2.15 GB, within gr1's 60%-of-VRAM rule;
          benchmarked before this runner was written: GPU write
          0.66 ms/shape vs CPU 4.4, f16 readout 1.6 ms at 2,048 rows).
          CPU fallback is f32 and is recorded. Atoms, content and
          fields_to_vectors are ALWAYS CPU (E1 digest law — CUDA RNG
          must never touch an atom). CUBLAS_WORKSPACE_CONFIG is set for
          deterministic GEMMs. CUDA is synchronized immediately before
          and after every stage timer (unsynchronized GPU timing is
          fiction). Device, torch build and python are published.

  timing      per-N schedules (warmups, timed):
              N=1  -> (4, 40)    N=8 -> (5, 50)    N=256 -> (2, 6)
          [amended values — see AMENDMENT above]. Median AND p95 per
          stage and for total; the bar is on median total. The three
          codebooks are pre-built once per seed in a multiprocessing
          pool (each atom is seeded by its own name, so parallel
          generation is byte-identical to sequential; smoke asserts
          np.array_equal against the sequential builder). Build/upload
          are knowledge-base setup, never inside a query timer.

  record      per (seed, K, N): six stage medians/p95, total median/p95,
          sum-of-medians, median overhead, atom calls, reset audit;
          the activated-shape curve = flatness rows (seed, K,
          total@256, total@1, ratio); the vocabulary curve at N = 8 with
          the 100 ms crossing per seed; G-R2's ~32 ms/hop alongside
          (informational, never a bar); setup seconds published.

  pass        activated-shape curve flat at every seed x K (<= 1.5x),
          budget crossing published either way. The vocabulary curve is
          report-only: goal.md section 12 and falsification #6 predict it
          breaks — this gate measures WHERE.

Run:
  CUBLAS_WORKSPACE_CONFIG=:4096:8 .venv/Scripts/python.exe \
      experiments/gr6_latency.py --smoke    # ~30 s (includes pool)
  CUBLAS_WORKSPACE_CONFIG=:4096:8 .venv/Scripts/python.exe \
      experiments/gr6_latency.py            # < 10 min (amended protocol)

House pattern: main() writes results/gr6_latency.json, updates the ledger
under goal_gates.G-R6, prints, exits 0 on PASS / 1 on FAIL.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "experiments"))

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402

from clay import (  # noqa: E402
    N_ROLES,
    Clay,
    content,
    fields_to_vectors,
    roles_vector,
    shape_key,
)
from gr0_dictionary import load_definitions  # noqa: E402
from gr1_codebook import (  # noqa: E402
    K_POINTS,
    PRIM_ROWS,
    build_codebook_i8,
    row_z,
    sample_vocab,
)
from pipe_budget import THETA_FRAC, sparsify  # noqa: E402

# ---------------------------------------------------------------- frozen bars
SEEDS = (1, 2, 3)
N_GRID = (1, 8, 256)            # amended: bar needs 1 & 256, curve needs 8
VOCAB_N = 8                     # vocabulary curve at fixed activated N
BUDGET_MS = 100.0               # chosen pre-runner, disclosed (table)
FLAT_BAR = 1.5                  # total(N=256) <= 1.5 x total(N=1)
# (warmups, timed) per N — amended schedule, logged in TRAINING §7
SCHEDULE = {1: (4, 40), 8: (5, 50), 256: (2, 6)}
K_MAX = K_POINTS[-1]            # 15,360 = the 4 GiB budget cap
STAGES = ("reconstruct", "bundle", "bind", "sparsify", "resonance", "reset")
GR2_MS_PER_HOP = 32             # informational, never a bar

RESULT_PATH = os.path.join(RESULTS, "gr6_latency.json")
PARTIAL_PATH = os.path.join(ARTIFACTS, "gr6_partial.json")

AMENDMENT = ("timing schedule + N grid amended 2026-10-08 (TRAINING §7): "
             "user-directed < 10 min wall budget after 7 old-protocol "
             "timing points were observed and before any verdict; bars "
             "unchanged; old-protocol partial deleted")

# atom-call counter: proves reconstruction runs every cycle (no cache).
CALLS = {"shape_key": 0}


# ------------------------------------------------------------------- helpers
def _seed_of(name: str) -> int:
    """E1's digest law: SHA-256 name -> 64-bit seed."""
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")


def shape_rng(seed: int, k: int) -> np.random.Generator:
    """One permutation of [0, K) per (seed, K); N grids take its prefix."""
    return np.random.default_rng(_seed_of(f"gr6|{seed}|{k}"))


def _stats(values: list) -> dict:
    a = np.asarray(values, dtype=np.float64)
    return {"median": round(float(np.median(a)), 4),
            "p95": round(float(np.percentile(a, 95)), 4)}


class _Timer:
    """CUDA-synchronized stage timer: sync before, run, sync after."""

    def __init__(self, use_cuda: bool):
        self.use_cuda = use_cuda

    def __call__(self, fn):
        if self.use_cuda:
            import torch
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        out = fn()
        if self.use_cuda:
            import torch
            torch.cuda.synchronize()
        return out, (time.perf_counter() - t0) * 1e3


# ------------------------------------------------- parallel codebook builders
def _cb_build_worker(args) -> str:
    """Build one seed's union codebook and save it; called in a pool.

    Byte-identical to the sequential builder: every atom is seeded by its
    own name (E1), so generation order and process are irrelevant.
    """
    seed, k_build = args
    words = list(load_definitions()["defs"])
    vids = [words[i] for i in sample_vocab(len(words), k_build, seed)]
    cb = build_codebook_i8(vids)
    path = os.path.join(ARTIFACTS, f"gr6_cb_s{seed}.npy")
    np.save(path, cb)
    return path


def build_codebooks(seeds, k_build: int) -> tuple:
    """(paths_by_seed, mode). Parallel pool, sequential fallback."""
    paths = {}
    try:
        from multiprocessing import Pool
        jobs = [(s, k_build) for s in seeds]
        with Pool(len(jobs)) as pool:
            outs = pool.map(_cb_build_worker, jobs)
        for s, p in zip(seeds, outs):
            paths[s] = p
        return paths, "parallel pool (per-atom seeded, byte-identical)"
    except Exception as exc:                                  # pragma: no cover
        print(f"   pool build failed ({exc!r}); sequential fallback",
              flush=True)
        for s in seeds:
            paths[s] = _cb_build_worker((s, k_build))
        return paths, "sequential fallback"


# ------------------------------------------------------------------ one query
def cycle(clay_ws: Clay, sel: list, tag: str, cb_t, cb_rd, roles_dev,
          rows: int, device, use_cuda: bool, timer: _Timer) -> dict:
    """One full layer-1 query. Returns dict of stage milliseconds."""
    import torch
    ts = {}
    keys, fills = [], []
    state = {}

    # -- 1 reconstruct (CPU generators, never cached) -----------------------
    def _reconstruct():
        for i in sel:
            keys.append(shape_key(int(i), tag=tag))
            CALLS["shape_key"] += 1
            fields = content(int(i), N_ROLES, rows, tag=tag)
            fills.append(fields_to_vectors(cb_t, fields, n_entries=rows))

    _, ts["reconstruct"] = timer(_reconstruct)

    # -- 2 bundle: transfer this cycle's inputs, superpose into the clay ----
    kd = fd = None

    def _bundle():
        nonlocal kd, fd
        kd = [k.to(device) for k in keys]
        fd = [f.to(device) for f in fills]
        for k, f in zip(kd, fd):
            clay_ws.write(k, roles_dev, f)

    _, ts["bundle"] = timer(_bundle)

    # -- 3 bind: activate the query key x roles (decode's probe half) -------
    def _bind():
        x = clay_ws.activate(kd[0])
        state["probes"] = (x.unsqueeze(0) * roles_dev).to(torch.float32)

    _, ts["bind"] = timer(_bind)

    # -- 4 sparsify: dead-zone ternarisation (T-series harness) ------------
    def _sparsify():
        p = state["probes"]
        state["sparse"] = sparsify(p, THETA_FRAC * p.std())

    _, ts["sparsify"] = timer(_sparsify)

    # -- 5 resonance: union-codebook readout + z ----------------------------
    def _resonance():
        p16 = state["sparse"].to(cb_rd.dtype)
        scores = (p16 @ cb_rd).to(torch.float32)
        state["z"] = row_z(scores.cpu().numpy())     # computed, never scored

    _, ts["resonance"] = timer(_resonance)

    # -- 6 reset: exact erase of this cycle's writes ------------------------
    def _reset():
        for k, f in zip(kd, fd):
            clay_ws.erase(k, roles_dev, f)

    _, ts["reset"] = timer(_reset)

    return {s: round(ts[s], 4) for s in STAGES}


def cycle_timed(clay_ws: Clay, sel: list, tag: str, cb_t, cb_rd, roles_dev,
                rows, device, use_cuda: bool, timer: _Timer) -> dict:
    """cycle() plus the measured total: wall of the WHOLE cycle
    (six stages + the Python overhead between them)."""
    if use_cuda:
        import torch
        torch.cuda.synchronize()
    t0 = time.perf_counter()
    ts = cycle(clay_ws, sel, tag, cb_t, cb_rd, roles_dev, rows, device,
               use_cuda, timer)
    if use_cuda:
        import torch
        torch.cuda.synchronize()
    ts["total"] = round((time.perf_counter() - t0) * 1e3, 4)
    return ts


# ------------------------------------------------------------------ run point
def run_point(seed: int, k: int, n: int, setup: dict, roles_dev,
              *, warmups: int, reps: int, use_cuda: bool,
              log: str = "") -> dict:
    """Time one (seed, K, N) point: warmups untimed, then reps queries."""
    import torch
    device = setup["device"]
    rows = setup["rows"]
    cb_t, cb_rd = setup["cb_t"], setup["cb_rd"]
    tag = f"gr6:s{seed}"

    sel = shape_rng(seed, k).permutation(k)[:n].tolist()
    clay_ws = Clay()
    if use_cuda:
        clay_ws.M = clay_ws.M.to(device)
    timer = _Timer(use_cuda)

    CALLS["shape_key"] = 0
    for _ in range(warmups):
        cycle_timed(clay_ws, sel, tag, cb_t, cb_rd, roles_dev, rows,
                    device, use_cuda, timer)
    zero_warm = bool((clay_ws.M == 0).all())

    raw = [cycle_timed(clay_ws, sel, tag, cb_t, cb_rd, roles_dev, rows,
                       device, use_cuda, timer) for _ in range(reps)]
    atom_calls = CALLS["shape_key"]
    zero_end = bool((clay_ws.M == 0).all())

    stages = {s: _stats([r[s] for r in raw]) for s in STAGES}
    totals = _stats([r["total"] for r in raw])
    sum_med = round(sum(stages[s]["median"] for s in STAGES), 4)
    overhead = _stats([r["total"] - sum(r[s] for s in STAGES) for r in raw])
    rec = {
        "seed": seed, "K": k, "N": n, "codebook_rows": rows,
        "queries_timed": reps, "warmups": warmups,
        "stages": stages,
        "total": totals,
        "sum_of_stage_medians": sum_med,
        "overhead_median": overhead["median"],
        "atom_calls": atom_calls,
        "atom_calls_expected": (warmups + reps) * n,
        "reset_audit_zeros": bool(zero_warm and zero_end),
        "device": ("cuda-f16-resident" if use_cuda else "cpu-f32"),
    }
    if log:
        print(f"   {log} med total {totals['median']:.2f} ms "
              f"(p95 {totals['p95']:.2f}), atom calls {atom_calls}",
              flush=True)
    return rec


# ------------------------------------------------------------------- assemble
def flatness_rows(points: list, k_points) -> list:
    """Activated-shape curve: total(256) vs total(1) at every seed x K."""
    rows = []
    for seed in sorted({p["seed"] for p in points}):
        for k in k_points:
            lo = [p for p in points if p["seed"] == seed and p["K"] == k
                  and p["N"] == 1]
            hi = [p for p in points if p["seed"] == seed and p["K"] == k
                  and p["N"] == 256]
            if not lo or not hi:
                continue
            t1 = lo[0]["total"]["median"]
            t256 = hi[0]["total"]["median"]
            ratio = round(t256 / t1, 3) if t1 else None
            rows.append({"seed": seed, "K": k,
                         "total_n1_ms": t1, "total_n256_ms": t256,
                         "ratio": ratio,
                         "pass": bool(ratio is not None
                                      and ratio <= FLAT_BAR)})
    return rows


def vocab_curve(points: list) -> dict:
    """Vocabulary curve at fixed N = VOCAB_N + the 100 ms crossing."""
    curve, crossings = [], {}
    for seed in sorted({p["seed"] for p in points}):
        pts = sorted([p for p in points if p["seed"] == seed
                      and p["N"] == VOCAB_N], key=lambda p: p["K"])
        seq = [{"K": p["K"], "total_median_ms": p["total"]["median"],
                "total_p95_ms": p["total"]["p95"]} for p in pts]
        curve.append({"seed": seed, "points": seq})
        cross = next((s["K"] for s in seq
                      if s["total_median_ms"] > BUDGET_MS), None)
        crossings[str(seed)] = (f"K = {cross}" if cross is not None
                                else f"no crossing <= K = {K_MAX}")
    return {"curve": curve, "crossing": crossings}


def run(seeds=SEEDS, k_points=K_POINTS, n_grid=N_GRID, *,
        schedule=None, partial_path=PARTIAL_PATH) -> dict:
    ensure_dirs()
    t_start = time.time()
    print("== G-R6 latency: setup ==", flush=True)
    schedule = dict(schedule or SCHEDULE)
    assert set(schedule) == set(n_grid), "schedule must cover the N grid"

    import torch
    use_cuda = torch.cuda.is_available()
    gpu_name = (torch.cuda.get_device_name(0) if use_cuda else None)
    device = torch.device("cuda") if use_cuda else torch.device("cpu")

    roles_dev = roles_vector("role:", N_ROLES).to(device).to(torch.int32)

    partial = {}
    if partial_path and os.path.exists(partial_path):
        with open(partial_path, encoding="utf-8") as fh:
            partial = json.load(fh).get("points", {})
        print(f"   checkpoint: {len(partial)} point(s) restored", flush=True)

    def save_partial() -> None:
        if not partial_path:
            return
        tmp = partial_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"points": partial}, fh)
        os.replace(tmp, partial_path)

    # -- phase A: parallel codebook build (knowledge-base setup) -----------
    k_build = max(k_points)
    t0 = time.time()
    cb_paths, build_mode = build_codebooks(seeds, k_build)
    build_s = time.time() - t0
    setup_secs = build_s
    print(f"== codebooks built in {build_s:.1f}s ({build_mode}, "
          f"up to {PRIM_ROWS + k_build} rows per seed) ==", flush=True)

    points = []
    t_grid = time.time()
    for seed in seeds:
        cb_max = np.load(cb_paths[seed])
        for k in k_points:
            rows = PRIM_ROWS + k
            cb_k = cb_max[:, :rows]                            # nested prefix
            t0 = time.time()
            cb_t = torch.from_numpy(cb_k)                      # CPU int8 view
            if use_cuda:
                cb_rd = torch.from_numpy(np.ascontiguousarray(cb_k)).to(
                    device=device, dtype=torch.float16)
            else:
                cb_rd = torch.from_numpy(np.ascontiguousarray(cb_k)).float()
            setup = {"device": device, "rows": rows,
                     "cb_t": cb_t, "cb_rd": cb_rd}
            setup_secs += time.time() - t0
            for n in n_grid:
                key = f"{seed}|{k}|{n}"
                if key in partial:
                    points.append(partial[key])
                    continue
                warmups, reps = schedule[n]
                t0 = time.time()
                rec = run_point(seed, k, n, setup, roles_dev,
                                warmups=warmups, reps=reps,
                                use_cuda=use_cuda,
                                log=f"seed {seed} K={k} N={n}:")
                rec["point_seconds"] = round(time.time() - t0, 1)
                partial[key] = rec
                points.append(rec)
                save_partial()
                done = len(partial)
                total = len(seeds) * len(k_points) * len(n_grid)
                rate = (time.time() - t_grid) / max(done, 1)
                eta = rate * (total - done)
                print(f"   point {done}/{total}, eta {eta / 60:.1f} min",
                      flush=True)
            if use_cuda:
                del cb_rd
                torch.cuda.empty_cache()
        del cb_max
        # seed codebook files stay until main() finishes (smoke reads the
        # seed-91 file for the byte-equality check); regenerable either way.

    flat = flatness_rows(points, k_points)
    vcurve = vocab_curve(points)
    checks = {
        "flat_every_seed_k": bool(flat) and all(r["pass"] for r in flat),
        "crossing_published": all(vcurve["crossing"].values()),
    }
    disclosures = [
        AMENDMENT,
        "timing only: verdicts are computed (z via row_z) but never scored "
        "against ground truth; the sparsification stage alters probe "
        "numerics vs production decode, as goal.md's pipeline requires",
        "roles (role:0..7) generated once at setup: fixed layout, not one "
        "of the N named shapes; keys, content and fillers regenerate every "
        "cycle (atom_calls published per point, equal to cycles x N)",
        "codebook build + GPU upload are knowledge-base setup, published as "
        "setup_seconds, never inside a query timer",
        f"budget {BUDGET_MS:.0f} ms chosen pre-runner (goal.md section 12 "
        "names no number); crossings published, never barred",
        f"G-R2 ~{GR2_MS_PER_HOP} ms/hop alongside, informational only",
        "device transfers for a cycle's inputs count inside bundle; reset "
        "consumes the resident copies",
    ]
    result = {
        "gate": "G-R6",
        "namespace": "goal_gates",
        "date": "2026-10-08",
        "question": ("does a full layer-1 query stay flat as the activated "
                     "set grows to 256 shapes, and where does the "
                     "vocabulary curve cross 100 ms?"),
        "bars": {"flatness": f"total(N=256) <= {FLAT_BAR}x total(N=1) at "
                             "every seed x K",
                 "budget_ms": BUDGET_MS,
                 "budget_is_bar": False},
        "protocol": {
            "seeds": list(seeds), "K_points": list(k_points),
            "N_grid": list(n_grid), "vocab_curve_N": VOCAB_N,
            "schedule": {str(n): {"warmups": w, "timed": r}
                         for n, (w, r) in sorted(schedule.items())},
            "stages": list(STAGES),
            "query_readout": ("first named shape, 8 field probes "
                              "(g4's decode path split at the probes)"),
            "bundle": "clay.write x N (goal.md section 4 superposition)",
            "reset": "clay.erase x N, zeros audited after warmups + timed",
            "shape_sets": ("SHA-256('gr6|seed|K') permutation prefix of "
                           "[0, K), nested across N, names tagged per seed"),
            "vocab": ("union 1,024 primitive rows + K nested-prefix word "
                      "atoms (G-R1's sample_vocab + build_codebook_i8)"),
            "codebook_build": build_mode,
            "sync": "CUDA synchronized before and after every stage timer",
        },
        "environment": {
            "python": sys.version.split()[0],
            "torch": torch.__version__,
            "cuda_available": bool(use_cuda),
            "device": str(device),
            "gpu": gpu_name,
            "readout": "cuda f16 resident" if use_cuda else "cpu f32",
            "vram_bytes": (torch.cuda.get_device_properties(0).total_memory
                           if use_cuda else None),
            "atoms_generated_on": "cpu (E1 digest law)",
            "cublas_workspace_config": os.environ.get(
                "CUBLAS_WORKSPACE_CONFIG"),
        },
        "setup_seconds": round(setup_secs, 1),
        "per_point": sorted(points, key=lambda p: (p["seed"], p["K"], p["N"])),
        "flatness": flat,
        "vocabulary_curve": vcurve,
        "informational": {"gr2_ms_per_hop": GR2_MS_PER_HOP},
        "disclosures": disclosures,
        "checks": checks,
        "seconds_total": round(time.time() - t_start, 1),
    }
    result["PASS"] = bool(checks["flat_every_seed_k"])
    return result


# ------------------------------------------------------------------- printing
def _print(r: dict) -> None:
    env = r["environment"]
    print("\n== G-R6 regeneration and cost - "
          f"{env.get('gpu') or 'CPU'} ({env['readout']}) ==")
    p = r["protocol"]
    sched = ", ".join(f"N={n}: {s['warmups']}+{s['timed']}"
                      for n, s in sorted(p["schedule"].items(),
                                         key=lambda kv: int(kv[0])))
    print(f"   seeds {p['seeds']}, K {p['K_points']}, N {p['N_grid']}; "
          f"schedule (amended) {sched}")
    print(f"   setup {r['setup_seconds']:.1f}s ({p['codebook_build']})")
    print(f"   {'seed':>4} {'K':>6} {'tot N=1':>9} {'tot N=256':>10} "
          f"{'ratio':>7}  flat")
    for row in r["flatness"]:
        mark = "OK" if row["pass"] else "FAIL"
        ratio = "-" if row["ratio"] is None else f"{row['ratio']:.2f}"
        print(f"   {row['seed']:>4} {row['K']:>6} "
              f"{row['total_n1_ms']:>8.2f} {row['total_n256_ms']:>9.2f} "
              f"{ratio:>7}  {mark}")
    print("   vocabulary curve (N = 8), median total ms:")
    for seq in r["vocabulary_curve"]["curve"]:
        cells = "  ".join(f"K{pt['K']}:{pt['total_median_ms']:.1f}"
                          for pt in seq["points"])
        cross = r["vocabulary_curve"]["crossing"][str(seq["seed"])]
        print(f"     seed {seq['seed']}: {cells}  -> {cross}")
    n8 = next((x for x in r["per_point"]
               if x["N"] == r["protocol"]["vocab_curve_N"]), None)
    if n8:
        print(f"   stage medians at N = {r['protocol']['vocab_curve_N']} "
              f"(seed {n8['seed']}, K = {n8['K']}):")
        for s in STAGES:
            print(f"     {s:<12} {n8['stages'][s]['median']:>8.3f} ms "
                  f"(p95 {n8['stages'][s]['p95']:.3f})")
        print(f"     {'total':<12} {n8['total']['median']:>8.3f} ms "
              f"(p95 {n8['total']['p95']:.3f})")
    print(f"   G-R2 reference: ~{r['informational']['gr2_ms_per_hop']} "
          "ms/hop (informational, never a bar)")
    ck = r["checks"]
    print(f"   checks: flat every seed x K {ck['flat_every_seed_k']} - "
          f"crossing published {ck['crossing_published']}")
    print("   disclosures: " + "; ".join(r["disclosures"]))
    print(f"   -> {'PASS' if r['PASS'] else 'FAIL'}  "
          f"({r['seconds_total']:.0f}s)")


# --------------------------------------------------------------------- smoke
def smoke() -> bool:
    print("--- smoke: gr6_latency plumbing ---")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        mark = "PASS" if cond else "FAIL"
        print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
        ok = ok and bool(cond)
        return bool(cond)

    # ---- parallel build byte-equality (before any run) -------------------
    t0 = time.time()
    words = list(load_definitions()["defs"])
    vids91 = [words[i] for i in sample_vocab(len(words), 1024, 91)]
    seq_cb = build_codebook_i8(vids91)
    check("sequential builder smoke", seq_cb.shape == (65536, 1024 + 1024),
          f"{seq_cb.shape}")

    t0 = time.time()
    r = run(seeds=(91,), k_points=(1024,), n_grid=(1, 8, 256),
            schedule={1: (1, 5), 8: (1, 5), 256: (1, 5)},
            partial_path=None)
    check("mini run completes (incl. pool build)", True,
          f"{time.time() - t0:.1f}s")
    pool_file = os.path.join(ARTIFACTS, "gr6_cb_s91.npy")
    if check("pool build wrote the codebook file",
             os.path.exists(pool_file)):
        pool_cb = np.load(pool_file)
        check("parallel build byte-equal to sequential (E1 per-atom seed)",
              pool_cb.shape == seq_cb.shape and np.array_equal(pool_cb, seq_cb),
              f"{pool_cb.shape}")
        os.remove(pool_file)
    del seq_cb

    pts = r["per_point"]
    check("one point per N (3 total)", len(pts) == 3, f"got {len(pts)}")
    p256 = next(p for p in pts if p["N"] == 256)
    check("every stage recorded with median+p95",
          all(s in p256["stages"] and "median" in p256["stages"][s]
              and "p95" in p256["stages"][s] for s in STAGES))
    check("all medians finite and >= 0",
          all(p["stages"][s]["median"] >= 0 and p["total"]["median"] >= 0
              for p in pts for s in STAGES))
    check("overhead (total - sum of stages) >= -0.5 ms",
          all(p["overhead_median"] >= -0.5 for p in pts),
          f"min {min(p['overhead_median'] for p in pts):.3f} ms")
    check("reset audit: workspace zeros after warmups + timed",
          all(p["reset_audit_zeros"] for p in pts))
    check("reconstruction never cached: counted calls == cycles x N",
          all(p["atom_calls"] == p["atom_calls_expected"] == 6 * p["N"]
              for p in pts),
          f"N=256: {p256['atom_calls']} == 6 x 256")
    check("union codebook rows = 1,024 + K",
          all(p["codebook_rows"] == PRIM_ROWS + p["K"] for p in pts))
    check("flatness row present with ratio",
          len(r["flatness"]) == 1 and (r["flatness"][0]["ratio"] or 0) > 0,
          f"ratio {r['flatness'][0]['ratio']}")
    check("vocabulary curve + crossing published",
          len(r["vocabulary_curve"]["curve"]) == 1
          and "91" in r["vocabulary_curve"]["crossing"],
          r["vocabulary_curve"]["crossing"]["91"])
    check("amendment disclosed in result",
          any("amended 2026-10-08" in d for d in r["disclosures"]))
    check("PASS is a bool computed from the flatness bar",
          isinstance(r["PASS"], bool),
          f"PASS={r['PASS']} (expected False: atom floor >> 1.5x)")
    try:
        json.dumps(r)
        check("result JSON-serializable", True)
    except Exception as exc:
        check("result JSON-serializable", False, repr(exc))
    try:
        _print(r)
        check("printer survives smoke result", True)
    except Exception as exc:
        check("printer survives smoke result", False, repr(exc))
    check("smoke wrote no result/partial files",
          not os.path.exists(PARTIAL_PATH))
    return ok


def main() -> int:
    result = run()
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    ledger.setdefault("goal_gates", {})["G-R6"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    if os.path.exists(PARTIAL_PATH):
        os.remove(PARTIAL_PATH)
    for seed in SEEDS:                       # regenerable codebook files
        p = os.path.join(ARTIFACTS, f"gr6_cb_s{seed}.npy")
        if os.path.exists(p):
            os.remove(p)
    _print(result)
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())
