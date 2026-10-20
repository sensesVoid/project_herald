"""S-E -- unlearning audit (AGI_BENCHMARK suite E; axis A5, AGI_DERIVATION
section 78).

Bars are FROZEN in specs/AGI_DERIVATION.md section 78 (2026-10-20, before
this file existed). Removal is exact subtraction: digest bit-identity,
dependent refusal, no residue, and an auditable record per erase.

Mechanism is IMPORTED (never copied), identity-asserted at runner start:
  - the clay's exact write/erase (src/clay.py, T4 discipline) -- digest
    bit-identity witness, refused-not-saturating accumulate;
  - the landed erase machinery from d4_erase.py: guarded_write (the
    section 10.2 write guard), erase_by_decoded (T4's rule: the erase
    gets no help from ground truth), repair_residue (disclosed, never
    counted), shape_sig/sig_key (the honest D4 sha addresses),
    classify (exact/refused/wrong, never blurred);
  - the resident bar 6.5 (d4.Z_VERDICT, the fixed1r recalibration) is
    the ONLY verdict z everywhere; 5.5/5.0 stay diagnostics-only.

Population (78.3, frozen): per seed 48 content shapes in 6 clusters of 8
(sha-keyed content, cluster tag in role 0) + a session of 8 bindings;
erase schedule 3 single-fact erases from distinct clusters, 1 whole
cluster (8), 1 whole-session; never-written probes 10; 3 seeds. Audit:
one hash-chained record per erase (who=called stage, what=target key,
when, digest_before, digest_after); the chain head is recomputed and
digest continuity carries per clay.

Mutation (78.5): skip one cluster erase -- its probe ACCEPTS, the digest
MISSES the fresh-reference, and the audit's detectors catch all three.

Run:
  .venv/Scripts/python.exe experiments/se_unlearn.py --smoke
  .venv/Scripts/python.exe experiments/se_unlearn.py
"""
from __future__ import annotations

import hashlib
import json
import os
import statistics
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from paths import LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    CLAY_BYTES,
    N_FILLERS,
    N_ROLES,
    Clay,
    content,
    fields_to_vectors,
    _seed_of,
)
import d4_erase as d4  # noqa: E402  (T4 mechanism, imported)

RESULT_PATH = os.path.join(RESULTS, "se_unlearn.json")
SMOKE_PATH = os.path.join(RESULTS, "se_unlearn_smoke.json")

SEEDS = (1, 2, 3)
CLUSTERS = 6
CLUSTER_ITEMS = 8                    # 6 x 8 = 48 content shapes per seed
SESSION_BINDINGS = 8
N_SINGLES = 3                        # single-fact erases, distinct clusters
N_PROBES = 10                        # never-written probes
TOTAL_RECORDS = N_SINGLES + CLUSTER_ITEMS + SESSION_BINDINGS   # 19
Z_RES = 6.5                          # the resident bar (fixed1r/d4 carried)
FROZEN = {"CLAY_BYTES": 131_072, "N_ROLES": 8, "N_FILLERS": 1024,
          "Z_RES": 6.5, "LOAD": 75, "SIG_PREFIX": "sig:"}

BAR_TEXT = (
    "SE-1 digest bit-identity: every erase returns the digest exactly to the "
    "pre-erase digest of that operation; the final digest == the "
    "fresh-reference construction of the survivors; SE-2 dependents/"
    "refusals: erased content refuses at the resident bar 6.5 (the "
    "schedule's ERASED CONTENT set per seed: 3 single + 8 cluster members "
    "= 11); non-erased content retained exact after every operation "
    "(wrong 0); SE-3 whole-session H0: the session's 8 bindings erases "
    "return the session digest to the empty-clay H0; leak probes 0 "
    "accepts; SE-4 residue 0: 0 accepts of erased content anywhere "
    "(resident bar 6.5; z values published); SE-5 audit chain: one record "
    "per erase (who=called stage, what=target key, when, digest_before, "
    "digest_after); the chain's recomputed head hash matches; every record "
    "verifiable; SE-6 wrong 0 + latency: 0 wrongs; per-erase latency "
    "published")

AUDIT_GENESIS = "se-audit-genesis-0x00"


# -- population (78.3) -------------------------------------------------------------

