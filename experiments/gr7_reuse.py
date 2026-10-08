"""G-R7 — bounded reuse: does the workspace make query latency flat?

Pre-registered BEFORE this runner exists. The decision table is frozen in
TRAINING.md section 4 (2026-10-08, before any experiments/gr7_* file);
this docstring freezes the implementation choices that table leaves open:

  bars    warm arm (arm W) flat at every seed x K:
              median total(N=256) <= 1.5 x median total(N=1)
          AND workspace mechanism <= 1 MiB (1,048,576 bytes) per active
          set. Cold arm, arm R and the amortization arithmetic are
          published, never barred (table's pass row).

  arms    every (seed, K, N) point times THREE arms:

    cold (informational)  each cycle gets a FRESH seeded set and runs
        G-R6's full pipeline (reconstruct N, bundle, bind, sparsify,
        resonance, erase). 2 warmups + 4 timed. The fresh set of cycle
        i is the rotation-by-i prefix of the point's permutation
        (SHA-256('gr7|seed|K') permutation of [0,K) — the table's
        construction; rotation gives every cycle a deterministic fresh
        composition; sets overlap, which is fine for TIMING cost and is
        disclosed). Published as a per-(seed,K,N) cross-check against
        G-R6's totals (results/gr6_latency.json; set construction
        differs, distribution identical).
    warm / arm W (BAR)    one set built ONCE per point via the full
        pipeline (untimed; set-build seconds published), then queries
        run against the resident workspace: regenerate the ONE target
        key (set[0], G-R6's readout convention; CPU atom, E1),
        restore the snapshot (M.copy_), bind, sparsify, resonance.
        Stages timed: keygen, restore, bind, sparsify, resonance.
        10 warmups + 50 timed. The snapshot stays resident — that IS
        the reuse; teardown (drop snapshot + zero M + audit) runs after
        the arm, outside timers.
    arm R (diagnostic)    name-keyed LRU of expanded shapes (int8 key +
        8 x D int8 fillers = 589,824 bytes/entry; capacity 512 =
        288 MiB exactly, published), warm-arm timing only, N in
        {1, 256}; 2 warmups + 8 timed; G-R6's six stages with the
        reconstruct stage consulting the LRU (hit = O(1), miss = full
        generator + store). Expected to STILL fail flatness — write/
        erase ~1.7 ms/shape survive any reconstruction cache — the arm
        publishes the reconstruction-vs-activation decomposition and
        never enters the verdict.

  workspace    the bundled clay state M for the active set: one int16
          snapshot (131,072 bytes), restored by device copy. Memory
          bar accounting = snapshot + set ids (8 x N bytes); the target
          key is regenerated per query and never retained; fillers are
          never retained by arm W. RAM-only, never persisted (§11).

  teardown    drop the snapshot, zero M, audit zeros. The exact-erase
          path (re-derive + erase) belongs to G4's gate and is not
          re-billed here — disclosed: re-deriving 256 shapes just to
          erase them would tax the < 10 min wall budget for no new
          evidence.

  amortization    the arms are reuse-length endpoints; per point
          publish cold/R + warm x (R-1)/R for R in {1,2,4,8,16,32,64}
          plus the smallest R landing under the 100 ms budget
          (informational arithmetic, never barred).

  timing    CUDA synchronized before/after every stage timer (G-R6's
          rule); median AND p95 per stage and total; device, torch,
          python published; whole run < 10 min wall (user-directed,
          standing). Harness carries from G-R6: parallel codebook build
          (per-atom seeded, byte-equality asserted in smoke), union
          codebook 1,024+K rows f16-resident, CPU atoms (E1 digest
          law), per-point crash checkpoint (.artifacts/gr7_partial.json,
          deterministic points, resume without re-timing). A-9.1
          untouched — the snapshot is M, never a bind product.

  audits    warm: M == snapshot byte-exact after warmups and after the
          timed loop; teardown zeros; atom calls counted from real
          calls (cold = cycles x N, arm R = misses = one set-fill, warm
          = cycles — one target key per query); cold distinct-set count
          == cycles; LRU hit rate during timed loops == 100%.

Run:
  CUBLAS_WORKSPACE_CONFIG=:4096:8 .venv/Scripts/python.exe \
      experiments/gr7_reuse.py --smoke     # ~40 s (incl. pool build)
  CUBLAS_WORKSPACE_CONFIG=:4096:8 .venv/Scripts/python.exe \
      experiments/gr7_reuse.py             # < 10 min

House pattern: main() writes results/gr7_reuse.json, updates the ledger
under goal_gates.G-R7, prints, exits 0 on PASS / 1 on FAIL.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from collections import OrderedDict

import numpy as np

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "experiments"))

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402

from clay import (  # noqa: E402
    D,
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
N_GRID = (1, 8, 256)
FLAT_BAR = 1.5                  # warm arm: total(256) <= 1.5 x total(1)
MEM_BAR = 1_048_576             # 1 MiB per active set
SNAPSHOT_BYTES = D * 2          # 131,072 int16
ENTRY_BYTES = D * 9             # key int8 + 8 x D int8 fillers = 589,824
LRU_CAP = 512                   # 288 MiB exactly at full capacity
COLD_SCHEDULE = (2, 4)          # (warmups, timed) — table frozen
W_SCHEDULE = (10, 50)
R_SCHEDULE = (2, 8)
R_N_GRID = (1, 256)             # arm R runs only at bar-relevant N
AMORT_R = (1, 2, 4, 8, 16, 32, 64)
BUDGET_MS = 100.0               # informational amortization target (G-R6's)

COLD_STAGES = ("reconstruct", "bundle", "bind", "sparsify", "resonance",
               "reset")
W_STAGES = ("keygen", "restore", "bind", "sparsify", "resonance")

RESULT_PATH = os.path.join(RESULTS, "gr7_reuse.json")
PARTIAL_PATH = os.path.join(ARTIFACTS, "gr7_partial.json")
GR6_RESULT = os.path.join(RESULTS, "gr6_latency.json")

CALLS = {"shape_key": 0}        # real atom-call counter (audited)


# ------------------------------------------------------------------- helpers
def _seed_of(name: str) -> int:
    """E1's digest law: SHA-256 name -> 64-bit seed."""
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")


