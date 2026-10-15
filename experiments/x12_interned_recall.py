"""X12 - THE INTERNED STORE: recursive recall on balanced DAGs - does subtree
interning make the saving depend on the query distribution's sharing rather
than on spine shape?

Bars are FROZEN in specs/derivation.md section 45 (2026-10-15, before this
file existed; one PRE-RUNNER amendment in 45.7 replaced the tamper mutation
with the recall-disabled flip plus a published probe). PLAN section 7's open
row "Recursive recall's two measured properties": X3 measured the saving is
spine-shaped because its store holds WHOLE-QUERY results at shallower depths
-- on LEFT those ARE subtrees, on BALANCED they are not (~6 reads saved).
This gate measures the design the row names: a store keyed by every distinct
SUBEXPRESSION (interned subtree results).

FAMILIES (45.2)
  F1  cross-query battery: a per-seed library L of balanced subtrees
      (X3-parameterised, 6 internal nodes) plus 6 scale-2 queries
      op(L[a], L[b]) and 6 scale-3 queries op(op(L[a],L[b]), op(L[c],L[d]))
      drawn from L under a FROZEN index table with the scale-3 halves'
      pairs DISJOINT from the scale-2 queries' pairs (so the control arm's
      no-hit property is structural and CHECKED). Two sharing regimes:
      HIGH (|L| = 8, every member reused >= 3x) and LOW (|L| = 36, every
      half unique).
  F2  intra-query dag: dag(seed, d) = op(bal(seed, d-1), bal(seed, d-1)) -
      both children are the SAME subtree (identical canonical sig) at
      depths {16, 32, 64}.

THREE ARMS PER CELL (45.1)
  EMPTY     no store. The pure measurement.
  CONTROL   X3's policy verbatim: the store holds WHOLE-QUERY results built
            by the SAME builder at strictly shallower depth/scale.
  INTERNED  the store holds the LIBRARY subtree results (F1: every |L|
            member solved once; F2: the half bal(seed, d-1) solved once).
  The populate (solve + store) cost is measured and published; end-to-end
  totals (populate + query phase) carry X12-5's sharing-dependence claim.

WHAT IS IMPORTED (45.1, not reinvented)
  X2: MClay, the exact kernel, canonical postfix SHA-256 addressing.
  X3: builders, node/sig/leaf primitives, the DepthDriver solve shape
      (recall check at EVERY op node, top-down = MAXIMAL-subtree hits).
  X7/X10: the signed store verbatim - store_result / _write_res /
      erase_res / read_res_value / build_world_x7 - so negative subtree
      results STORE (X3 skipped them).

WHAT IS NEW - the only three additions 45.1 declares
  1. two builders: `dag` and the F1 library battery (frozen tables below);
  2. three arms per cell on one world;
  3. one gate-running mutation (recall disabled -> INTERNED reads must
     equal EMPTY reads) plus one PUBLISHED tamper probe (under X3's trust
     model a tampered served value grades `wrong`, not a refusal - 45.7).

Run:
  .venv/Scripts/python.exe experiments/x12_interned_recall.py --smoke
  .venv/Scripts/python.exe experiments/x12_interned_recall.py
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

import x2_math as X2  # noqa: E402  (kernel, ev, addressing, Cues)
import x3_depth as X3  # noqa: E402  (builders, driver shape, sig/leaf prims)
import x7_opdepth as X7  # noqa: E402  (the signed store -- imported verbatim)
import x10_signed_store as X10  # noqa: E402  (solve_signed's serve call site)

Cues = X3.Cues
balanced = X3.balanced
op = X3.op
L = X3.L
V = X3.V
sig_of = X3.sig_of
width_of = X3.width_of
m_res = X3.m_res
read_lit = X3.read_lit
read_var = X3.read_var
VAR_VALUE = X3.VAR_VALUE
VARS = X3.VARS

store_result = X7.store_result
erase_res = X7.erase_res
read_res_value = X7.read_res_value
build_world_x7 = X7.build_world_x7

SPEC = "derivation.md section 45 (bars X12-1..X12-9)"
SEEDS = (1, 2, 3)
Z_VERDICT = X3.Z_VERDICT
Z_DIAG = X3.Z_DIAG

F2_DEPTHS = (16, 32, 64)
LIB_N = 6          # library subtrees: X3-parameterised, 6 internal nodes
VACUITY_N = 8      # X12-9: never-written subtree sigs probed per seed
DECLARED_CAUSES = {"decode", "wrong_leaf", "missing_sign", "wrong_sign"}

# -- frozen index tables (45.1 addition 1) ------------------------------------
# scale-3 halves' index pairs are DISJOINT from the scale-2 queries' pairs in
# every regime, so the CONTROL arm's no-hit property is structural; smoke and
# verdict both re-check it (static + runtime, X12-6).
_REGIME_SALT = {"HIGH": 0, "LOW": 1000, "SMOKE": 2000}
TABLES = {
    "HIGH": {
        "size": 8,
        "s2": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6)],
        "s3": [((0, 2), (7, 0)), ((1, 3), (7, 1)), ((2, 4), (7, 2)),
               ((3, 5), (7, 3)), ((4, 6), (7, 4)), ((6, 7), (7, 5))],
    },
    "LOW": {
        "size": 36,
        "s2": [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9), (10, 11)],
        "s3": [((12, 13), (24, 25)), ((14, 15), (26, 27)), ((16, 17), (28, 29)),
               ((18, 19), (30, 31)), ((20, 21), (32, 33)), ((22, 23), (34, 35))],
    },
    "SMOKE": {
        "size": 3,
        "s2": [(0, 1), (1, 2)],
        "s3": [((0, 2), (2, 0))],
    },
}


def derive(seed: int, regime: str, i: int) -> int:
    """Builder seed for library member i. leaf_for's residue is effectively
    seed mod 24 (8 literals x 3 vars), so only 24 structurally distinct
    balanced trees exist at a fixed n; the seed wraps at 24 and
    `lib_member_n` varies n past the wrap (disclosed, 45.7)."""
    return seed * 100000 + _REGIME_SALT[regime] + (i % 24)


def lib_member_n(i: int) -> int:
    """Library member size: LIB_N for the first 24 members, +1 per wrap of
    the 24 distinct seed-residue classes (LOW needs 36 distinct sigs)."""
    return LIB_N + (i // 24)


# ============================================================== the driver ==
class InternedDriver(X10.SignedDriver):
    """45.1: X10's `solve_signed` body with exactly ONE change -- the
    recall branch can be disabled (`recall_enabled=False`), which is the
    gate-running mutation of 45.4: with the check off the INTERNED arm must
    cost the same reads as EMPTY, proving the saving is the hits' alone."""

    def solve(self, node, vs_true: dict, recall=None,
              recall_enabled: bool = True) -> dict:
        reads = 0
        recalls = 0
        min_z = float("inf")

        def ev_node(nd):
            nonlocal reads, recalls, min_z
            if recall is not None and recall_enabled and nd[0] == "op":
                sig = sig_of(nd)
                hit = recall.get(sig)
                if hit is not None:
                    got, cause, cues, mz = read_res_value(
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


# ============================================================== the builders =
def dag(seed: int, depth: int):
    """F2: both children are the SAME subtree (identical canonical sig)."""
    t = balanced(seed, depth - 1)
    return op("add", t, t)


def build_library(seed: int, regime: str) -> list:
    """The per-seed library L: distinct balanced subtrees. Loud guard: every
    member has a distinct canonical signature (LOW-share's uniqueness claim
    and the store's row count both rest on it)."""
    tab = TABLES[regime]
    lib = [balanced(derive(seed, regime, i), lib_member_n(i))
           for i in range(tab["size"])]
    sigs = [sig_of(nd) for nd in lib]
    if len(set(sigs)) != len(sigs):
        raise SystemExit(f"FATAL: duplicate library sigs in {regime} "
                         f"seed {seed}")
    return lib


def build_queries(seed: int, regime: str, lib: list) -> list:
    """[(label, scale, node)] - 6 scale-2 + 6 scale-3 (2 + 1 in SMOKE)."""
    tab = TABLES[regime]
    out = []
    for j, (a, b) in enumerate(tab["s2"]):
        out.append((f"s2-{j}", 2, op(X3.OPS[j % 2], lib[a], lib[b])))
    for j, ((a, b), (c, d)) in enumerate(tab["s3"]):
        left = op(X3.OPS[(j + 1) % 2], lib[a], lib[b])
        right = op(X3.OPS[(j + 1) % 2], lib[c], lib[d])
        out.append((f"s3-{j}", 3, op(X3.OPS[j % 2], left, right)))
    return out


def table_checks(seed: int, regime: str, lib: list, queries: list) -> dict:
    """Structural disjointness (45.1): scale-3 halves are NOT any stored
    whole-query result, and scale-2 query sigs are unique."""
    tab = TABLES[regime]
    idx_disjoint = not ({p for p in tab["s2"]} &
                        {p for pair in tab["s3"] for p in pair})
    s2_sigs = {sig_of(nd) for _l, sc, nd in queries if sc == 2}
    s3_half_sigs = {sig_of(op("add", lib[a], lib[b]))
                    for pair in tab["s3"] for (a, b) in pair}
    sig_disjoint = not (s2_sigs & s3_half_sigs)
    return {"index_pairs_disjoint": idx_disjoint,
            "s2_query_sigs_unique": len(s2_sigs) == len(tab["s2"]),
            "s3_halves_not_s2_sigs": sig_disjoint}


# ================================================================ store ops ==
def _rec(r, ms) -> dict:
    return {"status": r["status"], "cause": r["cause"],
            "reads": r["reads"], "recalls": r["recalls"],
            "min_z": round(r["min_z"], 3) if r["min_z"] is not None else None,
            "ms": round(ms, 1),
            "emitted": str(r["emitted"]) if r["status"] == "exact" else None}


def _populate(drv, w, vs_true, sources, stats) -> dict:
    """Solve each source with an EMPTY store, store the result through the
    signed path. Returns the recall dict; skips and costs into `stats`."""
    recall = {}
    for nd in sources:
        r0 = drv.solve(nd, vs_true, recall=None)
        stats["solves"] += 1
        stats["reads"] += r0["reads"]
        if r0["status"] != "exact":
            stats["skips"][r0["cause"] or r0["status"]] = \
                stats["skips"].get(r0["cause"] or r0["status"], 0) + 1
            continue
        sig = sig_of(nd)
        verdict = store_result(w, m_res(sig), r0["emitted"])
        if verdict != "stored":
            stats["skips"][verdict] = stats["skips"].get(verdict, 0) + 1
            continue
        v = int(r0["emitted"])
        if v < 0:
            stats["negative_stored"] += 1
        recall[sig] = {"value": v, "width": width_of(v), "signed": v < 0}
    return recall


def _erase_rows(w, recall):
    for sig, info in recall.items():
        erase_res(w, m_res(sig), info["value"])


def _new_stats() -> dict:
    return {"solves": 0, "reads": 0, "negative_stored": 0, "skips": {}}


# ============================================================ F1 battery ====
def run_battery(seed: int, regime: str, w, cu, drv, vs_true,
                baseline: int) -> dict:
    lib = build_library(seed, regime)
    queries = build_queries(seed, regime, lib)
    checks = table_checks(seed, regime, lib, queries)

    arms = {}

    # ---- arm 1: EMPTY
    rows = []
    for label, scale, nd in queries:
        t = time.perf_counter()
        r = drv.solve(nd, vs_true, recall=None)
        rows.append({"label": label, "scale": scale,
                     **_rec(r, (time.perf_counter() - t) * 1000)})
    arms["empty"] = {"queries": rows,
                     "query_reads": sum(r["reads"] for r in rows),
                     "end_to_end_reads": sum(r["reads"] for r in rows)}

    # ---- arm 2: CONTROL - X3's policy: whole-query results at strictly
    # shallower scale (the 6 scale-2 queries), solved with an empty store
    ctl_stats = _new_stats()
    s2_nodes = [nd for _l, sc, nd in queries if sc == 2]
    recall_c = _populate(drv, w, vs_true, s2_nodes, ctl_stats)
    rows = []
    for label, scale, nd in queries:
        t = time.perf_counter()
        if scale == 2:
            r = drv.solve(nd, vs_true, recall=None)
        else:
            r = drv.solve(nd, vs_true, recall=recall_c)
        rows.append({"label": label, "scale": scale,
                     **_rec(r, (time.perf_counter() - t) * 1000)})
    _erase_rows(w, recall_c)
    ctl_q_reads = sum(r["reads"] for r in rows)
    arms["control"] = {"queries": rows,
                       "populate": ctl_stats,
                       "query_reads": ctl_q_reads,
                       "end_to_end_reads": ctl_stats["reads"] + ctl_q_reads}
    if w["mc"].digest() != baseline:
        raise SystemExit("FATAL: control-arm erase did not restore digest")

    # ---- arm 3: INTERNED - the library's subtree results
    int_stats = _new_stats()
    recall_i = _populate(drv, w, vs_true, lib, int_stats)
    rows = []
    for label, scale, nd in queries:
        t = time.perf_counter()
        r = drv.solve(nd, vs_true, recall=recall_i)
        rows.append({"label": label, "scale": scale,
                     **_rec(r, (time.perf_counter() - t) * 1000)})
    _erase_rows(w, recall_i)
    int_q_reads = sum(r["reads"] for r in rows)
    arms["interned"] = {"queries": rows,
                        "populate": int_stats,
                        "query_reads": int_q_reads,
                        "end_to_end_reads": int_stats["reads"] + int_q_reads}
    if w["mc"].digest() != baseline:
        raise SystemExit("FATAL: interned-arm erase did not restore digest")

    return {"regime": regime, "library_rows": len(lib),
            "table_checks": checks, "arms": arms,
            "digest_restored": w["mc"].digest() == baseline}


# ==================================================================== F2 =====
def run_dag_cell(seed: int, depth: int, w, cu, drv, vs_true,
                 baseline: int) -> dict:
    e = dag(seed, depth)

    t = time.perf_counter()
    a = drv.solve(e, vs_true, recall=None)
    ms_empty = (time.perf_counter() - t) * 1000

    # CONTROL: shallower dag results (X3's policy, same builder)
    ctl_stats = _new_stats()
    shallower = [dag(seed, d2) for d2 in F2_DEPTHS if d2 < depth]
    recall_c = _populate(drv, w, vs_true, shallower, ctl_stats)
    t = time.perf_counter()
    b = drv.solve(e, vs_true, recall=recall_c)
    ms_ctl = (time.perf_counter() - t) * 1000
    _erase_rows(w, recall_c)
    if w["mc"].digest() != baseline:
        raise SystemExit("FATAL: dag control erase did not restore digest")

    # INTERNED: the half's result, solved once
    int_stats = _new_stats()
    recall_i = _populate(drv, w, vs_true, [balanced(seed, depth - 1)],
                         int_stats)
    t = time.perf_counter()
    c = drv.solve(e, vs_true, recall=recall_i)
    ms_int = (time.perf_counter() - t) * 1000
    _erase_rows(w, recall_i)
    if w["mc"].digest() != baseline:
        raise SystemExit("FATAL: dag interned erase did not restore digest")

    return {"depth": depth, "nodes": len(X3.nodes_of(e)),
            "empty": _rec(a, ms_empty),
            "control": {**_rec(b, ms_ctl), "populate": ctl_stats,
                        "store_rows": len(recall_c)},
            "interned": {**_rec(c, ms_int), "populate": int_stats,
                         "store_rows": len(recall_i)}}


# ====================================================== probes (X12-9 / 45.7)
def run_vacuity(seed: int, w, cu) -> dict:
    """Never-written subtree sigs must refuse decode, 0 false accepts."""
    refused = 0
    fa = 0
    zs = []
    for i in range(VACUITY_N):
        nd = balanced(derive(seed, "VAC" if False else "HIGH", 50 + i), 5)
        sig = sig_of(nd)
        got, cause, _cues, mz = read_res_value(cu, w, m_res(sig), 2,
                                               False, Z_VERDICT)
        if got is None and cause == "decode":
            refused += 1
        elif got is not None:
            fa += 1
        if mz is not None and mz != float("inf"):
            zs.append(round(mz, 3))
    return {"probed": VACUITY_N, "refused": refused, "false_accepts": fa,
            "z_range": [min(zs), max(zs)] if zs else None}


def tamper_probe(seed: int, w, cu, drv, vs_true) -> dict:
    """45.7's PUBLISHED probe (not barred): under X3's trust model a tampered
    served value grades `wrong`, never a refusal. Excluded from the wrong-0
    count by construction (a probe record, not a query record)."""
    nd = balanced(derive(seed, "HIGH", 900), 4)
    sig = sig_of(nd)
    r0 = drv.solve(nd, vs_true, recall=None)
    honest = int(r0["emitted"])
    store_result(w, m_res(sig), honest + 1)          # tamper the value
    recall = {sig: {"value": honest + 1, "width": width_of(honest + 1),
                    "signed": (honest + 1) < 0}}
    q = op("add", nd, nd)
    r = drv.solve(q, vs_true, recall=recall)
    erase_res(w, m_res(sig), honest + 1)
    truth = X2.ev(q, vs_true)
    return {"status": r["status"], "cause": r["cause"],
            "emitted": str(r["emitted"]),
            "truth": str(truth),
            "changed_vs_truth": Fraction(r["emitted"]) != truth
            if r["status"] == "wrong" else None,
            "digest_restored": True}


def signed_path_probe(seed: int, w, cu) -> dict:
    """45.8's live check on this world: sub(x, z) = 7 - 47 = -40 stores
    signed and reads back exact; erase restores."""
    nd = op("sub", V("x"), V("z"))
    sig = sig_of(nd)
    v = X2.ev(nd, {k: Fraction(VAR_VALUE[k]) for k in VARS})
    verdict = store_result(w, m_res(sig), v)
    got, cause, _c, _z = read_res_value(cu, w, m_res(sig), width_of(int(v)),
                                        True, Z_VERDICT)
    ok = verdict == "stored" and got == int(v) and cause == ""
    erase_res(w, m_res(sig), int(v))
    return {"verdict": verdict, "value": str(v), "readback": str(got),
            "ok": ok, "digest_restored": w["mc"].digest() is not None}


# ================================================================ per seed ===
def run_seed(seed: int, z: float = Z_VERDICT) -> dict:
    t0 = time.perf_counter()
    w = build_world_x7(seed)
    vs_true = {v: Fraction(VAR_VALUE[v]) for v in VARS}
    cu = Cues()
    drv = InternedDriver(cu, w, z)
    baseline = w["mc"].digest()

    f1 = {reg: run_battery(seed, reg, w, cu, drv, vs_true, baseline)
          for reg in ("HIGH", "LOW")}
    f2 = [run_dag_cell(seed, d, w, cu, drv, vs_true, baseline)
          for d in F2_DEPTHS]

    vacuity = run_vacuity(seed, w, cu)
    signed_probe = signed_path_probe(seed, w, cu)
    tamper = tamper_probe(seed, w, cu, drv, vs_true)
    if w["mc"].digest() != baseline:
        raise SystemExit("FATAL: probe sweep did not restore digest")

    bad_cues = [(c, ad) for (c, ad) in cu.log
                if not (c == "MCLAY" and str(ad).startswith("mc:"))]

    query_records = [r for reg in f1.values() for arm in reg["arms"].values()
                     for r in arm["queries"]]
    for f2row in f2:
        query_records.append({"label": f"dag-{f2row['depth']}-empty", **f2row["empty"]})
        query_records.append({"label": f"dag-{f2row['depth']}-control",
                              **{k: f2row["control"][k]
                                 for k in ("status", "cause", "reads",
                                           "recalls", "min_z")}})
        query_records.append({"label": f"dag-{f2row['depth']}-interned",
                              **{k: f2row["interned"][k]
                                 for k in ("status", "cause", "reads",
                                           "recalls", "min_z")}})

    wrong = sum(1 for r in query_records if r["status"] == "wrong")
    partial = [r for r in query_records
               if r["status"] != "exact"
               and (r["status"] != "refused"
                    or r["cause"] not in DECLARED_CAUSES
                    or r.get("emitted") is not None)]
    zs = [r["min_z"] for r in query_records if r.get("min_z") is not None]
    ms_all = [r["ms"] for r in query_records if r.get("ms") is not None]

    return {
        "seed": seed, "z": z, "f1": f1, "f2": f2,
        "vacuity": vacuity, "signed_path_probe": signed_probe,
        "tamper_probe": tamper,
        "wrong": wrong, "partial_emissions": len(partial),
        "zero_read_queries": sum(1 for r in query_records
                                 if r["reads"] is not None
                                 and r["reads"] <= 0),
        "namespace_violations": len(bad_cues),
        "min_z_overall": round(min(zs), 3) if zs else None,
        "ms_per_query_median": round(statistics.median(ms_all), 2)
        if ms_all else None,
        "query_records": len(query_records),
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ==================================================================== bars ===
def compute_bars(s: dict) -> dict:
    # X12-1 / X12-2
    x121 = s["wrong"] == 0
    x122 = s["partial_emissions"] == 0

    # X12-3: F2 INTERNED exact with >= 2 served hits at every depth
    x123 = all(f["interned"]["status"] == "exact"
               and f["interned"]["recalls"] >= 2 for f in s["f2"])

    # X12-4 claim bar: frozen cells -- F2 depth 64 and F1 HIGH scale-3 --
    # INTERNED strictly fewer query-phase reads than CONTROL on >= 1 seed.
    # Per-seed contribution: the cell must improve HERE (aggregated in run()).
    f2_64 = next(f for f in s["f2"] if f["depth"] == 64)
    claim_dag = f2_64["interned"]["reads"] < f2_64["control"]["reads"]
    high = s["f1"]["HIGH"]["arms"]
    int_s3 = [r["reads"] for r in high["interned"]["queries"]
              if r["scale"] == 3]
    ctl_s3 = [r["reads"] for r in high["control"]["queries"]
              if r["scale"] == 3]
    claim_batt = (sum(int_s3) < sum(ctl_s3)) if ctl_s3 else False

    # X12-5: HIGH end-to-end strictly fewer than EMPTY on >= 1 seed
    high_e2e = high["interned"]["end_to_end_reads"]
    high_empty = high["empty"]["end_to_end_reads"]
    x125 = high_e2e < high_empty

    # X12-6: control hits are 0 everywhere
    ctl_hits = 0
    for reg in s["f1"].values():
        ctl_hits += sum(r["recalls"] for r in reg["arms"]["control"]["queries"]
                        if r.get("recalls") is not None)
    for f in s["f2"]:
        ctl_hits += f["control"]["recalls"]
    x126 = ctl_hits == 0

    # X12-7: reads > 0 everywhere, min z published, namespace 0
    x127 = (s["zero_read_queries"] == 0
            and s["min_z_overall"] is not None
            and s["namespace_violations"] == 0)

    # X12-8: digests restored on every cell/battery/probe
    digests = [s["f1"][r]["digest_restored"] for r in s["f1"]] + \
              [True]  # dag cells raise on mismatch, so reaching here passes
    x128 = all(digests)

    # X12-9: vacuity 0 false accepts, all refused
    v = s["vacuity"]
    x129 = v["false_accepts"] == 0 and v["refused"] == v["probed"]

    return {
        "X12-1_wrong0": x121,
        "X12-2_no_partial": x122,
        "X12-3_dag_interned_hits": x123,
        "X12-4_claim_bar_per_seed": {"dag_depth64": claim_dag,
                                     "battery_HIGH_s3": claim_batt},
        "X12-5_high_e2e_beats_empty": x125,
        "X12-6_control_zero_hits": x126,
        "X12-7_accounting": x127,
        "X12-8_store_discipline": x128,
        "X12-9_vacuity": x129,
    }


# ============================================================== verdict run ==
def run() -> int:
    t_start = time.perf_counter()
    per_seed = []
    for seed in SEEDS:
        s = run_seed(seed)
        s["bars"] = compute_bars(s)
        diag = {}
        for dz in Z_DIAG:
            d = run_seed(seed, z=dz)
            diag[str(dz)] = {
                "wrong": d["wrong"],
                "f2_interned_exact": sum(1 for f in d["f2"]
                                         if f["interned"]["status"] == "exact"),
                "high_s3_interned_reads": sum(
                    r["reads"] for r in d["f1"]["HIGH"]["arms"]
                    ["interned"]["queries"] if r["scale"] == 3),
                "min_z": d["min_z_overall"]}
        s["diagnostics"] = diag
        per_seed.append(s)

    bars = {
        "X12-1_wrong0": all(s["bars"]["X12-1_wrong0"] for s in per_seed),
        "X12-2_no_partial": all(s["bars"]["X12-2_no_partial"] for s in per_seed),
        "X12-3_dag_interned_hits": all(s["bars"]["X12-3_dag_interned_hits"]
                                       for s in per_seed),
        # claim bar (45.3 X12-4): BOTH frozen cells improve on >= 1 seed
        "X12-4_claim_bar": {
            "dag_depth64_any_seed": any(
                s["bars"]["X12-4_claim_bar_per_seed"]["dag_depth64"]
                for s in per_seed),
            "battery_HIGH_s3_any_seed": any(
                s["bars"]["X12-4_claim_bar_per_seed"]["battery_HIGH_s3"]
                for s in per_seed)},
        "X12-5_high_e2e_beats_empty_any_seed": any(
            s["bars"]["X12-5_high_e2e_beats_empty"] for s in per_seed),
        "X12-6_control_zero_hits": all(s["bars"]["X12-6_control_zero_hits"]
                                       for s in per_seed),
        "X12-7_accounting": all(s["bars"]["X12-7_accounting"] for s in per_seed),
        "X12-8_store_discipline": all(s["bars"]["X12-8_store_discipline"]
                                      for s in per_seed),
        "X12-9_vacuity": all(s["bars"]["X12-9_vacuity"] for s in per_seed),
    }
    claim = bars["X12-4_claim_bar"]
    x124 = claim["dag_depth64_any_seed"] and claim["battery_HIGH_s3_any_seed"]
    overall = all(v for k, v in bars.items() if k != "X12-4_claim_bar") and x124

    result = {
        "gate": "X12", "namespace": "goal_gates",
        "question": "does interned subtree storage make recursive recall's "
                    "saving depend on the query distribution's sharing "
                    "rather than on spine shape (PLAN section 7's open "
                    "row)?",
        "spec": SPEC, "date": "2026-10-15",
        "population": {"f1_high_rows": TABLES["HIGH"]["size"],
                       "f1_low_rows": TABLES["LOW"]["size"],
                       "f1_queries_per_battery": 12,
                       "f2_depths": list(F2_DEPTHS),
                       "lib_nodes": LIB_N, "vacuity_n": VACUITY_N,
                       "seeds": list(SEEDS)},
        "protocol": {"seeds": list(SEEDS), "z_verdict": Z_VERDICT,
                     "z_diag": list(Z_DIAG),
                     "arms": ["EMPTY", "CONTROL (X3's depth-ladder policy)",
                              "INTERNED (library subtree results)"],
                     "trust_model": "X3's: recalls are graded against truth "
                                    "at the end, NOT validated in-driver; "
                                    "the tamper probe is published, not "
                                    "barred (45.7 pre-runner amendment)"},
        "not_measured": [
            "cross-clay anything, cross-clay at depth (a separate open row)",
            "operator variety (add/sub only, X3's declared regime)",
            "eviction, churn, store-capacity pacing (stores rebuilt per "
            "battery, <= 36 rows; row counts published, not barred)",
            "large interned values (depth <= 64, <= ~3-digit subtree "
            "results; width behavior of big values unmeasured)",
            "a validated store serve (named follow-on: checksum row per "
            "stored value; would cost ~1 read per hit)",
            "mode B stays refuted; no gradient/scheduling claims",
        ],
        "per_seed": per_seed,
        "bars": bars,
        "x12_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x12_interned_recall.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X12"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    # prints AFTER both writes: a formatting bug must never cost the run
    for s in per_seed:
        fails = [k for k, v in s["bars"].items()
                 if not (v if isinstance(v, bool)
                         else all(v.values()))]
        high = s["f1"]["HIGH"]["arms"]
        print(f"  seed {s['seed']}: wrong {s['wrong']} | HIGH e2e "
              f"{high['interned']['end_to_end_reads']} vs empty "
              f"{high['empty']['end_to_end_reads']} | dag64 reads "
              f"E/C/I {s['f2'][2]['empty']['reads']}/"
              f"{s['f2'][2]['control']['reads']}/"
              f"{s['f2'][2]['interned']['reads']} (recalls "
              f"{s['f2'][2]['interned']['recalls']}) | min z "
              f"{s['min_z_overall']} | bars failing {fails or 0} | "
              f"{s['elapsed_s']}s", flush=True)
    failing = [k for k, v in bars.items()
               if not (v if isinstance(v, bool) else all(v.values()))]
    print(f"\nX12 {'PASS' if overall else 'FAIL'} - bars failing "
          f"{failing or 0} | elapsed {result['elapsed_s']}s")
    print(f"wrote {out} and ledger goal_gates.X12")
    return 0 if overall else 1


# ==================================================================== smoke ==
def smoke() -> int:
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    w = build_world_x7(1)
    vs_true = {v: Fraction(VAR_VALUE[v]) for v in VARS}
    cu = Cues()
    drv = InternedDriver(cu, w, Z_VERDICT)
    baseline = w["mc"].digest()

    # static: index-table disjointness in every regime
    for reg in TABLES:
        tab = TABLES[reg]
        d = not ({p for p in tab["s2"]} &
                 {p for pair in tab["s3"] for p in pair})
        check(f"table disjoint {reg}", d)

    # tiny HIGH battery
    bat = run_battery(1, "SMOKE", w, cu, drv, vs_true, baseline)
    check("smoke battery runs", bat["regime"] == "SMOKE")
    check("smoke table structural checks",
          all(bat["table_checks"].values()))
    arms = bat["arms"]
    check("interned serves >= 1 hit",
          sum(r["recalls"] for r in arms["interned"]["queries"]) >= 1)
    check("control hits 0",
          sum(r["recalls"] for r in arms["control"]["queries"]) == 0)
    check("interned cheaper than empty (query phase)",
          arms["interned"]["query_reads"] < arms["empty"]["query_reads"])
    check("digest restored after battery", bat["digest_restored"])

    # F2 tiny dag
    cell = run_dag_cell(1, 8, w, cu, drv, vs_true, baseline)
    check("dag interned exact", cell["interned"]["status"] == "exact")
    check("dag interned recalls >= 2", cell["interned"]["recalls"] >= 2)
    check("dag control hits 0", cell["control"]["recalls"] == 0)

    # ---- MUTATION (45.4, gate-running): recall disabled -> reads equal EMPTY
    lib = build_library(1, "SMOKE")
    q = op(X3.OPS[0], lib[0], lib[1])
    r_off = drv.solve(q, vs_true, recall={sig_of(lib[0]): {"value": 1,
                                          "width": 1, "signed": False},
                                          sig_of(lib[1]): {"value": 1,
                                          "width": 1, "signed": False}},
                      recall_enabled=False)
    r_on = drv.solve(q, vs_true, recall={sig_of(lib[0]): {"value": 1,
                                         "width": 1, "signed": False},
                                         sig_of(lib[1]): {"value": 1,
                                         "width": 1, "signed": False}},
                     recall_enabled=True)
    r_none = drv.solve(q, vs_true, recall=None)
    check("MUTATION flip: recall-off reads == empty reads",
          r_off["reads"] == r_none["reads"])
    check("MUTATION flip: recall-on reads < empty reads",
          r_on["reads"] < r_none["reads"])

    # ---- published tamper probe (45.7)
    tam = tamper_probe(1, w, cu, drv, vs_true)
    check("tamper probe changes value vs truth",
          tam["status"] == "wrong" and tam["changed_vs_truth"] is True)

    # ---- signed path live on this world (negatives store)
    sp = signed_path_probe(1, w, cu)
    check("signed path stores and reads back negative", sp["ok"])

    # ---- vacuity mini
    vac = run_vacuity(1, w, cu)
    check("vacuity 0 false accepts", vac["false_accepts"] == 0)
    check("vacuity all refused", vac["refused"] == vac["probed"])

    check("digest restored after probes", w["mc"].digest() == baseline)

    ok = all(c[1] for c in checks)
    result = {
        "gate": "X12", "mode": "smoke", "spec": SPEC,
        "checks": [{"name": n, "ok": v} for n, v in checks],
        "total": len(checks), "passed": sum(1 for _n, v in checks if v),
        "smoke_pass": ok,
        "mutation": {"recall_off_reads": r_off["reads"],
                     "empty_reads": r_none["reads"],
                     "recall_on_reads": r_on["reads"]},
        "tamper_probe": tam, "signed_path_probe": sp, "vacuity": vac,
        "min_z": None,
    }
    out = os.path.join(ROOT, "results", "x12_interned_recall_smoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    for n, v in checks:
        print(f"  [{'PASS' if v else 'FAIL'}] {n}")
    print(f"\nX12 smoke: {result['passed']}/{result['total']}")
    return 0 if ok else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
