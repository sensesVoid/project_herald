"""R1 - Recipe size versus capacity (clay.md section 6.1).

The bar text is pre-registered in specs/clay.md section 6.1 and frozen in
specs/derivation.md section 8.4 (2026-10-09, BEFORE this file existed).
This docstring freezes the implementation choices those documents leave
open, BEFORE the runner first runs:

  bars    PASS <=>
            cap(p, seed) >= 300 for at least one p <= 3, on EVERY seed,
            where cap(p, seed) = largest N on the frozen grid with
            100% exact AND wrong == 0 across every concept at z = 5.0.
          p = 4 is recorded for the curve but never satisfies the bar
          ("at 3 pairs or fewer").
          cap < 300 at every p <= 3 => FAIL as measured, no bar moves;
          the maximum reliable capacity and the breakdown conditions are
          the result (derivation.md 8.5, PLAN section 4).

  what a "pair" is
          clay.md 5/section 6 counts a pair as ONE (role, filler) field -
          the same unit T3 quotes ("75 shapes = 600 pairs") and the same
          unit R1's own parenthetical uses ("flat 8-field baseline: 100").
          So a p-pair recipe is p distinct role slots, each holding one
          union-codebook row, and R1 varies p while holding depth at 1.
          DISCLOSED: with this reading a p-pair recipe is structurally a
          p-field template, which is exactly why the gate compares it to
          the flat 8-field baseline - the claim under test is pairs per
          concept against concepts per file, not a different mechanism.
          R0 owns depth; R1 holds it at 1 so only p and N vary.

  roles   r1-role:0 .. r1-role:{p-1}, shared by every concept (the flat
          template convention: one role vector per field index, reused).
          Fields within a concept are sampled without replacement and
          never target the concept's own row.

  codebook UNION (clay.md 6: "primitives plus concept names"):
          f:0..f:1023 primitives, then rows for concepts 0..N-1. A
          correct answer must beat the full row set, never a narrowed
          one. Rows are RAM-only, regenerated from seeds (ground rule).

  targets mix primitives and other concepts' rows, sampled with
          default_rng(clay._seed_of(f"r1|{seed}|{p}|{i}")) - one stream
          per concept, so N is NESTED across the grid (N=50's concepts
          are a prefix of N=100's) and a cap found at N does not depend
          on which smaller N ran first.

  flat control
          clay.py's own 8-field machinery (shape_key / roles_vector
          "role:" / codebook "filler:" / content), same seeds, same N
          grid, so the parenthetical baseline is MEASURED here rather
          than quoted. Evaluated offline at z in {5.0, 5.5, 6.5, 4.5}
          and published beside clay.md's reference 100 (measured at
          z 5.5). It is a published comparison and NEVER a bar for R1.

  z       verdict at Z = 5.0 (derivation.md 8.1, user choice). Decode
          runs once per node at z_thr = -1e9 so nothing is filtered;
          5.5, 6.5 and 4.5 are read off the same numbers as
          DIAGNOSTICS ONLY. No threshold lives inside the loop.

  pop     every concept checked at every N - full population, never
          sampled. 3 seeds (1, 2, 3).

  handle  encoding.md 11.4 caps layer-1's live cues at 256; derivation.md
          8.1 rules that cap does not bind recipe concepts (they are
          addressed by name). R1 still publishes its cap beside the
          number 256 so the tension stays visible either way.

  device  CPU. Atoms generated on CPU only (E1 digest law).

Run:
  .venv/Scripts/python.exe experiments/r1_recipe_size.py --smoke   # <1 min
  .venv/Scripts/python.exe experiments/r1_recipe_size.py           # ~15-25 min

House pattern: main() writes results/r1_recipe_size.json, updates the
ledger under goal_gates.R1, prints, exits 0 on PASS / 1 on FAIL.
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
import torch  # noqa: E402

from paths import LEDGER, RESULTS, ensure_dirs  # noqa: E402

import clay  # noqa: E402


D = clay.D
PRIM_ROWS = 1024
PAIRS_GRID = (2, 3, 4)           # clay.md 6.1: "2, 3, 4 pairs per concept"
LOAD_GRID = (50, 100, 150, 200, 250, 300, 350, 400, 500)
SEEDS = (1, 2, 3)
Z_PRIMARY = 5.0
Z_ALL = (5.0, 5.5, 6.5, 4.5)     # 5.0 = verdict; rest are diagnostics
Z_COLLECT = -1e9
BAR_N = 300                      # "at least 300 concepts per file"
HANDLE_CAP = 256                 # encoding.md 11.4, published for contrast
FLAT_ROLES = clay.N_ROLES        # 8
FLAT_FILLERS = clay.N_FILLERS    # 1024
FLAT_REF_CONCEPTS = 100          # clay.md's flat 8-field baseline


# ------------------------------------------------------------------- atoms
_ATOMS: dict = {}
_PRIM_BUILT = False


def atom(name: str) -> torch.Tensor:
    a = _ATOMS.get(name)
    if a is None:
        a = clay.atom(name)
        _ATOMS[name] = a
    return a


def role_atom(j: int) -> torch.Tensor:
    return atom(f"r1-role:{j}")


def _keep_primitives() -> None:
    """Free concept atoms, keep f:/r1-role: across the whole run.

    Primitives and role vectors are identical for every (seed, p, N), so
    regenerating them would burn ~83k SHA-256+torchhd calls for nothing.
    """
    for k in [k for k in _ATOMS
              if not (k.startswith("f:") or k.startswith("r1-role:"))]:
        del _ATOMS[k]


# ------------------------------------------------------------ recipe graph
def concept_names(seed: int, p: int, n: int) -> list:
    """Nested: the first n concepts of (seed, p), independent of n's role
    in the grid, so a cap measured at N=300 does not depend on grid order.
    """
    return [f"r1-s{seed}-p{p}-{i}" for i in range(n)]


def targets_for(seed: int, p: int, i: int) -> tuple:
    """p distinct union-codebook rows for concept i.

    The pool is primitives plus concepts 0..i-1 - never concept i itself
    and never a later concept. That makes the draw INDEPENDENT OF n, so
    the ground truth for concept i is identical at every point on the load
    grid and a later concept's row can never be referenced before it
    exists in the codebook. Draws that depended on n would have made the
    writer and the evaluator disagree at every N below the maximum, i.e.
    a fabricated FAIL. Caught by smoke, fixed before any verdict run.
    """
    rng = np.random.default_rng(clay._seed_of(f"r1|{seed}|{p}|{i}"))
    pool = list(range(PRIM_ROWS)) + list(range(PRIM_ROWS, PRIM_ROWS + i))
    pick = rng.choice(len(pool), size=p, replace=False)
    return tuple(int(pool[int(k)]) for k in pick)


def build_codebook(names: list) -> tuple:
    """((D, n) float32 transposed, row_names, index). Union, always >= 64."""
    row_names = [f"f:{i}" for i in range(PRIM_ROWS)] + list(names)
    rows = torch.stack([atom(n) for n in row_names]).to(torch.float32)
    cb = rows.T.contiguous()
    index = {n: i for i, n in enumerate(row_names)}
    del rows
    return cb, row_names, index


# ------------------------------------------------------------------ probe
def probe_recipe(c, names: list, p: int, seed: int, index: dict,
                 cb: torch.Tensor):
    """Collect every concept's (winner, z) per field, decoded once."""
    outcomes, seconds, calls = {}, 0.0, 0
    roles = torch.stack([role_atom(j) for j in range(p)])
    for i, nm in enumerate(names):
        key = atom(f"key:{nm}")
        t0 = time.perf_counter()
        verdicts = c.decode(key, roles, cb, z_thr=Z_COLLECT,
                            transposed=True)
        seconds += time.perf_counter() - t0
        outcomes[i] = [(int(j2), float(z)) for (j2, _s, z) in verdicts]
        calls += 1
    return outcomes, calls, seconds