def point_perm(seed: int, k: int) -> np.ndarray:
    """The point's permutation of [0, K) — the table's frozen construction."""
    return np.random.default_rng(_seed_of(f"gr7|{seed}|{k}")).permutation(k)


def warm_set(perm: np.ndarray, n: int) -> list:
    return perm[:n].astype(int).tolist()


def cold_set(perm: np.ndarray, n: int, cycle: int) -> list:
    """Fresh deterministic composition per cycle: rotation-by-i prefix."""
    return np.roll(perm, -cycle)[:n].astype(int).tolist()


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


class LRU:
    """Name-keyed LRU of (int8 key, int8 fillers); capacity in entries.

    Retained bytes are published, never assumed: len x ENTRY_BYTES.
    """

    def __init__(self, cap: int):
        self.cap = cap
        self.d: OrderedDict = OrderedDict()
        self.hits = 0
        self.misses = 0

    def get(self, key):
        if key in self.d:
            self.d.move_to_end(key)
            self.hits += 1
            return self.d[key]
        self.misses += 1
        return None

    def put(self, key, value) -> None:
        self.d[key] = value
        self.d.move_to_end(key)
        if len(self.d) > self.cap:
            self.d.popitem(last=False)

    @property
    def bytes(self) -> int:
        return len(self.d) * ENTRY_BYTES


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
    path = os.path.join(ARTIFACTS, f"gr7_cb_s{seed}.npy")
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
def cycle_cold(clay_ws: Clay, sel: list, tag: str, cb_t, cb_rd, roles_dev,
               rows: int, device, use_cuda: bool, timer: _Timer) -> dict:
    """G-R6's full pipeline on a fresh set. Returns stage ms."""
    import torch
    ts = {}
    keys, fills = [], []
    state = {}

    def _reconstruct():
        for i in sel:
            keys.append(shape_key(int(i), tag=tag))
            CALLS["shape_key"] += 1
            fields = content(int(i), N_ROLES, rows, tag=tag)
            fills.append(fields_to_vectors(cb_t, fields, n_entries=rows))

    _, ts["reconstruct"] = timer(_reconstruct)
    kd = fd = None

    def _bundle():
        nonlocal kd, fd
        kd = [k.to(device) for k in keys]
        fd = [f.to(device) for f in fills]
        for k, f in zip(kd, fd):
            clay_ws.write(k, roles_dev, f)

    _, ts["bundle"] = timer(_bundle)

    def _bind():
        x = clay_ws.activate(kd[0])
        state["probes"] = (x.unsqueeze(0) * roles_dev).to(torch.float32)

    _, ts["bind"] = timer(_bind)

    def _sparsify():
        p = state["probes"]
        state["sparse"] = sparsify(p, THETA_FRAC * p.std())

    _, ts["sparsify"] = timer(_sparsify)

    def _resonance():
        p16 = state["sparse"].to(cb_rd.dtype)
        scores = (p16 @ cb_rd).to(torch.float32)
        state["z"] = row_z(scores.cpu().numpy())

    _, ts["resonance"] = timer(_resonance)

    def _reset():
        for k, f in zip(kd, fd):
            clay_ws.erase(k, roles_dev, f)

    _, ts["reset"] = timer(_reset)
    return {s: round(ts[s], 4) for s in COLD_STAGES}