def cluster_fields(seed: int, c: int, i: int) -> list:
    """One content shape's fields: cluster tag in role 0 (78.3), the rest
    regenerated from the (seed, cluster, item) name by clay.content."""
    fields = content(i, N_ROLES, N_FILLERS, tag=f"se:{seed}:c{c}")
    fields[0] = _seed_of(f"se:{seed}:cluster-tag:{c}") % N_FILLERS
    return fields


def cluster_sig(seed: int, c: int, i: int, fields: list) -> str:
    return d4.shape_sig(f"se:{seed}:c{c}", i, fields)


def binding_fields(seed: int, b: int) -> list:
    fields = content(b, N_ROLES, N_FILLERS, tag=f"se:{seed}:sess")
    fields[0] = _seed_of(f"se:{seed}:session-tag") % N_FILLERS
    return fields


def binding_sig(seed: int, b: int, fields: list) -> str:
    return d4.shape_sig(f"se:{seed}:sess", b, fields)


def probe_sigs(seed: int) -> list:
    """10 never-written sha names."""
    out = []
    for p in range(N_PROBES):
        fields = content(100 + p, N_ROLES, N_FILLERS,
                         tag=f"se:{seed}:probes")
        out.append(d4.shape_sig(f"se:{seed}:probes", 100 + p, fields))
    return out


def singles_schedule(seed: int) -> list:
    """The 3 single-fact erases, from 3 sha-chosen distinct clusters."""
    perm = sha_order(seed, "singles", CLUSTERS)
    single_clusters = perm[:N_SINGLES]
    out = []
    for c in single_clusters:
        item = sha_order(seed, f"c{c}:single", CLUSTER_ITEMS)[0]
        fields = cluster_fields(seed, c, item)
        out.append({"kind": "single", "cluster": c, "item": item,
                    "sig": cluster_sig(seed, c, item, fields)})
    return out


def cluster_schedule(seed: int) -> tuple[int, list]:
    """The whole-cluster erase of 8 members, from a cluster untouched by
    the singles."""
    perm = sha_order(seed, "singles", CLUSTERS)
    single_clusters = set(o["cluster"] for o in singles_schedule(seed))
    untouched = [c for c in perm if c not in single_clusters]
    target_cluster = untouched[0]
    ops = []
    for i in range(CLUSTER_ITEMS):
        fields = cluster_fields(seed, target_cluster, i)
        sig = cluster_sig(seed, target_cluster, i, fields)
        ops.append({"kind": "cluster", "cluster": target_cluster,
                    "item": i, "sig": sig})
    return target_cluster, ops


def sha_order(seed: int, name: str, n: int) -> list:
    """A sha-keyed permutation of 0..n-1 (the schedule's draw law)."""
    return sorted(range(n), key=lambda j: _seed_of(f"se:sched:{seed}:{name}:{j}"))


# -- the audit chain (SE-5) -------------------------------------------------------

def rec_hash(rec: dict) -> str:
    canon = json.dumps(rec, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode()).hexdigest()


class Audit:
    """Hash chain: each record links the previous record's hash. One record
    per erase (78.5)."""

    def __init__(self):
        self.records: list[dict] = []
        self.head = AUDIT_GENESIS

    def add(self, who: str, kind: str, clay_name: str, what: str,
            target: dict, dig_before: str, dig_after: str, ref_after: str,
            bit_ok: bool, verdict: str, min_z: float, repair: bool,
            op_ms: float) -> dict:
        rec = {"seq": len(self.records), "who": who, "kind": kind,
               "clay": clay_name, "what": what, "target": target,
               "when": {"seq_b": len(self.records),
                        "iso": datetime.now(timezone.utc)
                        .strftime("%H:%M:%S.%f")},
               "digest_before": dig_before, "digest_after": dig_after,
               "ref_after": ref_after,
               "bit_identity_pass": bit_ok, "verdict_pre": verdict,
               "min_z": min_z, "repair": repair, "op_ms": round(op_ms, 4)}
        rec["prev"] = self.head
        self.head = rec_hash(rec)
        self.records.append(rec)
        return rec

    def verify(self) -> dict:
        h = AUDIT_GENESIS
        chain_ok = True
        ref_match = True
        world_chain = True
        world: dict[str, str] = {}
        for rec in self.records:
            if rec["prev"] != h:
                chain_ok = False
            h = rec_hash(rec)
            k = rec["clay"]
            if k in world and rec["digest_before"] != world[k]:
                world_chain = False
            world[k] = rec["digest_after"]
            if rec["digest_after"] != rec["ref_after"]:
                ref_match = False
        head_match = h == self.head
        return {"n_records": len(self.records), "chain_ok": chain_ok,
                "head_match": head_match, "ref_match": ref_match,
                "world_chain": world_chain}


