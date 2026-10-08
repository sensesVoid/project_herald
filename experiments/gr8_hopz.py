"""G-R8 — hop-z recalibration (TRAINING.md section 4, the G-R2 vehicle).

The gate text is pre-registered in TRAINING.md section 4 (2026-10-08,
before this file exists). This docstring freezes the implementation
choices that text leaves open, BEFORE the runner first runs:

  bars    PASS <=>
            calibration rule finds a z* (smallest grid z with pooled
            wrong == 0 AND background false-accept rate <= 1% on seeds
            91-93; no candidate => FAIL loudly), AND
            the three G-R2 verdict bars hold at z* on seeds 1-3:
              every chain at depth <= 4 is 100% exact (capped arm),
              every chain at depth >  4 refuses 100% (capped arm),
              wrong == 0 everywhere (both arms, all depths).
          One refusal fails. Nothing else is barred: refusal rates at
          every grid z are the published calibration curve, never a
          criterion (frozen table).

  grid    {4.00, 4.25, ..., 8.00} — 0.25 step, 17 points, spans both
          sides of G-R2's 6.474 refusal and the 6.5 headline.

  calib   seeds 91, 92, 93 (G-R1's calibration seeds, disjoint from
          verdict seeds 1-3), depths {1, 4} = the refusal depth and the
          cap boundary, G-R2's full chain populations at those depths
          (1,024 + 256 chains per seed), G-R2's capped-arm mechanism
          verbatim (gr2's loaders, chains, instance clays, relation,
          stop conditions — imported, never re-implemented).

  collect ONE ungated walk pass per chain, every z evaluated offline
          (T3's collect-once/evaluate-offline pattern, disclosed in the
          frozen table). Why this is exact: clay._verdicts returns the
          score row's argmax (a function of the clay and probe alone)
          and gates only the ACCEPT decision on z, so the path a walk
          takes never depends on z — z decides only where it stops.
          gr2's walk order (leaf check, then cap, then z refusal) is
          z-independent too. The recorder is therefore gr2's walk with
          the z gate moved offline, and smoke PROVES the equivalence:
          gr2's live walk at z 6.5 vs this file's offline evaluator on
          the same recorded paths must classify identically, plus a
          CPU-vs-GPU path/z agreement check (device choice below).

  bg FA   background false-accept population (frozen here): per
          (calibration seed x calibration depth), probe all of the
          seed's 1,024 word keys against the depth-matched background
          clay (gr2's background_clay: 600 - d records whose keys are
          bg:i — no word key is ever written there, so every probe is
          a never-written key, rule 3). One decode per probe (ungated),
          accept iff z >= candidate z. Pooled over the 6 cells =
          6,144 probes per grid point; rate = accepts / probes.
          FA(z) <= 1% is the rule's second condition.

  verdict seeds 1-3, depths {1,2,4,8,16}, both arms (capped 4,
          uncapped 32), full chain populations, 600-pair background —
          G-R2's protocol verbatim, evaluated offline at z* from the
          same recording pass (both arms coincide in path; the cap is
          applied by the evaluator, not by the recorder). MAX_DEPTH
          stays 4. G-R2's own numbers are re-evaluated offline at
          z = 6.5 from THESE paths and compared count-by-count against
          results/gr2_depth.json (informational per the frozen table —
          a mismatch would be published, never hidden).

  device  cuda f32 resident when available (the frozen table publishes,
          not freezes, the device), else cpu f32. Rationale on the
          record: G-R2's CPU walk measured 905.6 s at ~32 ms/hop, and
          this gate adds 6,144 calibration walks and 6,144 background
          probes to G-R2's full verdict population — CPU would bust the
          standing < 10 min wall budget before any verdict. Atoms are
          ALWAYS generated on CPU (E1 digest law) and moved transiently;
          CUBLAS_WORKSPACE_CONFIG=:4096:8 is set at launch (recorded in
          environment). The faithfulness evidence for the device move is
          the z=6.5 cross-check above plus smoke's CPU-vs-GPU agreement.

  scope   hop-z is per-representation (section 5): whatever z* lands,
          headline z = 6.5 and every T-gate bar are untouched — this
          runner writes nothing outside results/gr8_hopz.json, the
          ledger G-R8 entry, and its prints.

Run:
  CUBLAS_WORKSPACE_CONFIG=:4096:8 .venv/Scripts/python.exe \
      experiments/gr8_hopz.py --smoke        # < 2 min
  CUBLAS_WORKSPACE_CONFIG=:4096:8 .venv/Scripts/python.exe \
      experiments/gr8_hopz.py                # budget < 10 min

House pattern: main() writes results/gr8_hopz.json, updates the ledger
under goal_gates.G-R8, prints, exits 0 on PASS / 1 on FAIL.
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
import gr2_depth as g2  # noqa: E402  the frozen mechanism, imported

# ------------------------------------------------------------------ constants
CALIB_SEEDS = (91, 92, 93)        # G-R1's calibration seeds
VERDICT_SEEDS = g2.SEEDS          # (1, 2, 3) — G-R2's verdict seeds
CALIB_DEPTHS = (1, 4)             # refusal depth + cap boundary (table)
DEPTHS = g2.DEPTHS                # (1, 2, 4, 8, 16)
Z_GRID = tuple(round(4.0 + 0.25 * i, 2) for i in range(17))   # 4.00 .. 8.00
FA_BAR = 0.01                     # background false-accept, rule condition 2
WRONG_BAR = 0                     # rule condition 1 and the verdict bar
Z_GR2 = g2.Z_THR                  # 6.5 — published comparison, never a bar
DEVICE_OK = torch.cuda.is_available()


def device():
    return torch.device("cuda") if DEVICE_OK else torch.device("cpu")


def sync(dev) -> None:
    if dev.type == "cuda":
        torch.cuda.synchronize()


# ------------------------------------------------------- recording + offline
def record_walk(c, head: str, cb, row_names: list, rel_1, dev) -> tuple:
    """(hops, seconds): the walk with the z gate moved offline.

    hop = {name, score, z} for each decode performed; stops at a leaf or
    after RUNAWAY_HOPS decodes (gr2's guard — chains are <= 16 hops, so
    the guard is never reachable on these populations).
    """
    sync(dev)
    t0 = time.perf_counter()
    hops, cur = [], head
    while not g2.is_leaf(cur) and len(hops) < g2.RUNAWAY_HOPS:
        key = g2.key_atom(cur).to(dev)
        v = c.decode(key, rel_1, cb, z_thr=float("-inf"), transposed=True)[0]
        j = v[0]
        if j is None:      # unreachable at z_thr = -inf; a bug, not a refusal
            raise RuntimeError("ungated decode refused — recorder invariant")
        cur = row_names[j]
        hops.append({"name": cur, "score": v[1], "z": v[2]})
    sync(dev)
    return hops, time.perf_counter() - t0


def eval_path(hops: list, head: str, cap: int, z: float) -> dict:
    """Offline verdict from a recorded path — gr2's walk order, verbatim:
    leaf check first, then cap, then per-hop z refusal."""
    cur, k = head, 0
    while True:
        if g2.is_leaf(cur):
            return {"kind": "answered", "answer": cur, "hops": k}
        if k == cap:
            return {"kind": "refused", "reason": "depth_cap", "hops": k}
        if k >= g2.RUNAWAY_HOPS:
            return {"kind": "refused", "reason": "runaway", "hops": k}
        if k >= len(hops):
            return {"kind": "refused", "reason": "record_exhausted", "hops": k}
        if hops[k]["z"] < z:
            return {"kind": "refused", "reason": "z", "hops": k}
        cur = hops[k]["name"]
        k += 1


def label(result: dict, truth: str) -> str:
    return g2.classify_walk(result, truth)


# ------------------------------------------------------------- rule + tally
def pick_z_star(curve: list) -> tuple:
    """(z* or None, rule_row): smallest grid z with wrong == 0 and FA <= 1%."""
    for row in curve:
        if row["pooled_wrong"] == WRONG_BAR and row["fa_rate"] <= FA_BAR:
            return row["z"], row
    return None, None


def _empty() -> dict:
    return {"exact": 0, "refused": 0, "wrong": 0, "reasons": {},
            "instance": 0}


def _tally(counts: dict, result: dict, truth: str) -> None:
    lab = label(result, truth)
    counts[lab] += 1
    counts["instance"] += 1
    if lab == "refused":
        r = result["reason"]
        counts["reasons"][r] = counts["reasons"].get(r, 0) + 1


# -------------------------------------------------------------------- run
def _collect_seed(seed: int, depths: tuple, cb_dev, row_names: list,
                  rel_1, dev, phase: str) -> tuple:
    """(paths, hop_seconds, hop_count) for one seed's chains.

    One recording pass per chain (frozen collection); gr2's builders
    verbatim, clay moved to device for the pass.
    """
    word_ids = g2.load_word_ids()
    vocab = g2.sample_vocab(len(word_ids), g2.K_WORDS, seed)
    word_rows = [word_ids[i] for i in vocab]
    paths, hop_s, hop_n = [], 0.0, 0
    for depth in depths:
        chains = g2.build_chains(word_rows, depth)
        if not chains:
            raise RuntimeError(f"zero chains at depth {depth} — "
                               "a gate with zero instances is not evidence")
        for chain in chains:
            c = g2.instance_clay(depth, chain)
            c.M = c.M.to(dev)
            hops, secs = record_walk(c, chain["nodes"][0], cb_dev,
                                     row_names, rel_1, dev)
            paths.append({"seed": seed, "depth": depth,
                          "head": chain["nodes"][0],
                          "truth": chain["leaf"], "hops": hops})
            hop_s += secs
            hop_n += len(hops)
        print(f"   {phase} seed {seed} depth {depth}: {len(chains)} chains "
              f"recorded", flush=True)
    return paths, hop_s, hop_n


def _bg_probes(seed: int, cb_dev, row_names: list, rel_1, dev) -> dict:
    """{depth: [z, ...]}: every word key probed on the depth-matched
    background clay — all never-written (frozen population, 1,024/cell)."""
    word_ids = g2.load_word_ids()
    vocab = g2.sample_vocab(len(word_ids), g2.K_WORDS, seed)
    word_rows = [word_ids[i] for i in vocab]
    out = {}
    for depth in CALIB_DEPTHS:
        c = clay.Clay()
        c.M = g2.background_clay(depth).M.clone().to(dev)
        keys = [g2.key_atom(w).to(dev) for w in word_rows]
        zs = []
        for b0 in range(0, len(keys), 256):
            batch = keys[b0:b0 + 256]
            verdicts = c.decode_many(batch, rel_1, cb_dev,
                                     z_thr=float("-inf"), transposed=True)
            for vs in verdicts:
                zs.append(vs[0][2])
        out[depth] = zs
    return out


def _curve(paths: list, bg_zs: dict) -> list:
    """Calibration curve: per grid z, walk tallies (capped arm) + FA rate."""
    curve = []
    pooled_probes = sum(len(v) for v in bg_zs.values())
    for z in Z_GRID:
        agg = _empty()
        for p in paths:
            r = eval_path(p["hops"], p["head"], g2.MAX_DEPTH, z)
            _tally(agg, r, p["truth"])
        accepts = sum(1 for depth in bg_zs for zz in bg_zs[depth]
                      if zz >= z)
        curve.append({
            "z": z,
            "pooled_exact": agg["exact"],
            "pooled_refused": agg["refused"],
            "pooled_wrong": agg["wrong"],
            "pooled_instance": agg["instance"],
            "refusal_by_depth": {
                str(d): _depth_reasons(paths, d, z, "z")
                for d in CALIB_DEPTHS},
            "fa_accepts": accepts,
            "fa_probes": pooled_probes,
            "fa_rate": round(accepts / pooled_probes, 6),
        })
    return curve


def _depth_reasons(paths: list, depth: int, z: float, reason: str) -> int:
    return sum(1 for p in paths if p["depth"] == depth
               and (r := eval_path(p["hops"], p["head"],
                                   g2.MAX_DEPTH, z))["kind"] == "refused"
               and r["reason"] == reason)


def _verdict(paths: list, z: float) -> tuple:
    """(per_seed, pooled) over both arms at one z — G-R2's protocol."""
    per_seed = []
    for seed in VERDICT_SEEDS:
        for depth in DEPTHS:
            for arm, cap in (("capped", g2.MAX_DEPTH),
                             ("uncapped", g2.UNCAPPED)):
                counts = _empty()
                for p in paths:
                    if p["seed"] != seed or p["depth"] != depth:
                        continue
                    r = eval_path(p["hops"], p["head"], cap, z)
                    _tally(counts, r, p["truth"])
                per_seed.append({"seed": seed, "depth": depth,
                                 "arm": arm, **counts})
    pooled = {"capped": {}, "uncapped": {}}
    for arm in pooled:
        for d in DEPTHS:
            agg = _empty()
            rows = [p for p in per_seed
                    if p["arm"] == arm and p["depth"] == d]
            for p in rows:
                for k in ("exact", "refused", "wrong", "instance"):
                    agg[k] += p[k]
                for rn, n in p["reasons"].items():
                    agg["reasons"][rn] = agg["reasons"].get(rn, 0) + n
            agg["seeds"] = len(rows)
            pooled[arm][str(d)] = agg
    return per_seed, pooled