def cycle_warm(clay_ws: Clay, target: int, snapshot, cb_rd, roles_dev,
               tag: str, device, use_cuda: bool, timer: _Timer) -> dict:
    """Arm W query: keygen ONE key, restore snapshot, read. Stage ms."""
    import torch
    ts = {}
    state = {}

    def _keygen():
        state["key"] = shape_key(int(target), tag=tag)   # CPU atom, E1
        CALLS["shape_key"] += 1

    _, ts["keygen"] = timer(_keygen)

    def _restore():
        clay_ws.M.copy_(snapshot)                        # 131,072 B copy

    _, ts["restore"] = timer(_restore)

    def _bind():
        x = clay_ws.activate(state["key"].to(device))
        state["probes"] = (x.unsqueeze(0) * roles_dev).to(torch.float32)

    _, ts["bind"] = timer(_bind)

    def _sparsify():
        p = state["probes"]
        state["sparse"] = sparsify(p, THETA_FRAC * p.std())

    _, ts["sparsify"] = timer(_sparsify)

    def _resonance():
        p16 = state["sparse"].to(cb_rd.dtype)
        scores = (p16 @ cb_rd).to(torch.float32)
        state["z"] = row_z(scores.cpu().numpy())

    _, ts["resonance"] = timer(_resonance)
    return {s: round(ts[s], 4) for s in W_STAGES}


def cycle_r(clay_ws: Clay, sel: list, tag: str, cb_t, cb_rd, roles_dev,
            rows: int, device, use_cuda: bool, timer: _Timer,
            lru: LRU) -> dict:
    """G-R6 pipeline with reconstruct consulting the LRU (arm R)."""
    import torch
    ts = {}
    keys, fills = [], []
    state = {}

    def _reconstruct():
        for i in sel:
            ident = (tag, int(i))
            ent = lru.get(ident)
            if ent is None:
                k8 = shape_key(int(i), tag=tag).to(torch.int8)   # +/-1 exact
                fields = content(int(i), N_ROLES, rows, tag=tag)
                fl8 = fields_to_vectors(cb_t, fields, n_entries=rows)
                lru.put(ident, (k8, fl8))
                CALLS["shape_key"] += 1
                ent = (k8, fl8)
            keys.append(ent[0])
            fills.append(ent[1])

    _, ts["reconstruct"] = timer(_reconstruct)
    kd = fd = None

    def _bundle():
        nonlocal kd, fd
        kd = [k.to(device) for k in keys]
        fd = [f.to(device) for f in fills]
        for k, f in zip(kd, fd):
            clay_ws.write(k, roles_dev, f)

    _, ts["bundle"] = timer(_bundle)

    def _bind():
        x = clay_ws.activate(kd[0])
        state["probes"] = (x.unsqueeze(0) * roles_dev).to(torch.float32)

    _, ts["bind"] = timer(_bind)

    def _sparsify():
        p = state["probes"]
        state["sparse"] = sparsify(p, THETA_FRAC * p.std())

    _, ts["sparsify"] = timer(_sparsify)

    def _resonance():
        p16 = state["sparse"].to(cb_rd.dtype)
        scores = (p16 @ cb_rd).to(torch.float32)
        state["z"] = row_z(scores.cpu().numpy())

    _, ts["resonance"] = timer(_resonance)

    def _reset():
        for k, f in zip(kd, fd):
            clay_ws.erase(k, roles_dev, f)

    _, ts["reset"] = timer(_reset)
    return {s: round(ts[s], 4) for s in COLD_STAGES}


def timed_cycle(fn, use_cuda: bool) -> dict:
    """Run a cycle and add the measured whole-cycle total."""
    if use_cuda:
        import torch
        torch.cuda.synchronize()
    t0 = time.perf_counter()
    ts = fn()
    if use_cuda:
        import torch
        torch.cuda.synchronize()
    ts["total"] = round((time.perf_counter() - t0) * 1e3, 4)
    return ts


# ----------------------------------------------------------- workspace build
def build_workspace(clay_ws: Clay, sel: list, tag: str, cb_t, roles_dev,
                    rows: int, device) -> dict:
    """Full pipeline ONCE, untimed: the set's snapshot (set-build seconds
    published; atom calls counted). The snapshot IS the workspace."""
    import torch
    before = CALLS["shape_key"]
    t0 = time.perf_counter()
    keys, fills = [], []
    for i in sel:
        keys.append(shape_key(int(i), tag=tag))
        CALLS["shape_key"] += 1
        fields = content(int(i), N_ROLES, rows, tag=tag)
        fills.append(fields_to_vectors(cb_t, fields, n_entries=rows))
    for k, f in zip(keys, fills):
        clay_ws.write(k.to(device), roles_dev, f.to(device))
    snapshot = clay_ws.M.clone()
    return {"snapshot": snapshot, "target": int(sel[0]),
            "build_seconds": round(time.perf_counter() - t0, 3),
            "build_atoms": CALLS["shape_key"] - before}


def workspace_bytes(n: int) -> dict:
    """Exact memory-bar accounting for arm W's mechanism."""
    total = SNAPSHOT_BYTES + 8 * n      # snapshot + set ids; key not retained
    return {"snapshot_bytes": SNAPSHOT_BYTES, "set_ids_bytes": 8 * n,
            "total_bytes": total, "bar_bytes": MEM_BAR,
            "within_bar": total <= MEM_BAR}