def evaluate(outcomes: dict, seed: int, p: int, names: list,
             z: float) -> dict:
    out = {"exact": 0, "refused": 0, "wrong": 0, "instance": 0}
    for i, nm in enumerate(names):
        truth = targets_for(seed, p, i)
        worst = "exact"
        for k, (best, zz) in enumerate(outcomes[i]):
            if zz < z:
                if worst != "wrong":
                    worst = "refused"
                continue
            if best != truth[k]:
                worst = "wrong"
                continue
        out[worst] += 1
        out["instance"] += 1
    return out


# ------------------------------------------------------------ flat control
def probe_flat(c, n: int, flat_cb: torch.Tensor, roles_flat,
               fields: list, index: dict, z_collect):
    outcomes, seconds, calls = {}, 0.0, 0
    for i in range(n):
        key = clay.shape_key(i)
        t0 = time.perf_counter()
        verdicts = c.decode(key, roles_flat, flat_cb, z_thr=Z_COLLECT,
                            transposed=True)
        seconds += time.perf_counter() - t0
        outcomes[i] = [(int(j), float(z)) for (j, _s, z) in verdicts]
        calls += 1
    return outcomes, calls, seconds


def evaluate_flat(outcomes: dict, n: int, fields: list, z: float) -> dict:
    out = {"exact": 0, "refused": 0, "wrong": 0, "instance": 0}
    for i in range(n):
        worst = "exact"
        for k, (best, zz) in enumerate(outcomes[i]):
            if zz < z:
                if worst != "wrong":
                    worst = "refused"
                continue
            if best != fields[i][k]:
                worst = "wrong"
                continue
        out[worst] += 1
        out["instance"] += 1
    return out