def _crosscheck(paths: list) -> dict:
    """Offline z=6.5 verdict vs G-R2's stored counts (informational)."""
    path = os.path.join(RESULTS, "gr2_depth.json")
    if not os.path.exists(path):
        return {"available": False}
    with open(path, encoding="utf-8") as fh:
        stored = json.load(fh)
    _, pooled = _verdict(paths, Z_GR2)
    rows, match = [], True
    for arm in ("capped", "uncapped"):
        for d in DEPTHS:
            s = stored["pooled"][arm][str(d)]
            m = pooled[arm][str(d)]
            same = all(s[k] == m[k] for k in ("exact", "refused", "wrong",
                                              "instance"))
            match = match and same
            rows.append({"arm": arm, "depth": d,
                         "stored": {k: s[k] for k in ("exact", "refused",
                                                      "wrong", "instance")},
                         "rerun": {k: m[k] for k in ("exact", "refused",
                                                    "wrong", "instance")},
                         "match": same})
    return {"available": True, "z": Z_GR2,
            "all_counts_match": match, "rows": rows}


def run() -> dict:
    ensure_dirs()
    t0 = time.time()
    dev = device()
    use_cuda = dev.type == "cuda"
    print("== G-R8 hop-z recalibration: setup ==", flush=True)
    print(f"   device: {dev} · atoms CPU (E1) · grid {Z_GRID[0]}.."
          f"{Z_GRID[-1]} step 0.25 ({len(Z_GRID)} points)", flush=True)

    env = {
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "torch": torch.__version__,
        "cuda_available": DEVICE_OK,
        "device": str(dev) + ("-f32-resident" if use_cuda else "-f32"),
        "gpu": (torch.cuda.get_device_name(0) if use_cuda else None),
        "cublas_workspace_config": os.environ.get("CUBLAS_WORKSPACE_CONFIG"),
        "atoms_generated_on": "cpu (E1 digest law)",
    }

    # ---- calibration: seeds 91-93, depths {1, 4}, one pass each ----------
    print("== calibration (seeds 91, 92, 93 · depths 1, 4) ==", flush=True)
    calib_paths, calib_hop_s, calib_hop_n = [], 0.0, 0
    bg_zs = {}
    for seed in CALIB_SEEDS:
        word_ids = g2.load_word_ids()
        vocab = g2.sample_vocab(len(word_ids), g2.K_WORDS, seed)
        word_rows = [word_ids[i] for i in vocab]
        cb, row_names = g2.build_codebook(word_rows)
        cb_dev = cb.to(dev)
        _, rel_1 = g2.relation()
        rel_dev = rel_1.to(dev)
        paths, secs, n = _collect_seed(seed, CALIB_DEPTHS, cb_dev,
                                       row_names, rel_dev, dev, "calib")
        calib_paths += paths
        calib_hop_s += secs
        calib_hop_n += n
        cell = _bg_probes(seed, cb_dev, row_names, rel_dev, dev)
        for d, zs in cell.items():
            bg_zs.setdefault(d, []).extend(zs)
        del cb, cb_dev

    curve = _curve(calib_paths, bg_zs)
    z_star, rule_row = pick_z_star(curve)
    print(f"   calibration curve: {len(curve)} grid points; "
          + (f"z* = {z_star}" if z_star is not None else
             "NO candidate satisfies the rule"), flush=True)

    # ---- verdict: seeds 1-3, full population ------------------------------
    print("== verdict (seeds 1, 2, 3 · full populations) ==", flush=True)
    verdict_paths, v_hop_s, v_hop_n = [], 0.0, 0
    for seed in VERDICT_SEEDS:
        word_ids = g2.load_word_ids()
        vocab = g2.sample_vocab(len(word_ids), g2.K_WORDS, seed)
        word_rows = [word_ids[i] for i in vocab]
        cb, row_names = g2.build_codebook(word_rows)
        cb_dev = cb.to(dev)
        _, rel_1 = g2.relation()
        rel_dev = rel_1.to(dev)
        paths, secs, n = _collect_seed(seed, DEPTHS, cb_dev, row_names,
                                       rel_dev, dev, "verdict")
        verdict_paths += paths
        v_hop_s += secs
        v_hop_n += n
        del cb, cb_dev

    if z_star is None:
        per_seed, pooled = [], {"capped": {}, "uncapped": {}}
        cross = _crosscheck(verdict_paths)
        first_break = None
    else:
        per_seed, pooled = _verdict(verdict_paths, z_star)
        cross = _crosscheck(verdict_paths)
        first_break = None
        for d in DEPTHS:
            u = pooled["uncapped"][str(d)]
            if u["exact"] < u["instance"]:
                first_break = d
                break

    cap = pooled["capped"] if pooled["capped"] else {}
    ok_rule = z_star is not None
    ok_exact = bool(cap) and all(cap[str(d)]["exact"] == cap[str(d)]["instance"]
                                 for d in (1, 2, 4))
    ok_refuse = bool(cap) and all(cap[str(d)]["refused"] == cap[str(d)]["instance"]
                                  for d in (8, 16))
    ok_wrong = bool(per_seed) and all(p["wrong"] == WRONG_BAR
                                      for p in per_seed)
    passed = ok_rule and ok_exact and ok_refuse and ok_wrong

    total_hops = calib_hop_n + v_hop_n
    total_walk_s = calib_hop_s + v_hop_s
    result = {
        "gate": "G-R8",
        "namespace": "goal_gates",
        "date": "2026-10-08",
        "question": ("does G-R1's calibration rule, hop-adapted on seeds "
                     "91-93, produce a z* at which G-R2's three verdict "
                     "bars hold exactly on seeds 1-3?"),
        "bars": {
            "calibration_rule": ("smallest grid z with pooled wrong == 0 AND "
                                 f"background FA <= {FA_BAR} (seeds 91-93); "
                                 "no candidate => FAIL loudly"),
            "grid": list(Z_GRID),
            "calib_seeds": list(CALIB_SEEDS),
            "verdict": ("100% exact at every depth <= 4 (capped); 100% "
                        "refuse crossing the cap; wrong == 0 everywhere "
                        "(both arms, all seeds) — one refusal fails"),
            "max_depth": g2.MAX_DEPTH,
            "z_star": z_star,
            "z_gr2_published": Z_GR2,
            "cap_pairs": g2.CAP_PAIRS,
            "wrong_bar": WRONG_BAR,
            "fa_bar": FA_BAR,
        },
        "protocol": {
            "mechanism": ("G-R2 verbatim, imported: write(key, "
                          "[defined-by], [target]); hop = activate -> "
                          "probe x relation -> decode"),
            "collection": ("one ungated recording pass per chain; every "
                           "candidate z evaluated offline "
                           "(collect-once/evaluate-offline, disclosed); "
                           "equivalence to a live z-gated walk proven in "
                           "smoke against gr2's walk"),
            "calibration_population": (f"depths {list(CALIB_DEPTHS)} x "
                                       "G-R2's full chain populations x "
                                       "seeds 91-93"),
            "bg_fa_population": ("every calibration seed's 1,024 word keys "
                                 "probed on the depth-matched background "
                                 "clay (600 - d records, no word key ever "
                                 "written); pooled over 6 cells = "
                                 f"{sum(len(v) for v in bg_zs.values())} "
                                 "probes per grid point"),
            "arms": {"capped": g2.MAX_DEPTH, "uncapped": g2.UNCAPPED},
            "depths": list(DEPTHS),
            "verdict_seeds": list(VERDICT_SEEDS),
            "vocab": (f"G-R1 K={g2.K_WORDS} per seed, nested prefix "
                      "permutation"),
            "codebook_rows": g2.CODEBOOK_ROWS,
            "background": (f"{g2.CAP_PAIRS} - d records per instance, "
                           "G-R2's accounting"),
            "relation": g2.REL_NAME,
            "refusal_rates": ("published per grid z; never a criterion "
                              "(frozen table)"),
        },
        "environment": env,
        "calibration": {
            "curve": curve,
            "z_star": z_star,
            "rule_row": rule_row,
            "walks": len(calib_paths),
            "hops": calib_hop_n,
            "ms_per_hop": (round(calib_hop_s / calib_hop_n * 1e3, 2)
                           if calib_hop_n else None),
        },
        "verdict": {"z": z_star, "per_seed": per_seed, "pooled": pooled,
                    "walks": len(verdict_paths), "hops": v_hop_n,
                    "ms_per_hop": (round(v_hop_s / v_hop_n * 1e3, 2)
                                   if v_hop_n else None)},
        "gr2_crosscheck": cross,
        "first_break_depth": first_break,
        "checks": {"calibration_rule_found_z_star": ok_rule,
                   "exact_all_le_max": ok_exact,
                   "refuse_beyond_max": ok_refuse,
                   "wrong_zero_everywhere": ok_wrong,
                   "gr2_counts_match_at_6_5":
                       cross.get("all_counts_match")},
        "scope_note": ("hop-z is per-representation: headline z = 6.5 and "
                       "every T-gate bar are untouched by this gate"),
        "seconds_total": round(time.time() - t0, 1),
        "PASS": passed,
    }
    print(f"   total hops {total_hops} in {total_walk_s:.1f}s walk time",
          flush=True)
    return result