# ------------------------------------------------------------------ run point
def _finish(raw: list, stages: tuple, warmups: int, reps: int) -> dict:
    st = {s: _stats([r[s] for r in raw]) for s in stages}
    totals = _stats([r["total"] for r in raw])
    sum_med = round(sum(st[s]["median"] for s in stages), 4)
    overhead = _stats([r["total"] - sum(r[s] for s in stages) for r in raw])
    return {"stages": st, "total": totals, "sum_of_stage_medians": sum_med,
            "overhead_median": overhead["median"],
            "queries_timed": reps, "warmups": warmups}


def run_point_warm(seed: int, k: int, n: int, setup: dict, roles_dev,
                   *, use_cuda: bool, log: str = "") -> dict:
    """Arm W: build once, then 10+50 queries against the workspace."""
    import torch
    device, rows = setup["device"], setup["rows"]
    tag = f"gr7:s{seed}"
    perm = point_perm(seed, k)
    sel = warm_set(perm, n)
    clay_ws = Clay()
    if use_cuda:
        clay_ws.M = clay_ws.M.to(device)
    timer = _Timer(use_cuda)

    built = build_workspace(clay_ws, sel, tag, setup["cb_t"], roles_dev,
                            rows, device)
    snap = built["snapshot"]
    wu, reps = W_SCHEDULE
    CALLS["shape_key"] = 0
    for _ in range(wu):
        timed_cycle(lambda: cycle_warm(clay_ws, built["target"], snap,
                                       setup["cb_rd"], roles_dev, tag,
                                       device, use_cuda, timer), use_cuda)
    audit_warm = bool(torch.equal(clay_ws.M, snap))

    raw = [timed_cycle(lambda: cycle_warm(clay_ws, built["target"], snap,
                                          setup["cb_rd"], roles_dev, tag,
                                          device, use_cuda, timer),
                       use_cuda) for _ in range(reps)]
    keygen_calls = CALLS["shape_key"]
    audit_end = bool(torch.equal(clay_ws.M, snap))

    mem = workspace_bytes(n)
    clay_ws.M.zero_()                                   # teardown (disclosed)
    audit_zero = bool((clay_ws.M == 0).all())

    rec = {"arm": "warm", "seed": seed, "K": k, "N": n,
           "codebook_rows": rows,
           **_finish(raw, W_STAGES, wu, reps),
           "atom_calls": keygen_calls,
           "atom_calls_expected": wu + reps,            # one target key/query
           "restore_audit_exact": bool(audit_warm and audit_end),
           "teardown_zeros": audit_zero,
           "set_build_seconds": built["build_seconds"],
           "set_build_atoms": built["build_atoms"],
           "workspace": mem,
           "device": "cuda-f16-resident" if use_cuda else "cpu-f32"}
    if log:
        print(f"   {log} warm med {rec['total']['median']:.2f} ms "
              f"(p95 {rec['total']['p95']:.2f})", flush=True)
    return rec


def run_point_r(seed: int, k: int, n: int, setup: dict, roles_dev,
                *, use_cuda: bool, log: str = "") -> dict:
    """Arm R: LRU-backed pipeline, 2+8 queries; diagnostic only."""
    device, rows = setup["device"], setup["rows"]
    tag = f"gr7:s{seed}"
    perm = point_perm(seed, k)
    sel = warm_set(perm, n)
    clay_ws = Clay()
    if use_cuda:
        clay_ws.M = clay_ws.M.to(device)
    timer = _Timer(use_cuda)
    lru = LRU(LRU_CAP)

    wu, reps = R_SCHEDULE
    CALLS["shape_key"] = 0
    hits_before = misses_before = 0
    for _ in range(wu):
        timed_cycle(lambda: cycle_r(clay_ws, sel, tag, setup["cb_t"],
                                    setup["cb_rd"], roles_dev, rows,
                                    device, use_cuda, timer, lru),
                    use_cuda)
    hits_before, misses_before = lru.hits, lru.misses
    raw = [timed_cycle(lambda: cycle_r(clay_ws, sel, tag, setup["cb_t"],
                                       setup["cb_rd"], roles_dev, rows,
                                       device, use_cuda, timer, lru),
                       use_cuda) for _ in range(reps)]
    timed_hits = lru.hits - hits_before
    timed_misses = lru.misses - misses_before
    zero_after = bool((clay_ws.M == 0).all())

    rec = {"arm": "r", "seed": seed, "K": k, "N": n,
           "codebook_rows": rows,
           **_finish(raw, COLD_STAGES, wu, reps),
           "atom_calls": CALLS["shape_key"],
           "atom_calls_expected": n,       # one miss cycle fills the set
           "lru_hits_timed": timed_hits,
           "lru_misses_timed": timed_misses,
           "lru_retained_bytes": lru.bytes,
           "lru_cap_bytes": LRU_CAP * ENTRY_BYTES,
           "reset_audit_zeros": zero_after,
           "device": "cuda-f16-resident" if use_cuda else "cpu-f32"}
    if log:
        print(f"   {log} arm-R med {rec['total']['median']:.2f} ms "
              f"(hits {timed_hits}/{timed_hits + timed_misses})", flush=True)
    return rec


