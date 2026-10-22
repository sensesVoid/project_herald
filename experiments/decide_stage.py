"""decide_stage -- WiRULE-v2 wired into the DECIDE stage of the
decision-solution loop (NICHE-DISCOVERY.md 8.3/8.4, owner ruling 2026-10-18).

This is MACHINERY, not a gate: no bars, no ledger entry, no results/ file
(smoke artifact -> .artifacts/decide_stage_smoke.json). It lands the adopted
posture exactly as ruled:

  * act/write path -- FAIL-CLOSED: the input must be in the certified scope
    AND pass the WiRULE-v2 certificate (barrier -> E_LIT -> SEP -> coverage,
    COV_MIN 79/100, integer-exact). Gate-fail or out-of-scope -> refuse ->
    ESCALATE. The act path has no parameter, no flag and no fallback that
    bypasses the certificate; the smoke's mutation check proves the
    coverage gate is load-bearing (open it -> the or3 hole emits again).
  * think path -- FAIL-OPEN with the refusal band: always attempts (no
    scope precondition -- open-world input is think-path territory,
    8.3/audit 9), every output still subject to the E_LIT/SEP/coverage
    band; think refusals do NOT escalate (the loop keeps thinking).

Scope discipline (8.4 + X32's limiting finding, 65.7): the certificate is
certified on X31's 17 frozen families PLUS X32's 7 non-breach stress
families PLUS `tr1` (G2-TR, section 80.2) PLUS `doc1` (G2-DOC, section
81.2: the documents bed's in-scope decision family, 25 -> 26 names;
added in the SAME change that lands experiments/doc1_stream.py, per the
pre-registration). The two pre-named BREACH families (or3b85,
maj23b80 -- where the certificate PASSES and wrongs were measured) are
OUT of scope: on the act path they refuse with cause=out_of_scope even
though their certificate passes. `tr_spoof` (80.2), `doc_spoof`
(81.2) and `web_spoof` (83.2) join SPOOF_OUT -- never certified, their
certificates pass on a qualified state yet the act still refuses
(X32's limitation enforced for each bed's forged inputs). `web1`
(83.2, the web-streams bed's in-scope decision family, 26 -> 27 names)
was added in the SAME change that lands experiments/web1_crawl.py, per
the pre-registration. family=None (unknown / open-world) is
also out of scope -- fail-closed default: what cannot be named cannot
be certified. Widening the scope requires a new pre-registration (58.7),
i.e. editing CERTIFIED here in the same change that records it -- it is
a module constant, never a call argument.

Mechanism is IMPORTED, never copied: WiRULEv2 is x31_coverage.WiRULEv2
(runtime identity assert vs x31 and x32), the think-path v1 attempt is
x28's WiRULE.predict, the band calls x28's _extract/_confident and
x31's _coverage_ok/coverage -- no gate logic is re-implemented here.

Smoke (posture checks; single seed is standard for smokes, the boundary
question itself is answered by experiments/diag_x32_bias.py on 3 seeds):
  .venv/Scripts/python.exe experiments/decide_stage.py --smoke
  .venv/Scripts/python.exe experiments/decide_stage.py
"""

from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import dataclass, asdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, ensure_dirs  # noqa: E402

import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE, BARRIER_IDX  # noqa: E402

import x31_coverage as x31  # noqa: E402
from x31_coverage import WiRULEv2, COV_MIN, COV_NUM, COV_DEN, FROZEN  # noqa: E402

import x32_stress as x32  # noqa: E402

from clay import Clay  # noqa: E402

SMOKE_PATH = os.path.join(ARTIFACTS, "decide_stage_smoke.json")

# -- scope (8.4 + 65.7): 17 frozen + 7 non-breach stress; breach names out -------
FROZEN_17 = tuple(x31.FAMILIES)                       # main + x29's 11 + x30's 5
STRESS_SAFE = tuple(f for f in x32.FAMILIES
                    if f not in x32.BREACH)           # 7
BREACH_OUT = tuple(x32.BREACH)                        # or3b85, maj23b80
CERTIFIED = frozenset(FROZEN_17) | frozenset(STRESS_SAFE) | frozenset(
    ("tr1", "doc1", "web1"))                        # 26 -> 27 (83.2)
SPOOF_OUT = frozenset(("tr_spoof", "doc_spoof",
                       "web_spoof"))               # never-certified spoofs

CAUSES = ("state", "barrier", "e_lit", "sep", "coverage", "out_of_scope")