# ---------------------------------------------------------------- printing
def _print(r: dict) -> None:
    print("\n== G-R8 hop-z recalibration - "
          f"{r['environment']['device']}, atoms CPU ==")
    cal = r["calibration"]
    print(f"   calibration: {cal['walks']} walks / {cal['hops']} hops at "
          f"{cal['ms_per_hop']} ms/hop · verdict: {r['verdict']['walks']} "
          f"walks / {r['verdict']['hops']} hops at "
          f"{r['verdict']['ms_per_hop']} ms/hop")
    print(f"   {'z':>5} {'exact':>7} {'refused':>8} {'wrong':>6} "
          f"{'FA':>9} {'FA rate':>9}")
    for row in cal["curve"]:
        mark = " <- z*" if row["z"] == cal["z_star"] else ""
        print(f"   {row['z']:>5.2f} {row['pooled_exact']:>7} "
              f"{row['pooled_refused']:>8} {row['pooled_wrong']:>6} "
              f"{row['fa_accepts']:>4}/{row['fa_probes']} "
              f"{row['fa_rate']:>9.5f}{mark}")
    zs = cal["z_star"]
    print(f"   z* = {zs}" if zs is not None else
          "   z* = NONE — the rule found no candidate (FAIL loudly)")
    if r["verdict"]["pooled"]["capped"]:
        print(f"   verdict at z* · {'depth':>5} {'chains':>7} | "
              f"{'capped ex/ref/wr':>19} | {'uncapped ex/ref/wr':>19}")
        for d in DEPTHS:
            c = r["verdict"]["pooled"]["capped"][str(d)]
            u = r["verdict"]["pooled"]["uncapped"][str(d)]
            print(f"   {'':>13}{d:>5} {c['instance']:>7} | "
                  f"{c['exact']:>7}/{c['refused']:>6}/{c['wrong']:>4} | "
                  f"{u['exact']:>7}/{u['refused']:>6}/{u['wrong']:>4}")
    cr = r["gr2_crosscheck"]
    if cr.get("available"):
        print(f"   z=6.5 cross-check vs G-R2 stored counts: "
              f"{'ALL MATCH' if cr['all_counts_match'] else 'MISMATCH (published)'}")
        for row in cr["rows"]:
            if not row["match"]:
                print(f"      !! {row['arm']} d={row['depth']}: "
                      f"stored {row['stored']} vs rerun {row['rerun']}")
    ck = r["checks"]
    print(f"   checks: rule {ck['calibration_rule_found_z_star']} · "
          f"exact<=4 {ck['exact_all_le_max']} · refuse>4 "
          f"{ck['refuse_beyond_max']} · wrong==0 "
          f"{ck['wrong_zero_everywhere']} · gr2-match "
          f"{ck['gr2_counts_match_at_6_5']}")
    print(f"   -> {'PASS' if r['PASS'] else 'FAIL'} "
          f"({r['seconds_total']}s)")


