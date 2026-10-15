"""X10 - THE SIGNED STORE: does X8's recall saving come back once negatives
can be stored?

Bars are FROZEN in specs/derivation.md section 43 (2026-10-15, before this
file existed). X8 closed with its own named limitation: the recall saving was
limited by the pre-X4 non-negative store guard (`emitted < 0` skipped, 9-15
per seed), so seeds 1/3 saved only 6-18 reads where seed 2 saved 348. This
gate removes that guard.

WHAT IS IMPORTED (43.1, not reinvented):
  X3: builders, ladder ALL_DEPTHS/CELL_DEPTHS, two store arms, z* verdict,
      sig_of/width_of/m_res, the driver we copy from.
  X7: the signed store verbatim - store_result (width/integral gate, refuses
      BEFORE any clay write), _write_res/erase_res (sign pair), read_res_value
      (sign REQUIRED: missing_sign/wrong_sign, never a magnitude),
      build_world_x7 (sign:neg in MClay's codebook).

WHAT IS NEW - the only three changes 43.1 declares:
  1. the store-population guard drops its `negative` skip: a prior result is
     stored iff store_result says `stored`, so not_exact / non_integral /
     width are the ONLY skip causes and `negative` is 0 by construction;
  2. the recall read goes through solve_signed - a verbatim copy of
     X3.DepthDriver.solve whose recall-hit branch alone calls
     X7.read_res_value(..., signed=hit["signed"]) and whose cause set gains
     missing_sign/wrong_sign. The smoke SOURCE-DIFFS solve_signed against
     X3's solve and asserts the difference is that call site only;
  3. the replication anchor is X8's stored rows (results/x8_beyond64.json),
     because X8 is the gate whose numbers this changes.

Run:
  .venv/Scripts/python.exe experiments/x10_signed_store.py --smoke
  .venv/Scripts/python.exe experiments/x10_signed_store.py
"""

from __future__ import annotations

import difflib
import inspect
import json
import os
import sys
import time
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

import x2_math as X2  # noqa: E402
import x3_depth as X3  # noqa: E402  (builders, driver, ladder -- imported)
import x7_opdepth as X7  # noqa: E402  (the signed store -- imported verbatim)

A = X2.A
roles = X2.roles
Cues = X3.Cues
DepthDriver = X3.DepthDriver
build = X3.build
sig_of = X3.sig_of
width_of = X3.width_of
m_res = X3.m_res
read_lit = X3.read_lit
read_var = X3.read_var
VAR_VALUE = X3.VAR_VALUE

store_result = X7.store_result
erase_res = X7.erase_res
read_res_value = X7.read_res_value
build_world_x7 = X7.build_world_x7
SIGN_NEG = X7.SIGN_NEG
MC_SIGN = X7.MC_SIGN

SPEC = "derivation.md section 43 (bars X10-1..X10-8)"
SEEDS = (1, 2, 3)
Z_VERDICT = X3.Z_VERDICT
Z_DIAG = X3.Z_DIAG

# -- frozen population (43.2) -------------------------------------------------
ALL_DEPTHS = (1, 2, 4, 8, 16, 32, 64, 128, 256)
CELL_DEPTHS = (64, 128, 256)
SHAPES = X3.SHAPES
VARS = X3.VARS
DECLARED_CAUSES = {"decode", "wrong_leaf", "missing_sign", "wrong_sign"}

X8_RESULTS = os.path.join(ROOT, "results", "x8_beyond64.json")
# smoke exercises an anchored cell AND the 256 cell, so the X10-3 negative
# probe and the X10-6 claim path both run before any verdict data exists
SMOKE_CELLS = (64, 256)