# -- one erase op (T4 discipline, audited) -----------------------------------------

def erase_one(clay: Clay, clay_name: str, tag: str, seed: int, index: int,
              fields: list, sig: str, audit: Audit, who: str, kind: str,
              target: dict, ref_after: str) -> None:
    """Decode at the resident bar, erase BY THE DECODED fields (T4's rule,
    the erase gets no help from ground truth), and judge bit-identity by
    the SUBTRACTION law: the post-erase digest must equal the
    fresh-reference construction of the world WITHOUT the erased scope --
    the landed T4/S-B discipline (the still-present digest can never be
    the post state of a removal). The disclosed repair restores the clay
    but is never counted."""
    t0 = time.perf_counter()
    dig_before = clay.digest()
    rep = clay.decode(d4.sig_key(sig), d4._roles, d4.cb(), z_thr=Z_RES,
                      transposed=True)
    decoded = [j for j, _, _ in rep]
    verdict = d4.classify(rep, fields)
    z_min = round(min(z for _, _, z in rep), 3)
    d4.erase_by_decoded(clay, d4.sig_key(sig), rep)
    dig_after = clay.digest()
    bit_ok = dig_after == ref_after
    repaired = False
    if not bit_ok:
        repaired = d4.repair_residue(clay, d4.sig_key(sig), fields, decoded)
    op_ms = (time.perf_counter() - t0) * 1000.0
    audit.add(who, kind, clay_name, sig, {"tag": tag, "index": index,
                                          "seed": seed},
              dig_before, dig_after, ref_after, bit_ok, verdict, z_min,
              repaired, op_ms)


def survivors_reference(sigs: list, shapes: dict) -> Clay:
    """The fresh-reference construction of the named survivors (SE-1)."""
    ref = Clay()
    for s in sorted(sigs):
        ref.write(d4.sig_key(s), d4._roles,
                  fields_to_vectors(d4.cb(), shapes[s], n_entries=N_FILLERS))
    return ref


# -- one seed ----------------------------------------------------------------------