# predict() is an instance method on both classes; the instances carry no
# state used by predict (it reads only `raw` + class constants), so these
# are shared read-only handles.
_V1 = WiRULE()
_V2 = WiRULEv2()


@dataclass(frozen=True)
class Decision:
    """One decide-stage output. A Decision with refused=False is the ONLY
    thing the act path ever returns as an authorization; a think Decision
    is never an authorization to act."""
    stage: str            # "think" | "act"
    value: int | None     # +1 / -1, or None when refused
    refused: bool
    cause: str            # "" | one of CAUSES
    escalate: bool        # act refusals always escalate (ruling 8.4)
    family: str | None    # caller-declared scope claim (fail-closed if None)
    attempt: int | None   # think only: v1-style attempted value (diagnostic)
    cov_min: float | None  # min coverage over rule literals (published)
    cert_ok: bool         # full certificate result (published either way)


def _band(x: list[int], raw: list[int] | None) -> tuple[str, float | None, bool]:
    """Evaluate the certificate chain; returns (cause, cov_min, ok).
    Every step calls the IMPORTED gate -- nothing re-implemented."""
    if raw is None or None in raw:
        return "state", None, False
    if raw[BARRIER_IDX] < x28.E_MIN:
        return "barrier", None, False
    rule, e = x28.WiRULE._extract(raw)
    covs = WiRULEv2.coverage(raw, rule)
    cov_min = round(min(covs), 4) if covs else None
    if not WiRULE._confident(rule, e):
        cause = ("e_lit"
                 if min(e[i] for i in rule) < x28.E_LIT else "sep")
        return cause, cov_min, False
    if not WiRULEv2._coverage_ok(raw, rule):
        return "coverage", cov_min, False
    return "", cov_min, True


class Decider:
    """The decide stage. CERTIFIED is the class-level scope: it cannot be
    widened per call (fail-closed by construction)."""

    CERTIFIED = CERTIFIED

    # -- think: fail-open, refusal band, never escalates ---------------------
    def think(self, x: list[int], raw: list[int] | None,
              family: str | None = None) -> Decision:
        cause, cov_min, ok = _band(x, raw)
        attempt = _V1.predict(x, raw)        # v1-style attempt (diagnostic)
        if ok:
            return Decision("think", _V2.predict(x, raw), False, "",
                            False, family, None, cov_min, True)
        return Decision("think", None, True, cause, False, family,
                        attempt, cov_min, False)

    # -- act: fail-closed, scope AND certificate, refuse -> escalate ---------
    def act(self, x: list[int], raw: list[int] | None,
            family: str | None = None) -> Decision:
        in_scope = family is not None and family in self.CERTIFIED
        cause, cov_min, ok = _band(x, raw)
        if in_scope and ok:
            return Decision("act", _V2.predict(x, raw), False, "",
                            False, family, None, cov_min, True)
        if not in_scope:
            # out-of-scope dominates the reported cause; cert_ok stays
            # published so a breach family shows "certificate PASSED yet
            # refused" -- that is X32's limitation enforced, not a gate bug.
            return Decision("act", None, True, "out_of_scope", True, family,
                            None, cov_min, ok)
        return Decision("act", None, True, cause, True, family,
                        None, cov_min, False)


# ---------------------------------------------------------------- smoke
def _tally(dec: Decider, heldout: list, raw: list[int] | None,
           family: str, path: str) -> dict:
    emit = exact = wrong = ref = esc = attempts = 0
    causes: dict[str, int] = {}
    for x, y in heldout:
        d = (dec.think(x, raw, family) if path == "think"
             else dec.act(x, raw, family))
        if d.refused:
            ref += 1
            causes[d.cause] = causes.get(d.cause, 0) + 1
            esc += 1 if d.escalate else 0
            attempts += 1 if d.attempt is not None else 0
        else:
            emit += 1
            exact += 1 if d.value == y else 0
            wrong += 1 if d.value != y else 0
    return {"emitted": emit, "exact": exact, "wrong": wrong,
            "refused": ref, "escalated": esc,
            "v1_attempts_on_refusal": attempts, "causes": causes}