class SignedDriver(DepthDriver):
    """43.1: `solve_signed` is a verbatim copy of X3.DepthDriver.solve with
    exactly one call-site difference - the recall-hit branch reads through
    X7's sign-requiring `read_res_value` and passes its declared cause
    through. The smoke source-diffs both bodies and asserts the difference
    is that call site only (disclosed)."""

    def solve_signed(self, node, vs_true: dict, recall=None) -> dict:
        """Returns {status, cause, emitted, nodes, reads, min_z, recalled}."""
        reads = 0
        recalls = 0
        min_z = float("inf")

        def ev_node(nd):
            """Recursive evaluation with maximal-subtree recall."""
            nonlocal reads, recalls, min_z
            if recall is not None and nd[0] == "op":
                sig = sig_of(nd)
                hit = recall.get(sig)
                if hit is not None:
                    got, cause, cues, mz = X7.read_res_value(
                        self.cu, self.w, m_res(sig), hit["width"],
                        hit["signed"], self.z)
                    reads += cues
                    min_z = min(min_z, mz)
                    if got is None:
                        return None, cause
                    recalls += 1
                    return Fraction(got), None
            if nd[0] == "lit":
                got, mz, cues = read_lit(self.cu, self.w, int(nd[1]))
                reads += cues
                min_z = min(min_z, mz)
                if got is None:
                    return None, "decode"
                if got != int(nd[1]):
                    return None, "wrong_leaf"
                return Fraction(got), None
            if nd[0] == "var":
                got, mz, cues = read_var(self.cu, self.w, nd[1])
                reads += cues
                min_z = min(min_z, mz)
                if got is None:
                    return None, "decode"
                if got != VAR_VALUE[nd[1]]:
                    return None, "wrong_leaf"
                return Fraction(got), None
            a, ca = ev_node(nd[2])
            b, cb = ev_node(nd[3])
            if ca or cb:
                return None, ca or cb
            r = self._op_read(nd)
            reads += r["cues"]
            min_z = min(min_z, r["min_z"])
            if r["got"] is None or r["got"][0] != f"op:{nd[1]}":
                return None, "decode"
            if nd[1] == "add":
                return a + b, None
            return a - b, None

        value, cause = ev_node(node)
        if cause:
            return {"status": "refused", "cause": cause, "emitted": None,
                    "reads": reads, "recalls": recalls,
                    "min_z": min_z if min_z != float("inf") else None}
        truth = X2.ev(node, vs_true)
        status = "exact" if value == truth else "wrong"
        return {"status": status, "cause": "" if status == "exact" else
                "grade", "emitted": value, "reads": reads,
                "recalls": recalls,
                "min_z": min_z if min_z != float("inf") else None}


def load_x8_rows():
    """X8's stored ledger rows keyed (seed, depth, shape) - the X10-4/X10-6
    replication anchor (43.1 change 3)."""
    r = json.load(open(X8_RESULTS, encoding="utf-8"))
    out = {}
    for s in r["per_seed"]:
        for row in s["rows"]:
            out[(s["seed"], row["depth"], row["shape"])] = row
    return out


def _cell_rec(r, ms):
    """Same record shape as X8's _cell_rec so X10-4 compares like for like."""
    return {"status": r["status"], "cause": r["cause"],
            "reads": r["reads"], "recalls": r["recalls"],
            "min_z": round(r["min_z"], 3) if r["min_z"] is not None else None,
            "ms": round(ms, 1),
            "emitted": (str(r["emitted"]) if r["status"] == "exact"
                        else None)}


def _probe_sign(w, cu, neg) -> dict:
    """X10-3's mutation probe on one stored negative: erase ONLY its sign
    pair, the sign-requiring read must refuse `missing_sign` and never return
    the magnitude; restore the pair, the read is exact again."""
    mc = w["mc"]
    vec = torch.stack([w["rowsM"][w["idxM"][SIGN_NEG]]])
    key, value, width = neg["key"], neg["value"], neg["width"]
    mc.erase(A(key), roles(MC_SIGN), vec)
    g1, c1, _q1, _z1 = read_res_value(cu, w, key, width, True, Z_VERDICT)
    missing = g1 is None and c1 == "missing_sign"
    magnitude_never = g1 is None
    mc.write(A(key), roles(MC_SIGN), vec)
    g2, c2, _q2, _z2 = read_res_value(cu, w, key, width, True, Z_VERDICT)
    restored = g2 == value and c2 == ""
    return {"missing_sign_refused": missing,
            "magnitude_never_returned": magnitude_never,
            "restored_exact": restored, "probe_value": value}