def run_point_cold(seed: int, k: int, n: int, setup: dict, roles_dev,
                   *, use_cuda: bool, log: str = "") -> dict:
    """Cold arm: fresh rotation set per cycle, full G-R6 pipeline."""
    device, rows = setup["device"], setup["rows"]
    tag = f"gr7:s{seed}"
    perm = point_perm(seed, k)
    clay_ws = Clay()
    if use_cuda:
        clay_ws.M = clay_ws.M.to(device)
    timer = _Timer(use_cuda)

    wu, reps = COLD_SCHEDULE
    CALLS["shape_key"] = 0
    raw, sets = [], []
    for c in range(wu + reps):
        sel = cold_set(perm, n, c)
        sets.append(hashlib.sha256(
            np.asarray(sel, dtype=np.int64).tobytes()).hexdigest()[:16])
        raw.append(timed_cycle(
            lambda s=sel: cycle_cold(clay_ws, s, tag, setup["cb_t"],
                                     setup["cb_rd"], roles_dev, rows,
                                     device, use_cuda, timer), use_cuda))
    zero_after = bool((clay_ws.M == 0).all())

    rec = {"arm": "cold", "seed": seed, "K": k, "N": n,
           "codebook_rows": rows,
           **_finish(raw, COLD_STAGES, wu, reps),
           "atom_calls": CALLS["shape_key"],
           "atom_calls_expected": (wu + reps) * n,
           "distinct_sets": len(set(sets)),
           "cycles": wu + reps,
           "reset_audit_zeros": zero_after,
           "device": "cuda-f16-resident" if use_cuda else "cpu-f32"}
    if log:
        print(f"   {log} cold med {rec['total']['median']:.2f} ms "
              f"(p95 {rec['total']['p95']:.2f})", flush=True)
    return rec


# ------------------------------------------------------------------- assemble
def flatness_rows(points: list, k_points) -> list:
    """total(256) vs total(1) at every (seed, K) for one arm."""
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
                         "ratio": ratio})
    return rows


def cold_vs_gr6(cold_points: list) -> list:
    """Per-(seed,K,N) cross-check against G-R6's committed totals."""
    if not os.path.exists(GR6_RESULT):
        return []
    with open(GR6_RESULT, encoding="utf-8") as fh:
        g6 = json.load(fh)
    old = {(p["seed"], p["K"], p["N"]): p["total"]["median"]
           for p in g6.get("per_point", [])}
    out = []
    for p in cold_points:
        key = (p["seed"], p["K"], p["N"])
        if key in old:
            out.append({"seed": p["seed"], "K": p["K"], "N": p["N"],
                        "gr7_cold_ms": p["total"]["median"],
                        "gr6_total_ms": old[key],
                        "ratio": round(p["total"]["median"] / old[key], 3)
                        if old[key] else None})
    return out


def amortization(cold_points: list, warm_points: list) -> list:
    """Endpoints + total(R) = cold/R + warm x (R-1)/R, per point."""
    wmap = {(p["seed"], p["K"], p["N"]): p["total"]["median"]
            for p in warm_points}
    out = []
    for c in cold_points:
        key = (c["seed"], c["K"], c["N"])
        if key not in wmap:
            continue
        cold, warm = c["total"]["median"], wmap[key]
        curve = {str(r): round(cold / r + warm * (r - 1) / r, 2)
                 for r in AMORT_R}
        at_budget = next((int(r) for r in AMORT_R
                          if curve[str(r)] <= BUDGET_MS), None)
        out.append({"seed": c["seed"], "K": c["K"], "N": c["N"],
                    "cold_ms": cold, "warm_ms": warm,
                    "amortized_ms": curve, "R_at_budget": at_budget})
    return out


