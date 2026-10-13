"""S1 -- clay.md section 5.4 side results (sum identity, 2-file shard, sparse atoms).

Pre-registration: the BOXES live in clay.md section 5.4 and the DESIGN is
frozen in derivation.md section 23 (2026-10-13), written BEFORE this file
existed. The G5 measure decision that accompanies this landing is
derivation.md section 22 (separate concern, no data re-run).

Boxes (clay.md 5.4, verbatim):

  1. Sum two clays and confirm the result equals one clay written
     directly (bitwise).
  2. Hash-shard 200 shapes across 2 files and confirm all exact at
     2 x 128 KB.
  3. Sparse atoms (sparse keys 25% and 6%, all atoms 50% and 25%)
     against the dense baseline at 100, 150, 200 shapes.

Design frozen in derivation.md section 23 (copied here):

  box 1    seeds 1,2,3; 200 shapes; even/odd split into clays X and Y;
           C = X + Y elementwise int32; reference clay written with all
           200 directly; PASS = digest(C) == digest(reference), zero
           write refusals. Non-vacuity: X + X must NOT match.
  box 2    same 200 names; shard = int(sha256(name), 16) % 2; one file
           per shard, each asserted 131,072 B; one raw decode per key
           from ITS OWN shard file (exactly one file load per recall),
           verdicts offline at z 6.5 headline, diagnostics 5.5 and 5.0.
           Tick only if all 200 exact at 6.5 on every seed.
  box 3    arms dense | key25 | key6 | all50 | all25; density d keeps
           round(d*D) coords at their dense +-1 values, seeded
           s1|{seed}|{arm}|{index}|{component}, no renormalization;
           loads 100/150/200; one raw decode per key, verdicts offline
           at z 6.5 (5.0 diagnostic); record exact/refused/wrong per
           (arm, load, seed); claim "sparsity did not help" confirmed
           iff no sparse arm beats dense exact at any (load, seed).

House pattern: main() writes results/side_54.json, updates the ledger
under side_results.s54, prints, exits 0 on PASS / 1 on FAIL.

Run:
  .venv/Scripts/python.exe experiments/side_54.py --smoke    # ~30 s
  .venv/Scripts/python.exe experiments/side_54.py            # ~8 min
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_artifacts, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    D,
    N_FILLERS,
    N_ROLES,
    Clay,
    _seed_of,
    atom,
    codebook,
    content,
    fields_to_vectors,
    roles_vector,
)

RESULT_PATH = os.path.join(RESULTS, "side_54.json")

# -- frozen constants (derivation.md section 23, copied verbatim) -----------
SEEDS = (1, 2, 3)
N_SHAPES = 200                       # boxes 1 and 2
LOADS = (100, 150, 200)              # box 3 grid
Z_HEADLINE = 6.5
Z_BOX2_DIAG = (5.5, 5.0)             # box 2 dual-bar diagnostics
Z_BOX3_DIAG = (5.0,)                 # box 3 diagnostic
ARMS = {                            # arm -> (key density, other density)
    "dense": (1.0, 1.0),
    "key25": (0.25, 1.0),
    "key6": (0.06, 1.0),
    "all50": (0.5, 0.5),
    "all25": (0.25, 0.25),
}

BOX2_BAR = ("all 200 exact at z 6.5 on every seed, one shard file loaded "
            "per recall, 2 x 131,072 B")
BOX3_RULE = ("record exact/refused/wrong per (arm, load, seed); claim "
             "'sparsity did not help' confirmed iff no sparse arm beats "
             "dense at any (load, seed); wrong must be 0 everywhere")


def truth(i: int, seed: int) -> list[int]:
    return content(i, N_ROLES, N_FILLERS, tag=f"s1-s{seed}")


def shape_keys(seed: int) -> list[torch.Tensor]:
    return [atom(f"s1-key:{i}") for i in range(N_SHAPES)]


def sparsify(v: torch.Tensor, d: float, name: str) -> torch.Tensor:
    """Keep round(d*D) coords at their dense values, seeded by ``name``."""
    if d >= 1.0:
        return v
    n = int(round(d * v.shape[-1]))
    rng = np.random.default_rng(_seed_of(name))
    idx = torch.from_numpy(rng.choice(v.shape[-1], size=n, replace=False))
    out = torch.zeros_like(v)
    out[idx] = v[idx]
    return out


def verdicts(triples, t: list[int], zbars) -> dict:
    """Offline accept/refuse from one raw decode (the gates.py pattern)."""
    out = {}
    for zb in zbars:
        if any(z < zb for _, _, z in triples):
            out[f"{zb}"] = "refused"
        elif all(idx == tt for (idx, _, _), tt in zip(triples, t)):
            out[f"{zb}"] = "exact"
        else:
            out[f"{zb}"] = "wrong"
    return out


def decode_raw(clay: Clay, key: torch.Tensor, roles: torch.Tensor, cb_T):
    return clay.decode(key, roles, cb_T, z_thr=0.0, transposed=True)


# -- box 1: sum identity ----------------------------------------------------

def box1(seed: int) -> dict:
    keys = shape_keys(seed)
    roles = roles_vector("role:", N_ROLES)
    cb = codebook("f:", N_FILLERS)
    X, Y, ref = Clay(), Clay(), Clay()
    refused = 0
    for i, k in enumerate(keys):
        fillers = fields_to_vectors(cb, truth(i, seed),
                                    n_entries=N_FILLERS)
        target = X if i % 2 == 0 else Y
        for clay in (target, ref):
            try:
                clay.write(k, roles, fillers)
            except OverflowError:
                refused += 1
    total = X.M.to(torch.int32) + Y.M.to(torch.int32)
    peak = int(total.abs().max())
    C = Clay()
    C.M = total.to(torch.int16)
    digest_ok = C.digest() == ref.digest()
    # non-vacuity: a WRONG sum (X + X) must not match the reference
    XX = Clay()
    XX.M = (X.M.to(torch.int32) + X.M.to(torch.int32)).to(torch.int16)
    mutation_moved = XX.digest() != ref.digest()
    return {"seed": seed, "digest_equal": digest_ok, "sum_peak": peak,
            "write_refused": refused, "mutation_moved": mutation_moved,
            "PASS": digest_ok and refused == 0 and mutation_moved}


# -- box 2: hash-shard across 2 files ---------------------------------------

def shard_of(name: str) -> int:
    return int(hashlib.sha256(name.encode()).hexdigest(), 16) % 2


def box2(seed: int) -> dict:
    keys = shape_keys(seed)
    shards = [Clay(), Clay()]
    roles = roles_vector("role:", N_ROLES)
    cb = codebook("f:", N_FILLERS)
    cb_T = codebook("f:", N_FILLERS, transposed=True)
    refused_w = 0
    for i, k in enumerate(keys):
        try:
            shards[shard_of(f"s1-key:{i}")].write(
                k, roles, fields_to_vectors(cb, truth(i, seed),
                                            n_entries=N_FILLERS))
        except OverflowError:
            refused_w += 1
    paths = []
    for s, clay in enumerate(shards):
        p = os.path.join(ARTIFACTS, f"s1_b2_s{seed}_shard{s}.bin")
        clay.save(p)
        assert os.path.getsize(p) == 131072, f"shard file {p} not 131,072 B"
        paths.append(p)

    counts = {str(z): {"exact": 0, "refused": 0, "wrong": 0}
              for z in (Z_HEADLINE, *Z_BOX2_DIAG)}
    loads = [0, 0]
    for i, k in enumerate(keys):
        s = shard_of(f"s1-key:{i}")
        loads[s] += 1                       # exactly one file per recall
        clay = Clay.load(paths[s])          # the only file touched
        v = verdicts(decode_raw(clay, k, roles, cb_T), truth(i, seed),
                     (Z_HEADLINE, *Z_BOX2_DIAG))
        for zb, r in v.items():
            counts[zb][r] += 1
    headline = counts[str(Z_HEADLINE)]
    return {"seed": seed, "shard_loads": loads,
            "bytes": [os.path.getsize(p) for p in paths],
            "file_loads": sum(loads), "write_refused": refused_w,
            "verdicts": counts,
            "PASS": headline["exact"] == N_SHAPES and refused_w == 0}


# -- box 3: sparse arms vs the dense baseline -------------------------------

def build_arm(arm: str, seed: int):
    kd, od = ARMS[arm]
    keys = [sparsify(atom(f"s1-key:{i}"), kd, f"s1|{seed}|{arm}|{i}|key")
            for i in range(N_SHAPES)]
    roles = torch.stack([
        sparsify(atom(f"role:{j}"), od, f"s1|{seed}|{arm}|{j}|role")
        for j in range(N_ROLES)])
    cb_rows = torch.stack([
        sparsify(atom(f"f:{j}"), od, f"s1|{seed}|{arm}|{j}|filler")
        for j in range(N_FILLERS)])
    cb = cb_rows.to(torch.float32)
    cb_T = cb.t().contiguous()
    return keys, roles, cb, cb_T


def box3(seed: int, smoke: bool = False) -> list[dict]:
    rows = []
    arms = ("dense", "all25") if smoke else tuple(ARMS)
    loads = (100,) if smoke else LOADS
    for arm in arms:
        keys, roles, cb, cb_T = build_arm(arm, seed)
        for load in loads:
            clay = Clay()
            refused_w = 0
            for i in range(load):
                fillers = fields_to_vectors(cb, truth(i, seed),
                                            n_entries=N_FILLERS)
                try:
                    clay.write(keys[i], roles, fillers)
                except OverflowError:
                    refused_w += 1
            agg = {str(z): {"exact": 0, "refused": 0, "wrong": 0}
                   for z in (Z_HEADLINE, *Z_BOX3_DIAG)}
            for i in range(load):
                v = verdicts(decode_raw(clay, keys[i], roles, cb_T),
                             truth(i, seed), (Z_HEADLINE, *Z_BOX3_DIAG))
                for zb, r in v.items():
                    agg[zb][r] += 1
            rows.append({"seed": seed, "arm": arm, "load": load,
                         "write_refused": refused_w, "verdicts": agg})
            print(f"   seed {seed} {arm:5s} load {load}: "
                  f"exact {agg[str(Z_HEADLINE)]['exact']} "
                  f"refused {agg[str(Z_HEADLINE)]['refused']} "
                  f"wrong {agg[str(Z_HEADLINE)]['wrong']}", flush=True)
    return rows


def sparsity_nonvacuous() -> bool:
    """The sparse arms must actually be sparse or the gate is vacuous."""
    for d in (0.25, 0.06, 0.5):
        v = sparsify(atom(f"s1-nv:{d}"), d, f"s1|nv|{d}")
        frac_zero = float((v == 0).float().mean())
        if abs(frac_zero - (1.0 - d)) > 0.01:
            return False
    return True


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    ensure_artifacts()
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    label = "S1 smoke" if smoke else "S1 clay.md 5.4 side results"
    print(f"== {label} (seeds {seeds}) ==", flush=True)

    nonvacuous = sparsity_nonvacuous()
    assert nonvacuous, "sparsify() did not sparsify -- gate would be vacuous"

    b1 = [box1(s) for s in seeds]
    print(f"   box 1 sum identity: "
          f"{'equal' if all(r['digest_equal'] for r in b1) else 'MISMATCH'} "
          f"on seeds {[r['seed'] for r in b1]}", flush=True)

    b2 = [box2(s) for s in seeds]
    for r in b2:
        h = r["verdicts"][str(Z_HEADLINE)]
        print(f"   box 2 seed {r['seed']}: exact {h['exact']}/{N_SHAPES} "
              f"at 6.5 (5.5: {r['verdicts']['5.5']['exact']}, "
              f"5.0: {r['verdicts']['5.0']['exact']})", flush=True)

    b3 = [row for s in seeds for row in box3(s, smoke=smoke)]

    # claim check: no sparse arm beats dense at any (load, seed)
    counter = []
    for seed in seeds:
        for load in (LOADS if not smoke else (100,)):
            drow = next((r for r in b3 if r["seed"] == seed
                         and r["arm"] == "dense" and r["load"] == load), None)
            if drow is None:
                continue
            d_exact = drow["verdicts"][str(Z_HEADLINE)]["exact"]
            for r in b3:
                if (r["seed"] == seed and r["load"] == load
                        and r["arm"] != "dense"
                        and r["verdicts"][str(Z_HEADLINE)]["exact"] > d_exact):
                    counter.append(f"{r['arm']} beat dense at load {load} "
                                   f"seed {seed}")
    claim_ok = not counter
    wrong3 = sum(r["verdicts"][str(Z_HEADLINE)]["wrong"] for r in b3)

    box1_pass = all(r["PASS"] for r in b1)
    box2_pass = all(r["PASS"] for r in b2)
    box3_pass = wrong3 == 0 and all(r["write_refused"] == 0 for r in b3)
    overall = box1_pass and box2_pass and box3_pass and nonvacuous
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "S1",
        "namespace": "side_results",
        "question": "do clay.md section 5.4's three side results hold?",
        "bar": f"box 1 bitwise on every seed; box 2: {BOX2_BAR}; box 3: "
               f"{BOX3_RULE}",
        "spec": "clay.md section 5.4 (boxes) + derivation.md section 23 "
                "(design, frozen 2026-10-13 before this runner existed)",
        "date": "2026-10-13",
        "box1_sum": b1,
        "box2_shard": b2,
        "box3_sparse": b3,
        "box3_claim": {"claim": "sparsity did not help (clay.md 5.3 item 10)",
                       "confirmed": claim_ok, "counterexamples": counter},
        "nonvacuous": nonvacuous,
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }

    if not smoke:
        with open(RESULT_PATH, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=1, ensure_ascii=False)
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("side_results", {})
        led["side_results"]["s54"] = {
            "gate": "S1",
            "namespace": "side_results",
            "question": result["question"],
            "box1_digest_equal": sum(r["digest_equal"] for r in b1),
            "box1_seeds": len(b1),
            "box2_exact_65": [r["verdicts"][str(Z_HEADLINE)]["exact"]
                              for r in b2],
            "box2_exact_50": [r["verdicts"]["5.0"]["exact"] for r in b2],
            "box2_bytes": b2[0]["bytes"] if b2 else [],
            "box3_wrong": wrong3,
            "box3_claim_confirmed": claim_ok,
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nS1 {'PASS' if overall else 'FAIL'} - box1 "
          f"{'ok' if box1_pass else 'FAIL'}, box2 headline "
          f"{'ok' if box2_pass else 'FAIL'}, box3 wrong {wrong3}, "
          f"claim {'confirmed' if claim_ok else 'COUNTEREXAMPLE'} "
          f"({len(counter)})")
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger side_results.s54 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
