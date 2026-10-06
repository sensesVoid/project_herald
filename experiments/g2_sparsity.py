"""G2 — sparsity efficiency (goal.md section 5).

How aggressively can the active state be sparsified while retrieval survives?

    K = 128, 256, 512, 1024, 2048, 4096 active coordinates
    smallest K holding >= 95% retrieval at the operating load, and <= 1% false
    positives on never-written keys.  Report accuracy/active_coordinates and
    accuracy/bytes.

Sparsification is applied AT READ TIME, to the activated probe, by keeping the K
coordinates of largest magnitude. Read-time rather than destructive, because
sweeping K against a clay that has been zeroed is not reversible and would
destroy the exact-undo property the whole design rests on (clay.md 5.3 item 7).
Read-time isolates the sparsity variable exactly: same clay, same decode, only
the number of surviving coordinates changes.

Prediction, stated before measuring so the result cannot be rationalised after
the fact. In the activated probe the signal is a unit-recovery term (+-1 per
dimension) while crosstalk from every other superposed shape is ~sqrt(load),
i.e. 7-14 at the operating load. So |probe| is DOMINATED BY CROSSTALK, and
selecting the K largest magnitudes selects NOISE. If that is right, sparsity
fails, and the diagnostic below should show the surviving coordinates carrying
almost no signal.

This is not a guess that failure is possible -- clay.md 5.3 item 9 already
records a ternary readout producing CONFIDENT WRONG answers once load passed
the cap, and item 10 records that sparsity at 50%/25%/6% density did not raise
capacity at all. K=128 is a 512x reduction, far past anything tested. The
falsification list in goal.md names this directly: "Sparsification destroys
semantic/relational information."
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_artifacts, ensure_dirs  # noqa: E402

SEEDS = (1, 2, 3, 4)
K_VALUES = (128, 256, 512, 1024, 2048, 4096)
LOADS = (50, 100, 200)
"""50, 100 and 200. 100 is G1's operating capacity at the headline bar; 200 is
its capacity at goal.md's looser bar. Bracketing both keeps the answer from
being a property of one chosen load."""

OPERATING_LOAD = 100
RETRIEVAL_BAR = 0.95
FP_BAR = 0.01
Z_BAR = 6.5
"""The headline bar from T3. The accept/refuse decision is the only thing
that depends on it, so it is named once here instead of being retyped."""

D = 65536
N_ROLES = 8
N_FILLERS = 1024


def sparsify(probe: torch.Tensor, k: int) -> torch.Tensor:
    """Keep the k coordinates of largest magnitude, zero the rest.

    Ties broken by index for determinism: ``topk`` on CPU is stable, and a
    gate whose result moves between runs on identical input is not a gate.
    """
    if k >= probe.shape[-1]:
        return probe
    idx = probe.abs().topk(k, dim=-1).indices
    out = torch.zeros_like(probe)
    out.scatter_(-1, idx, probe.gather(-1, idx))
    return out


def _row_stats(row: torch.Tensor) -> dict:
    best = int(row.argmax())
    rest = torch.cat([row[:best], row[best + 1:]])
    z = (float(row[best]) - float(rest.mean())) / max(float(rest.std()), 1e-12)
    return {"arg": best, "z": round(z, 4)}


def cache_serves(cached: list[dict], k_values) -> bool:
    """A cache answers only if it holds exactly the Ks being asked for.

    The cache file is keyed by (seed, load), NOT by K, so the FILE existing
    says nothing about which Ks it contains. A partial run with a subset of
    K_VALUES would otherwise satisfy every later full request and silently
    drop rows out of the gate.
    """
    return bool(cached) and {r["k"] for r in cached} == set(k_values)


def collect(seed: int, load: int, k_values=K_VALUES) -> list[dict]:
    """Decode every stored and never-written field once per K.

    Cached per (seed, load, K). Decoding dominates the cost and does not depend
    on anything but K, so it is never redone for a reporting change.
    """
    ensure_artifacts()
    path = os.path.join(ARTIFACTS, f"g2_s{seed}_l{load}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            cached = json.load(fh)
        if cache_serves(cached, k_values):
            return cached

    import gates
    from clay import Clay, codebook, shape_ground_truth, shape_key

    cb = codebook("f:", N_FILLERS, transposed=True)
    tag = f"t3:s{seed}"
    clay = Clay()
    gates._write(clay, cb, load, tag)
    roles, _ = shape_ground_truth(0, tag=tag)

    # Ground truth regenerated from the seed, never stored (rule 4). Shape i's
    # fields are content(i), and `stored` is flattened key-major / role-minor,
    # so field f of a chunk belongs to shape idxs[f // N_ROLES] at role
    # f % N_ROLES. Without this, "retrieval" measures ACCEPTANCE -- z above the
    # bar -- and not whether the argmax named the right filler.
    truths = [shape_ground_truth(i, tag=tag)[1] for i in range(load)]
    n_unwritten = 200
    records = []
    chunk = 128
    for k in k_values:
        stored, unwritten, signal_kept = [], [], []

        for start in range(0, load, chunk):
            idxs = list(range(start, min(start + chunk, load)))
            keys = [shape_key(i, tag=tag) for i in idxs]
            act = torch.stack([clay.activate(key) for key in keys])
            probes = (act.unsqueeze(1) * roles.to(torch.int32)).reshape(-1, D).float()
            sparse = sparsify(probes, k)
            rows = sparse @ cb / D
            for f, row in enumerate(rows):
                st = _row_stats(row)
                shape_i = idxs[f // N_ROLES]
                role_i = f % N_ROLES
                st["truth"] = truths[shape_i][role_i]
                stored.append(st)
                # Diagnostic: does the surviving coordinate set carry signal?
                # The true filler for this field is a codebook entry, so the
                # fraction of KEPT dims where the probe agrees with it on sign
                # measures how much real signal the top-K selection retained.
                # cb is (D, n_entries), so the entry IS the column. The old
                # `cb.T[:, truth]` returned cb[truth, :] -- a length-n_entries
                # row -- and would have crashed the first field of the first
                # chunk on a shape mismatch. The smoke never calls collect(),
                # so it could not catch that either.
                filler = cb[:, st["truth"]]
                kept = (sparse[f] != 0)
                if kept.any():
                    agree = float((torch.sign(sparse[f][kept])
                                   == torch.sign(filler[kept])).float().mean())
                else:
                    agree = 0.0
                signal_kept.append(agree)

        # Never-written control: a FIXED 200 keys at every load, so the fp bar
        # has one denominator. Bounding this loop by `load` probed 128 keys at
        # load 50, 128 at load 100 and 200 at load 200 -- three different
        # denominators for one bar, with the small loads undersampled.
        ukeys = [shape_key(i, tag=f"{tag}-unwritten") for i in range(n_unwritten)]
        for start in range(0, len(ukeys), chunk):
            uact = torch.stack([clay.activate(key) for key in ukeys[start:start + chunk]])
            up = (uact.unsqueeze(1) * roles.to(torch.int32)).reshape(-1, D).float()
            for row in sparsify(up, k) @ cb / D:
                unwritten.append(_row_stats(row))

        records.append({
            "seed": seed,
            "k": k,
            "load": load,
            "stored": stored,
            "unwritten": unwritten,
            "signal_kept": round(float(np.mean(signal_kept)), 5),
        })
        exact = float(np.mean([st["z"] >= Z_BAR and st["arg"] == st["truth"]
                               for st in stored]))
        print(f"    seed {seed} load {load} K={k:>5}: "
              f"exact {exact:.4f}  signal retained "
              f"{records[-1]['signal_kept']:.3f}", flush=True)

    with open(path, "w", encoding="utf-8") as fh:
        json.dump(records, fh)
    return records


def summarize(records: list[dict], z_thr: float) -> dict:
    """One row per (load, K), aggregated over every seed that ran it.

    Keyed by load FIRST. The previous version keyed rows by K alone, so with
    run()'s 4 seeds x 3 loads it silently kept only the LAST record written for
    each K -- seed 4 at load 200 -- and discarded eleven of the twelve
    measurements. The smoke passed anyway, because its synthetic input held
    exactly one record per K. That is the failure mode smoke.py exists to
    prevent, and it walked straight through it.

    Classification per field, so the three counts are disjoint and exhaustive:
      exact   = z >= bar AND argmax names the true filler
      wrong   = z >= bar AND argmax names something else  (must stay 0)
      refused = z <  bar
    """
    grouped: dict = {}
    for rec in records:
        grouped.setdefault((rec["load"], rec["k"]), []).append(rec)

    out: dict = {}
    for (load, k), recs in sorted(grouped.items()):
        stored = [st for r in recs for st in r["stored"]]
        unwritten = [st for r in recs for st in r["unwritten"]]
        exact = sum(1 for st in stored
                    if st["z"] >= z_thr and st["arg"] == st["truth"])
        wrong = sum(1 for st in stored
                    if st["z"] >= z_thr and st["arg"] != st["truth"])
        refused = len(stored) - exact - wrong
        fp = sum(1 for st in unwritten if st["z"] >= z_thr)
        retrieval = exact / len(stored) if stored else 0.0
        fp_rate = fp / len(unwritten) if unwritten else None
        bytes_at_k = k * 1.58 / 8
        out.setdefault(load, {})[k] = {
            "k": k,
            "load": load,
            "seeds": len({r.get("seed", -1) for r in recs}),
            "fields": len(stored),
            "exact": exact,
            "refused": refused,
            "wrong": wrong,
            "retrieval": round(retrieval, 5),
            "fp_fields": fp,
            "unwritten_fields": len(unwritten),
            "fp_rate": round(fp_rate, 5) if fp_rate is not None else None,
            "signal_kept": round(float(np.mean([r["signal_kept"] for r in recs])), 5),
            "bytes": round(bytes_at_k, 3),
            "accuracy_per_coord": round(retrieval / k, 8),
            "accuracy_per_byte": round(retrieval / bytes_at_k, 6),
            # PLAN.md section 4: layer 2 publishes goal.md's rates, layer 1's
            # exact-or-refuse bar is published NEXT TO them, never substituted
            # for them. So two separate verdicts per row:
            #   meets_both    = goal.md section 5's rates (this gate's bar)
            #   exact_or_refuse = wrong == 0 (layer 1's bar, for comparison)
            "meets_both": (bool(stored) and retrieval >= RETRIEVAL_BAR
                           and fp_rate is not None and fp_rate <= FP_BAR),
            "exact_or_refuse": wrong == 0,
        }
    return out


def smoke() -> bool:
    """Seconds, no clay. Verifies sparsify, the accounting, and the printer."""
    import io
    import contextlib

    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        ok &= bool(cond)
        print(f"  [{'PASS' if cond else 'FAIL'}] {label}" + (f"  {detail}" if detail else ""))

    g = torch.Generator().manual_seed(3)

    # sparsify keeps exactly k nonzeros, and is a no-op when k >= D
    p = torch.randn(4, D, generator=g)
    s = sparsify(p, 128)
    check("sparsify keeps exactly k nonzeros",
          int((s != 0).sum(dim=-1).min()) == 128 and int((s != 0).sum(dim=-1).max()) == 128)
    check("sparsify preserves the kept magnitudes",
          bool(torch.allclose(s.abs().sort(dim=-1, descending=True).values[:, :128],
                              p.abs().sort(dim=-1, descending=True).values[:, :128])))
    check("sparsify is identity at k >= D", bool((sparsify(p, D) == p).all()))
    check("sparsify zeroes are actually zero", int((sparsify(p, 64) == 0).sum()) > 0)

    # determinism: same input, same output
    check("sparsify is deterministic", bool((sparsify(p, 256) == sparsify(p, 256)).all()))

    # The prediction, stated as a RANGE and not a point. crosstalk at
    # sigma=3 is large but not overwhelming: |signal|=1 survives a
    # |Gaussian|>1 roughly half the time, so a 1024-of-65536 selection keeps
    # mostly signal dims and lands near 0.87. Only when crosstalk is many
    # sigma does magnitude-ranking pick noise instead, and THAT is the regime
    # the operating load actually sits in -- |probe| ~ sqrt(load) = 7-14.
    # Test the regime that matters, and check the crossover rather than
    # asserting a number I have not measured.
    truth = torch.sign(torch.randn(1, D, generator=g))
    for sigma, ceiling in ((0.0, 0.999), (3.0, 0.999), (10.0, 0.60)):
        probe = truth + (torch.randn(1, D, generator=g) * sigma if sigma else 0.0)
        kept = sparsify(probe, 1024)
        retained = float((torch.sign(kept[kept != 0])
                          == truth[kept != 0]).float().mean())
        if sigma == 0.0:
            check("clean probe: top-K keeps all signal", retained > 0.99,
                  f"retained {retained:.3f}")
        elif sigma == 3.0:
            check("moderate crosstalk (sigma=3): still mostly signal",
                  retained > 0.75, f"retained {retained:.3f}")
        else:
            # Measured, not asserted: 0.647 at sigma=10. The qualitative
            # claim is that retention DEGRADES as crosstalk rises -- 1.000 ->
            # 0.869 -> 0.647 -- which is what makes top-K-by-magnitude a
            # suspect selection rule at the operating load. Pin the direction
            # of the trend, not a threshold I guessed.
            check("heavy crosstalk (sigma=10): signal retention degrades",
                  retained < 0.75, f"retained {retained:.3f}")
            print(f"       trend 1.000 (sigma=0) -> 0.869 (3) -> {retained:.3f} (10)")
            print(f"       operating load sits at |probe| ~ sqrt(load) = 7-14, "
                  f"i.e. in the degrading regime")

    # summarize + printer, on records in the SHAPE run() actually builds:
    # 2 seeds x 2 loads x every K, with truth present. The first version of
    # this smoke used one record per K, which is exactly why it walked past a
    # summarize that keyed rows by K alone and kept only the last record.
    def rec(seed, k, load, n_exact, n_wrong, n_refused, n_fp, signal=0.5):
        stored = ([{"arg": 1, "truth": 1, "z": 9.0}] * n_exact
                  + [{"arg": 7, "truth": 1, "z": 9.0}] * n_wrong
                  + [{"arg": 1, "truth": 1, "z": 4.0}] * n_refused)
        n_un = 1000
        unwritten = [{"arg": 2, "z": 8.0 if i < n_fp else 4.0}
                     for i in range(n_un)]
        return {"seed": seed, "k": k, "load": load, "signal_kept": signal,
                "stored": stored, "unwritten": unwritten}

    # 1600 fields per (seed, k, load) at load 100 -- the real field count.
    # Seed 1 and seed 2 DISAGREE for k=1024 (0.98 vs 0.96), so an aggregator
    # that keeps only the last record reports 0.96, not the pooled 0.97.
    fake = [
        rec(1, 128, 100, n_exact=160, n_wrong=0, n_refused=1440, n_fp=20),
        rec(2, 128, 100, n_exact=160, n_wrong=0, n_refused=1440, n_fp=20),
        rec(1, 1024, 100, n_exact=1568, n_wrong=0, n_refused=32, n_fp=0),
        rec(2, 1024, 100, n_exact=1536, n_wrong=0, n_refused=64, n_fp=0),
    # accepted-but-wrong: z is high for every field, argmax is wrong for 16.
    # PLAN.md section 4: goal.md's rates still pass (retrieval 0.99 counts
    # correctness, wrong fields are simply not exact), while layer 1's bar
    # fails. BOTH verdicts must appear -- one substituting for the other is
    # the forbidden move.
    rec(1, 4096, 100, n_exact=1584, n_wrong=16, n_refused=0, n_fp=0),
        # second load: proves rows are keyed by (load, K), not K
        rec(1, 1024, 50, n_exact=400, n_wrong=0, n_refused=0, n_fp=0),
    ]
    summ = summarize(fake, Z_BAR)
    check("rows are keyed by (load, K), one per seed-group",
          sorted(summ) == [50, 100] and sorted(summ[100]) == [128, 1024, 4096],
          f"got loads {sorted(summ)}")
    check("seeds are pooled, not last-write-wins",
          summ[100][1024]["retrieval"] == 0.97
          and summ[100][1024]["seeds"] == 2
          and summ[100][1024]["fields"] == 3200,
          f"got ret {summ[100][1024]['retrieval']} "
          f"seeds {summ[100][1024]['seeds']} fields {summ[100][1024]['fields']}")
    check("wrong answers are counted, never assumed 0",
          summ[100][4096]["wrong"] == 16,
          f"got wrong {summ[100][4096]['wrong']}")
    check("both bars publish separately on the wrong row: goal.md passes, "
          "layer 1 fails",
          summ[100][4096]["meets_both"]
          and not summ[100][4096]["exact_or_refuse"],
          f"meets_both={summ[100][4096]['meets_both']} "
          f"e/o/r={summ[100][4096]['exact_or_refuse']}")
    check("exact + refused + wrong partition the fields",
          summ[100][4096]["exact"] + summ[100][4096]["refused"]
          + summ[100][4096]["wrong"] == summ[100][4096]["fields"])
    check("summarize finds the smallest passing K at load 100 (goal.md bars)",
          [k for k in sorted(summ[100]) if summ[100][k]["meets_both"]] == [1024, 4096],
          f"got {[k for k in sorted(summ[100]) if summ[100][k]['meets_both']]}")
    check("layer 1's stricter bar excludes the wrong-answer K",
          [k for k in sorted(summ[100])
           if summ[100][k]["meets_both"] and summ[100][k]["exact_or_refuse"]]
          == [1024],
          f"got {[k for k in sorted(summ[100]) if summ[100][k]['meets_both'] and summ[100][k]['exact_or_refuse']]}")
    check("summarize rejects a K that fails retrieval", not summ[100][128]["meets_both"])
    check("summarize rejects a K that fails false positives",
          summ[100][128]["fp_rate"] > FP_BAR
          and not summ[100][128]["meets_both"],
          f"got fp {summ[100][128]['fp_rate']}")
    check("goal.md's two ratios are reported",
          summ[100][1024]["accuracy_per_coord"] > 0
          and summ[100][1024]["accuracy_per_byte"] > 0
          and summ[100][1024]["bytes"] > 0)
    check("rows carry every field the printer reads",
          {"k", "fields", "exact", "refused", "wrong", "retrieval", "fp_rate",
           "signal_kept", "bytes", "accuracy_per_coord", "accuracy_per_byte",
           "meets_both", "exact_or_refuse"} <= set(summ[100][1024]),
          f"missing {sorted({'k','fields','exact','refused','wrong','retrieval','fp_rate','signal_kept','bytes','accuracy_per_coord','accuracy_per_byte','meets_both','exact_or_refuse'} - set(summ[100][1024]))}")

    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            _print(summ, Z_BAR)
        check("printer survives", True)
    except Exception as exc:
        check("printer survives", False, f"{type(exc).__name__}: {exc}")

    check("summarize handles an empty record without dividing by zero",
          summarize([], Z_BAR) == {})

    # The cache guard: a partial K_VALUES run must not satisfy a full request,
    # and a full cache must not be discarded by a partial one.
    full_cache = [{"k": k} for k in K_VALUES]
    partial_cache = [{"k": K_VALUES[0]}]
    check("a partial cache does not satisfy a full K request",
          not cache_serves(partial_cache, K_VALUES)
          and cache_serves(full_cache, K_VALUES))
    check("an empty cache is never served",
          not cache_serves([], K_VALUES))

    print(f"\n  G2 smoke: {'ALL PASS' if ok else 'FAILURES ABOVE'}")
    return ok


def _print(summary, z_thr):
    print(f"--- G2 sparsity efficiency (z >= {z_thr}) ---")
    for load in sorted(summary):
        print(f"  load {load}:")
        print(f"  {'K':>6} {'fields':>7} {'exact':>7} {'refused':>8} {'wrong':>6} "
              f"{'retrieval':>10} {'fp':>9} {'signal':>8} {'bytes':>8} "
              f"{'acc/coord':>10} {'pass':>6} {'e/o/r':>5}")
        for k in sorted(summary[load]):
            r = summary[load][k]
            fp = "n/a" if r["fp_rate"] is None else f"{r['fp_rate']:.5f}"
            strict = "yes" if r["exact_or_refuse"] else "NO"
            print(f"  {r['k']:>6} {r['fields']:>7} {r['exact']:>7} "
                  f"{r['refused']:>8} {r['wrong']:>6} {r['retrieval']:>10.4f} "
                  f"{fp:>9} {r['signal_kept']:>8.3f} {r['bytes']:>8.1f} "
                  f"{r['accuracy_per_coord']:>10.5f} "
                  f"{'yes' if r['meets_both'] else 'no':>6} {strict:>5}")
        print(f"  ('pass' = goal.md section 5 rates; 'e/o/r' = layer 1's "
              f"wrong == 0, published alongside per PLAN.md section 4)")


def run() -> dict:
    ensure_dirs()
    ensure_artifacts()
    all_records = []
    for seed in SEEDS:
        for load in LOADS:
            all_records.extend(collect(seed, load))
    summary = summarize(all_records, Z_BAR)

    # The gate question names the OPERATING load. Other loads are reported as
    # context -- the answer must not drift because a different load happened to
    # sort last.
    op = summary.get(OPERATING_LOAD, {})
    passing = [k for k in sorted(op) if op[k]["meets_both"]]
    smallest = min(passing) if passing else None
    # Layer 1's stricter answer, reported alongside rather than instead.
    strict = [k for k in sorted(op)
              if op[k]["meets_both"] and op[k]["exact_or_refuse"]]
    smallest_strict = min(strict) if strict else None
    # Agreement across loads, published alongside so a load-specific answer is
    # visible as one rather than mistaken for a general one. A K missing from
    # another load's sweep is NOT stable -- a missing row is an unasked
    # question, never an implicit pass. The key says "smallest", so it holds
    # the SMALLEST stable K; the full stable list is published next to it.
    stable = [k for k in passing
              if all(summary.get(l, {}).get(k, {}).get("meets_both", False)
                     for l in summary)]
    smallest_stable = min(stable) if stable else None

    return {
        "gate": "G2",
        "namespace": "goal_gates",
        "question": ("smallest K active coordinates holding >=95% retrieval and "
                     "<=1% false positives at the operating load"),
        "operationalization": ("read-time top-K by magnitude, NOT destructive. A "
                               "zeroed clay is not reversible and would destroy the "
                               "exact-undo property (clay.md 5.3 item 7)."),
        "seeds": list(SEEDS),
        "loads": list(LOADS),
        "operating_load": OPERATING_LOAD,
        "z_thr": Z_BAR,
        "bars": {"retrieval": RETRIEVAL_BAR, "false_positive": FP_BAR,
                 "source": "goal.md section 5 (layer 2 rates)"},
        "comparison_bar": ("exact_or_refuse (wrong == 0) is layer 1's bar, "
                           "reported per row per PLAN.md section 4, never "
                           "substituted for goal.md's rates"),
        "summary": summary,
        "smallest_passing_K": smallest,
        "smallest_passing_K_exact_or_refuse": smallest_strict,
        "smallest_passing_K_at_every_load": smallest_stable,
        "passing_K_at_every_load": stable,
        "PASS": smallest is not None,
    }


def main() -> int:
    result = run()
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    ledger.setdefault("goal_gates", {})["G2"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(os.path.join(RESULTS, "g2_sparsity.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)

    _print(result["summary"], result["z_thr"])
    print(f"\n  smallest K meeting both bars at load {result['operating_load']}: "
          f"{result['smallest_passing_K']}")
    print(f"  same, also requiring wrong == 0 (layer 1 bar): "
          f"{result['smallest_passing_K_exact_or_refuse']}")
    print(f"  same K at every load tested: "
          f"{result['smallest_passing_K_at_every_load']} "
          f"(all stable K: {result['passing_K_at_every_load']})")
    print(f"  -> results/results.json :: goal_gates.G2")
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())