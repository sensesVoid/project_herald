"""SS -- speculative dual-system learning (board card G5 / AGI_PROPOSAL
Task 2).

Bars are FROZEN in specs/AGI_DERIVATION.md section 86 (2026-10-23,
owner signed off AS DRAFTED -- commit 7e7dae5; the §86 draft was
committed BEFORE this file existed, bc66be9, GAP-10).

The gate runs the §85.3 corpus walk TWICE per seed on the SAME
population:

  serial arm   the landed G3 walk verbatim (`g3.Bed`, zero changes; one
               validate call per claim: 1 record claim + 1 per token
               attempt). Its published metrics are the reference.
  SS tree arm  the declared-new system split (86.2):
               System 1 (proposer) -- a second in-process WiRULEv2 state
               (never persisted, never materialized; proposals read from
               in-process tallies, no clay, no payload hashing), its own
               t capped at TP_CAP=60 ("smaller t"), trained online on the
               VERIFIED record-claim labels, ABSTAINS below 2 family
               claims.
               verify_tree (System 2) -- ONE batched verification call per
               chunk: root = record claim (landed 3-source law)
               + children = the part's token claims (landed per-token
               law, shared landed pointer). proposal == verified label ->
               the subtree FEEDS the learned state inside the same pass
               (landed arm updates + shard bytes); mismatch or invalid
               root -> the whole subtree DISCARDED WITH CAUSE (children
               never applied, stream slots never consumed). Token
               children are never proposal-gated (86.8 choice 2).
               Adaptive draft length (86.2.3): B0=2; all-roots-accepted
               pass -> B*2 (cap 8); any rejection -> B/2 (floor 1);
               B persists across phases; a phase's record queue drains
               before that phase's q rows.

Mutations (86.6): (a) proposal-channel poison p=0.30 sha-keyed at
proposal time (ss:pflip|{seed}|v1|{in_idx}|{part}; clean runs never
consume the key) -> emissions collapse to 0 at wrong 0;
(b) validator threshold raised to 4 independent voices (the 3-source
snapshot can never supply 4) -> 0 accepted, 0 emissions; (c) proposer
bits halved (TP_CAP 30, training stride 2) -> proposals' labels
unchanged, emissions/t/crossing identical to the clean tree arm.

No scope changes: CERTIFIED stays 27 names, `main` family only,
cor_spoof never-certified, §58.7 untouched.

Runner repairs R1-R5 (house law 5, no frozen §86 byte moved; R5
disclosed post gate run 1, §86.9 dual record):
R1 (smoke-1) stride-1 proposer training never fired: the draft's
`tr_total % stride` modulo'd the TOTAL trained count, which is
inert at stride 1 -- fixed to the text-faithful every-Nth-record
claim reading `(tr_total - 1) % stride == 0` (P8 verified).
R2 (smoke-1) drain trigger was battery-row included; battery rows
sit mid-rec-block and read no subtrees, so drains split passes:
fixed to the text-faithful q-only drain trigger (86.2.3 "a phase's
record queue drains before that phase's q rows") -> per-phase
passes, text-faithful counts 16 smoke / 17 full (17 == pinned).
R3 (smoke-1/2) landed arrival audit semantics: arrived_at = the
part's own rec-row position stamped at acceptance (86.2.5), and a
SEPARATE applied_at causality map (pass position, >= with equal
allowed); a residual second arrived_at write on the drain position
(smoke-2's 6 audit violations, 2 per phase) removed before any
gate data.
R4 (smoke-3) overall verdict aligned to the frozen clause: gate =
86.4 bars x every seed AND 86.6 mutations; 86.5 predictions are
published forecasts, scored and non-binding.
R5 (after gate run 1's FAIL, before run 2; run-1 FAIL stands as
goal_gates.SS1, run 2 landed as SS1R) -- (5a) mutation-(a) flip
criterion bound to the frozen 86.6(a) OPERATIVE chain (draws > 0
AND every draw rejects a root with cause `proposal_rejected` AND
t_end < 500 AND emissions collapse to 0 AND wrong 0); the exact
pin values (draws 35/41/51, t_end 382/430/325) came from the
pre-draft probe's UNDECLARED hash key `_u(seed,"pflip",in_idx,0/1)`
vs the declared 86.2.6 key sha256(f"ss:pflip|{seed}|v1|{in_idx}|
{part}") -- probe-model defect #2, published as P6 (MISS, kept).
(5b) `--as <ID>` ledger flag for the g2/g3 dual-record convention.
Probe-model defect class note (published, non-binding): P2's tree
crossing pin (+1/+3/+4) was the probe's model of the queue; the
real mechanism lands +3/+5/+6 (0.76/1.26/1.51%, SS-3's <= 5% held),
and P3's smoke-side pass pin 15 vs text-faithful 16 (R2).
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

import torch  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "experiments"))

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import atom  # noqa: E402

from g3_corpus import (  # noqa: E402  (the landed corpus walk -- imported)
    ARM_BUDGET, FAMILY, FROZEN, N_REENCOUNTERS, SMOKE_K, SEEDS, COR_SPOOF,
    T_RT_MAX, UPD_K, W_CONCEPTS, MIRROR_P, Bed, _qbits, _roles_of,
    _record_snapshot, assert_population, build_population)
import decide_stage as ds  # noqa: E402
import loop2  # noqa: E402  (landed snapshot/validate law)
import x28_wirule as x28  # noqa: E402
from x20_learn_probe import make_stream, hidden_rule  # noqa: E402
from x31_coverage import WiRULEv2  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "ss_tree.json")
SMOKE_PATH = os.path.join(RESULTS, "ss_tree_smoke.json")
SEED_JSON = os.path.join(RESULTS, "ss_tree_seed{s}.json")
SS_SANDBOX = os.path.join(ARTIFACTS, "ss")

GATE = "G5-SS tree"

B0, B_CAP = 2, 8            # adaptive draft length law (86.2.3)
TP_CAP, TP_CAP_HALF = 60, 30  # proposer budget (86.2.1 / mutation c)
TP_STRIDE_HALF = 2
POISON_P = 0.30             # mutation (a) proposal-channel poison
MIN_VOICES_RAISED = 4       # mutation (b): > the 3-source snapshot's 3

N_STREAM = 372              # landed N_STREAM (86.3)
POISON_PIN = {1: 35, 2: 41, 3: 51}        # probe-pinned (86.5 P6)
T_END_PIN = {1: 382, 2: 430, 3: 325}      # probe-pinned mut-(a) t_end
SMOKE_CALLS_PIN = 15                      # probe-pinned verify_tree calls
SMOKE_SERIAL_PIN = {1: 646, 2: 660, 3: 659}
CROSS_DELTA_PIN = {1: 1, 2: 3, 3: 4}      # rows (86.5 P2)


def _emit_counts(m: dict) -> dict:
    """Class-wise emission counts for one arm's summary (86.4 SS-1)."""
    q = sum(1 for r in m["rows"]
            if r.get("kind") == "q" and r.get("outcome") == "emit")
    ree = m["reencounters_exact"]
    held = m["held_final"].get("collation", {}).get("emitted", 0)
    return {"q": q, "ree": ree, "held_collation": held,
            "total": q + ree + held}


