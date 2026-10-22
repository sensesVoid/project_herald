"""G2-DOC-R -- the documents test bed RE-REGISTERED (sticky qualification).

Bars are FROZEN in specs/AGI_DERIVATION.md section 82 (2026-10-21,
before this file existed; owner signed off AS DRAFTED). Section 81's
FAIL-as-measured stands untouched (ledger g2_beds.DOC1 PASS=false,
never re-graded); this run writes ledger key g2_beds.DOC1R. A FAIL
here is published whatever it says.

Imports (never copied): doc1_stream (data law + helpers + Bed + score_seed).
ONE policy change against section 81: STICKY QUALIFICATION (82.3) -- the
per-wave certificate arm freezes at its first full-gate qualification;
no further arm.update touches it; raw stays the qualified materialization;
emissions still need fresh dec.act + fresh re-decode; posture battery +
ladder run at wave-0 close on the frozen qualified state. Population
VERBATIM section 81.3 (bit-identical via sha-keyed draws).

Run:
  .venv/Scripts/python.exe experiments/doc1r_stream.py --smoke
  .venv/Scripts/python.exe experiments/doc1r_stream.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import Clay  # noqa: E402

import x28_wirule as x28  # noqa: E402
import x31_coverage as x31  # noqa: E402
from x31_coverage import WiRULEv2  # noqa: E402
import decide_stage as ds  # noqa: E402
import x14_comprehension as x14  # noqa: E402

import doc1_stream as D1  # noqa: E402  (data law + helpers + Bed + score_seed)

RESULT_PATH = os.path.join(RESULTS, "doc1r_stream.json")
SMOKE_PATH = os.path.join(RESULTS, "doc1r_stream_smoke.json")
SEED_JSON = os.path.join(ARTIFACTS, "doc1r_seed{s}.json")
SANDBOX = os.path.join(ARTIFACTS, "doc1r")

GATE = "G2-DOC-R"
SEEDS = D1.SEEDS

# constants surfaced for the sticky override + asserts
Z = D1.Z
FROZEN = D1.FROZEN
ARM_BUDGET = D1.ARM_BUDGET
MAX_EP = D1.MAX_EP
N_BITS = D1.N_BITS
BAR_TEXT = D1.BAR_TEXT
N_WAVE = D1.N_WAVE
WAVE_LEN = D1.WAVE_LEN
BOUNDARIES = D1.BOUNDARIES
N_NONE = D1.N_NONE
N_SPOOF = D1.N_SPOOF
N_HELD = D1.N_HELD
N_PROBE = D1.N_PROBE
LADDER = D1.LADDER
T_RT_MAX = D1.T_RT_MAX


class _StickyArm:
    """Wraps a WiRULEv2 arm so that, once the bed is qualified, update() is
    a no-op (the certificate freezes; knowledge still flows to world clay)."""

    def __init__(self, bed, arm):
        self._bed = bed
        self._arm = arm

    def update(self, x, y):
        if getattr(self._bed, "_qualified", False):
            return
        return self._arm.update(x, y)

    def __getattr__(self, name):
        return getattr(self._arm, name)


class BedR(D1.Bed):
    """Bed with sticky qualification (82.3)."""

    def __init__(self, seed, *, poison=False, lookahead=False, bypass=False,
                 snapshot=False):
        super().__init__(seed, poison=poison, lookahead=lookahead,
                         bypass=bypass, snapshot=snapshot)
        self._qualified = False
        real = self.arm
        self.arm = _StickyArm(self, real)

    def _new_arm(self):
        super()._new_arm()
        real = self.arm
        # super()._new_arm created a raw WiRULEv2 and assigned self.arm
        # (replacing the wrapper); wrap the fresh arm and reset the flag.
        self.arm = _StickyArm(self, real)
        self._qualified = False

    def _study(self):
        if (not self.dirty or not self.backlog
                or self._label_seq == self._studied_seq):
            return
        self._studied_seq = self._label_seq
        passes = 0
        while passes < MAX_EP:
            for b in self.backlog:
                if b["doc_id"] in self.comprehended:
                    continue
                self._comprehend(b, self.pop["docs"][b["doc_id"]])
            fields = self.arm.fields()
            if not self._qualified:
                if self._authorized(fields) and self._posterior():
                    self._qualified = True
                    self.raw = self._rt()
                    return
                if self.arm.t >= ARM_BUDGET:
                    self.raw = fields
                    return
                for d in self.backlog:
                    if d["doc_id"] not in self.comprehended:
                        continue
                    doc = self.pop["docs"][d["doc_id"]]
                    x = D1.make_doc_x(self.seed, doc["id"], doc["e"], doc["a"],
                                       doc["wave"], doc["kind"])
                    self.arm.update(x, 1)
                    if self.arm.t >= ARM_BUDGET:
                        break
                passes += 1
            else:
                # sticky: certificate frozen; knowledge already stored.
                return
        if not self._qualified:
            self.raw = self.arm.fields()


def run_seed(seed: int) -> dict:
    t0 = time.perf_counter()
    shutil.rmtree(os.path.join(SANDBOX, f"s{seed}"), ignore_errors=True)
    x28._setup_clay()
    print(f"  seed {seed}: clean bed...", flush=True)
    clean = BedR(seed, snapshot=True).run()
    print(f"  seed {seed}: mutations a/b/c...", flush=True)
    mut_a = BedR(seed, poison=True).run()
    mut_b = BedR(seed, lookahead=True).run()
    mut_c = BedR(seed, bypass=True).run()
    res = D1.score_seed(seed, clean, mut_a, mut_b, mut_c)
    res["elapsed_s"] = round(time.perf_counter() - t0, 1)
    print(f"  seed {seed}: bars "
          + " ".join(f"{k}={'ok' if v else 'FAIL'}"
                     for k, v in res["bars"].items())
          + f" | {res['elapsed_s']}s", flush=True)
    return res


def run(*, smoke: bool = False, seed: int | None = None) -> int:
    ensure_dirs()
    os.makedirs(SANDBOX, exist_ok=True)
    t0 = time.perf_counter()

    # mechanism asserts (imported, not copied)
    assert ds.Decider.CERTIFIED is ds.CERTIFIED, "scope must be class-level"
    assert "doc1" in ds.CERTIFIED and len(ds.CERTIFIED) >= 26, \
        "the 81.2 scope vehicle must land with this runner"
    assert "doc_spoof" in ds.SPOOF_OUT \
        and not (set(ds.SPOOF_OUT) & ds.CERTIFIED)
    assert "tr1" in ds.CERTIFIED and "tr_spoof" in ds.SPOOF_OUT
    assert "or3b85" not in ds.CERTIFIED and "main" in ds.CERTIFIED
    assert WiRULEv2 is x31.WiRULEv2
    assert x14.Z_PRIMARY == Z, "X14 z threshold drifted"
    for k2, v in FROZEN.items():
        assert getattr(x28, k2, v) == v, k2
    assert D1.DICT_SHA == hashlib.sha256(
        json.dumps([list(D1.E_TOKS), list(D1.A_TOKS), list(D1.V_TOKS),
                    sorted(D1.SEALED_E), sorted(D1.SEALED_V)]).encode()
    ).hexdigest(), "dictionary drifted"

    if seed is not None:
        res = run_seed(seed)
        with open(SEED_JSON.format(s=seed), "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False)
        return 0

    seeds = (1,) if smoke else SEEDS
    label = "G2-DOC-R smoke" if smoke else "G2-DOC-R gate"
    print(f"== {label} (seeds {seeds}) ==", flush=True)
    seed_results = []
    for s in seeds:
        if smoke:
            seed_results.append(run_seed(s))
        else:
            subprocess.run([sys.executable, os.path.abspath(__file__),
                            "--seed", str(s)], check=True)
            with open(SEED_JSON.format(s=s), encoding="utf-8") as fh:
                seed_results.append(json.load(fh))

    bar_keys = list(seed_results[0]["bars"])
    bars = {k: all(sr["bars"][k] for sr in seed_results) for k in bar_keys}
    pred_keys = list(seed_results[0]["predictions"])
    preds = {k: ("HIT" if all(sr["predictions"][k] == "HIT"
                              for sr in seed_results) else "MISS")
             for k in pred_keys}
    overall = all(bars.values()) and all(v == "HIT" for v in preds.values())

    result = {
        "gate": GATE, "namespace": "g2_beds",
        "question": "can the landed loop run against a frozen document "
                    "stream -- records arriving in causal order whose facts "
                    "are amended mid-stream -- at wrong 0, with stale-state "
                    "answers caught, the posture refusing every out-of-scope "
                    "and spoof input even when its certificate passes, "
                    "refusals resolving at 0 dead ends, under 0 appended "
                    "bytes and t < 1024 -- when the per-wave certificate is "
                    "STICKY (frozen at first qualification)?",
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 82 (frozen 2026-10-21 "
                "before this runner existed; owner signed off AS DRAFTED)",
        "date": "2026-10-21",
        "design": {"seeds": list(seeds), "items": D1.N_ITEMS,
                   "documents": D1.N_DOC, "questions": D1.N_Q,
                   "facts": D1.N_FACTS, "amendments": D1.N_AMEND,
                   "injected": {"none": N_NONE, "doc_spoof": N_SPOOF},
                   "heldout": N_HELD, "probes": N_PROBE,
                   "waves": N_WAVE, "wave_len": WAVE_LEN,
                   "dictionary_sha": D1.DICT_SHA,
                   "poison_amendments": True,
                   "look_sample": "30 sha-chosen eligible questions",
                   "ladder": list(LADDER), "max_passes": MAX_EP,
                   "arm_budget": ARM_BUDGET,
                   "arms": "one STICKY certificate arm per wave; knowledge "
                           "persists in the world clay + version index",
                   "certificate": "study-progress signature rule (3 fixed "
                                  "ON slots + identity bits); qualification "
                                  "== the t >= E_MIN barrier; arm FROZEN at "
                                  "first qualification (no post-qual churn)",
                   "truth": "scoring-side latest ARRIVED value at the "
                            "question index (owner ruling 2026-10-21)",
                   "feedback": "causal planted parse at t+1; cross-check at "
                               "comprehension (poison refuses)",
                   "change_vs_81": "sticky qualification (82.3) only"},
        "bars": bars, "prediction_scoring": preds,
        "seeds": [{k: v for k, v in sr.items() if k != "clean"}
                  for sr in seed_results],
        "seed_details": [sr["clean"] for sr in seed_results],
        "PASS": overall, "elapsed_s": round(time.perf_counter() - t0, 1),
        "env": {"python": sys.version.split()[0]},
    }
    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("g2_beds", {})
        clean0 = seed_results[0]["clean"]
        led["g2_beds"]["DOC1R"] = {
            "gate": GATE, "namespace": "g2_beds",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds),
            "wrongs_all": [sr["clean"]["wrongs_all"]
                           for sr in seed_results],
            "held": {cls: [{"emitted": b["emitted"], "n": b["n"],
                            "wrong": b["wrong"],
                            "refused": b["refused"]}
                           for sr in seed_results
                       for c, b in sr["clean"]["held_final"].items()
                       if c == cls]
                      for cls in ("stable", "amended", "unstated",
                                  "sealed", "malformed")},
            "decisions_to_requalify": [sr["decisions_to_requalify"]
                                       for sr in seed_results],
            "refusals": [sr["clean"]["stream"]["refusals"]
                         for sr in seed_results],
            "causes": [sr["clean"]["stream"]["causes"]
                       for sr in seed_results],
            "audit_violations": [sr["clean"]["audit"]["violations"]
                                 for sr in seed_results],
            "checkpoints_ok": [sr["clean"]["cps_ok"]
                               for sr in seed_results],
            "h0_all": [sr["clean"]["h0_all"] for sr in seed_results],
            "probe_accepts": [sr["clean"]["probe_accepts"]
                              for sr in seed_results],
            "max_t": [sr["clean"]["max_t"] for sr in seed_results],
            "mutations": [{k2: sr[k2] for k2 in
                           ("mutation_a", "mutation_b", "mutation_c")}
                          for sr in seed_results],
            "latency": [clean0["latency"]],
            "prediction_scoring": preds, "bars": bars, "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\n{GATE} {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items())
          + f"\nwrote {path}"
          + ("" if smoke else f" and ledger g2_beds.DOC1R")
          + f" in {result['elapsed_s']}s", flush=True)
    return 0 if overall else 1


def main() -> int:
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