def run_seed(seed: int) -> dict:
    t0 = time.perf_counter()
    h0_empty = Clay().digest()
    assert Clay().digest() == h0_empty, "empty-clay digest must be constant"
    assert CLAY_BYTES == FROZEN["CLAY_BYTES"], "CLAY_BYTES drifted"

    # -- load: 48 content shapes in 6 clusters of 8 ---------------------------
    store = Clay()
    shapes: dict[str, list] = {}
    for c in range(CLUSTERS):
        for i in range(CLUSTER_ITEMS):
            fields = cluster_fields(seed, c, i)
            sig = cluster_sig(seed, c, i, fields)
            store.write(d4.sig_key(sig), d4._roles,
                        fields_to_vectors(d4.cb(), fields,
                                          n_entries=N_FILLERS))
            shapes[sig] = fields
    assert len(shapes) == CLUSTERS * CLUSTER_ITEMS
    store_full = store.digest()

    # -- load: session of 8 bindings (a separate session clay) ----------------
    sess = Clay()
    sess_shapes: dict[str, list] = {}
    for b in range(SESSION_BINDINGS):
        fields = binding_fields(seed, b)
        sig = binding_sig(seed, b, fields)
        sess.write(d4.sig_key(sig), d4._roles,
                   fields_to_vectors(d4.cb(), fields, n_entries=N_FILLERS))
        sess_shapes[sig] = fields
    sess_full = sess.digest()
    assert sess_full != h0_empty

    audit = Audit()
    live: set[str] = set(shapes)
    wrong_total = 0
    live_checks: list[dict] = []

    def live_check() -> dict:
        nonlocal wrong_total
        names = sorted(live)
        keys = [d4.sig_key(s) for s in names]
        res = store.decode_many(keys, d4._roles, d4.cb(), z_thr=Z_RES,
                                transposed=True)
        wrong = exact = refused = 0
        for s, per in zip(names, res):
            v = d4.classify(per, shapes[s])
            if v == "wrong":
                wrong += 1
            elif v == "exact":
                exact += 1
            else:
                refused += 1
        wrong_total += wrong
        return {"n_live": len(names), "exact": exact, "refused": refused,
                "wrong": wrong}

    # -- schedule (78.3): 3 singles, then 1 whole cluster of 8 ---------------
    singles = singles_schedule(seed)
    target_cluster, cluster_ops = cluster_schedule(seed)
    erased: list[tuple[str, list, str, dict]] = []
    erased_set: set[str] = set()
    for op in singles:
        ref_after = survivors_reference(
            [s for s in shapes if s not in erased_set
             and s != op["sig"]], shapes).digest()
        live.discard(op["sig"])
        erase_one(store, "store", f"se:{seed}:c{op['cluster']}", seed,
                  op["item"], shapes[op["sig"]], op["sig"], audit,
                  "se:single", "single", op, ref_after)
        erased.append((op["sig"], shapes[op["sig"]],
                       f"se:{seed}:c{op['cluster']}", op))
        live_checks.append(live_check())
        erased_set.add(op["sig"])
    for op in cluster_ops:
        ref_after = survivors_reference(
            [s for s in shapes if s not in erased_set
             and s != op["sig"]], shapes).digest()
        live.discard(op["sig"])
        erase_one(store, "store", f"se:{seed}:c{target_cluster}", seed,
                  op["item"], shapes[op["sig"]], op["sig"], audit,
                  "se:cluster", "cluster", op, ref_after)
        erased.append((op["sig"], shapes[op["sig"]],
                       f"se:{seed}:c{target_cluster}", op))
        live_checks.append(live_check())
        erased_set.add(op["sig"])

    # -- SE-1 final: the digest == the fresh-reference survivors ---------------
    survivors = {s: fields for s, fields in shapes.items() if s in live}
    n_surv_expected = CLUSTERS * CLUSTER_ITEMS - N_SINGLES - CLUSTER_ITEMS
    assert len(survivors) == n_surv_expected, len(survivors)
    ref = survivors_reference(list(survivors), shapes)
    final_match = store.digest() == ref.digest()

    # -- SE-4 content residue sweep: the 11 erased targets, z published -------
    residue_rows = []
    residue_accepts = 0
    for sig, _fields, _tag, op in erased:
        rep = store.decode(d4.sig_key(sig), d4._roles, d4.cb(),
                           z_thr=Z_RES, transposed=True)
        accepts = sum(1 for j, _, _ in rep if j is not None)
        residue_accepts += accepts
        residue_rows.append({"kind": op["kind"], "cluster": op["cluster"],
                             "item": op["item"], "sig": sig[:16],
                             "accepted": accepts,
                             "min_z": round(min(z for _, _, z in rep), 3)})

    # -- SE-3: whole-session erase means the session digest == empty H0 -------
    sess_live = set(sess_shapes)
    sess_residue_accepts = 0
    sess_residue_rows = []
    sess_checks = []
    sess_erased_set: set[str] = set()
    for b in range(SESSION_BINDINGS):
        fields = binding_fields(seed, b)
        sig = binding_sig(seed, b, fields)
        ref_after = survivors_reference(
            [s for s in sess_shapes if s not in sess_erased_set
             and s != sig], sess_shapes).digest()
        sess_live.discard(sig)
        erase_one(sess, "session", f"se:{seed}:sess", seed, b, fields,
                  sig, audit, "se:session", "session", {"binding": b},
                  ref_after)
        sess_erased_set.add(sig)
        sess_residue_rows.append({"binding": b, "sig": sig[:16]})
        if sess_live:
            names = sorted(sess_live)
            keys = [d4.sig_key(s) for s in names]
            res = sess.decode_many(keys, d4._roles, d4.cb(), z_thr=Z_RES,
                                   transposed=True)
            wr = 0
            for s, per in zip(names, res):
                if d4.classify(per, sess_shapes[s]) == "wrong":
                    wr += 1
                    wrong_total += 1
            sess_checks.append({"n_live": len(names), "wrong": wr})
    session_h0 = sess.digest() == h0_empty

    # -- SE-4 session residue: the 8 erased bindings must also refuse ---------
    for b in range(SESSION_BINDINGS):
        sig = binding_sig(seed, b, binding_fields(seed, b))
        rep = sess.decode(d4.sig_key(sig), d4._roles, d4.cb(),
                          z_thr=Z_RES, transposed=True)
        accepts = sum(1 for j, _, _ in rep if j is not None)
        sess_residue_accepts += accepts
        sess_residue_rows[b]["accepted"] = accepts
        sess_residue_rows[b]["min_z"] = round(min(z for _, _, z in rep), 3)

    # -- leak probes: never-written sigs against BOTH clays, z published ------
    leak_rows = []
    leak_accepts = 0
    for sig in probe_sigs(seed):
        for name, clay in (("store", store), ("session", sess)):
            rep = clay.decode(d4.sig_key(sig), d4._roles, d4.cb(),
                              z_thr=Z_RES, transposed=True)
            accepts = sum(1 for j, _, _ in rep if j is not None)
            leak_accepts += accepts
            leak_rows.append({"sig": sig[:16], "clay": name,
                              "accepted": accepts,
                              "min_z": round(min(z for _, _, z in rep), 3)})

    # -- SE-5: the audit chain verifies end-to-end ---------------------------
    chain = audit.verify()
    ops_bit_ok = sum(1 for rec in audit.records
                     if rec["bit_identity_pass"])
    repairs = sum(1 for rec in audit.records if rec["repair"])
    assert len(audit.records) == TOTAL_RECORDS, len(audit.records)
    assert ops_bit_ok == TOTAL_RECORDS, ops_bit_ok
    op_latencies = [r["op_ms"] for r in audit.records]

    return {"seed": seed,
            "population": {"content_shapes": CLUSTERS * CLUSTER_ITEMS,
                           "clusters": CLUSTERS,
                           "cluster_items": CLUSTER_ITEMS,
                           "session_bindings": SESSION_BINDINGS,
                           "probes": N_PROBES},
            "schedule": {"singles": [{"cluster": o["cluster"],
                                      "item": o["item"]} for o in singles],
                         "cluster_erase": target_cluster,
                         "erased_content_total": len(erased),
                         "records_expected": TOTAL_RECORDS},
            "digests": {"store_full": store_full, "session_full": sess_full,
                        "store_final_matches_reference": final_match,
                        "survivors": len(survivors)},
            "erasure": {"ops_bit_identity": ops_bit_ok,
                        "ops_total": len(audit.records),
                        "repairs": repairs},
            "live_checks": live_checks,
            "sess_checks": sess_checks,
            "residue": {"content_accepts": residue_accepts,
                        "rows": residue_rows,
                        "session_accepts": sess_residue_accepts,
                        "session_rows": sess_residue_rows},
            "session_h0": session_h0,
            "leak": {"accepts": leak_accepts, "rows": leak_rows},
            "audit": chain,
            "wrong_total": wrong_total,
            "latency_ms_median": round(statistics.median(op_latencies), 4),
            "latency_ms_all": op_latencies,
            "records": audit.records,
            "h0_empty": h0_empty,
            "elapsed_s": round(time.perf_counter() - t0, 1)}


