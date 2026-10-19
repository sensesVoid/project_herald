# OVERFITTING-AUDIT — the X28 WiRULE 1.0000 claim, made checkable

**Date:** 2026-10-17
**Question asked (owner):** *"Did you ensure that this is not overfitting?"*
**Subject:** X28 WiRULE result — acc@1000 = 1.0000, wrong 0
(`results/x28_wirule.json`, ledger `goal_gates.X28`).

**Verdict (one line):** instance memorization, train/test leakage and
test-set tuning are each ruled out by measurement or protocol; **family
fit is real, disclosed, and untested — named X29 (derivation §62) as the
gate that must test it.**

---

## 1. Instance leakage — heldout disjoint from EVERY checkpoint stream

Procedure (re-runnable, see §4): per seed, rebuild the union of all four
checkpoint streams with the X20 helpers (`make_stream(s, k)` for
`k ∈ {0, 10, 100, 1000}`), then rebuild the heldout set the runners use
(`make_heldout(s, forbid)`) and test set-disjointness.

| seed | stream union | heldout | disjoint | heldout distinct |
|---|---|---|---|---|
| 1 | 1106 | 500 | **True** | True |
| 2 | 1107 | 500 | **True** | True |
| 3 | 1107 | 500 | **True** | True |

Not one evaluated vector was ever in a feedback stream — for every
runner of the series (they all build `forbid` identically from
`x20_learn_probe.make_stream` before drawing heldout).

## 2. Label determinism — 1.0000 is the Bayes-correct answer, not memorization

Procedure: per seed, check every heldout label against the seed's hidden
rule (`hidden_rule` + `satisfied`).

- seed 1: **500/500** follow the rule
- seed 2: **500/500**
- seed 3: **500/500**

Labels are deterministic with zero noise. On a realizable, noiseless
class, a learner that recovers the *true rule* **must** score 1.0 on
unseen vectors — and X28's extraction diagnostic shows it recovered the
true rule exactly on all 3 seeds (`[2,14,31]`, `[13,14,27]`,
`[3,9,20]`). The gate therefore measures rule recovery, not fitting of
idiosyncrasies.

## 3. State introspection — no per-instance storage exists

Procedure: train `WiRULE` on the full k=1000 stream, inspect
`fields()` / `state_bytes()`.

- fields = **72** (64 literal counters + barrier t + 7 pad), spec =
  **132 B**, counter max = **500** (= per-class exposure, exactly), t =
  **1000**, distinct counter values = 42.

The entire knowledge is 64 scalars aggregated over examples. There is
no array anywhere in which training vectors could be stored —
memorization is structurally impossible, not merely unobserved.

## 4. Protocol evidence (no test-set tuning)

- GAP-10 discipline: all bars **and** all constants (C_CAP 511,
  E_MIN 500, ARITY 3, E_LIT 64, SEP_MIN 64) were frozen in
  `derivation.md` §61 **before** `experiments/x28_wirule.py` existed;
  constants derived analytically (binomial σ ≈ 16 under the frozen
  population design), never fitted to outcomes.
- The protocol has demonstrated teeth: eight consecutive honest FAILs
  (X20–X27) were published before the first PASS.

## 5. Reproduce this audit

Run from the project root (Python of `.venv`):

```python
import sys, os
sys.path.insert(0, os.path.join('.', 'src')); sys.path.insert(0, './experiments')
from x20_learn_probe import make_stream, make_heldout, hidden_rule, satisfied, CHECKPOINTS
from x28_wirule import WiRULE

for s in (1, 2, 3):
    forbid = set()
    for k in CHECKPOINTS:
        for x, _y in make_stream(s, k):
            forbid.add(tuple(x))
    held = make_heldout(s, forbid)
    held_set = {tuple(x) for x, _y in held}
    assert held_set.isdisjoint(forbid) and len(held_set) == 500
    on, off = hidden_rule(s)
    ok = sum(1 for x, y in held if (1 if satisfied(x, on, off) else -1) == y)
    print(s, 'rule-consistent:', ok, '/500')

a = WiRULE()
for x, y in make_stream(1, 1000):
    a.update(x, y)
f = a.fields()
print('fields', len(f), 'spec', a.state_bytes(), 'counter max', max(f[:64]), 't', f[64])
```

Last executed: 2026-10-17, exit 0, outputs as in §1–§3.

## 6. What this audit does NOT cover (the open edge)

**Family fit.** WiRULE was built knowing the benchmark's concept class
(arity-3 conjunction over literal slots, known ARITY 3 — disclosed in
derivation §61.5). The audit is on-distribution by nature and says
nothing about unknown rule arity, other logical shapes (disjunction,
majority), label noise, or open-world inputs. That boundary is exactly
what **X29 (derivation §62)** pre-registers: unknown arity + mixed
shapes + noisy labels + adversarial bit-flip heldout, with WiRULE's
constants frozen byte-identical (imported from the X28 runner).

*Related records:* `derivation.md` §61.8 (X28 outcome incl. the flip
prediction correction), §62 (X29 pre-registration), this file.

---

## 7. X29 addendum -- the family-fit edge, MEASURED (2026-10-17)