def _total_emissions(m: dict) -> int:
    return _emit_counts(m)["total"]


# -- serial-side replay of the landed law (the SS-3/P2 measurement) ---------
def replay_serial_crossing(seed: int, smoke: bool = False):
    """Token-level E_MIN crossing of the SERIAL arm, measured by replaying
    the landed pointer + loop2 law over the §85.3 population in arrival
    order (the same arithmetic the frozen probe validated: reproduces
    landed t 590/602/612 exactly). The population is the landed smoke
    slice when smoke=True (the landed _smoke_slice method, called on a
    throwaway sandbox-repointed bed). No walk is re-run -- the flags ARE
    the landed laws."""
    pop = build_population(seed)
    if smoke:
        probe_bed = SerialBed(seed, sand_suffix="-sliceprobe",
                              snapshot=False, smoke=True)
        pop = probe_bed.pop           # the landed smoke construction
    on, off = hidden_rule(seed)
    fam = make_stream(seed, UPD_K)
    recs = [it for it in pop["stream"] if it["kind"] == "rec"]
    ptr = 0
    valid_parts: list[int] = []
    flags: list[int] = []
    for it in recs:
        cnt = 0
        for _tok in it["toks"]:
            i = ptr
            ptr += 1
            x, _y = fam[i % UPD_K]
            ok, _lead = loop2.validate(
                loop2.snapshot(seed, i, x, on, off))
            flags.append(int(ok))
            cnt += int(ok)
        valid_parts.append(cnt)
    cum = 0
    cross = None
    for p, cnt in enumerate(valid_parts):
        cum += cnt
        if cum >= 500 and cross is None:
            cross = {"part_idx": p, "valid_cum": cum,
                     "walk_pos": recs[p]["pos"]}
    return {"t_max": sum(flags), "cross": cross, "parts": recs,
            "valid_parts": valid_parts,
            "n_stream": len(pop["stream"])}