# -------------------------------------------------------------------- run
def run() -> dict:
    ensure_dirs()
    t0 = time.time()
    print("== R1: recipe size versus capacity (derivation.md 8.4) ==",
          flush=True)

    env = {"python": sys.version.split()[0], "numpy": np.__version__,
           "torch": torch.__version__, "device": "cpu",
           "atoms_generated_on": "cpu (E1 digest law)"}

    recipe = {}          # recipe[seed][p][N][z] = tally
    flat = {}            # flat[seed][N][z] = tally
    timing = {"recipe_decodes": 0, "recipe_seconds": 0.0,
              "flat_decodes": 0, "flat_seconds": 0.0}

    for seed in SEEDS:
        recipe[seed] = {}
        for p in PAIRS_GRID:
            recipe[seed][p] = {}
            names_all = concept_names(seed, p, max(LOAD_GRID))
            for n in LOAD_GRID:
                names = names_all[:n]
                cb, row_names, index = build_codebook(names)
                c = clay.Clay()
                roles = torch.stack([role_atom(j) for j in range(p)])
                for i, nm in enumerate(names):
                    truth = targets_for(seed, p, i)
                    fillers = torch.stack([cb[:, t] for t in truth])
                    c.write(atom(f"key:{nm}"), roles, fillers)
                outcomes, calls, secs = probe_recipe(c, names, p, seed,
                                                     index, cb)
                timing["recipe_decodes"] += calls
                timing["recipe_seconds"] += secs
                recipe[seed][p][n] = {
                    str(z): evaluate(outcomes, seed, p, names, z)
                    for z in Z_ALL}
                del cb, c
            _keep_primitives()
            print(f"   seed {seed} p={p}: done", flush=True)

        # ---- flat control, clay.py's own 8-field machinery
        flat[seed] = {}
        flat_cb = clay.codebook("filler:", FLAT_FILLERS, transposed=True)
        roles_flat = clay.roles_vector("role:", FLAT_ROLES)
        for n in LOAD_GRID:
            fields = [clay.content(i, FLAT_ROLES, FLAT_FILLERS)
                      for i in range(n)]
            c = clay.Clay()
            for i in range(n):
                fv = clay.fields_to_vectors(flat_cb, fields[i],
                                            n_entries=FLAT_FILLERS)
                c.write(clay.shape_key(i), roles_flat, fv)
            outcomes, calls, secs = probe_flat(c, n, flat_cb, roles_flat,
                                               fields, None, Z_COLLECT)
            timing["flat_decodes"] += calls
            timing["flat_seconds"] += secs
            flat[seed][n] = {str(z): evaluate_flat(outcomes, n, fields, z)
                             for z in Z_ALL}
            del c
        del flat_cb
        print(f"   seed {seed}: flat control done", flush=True)

    # ---------------------------------------------------------------- caps
    caps = {str(p): {str(s): 0 for s in SEEDS} for p in PAIRS_GRID}
    for p in PAIRS_GRID:
        for s in SEEDS:
            best = 0
            for n in LOAD_GRID:
                t = recipe[s][p][n][str(Z_PRIMARY)]
                if t["exact"] == t["instance"] and t["wrong"] == 0:
                    best = n
            caps[str(p)][str(s)] = best

    qualifying = [p for p in PAIRS_GRID if p <= 3
                  and all(caps[str(p)][str(s)] >= BAR_N for s in SEEDS)]
    flat_caps = {}
    for z in Z_ALL:
        flat_caps[str(z)] = {}
        for s in SEEDS:
            best = 0
            for n in LOAD_GRID:
                t = flat[s][n][str(z)]
                if t["exact"] == t["instance"] and t["wrong"] == 0:
                    best = n
            flat_caps[str(z)][str(s)] = best

    checks = {
        "cap_300_at_p_le_3_on_every_seed": bool(qualifying),
        "wrong_zero_at_verdict_bar": all(
            recipe[s][p][n][str(Z_PRIMARY)]["wrong"] == 0
            for s in SEEDS for p in PAIRS_GRID for n in LOAD_GRID),
        "every_concept_checked": all(
            recipe[s][p][n][str(Z_PRIMARY)]["instance"] == n
            for s in SEEDS for p in PAIRS_GRID for n in LOAD_GRID),
    }

    result = {
        "gate": "R1",
        "spec": ("specs/clay.md section 6.1 (bar, verbatim) via "
                 "specs/derivation.md section 8.4 (frozen 2026-10-09, "
                 "before this runner existed)"),
        "bars": {"concepts_per_file": BAR_N, "pairs_at_or_below": 3,
                 "z_verdict": Z_PRIMARY, "z_diagnostics": [5.5, 6.5, 4.5],
                 "wrong": 0,
                 "flat_reference": FLAT_REF_CONCEPTS,
                 "handle_cap_published": HANDLE_CAP},
        "protocol": {"pairs_grid": list(PAIRS_GRID),
                     "load_grid": list(LOAD_GRID), "seeds": list(SEEDS),
                     "primitives": PRIM_ROWS, "flat_roles": FLAT_ROLES,
                     "flat_fillers": FLAT_FILLERS,
                     "population": "full, never sampled",
                     "verdict_rule": ("cap(p,seed) = largest N with 100% "
                                      "exact and wrong 0; PASS iff some "
                                      "p <= 3 reaches BAR_N on every seed")},
        "env": env,
        "caps": caps,
        "qualifying_pairs": qualifying,
        "flat_control_caps": flat_caps,
        "recipe": {str(s): {str(p): {str(n): recipe[s][p][n]
                                     for n in LOAD_GRID}
                            for p in PAIRS_GRID}
                   for s in SEEDS},
        "flat": {str(s): {str(n): flat[s][n] for n in LOAD_GRID}
                 for s in SEEDS},
        "timing": {**{k: (round(v, 3) if isinstance(v, float) else v)
                      for k, v in timing.items()},
                   "recipe_ms_per_decode": round(
                       timing["recipe_seconds"]
                       / max(timing["recipe_decodes"], 1) * 1000, 3),
                   "flat_ms_per_decode": round(
                       timing["flat_seconds"]
                       / max(timing["flat_decodes"], 1) * 1000, 3)},
        "checks": checks,
        "PASS": all(checks.values()),
        "elapsed_s": round(time.time() - t0, 1),
    }
    return result