# ==================================================================== per seed ==
def run_seed(seed: int, x8rows: dict, cell_depths=CELL_DEPTHS) -> dict:
    t0 = time.perf_counter()
    w = build_world_x7(seed)
    vs_true = {v: Fraction(VAR_VALUE[v]) for v in VARS}
    cu = Cues()
    drv = SignedDriver(cu, w, Z_VERDICT)
    post_baseline = w["mc"].digest()

    rows = []
    wrong = 0
    store_skips = {"not_exact": 0, "non_integral": 0, "width": 0,
                   "negative": 0}
    negative_stored = 0
    neg_probe = None
    probe_done = False
    sign_probes = []

    for depth in cell_depths:
        for shape in SHAPES:
            e = build(seed, depth, shape)

            # ---- arm 1: EMPTY-STORE (X10-4 replicates X8's stored rows)
            t = time.perf_counter()
            a = drv.solve_signed(e, vs_true, recall=None)
            ms_empty = (time.perf_counter() - t) * 1000
            wrong += 1 if a["status"] == "wrong" else 0

            # ---- arm 2: RECALL from ALL_DEPTHS strictly below depth.
            # 43.1 change 1: the `negative` skip is GONE - a prior result is
            # stored iff store_result says `stored`.
            recall = {}
            for d in ALL_DEPTHS:
                if d >= depth:
                    break
                src = build(seed, d, shape)
                r0 = drv.solve_signed(src, vs_true, recall=None)
                if r0["status"] != "exact":
                    store_skips["not_exact"] += 1
                    continue
                sig = sig_of(src)
                verdict = store_result(w, m_res(sig), r0["emitted"])
                if verdict != "stored":
                    store_skips[verdict] += 1
                    continue
                v = int(r0["emitted"])
                if v < 0:
                    negative_stored += 1
                    if neg_probe is None:
                        neg_probe = {"sig": sig, "key": m_res(sig),
                                     "value": v, "width": width_of(v)}
                recall[sig] = {"value": v, "width": width_of(v),
                               "signed": v < 0}

            # ---- X10-3: one mutation probe per seed, on a stored negative
            if not probe_done and neg_probe is not None \
                    and neg_probe["sig"] in recall:
                sign_probes.append(_probe_sign(w, cu, neg_probe))
                probe_done = True

            t = time.perf_counter()
            b = drv.solve_signed(e, vs_true, recall=recall)
            ms_recall = (time.perf_counter() - t) * 1000
            wrong += 1 if b["status"] == "wrong" else 0

            for sig, info in recall.items():
                erase_res(w, m_res(sig), info["value"])

            rows.append({
                "depth": depth, "shape": shape,
                "nodes": len(X3.nodes_of(e)),
                "chain_length": X3.chain_length(e),
                "empty": _cell_rec(a, ms_empty),
                "recall": {**_cell_rec(b, ms_recall),
                           "store_rows": len(recall),
                           "signed_rows": sum(
                               1 for i in recall.values()
                               if i["signed"])},
                "digest_restored":
                    w["mc"].digest() == post_baseline,   # X10-8
            })

    # ---- X10-4: the EMPTY arm must match X8's stored rows on the bared
    # fields (min_z published side-by-side with its delta, NOT barred)
    replication = {}
    for row in rows:
        key = f"{row['depth']}-{row['shape']}"
        ref = x8rows.get((seed, row["depth"], row["shape"]))
        if ref is None:
            replication[key] = {"matched": False, "reason": "no X8 row"}
            continue
        mine, theirs = row["empty"], ref["empty"]
        ok = all(mine[k] == theirs[k]
                 for k in ("status", "cause", "reads", "recalls",
                           "emitted"))
        dz = (round(mine["min_z"] - theirs["min_z"], 3)
              if mine["min_z"] is not None and theirs["min_z"] is not None
              else None)
        replication[key] = {"matched": ok, "min_z_x10": mine["min_z"],
                            "min_z_x8": theirs["min_z"], "min_z_delta": dz}

    # ---- X10-6: per-cell delta vs X8's recall reads, claim at (256, LEFT)
    delta = {}
    for row in rows:
        ref = x8rows.get((seed, row["depth"], row["shape"]))
        if ref is not None:
            delta[f"{row['depth']}-{row['shape']}"] = \
                ref["recall"]["reads"] - row["recall"]["reads"]
    claim = {"seed": seed}
    ref256 = x8rows.get((seed, 256, "LEFT"))
    mine256 = next((r for r in rows
                    if r["depth"] == 256 and r["shape"] == "LEFT"), None)
    if ref256 is None or mine256 is None:
        claim.update({"x8_recall_reads": None, "x10_recall_reads": None,
                      "improved": False, "reason": "cell absent"})
    else:
        x8_reads = ref256["recall"]["reads"]
        x10_reads = mine256["recall"]["reads"]
        claim.update({"x8_recall_reads": x8_reads,
                      "x10_recall_reads": x10_reads,
                      "improved": x10_reads < x8_reads})

    all_z = [r[a]["min_z"] for r in rows for a in ("empty", "recall")
             if r[a]["min_z"] is not None]
    onset = None
    for d in cell_depths:
        cell = [r for r in rows if r["depth"] == d]
        if cell and any(c[a]["status"] != "exact" for c in cell
                        for a in ("empty", "recall")):
            onset = d
            break
    return {
        "seed": seed, "rows": rows, "wrong": wrong,
        "store_skips": store_skips, "negative_stored": negative_stored,
        "sign_probes": sign_probes, "replication": replication,
        "claim": claim, "delta_recall_reads_vs_x8": delta,
        "cell_depths": list(cell_depths),
        "refusal_onset_depth": onset,
        "min_z_overall": round(min(all_z), 3) if all_z else None,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ==================================================================== bars =====
def compute_bars(s: dict) -> tuple:
    """Per-seed bars X10-1..X10-5 and X10-7..X10-8. X10-6 is the claim bar
    and is cross-seed by its frozen wording ('for >= 1 seed'), so run()
    assembles it at the gate level from s['claim']."""
    rows = s["rows"]
    x101 = s["wrong"] == 0
    x102 = all(
        (r[a]["status"] == "exact")
        or (r[a]["status"] == "refused"
            and r[a]["cause"] in DECLARED_CAUSES
            and r[a]["emitted"] is None)
        for r in rows for a in ("empty", "recall"))
    x103 = (s["negative_stored"] >= 1
            and len(s["sign_probes"]) >= 1
            and all(p["missing_sign_refused"]
                    and p["magnitude_never_returned"]
                    and p["restored_exact"] for p in s["sign_probes"]))
    x104 = (len(s["replication"]) == len(s["cell_depths"]) * len(SHAPES)
            and all(v["matched"] for v in s["replication"].values()))
    x105 = (all(r["recall"]["reads"] <= r["empty"]["reads"] for r in rows)
            and all(r["recall"]["status"] != "wrong" for r in rows))
    x107 = (all(r[a]["reads"] > 0 for r in rows for a in ("empty", "recall"))
            and s["store_skips"]["negative"] == 0
            and s["min_z_overall"] is not None)
    x108 = all(r["digest_restored"] for r in rows)
    ms_per_read = {f"{r['depth']}-{r['shape']}":
                   round(r["empty"]["ms"] / max(1, r["empty"]["reads"]), 3)
                   for r in rows}
    z_curve = {f"{r['depth']}-{r['shape']}":
               {"empty": r["empty"]["min_z"],
                "recall": r["recall"]["min_z"]} for r in rows}
    return {
        "X10-1_wrong0": x101,
        "X10-2_no_partial": x102,
        "X10-3_sign_live": x103,
        "X10-4_replication": x104,
        "X10-5_recall_discipline": x105,
        "X10-7_accounting": x107,
        "X10-8_post_cell_digest": x108,
    }, {"ms_per_read": ms_per_read, "z_curve": z_curve}


def overall_bars(per_seed: list) -> dict:
    """The gate-level 8 bars: every seed must hold X10-1..5 and X10-7..8;
    X10-6 is >= 1 seed with strict improvement at (256, LEFT)."""
    def all_seeds(key):
        return all(s["bars"][key] for s in per_seed)
    return {
        "X10-1_wrong0": all_seeds("X10-1_wrong0"),
        "X10-2_no_partial": all_seeds("X10-2_no_partial"),
        "X10-3_sign_live": all_seeds("X10-3_sign_live"),
        "X10-4_replication": all_seeds("X10-4_replication"),
        "X10-5_recall_discipline": all_seeds("X10-5_recall_discipline"),
        "X10-6_claim_bar": any(s["claim"]["improved"] for s in per_seed),
        "X10-7_accounting": all_seeds("X10-7_accounting"),
        "X10-8_post_cell_digest": all_seeds("X10-8_post_cell_digest"),
    }


# ============================================================== verdict run ===
def run() -> int:
    t_start = time.perf_counter()
    x8rows = load_x8_rows()
    per_seed = []
    for s in SEEDS:
        r = run_seed(s, x8rows)
        r["bars"], r["curves"] = compute_bars(r)
        per_seed.append(r)
    for s in per_seed:
        fails = [k for k, v in s["bars"].items() if not v]
        rep_ok = sum(1 for v in s["replication"].values()
                     if v["matched"])
        print(f"  seed {s['seed']}: wrong {s['wrong']} | negative_stored "
              f"{s['negative_stored']} | skips {s['store_skips']} | onset "
              f"{s['refusal_onset_depth']} | min z {s['min_z_overall']} | "
              f"replication {rep_ok}/{len(s['replication'])} | claim "
              f"{s['claim']} | bars failing {fails or 0} | "
              f"{s['elapsed_s']}s", flush=True)
        for r in s["rows"]:
            print(f"      d={r['depth']:>3} {r['shape']:4s} chain "
                  f"{r['chain_length']:>3} | empty {r['empty']['status']:7s} "
                  f"reads {r['empty']['reads']:>4} z {r['empty']['min_z']} "
                  f"| recall {r['recall']['status']:7s} reads "
                  f"{r['recall']['reads']:>4} recalls "
                  f"{r['recall']['recalls']:>3} rows "
                  f"{r['recall']['store_rows']:>2} z "
                  f"{r['recall']['min_z']} | digest "
                  f"{'ok' if r['digest_restored'] else 'BAD'}")
    bars = overall_bars(per_seed)
    overall = all(bars.values())
    result = {
        "gate": "X10", "namespace": "goal_gates",
        "question": "does the spine-recall saving X8's pre-X4 non-negative "
                    "store guard blocked come back once negatives are stored "
                    "through the signed path?",
        "spec": SPEC, "date": "2026-10-15",
        "population": {"all_depths": list(ALL_DEPTHS),
                       "cell_depths": list(CELL_DEPTHS),
                       "shapes": list(SHAPES), "seeds": list(SEEDS),
                       "note": "identical cells to X8 so every row is "
                               "directly comparable (43.2)"},
        "protocol": {"seeds": list(SEEDS), "z_verdict": Z_VERDICT,
                     "z_diag": list(Z_DIAG),
                     "truth": "independent int/Fraction recompute (X2.ev)",
                     "replication_source": "results/x8_beyond64.json",
                     "driver_diff": "solve_signed vs X3.DepthDriver.solve, "
                                    "source-diffed in smoke (43.1)"},
        "not_measured": [
            "min_z equality with X8 - deltas published, never barred "
            "(build_world_x7 adds one codebook row by design, 43.5)",
            "mul/fdiv with the signed depth-store (X7 crossed operators to "
            "64 in its own driver; X10 is add/sub on X8's ladder)",
            "non-integral prior results still skip (a Fraction is not a "
            "digit row, X2/X4 standing)",
            "cross-clay at depth and unbounded store pacing (carried from "
            "X8)",
            "eviction, churn or scheduling - the store is rebuilt per cell",
            "whether signed storage helps BAL cells as much as LEFT "
            "(published per cell, barred only where 43.3 says)"],
        "per_seed": per_seed,
        "bars": bars,
        "x10_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x10_signed_store.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X10"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    print(f"\nX10 {'PASS' if overall else 'FAIL'} - bars failing "
          f"{[k for k, v in bars.items() if not v] or 0} | negative_stored "
          f"{[s['negative_stored'] for s in per_seed]} | claims "
          f"{[s['claim']['improved'] for s in per_seed]} | elapsed "
          f"{result['elapsed_s']}s")
    print(f"wrote {out} and ledger goal_gates.X10")
    return 0 if overall else 1


# ==================================================================== smoke ===
def _source_diff_check(check) -> None:
    """43.1's disclosed mechanism: solve_signed must differ from X3's solve
    in the recall-hit call site ONLY (def-line aside)."""
    src3 = inspect.getsource(X3.DepthDriver.solve).splitlines()
    src10 = inspect.getsource(SignedDriver.solve_signed).splitlines()
    check("def lines: solve vs solve_signed, same signature",
          src3[0] == "    def solve(self, node, vs_true: dict, recall=None)"
          " -> dict:"
          and src10[0] == "    def solve_signed(self, node, vs_true: dict,"
          " recall=None) -> dict:")
    a, b = src3[1:], src10[1:]
    sm = difflib.SequenceMatcher(None, a, b)
    hunks = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            hunks.append((a[i1:i2], b[j1:j2]))
    changed = [l.strip() for old, new in hunks for l in old + new]
    scope = ("read_res", 'hit["', "m_res(sig)", '"decode"',
             "return None, cause", "got, mz, cues", "got, cause, cues, mz")
    check("every changed line sits in the recall-hit call site",
          len(changed) > 0
          and all(any(k in l for k in scope) for l in changed))
    check("the signed side calls X7.read_res_value",
          any("read_res_value" in l for l in changed))
    check("the x3 side's original read_res call is among the changes",
          any("read_res(self.cu" in l for l in changed))


def smoke() -> int:
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    _source_diff_check(check)

    x8rows = load_x8_rows()
    check("X8 anchor rows loaded for replication",
          all((1, d, s) in x8rows for d in SMOKE_CELLS for s in SHAPES))

    r = run_seed(1, x8rows, cell_depths=SMOKE_CELLS)
    r["bars"], r["curves"] = compute_bars(r)
    bars = overall_bars([r])
    check("smoke seed: wrong 0", r["wrong"] == 0)
    check("smoke: all applicable bars", all(bars.values()))
    check("X10-4: every smoke cell matched X8's stored empty rows",
          len(r["replication"]) == len(SMOKE_CELLS) * len(SHAPES)
          and all(v["matched"] for v in r["replication"].values()))
    check("X10-3: negatives exist in the smoke population and the "
          "mutation probe refused missing_sign then restored exact",
          r["negative_stored"] >= 1 and len(r["sign_probes"]) >= 1
          and all(p["missing_sign_refused"] and p["magnitude_never_returned"]
                  and p["restored_exact"] for p in r["sign_probes"]))
    check("the negative skip is 0 by construction (43.7)",
          r["store_skips"]["negative"] == 0)
    check("the guard's other causes publish (not_exact/non_integral/width)",
          set(r["store_skips"]) == {"not_exact", "non_integral", "width",
                                    "negative"})
    signed_rows = sum(row["recall"]["signed_rows"] for row in r["rows"])
    check("signed store rows published per cell and account to "
          "negative_stored",
          signed_rows == r["negative_stored"] and signed_rows >= 1)
    check("post-cell digest bit-identical to post-baseline everywhere",
          all(row["digest_restored"] for row in r["rows"]))
    check("recall discipline: recall reads <= empty reads",
          all(row["recall"]["reads"] <= row["empty"]["reads"]
              for row in r["rows"]))
    check("recall actually fires somewhere (store liveness)",
          any(row["recall"]["recalls"] > 0 for row in r["rows"]))
    check("empty arm exact at every smoke cell",
          all(row["empty"]["status"] == "exact" for row in r["rows"]))
    check("X10-6 claim path exercised at the 256 cell",
          r["claim"]["x8_recall_reads"] is not None
          and r["claim"]["x10_recall_reads"] is not None)

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    out = os.path.join(ROOT, "results", "x10_signed_store_smoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"gate": "X10", "mode": "smoke",
                   "checks": [{"name": n, "ok": ok} for n, ok in checks],
                   "passed": len(checks) - len(failed),
                   "total": len(checks),
                   "negative_stored": r["negative_stored"],
                   "store_skips": r["store_skips"],
                   "claim": r["claim"]}, fh, indent=1)
    return 1 if failed else 0


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