# ------------------------------------------------------------------- smoke
def smoke() -> bool:
    print("--- smoke: gr8_hopz plumbing + offline/live equivalence ---")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        mark = "PASS" if cond else "FAIL"
        print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
        ok = ok and bool(cond)
        return bool(cond)

    dev = device()
    check("device selected", True, str(dev))

    # leaf + atom identity (gr2's, re-asserted here)
    check("leaf: numeral is a leaf", g2.is_leaf("EN-#-42"))
    check("leaf: word is not a leaf", not g2.is_leaf("EN-W-N-000000"))
    a1, a2 = g2.atom("EN-W-N-000007"), clay.atom("EN-W-N-000007")
    check("atom memo identical to clay.atom", bool((a1 == a2).all()))

    # chains: counts + hand-checked writes (16-word toy vocab)
    vocab = np.array([f"EN-W-N-{i:06d}" for i in range(16)])
    counts = {d: len(g2.build_chains(vocab, d)) for d in (1, 2, 4, 8)}
    check("chain counts = 16/d", counts == {1: 16, 2: 8, 4: 4, 8: 2},
          str(counts))
    ch4 = g2.build_chains(vocab, 4)
    check("chain writes end at the leaf",
          g2.chain_writes(ch4[0])[-1] == ("EN-W-N-000003", "EN-#-0"),
          str(g2.chain_writes(ch4[0])[-1]))

    # toy codebook: primitives + 10 words + leaves
    words = [f"EN-W-N-{i:06d}" for i in range(10)]
    cb, row_names = g2.build_codebook(words)
    check("codebook shape + row order",
          cb.shape == (D := clay.D, g2.PRIM_ROWS + 10 + g2.LEAF_ROWS)
          and row_names[g2.PRIM_ROWS] == words[0], str(tuple(cb.shape)))
    cb_dev = cb.to(dev)
    _, rel_1 = g2.relation()
    rel_dev = rel_1.to(dev)

    # recorder path: clean clay, depth-4 chain, no background
    c = clay.Clay()
    for key, target in g2.chain_writes(ch4[0]):
        c.write(g2.key_atom(key), rel_1, g2.atom(target).unsqueeze(0))
    c_dev = clay.Clay()
    c_dev.M = c.M.to(dev)
    hops, _ = record_walk(c_dev, ch4[0]["nodes"][0], cb_dev, row_names,
                          rel_dev, dev)
    check("recorder: path is the chain then the leaf",
          [h["name"] for h in hops]
          == [f"EN-W-N-{i:06d}" for i in range(1, 4)] + ["EN-#-0"],
          str([h["name"] for h in hops]))
    check("recorder: every hop carries a finite z",
          all(np.isfinite(h["z"]) for h in hops))

    # THE equivalence: gr2's live walk at 6.5 vs offline evaluator
    for cap, arm in ((g2.MAX_DEPTH, "capped"), (g2.UNCAPPED, "uncapped")):
        live = g2.walk(c, ch4[0]["nodes"][0], cap, cb, row_names)
        off = eval_path(hops, ch4[0]["nodes"][0], cap, 6.5)
        same = (live["kind"] == off["kind"]
                and live.get("answer") == off.get("answer")
                and live.get("reason") == off.get("reason")
                and live["hops"] == off["hops"])
        check(f"offline == gr2 live walk at 6.5 ({arm})", same,
              f"live={live} offline={off}")

    # cap semantics offline: depth-8 chain, capped vs uncapped at 6.5
    ch8 = g2.build_chains(vocab, 8)
    c8 = clay.Clay()
    for key, target in g2.chain_writes(ch8[0]):
        c8.write(g2.key_atom(key), rel_1, g2.atom(target).unsqueeze(0))
    c8d = clay.Clay()
    c8d.M = c8.M.to(dev)
    h8, _ = record_walk(c8d, ch8[0]["nodes"][0], cb_dev, row_names,
                        rel_dev, dev)
    off_cap = eval_path(h8, ch8[0]["nodes"][0], g2.MAX_DEPTH, 6.5)
    off_free = eval_path(h8, ch8[0]["nodes"][0], g2.UNCAPPED, 6.5)
    live_cap = g2.walk(c8, ch8[0]["nodes"][0], g2.MAX_DEPTH, cb, row_names)
    check("offline capped refuses depth_cap at 8",
          off_cap["kind"] == "refused"
          and off_cap["reason"] == "depth_cap"
          and off_cap == {k: v for k, v in live_cap.items()
                          if k in off_cap},
          f"offline={off_cap} live={live_cap}")
    check("offline uncapped answers depth 8",
          off_free["kind"] == "answered"
          and off_free["answer"] == ch8[0]["leaf"], str(off_free))

    # z refusal offline: unwritten head refuses at 6.5, never answers
    hz = record_walk(_empty_clay_on(dev), words[5], cb_dev, row_names,
                     rel_dev, dev)[0]
    off_z = eval_path(hz, words[5], g2.UNCAPPED, 6.5)
    check("unwritten head: offline refuses on z, never wrong",
          off_z["kind"] == "refused" and off_z["reason"] in
          ("z", "record_exhausted"), str(off_z))

    # rule evaluator on a synthetic curve
    syn = [{"z": 4.0, "pooled_wrong": 1, "fa_rate": 0.0},
           {"z": 4.25, "pooled_wrong": 0, "fa_rate": 0.02},
           {"z": 4.5, "pooled_wrong": 0, "fa_rate": 0.005}]
    z1, _ = pick_z_star(syn)
    z2, _ = pick_z_star(syn[:2])
    check("rule: smallest z clearing both conditions", z1 == 4.5, str(z1))
    check("rule: no candidate -> None (FAIL loudly)", z2 is None, str(z2))

    # tally partition + printer survives FAIL-shaped input
    t = _empty()
    _tally(t, {"kind": "answered", "answer": "EN-#-0", "hops": 4},
           "EN-#-0")
    _tally(t, {"kind": "refused", "reason": "z", "hops": 2}, "EN-#-1")
    check("tally partitions instances",
          t["instance"] == 2 and t["exact"] + t["refused"] + t["wrong"] == 2,
          str(t))

    # device agreement (only meaningful when cuda is present)
    if dev.type == "cuda":
        hops_cpu, _ = record_walk(c, ch4[0]["nodes"][0], cb, row_names,
                                  rel_1, torch.device("cpu"))
        dz = max(abs(a["z"] - b["z"])
                 for a, b in zip(hops_cpu, hops))
        check("CPU vs GPU: identical path",
              [h["name"] for h in hops_cpu] == [h["name"] for h in hops])
        check("CPU vs GPU: max |dz| < 0.01", dz < 0.01, f"{dz:.2e}")
    else:
        print("  [SKIP] CPU vs GPU agreement (no cuda)")
    return ok


def _empty_clay_on(dev):
    c = clay.Clay()
    c.M = c.M.to(dev)
    return c


def main() -> int:
    result = run()
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    ledger.setdefault("goal_gates", {})["G-R8"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(os.path.join(RESULTS, "gr8_hopz.json"), "w",
              encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    _print(result)
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())