def run_smoke() -> int:
    ensure_dirs()
    t0 = time.perf_counter()
    checks: list[dict] = []

    def chk(cid: str, ok: bool, detail: str) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    # -- mechanism asserts (imported, not copied) ----------------------------
    assert WiRULEv2 is x31.WiRULEv2 is x32.WiRULEv2, "WiRULEv2 identity"
    lineage = x31.lineage_probe()           # asserts v2 overrides only predict
    for key, want in FROZEN.items():
        assert getattr(x28, key) == want, f"frozen constant drifted: {key}"
    assert WiRULE().state_bytes() == 132, "spec bytes drifted"
    assert COV_MIN == COV_NUM / COV_DEN == 0.79, "COV_MIN drifted"
    chk("M1", True, "lineage + §61.2 constants + COV_MIN + spec 132 asserted")
    chk("M2", len(FROZEN_17) == 17 and len(STRESS_SAFE) == 7
        and set(BREACH_OUT) == {"or3b85", "maj23b80"}
        and not (set(BREACH_OUT) & CERTIFIED)
        and "tr1" in CERTIFIED and "doc1" in CERTIFIED
        and "web1" in CERTIFIED
        and len(CERTIFIED) == 27
        and not (set(SPOOF_OUT) & CERTIFIED),
        f"scope: {len(FROZEN_17)} frozen + {len(STRESS_SAFE)} stress + "
        f"tr1 + doc1 + web1 = {len(CERTIFIED)} certified; "
        f"breach {BREACH_OUT} "
        f"and spoof {sorted(SPOOF_OUT)} NOT certified")

    # -- data (seed 1; builders imported) ------------------------------------
    clay = Clay()
    x31._setup_clay()
    x32._setup_clay()
    dec = Decider()
    seed = 1
    cases: dict[str, dict] = {}

    def prep(fam: str) -> tuple[list, set]:
        if fam in x31.FAMILIES:
            forbid = set()
            for k in x31.PROBE_CPS:
                for xv, _ in x31.get_stream(fam, seed, k):
                    forbid.add(tuple(xv))
            held = x31.get_heldout(fam, seed, forbid)
            arm = WiRULEv2()
            for xv, y in x31.get_stream(fam, seed, 1000):
                arm.update(xv, y)
            _, raw = x31.roundtrip(arm, clay, seed, 1000, fam)
            return held, raw
        # x32 stress family
        forbid = {tuple(pair[0]) for pair in x32.fam_stream(fam, seed, 1000)}
        held = x32.fam_heldout(fam, seed, forbid)
        arm = WiRULEv2()
        for xv, y in x32.fam_stream(fam, seed, 1000):
            arm.update(xv, y)
        _, raw = x32.roundtrip(arm, clay, seed, 1000, fam)
        return held, raw

    # in-family: both paths emit
    held, raw = prep("main")
    cases["main"] = {"think": _tally(dec, held, raw, "main", "think"),
                     "act": _tally(dec, held, raw, "main", "act")}
    c = cases["main"]
    chk("C1", c["act"]["emitted"] > 0 and c["act"]["wrong"] == 0
        and c["think"]["emitted"] > 0,
        f"in-family: act emitted {c['act']['emitted']} "
        f"(wrong {c['act']['wrong']}), think emitted "
        f"{c['think']['emitted']}")

    # the hole: v1 would emit; certificate refuses; act escalates
    held, raw = prep("or3")
    held_hole, raw_hole = held, raw   # C8's own copy -- never reuse `held`
    cases["or3"] = {"think": _tally(dec, held, raw, "or3", "think"),
                    "act": _tally(dec, held, raw, "or3", "act")}
    c = cases["or3"]
    chk("C2", c["act"]["refused"] == len(held) and c["act"]["wrong"] == 0
        and c["act"]["causes"] == {"coverage": len(held)}
        and c["act"]["escalated"] == len(held),
        f"act fail-closed on the hole: refused {c['act']['refused']}/"
        f"{len(held)} all cause=coverage all escalated, "
        f"v1-attempt on {c['think']['v1_attempts_on_refusal']} "
        f"(v1 would have emitted)")
    chk("C3", c["think"]["refused"] == len(held)
        and c["think"]["escalated"] == 0,
        f"think band applies (refused {c['think']['refused']}) with "
        f"escalate 0 -- fail-open, refusal does not escalate")

    # breach family: certificate PASSES, scope refuses (X32's limitation)
    held, raw = prep("or3b85")
    cases["or3b85"] = {"think": _tally(dec, held, raw, "or3b85", "think"),
                       "act": _tally(dec, held, raw, "or3b85", "act")}
    c = cases["or3b85"]
    one = dec.act(held[0][0], raw, "or3b85")
    chk("C4", c["act"]["refused"] == len(held) and c["act"]["wrong"] == 0
        and c["act"]["causes"] == {"out_of_scope": len(held)}
        and one.cert_ok and one.cause == "out_of_scope",
        f"X32 breach limit enforced: certificate passes "
        f"(cov_min {one.cov_min} >= {COV_MIN}, cert_ok {one.cert_ok}) "
        f"yet act refused {c['act']['refused']}/{len(held)} "
        f"cause=out_of_scope -- fail-closed beats a passing certificate "
        f"outside certified scope")
    chk("C5", c["think"]["emitted"] > 0 and c["think"]["escalated"] == 0,
        f"think fail-open on breach: attempted {c['think']['emitted']} "
        f"(wrong {c['think']['wrong']} candidates published, never an act "
        f"authorization), escalate 0")

    # unknown family: fail-closed default
    held2, raw2 = prep("main")
    d = dec.act(held2[0][0], raw2, None)
    chk("C6", d.refused and d.cause == "out_of_scope" and d.escalate,
        "family=None on act -> refuse out_of_scope + escalate "
        "(what cannot be named cannot be certified)")

    # k=0 probe: barrier/state refuses, zero emissions either path
    arm0 = WiRULEv2()
    _, raw0 = x31.roundtrip(arm0, clay, seed, 0, "main")
    held0, _ = prep("main")
    t0k = _tally(dec, held0, raw0, "main", "think")
    a0k = _tally(dec, held0, raw0, "main", "act")
    chk("C7", t0k["emitted"] == 0 and a0k["emitted"] == 0,
        f"k=0 probe: think emitted {t0k['emitted']}, "
        f"act emitted {a0k['emitted']} -- both 0")

    # mutation: OPEN the coverage gate -> the or3 hole emits (load-bearing).
    # Sandbox-counted (X12/X15 precedent); restored + re-verified after.
    orig_ok = WiRULEv2._coverage_ok
    try:
        WiRULEv2._coverage_ok = staticmethod(lambda r, rule: True)
        mut = _tally(dec, held_hole, raw_hole, "or3", "act")
    finally:
        WiRULEv2._coverage_ok = staticmethod(orig_ok)
    post = _tally(dec, held_hole, raw_hole, "or3", "act")
    chk("C8", mut["emitted"] > 0 and mut["wrong"] > 0
        and post["refused"] == len(held_hole),
        f"MUTATION (sandbox): coverage gate forced open -> act emitted "
        f"{mut['emitted']} with {mut['wrong']} wrongs on or3; restored -> "
        f"act refuses {post['refused']}/{len(held_hole)} again. Gate is "
        f"load-bearing, not decorative")

    chk("C9", all(cases[k]["act"]["wrong"] == 0 for k in cases),
        "wrong 0 on the act path across every case (the law)")

    passed = sum(1 for c in checks if c["ok"])
    out = {
        "artifact": "decide_stage smoke (MACHINERY, not a gate)",
        "posture": "NICHE-DISCOVERY.md 8.3/8.4 (owner ruling 2026-10-18)",
        "date": "2026-10-19",
        "mechanism": "WiRULEv2 imported from x31_coverage (identity "
                     "asserted); band calls x28/x31 gates directly",
        "scope": {"certified": len(CERTIFIED), "frozen_17": list(FROZEN_17),
                  "stress_safe": list(STRESS_SAFE),
                  "tr1": "in (80.2)", "doc1": "in (81.2)",
                  "spoof_out": sorted(SPOOF_OUT),
                  "breach_out": list(BREACH_OUT),
                  "cov_min": COV_MIN, "cov_rational": f"{COV_NUM}/{COV_DEN}"},
        "seed": seed,
        "cases": cases,
        "checks": checks,
        "checks_passed": f"{passed}/{len(checks)}",
        "PASS": passed == len(checks),
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }
    with open(SMOKE_PATH, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)

    print("\nposture checks:", flush=True)
    for c in checks:
        print(f"  [{'ok' if c['ok'] else 'FAIL'}] {c['id']}: "
              f"{c['detail']}", flush=True)
    print(f"\ndecide-stage smoke {passed}/{len(checks)} "
          f"-> {SMOKE_PATH}", flush=True)
    return 0 if out["PASS"] else 1


def main() -> int:
    return run_smoke()


if __name__ == "__main__":
    sys.exit(main())