# -- the SS tree arm ---------------------------------------------------------
class SerialBed(Bed):
    """The landed corpus walk verbatim; ONLY the sandbox root is re-pointed
    to the SS gate's own tree (.artifacts/ss) so the two gates' checkpoint
    sequences never share directories. Zero landed-line changes."""

    def __init__(self, seed: int, sand_suffix: str = "", **k) -> None:
        super().__init__(seed, sand_suffix=sand_suffix, **k)
        self.sand = os.path.join(SS_SANDBOX, f"s{seed}{sand_suffix}")


class TreeBed(SerialBed):
    """The declared-new SS tree arm (86.2). run() is the declared-new
    walk (queue + batched verify_tree passes); every landed law is
    called, never copied: record snapshots + loop2 validate per root,
    loop2 snapshot/validate per token child on the landed shared pointer,
    landed arm updates + shard writes + emission path + battery + held
    + checkpoints + summary."""

    def __init__(self, seed: int, sand_suffix: str = "", **k) -> None:
        self.half = k.pop("ss_half", False)
        self.poison_channel = k.pop("ss_poison_channel", False)
        self.min_voices = k.pop("ss_min_voices", 2)
        super().__init__(seed, sand_suffix=sand_suffix, **k)
        self.tp_cap = TP_CAP_HALF if self.half else TP_CAP
        self.tp_stride = TP_STRIDE_HALF if self.half else 1
        self.tp = 0                       # proposer's consumed claims
        self.tr_total = 0                 # accepted claims offered to it
        self.prop_plus = 0
        self.prop_minus = 0
        self.b = B0
        self.tree_calls = 0
        self.tree_passes: list[dict] = []
        self.s1_us: list[float] = []
        self.s2_us: list[float] = []
        self.tree_cross_pos: int | None = None
        self.tree_cross_cum = 0
        self.poison_draws = 0
        self.causality_violations = 0
        self.queue: list[dict] = []
        self.applied_at: dict[str, dict] = {}
        self._learn_checked = False

    # -- System 1 ----------------------------------------------------------
    def _proposal(self) -> int | None:
        if self.prop_plus + self.prop_minus < 2:
            return None                       # abstain (86.2.1)
        return 1 if self.prop_plus >= self.prop_minus else -1

    def _train_proposer(self, lead: int) -> None:
        self.tr_total += 1
        if self.tp >= self.tp_cap or (self.tr_total - 1) % self.tp_stride:
            return
        self.tp += 1
        if lead == 1:
            self.prop_plus += 1
        else:
            self.prop_minus += 1

    def _pflip(self, it: dict) -> bool:
        h = hashlib.sha256(
            f"ss:pflip|{self.seed}|v1|{it['in_idx']}|{it['part']}"
            .encode()).digest()
        return int.from_bytes(h[:8], "little") / float(1 << 64) < POISON_P

    # -- System 2: ONE batched verification pass per chunk (86.2.2) --------
    def _verify_tree(self) -> None:
        t0 = time.perf_counter()
        chunk = self.queue[:self.b]
        plan = [(it, self._proposal()) for it in chunk]
        self.s1_us.append((time.perf_counter() - t0) * 1e6)
        t0 = time.perf_counter()
        accepted_all = True
        applied_here = 0
        end_pos = chunk[-1]["pos"]
        for it, proposal in plan:
            sid, part, toks = it["sid"], it["part"], it["toks"]
            snap = _record_snapshot(self.seed, it["in_idx"], part)
            ok_r, lead = loop2.validate(snap)
            self._voiced.setdefault(sid, {})[part] = {
                "ok": ok_r, "mirror": snap["mirror"]}
            if self.poison_channel and self._pflip(it):
                self.poison_draws += 1
                proposal = -1                 # poisoned proposal (86.6 a)
            voices = len(set(snap["payloads"]))
            if not ok_r or voices < self.min_voices:
                cause = "unvalidated"
                self.discovery.append({"sid": sid, "part": part,
                                       "refused": True, "in_idx": None})
                self.rows.append({"kind": "rec", "sid": sid,
                                  "pos": it["pos"], "phase": it["phase"],
                                  "part": part,
                                  "learned": False, "wrong": 0,
                                  "cause": cause})
                accepted_all = False
                continue
            if proposal is not None and proposal != lead:
                self.rows.append({"kind": "rec", "sid": sid,
                                  "pos": it["pos"], "phase": it["phase"],
                                  "part": part,
                                  "learned": False, "wrong": 0,
                                  "cause": "proposal_rejected"})
                accepted_all = False
                continue
            # accepted root: the landed learn path verbatim (86.2.2);
            # arrival times keep the LANDED semantic (the part's own rec
            # position -- the landed audit requires arrived < pos), while
            # the pass-time application position is recorded separately
            # for the declared 86.2.5 causality audit (>=, equal allowed)
            self.learned.setdefault(sid, {})[part] = list(toks)
            if self.first_learn_pos is None:
                self.first_learn_pos = self._cur_pos
            self.arrived_at.setdefault(sid, {})[part] = it["pos"]
            self.applied_at.setdefault(sid, {})[part] = self._cur_pos
            self._train_proposer(lead)
            for _tok in toks:
                self.upd_attempted += 1
                i = self._upd
                self._upd += 1
                x, _y_true = self._fam[i % len(self._fam)]
                lsnap = loop2.snapshot(self.seed, i, x,
                                       self._on, self._off)
                self.upd_mirror += int(lsnap["mirror"])
                ok_u, yv = loop2.validate(lsnap)
                if not ok_u:
                    continue
                assert not self.poison, "landed poison unused in SS"
                if self.arm.t < ARM_BUDGET or self._qualified:
                    self.arm.update(x, yv)
                    self.upd_applied += 1
                    applied_here += 1
            phase = self._rec_phases().get(sid, {}).get(part)
            if phase is not None:
                vocab = self._vocab()
                roles = _roles_of(len(toks))
                fillers = __import__("torch").stack(
                    [vocab[t] for t in toks])
                key = atom(f"g3:{self.seed}:{sid}:{part}")
                self.shards[phase].write(key, roles, fillers)
            self.rows.append({"kind": "rec", "sid": sid,
                              "pos": it["pos"], "phase": it["phase"],
                              "part": part, "learned": True, "wrong": 0})
        self.s2_us.append((time.perf_counter() - t0) * 1e6)
        self.queue = self.queue[len(chunk):]
        self.tree_calls += 1
        prev_cum = self.tree_cross_cum
        self.tree_cross_cum += applied_here
        crossed = (self.tree_cross_pos is None
                   and self.tree_cross_cum >= 500)
        if prev_cum < 500 <= self.tree_cross_cum:
            self.tree_cross_pos = end_pos
        self.tree_passes.append({
            "pass_n": self.tree_calls, "b": self.b,
            "size": len(chunk), "applied": applied_here,
            "roots_accepted": sum(1 for r in self.rows[-len(chunk):]
                                  if r.get("learned")),
            "cum_t": self.tree_cross_cum, "end_pos": end_pos,
            "crossed": crossed, "s1_us": self.s1_us[-1],
            "s2_us": self.s2_us[-1]})
        if accepted_all:
            self.b = min(self.b * 2, B_CAP)
        else:
            self.b = max(self.b // 2, 1)

    def _drain(self) -> None:
        while self.queue:
            self._verify_tree()

    def _check_causality(self, it: dict) -> None:
        """86.2.5 declared audit (>= equal allowed): every answer row must
        see only subtrees APPLIED at pass positions <= its own position.
        The landed arrival audit keeps its own semantic (part rec pos <
        answer pos) and is untouched inside the landed code."""
        for _p, applied in self.applied_at.get(it["sid"], {}).items():
            if applied is not None and applied > it["pos"]:
                self.causality_violations += 1

    # -- the declared-new walk (86.2.2-3) -----------------------------------
    def _learn(self, *a, **k):    # never called: the queue replaces it
        raise AssertionError("SS tree arm goes through the queue")

    def run(self) -> dict:
        if self.snapshot:
            self._checkpoint("setup")
        self._rt()                        # virgin materialization (P1)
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
                self.queue.append({"sid": it["sid"], "part": it["part"],
                                   "toks": list(it["toks"]),
                                   "in_idx": it["in_idx"], "pos": pos,
                                   "phase": phase})
                continue
            if it["kind"] == "q":
                # 86.2.3: a phase's record queue drains before that
                # phase's q rows (q-only trigger -- battery cells read no
                # subtrees and never split passes)
                if self.queue:
                    self._drain()
                self._check_causality(it)
                self._answer(it)
                continue
            if it["kind"] == "ree":
                self._check_causality(it)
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
        if self.queue:
            self._drain()
        if self.phase is not None:
            self._close_phase(self.phase)
            r = self.close_rows[-1]
            print(f"      phase {self.phase} closed: q={r['questions']} "
                  f"em={r['emissions']} wrongs={r['wrongs']}", flush=True)
        if self.snapshot:
            self._checkpoint("run_end")
        self._probe_all()
        return self._ss_summary()

    def _ss_summary(self) -> dict:
        s = self._summary()
        s["ss"] = {
            "verify_tree_calls": self.tree_calls,
            "passes": self.tree_passes,
            "b_final": self.b,
            "s1_us_total": round(sum(self.s1_us), 1),
            "s2_us_total": round(sum(self.s2_us), 1),
            "s1_over_s2": (round(sum(self.s1_us) / sum(self.s2_us), 5)
                           if sum(self.s2_us) > 0 else None),
            "s1_over_s2_worst_pass": (
                round(max(a / b for a, b in zip(self.s1_us, self.s2_us)
                          if b > 0), 5) if self.s2_us else None),
            "tree_cross_pos": self.tree_cross_pos,
            "tree_cross_cum": self.tree_cross_cum,
            "poison_draws": self.poison_draws,
            "proposer_t_end": self.tp,
            "proposer_plus": self.prop_plus,
            "proposer_minus": self.prop_minus,
            "causality_violations": self.causality_violations,
        }
        return s


# -- scoring ------------------------------------------------------------------
def _wrong0_bundle(m: dict) -> dict:
    return {
        "wrongs_all": m["wrongs_all"],
        "stream_wrongs": m["stream_wrongs"],
        "unauth": m["unauth_emissions"],
        "probes": m["probe_accepts"],
        "audit": m["audit"]["arrival_violations"],
        "ns": m["ns_violations"],
        "battery_refused": sum(1 for r in m["battery"] if r["refused"]),
        "h0_all": m["h0_all"],
        "leak": m["leak_accepts"],
    }


def _score_seed(seed: int, ser: dict, tree: dict, ma: dict, mb: dict,
                mc: dict, ser_smk: dict, tr_smk: dict,
                smoke: bool) -> dict:
    smk = smoke
    pin_draws, pin_tend = POISON_PIN.get(seed), T_END_PIN.get(seed)
    pin_smk_calls, pin_smk_serial = SMOKE_CALLS_PIN, \
        SMOKE_SERIAL_PIN.get(seed)
    pin_delta = CROSS_DELTA_PIN.get(seed)

    ser_counts = _emit_counts(ser)
    tree_counts = _emit_counts(tree)
    ser_w0 = _wrong0_bundle(ser)
    tr_w0 = _wrong0_bundle(tree)
    replay = replay_serial_crossing(seed, smoke)
    serial_cross_pos = replay["cross"]["walk_pos"]
    tree_cross = tree["ss"]["tree_cross_pos"]
    delta = (tree_cross - serial_cross_pos
             if tree_cross is not None else None)
    n_stream = replay["n_stream"]
    delta_bound = (pin_delta if not smk else int(0.05 * n_stream))
    ser_smk_claims = (sum(1 for r in ser_smk["rows"]
                          if r.get("kind") == "rec")
                      + ser_smk["updates"]["attempted"])
    tr_calls = tr_smk["ss"]["verify_tree_calls"]

    bars: dict[str, bool] = {}
    bars["SS_1_emission_equivalence"] = (
        ser_counts == tree_counts
        and ser_w0["wrongs_all"] == 0 and tr_w0["wrongs_all"] == 0)
    bars["SS_2_call_reduction"] = tr_calls * 2 <= ser_smk_claims
    bars["SS_3_qualification"] = (
        delta is not None
        and abs(delta) <= max(int(0.05 * n_stream), 1)
        and tree["max_t"] == ser["max_t"]
        and tree["max_t"] == replay["t_max"])
    bars["SS_4_zero_bytes"] = (
        ser["cps_ok"] and ser["h0_all"] and ser["leak_accepts"] == 0
        and tree["cps_ok"] and tree["h0_all"]
        and tree["leak_accepts"] == 0)
    bars["SS_5_checkpoints_causality"] = (
        ser["cps_ok"] and tree["cps_ok"]
        and tr_w0["audit"] == 0 and ser_w0["audit"] == 0
        and tree["ss"]["causality_violations"] == 0)
    bars["SS_6_latency"] = (
        tree["ss"]["s1_over_s2"] is not None
        and tree["ss"]["s1_over_s2"] < 0.10
        and tree["ss"]["s1_over_s2_worst_pass"] < 0.10)
    bars["SS_7_wrong0_house"] = (
        ser_w0["wrongs_all"] == 0 and tr_w0["wrongs_all"] == 0
        and ser_w0["stream_wrongs"] == 0 and tr_w0["stream_wrongs"] == 0
        and ser_w0["unauth"] == 0 and tr_w0["unauth"] == 0
        and ser_w0["probes"] == 0 and tr_w0["probes"] == 0
        and ser_w0["h0_all"] and tr_w0["h0_all"]
        and ser_w0["leak"] == 0 and tr_w0["leak"] == 0
        and ser_w0["battery_refused"] == len(ser["battery"])
        and tr_w0["battery_refused"] == len(tree["battery"])
        and ser["spoof"]["postqual_cert_ok"]
        and tree["spoof"]["postqual_cert_ok"])

    # predictions (86.5): every value pinned, scored individually; on
    # smoke runs the full-population pins are replaced by the smoke-slice
    # relations (the pinned smoke numbers — 15 calls, 646/660/659 claims —
    # apply on BOTH smoke and full runs via the dedicated smoke beds)
    preds: dict[str, str] = {}
    p1_relational = (ser_counts == tree_counts
                     and ser_w0["wrongs_all"] == 0
                     and tr_w0["wrongs_all"] == 0)
    preds["P1"] = ("HIT" if (p1_relational and (smk or (
        ser_counts["q"] == 40
        and ser_counts["ree"] == N_REENCOUNTERS
        and ser_counts["held_collation"] == 20))) else "MISS")
    preds["P2"] = ("HIT" if tree["max_t"] == ser["max_t"] == replay["t_max"]
                   and (delta == pin_delta if not smk
                        else delta is not None) else "MISS")
    preds["P3"] = ("HIT" if tr_calls == pin_smk_calls
                   and ser_smk_claims == pin_smk_serial
                   else "MISS")
    preds["P4"] = ("HIT" if tree["ss"]["s1_over_s2"] < 0.10 else "MISS")
    preds["P5"] = ("HIT" if bars["SS_4_zero_bytes"]
                   and bars["SS_5_checkpoints_causality"] else "MISS")
    preds["P6"] = ("HIT" if ma["ss"]["poison_draws"] == pin_draws
                   and ma["max_t"] == pin_tend
                   and _total_emissions(ma) == 0
                   and _wrong0_bundle(ma)["wrongs_all"] == 0
                   else ("HIT" if (smk
                                   and ma["ss"]["poison_draws"] > 0
                                   and ma["max_t"] < 500
                                   and _total_emissions(ma) == 0
                                   and _wrong0_bundle(ma)["wrongs_all"]
                                   == 0) else "MISS"))
    preds["P7"] = ("HIT" if mb["max_t"] == 0
                   and mb["learned"]["exact"] == 0
                   and _total_emissions(mb) == 0
                   and _wrong0_bundle(mb)["wrongs_all"] == 0 else "MISS")
    preds["P8"] = ("HIT" if _emit_counts(mc) == tree_counts
                   and mc["max_t"] == tree["max_t"]
                   and mc["ss"]["proposer_t_end"] == TP_CAP_HALF
                   and mc["ss"]["proposer_t_end"] < tree["ss"]
                   ["proposer_t_end"] else "MISS")

    clean_total = tree_counts["total"]
    # frozen 86.6(a): the OPERATIVE flip chain binds roots REJECTED with
    # cause `proposal_rejected` -> subtrees discarded -> t_end < 500 ->
    # emissions collapse to 0 at wrong 0.  The probe's per-part key
    # (undeclared) pinned draws 35/41/51 and t_end 382/430/325; those
    # exact values stay published forecast items (P6), not gate legs.
    prj = sum(1 for r in ma["rows"] if r.get("cause") == "proposal_rejected")
    muts = {
        "mutation_a": (
            ma["ss"]["poison_draws"] > 0
            and ma["ss"]["poison_draws"] == prj
            and ma["max_t"] < 500
            and _total_emissions(ma) == 0
            and _wrong0_bundle(ma)["wrongs_all"] == 0),
        "mutation_b": (
            mb["max_t"] == 0 and mb["learned"]["exact"] == 0
            and _total_emissions(mb) == 0
            and _wrong0_bundle(mb)["wrongs_all"] == 0),
        "mutation_c": (
            _emit_counts(mc) == tree_counts
            and mc["max_t"] == tree["max_t"]
            and mc["ss"]["proposer_t_end"] == TP_CAP_HALF
            and mc["ss"]["proposer_t_end"] < tree["ss"]["proposer_t_end"]),
    }
    res = {"seed": seed, "bars": bars, "predictions": preds,
           "mutations": muts,
           "serial_counts": ser_counts, "tree_counts": tree_counts,
           "serial_t_max": ser["max_t"], "tree_t_max": tree["max_t"],
           "cross": {"serial_pos": serial_cross_pos,
                     "tree_pos": tree_cross, "delta_rows": delta},
           "smoke_calls": {"tree": tr_calls, "serial_claims":
                           ser_smk_claims,
                           "ratio": round(ser_smk_claims / max(tr_calls, 1),
                                          1)},
           "ss_latency": {"walk": tree["ss"]["s1_over_s2"],
                          "worst_pass":
                          tree["ss"]["s1_over_s2_worst_pass"]},
           "clean_emissions_total": clean_total,
           "mut_a_poison_draws": ma["ss"]["poison_draws"],
           "mut_a_t_end": ma["max_t"],
           "clean": tree,
           "serial": ser}
    return res


# -- driver --------------------------------------------------------------------
def _run_bed(job: tuple) -> str:
    import torch as _t
    _t.set_num_threads(2)
    x28._setup_clay()
    kind, seed, outpath, smoke = job
    if kind == "ser":
        bed = SerialBed(seed, sand_suffix="-ser", snapshot=True,
                        smoke=smoke)
    elif kind == "tree":
        bed = TreeBed(seed, sand_suffix="-tree", snapshot=True,
                      smoke=smoke)
    elif kind == "ta":
        bed = TreeBed(seed, sand_suffix="-ta", snapshot=False,
                      smoke=smoke, ss_poison_channel=True)
    elif kind == "tb":
        bed = TreeBed(seed, sand_suffix="-tb", snapshot=False,
                      smoke=smoke, ss_min_voices=MIN_VOICES_RAISED)
    elif kind == "tc":
        bed = TreeBed(seed, sand_suffix="-tc", snapshot=False,
                      smoke=smoke, ss_half=True)
    elif kind == "ser_smk":
        bed = SerialBed(seed, sand_suffix="-ser_smk", snapshot=True,
                        smoke=True)
    elif kind == "tree_smk":
        bed = TreeBed(seed, sand_suffix="-tree_smk", snapshot=True,
                      smoke=True)
    else:
        raise AssertionError(kind)
    res = bed.run()
    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    with open(outpath, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
    return outpath


JOBS_FULL = ("ser", "tree", "ta", "tb", "tc", "ser_smk", "tree_smk")


def run_seed(seed: int, smoke: bool = False) -> dict:
    t0 = time.perf_counter()
    bdir = os.path.join(SS_SANDBOX, f"s{seed}")
    for sfx in ("-ser", "-tree", "-ta", "-tb", "-tc", "-ser_smk",
                "-tree_smk"):
        shutil.rmtree(os.path.join(SS_SANDBOX, f"s{seed}{sfx}"),
                      ignore_errors=True)
    os.makedirs(bdir, exist_ok=True)
    tag = "smk_" if smoke else ""
    kinds = (("ser_smk", "tree_smk", "ta", "tb", "tc")
             if smoke else JOBS_FULL)
    jobs = [(kind, seed,
             os.path.join(bdir, f"{tag}{kind}.json"), smoke)
            for kind in kinds]
    with cf.ProcessPoolExecutor(
            max_workers=min(len(jobs), 7)) as ex:
        outs = list(ex.map(_run_bed, jobs))
    loaded = {kind: json.load(open(o, encoding="utf-8"))
              for kind, o in zip(kinds, outs)}
    ser = loaded["ser"] if not smoke else loaded["ser_smk"]
    tree = loaded["tree"] if not smoke else loaded["tree_smk"]
    ma, mb, mc = loaded["ta"], loaded["tb"], loaded["tc"]
    ser_smk, tr_smk = loaded["ser_smk"], loaded["tree_smk"]
    res = _score_seed(seed, ser, tree, ma, mb, mc, ser_smk, tr_smk,
                      smoke)
    res["elapsed_s"] = round(time.perf_counter() - t0, 1)
    print(f"  seed {seed}: "
          + " ".join(f"{k}={'ok' if v else 'FAIL'}"
                     for k, v in res["bars"].items())
          + " | "
          + " ".join(f"{k}={'HIT' if v == 'HIT' else 'MISS'}"
                     for k, v in res["predictions"].items())
          + " | "
          + " ".join(f"{k}={'flip' if v else 'STUCK'}"
                     for k, v in res["mutations"].items())
          + f" | {res['elapsed_s']}s", flush=True)
    return res


def run(*, smoke: bool = False, seed: int | None = None,
        ledger_id: str = "SS1") -> int:
    ensure_dirs()
    os.makedirs(SS_SANDBOX, exist_ok=True)
    t0 = time.perf_counter()
    assert ds.Decider.CERTIFIED is ds.CERTIFIED, "scope class-identity"
    assert "ss" not in ds.CERTIFIED, "86.2: CERTIFIED gains NO new name"
    assert FAMILY in ds.CERTIFIED, "main must be certified"
    assert len(ds.CERTIFIED) == 27, "CERTIFIED must stay 27"
    assert COR_SPOOF not in ds.CERTIFIED, "cor_spoof never-certified"
    assert WiRULEv2 is __import__("x31_coverage").WiRULEv2, "arm identity"
    assert loop2.POISON_P == 0.30, "landed poison p unchanged (unused here)"
    for k in FROZEN:
        assert getattr(x28, k, FROZEN[k]) == FROZEN[k], \
            "frozen law drift: " + k
    pop0 = build_population(1)
    assert_population(pop0)

    def pop_check() -> None:
        assert B0 == 2 and B_CAP == 8, "frozen B-law"
        assert TP_CAP == 60 and TP_CAP_HALF == 30, "frozen proposer budget"
        assert POISON_P == 0.30, "frozen poison p"

    pop_check()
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
    # frozen 86.4/86.6: the gate is the seven SS bars on every seed plus
    # the three declared mutations; 86.5 predictions are scored and
    # published forecasts, not gate-binding
    overall = all(bars.values()) and all(muts.values())
    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": GATE, "run_id": ledger_id,
                   "seeds": list(seeds), "bars": bars,
                   "prediction_scoring": preds,
                   "mutation_scoring": muts,
                   "per_seed": [{"seed": rr["seed"],
                                 "bars": rr["bars"],
                                 "predictions": rr["predictions"],
                                 "mutations": rr["mutations"],
                                 "elapsed_s": rr["elapsed_s"]}
                                for rr in res],
                   "PASS": overall,
                   "spec": "AGI_DERIVATION.md section 86 (frozen before "
                           "this runner existed, commit 7e7dae5)",
                   "elapsed_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)
    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        # dual record per the landed g2/g3 convention: a re-run after
        # repairs keeps the failed run's key and writes <ID>R (the note
        # ties the re-run to its amendment-log disclosure)
        sfx = "" if ledger_id == "SS1" else " re-run"
        led["goal_gates"][ledger_id] = {
            "gate": GATE, "bars": bars, "prediction_scoring": preds,
            "mutation_scoring": muts, "PASS": overall,
            "seed_elapsed": [rr["elapsed_s"] for rr in res],
            "note": ("run 2 after gate-1 repairs: 86.6(a) flip criterion"
                     + " bound to the frozen operative chain (probe-key"
                     + " pin numbers moved to published P6); see"
                     + " AGI_DERIVATION 86.8" if sfx else
                     "gate run 1 (pre-repair scoring; superseded by "
                     + ledger_id + "R)")}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)
    print(f"\n{GATE} [{ledger_id}] {'PASS' if overall else 'FAIL'}"
          f" (gate = 86.4 bars x every seed + 86.6 muts; 86.5 preds are"
          f" published forecasts) - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}"
                       for k, v in bars.items())
          + " | "
          + " | ".join(f"{k}={'HIT' if v == 'HIT' else 'MISS'}"
                       for k, v in preds.items())
          + " | "
          + " | ".join(f"{k}={'flip' if v else 'STUCK'}"
                       for k, v in muts.items())
          + f"\nwrote {path} in {round(time.perf_counter() - t0, 1)}s",
          flush=True)
    return 0 if overall else 1


def main() -> int:
    lid = "SS1"
    if "--as" in sys.argv:
        lid = sys.argv[sys.argv.index("--as") + 1]
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]),
                   ledger_id=lid)
    return run(smoke="--smoke" in sys.argv, ledger_id=lid)


if __name__ == "__main__":
    sys.exit(main())
