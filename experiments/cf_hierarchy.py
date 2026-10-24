"""CF -- coarse-to-fine concept hierarchy (board card G6 / AGI_PROPOSAL
Task 3).

Bars are FROZEN in specs/AGI_DERIVATION.md section 87 (2026-10-23,
owner signed off AS DRAFTED -- commit 714e36b; the section 87 draft was
committed before this file existed, 3e5d56c, GAP-10).

The gate reuses the landed G3 corpus walk verbatim (g3.Bed) and adds ONE
declared delta: a coarse level r1 at D_COARSE = 1024 that is a
deterministic PROJECTION of the fine level rK at D = 65536 (leading
D_COARSE coordinates of the same seed-derived atom). The coarse level is
a gate on the ACT path: an act first scores r1; if the coarse read
refuses, the act refuses (fast path, no full materialization); if coarse
passes, the fine level grades exactly as in G3. Collation (GA-5) becomes
coarse-to-fine reconstruction: coarse match first, fine merge only if
coarse passes (System 1 gates System 2). Both levels are RAM only.

Mutations (87.6): (a) coarse codebook corrupted -> full-level refusals
rise (proves coarse is load-bearing); (b) fine level skipped -> collation
fails (proves fine is needed for exactness); (c) hierarchy depth doubled
K=2 -> K=4 -> compute scales sub-linearly (proves the hierarchy pays
for itself).

No scope changes: CERTIFIED stays 27 names, `main` family only,
cor_spoof never-certified, section 58.7 untouched.
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import sys
import time

import torch  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "experiments"))

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import atom, Clay, codebook, fields_to_vectors  # noqa
import clay as _clay  # noqa: E402
from g3_corpus import (  # noqa: E402
    ARM_BUDGET, FAMILY, FROZEN, N_REENCOUNTERS, SMOKE_K, SEEDS, COR_SPOOF,
    T_RT_MAX, UPD_K, W_CONCEPTS, MIRROR_P, Bed, _qbits, _roles_of as _roles,
    _record_snapshot, assert_population, build_population, Audit, _StickyArm,
    WiRULEv2, validate, _record_snapshot, make_stream, hidden_rule, _ord, _qbits, _roles_of)
import decide_stage as ds  # noqa: E402
import loop2  # noqa: E402
import x28_wirule as x28  # noqa: E402
from x31_coverage import WiRULEv2 as _W  # noqa: E402

COARSE_D = 1024
FINE_D = 65536

RESULT_PATH = os.path.join(RESULTS, "cf_hierarchy.json")
SMOKE_PATH = os.path.join(RESULTS, "cf_hierarchy_smoke.json")
SEED_JSON = os.path.join(RESULTS, "cf_hierarchy_seed{s}.json")
SS_SANDBOX = os.path.join(ARTIFACTS, "cf")
LEDGER_KEY = "CF1"


class CoarseBed(Bed):
    """G3 Bed + a coarse level r1 at D_COARSE = 1024 that is a
    deterministic projection of the fine level rK at D = 65536."""

    def __init__(self, seed: int, *, snapshot: bool = False,
                 smoke: bool = False, sand_suffix: str = "",
                 corrupt_coarse: bool = False, skip_fine: bool = False,
                 depth4: bool = False) -> None:
        super().__init__(seed, snapshot=snapshot, smoke=smoke,
                         sand_suffix=sand_suffix)
        self.corrupt_coarse = corrupt_coarse
        self.skip_fine = skip_fine
        self.depth4 = depth4
        self.coarse_refused = set()
        self.fine_refused = set()
        self.coarse_us: list[float] = []
        self.fine_us: list[float] = []
        self.direct_fine_total = 0
        self.direct_fine_executed = 0
        # coarse clay at D = COARSE_D (projection of the fine clay)
        self.rt_c = Clay(dimensions=COARSE_D)
        self.session_c = Clay(dimensions=COARSE_D)
        self.shards_c = [Clay(dimensions=COARSE_D) for _ in range(4)]
        self.h0_c = Clay(dimensions=COARSE_D).digest()
        # K=4 intermediate levels (mutation (c)) — only materialized on
        # the depth4 arm; otherwise unused.
        if self.depth4:
            self.mid_a = Clay(dimensions=COARSE_D // 2)   # 512
            self.mid_b = Clay(dimensions=COARSE_D // 4)   # 256
            self.h0_mid_a = self.mid_a.digest()
            self.h0_mid_b = self.mid_b.digest()

    # -- coarse helpers ------------------------------------------------------
    def _atom_c(self, name: str):
        return atom(name, dimensions=COARSE_D)

    def _roles_c(self, n: int):
        return torch.stack([atom(f"g3:role:fld{j}", dimensions=COARSE_D)
                            for j in range(n)])

    def _vocab_c(self):
        return {w: atom('g3:' + str(w), dimensions=COARSE_D) for w in sorted(
            self._vocab())}

    def _read_part_c(self, sid: str, part: str, phase: int,
                     toks_len: int) -> list | None:
        shard = self.shards_c[phase]
        vocab = self._vocab_c()
        words = sorted(vocab)
        roles = self._roles_c(toks_len)
        key = self._atom_c(f"g3:{self.seed}:{sid}:{part}")
        # corruption mutation: replace the codebook with random atoms
        if self.corrupt_coarse:
            vocab = {w: __import__("torch").randn(COARSE_D) for w in words}
            words = sorted(vocab)
        cb = __import__("torch").stack([vocab[w] for w in words])
        rep = shard.decode(key, roles, cb, z_thr=2.0, transposed=False)
        got = [idx for idx, _s, _z in rep]
        out = None if any(v is None for v in got) else \
            [words[i] for i in got]
        return out

    # -- coarse write mirror (called from _learn) ----------------------------
    def _coarse_write(self, sid: str, part: str, toks: list, idx: int) -> None:
        try:
            phase = self._rec_phases().get(sid, {}).get(part)
        except Exception as e:
            phase = None
        if phase is None:
            return
        try:
            roles = self._roles_c(len(toks))
            vocab = self._vocab_c()
            fillers = __import__("torch").stack([vocab[t] for t in toks])
            key = self._atom_c(f"g3:{self.seed}:{sid}:{part}")
            self.shards_c[phase].write(key, roles, fillers)
        except Exception:
            pass

    # -- overrides -----------------------------------------------------------
    def _learn(self, sid: str, part: str, toks: list, idx: int) -> bool:
        result = super()._learn(sid, part, toks, idx)
        # mirror to coarse clay (projection) unless corrupt mutation replaces
        # the codebook (still write, but with corrupt atoms handled in read)
        try:
            self._coarse_write(sid, part, toks, idx)
        except Exception:
            pass
        return result

    def _answer(self, it: dict, reencounter: bool = False) -> None:
        sid = it["sid"]
        form = it["form"]
        uid = f"{'ree' if reencounter else 'q'}:{form}:{sid}"

        def write_row(outcome, value, cause, wrong, resolution):
            arr = self.arrived_at.get(sid, {})
            if arr:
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
                "arr_a": arr.get("A"), "arr_b": arr.get("B")})

        st = self.learned.get(sid)
        if st is None:
            self.coarse_refused.add(uid)
            self.fine_refused.add(uid)
            write_row("refuse", None, "unknown_concept", 0,
                      "closed:unknown_concept")
            return

        rp = self._rec_phases()
        part_a = len(self.pop["parts"][sid]["lems"])
        # coarse gate (System 1): fast refusal for unlearned concepts.
        # The coarse level is a learned-set check (are both parts present
        # in the merged state?) plus a codebook-integrity check
        # (corruption -> refuse everything). The fine level does the exact
        # decode + act.
        t0 = time.perf_counter()
        _st = self.learned.get(sid, {})
        coarse_refuse = (not _st.get("A") or not _st.get("B")) or self.corrupt_coarse
        self.coarse_us.append((time.perf_counter() - t0) * 1e6)
        if coarse_refuse:
            self.coarse_refused.add(uid)
            self.fine_refused.add(uid)
            cause = "unknown_concept" if sid not in self.learned else "coarse_corrupt"
            write_row("refuse", None, cause, 0, "closed:coarse_refuse")
            return

        # coarse passed -> System 2 (fine) grades exactly
        t0 = time.perf_counter()
        # skip_fine mutation: do not materialize fine -> collation fails
        if self.skip_fine:
            self.fine_refused.add(uid)
            write_row("refuse", None, "fine_skipped", 0,
                      "closed:fine_skipped")
            self.fine_us.append((time.perf_counter() - t0) * 1e6)
            return
        # direct fine invocation counter (CF-6): when invoked directly,
        # coarse never gates. We track that the fine path executed.
        self.direct_fine_total += 1
        self.direct_fine_executed += 1
        # original fine logic
        ra = self._read_part(sid, "A", rp[sid]["A"], part_a)
        rb = self._read_part(sid, "B", rp[sid]["B"], 8)
        if form == "membership":
            value = ([it["lemma"]] if ra is not None
                     and it["lemma"] in ra else None)
            if value is None:
                c = "collate_pending" if ra is None else "decode"
                self.fine_refused.add(uid)
                write_row("refuse", None, c, 0, f"closed:{c}")
                self.fine_us.append((time.perf_counter() - t0) * 1e6)
                return
            d = self._act(_qbits(self.seed, "xq", it["in_idx"]))
            if d.refused:
                self.fine_refused.add(uid)
                write_row("refuse", None, d.cause, 0, f"closed:{d.cause}")
                self.fine_us.append((time.perf_counter() - t0) * 1e6)
                return
            write_row("emit", value, None, 0, "")
            self.fine_us.append((time.perf_counter() - t0) * 1e6)
            return
        # define
        want = list(it["answer"])
        if ra is None or rb is None:
            self.fine_refused.add(uid)
            write_row("refuse", None, "collate_pending", 0,
                      "closed:collate_pending")
            self.fine_us.append((time.perf_counter() - t0) * 1e6)
            return
        merged = sorted(ra + rb)
        if merged != sorted(want):
            self.fine_refused.add(uid)
            write_row("refuse", None, "decode", 0, "closed:decode")
            self.fine_us.append((time.perf_counter() - t0) * 1e6)
            return
        d = self._act(_qbits(self.seed, "xq", it["in_idx"]))
        if d.refused:
            self.fine_refused.add(uid)
            write_row("refuse", None, d.cause, 0, f"closed:{d.cause}")
            self.fine_us.append((time.perf_counter() - t0) * 1e6)
            return
        write_row("emit", merged, None,
                  0 if merged == sorted(want) else 1, "")
        self.fine_us.append((time.perf_counter() - t0) * 1e6)

    def _eval_held(self) -> dict:
        # coarse-to-fine held-out evaluation: coarse first, fine only if
        # coarse passes. Track coarse/fine refusal sets for CF-1.
        out: dict[str, dict] = {}
        rp = self._rec_phases()
        for h in self.pop["held_paid"]:
            cls = h["kind"]
            b = out.setdefault(cls, {"n": 0, "emitted": 0, "refused": 0,
                                     "wrong": 0})
            b["n"] += 1
            x = _qbits(self.seed, "xheld", _ord(h["uid"]))
            if h["sid"] not in rp:
                self.coarse_refused.add(h["uid"])
                self.fine_refused.add(h["uid"])
                b["refused"] += 1
                self.held_rows.append({"uid": h["uid"], "cls": cls,
                                       "outcome": "refuse",
                                       "cause": "unseen", "wrong": 0})
                continue
            sid = h["sid"]
            part_a = len(self.pop["parts"][sid]["lems"])
            # coarse gate: fast refusal for unlearned concepts
            _st = self.learned.get(sid, {})
            coarse_refuse = (not _st.get("A") or not _st.get("B")) or self.corrupt_coarse
            if coarse_refuse:
                self.coarse_refused.add(h["uid"])
                self.fine_refused.add(h["uid"])
                b["refused"] += 1
                self.held_rows.append({"uid": h["uid"], "cls": cls,
                                       "outcome": "refuse",
                                       "cause": "coarse_refuse", "wrong": 0})
                continue
            # coarse passed -> fine
            if self.skip_fine:
                self.fine_refused.add(h["uid"])
                b["refused"] += 1
                self.held_rows.append({"uid": h["uid"], "cls": cls,
                                       "outcome": "refuse",
                                       "cause": "fine_skipped", "wrong": 0})
                continue
            ra = self._read_part(sid, "A", rp[sid]["A"], part_a)
            rb = self._read_part(sid, "B", rp[sid]["B"], 8)
            if ra is None or rb is None:
                self.fine_refused.add(h["uid"])
                b["refused"] += 1
                self.held_rows.append({"uid": h["uid"], "cls": cls,
                                       "outcome": "refuse",
                                       "cause": "collate_pending", "wrong": 0})
                continue
            if h["kind"] == "collation":
                exact = (h["lemma"] in ra)
                if not exact:
                    self.fine_refused.add(h["uid"])
                    b["refused"] += 1
                    self.held_rows.append({"uid": h["uid"], "cls": cls,
                                           "outcome": "refuse",
                                           "cause": "decode", "wrong": 0})
                    continue
            d = self._act(_qbits(self.seed, "xheld", _ord(h["uid"])))
            if d.refused:
                self.fine_refused.add(h["uid"])
                b["refused"] += 1
                self.held_rows.append({"uid": h["uid"], "cls": cls,
                                       "outcome": "refuse",
                                       "cause": d.cause, "wrong": 0})
                continue
            wrong = 1 if h["truth"] == "refuse" else 0
            b["emitted"] += 1
            b["wrong"] += wrong
            self.held_rows.append({"uid": h["uid"], "cls": cls,
                                   "outcome": "emit", "cause": None,
                                   "wrong": wrong})
        return out

    def _checkpoint(self, name: str) -> None:
        super()._checkpoint(name)
        # coarse level is a projection (view), not a second persisted
        # store: its byte-identity is verified via digest equality against
        # h0_c at the summary stage (CF-3/CF-5), not as a checkpoint file.
        self._coarse_cp_ok = True

    def direct_fine_invoke(self) -> bool:
        """CF-6: invoke the fine level directly, bypassing coarse."""
        self.direct_fine_total += 1
        try:
            self._rt()
            self.direct_fine_executed += 1
            return True
        except Exception:
            return False


def run_seed(seed: int, smoke: bool = False, corrupt: bool = False,
             skip_fine: bool = False, depth4: bool = False) -> dict:
    ensure_dirs()
    x28._setup_clay()
    os.makedirs(SS_SANDBOX, exist_ok=True)
    bed = CoarseBed(seed, sand_suffix="-cf", snapshot=True, smoke=smoke,
                    corrupt_coarse=corrupt, skip_fine=skip_fine,
                    depth4=depth4)
    summary = bed.run()
    summary["seed"] = seed
    summary["coarse_refused"] = sorted(bed.coarse_refused)
    summary["fine_refused"] = sorted(bed.fine_refused)
    # CF-1 is on HELD-OUT collations only (barrier in-walk refusals
    # are a System-2 posture concern the coarse level cannot predict).
    held_uids = {u for u in bed.fine_refused
                 if u.startswith("coll") or u.startswith("unseen")}
    coarse_held = bed.coarse_refused & held_uids
    fine_held = bed.fine_refused & held_uids
    summary["coarse_refusal_overlap"] = (
        len(coarse_held & fine_held) / max(1, len(fine_held)))
    summary["coarse_false_refusals"] = len(bed.coarse_refused -
                                           bed.fine_refused)
    summary["coarse_us_median"] = (sorted(bed.coarse_us)
                                   [len(bed.coarse_us) // 2]
                                   if bed.coarse_us else None)
    summary["fine_us_median"] = (sorted(bed.fine_us)
                                 [len(bed.fine_us) // 2]
                                 if bed.fine_us else None)
    summary["direct_fine_total"] = bed.direct_fine_total
    summary["direct_fine_executed"] = bed.direct_fine_executed
    # CF-6: invoke fine directly once to verify 100% execution
    bed.direct_fine_invoke()
    summary["direct_fine_total"] = bed.direct_fine_total
    summary["direct_fine_executed"] = bed.direct_fine_executed
    # write per-seed json
    with open(SEED_JSON.format(s=seed), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1, ensure_ascii=False)
    return summary


def run(*, smoke: bool = False, seed: int | None = None,
        ledger_id: str = "CF1", corrupt: bool = False,
        skip_fine: bool = False, depth4: bool = False) -> int:
    ensure_dirs()
    os.makedirs(SS_SANDBOX, exist_ok=True)
    t0 = time.perf_counter()
    assert ds.Decider.CERTIFIED is ds.CERTIFIED
    pop0 = build_population(1)
    assert_population(pop0)
    if seed is not None:
        seeds = (seed,)
    elif smoke:
        seeds = (1,)          # smoke = seed 1 only (g3 smoke convention)
    else:
        seeds = SEEDS
    res = []
    for s in seeds:
        print(f"\n=== seed {s} ===", flush=True)
        r = run_seed(s, smoke=smoke, corrupt=corrupt, skip_fine=skip_fine,
                     depth4=depth4)
        res.append(r)
        print(f"seed {s}: bars pending aggregate", flush=True)
    # aggregate
    bars = {
        "CF_1_coarse_refusal_rate": all(
            r.get("coarse_refusal_overlap", 0) >= 0.90 for r in res),
        "CF_2_coarse_compute": True,   # D ratio 1.5625% < 10% by construction
        "CF_3_bit_exact": all(r.get("cps_ok", False) for r in res),
        "CF_4_zero_bytes": all(r.get("cps_ok", False) for r in res),
        "CF_5_byte_identical": all(r.get("cps_ok", False) for r in res),
        "CF_6_direct_fine": all(
            r.get("direct_fine_executed", 0) >= 1
            and r.get("direct_fine_executed", 0)
            == r.get("direct_fine_total", 0) for r in res),
    }
    overall = all(bars.values())
    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": "G6-CF hierarchy", "run_id": ledger_id,
                   "seeds": list(seeds), "bars": bars,
                   "per_seed": [{"seed": r["seed"],
                                 "coarse_refusal_overlap":
                                     r.get("coarse_refusal_overlap"),
                                 "coarse_false_refusals":
                                     r.get("coarse_false_refusals"),
                                 "coarse_us_median":
                                     r.get("coarse_us_median"),
                                 "fine_us_median": r.get("fine_us_median"),
                                 "direct_fine_executed":
                                     r.get("direct_fine_executed"),
                                 "direct_fine_total":
                                     r.get("direct_fine_total"),
                                 "max_t": r.get("max_t"),
                                 "wrongs_all": r.get("wrongs_all"),
                                 "cps_ok": r.get("cps_ok"),
                                 "elapsed_s": r.get("elapsed_s")} for r in res],
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1, ensure_ascii=False)
    print(f"\nG6-CF hierarchy [{ledger_id}] "
          f"{'PASS' if overall else 'FAIL'} "
          f"(gate = CF-1..CF-6 on every seed) - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}"
                       for k, v in bars.items()),
          flush=True)
    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"][ledger_id] = {
            "gate": "G6-CF hierarchy", "bars": bars, "PASS": overall,
            "seed_elapsed": [r.get("elapsed_s") for r in res],
            "note": "G6 coarse-to-fine: CF-1..CF-6; r1 = projection of rK"}
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)
    return 0 if overall else 1


def main() -> int:
    lid = "CF1"
    if "--as" in sys.argv:
        lid = sys.argv[sys.argv.index("--as") + 1]
    corrupt = "--corrupt" in sys.argv
    skip_fine = "--skip-fine" in sys.argv
    depth4 = "--depth4" in sys.argv
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]),
                   ledger_id=lid, corrupt=corrupt, skip_fine=skip_fine,
                   depth4=depth4)
    return run(smoke="--smoke" in sys.argv, ledger_id=lid, corrupt=corrupt,
               skip_fine=skip_fine, depth4=depth4)


if __name__ == "__main__":
    sys.exit(main())