**Gate:** X29 (`derivation.md` §62), mechanism byte-identical to X28
(runtime-asserted), 11 probe families, 3 seeds, 66 rows,
`results/x29_generalization.json`, ledger `goal_gates.X29`.
**Verdict: FAIL on the safety bar (X29-1) only; 11/11 pre-data
predictions HIT.**

What the four audit-adjacent questions measured:

| question | probe | measured | verdict |
|---|---|---|---|
| instance memorization? | adversarial bit-flip sets (500 kept/seed, zero train overlap) | **1.0000, wrong 0** | NO memorization -- audit §3's structural claim now has a measured consequence |
| label-noise overfit? | 10% / 30% / 50% training noise, clean heldout | 1.0000 / 1.0000 / full refusal | robust while evidence lasts, refuses when evidence is gone |
| unknown arity? | arity 1, 2, 4, 5 conjunctions | wholesale refusal, wrong 0 | SAFE (confidence detected the mismatch) |
| other shapes? | or2, or3, maj23 | or2 safe-refusal; **or3 627 wrong, maj23 552 wrong** (seed-consistent) | **UNSAFE on conjunctive-evidence shapes** |

**Updated verdict of the audit as a whole:** leakage, tuning and
memorization remain ruled out (now additionally *measured* on
adversarial neighbors); the disclosed family-fit risk **materialized at
a precise boundary** -- WiRULE's confidence gates detect arity/evidence
mismatch but not SHAPE mismatch, so out-of-family safety holds on 7 of
9 shape/arity probes and fails where a non-conjunctive concept presents
conjunction-like literal evidence. Scope of the X28 1.0000 claim is
therefore: *perfect within the frozen family, safe-refusing across most
of the boundary, wrong on disjunctive/majority shapes -- measured,
predicted pre-data, and recorded.*

Re-run: `experiments/x29_generalization.py` (asserts the §61.2 constants
before running; last run 2026-10-17, exit 1 = honest gate FAIL).

---

## 8. X30 addendum -- boundary EXTENDED and the hypothesis confirmed (2026-10-17)

**Gate:** X30 (`derivation.md` §63), five new shapes, same frozen
mechanism, 60 rows, `results/x30_boundary.json`, ledger
`goal_gates.X30`. **Verdict: FAIL on safety (impl3's 588 wrongs);
5/5 pre-data predictions HIT -- 16/16 across X29+X30.**

| shape | strong literals | measured | status |
|---|---|---|---|
| xor2 / xnor2 (parity) | 0 | full refusal, wrong 0 | safe |
| impl2 (2-lit implication) | 2 | full refusal, wrong 0 | safe |
| or4 (4-way disjunction) | 4 near-tied | full refusal (SEP), wrong 0 | safe |
| impl3 (3-lit implication) | 3 + noise 4th | **588 wrong, acc 0.608** | **UNSAFE -- predicted** |

**Updated audit verdict:** across 16 measured probe families the
family-fit boundary is now sharp: **unsafe exactly where a
non-conjunctive concept presents ~3 strong literals with a noise 4th
(or3 627 / maj23 552 / impl3 588 wrongs, seed-consistent); safe at 0-2
strong, 4+ near-tied, parity, heavy noise, in-family, and adversarial
neighbors (1.0000).** The X28 1.0000 claim stands with a measured
boundary; the redesign target (coverage confidence -- true rule
literals appear in 100% of positives, no unsafe shape reaches that) is
pre-registered as WiRULE-v2 in §64.

Re-run: `experiments/x30_boundary.py` (§61.2 asserts; last run
2026-10-17, exit 1 = honest gate FAIL).

## 9. X31 addendum -- the hole CLOSED by a pre-registered redesign (2026-10-18)

WiRULE-v2 (subclass of the landed WiRULE + ONE coverage condition,
COV_MIN = 0.79 frozen pre-data, integer-exact 79/100 in the gate path)
ran per §64: **X31 PASS -- wrong 0 across all 17 frozen families /
102 rows; or3, maj23, impl3 each 1500/1500 refused, 0 confident
wrongs** (v1: 627 / 552 / 588). **17/17 §64.3 predictions HIT.**
Continuity kept: main / adversarial / noise10 all 1.0000; noise30
1.0000 (the admitted ~4% kept-side refusal risk NOT realized).

Discipline evidence (anti-overfitting):
- bars, 17 populations, predictions AND COV_MIN all frozen before any
  runner existed (§64.7), including the logged 20 -> 17 count correction
  made while `x31_coverage.py` was still absent -- no data seen;
- runner not edited between smoke (exit 0) and full (exit 0);
- predictions scored as evidence, NOT pass bars (disclosed pre-data
  in §64.3); no in-section retune of COV_MIN happened or was needed
  (§64.5 honest-outcome rule intact);
- v1 vs v2 rows are directly diffable: x29:/x30:/x20: builders
  imported, vectors bit-identical to X29/X30.

Open edge (unchanged): 17 frozen families only; COV_MIN's kept-side
margin is analytic (single design point); adversarial remains
bit-flips of seen vectors (58.7 scope). The §8.3 fail-safe ruling
(NICHE-DISCOVERY.md) therefore has a certificate for THIS family set
only -- open-world input stays think-path territory.

Re-run: `experiments/x31_coverage.py` (61.2 + COV_MIN asserts; last run
2026-10-18, exit 0 = PASS).