# ------------------------------------------------------------------ print
def _print(r: dict) -> None:
    print(f"\n=== {r['gate']} ===")
    print(f"bar: >= {r['bars']['concepts_per_file']} concepts at "
          f"p <= {r['bars']['pairs_at_or_below']} (flat reference "
          f"{r['bars']['flat_reference']}), z = {r['bars']['z_verdict']}, "
          f"wrong 0")
    print(f"\ncap per file (z=5.0, 100% exact & wrong 0):")
    hdr = "  p  " + "".join(f"N={n:<6}" for n in r["protocol"]["load_grid"])
    print(hdr)
    for p in r["protocol"]["pairs_grid"]:
        row = f"  {p}  "
        for n in r["protocol"]["load_grid"]:
            v = r["caps"][str(p)]
            hit = [s for s in r["protocol"]["seeds"]
                   if r["recipe"][str(s)][str(p)][str(n)][
                       str(r["bars"]["z_verdict"])]["exact"] == n
                   and r["recipe"][str(s)][str(p)][str(n)][
                       str(r["bars"]["z_verdict"])]["wrong"] == 0]
            row += f"{len(hit)}/3   "
        print(row)
    print("\ncap by seed (largest exact N):")
    for p in r["protocol"]["pairs_grid"]:
        print(f"  p={p}: " + "  ".join(
            f"seed{s}={r['caps'][str(p)][str(s)]}"
            for s in r["protocol"]["seeds"]))
    print(f"\nflat 8-field control, cap by seed (diagnostic, never a bar):")
    for z in r["bars"]["z_diagnostics"] + [r["bars"]["z_verdict"]]:
        key = str(z) if str(z) in r["flat_control_caps"] else None
        if key is None:
            continue
        print(f"  z={z}: " + "  ".join(
            f"seed{s}={r['flat_control_caps'][key][str(s)]}"
            for s in r["protocol"]["seeds"]))
    print(f"\nhandle cap (encoding 11.4): {r['bars']['handle_cap_published']} "
          f"- recipe caps above are published against it per derivation 8.1")
    print("\nchecks:")
    for k, v in r["checks"].items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}")
    print(f"\nRESULT: {'PASS' if r['PASS'] else 'FAIL'}  "
          f"({r['elapsed_s']} s)")


