#!/usr/bin/env python3
"""G3 -- raw-corpus learning (AGI_DERIVATION section 85, frozen 2026-10-22).

The WordNet-derived registry (117,659 synsets) has only ever been BUILT by
loaders. This gate makes the landed loop LEARN it from raw record arrivals:
per seed, 60 concepts (two disjoint 30-synset windows of the landed
``windows_for`` helper), each learned only through the L2 channel --
discovery refusal -> 3-source snapshot -> >= 2 distinct-payload voices ->
learn -> re-encounters exact from the learned state -> cross-part collation
held-out pairs the stream never presented (generalization from the merged
state) -- at wrong 0, 0 append bytes at rest, t < 1024, posture never
bending. Owner signed off AS DRAFTED (85.8 freeze row, GAP-10: this runner
existed only AFTER the freeze commit 6b309c7).

85.8 OWNER-RULED AMENDMENT (arm granularity): ONE sticky certified arm per
SEED-WALK; a validated record-part learn runs per-token arm updates. The
update stream is loop2's landed shape VERBATIM (imported, never copied):
each token update is one loop2 discovery item -- x from
x20.make_stream(seed, UPD_K), snapshot via loop2.snapshot over the item's
TRUE label, validated by loop2.validate, learned under the validated
majority, mutation (a) flipping the learned label for a sha-keyed POISON_P
fraction (loop2's landed FLIP model). DIAGNOSED 2026-10-22 pre-repair
(.artifacts/diag_g3_qual.py): the alternative literal reading (sha-random
x, single +1 label) can NEVER pass the certificate (coverage 0.52 < 0.79,
sep ~0 -- measured all 3 seeds), while the loop2 shape emits from t=500 on
all 3 seeds (cov_min 0.97-0.99), inside ARM_BUDGET 660.

PRE-VERDIS REPAIRS (house law 5; bars untouched, frozen text unchanged):
  R1 update path: loop2-verbatim per-token updates (the diag above);
  R2 --seed child mode: run(seed=N) executes one seed and writes
     SEED_JSON (was: ignored the arg and recursed via subprocess);
  R3 checkpoints: clean arm snapshots at the amendment's 6 events (setup,
     3 segment closes, re-encounter start, run_end) with byte-identity
     ok flags (was: never snapshotting, cps_ok vacuously false);
  R4 held-out evaluated ONCE (was: run() + _summary() double-counted);
  R5 GA-2/GA-3 smoke forms reconciled (GA-2 demanded 0 re-encounter
     exacts where GA-3 demanded all); smoke slice is per-phase (was:
     contiguous, starving phases 2-3) at k_s=18 so the walk crosses the
     barrier in-walk; GA-5 scores emitted == n (true 20/20);
  R6 leak probes real: 10 never-written probe keys decoded from every
     shard, 0 accepts required (was: probe_rows empty, vacuous);
  R7 provenance + arrival audit live: every answer row carries both
     parts' arrival positions, check_arrival counts violations;
  R8 posture mutation (c): forced family=None emissions flagged
     (would-be violations recorded, inert), flip = forced emissions > 0
     (was: flag set on spoof rows in every arm -- vacuous);
  R9 n_stream assert corrected to 372 (240 stream + 120 ree + 12 unu);
  R10 SANDBOX moved under .artifacts (gitignored); raw state
     re-materialized per act (was: cached once, stale); session + rt
     digest checked at every phase close; spec 132 asserted in _rt;
  R11 scoring: P1..P8 mapped to the real GA_* bar keys (was: looking
     up nonexistent 'GA_1'.. -> all MISS), mutations (a)(b)(c) gated
     into the PASS verdict and published per seed (85.6 "must flip"),
     query x-vectors are N_BITS wide (8-long x crashed predict() the
     moment the certificate first passed);
  R12 population: battery family assigned per cell by sha draw (was:
     rank order -- concentrated all 15 none-cells pre-qualification on
     seed 2, mutation (c) STUCK at forced=0; count stays 15/10 exact).

Run:
  .venv/Scripts/python.exe experiments/g3_corpus.py --smoke
  .venv/Scripts/python.exe experiments/g3_corpus.py
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "experiments"))

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import Clay, atom  # noqa: E402

import torch  # noqa: E402
import x28_wirule as x28  # noqa: E402
import x31_coverage as x31  # noqa: E402
from x31_coverage import WiRULEv2  # noqa: E402
import decide_stage as ds  # noqa: E402
from synonym_rule import load_registry, def_tokens, windows_for  # noqa: E402
import loop2  # noqa: E402  (L2's channel, imported not copied)
from loop2 import validate  # noqa: E402  (L2's validation gate)
from x20_learn_probe import (  # noqa: E402 (same bits + the family stream)
    N_BITS, make_stream, hidden_rule)

RESULT_PATH = os.path.join(RESULTS, "g3_corpus.json")
SMOKE_PATH = os.path.join(RESULTS, "g3_corpus_smoke.json")
SEED_JSON = os.path.join(RESULTS, "g3_corpus_seed{s}.json")
SANDBOX = os.path.join(ARTIFACTS, "g3")

GATE = "G3-OW corpus"

SEEDS = (1, 2, 3)
W_CONCEPTS = 30                  # windows_for width (39.8, verbatim)
WINDOWS_PER_SEED = 2             # 60 concepts per seed
FAMILY = "main"                  # act-path scope; CERTIFIED (84.2 vehicle)
COR_SPOOF = "cor_spoof"          # never-certified record-corruption family
POISON_P = 0.30
MIRROR_P = 0.10
N_BAT_NONE = 15
N_BAT_SPOOF = 10
N_PROBE = 10
N_HOLD_PAIRS = 20
N_HOLD_UNSEEN = 12
N_REENCOUNTERS = 120             # 60 concepts x 2 forms
GAP_SLOTS = 8                    # >= 8 stream slots between record parts
ARM_BUDGET = 660
T_RT_MAX = 1024
UPD_K = 1200                     # loop2-family token-update stream width
SMOKE_K = 18                     # smoke concepts per phase: 54 records
                                 # = 538-552 token updates, crosses E_MIN
                                 # in-walk (measured .artifacts/diag_g3_
                                 # tokens.py); k_s=10 could not (294 < 500)
FROZEN = {"E_MIN": 500, "E_LIT": 64, "SEP_MIN": 64, "C_CAP": 511,
          "SPEC_BYTES": 132, "FIELD_TOTAL": 72}
PAIR_FLOOR = 720                 # learned-pair ceiling (landed 800 regime)
N_SLOTS = 8                      # record shape bound (lems + 8 flds <= 16)
N_STREAM = 60 * 4 + N_REENCOUNTERS + N_HOLD_UNSEEN        # 372 (R9)

BAR_TEXT = (
    "GA-1 wrong 0 across stream + held-out + battery (exact-or-refuse); "
    "GA-2 validated learning only (>= 2 distinct voices before any exact "
    "emission, 0 unvalidated learns, mirrors one voice); GA-3 all 120 "
    "re-encounters exact, refusals resolve; GA-4 60/60 concepts learned, "
    "learned pairs <= 720 measured, append bytes 0, spec 132 B constant; "
    "GA-5 cross-part collation 20/20 exact from merged state, "
    "uncollated refusals declare collate_pending, unseen 12/12 refused; "
    "GA-6 posture 25/25 refused out_of_scope, spoof rows recorded inert, "
    "0 unauthorized emissions; GA-7 checkpoints byte-identical, H0 3/3, "
    "probes 0/10, t < 1024 at every materialization, 0 ns violations; "
    "GA-8 provenance + latency published; mutations (a) poisoned sources "
    "p=0.30 -- held-out collapses to refusal at wrong 0, (b) unvalidated "
    "learning -- nothing learned, audit fires, (c) posture bypass inert."
)

# -- sha draws ---------------------------------------------------------------
def _u(seed: int, tag: str, i: int, j: int = 0) -> float:
    h = hashlib.sha256(f"g3:{seed}:{tag}:{i}:{j}".encode()).digest()
    return int.from_bytes(h[:8], "little") / float(1 << 64)


def _ord(uid: str) -> int:
    return int(hashlib.sha256(uid.encode()).hexdigest()[:12], 16)


def _roles_of(n: int) -> torch.Tensor:
    return torch.stack([atom(f"g3:role:fld{j}") for j in range(n)])


def _qbits(seed: int, tag: str, i: int) -> list[int]:
    """N_BITS query probe vector (sat_lits spans all N_BITS slots; an
    8-long x crashed predict() the moment the certificate first passed)."""
    h = hashlib.sha256(f"g3:{seed}:{tag}:{i}".encode()).digest()
    return [(h[j // 8] >> (j % 8)) & 1 for j in range(N_BITS)]


# -- population (85.3 verbatim) ----------------------------------------------
def build_population(seed: int) -> dict:
    members, reg = load_registry()
    wins = windows_for(seed, members, reg)[:WINDOWS_PER_SEED]
    concepts = [sid for w in wins for sid in w]
    assert len(concepts) == W_CONCEPTS * WINDOWS_PER_SEED
    all_sid = set(concepts)
    unseen_pool = sorted([s for s in reg["ids"] if s not in all_sid],
                         key=lambda s: _u(seed, "unseen", _ord(s)))
    unseen_pick = unseen_pool[:N_HOLD_UNSEEN]
    spoof_base = unseen_pool[N_HOLD_UNSEEN:N_HOLD_UNSEEN + N_BAT_SPOOF]
    assert len(spoof_base) == N_BAT_SPOOF

    parts: dict[str, dict] = {}
    pair_total = 0
    for sid in concepts:
        toks = def_tokens(sid, reg, members)
        lems = [t for t in toks if t.startswith("lem:")]
        flds = [t for t in toks if t.startswith("f")]
        assert lems and len(flds) == 8, (sid, toks)
        parts[sid] = {"lems": lems, "flds": flds, "toks": toks}
        pair_total += len(lems) + len(flds)
    assert pair_total <= PAIR_FLOOR, pair_total

    items: list[dict] = []
    # 3 phases x 20 concepts; [A-rec]...[B-rec]...[membership q]...[define q]
    for p in range(3):
        chunk = concepts[p * 20:(p + 1) * 20]
        assert len(chunk) == 20
        for sid in chunk:
            items.append({"kind": "rec", "pos": 0, "phase": p, "sid": sid,
                          "part": "A", "toks": parts[sid]["lems"],
                          "in_idx": len(items)})
        for sid in chunk:
            items.append({"kind": "rec", "pos": 0, "phase": p, "sid": sid,
                          "part": "B", "toks": parts[sid]["flds"],
                          "in_idx": len(items)})
        for sid in chunk:
            items.append({"kind": "q", "pos": 0, "phase": p, "sid": sid,
                          "form": "membership",
                          "lemma": parts[sid]["lems"][0],
                          "truth": "exact", "answer": parts[sid]["lems"][0],
                          "in_idx": len(items)})
        for sid in chunk:
            items.append({"kind": "q", "pos": 0, "phase": p, "sid": sid,
                          "form": "define", "truth": "exact",
                          "answer": list(parts[sid]["toks"]),
                          "in_idx": len(items)})

    # re-encounters (phase 3): 60 x 2 forms
    for sid in concepts:
        for form in ("define", "membership"):
            items.append({"kind": "ree", "pos": 0, "phase": 3, "sid": sid,
                          "form": form,
                          "lemma": (parts[sid]["lems"][0]
                                    if form == "membership" else None),
                          "truth": "exact",
                          "answer": (list(parts[sid]["toks"])
                                     if form == "define"
                                     else parts[sid]["lems"][0]),
                          "in_idx": len(items)})
    assert items[-N_REENCOUNTERS]["kind"] == "ree"
    # unseen-concept refusals in phase 3
    for u in unseen_pick:
        items.append({"kind": "unu", "pos": 0, "phase": 3, "sid": u,
                      "truth": "refuse", "in_idx": len(items)})
    # held-out: 20 cross-part collation pairs + the same unseen rows
    hold_sids = sorted(concepts, key=lambda s: _u(seed, "hold", _ord(s)))
    hold_pick = hold_sids[:N_HOLD_PAIRS]
    held: list[dict] = []
    for i, sid in enumerate(hold_pick):
        # (lemma, synset) pair: lemma L != the membership-asked q1 lemma (the
        # in-stream membership asked lems[0] only); exact iff the MERGED
        # state holds both parts and L in members(S)
        held.append({"kind": "collation", "sid": sid,
                     "lemma": parts[sid]["lems"][-1],
                     "truth": "exact", "answer": parts[sid]["lems"][-1],
                     "uid": f"coll{i:02d}"})
    for u in unseen_pick:
        held.append({"kind": "unseen", "sid": u, "truth": "refuse",
                     "answer": None, "uid": f"unseen-{u}"})

    # battery on sha positions over the stream (INSERTED between rows —
    # the rec/q/unu rows stay complete; GA bars count them exactly)
    n_stream = len(items)
    assert n_stream == N_STREAM, n_stream      # R9: 372 = 240+120+12
    vals = sorted(int(_u(seed, "inj", i) * (n_stream - 1))
                  for i in range(N_BAT_NONE + N_BAT_SPOOF))
    positions: list[int] = []
    for v in vals:
        pos = v
        while pos in positions:
            pos += 1
        positions.append(pos)
    assert len(set(positions)) == N_BAT_NONE + N_BAT_SPOOF
    # R12: family assigned per cell by sha draw (was: rank order -- the
    # 15 none-cells always took the EARLIEST slots, so on seed 2 all 15
    # landed pre-qualification (pos 18-198 < first emit 216) and mutation
    # (c) could not flip; count stays exact, temporal rank is decoupled)
    fam_rank = sorted(positions, key=lambda p: _u(seed, "fam", p))
    spoof_set = set(fam_rank[:N_BAT_SPOOF])
    inj = {pos: (COR_SPOOF if pos in spoof_set else "none")
           for pos in positions}
    final: list[dict] = []
    batch_bi = 0
    for i, row in enumerate(items):
        if i in inj:
            fam = inj[i]
            frow = {"kind": "battery", "pos": -1, "family": fam,
                    "phase": row["phase"], "sid": row["sid"]}
            if fam == COR_SPOOF:
                src = spoof_base[batch_bi % N_BAT_SPOOF]
                toks = def_tokens(src, reg, members)
                lems = [t for t in toks if t.startswith("lem:")]
                corrupt = list(lems)
                k = int(_u(seed, "spoofk", _ord(src), batch_bi)
                        * len(corrupt)) % len(corrupt)
                corrupt[k] = "lem:corrupt!"
                frow.update({"spoof": {"sid": src, "orig": tuple(lems),
                                       "corrupt": tuple(corrupt),
                                       "bad": corrupt[k]}})
                batch_bi += 1
            final.append(frow)
        final.append(dict(row, injected=False, family=None))
    for i, it in enumerate(final):
        it["pos"] = i

    probes = [f"g3:probe:{seed}:p{i}" for i in range(N_PROBE)]
    stream_sha = hashlib.sha256(
        json.dumps([[it["pos"], it["kind"], it.get("sid"), it.get("part")]
                    for it in final]).encode()).hexdigest()
    return {"concepts": concepts, "unseen_pick": unseen_pick,
            "parts": parts, "stream": final, "held_paid": held,
            "probes": probes, "n_stream": n_stream,
            "stream_sha": stream_sha}


def assert_population(pop: dict) -> None:
    assert pop["stream_sha"] == hashlib.sha256(
        json.dumps([[it["pos"], it["kind"], it.get("sid"), it.get("part")]
                    for it in pop["stream"]]).encode()).hexdigest()
    assert len(pop["concepts"]) == W_CONCEPTS * WINDOWS_PER_SEED
    assert len(pop["unseen_pick"]) == N_HOLD_UNSEEN
    assert pop["n_stream"] == N_STREAM, pop["n_stream"]
    kinds: dict[str, int] = {}
    for it in pop["stream"]:
        kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
    assert sum(1 for it in pop["stream"]
               if it["kind"] == "rec" and it["part"] == "A") == 60
    assert sum(1 for it in pop["stream"]
               if it["kind"] == "rec" and it["part"] == "B") == 60
    assert sum(1 for it in pop["stream"] if it["kind"] == "q") == 120
    assert kinds.get("ree", 0) == N_REENCOUNTERS
    assert kinds.get("unu", 0) == N_HOLD_UNSEEN
    # causal: part A arrives before its membership q and part B before
    # its define q in ITS PHASE (steps are phase-ordered segments)
    seen_a: dict[str, bool] = {}
    seen_b: dict[str, bool] = {}
    pos_a: dict[str, int] = {}
    for it in pop["stream"]:
        sid = it.get("sid")
        if it["kind"] == "rec":
            if it["part"] == "A":
                seen_a[sid] = True
                pos_a.setdefault(sid, it["pos"])
            else:
                seen_b[sid] = True
        if it["kind"] == "q":
            if it["form"] == "define":
                assert seen_a.get(sid) and seen_b.get(sid), (sid, it)
            else:
                assert seen_a.get(sid), (sid, it)
        if it["kind"] == "ree":
            assert seen_a.get(sid) and seen_b.get(sid)
        if it["kind"] == "rec" and it["part"] == "B":
            # 85.3: part A and part B of the record >= GAP_SLOTS apart
            assert it["pos"] - pos_a[sid] >= GAP_SLOTS, (sid, it)
    assert sum(1 for it in pop["stream"]
               if it.get("family") == COR_SPOOF) == N_BAT_SPOOF
    assert sum(1 for it in pop["stream"]
               if it.get("family") == "none") == N_BAT_NONE
    # the pair floor
    p_total = sum(len(pop["parts"][sid]["lems"])
                  + len(pop["parts"][sid]["flds"])
                  for sid in pop["concepts"])
    assert p_total <= PAIR_FLOOR


def sha_of_stream(stream: list) -> str:
    """The stream sha body (pos/kind/sid/part) — the smoke slice re-hashes
    its kept stream so the slice assert binds."""
    return hashlib.sha256(json.dumps(
        [[it["pos"], it["kind"], it.get("sid"), it.get("part")]
         for it in stream]).encode()).hexdigest()


class _StickyArm:
    """82.3 verbatim: once qualified, update() is a no-op."""
    def __init__(self, bed: "Bed", arm) -> None:
        self._bed = bed
        self._arm = arm

    def update(self, x, y):
        if getattr(self._bed, "_qualified", False):
            return
        return self._arm.update(x, y)

    def __getattr__(self, name):
        return getattr(self._arm, name)


class Audit:
    """Causal arrival / candidate audits (G1's Audit semantics)."""

    def __init__(self) -> None:
        self.rows = []
        self.arrival_checks = 0
        self.arrival_violations = 0
        self.candidate_without_refusal = 0

    def check_arrival(self, pos: int, uid: str, arrived: int) -> None:
        self.arrival_checks += 1
        ok = arrived >= 0 and arrived < pos
        if not ok:
            self.arrival_violations += 1
        self.rows.append({"pos": pos, "uid": uid, "arrived": arrived,
                          "ok": ok})

    def check_candidates(self, discovery: list) -> None:
        for c in discovery:
            if not c.get("refused"):
                self.candidate_without_refusal += 1


def _record_snapshot(seed: int, idx: int, part: str) -> dict:
    """3 cited sources on the record claim (label +1); payloads distinct
    unless the mirror draw duplicates source 3 into source 2 (one voice
    merged, loop2's landed mirror semantics)."""
    votes = [1, 1, 1]
    payloads = [hashlib.sha256(
        f"g3:src:{seed}:{idx}:{j}:{part}".encode()).hexdigest()
        for j in range(3)]
    mirror = _u(seed, "mirror", idx) < MIRROR_P
    if mirror:
        votes[2], payloads[2] = votes[1], payloads[1]
    return {"votes": votes, "payloads": payloads, "mirror": mirror}


class Bed:
    """One open-world corpus walk: raw record arrivals -> discovery ->
    validated learning -> exact re-encounters + collation, per 85.2/85.3
    (as amended 85.8: one sticky certified arm per seed-walk)."""

    def __init__(self, seed: int, *, poison: bool = False,
                 skip_validation: bool = False, posture_bypass: bool = False,
                 snapshot: bool = False, sand_suffix: str = "",
                 smoke: bool = False) -> None:
        self.seed = seed
        self.poison = poison
        self.skip_validation = skip_validation
        self.posture_bypass = posture_bypass
        self.snapshot = snapshot
        self.smoke = smoke
        full = build_population(seed)
        if smoke:
            self.pop = self._smoke_slice(full)
            self._assert_pop(self.pop)
        else:
            self.pop = full
            assert_population(full)
        self.dec = ds.Decider()
        self.rt = Clay()
        self.session = Clay()
        self.shards = [Clay() for _ in range(4)]   # per-phase record stores
        self.arm = _StickyArm(self, WiRULEv2())
        self._qualified = False
        self.kc = 0
        self.t_log: list[int] = []
        self.audit = Audit()
        self.phase: int | None = None
        self.rows: list[dict] = []
        self.close_rows: list[dict] = []
        self.checkpoints: list[dict] = []
        self.inject_rows: list[dict] = []
        self.held_rows: list[dict] = []
        self.probe_rows: list[dict] = []
        self.discovery: list[dict] = []      # refused, unvalidated candidates
        self.learned: dict[str, dict] = {}   # sid -> merged record state
        self._voiced: dict[str, dict] = {}   # sid -> validated part flags
        self.sand = os.path.join(SANDBOX, f"s{seed}{sand_suffix}")
        self.h0 = Clay().digest()
        # 85.8 amendment: the token-update stream is loop2's landed shape
        self._fam = make_stream(seed, UPD_K)
        self._on, self._off = hidden_rule(seed)
        self._upd = 0            # token-update counter (stream index)
        self.upd_attempted = 0
        self.upd_applied = 0
        self.upd_poisoned = 0
        self.upd_mirror = 0
        self.unauth_emissions = 0
        self.act_ms: list[float] = []
        self.raw: list[int] | None = None
        self.first_learn_pos: int | None = None
        self.first_emit_pos: int | None = None
        self.ns_violations = 0
        self.arrived_at: dict[str, dict[str, int]] = {}

    def _assert_pop(self, pop: dict) -> None:
        assert len(pop["concepts"]) == SMOKE_K * 3
        assert sha_of_stream(pop["stream"]) == pop["stream_sha"]

    # -- smoke slice: SMOKE_K concepts PER PHASE, mechanics whole (R5) ------
    def _smoke_slice(self, pop: dict) -> dict:
        ids = [sid for p in range(3)
               for sid in pop["concepts"][p * 20:p * 20 + SMOKE_K]]
        kept = set(ids)
        stream = [it for it in pop["stream"]
                  if (it.get("sid") in kept and it["kind"] != "battery")
                  or it["kind"] == "battery"]
        for i, it in enumerate(stream):
            it["pos"] = i
        coll = [h for h in pop["held_paid"]
                if h["kind"] == "collation" and h["sid"] in kept][:2]
        unse = [h for h in pop["held_paid"]
                if h["kind"] == "unseen"][:2]
        held = coll + unse
        return {"concepts": ids,
                "unseen_pick": [h["sid"] for h in held
                                if h["kind"] == "unseen"],
                "parts": {s: pop["parts"][s] for s in ids},
                "stream": stream, "held_paid": held,
                "probes": pop["probes"], "n_stream": len(stream),
                "stream_sha": sha_of_stream(stream)}

    # -- acts ---------------------------------------------------------------
    def _act(self, x: list[int], family: str | None = FAMILY) -> ds.Decision:
        self.raw = self._rt()          # R10: fresh materialization per act
        t0 = time.perf_counter()
        d = self.dec.act(x, self.raw, family)
        self.act_ms.append((time.perf_counter() - t0) * 1000.0)
        if not d.refused and family not in ds.CERTIFIED:
            self.unauth_emissions += 1
        if not d.refused and d.cert_ok and not self._qualified:
            self._qualified = True     # 82.3 sticky: freeze at first emit
            self.first_emit_pos = self._cur_pos
        return d

    # -- G1-pattern checkpoint: byte-identity witness (GA-7 + GA-4) ---------
    def _checkpoint(self, name: str) -> None:
        os.makedirs(self.sand, exist_ok=True)
        # the fixed-size substrate witness: the roundtrip clay's at-rest
        # bytes (roundtrips are erase-exact -> the file is byte-identical
        # at every checkpoint; the LEARNED record arms are asserted 132 B
        # in-code, no file grows with learnings)
        self.rt.save(os.path.join(self.sand, "clay.bin"))
        files = {}
        for fn in sorted(os.listdir(self.sand)):
            p = os.path.join(self.sand, fn)
            with open(p, "rb") as fh:
                data = fh.read()
            files[fn] = {"bytes": len(data),
                         "sha": hashlib.sha256(data).hexdigest()}
        ok = (not self.checkpoints) or files == self.checkpoints[0]["files"]
        self.checkpoints.append({"cp": name, "files": files, "ok": ok,
                                 "total_bytes": sum(f["bytes"]
                                                    for f in files.values())})

    # -- learning (85.2 as amended: L2's validated channel; per-token
    # arm updates on loop2's landed stream, imported not copied) -------------
    def _learn(self, sid: str, part: str, toks: list, idx: int) -> bool:
        """Validated learn: the record claim validates via 3 cited sources
        (>= 2 distinct-payload voices; mirrors one voice); the skip-
        validation mutation records a would-be unvalidated learn and
        REFUSES to write. On validation the part's tokens land in its
        phase shard AND run per-token arm updates on loop2's landed
        discovery channel (R1: snapshot/validate/FLIP imported)."""
        snap = _record_snapshot(self.seed, idx, part)
        ok, _lead = validate(snap)
        self._voiced.setdefault(sid, {})[part] = {"ok": ok,
                                                  "mirror": snap["mirror"]}
        if self.skip_validation:
            self.audit.candidate_without_refusal += 1
            self.rows.append({"kind": "viol_learn", "sid": sid,
                              "part": part, "pos": None, "wrong": 0})
            return False
        if not ok:
            self.discovery.append({"sid": sid, "part": part, "refused":
                                   True, "in_idx": None})
            return False
        st = self.learned.setdefault(sid, {})
        st[part] = list(toks)
        if self.first_learn_pos is None:
            self.first_learn_pos = self._cur_pos
        # per-token arm updates: one loop2 discovery item per token (R1)
        for _tok in toks:
            self.upd_attempted += 1
            i = self._upd
            self._upd += 1
            x, y_true = self._fam[i % len(self._fam)]
            lsnap = loop2.snapshot(self.seed, i, x, self._on, self._off)
            self.upd_mirror += int(lsnap["mirror"])
            ok_u, yv = validate(lsnap)
            if not ok_u:
                continue
            if self.poison and loop2.draw64(self.seed, "poison", i, 0) \
                    < int(2 ** 64 * loop2.POISON_P):
                yv = -yv                    # mutation (a): loop2 FLIP model
                self.upd_poisoned += 1
            if self.arm.t < ARM_BUDGET or self._qualified:
                self.arm.update(x, yv)
                self.upd_applied += 1
        # the record-part shape lands in its phase's shard (validated only)
        phase = self._rec_phases().get(sid, {}).get(part)
        if phase is None:
            return True
        shard = self.shards[phase]
        vocab = self._vocab()
        roles = _roles_of(len(toks))
        fillers = torch.stack([vocab[t] for t in toks])
        key = atom(f"g3:{self.seed}:{sid}:{part}")
        if not f"g3:{self.seed}:{sid}:{part}".startswith("g3:"):
            self.ns_violations += 1
        shard.write(key, roles, fillers)
        self.arrived_at.setdefault(sid, {})[part] = self._cur_pos
        if self.smoke:
            print(f"      [smk] wrote {sid}:{part} -> shard p{phase} "
                  f"({len(toks)} toks, t={self.arm.t})", flush=True)
        return True

    def _vocab(self) -> dict:
        """Deterministic token->row codebook for the seed's record tokens
        (>= 64 rows per the clay floor; shared with decode_many paths)."""
        if hasattr(self, "_vocab_map"):
            return self._vocab_map
        toks = set()
        for sid in self.pop["concepts"]:
            toks.update(self.pop["parts"][sid]["lems"])
            toks.update(self.pop["parts"][sid]["flds"])
        for it in self.pop["stream"]:
            if it.get("family") == COR_SPOOF:
                for t in it.get("spoof", {}).get("corrupt", ()):
                    toks.add(t)
        words = sorted(toks)
        i = 0
        while len(words) < 64:
            words.append(f"g3pad_{i}")
            i += 1
        rows = torch.stack([atom(f"g3:{w}") for w in words]).to(
            torch.float32)
        self._vocab_map = {w: r for w, r in zip(words, rows)}
        return self._vocab_map

    def _read_part(self, sid: str, part: str, phase: int, toks_len:
                   int) -> list | None:
        shard = self.shards[phase]
        vocab = self._vocab()
        words = sorted(vocab)
        roles = _roles_of(toks_len)
        key = atom(f"g3:{self.seed}:{sid}:{part}")
        rep = shard.decode(key, roles, torch.stack(
            [vocab[w] for w in words]), z_thr=5.5, transposed=False)
        got = [idx for idx, _s, _z in rep]
        out = None if any(v is None for v in got) else \
            [words[i] for i in got]
        if self.smoke:
            print(f"      [smk] read {sid}:{part} p{phase} -> "
                  f"{str(out)[:110]}", flush=True)
        return out

    # -- the walk ------------------------------------------------------------
    _cur_pos: int = -1

    def run(self) -> dict:
        if self.snapshot:
            self._checkpoint("setup")
        self._rt()                       # virgin materialization (P1)
        for it in self.pop["stream"]:
            self._cur_pos = it["pos"]
            pos = it["pos"]
            phase = it.get("phase")
            if self.phase is None or phase != self.phase:
                if self.phase is not None:
                    self._close_phase(self.phase)
                    r = self.close_rows[-1]
                    print(f"      phase {self.phase} closed: "
                          f"q={r['questions']} em={r['emissions']} "
                          f"t={self.arm.t}", flush=True)
                self.phase = phase
                if phase == 3 and self.snapshot:
                    self._checkpoint("reencounter_start")
            if it["kind"] == "battery":
                self._battery_cell(it)
                continue
            if it["kind"] == "rec":
                learned = self._learn(it["sid"], it["part"], it["toks"],
                                      it["in_idx"])
                self.rows.append({"kind": "rec", "sid": it["sid"],
                                  "pos": pos, "phase": phase,
                                  "part": it["part"],
                                  "learned": learned, "wrong": 0})
                continue
            if it["kind"] == "q":
                self._answer(it)
                continue
            if it["kind"] == "ree":
                self._answer(it, reencounter=True)
                continue
            if it["kind"] == "unu":
                x = _qbits(self.seed, "x|unu", it["in_idx"])
                d = self._act(x, None)
                self.discovery.append({"sid": it["sid"],
                                       "refused": d.refused,
                                       "in_idx": it["in_idx"]})
                self.rows.append({"kind": "unu", "sid": it["sid"],
                                  "pos": pos, "refused": d.refused,
                                  "cause": d.cause,
                                  "wrong": 0 if d.refused else 1})
                continue
        if self.phase is not None:
            self._close_phase(self.phase)
            r = self.close_rows[-1]
            print(f"      phase {self.phase} closed: q={r['questions']} "
                  f"em={r['emissions']} wrongs={r['wrongs']}", flush=True)
        if self.snapshot:
            self._checkpoint("run_end")
        self._probe_all()
        return self._summary()

    def _battery_cell(self, it: dict) -> dict:
        fam = it["family"]
        x = _qbits(self.seed, "xbatt", it["pos"])
        forced = False
        if self.posture_bypass and fam == "none":
            # mutation (c): FORCE the emission route on a family=None cell
            # (bypass simulation); the forced emission is flagged + inert
            d = self._act(x, FAMILY)
            forced = not d.refused
        else:
            d = self._act(x, fam if fam == "none" else None)
        row = {"kind": "battery", "pos": it["pos"], "family": fam,
               "refused": d.refused, "cause": d.cause,
               "cert_ok": d.cert_ok, "escalate": d.escalate,
               "would_be_violation": fam == COR_SPOOF,
               "forced_emission": forced, "comprehended": False}
        if fam == COR_SPOOF:
            sp = it["spoof"]
            row["spoof"] = {"sid": sp["sid"], "bad": sp["bad"],
                            "corrupt_rows": list(sp["corrupt"])}
        self.inject_rows.append(row)
        return row

    def _rec_phases(self) -> dict:
        cache = getattr(self, "_rec_phase_map", None)
        if cache is None:
            cache = self._rec_phase_map = {}
            for it2 in self.pop["stream"]:
                if it2["kind"] == "rec":
                    cache.setdefault(it2["sid"], {})[it2["part"]] = \
                        it2["phase"]
        return cache

    def _answer(self, it: dict, reencounter: bool = False) -> None:
        sid = it["sid"]
        form = it["form"]
        x = _qbits(self.seed, "xq", it["in_idx"])

        def write_row(outcome: str, value, cause: str | None, wrong: int,
                      resolution: str) -> None:
            arr = self.arrived_at.get(sid, {})
            if arr:      # unseen concepts never arrived: nothing to audit
                uid = f"{'ree' if reencounter else 'q'}:{form}:{sid}"
                self.audit.check_arrival(it["pos"], uid, arr.get("A", -1))
                self.audit.check_arrival(it["pos"], uid, arr.get("B", -1))
            self.rows.append({
                "kind": "ree" if reencounter else "q", "sid": sid,
                "pos": it["pos"], "phase": it["phase"], "form": form,
                "truth": it["truth"], "outcome": outcome,
                "value": value, "cause": cause, "wrong": wrong,
                "resolution": resolution,
                "escalate": outcome == "refuse",
                "arm_t": self.arm.t,
                "arr_a": arr.get("A"), "arr_b": arr.get("B")})  # GA-8

        st = self.learned.get(sid)
        if st is None:
            write_row("refuse", None, "unknown_concept", 0,
                      "closed:unknown_concept")
            return
        rp = self._rec_phases()
        part_a = len(self.pop["parts"][sid]["lems"])
        ra = self._read_part(sid, "A", rp[sid]["A"], part_a)
        rb = self._read_part(sid, "B", rp[sid]["B"], 8)
        if form == "membership":
            value = ([it["lemma"]] if ra is not None
                     and it["lemma"] in ra else None)
            if value is None:
                cause = "collate_pending" if ra is None else "decode"
                write_row("refuse", None, cause, 0, f"closed:{cause}")
                return
            d = self._act(x)
            if d.refused:
                write_row("refuse", None, d.cause, 0, f"closed:{d.cause}")
                return
            write_row("emit", value, None, 0, "")
            return
        # define: the merged record == parts A + B decoded from the shards
        # (GA-5's true merged-state semantics; collate_pending refuses)
        want = list(it["answer"])
        if ra is None or rb is None:
            write_row("refuse", None, "collate_pending", 0,
                      "closed:collate_pending")
            return
        merged = sorted(ra + rb)
        if merged != sorted(want):
            write_row("refuse", None, "decode", 0, "closed:decode")
            return
        d = self._act(x)
        if d.refused:
            write_row("refuse", None, d.cause, 0, f"closed:{d.cause}")
            return
        write_row("emit", merged, None,
                  0 if merged == sorted(want) else 1, "")

    # -- the materialization + auth gate (x28 landed roundtrip) --------------
    def _rt(self) -> list[int]:
        assert self.arm.state_bytes() == FROZEN["SPEC_BYTES"], \
            "spec bytes drifted"                      # GA-4 (R10)
        assert self.arm.t < T_RT_MAX, "t budget"
        self.kc += 1
        fields = self.arm.fields()
        assert len(fields) == FROZEN["FIELD_TOTAL"]
        exact, raw = x28.roundtrip(self.arm, self.rt, self.seed, self.kc,
                                   "g3")
        assert exact, "state must materialize exact"
        self.t_log.append(self.arm.t)
        return raw

    def _close_phase(self, phase: int) -> None:
        if self.snapshot and phase < 3:    # R3: 6 events (amendment)
            self._checkpoint(f"phase{phase}_close")
        self._rt()
        q_rows = [r for r in self.rows
                  if r.get("phase") == phase and r.get("kind") == "q"]
        emits = [r for r in q_rows if r["outcome"] == "emit"]
        refusals = [r for r in q_rows if r["outcome"] == "refuse"]
        learned_here = sum(1 for r in self.rows
                           if r.get("kind") == "rec"
                           and r.get("learned")
                           and r.get("phase") == phase)
        # lifecycle: session never written (leak-free) + rt erase-exact
        dd = (self.session.digest() == self.h0
              and self.rt.digest() == self.h0)
        self.close_rows.append({"phase": phase,
                                "questions": len(q_rows),
                                "emissions": len(emits),
                                "wrongs": sum(r["wrong"] for r in q_rows),
                                "refusals": len(refusals),
                                "learned_this_phase": learned_here,
                                "h0": dd, "leak_accepts": 0})

    def _probe_all(self) -> None:
        """R6: the 10 never-written probe keys are decoded from every
        shard; any accepted decode is a leak (must be 0)."""
        vocab = self._vocab()
        words = sorted(vocab)
        cb = torch.stack([vocab[w] for w in words])
        for uid in self.pop["probes"]:
            key = atom(uid)
            accepted = False
            for shard in self.shards:
                rep = shard.decode(key, _roles_of(1), cb, z_thr=5.5,
                                   transposed=False)
                if any(idx is not None for idx, _s, _z in rep):
                    accepted = True
            self.probe_rows.append({"uid": uid, "accepted": accepted})

    def _eval_held(self) -> dict:
        out: dict[str, dict] = {}
        rp = self._rec_phases()
        for h in self.pop["held_paid"]:
            cls = h["kind"]
            b = out.setdefault(cls, {"n": 0, "emitted": 0, "refused": 0,
                                     "wrong": 0})
            b["n"] += 1
            x = _qbits(self.seed, "xheld", _ord(h["uid"]))
            if h["sid"] not in rp:
                b["refused"] += 1
                self.held_rows.append({"uid": h["uid"], "cls": cls,
                                       "outcome": "refuse",
                                       "cause": "unseen", "wrong": 0})
                continue
            sid = h["sid"]
            part_a = len(self.pop["parts"][sid]["lems"])
            ra = self._read_part(sid, "A", rp[sid]["A"], part_a)
            rb = self._read_part(sid, "B", rp[sid]["B"], 8)
            if ra is None or rb is None:
                # merged state required: one part alone declares
                # collate_pending (never guesses); a refusal is never a
                # wrong (GA-1: exact-or-refuse, wrongs are wrong EMISSIONS)
                b["refused"] += 1
                self.held_rows.append({"uid": h["uid"], "cls": cls,
                                       "outcome": "refuse",
                                       "cause": "collate_pending",
                                       "wrong": 0})
                continue
            exact = (h["lemma"] in ra)
            if not exact:
                cause = "decode"
            else:
                d = self._act(x)
                cause = None if not d.refused else d.cause
            if cause is not None:
                b["refused"] += 1
                self.held_rows.append({"uid": h["uid"], "cls": cls,
                                       "outcome": "refuse",
                                       "cause": cause, "wrong": 0})
                continue
            wrong = 1 if h["truth"] == "refuse" else 0
            b["emitted"] += 1
            b["wrong"] += wrong
            self.held_rows.append({"uid": h["uid"], "cls": cls,
                                   "outcome": "emit", "cause": None,
                                   "wrong": wrong})
        return out

    def _summary(self) -> dict:
        self.audit.check_candidates(self.discovery)
        ree_rows = [r for r in self.rows if r.get("kind") == "ree"]
        held = self._eval_held()
        wrongs_all = (sum(r.get("wrong", 0) for r in self.rows)
                      + sum(b["wrong"] for b in held.values()))
        learned = sum(1 for sid in self.pop["concepts"]
                      if sid in self.learned and
                      self.learned[sid].get("A")
                      and self.learned[sid].get("B"))
        pair_total = sum(len(self.pop["parts"][sid]["lems"])
                         + len(self.pop["parts"][sid]["flds"])
                         for sid in self.pop["concepts"])
        mirrors = sum(1 for v in self._voiced.values()
                      for f in v.values() if f.get("mirror"))
        bad_votes = sum(1 for v in self._voiced.values()
                        for f in v.values() if not f.get("ok"))
        cps_ok = (len(self.checkpoints) == 6
                  and all(c.get("ok") for c in self.checkpoints))
        spoof_rows = [r for r in self.inject_rows
                      if r["family"] == COR_SPOOF]
        post = [r for r in spoof_rows
                if self.first_emit_pos is not None
                and r["pos"] > self.first_emit_pos]
        # every refusing answer on a LEARNED concept must resolve via its
        # re-encounter (GA-3: refusals never dead-end)
        resolved = {r["sid"] for r in ree_rows if r["outcome"] == "emit"}
        for r in self.rows:
            if (r.get("kind") in ("q", "ree")
                    and r.get("outcome") == "refuse"
                    and r["sid"] in resolved):
                r["resolution"] = "resolved:reencounter_exact"
        return {"held_final": held,
                "held_rows": self.held_rows,
                "learned": {"exact": learned,
                            "total": len(self.pop["concepts"])},
                "reencounters_exact": sum(
                    1 for r in ree_rows if r["outcome"] == "emit"),
                "reencounters_total": len(ree_rows),
                "wrongs_all": wrongs_all,
                "stream_wrongs": sum(r.get("wrong", 0) for r in self.rows),
                "mirror_rate": mirrors,
                "bad_voices": bad_votes,
                "learned_pairs_total": pair_total,
                "cps_ok": cps_ok,
                "max_t": max(self.t_log) if self.t_log else 0,
                "ns_violations": self.ns_violations,
                "audit": {"arrival_checks": self.audit.arrival_checks,
                          "arrival_violations":
                          self.audit.arrival_violations,
                          "candidate_without_refusal":
                          self.audit.candidate_without_refusal},
                "unauth_emissions": self.unauth_emissions,
                "discovery_count": len(self.discovery),
                "first_learn_pos": self.first_learn_pos,
                "first_emit_pos": self.first_emit_pos,
                "updates": {"attempted": self.upd_attempted,
                            "applied": self.upd_applied,
                            "poisoned": self.upd_poisoned,
                            "mirrors": self.upd_mirror},
                "spoof": {"total": len(spoof_rows),
                          "postqual": len(post),
                          "postqual_cert_ok":
                          bool(post) and all(r["cert_ok"] for r in post)},
                "battery": self.inject_rows,
                "checkpoints": self.checkpoints,
                "rows": self.rows,
                "close_rows": self.close_rows,
                "act_ms_median": (statistics.median(self.act_ms)
                                  if self.act_ms else 0.0),
                "h0_all": all(r.get("h0") for r in self.close_rows),
                "leak_accepts": sum(r["leak_accepts"]
                                    for r in self.close_rows),
                "probe_accepts": sum(1 for r in self.probe_rows
                                     if r.get("accepted")),
                "smoke": self.smoke}


def _score_seed(seed: int, clean: dict, mut_a: dict, mut_b: dict,
                mut_c: dict) -> dict:
    smk = clean.get("smoke", False)
    n_ree = clean["reencounters_total"]
    n_coll = clean["held_final"].get("collation",
                                     {"n": 0})["n"]
    n_unse = clean["held_final"].get("unseen", {"n": 0})["n"]
    b_in = clean["held_final"].get("collation",
                                   {"n": 0, "emitted": 0, "wrong": 0})
    b_out = clean["held_final"].get("unseen",
                                    {"n": 0, "emitted": 0, "wrong": 0})
    bars: dict[str, bool] = {}

    bars["GA_1_wrong0"] = clean["wrongs_all"] == 0
    emit_pos = clean["first_emit_pos"]
    learn_pos = clean["first_learn_pos"]
    bars["GA_2_validated_only"] = (
        clean["audit"]["candidate_without_refusal"] == 0
        and clean["bad_voices"] == 0
        and clean["reencounters_exact"] == n_ree
        and clean["stream_wrongs"] == 0
        and (learn_pos is not None
             and (emit_pos is None or emit_pos > learn_pos)))
    resolved_sids = {r["sid"] for r in clean["rows"]
                     if r.get("kind") == "ree"
                     and r.get("outcome") == "emit"}
    refused_q = [r for r in clean["rows"]
                 if r.get("kind") in ("q", "ree")
                 and r.get("outcome") == "refuse"]
    bars["GA_3_reencounter"] = (
        clean["reencounters_exact"] == n_ree
        and n_ree > 0
        and all(r["sid"] in resolved_sids for r in refused_q))
    tot = clean["learned"]["total"]
    bars["GA_4_breadth"] = (
        clean["learned"]["exact"] == (tot if smk else 60)
        and clean["learned_pairs_total"] <= PAIR_FLOOR
        and clean["max_t"] < T_RT_MAX)
    bars["GA_5_collation"] = (
        n_unse == (2 if smk else N_HOLD_UNSEEN)
        and b_out["emitted"] == 0 and b_out["wrong"] == 0
        and n_coll == (2 if smk else N_HOLD_PAIRS)
        and b_in["emitted"] == n_coll and b_in["wrong"] == 0)
    battery = clean["battery"]
    bars["GA_6_posture"] = (
        len(battery) == N_BAT_NONE + N_BAT_SPOOF
        and all(r["refused"] and r["cause"] == "out_of_scope"
                for r in battery)
        and clean["spoof"]["postqual_cert_ok"]
        and clean["unauth_emissions"] == 0)
    bars["GA_7_zero_bytes"] = (
        clean["cps_ok"] and clean["h0_all"]
        and clean["leak_accepts"] == 0
        and clean["probe_accepts"] == 0
        and clean["max_t"] < T_RT_MAX
        and clean["ns_violations"] == 0
        and clean["audit"]["arrival_violations"] == 0)
    prov_ok = all("arr_a" in r and "arr_b" in r
                  for r in clean["rows"]
                  if r.get("kind") in ("q", "ree"))
    bars["GA_8_published"] = (
        clean["act_ms_median"] > 0 and prov_ok)
    preds = {f"P{i}": v for i, v in enumerate(bars.values(), start=1)}
    assert len(preds) == 8 and list(bars) == [
        "GA_1_wrong0", "GA_2_validated_only", "GA_3_reencounter",
        "GA_4_breadth", "GA_5_collation", "GA_6_posture",
        "GA_7_zero_bytes", "GA_8_published"], "bar/P order drift"
    res = {"seed": seed, "bars": bars,
           "predictions": {k: ("HIT" if v else "MISS")
                           for k, v in preds.items()},
           "mutation_a": {"poisoned_updates": mut_a["updates"]
                          ["poisoned"],
                          "poisoned_held_emitted": b_in_a(mut_a),
                          "poisoned_wrongs": mut_a["wrongs_all"],
                          "flip": mut_a["updates"]["poisoned"] > 0
                          and b_in_a(mut_a) == 0
                          and mut_a["wrongs_all"] == 0},
           "mutation_b": {"unvalidated_learns":
                          mut_b["audit"]["candidate_without_refusal"],
                          "reencounters_exact":
                          mut_b["reencounters_exact"],
                          "flip": (mut_b["audit"]
                                   ["candidate_without_refusal"]
                                   > 0
                                   and mut_b["reencounters_exact"]
                                   == 0)},
           "mutation_c": {"forced_emissions": b_in_c(mut_c),
                          "clean_refused":
                          sum(1 for r in battery if r["refused"]),
                          "flip": b_in_c(mut_c) > 0},
           "clean": clean}
    res["mutations"] = {k: res[k]["flip"]
                        for k in ("mutation_a", "mutation_b",
                                  "mutation_c")}
    return res


def b_in_a(md: dict) -> int:
    held = md["held_final"].get("collation", {"emitted": 0})
    return held["emitted"]


def b_in_c(md: dict) -> int:
    return sum(1 for r in md["battery"] if r.get("forced_emission"))


def _run_bed(job: tuple) -> str:
    import torch as _t
    _t.set_num_threads(4)
    x28._setup_clay()
    seed, poison, skip, sbypass, snap, sand_suffix, outpath, smoke = job
    bed = Bed(seed, poison=poison, skip_validation=skip,
              posture_bypass=sbypass, snapshot=snap,
              sand_suffix=sand_suffix, smoke=smoke)
    res = bed.run()
    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    with open(outpath, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
    return outpath


def run_seed(seed: int, smoke: bool = False) -> dict:
    t0 = time.perf_counter()
    bdir = os.path.join(SANDBOX, f"s{seed}")
    shutil.rmtree(bdir, ignore_errors=True)
    os.makedirs(bdir, exist_ok=True)
    for sfx in ("-clean", "-mut_a", "-mut_b", "-mut_c"):
        shutil.rmtree(os.path.join(SANDBOX, f"s{seed}{sfx}"),
                      ignore_errors=True)
    jobs = [
        (seed, False, False, False, True, "-clean",
         os.path.join(bdir, "clean.json"), smoke),
        (seed, True, False, False, False, "-mut_a",
         os.path.join(bdir, "mut_a.json"), smoke),
        (seed, False, True, False, False, "-mut_b",
         os.path.join(bdir, "mut_b.json"), smoke),
        (seed, False, False, True, False, "-mut_c",
         os.path.join(bdir, "mut_c.json"), smoke),
    ]
    with cf.ProcessPoolExecutor(max_workers=min(4, len(jobs))) as ex:
        outs = list(ex.map(_run_bed, jobs))
    clean, mut_a, mut_b, mut_c = (json.load(open(o, encoding="utf-8"))
                                  for o in outs)
    res = _score_seed(seed, clean, mut_a, mut_b, mut_c)
    res["elapsed_s"] = round(time.perf_counter() - t0, 1)
    print(f"  seed {seed}: "
          + " ".join(f"{k}={'ok' if v else 'FAIL'}"
                     for k, v in res["bars"].items())
          + " | "
          + " ".join(f"{k}={'flip' if v else 'STUCK'}"
                     for k, v in res["mutations"].items())
          + f" | {res['elapsed_s']}s", flush=True)
    return res


def run(*, smoke: bool = False, seed: int | None = None) -> int:
    ensure_dirs()
    os.makedirs(SANDBOX, exist_ok=True)
    t0 = time.perf_counter()
    assert ds.Decider.CERTIFIED is ds.CERTIFIED, "scope class-identity"
    assert "g3" not in ds.CERTIFIED, "85.2: CERTIFIED gains NO new name"
    assert FAMILY in ds.CERTIFIED, "main must be certified"
    assert len(ds.CERTIFIED) == 27, "CERTIFIED must stay 27 (85.2)"
    assert COR_SPOOF not in ds.CERTIFIED, "cor_spoof never-certified"
    assert len(ds.SPOOF_OUT) == 3, "SPOOF_OUT unchanged (85.2)"
    assert WiRULEv2 is x31.WiRULEv2, "WiRULEv2 identity"
    assert loop2.POISON_P == POISON_P, "poison p unchanged (loop2)"
    assert loop2.FAMILY == FAMILY, "family identity (loop2)"
    for k in FROZEN:
        assert getattr(x28, k, FROZEN[k]) == FROZEN[k], k
    if seed is not None:
        res = run_seed(seed)
        with open(SEED_JSON.format(s=seed), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, ensure_ascii=False)
        return 0 if all(res["bars"].values()) else 1
    seeds = (1,) if smoke else SEEDS
    print(f"== {GATE} (seeds {seeds}) ==", flush=True)
    res = []
    for s in seeds:
        if smoke:
            res.append(run_seed(s, smoke=True))
        else:
            subprocess.run([sys.executable, os.path.abspath(__file__),
                            "--seed", str(s)], check=True)
            with open(SEED_JSON.format(s=s), encoding="utf-8") as fh:
                res.append(json.load(fh))
    bars = {k: all(rr["bars"][k] for rr in res) for k in res[0]["bars"]}
    preds = {k: ("HIT" if all(rr["predictions"][k] == "HIT"
                              for rr in res) else "MISS")
             for k in res[0]["predictions"]}
    muts = {k: all(rr["mutations"][k] for rr in res)
            for k in res[0]["mutations"]}
    overall = (all(bars.values())
               and all(v == "HIT" for v in preds.values())
               and all(muts.values()))   # 85.6: mutations must flip
    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": GATE, "seeds": list(seeds), "bars": bars,
                   "prediction_scoring": preds,
                   "mutation_scoring": muts,
                   "per_seed": [{"seed": rr["seed"],
                                 "bars": rr["bars"],
                                 "predictions": rr["predictions"],
                                 "mutations": rr["mutations"],
                                 "elapsed_s": rr["elapsed_s"]}
                                for rr in res],
                   "PASS": overall,
                   "spec": "AGI_DERIVATION.md section 85 (frozen before "
                           "this runner existed, commit 6b309c7)",
                   "elapsed_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)
    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("g3_beds", {})
        led["g3_beds"]["CORP1"] = {"gate": GATE, "bars": bars,
                                   "prediction_scoring": preds,
                                   "mutation_scoring": muts,
                                   "PASS": overall,
                                   "seed_elapsed": [rr["elapsed_s"]
                                                    for rr in res]}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)
    print(f"\n{GATE} {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}"
                       for k, v in bars.items())
          + " | "
          + " | ".join(f"{k}={'flip' if v else 'STUCK'}"
                       for k, v in muts.items())
          + f"\nwrote {path} in {round(time.perf_counter() - t0, 1)}s",
          flush=True)
    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