def run(seeds=SEEDS, k_points=K_POINTS, n_grid=N_GRID, *,
        partial_path=PARTIAL_PATH) -> dict:
    ensure_dirs()
    t_start = time.time()
    print("== G-R7 reuse: setup ==", flush=True)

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

    # -- phase A: parallel codebook build (knowledge-base setup) ----------
    k_build = max(k_points)
    t0 = time.time()
    cb_paths, build_mode = build_codebooks(seeds, k_build)
    setup_secs = time.time() - t0
    print(f"== codebooks built in {setup_secs:.1f}s ({build_mode}) ==",
          flush=True)

    arms = {"warm": [], "r": [], "cold": []}
    t_grid = time.time()
    total_points = len(seeds) * len(k_points) * len(n_grid)
    for seed in seeds:
        cb_max = np.load(cb_paths[seed])
        for k in k_points:
            rows = PRIM_ROWS + k
            cb_k = cb_max[:, :rows]
            t0 = time.time()
            cb_t = torch.from_numpy(cb_k)
            if use_cuda:
                cb_rd = torch.from_numpy(
                    np.ascontiguousarray(cb_k)).to(
                        device=device, dtype=torch.float16)
            else:
                cb_rd = torch.from_numpy(
                    np.ascontiguousarray(cb_k)).float()
            setup = {"device": device, "rows": rows,
                     "cb_t": cb_t, "cb_rd": cb_rd}
            setup_secs += time.time() - t0
            for n in n_grid:
                key = f"{seed}|{k}|{n}"
                if key in partial:
                    got = partial[key]
                    for arm in arms:
                        if got.get(arm) is not None:
                            arms[arm].append(got[arm])
                    continue
                w = run_point_warm(seed, k, n, setup, roles_dev,
                                   use_cuda=use_cuda,
                                   log=f"seed {seed} K={k} N={n}:")
                r = (run_point_r(seed, k, n, setup, roles_dev,
                                 use_cuda=use_cuda) if n in R_N_GRID
                     else None)
                c = run_point_cold(seed, k, n, setup, roles_dev,
                                   use_cuda=use_cuda,
                                   log=f"seed {seed} K={k} N={n}:")
                arms["warm"].append(w)
                arms["r"].append(r)
                arms["cold"].append(c)
                partial[key] = {"warm": w, "r": r, "cold": c}
                save_partial()
                done = len(partial)
                rate = (time.time() - t_grid) / max(done, 1)
                print(f"   point {done}/{total_points}, "
                      f"eta {rate * (total_points - done) / 60:.1f} min",
                      flush=True)
            if use_cuda:
                del cb_rd
                torch.cuda.empty_cache()
        del cb_max

    # -- assemble -----------------------------------------------------------
    warm_flat = flatness_rows(arms["warm"], k_points)
    for row in warm_flat:
        row["pass"] = bool(row["ratio"] is not None
                           and row["ratio"] <= FLAT_BAR)
    cold_flat = flatness_rows(arms["cold"], k_points)
    for row in cold_flat:
        row["ratio_vs_bar"] = row["ratio"]   # informational, never barred
    r_points = [p for p in arms["r"] if p]
    r_flat = flatness_rows(r_points, k_points) if r_points else []
    mem_all = [p["workspace"] for p in arms["warm"]]
    audits_ok = all(p["restore_audit_exact"] and p["teardown_zeros"]
                    and p["atom_calls"] == p["atom_calls_expected"]
                    for p in arms["warm"])
    checks = {
        "warm_flat_every_seed_k": bool(warm_flat)
        and all(row["pass"] for row in warm_flat),
        "workspace_within_bar": all(m["within_bar"] for m in mem_all),
        "audits_clean": audits_ok,
    }
    disclosures = [
        "cold sets are rotation windows of each point's permutation: "
        "every cycle is a deterministic fresh composition; sets overlap "
        "(timing cost is per-shape identical — timing, never accuracy)",
        "teardown = drop snapshot + zero M + audit; the exact-erase path "
        "is G4's claim and is not re-billed (wall budget)",
        "arm R never enters the verdict; its flatness failure is the "
        "expected decomposition (write/erase survive any reconstruction "
        "cache)",
        "amortization rows are arithmetic on the two measured endpoints, "
        "not measurements",
        "snapshot is M itself, RAM-only, never persisted (§11); A-9.1 "
        "untouched — no bind product is stored or snapped",
        "atoms always CPU (E1); codebook build + upload are setup, "
        "published as setup_seconds, never inside a query timer",
    ]
    result = {
        "gate": "G-R7",
        "namespace": "goal_gates",
        "date": "2026-10-08",
        "question": ("with a bounded workspace, does query latency go "
                     "flat as the activated set grows, and what does the "
                     "bound cost in bytes?"),
        "bars": {"warm_flatness": (f"total(N=256) <= {FLAT_BAR}x "
                                   "total(N=1) at every seed x K"),
                 "workspace_bytes": MEM_BAR},
        "protocol": {
            "seeds": list(seeds), "K_points": list(k_points),
            "N_grid": list(n_grid), "R_N_grid": list(R_N_GRID),
            "schedules": {"cold": list(COLD_SCHEDULE),
                          "warm": list(W_SCHEDULE),
                          "r": list(R_SCHEDULE)},
            "stages": {"cold_and_r": list(COLD_STAGES),
                       "warm": list(W_STAGES)},
            "set_construction": ("SHA-256('gr7|seed|K') permutation; "
                                 "warm = prefix; cold cycle i = "
                                 "rotation-by-i prefix"),
            "readout_target": "set[0] (one key regenerated per query)",
            "lru": {"capacity_entries": LRU_CAP,
                    "entry_bytes": ENTRY_BYTES,
                    "cap_bytes": LRU_CAP * ENTRY_BYTES},
            "sync": "CUDA synchronized before and after every stage timer",
            "codebook_build": build_mode,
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
        "warm": sorted(arms["warm"],
                       key=lambda p: (p["seed"], p["K"], p["N"])),
        "arm_r": sorted([p for p in arms["r"] if p],
                        key=lambda p: (p["seed"], p["K"], p["N"])),
        "cold": sorted(arms["cold"],
                       key=lambda p: (p["seed"], p["K"], p["N"])),
        "flatness": {"warm_bar": warm_flat, "cold_informational": cold_flat,
                     "arm_r_informational": r_flat},
        "cross_checks": {"cold_vs_gr6": cold_vs_gr6(arms["cold"])},
        "amortization": amortization(arms["cold"], arms["warm"]),
        "disclosures": disclosures,
        "checks": checks,
        "seconds_total": round(time.time() - t_start, 1),
    }
    result["PASS"] = bool(checks["warm_flat_every_seed_k"]
                          and checks["workspace_within_bar"])
    return result


# ------------------------------------------------------------------- printing
def _print(r: dict) -> None:
    env = r["environment"]
    p = r["protocol"]
    print("\n== G-R7 bounded reuse - "
          f"{env.get('gpu') or 'CPU'} ({env['readout']}) ==")
    sch = p["schedules"]
    print(f"   seeds {p['seeds']}, K {p['K_points']}, N {p['N_grid']}; "
          f"schedules cold {sch['cold'][0]}+{sch['cold'][1]} / "
          f"warm {sch['warm'][0]}+{sch['warm'][1]} / "
          f"R {sch['r'][0]}+{sch['r'][1]}")
    print(f"   setup {r['setup_seconds']:.1f}s ({p['codebook_build']})")
    print(f"   WARM (bar): {'seed':>4} {'K':>6} {'tot N=1':>9} "
          f"{'tot N=256':>10} {'ratio':>7}  flat")
    for row in r["flatness"]["warm_bar"]:
        mark = "OK" if row["pass"] else "FAIL"
        ratio = "-" if row["ratio"] is None else f"{row['ratio']:.2f}"
        print(f"     {row['seed']:>4} {row['K']:>6} "
              f"{row['total_n1_ms']:>8.2f} {row['total_n256_ms']:>9.2f} "
              f"{ratio:>7}  {mark}")
    print("   COLD (informational):")
    for row in r["flatness"]["cold_informational"]:
        ratio = "-" if row["ratio"] is None else f"{row['ratio']:.1f}"
        print(f"     {row['seed']:>4} {row['K']:>6} "
              f"{row['total_n1_ms']:>8.1f} {row['total_n256_ms']:>9.1f} "
              f"{ratio:>7}")
    if r["flatness"]["arm_r_informational"]:
        print("   ARM R (reconstruction LRU, diagnostic):")
        for row in r["flatness"]["arm_r_informational"]:
            ratio = "-" if row["ratio"] is None else f"{row['ratio']:.1f}"
            print(f"     {row['seed']:>4} {row['K']:>6} "
                  f"{row['total_n1_ms']:>8.1f} "
                  f"{row['total_n256_ms']:>9.1f} {ratio:>7}")
    mem = [p2["workspace"] for p2 in r["warm"]]
    worst = max(mem, key=lambda m: m["total_bytes"])
    print(f"   workspace audit: worst point {worst['total_bytes']} B "
          f"(snapshot {worst['snapshot_bytes']} + ids "
          f"{worst['set_ids_bytes']}) vs bar {worst['bar_bytes']} B "
          f"-> {'within' if worst['within_bar'] else 'OVER'}")
    print(f"   amortization at N = 256 (arithmetic, "
          f"budget {BUDGET_MS:.0f} ms):")
    for a in [x for x in r["amortization"] if x["N"] == 256][:6]:
        rb = a["R_at_budget"]
        print(f"     seed {a['seed']} K={a['K']}: cold "
              f"{a['cold_ms']:.0f} ms -> warm {a['warm_ms']:.1f} ms; "
              f"R to budget: {rb if rb else 'none <= 64'}")
    cc = r["cross_checks"]["cold_vs_gr6"]
    if cc:
        ratios = [c["ratio"] for c in cc if c["ratio"]]
        print(f"   cold vs G-R6: {len(cc)} points compared, ratio "
              f"{min(ratios):.3f}-{max(ratios):.3f}")
    else:
        print("   cold vs G-R6: no comparable points found")
    n8 = next((p2 for p2 in r["warm"]
               if p2["N"] == 8 and p2["K"] == r["protocol"]["K_points"][0]
               and p2["seed"] == r["protocol"]["seeds"][0]), None)
    if n8:
        print(f"   stage medians, warm N = 8 "
              f"(seed {n8['seed']}, K = {n8['K']}):")
        for s in W_STAGES:
            print(f"     {s:<10} {n8['stages'][s]['median']:>8.3f} ms "
                  f"(p95 {n8['stages'][s]['p95']:.3f})")
        print(f"     {'total':<10} {n8['total']['median']:>8.3f} ms "
              f"(p95 {n8['total']['p95']:.3f})")
    ck = r["checks"]
    print(f"   checks: warm flat every seed x K "
          f"{ck['warm_flat_every_seed_k']} - workspace within bar "
          f"{ck['workspace_within_bar']} - audits {ck['audits_clean']}")
    print("   disclosures: " + "; ".join(r["disclosures"]))
    print(f"   -> {'PASS' if r['PASS'] else 'FAIL'}  "
          f"({r['seconds_total']:.0f}s)")


# --------------------------------------------------------------------- smoke
def smoke() -> bool:
    print("--- smoke: gr7_reuse plumbing ---")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        mark = "PASS" if cond else "FAIL"
        print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
        ok = ok and bool(cond)
        return bool(cond)

    # ---- parallel build byte-equality (before any run) -------------------
    words = list(load_definitions()["defs"])
    vids91 = [words[i] for i in sample_vocab(len(words), 1024, 91)]
    seq_cb = build_codebook_i8(vids91)
    check("sequential builder smoke", seq_cb.shape == (65536, 2048),
          f"{seq_cb.shape}")

    t0 = time.time()
    r = run(seeds=(91,), k_points=(1024,), n_grid=(1, 8, 256),
            partial_path=None)
    check("mini run completes (all three arms)", True,
          f"{time.time() - t0:.1f}s")
    pool_file = os.path.join(ARTIFACTS, "gr7_cb_s91.npy")
    if check("pool build wrote the codebook file",
             os.path.exists(pool_file)):
        pool_cb = np.load(pool_file)
        check("parallel build byte-equal to sequential (E1)",
              pool_cb.shape == seq_cb.shape
              and np.array_equal(pool_cb, seq_cb))
        os.remove(pool_file)
    del seq_cb

    warm, rarm, cold = r["warm"], r["arm_r"], r["cold"]
    check("arm point counts (warm 3, R 2, cold 3)",
          len(warm) == 3 and len(rarm) == 2 and len(cold) == 3)
    p256 = next(p for p in warm if p["N"] == 256)
    check("warm stages recorded with median+p95",
          all(s in p256["stages"] for s in W_STAGES))
    check("warm medians finite, overhead >= -0.5 ms",
          all(p["total"]["median"] >= 0
              and p["overhead_median"] >= -0.5 for p in warm))
    check("restore byte-exact after warmups AND timed loop",
          all(p["restore_audit_exact"] for p in warm))
    check("teardown zeros", all(p["teardown_zeros"] for p in warm))
    check("warm atom calls == cycles (one target key per query)",
          all(p["atom_calls"] == p["atom_calls_expected"] == 60
              for p in warm))
    check("cold atom calls == cycles x N",
          all(p["atom_calls"] == p["atom_calls_expected"]
              and p["atom_calls"] == 6 * p["N"] for p in cold))
    check("cold fresh set every cycle (distinct == cycles)",
          all(p["distinct_sets"] == p["cycles"] for p in cold))
    check("cold erase-balanced (zeros after)",
          all(p["reset_audit_zeros"] for p in cold))
    check("arm R: one miss set-fill, 100% timed hits",
          all(p["atom_calls"] == p["atom_calls_expected"] == p["N"]
              and p["lru_misses_timed"] == 0
              and p["lru_hits_timed"] == 8 * p["N"] for p in rarm))
    check("arm R retained bytes == N x entry",
          all(p["lru_retained_bytes"] == p["N"] * ENTRY_BYTES
              for p in rarm))
    check("workspace within 1 MiB bar at every point",
          r["checks"]["workspace_within_bar"]
          and all(p["workspace"]["total_bytes"]
                  == SNAPSHOT_BYTES + 8 * p["N"] for p in warm))
    fb = r["flatness"]
    check("flatness rows per arm (1 each on mini grid)",
          len(fb["warm_bar"]) == 1 and len(fb["cold_informational"]) == 1
          and len(fb["arm_r_informational"]) == 1
          and "pass" in fb["warm_bar"][0])
    check("arm R still fails flatness (expected decomposition)",
          fb["arm_r_informational"][0]["ratio"] > FLAT_BAR,
          f"ratio {fb['arm_r_informational'][0]['ratio']}")
    am = r["amortization"]
    check("amortization rows with R curve + budget point",
          len(am) == 3 and all(set(a["amortized_ms"]) ==
                               {str(x) for x in AMORT_R} for a in am))
    check("cold-vs-G-R6 cross-check field present",
          isinstance(r["cross_checks"]["cold_vs_gr6"], list),
          "seed 91 has no G-R6 points (empty is correct)")
    check("audits clean in checks dict", r["checks"]["audits_clean"])
    check("PASS is a bool from the two bar checks",
          isinstance(r["PASS"], bool)
          and r["PASS"] == (r["checks"]["warm_flat_every_seed_k"]
                            and r["checks"]["workspace_within_bar"]),
          f"PASS={r['PASS']}")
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
    ledger.setdefault("goal_gates", {})["G-R7"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    if os.path.exists(PARTIAL_PATH):
        os.remove(PARTIAL_PATH)
    for seed in SEEDS:                       # regenerable codebook files
        p = os.path.join(ARTIFACTS, f"gr7_cb_s{seed}.npy")
        if os.path.exists(p):
            os.remove(p)
    _print(result)
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())