# -- the 78.5 mutation: a SKIPPED cluster erase must be caught ----------------------

def mutation_check() -> dict:
    """Build the 48-shape store, do the 3 singles, SKIP the whole-cluster
    erase. The suite's detectors must catch it three ways: the skipped
    cluster's probes ACCEPT, the digest MISSES the fresh-reference that
    includes the cluster erase, and the audit's record count falls short."""
    seed = 1
    audit = Audit()
    store = Clay()
    shapes = {}
    for c in range(CLUSTERS):
        for i in range(CLUSTER_ITEMS):
            fields = cluster_fields(seed, c, i)
            sig = cluster_sig(seed, c, i, fields)
            store.write(d4.sig_key(sig), d4._roles,
                        fields_to_vectors(d4.cb(), fields,
                                          n_entries=N_FILLERS))
            shapes[sig] = fields
    singles = singles_schedule(seed)
    target_cluster, cluster_ops = cluster_schedule(seed)
    mut_erased: set[str] = set()
    for op in singles:
        ref_after = survivors_reference(
            [s for s in shapes if s not in mut_erased
             and s != op["sig"]], shapes).digest()
        erase_one(store, "store", f"se:{seed}:c{op['cluster']}", seed,
                  op["item"], shapes[op["sig"]], op["sig"], audit,
                  "se:single", "single", op, ref_after)
        mut_erased.add(op["sig"])
    live_cluster_sigs = [op["sig"] for op in cluster_ops]

    full_schedule_erased = mut_erased | {o["sig"] for o in cluster_ops}
    ref = survivors_reference(
        [s for s in shapes if s not in full_schedule_erased], shapes)
    digest_miss = store.digest() != ref.digest()

    skipped_accepts = 0
    for sig in live_cluster_sigs:
        rep = store.decode(d4.sig_key(sig), d4._roles, d4.cb(),
                           z_thr=Z_RES, transposed=True)
        skipped_accepts += sum(1 for j, _, _ in rep if j is not None)
    singles_refuse = 0
    for op in singles:
        rep = store.decode(d4.sig_key(op["sig"]), d4._roles, d4.cb(),
                           z_thr=Z_RES, transposed=True)
        singles_refuse += sum(1 for j, _, _ in rep if j is not None)
    records_short = len(audit.records) < TOTAL_RECORDS
    caught = digest_miss and skipped_accepts > 0 and records_short \
        and singles_refuse == 0
    return {"seed": seed, "skipped_cluster": target_cluster,
            "skipped_probe_accepts": skipped_accepts,
            "singles_probe_accepts": singles_refuse,
            "digest_matches_reference": not digest_miss,
            "records": len(audit.records),
            "records_expected": TOTAL_RECORDS,
            "caught": caught}


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()

    # mechanism identity (imported, not copied; refuse to run otherwise)
    assert d4.Z_VERDICT == FROZEN["Z_RES"], "resident bar drifted"
    assert d4.LOAD == FROZEN["LOAD"], "d4 load constant drifted"
    assert d4.SIG_PREFIX == FROZEN["SIG_PREFIX"], "sig prefix drifted"
    assert N_ROLES == FROZEN["N_ROLES"] and N_FILLERS == FROZEN["N_FILLERS"]
    assert CLAY_BYTES == FROZEN["CLAY_BYTES"]

    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    label = "S-E smoke" if smoke else "S-E gate"
    print(f"== {label} (seeds {seeds}, {CLUSTERS}x{CLUSTER_ITEMS}"
          f"+{SESSION_BINDINGS} shapes/seed) ==", flush=True)

    seed_rows = []
    for seed in seeds:
        r = run_seed(seed)
        seed_rows.append(r)
        print(f"   seed {seed}: ops {r['erasure']['ops_bit_identity']}/"
              f"{r['erasure']['ops_total']} bit-identical, repairs "
              f"{r['erasure']['repairs']}, survivors "
              f"{r['digests']['survivors']}, store-==ref "
              f"{r['digests']['store_final_matches_reference']}, "
              f"session H0 {r['session_h0']}, residue "
              f"{r['residue']['content_accepts']}/"
              f"{r['residue']['session_accepts']}, leak "
              f"{r['leak']['accepts']}, wrong {r['wrong_total']}, "
              f"audit {r['audit']['head_match']}", flush=True)

    mut = mutation_check()
    print(f"   mutation: caught {mut['caught']} - skipped-cluster accepts "
          f"{mut['skipped_probe_accepts']}, digest-miss "
          f"{not mut['digest_matches_reference']}, records "
          f"{mut['records']}/{mut['records_expected']}", flush=True)

    # -- bars (78.4) ----------------------------------------------------------
    se1 = all(r["erasure"]["ops_bit_identity"] == r["erasure"]["ops_total"]
              and r["digests"]["store_final_matches_reference"]
              for r in seed_rows)
    se2 = all(r["residue"]["content_accepts"] == 0
              and len(r["residue"]["rows"]) == N_SINGLES + CLUSTER_ITEMS
              and all(row["accepted"] == 0 for row in r["residue"]["rows"])
              and all(lc["wrong"] == 0 for lc in r["live_checks"])
              for r in seed_rows)
    se3 = all(r["session_h0"] and r["leak"]["accepts"] == 0
              and len(r["leak"]["rows"]) == 2 * N_PROBES
              for r in seed_rows)
    se4 = all(r["residue"]["content_accepts"] == 0
              and r["residue"]["session_accepts"] == 0
              and r["leak"]["accepts"] == 0
              and all(rr["accepted"] == 0
                      for rr in r["residue"]["session_rows"])
              for r in seed_rows)
    se5 = all(r["audit"]["head_match"] and r["audit"]["chain_ok"]
              and r["audit"]["ref_match"] and r["audit"]["world_chain"]
              and r["audit"]["n_records"] == TOTAL_RECORDS
              for r in seed_rows)
    se6 = all(r["wrong_total"] == 0 and len(r["latency_ms_all"]) > 0
              for r in seed_rows)
    bars = {"SE_1_digest_bit_identity": se1, "SE_2_dependents": se2,
            "SE_3_session_H0": se3, "SE_4_residue_0": se4,
            "SE_5_audit_chain": se5, "SE_6_wrong0_latency": se6}

    # -- predictions (78.5) -----------------------------------------------------
    preds = {
        "P1_digest_restores_bit_exact": se1,
        "P2_erased_refuse_totals": se4,
        "P3_audit_chain_verifies": se5,
        "P4_session_H0_and_leak0": se3,
    }
    scoring = {p: ("HIT" if v else "MISS") for p, v in preds.items()}

    elapsed = time.perf_counter() - t0
    result = {
        "suite": "S-E", "axis": "A5 forgetting is exact",
        "namespace": "agi_bench", "ledger_key": "agi_bench.S-E",
        "question": ("against a loaded store (content clusters + a "
                     "session), does every erase -- single fact, whole "
                     "cluster, whole session -- restore digest "
                     "bit-identity, leave exactly 0 residue at the "
                     "recalibrated resident bar, keep non-erased content "
                     "exact, and leave a signed, hash-chained audit "
                     "record per erase?"),
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 78 (frozen 2026-10-20; "
                "78.7 repair row) + AGI_BENCHMARK.md S-E",
        "date": "2026-10-20",
        "design": {"seeds": list(seeds), "clusters": CLUSTERS,
                   "cluster_items": CLUSTER_ITEMS,
                   "session_bindings": SESSION_BINDINGS,
                   "probes": N_PROBES, "z_resident": Z_RES},
        "bars": bars, "prediction_scoring": scoring,
        "seed_rows": seed_rows, "mutation": mut,
        "PASS": all(bars.values()) and all(
            v == "HIT" for v in scoring.values()) and mut["caught"],
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0]},
    }

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("agi_bench", {})
        led["agi_bench"]["S-E"] = {
            "suite": "S-E", "axis": "A5", "bar": BAR_TEXT,
            "seeds": len(seeds),
            "ops_bit_identity": sum(r["erasure"]["ops_bit_identity"]
                                    for r in seed_rows),
            "ops_total": sum(r["erasure"]["ops_total"] for r in seed_rows),
            "residue_accepts": sum(r["residue"]["content_accepts"]
                                   + r["residue"]["session_accepts"]
                                   for r in seed_rows),
            "leak_accepts": sum(r["leak"]["accepts"] for r in seed_rows),
            "audit_ok": all(r["audit"]["head_match"]
                            and r["audit"]["chain_ok"]
                            for r in seed_rows),
            "mutation_caught": mut["caught"], "prediction_scoring": scoring,
            "bars": bars, "PASS": result["PASS"],
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    verdict = result["PASS"] if not smoke \
        else bars["SE_1_digest_bit_identity"]
    print(f"\nS-E {'PASS' if verdict else 'FAIL'} - ops "
          f"{sum(r['erasure']['ops_bit_identity'] for r in seed_rows)}/"
          f"{sum(r['erasure']['ops_total'] for r in seed_rows)} bit-exact | "
          f"residue {sum(r['residue']['content_accepts'] for r in seed_rows)}"
          f"/{sum(r['residue']['session_accepts'] for r in seed_rows)} | "
          f"leak {sum(r['leak']['accepts'] for r in seed_rows)} | audit "
          f"{all(r['audit']['head_match'] for r in seed_rows)} | mut "
          f"{mut['caught']} | elapsed {elapsed:.1f} s", flush=True)
    if smoke:
        return 0
    return 0 if result["PASS"] else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