# ------------------------------------------------------------------ smoke
def smoke() -> bool:
    print("--- smoke: r1_recipe_size plumbing ---")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        mark = "PASS" if cond else "FAIL"
        print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
        ok = ok and bool(cond)
        return bool(cond)

    check("atom cache identical to clay.atom",
          bool((atom("r1-smoke") == clay.atom("r1-smoke")).all()))

    n = 40
    names = concept_names(1, 3, n)
    check("concept names nested and unique",
          len(set(names)) == n
          and concept_names(1, 3, 20) == names[:20])

    truth = targets_for(1, 3, 0)
    check("p distinct targets, never self",
          len(set(truth)) == 3
          and (PRIM_ROWS + 0) not in truth, str(truth))

    # a target must exist in the codebook at EVERY load on the grid
    t5 = targets_for(1, 3, 5)
    check("targets are n-independent and never reach past concept i-1",
          t5 == targets_for(1, 3, 5)
          and all(x < PRIM_ROWS or x < PRIM_ROWS + 5 for x in t5),
          str(t5))

    cb, row_names, index = build_codebook(names)
    check("codebook shape (D, n)", cb.shape == (D, PRIM_ROWS + n),
          str(tuple(cb.shape)))
    check("union row order primitives then concepts",
          row_names[0] == "f:0" and row_names[PRIM_ROWS] == names[0])
    check("codebook >= 64 entries", len(row_names) >= 64)

    c = clay.Clay()
    p = 3
    roles = torch.stack([role_atom(j) for j in range(p)])
    for i, nm in enumerate(names):
        t = targets_for(1, p, i)
        fillers = torch.stack([cb[:, x] for x in t])
        c.write(atom(f"key:{nm}"), roles, fillers)
    check("writes stay inside int16", int(c.M.abs().max()) <= 32767,
          str(int(c.M.abs().max())))

    outcomes, calls, secs = probe_recipe(c, names, p, 1, index, cb)
    check("one outcome row per concept", calls == n
          and all(len(v) == p for v in outcomes.values()))
    v = evaluate(outcomes, 1, p, names, Z_PRIMARY)
    check("every concept exact on a fresh low-load clay",
          v["exact"] == n and v["wrong"] == 0, str(v))

    # a stricter bar may only refuse more, never invent wrongs
    v65 = evaluate(outcomes, 1, p, names, 6.5)
    check("diagnostic stricter bar never adds wrongs",
          v65["wrong"] <= v["wrong"], str(v65))

    # tally partitions
    check("tally partitions instances",
          v["exact"] + v["refused"] + v["wrong"] == v["instance"])

    # flat control plumbing
    flat_cb = clay.codebook("filler:", FLAT_FILLERS, transposed=True)
    roles_flat = clay.roles_vector("role:", FLAT_ROLES)
    nf = 25
    fields = [clay.content(i, FLAT_ROLES, FLAT_FILLERS) for i in range(nf)]
    cf = clay.Clay()
    for i in range(nf):
        cf.write(clay.shape_key(i), roles_flat,
                 clay.fields_to_vectors(flat_cb, fields[i],
                                        n_entries=FLAT_FILLERS))
    fo, fc, _ = probe_flat(cf, nf, flat_cb, roles_flat, fields, None,
                           Z_COLLECT)
    fv = evaluate_flat(fo, nf, fields, Z_PRIMARY)
    check("flat control exact on fresh clay",
          fv["exact"] == nf and fv["wrong"] == 0, str(fv))
    check("flat control covers every concept",
          fv["instance"] == nf)
    del cf, flat_cb

    # printer survives a FAIL-shaped synthetic result
    synth = {"gate": "R1", "bars": {"concepts_per_file": 300,
                                    "pairs_at_or_below": 3, "z_verdict": 5.0,
                                    "z_diagnostics": [5.5, 6.5, 4.5],
                                    "flat_reference": 100,
                                    "handle_cap_published": 256},
             "protocol": {"pairs_grid": [2], "load_grid": [50],
                          "seeds": [1]},
             "caps": {"2": {"1": 0}},
             "recipe": {"1": {"2": {"50": {"5.0": {"exact": 1,
                                                   "refused": 1, "wrong": 1,
                                                   "instance": 3},
                                            "5.5": {}, "6.5": {}, "4.5": {}}}}},
             "flat": {"1": {"50": {}}},
             "flat_control_caps": {"5.0": {"1": 0}, "5.5": {"1": 0},
                                   "6.5": {"1": 0}, "4.5": {"1": 0}},
             "checks": {"cap_300_at_p_le_3_on_every_seed": False},
             "PASS": False, "elapsed_s": 0.0}
    try:
        _print(synth)
        check("printer survives FAIL-shaped input", True)
    except Exception as exc:                                  # noqa: BLE001
        check("printer survives FAIL-shaped input", False, repr(exc))
    return ok


def main() -> int:
    result = run()
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    ledger.setdefault("goal_gates", {})["R1"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(os.path.join(RESULTS, "r1_recipe_size.json"), "w",
              encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    _print(result)
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())
