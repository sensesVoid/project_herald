# Herald-P — Product Specification (Python Build Lane)

**Status:** published 2026-10-25, Build phase (rev 2, after the owner audit
of the product framing). This document describes the Python-built line of
the Herald product for its future readers. It is a product summary: the
authoritative acceptance criteria live in the frozen research record
(`specs/AGI_DERIVATION.md` and the release board `specs/AGI_CHECKLIST.md`),
and this spec only cites them — it never creates or amends a threshold.

---

## 1. What Herald is

**Herald is an AI model and an AGI aspirant** — not a decision engine, not
a classifier. The project's own position statement (owner, 2026-10-19,
recorded on the release board) defines it:

> *an AGI that doesn't consume bytes to learn — it uses shapes to
> represent knowledge and follows the loop end to end: think → decide →
> act → debug/solve → repeat → complete. The unit of progress is a
> validated decision, never an emitted token.*

And the program's stated goal (the live spec, `specs/AGI_PROPOSAL.md`,
header): *"Goal: Artificial General Intelligence. Aspiration:
Super-intelligence."* with the core claim that a fixed-size, byte-neutral
substrate can support both fast intuition (System 1) and deep deliberation
(System 2), validated end to end, without growing.

Herald is a **neuro-symbolic model**: it combines a **weightless neural
network (WNN) — WiRULE, the landed learning core** (per-class literal
counters, fixed-size state of 132 B, gradient-free per-sample updates,
regenerated-rule readout; the learning-mechanism gate series X28/X31 and
the zero-byte composition ZB1 all passed on it) with the **HDC/VSA shape
memory — the Clay** (65,536-coordinate ternary superposition memory;
shapes regenerate from compact generators, never stored expanded).
WiRULE *identifies* the right shape; the Clay *becomes* it — and neither
part grows. The model in full: it comprehends (text → shapes → questions
answered), learns continuously, reasons in two modes, generates (words →
sentences → math → code → scientific finding), acts on goals, calibrates
itself, and unlearns exactly. What other machines do with a growing pile
of trained weights, Herald does by **activating, composing, and reasoning
over reconstructable concept shapes** inside a workspace that never
grows.

## 2. The two systems (the architecture's spine)

Herald's single most important design decision is that fast and deep
cognition are **two measured systems on one shared substrate**, neither of
which grows:

- **System 1 — fast, typed, calibrated decisions.** The intuition path:
  pattern-matched answers as *typed decisions* (choice / score / refuse)
  with calibrated confidence, option-order-stable, refusing in well under
  10 ms. Landed: typed API 100%, calibration error (ECE) 0.0 on the test
  population, order stability 0% (research §88, G7).
- **System 2 — deliberate multi-step reasoning.** The deliberation path:
  goal composition, hypothesis generation and testing, backtracking when
  stuck, self-reflection that corrects its own earlier calls, and
  chain-of-thought emission (each step itself a validated shape).
  Landed: composed goals 9/9 bars, reasoning traces with validated steps
  (research §88 + §93).

The split is what makes the fixed substrate scale: System 1 handles the
99% of moments that are pattern-matchable, System 2 the 1% that need
deliberation — and both append zero bytes. The research argument for why
this split matters for AGI (a fast-only system is a classifier; a
deliberation-only system is too slow) lives in the release proposal's
"This is the AGI argument" section.

## 3. How a moment of cognition works (the loop)

Herald does not generate text until it stops. It runs a
**decision-solution loop**, per the owner's goal-mechanism ruling
(2026-10-17): **think → decide → act → debug/solve → repeat → complete**.
Concretely: decompose the goal, decide with System 1 (escalate to
System 2 when the evidence is thin), emit only through a validated act,
debug what failed (backtrack is bit-identical and finds an alternate
path), repeat until the goal is truly met, and close the session with the
memory checksum restored. The unit of progress is a **validated
decision** — never an emitted token — and refusals escalate into a
discover-learn-retry chain that turns not-knowing into knowledge in the
same walk.

## 4. Release ladder

| Release | Language | Registered Concepts (floor) | New knowledge sources |
|---|---|---|---|
| **Herald Zero** | Python | ≥ 10,000 | WordNet + ConceptNet + Wikidata (landing-tested via the capacity gate) |
| **Alpha** | Python | ≥ 25,000 + capability tests pass | GO + UMLS + DBpedia (science & medicine) |
| **Beta** | Python | ≥ 50,000 + capability tests pass | ATOMIC + YAGO + curated (approaching the flat cap) |
| **1.0** | Rust | ≥ 50,000 (hierarchical) | shadow build starts during late Beta (see `../HERALD-R/PRODUCT_SPEC.md`) |

Same fixed substrate at every rung; the concept registry grows, the
memory file never does. The lifecycle plan (Build → Registration →
Ladderization → Rust 1.0) is this table's schedule.

## 5. Requirements (product-level; the frozen test record is the authority)

| ID | Requirement | Backed by |
|---|---|---|
| R-P1 | Fixed substrate: 65,536 coordinates; checkpoint file 131,072 B; the 10K capacity test uses 256 hash-partitioned shards (allocated workspace budget 33,554,432 B). | Capacity gate (§107); dimension-scale test (F1b) |
| R-P2 | Zero-growth learning: learning appends **zero bytes**; checkpoint byte-identical; baseline checksum restored on reload — measured as a whole-system composition, not per-component. | Zero-byte gate; the fixed-footprint suite (S-A) |
| R-P3 | Answer-or-defer in BOTH systems: System 1 refuses fast with a cause; System 2 discards any hypothesis that fails validation (fail-closed at every stage). | Open-world test (§84); dual-system API (§88) |
| R-P4 | Every emission validated by the exact kernel; wrong answer count = 0 on every tested arm. | Math (§91), traces (§93), code (§96) |
| R-P5 | Real data only, checksum-pinned; a falsified candidate is rejected by a three-registry cross-check, never silently dropped. | Gap-10 discipline; registry pin (§107.3) |
| R-P6 | One substrate across the ladder; thresholds never reset between rungs; honest failures are published and never re-graded. | Lifecycle record; the dual-record rule |
| R-P7 | Criteria-first: acceptance thresholds freeze before test code exists; later changes need a dated change-log row. | GAP-10; the §-chain precedent |
| R-P8 | Every test script ships a fast self-check ("smoke"); a full-tree regression sweep must pass before any landing. | Sweep instrument (`experiments/build_sweep.py`) |
| R-P9 | The benchmark demonstration runs on genuinely downloaded data under the owner's own dataset account; never simulated. | §90; standing owner ruling |
| R-P10 | The five calibrated capability axes stay measurable at every release: learned-cost counted in concepts not bytes; knowledge reconstructable; the loop runs end to end; safe at the boundary (adversarial inputs can't masquerade as in-scope); forgetting exact. | The self-calibration record (`AGI_BENCHMARK.md`, axes A1–A5, all five suites passed 2026-10-20) |

## 6. Architecture

```
               THE FIXED SUBSTRATE (the whole product; never regrown)
+--------------------------------------------------------------------------------+
| Clay memory: 65,536 coordinates (superposition of concept shapes)              |
| learning state: WiRULE WNN counters, 132 B fixed (identifies which shape)      |
| checkpoint file = 131,072 B (baseline checksum anchors byte-identity)          |
| 256 hash-partitioned shards (capacity-gate layout)                             |
| match-strength scoring (z-score); too weak = refused, never invented            |
+--------------------------------------------------------------------------------+
        | register (concepts in, zero bytes)           | decide
        v                                              v
+--------------------------------------------+    +------------------------------------------------+
| REGISTRATION PIPELINE                      |    | COGNITION LOOP (think -> decide -> act ->      |
|                                            |    | debug/solve -> repeat -> complete)             |
|   real corpora (checksum-pinned manifests) |    |                                                |
|     -> candidate extraction                |    |   System 1: fast, typed, calibrated            |
|     -> three-registry cross-check          |    |     decisions (< 10 ms; order-stable)          |
|     (corrupted -> reject, published)       |    |   System 2: deliberate reasoning               |
|     -> dedup + cross-partition merge       |    |     (compose, hypothesize, backtrack,          |
|     -> register at zero bytes              |    |     self-reflect, emit reasoning traces)       |
|     -> byte-neutrality audit               |    |   refusals escalate -> discover -> learn       |
|     -> refusal-ladder verification         |    |     -> retry, inside the same walk             |
+--------------------------------------------+    +------------------------------------------------+
        | outcomes publish into                        |
        v                                              v
+------------------------------------------------------------------------------------+
| results/results.json   the results record (single source of truth)                 |
| results/<test>.json    each test's landed artifact record                          |
| specs/AGI_CHECKLIST.md the public release board                                    |
| .sqac/project.sqac     the project knowledge index (briefs agents)                 |
+------------------------------------------------------------------------------------+
```

Two measured anchor facts (do not re-derive): the 10,000-concept capacity
gate passed on this exact pipeline (18/18 thresholds, 9/9 mutation probes,
3 seeds), and the archival "1M concepts @ 131 KB" claim is an
**operating-cycle** result (50 resident shapes) — never a
simultaneous-residency proof.

## 7. Build guide

### Phase 0 — close the build-phase floor (in flight)

1. **Clean-tree acceptance sweep** — every landed test's self-check re-runs
   on the cleaned tree (`experiments/build_sweep.py`); publishes
   `results/build_sweep.json`; any break blocks the landing.
2. **Python Reference Freeze** — `experiments/pyref_freeze.py` publishes
   `results/python_reference_freeze.json`: an immutable sha256 manifest of
   the 7 exact source files the product owns as its reference
   implementation (`src/{clay,paths,recall_fresh}.py` +
   `experiments/{m3_shape_bytes,c3_context,x28_wirule,decide_stage}.py`).
   After that milestone, editing any of those 7 files is by itself a new
   disclosed landing plus a fresh sweep — never silent, never a threshold
   change.

### Phase 1 — registration machinery (this lane's first residents)

Extend the measured 10K pattern into registration-scale tooling as a new
pre-registered test family (criteria first, R-P7): three-registry
corroboration, cross-partition merge outside the memory file, and
refusal-ladder verification per new floor — re-checking the refusal
match-score band before freezing new thresholds whenever per-shard loads
grow.

### Phase 2 — Herald Zero assembly (the 10K rung)

Assemble the Herald Zero corpus state from the landed helpers and run the
fixed acceptance suite against it (comprehension, math, code, reasoning
traces, safety probes). The suite is frozen: a rung that misses publishes
the miss as measured.

### Phase 3 — Alpha (25K) and Beta (50K)

Same memory, more registries, same suite; one new pre-registered test per
rung for the new scale. Beta is where the benchmark demo lives and where
the Rust shadow starts building beside it.

### Phase 4 — the benchmark demonstration at Beta

ARC grid puzzles + Humanity's Last Exam, on the same fixed substrate, at
zero appended bytes, answers validated or refused. Two pending owner
decisions: the ARC pick/attempt rule and the HLE
snapshot/subset/terms. Real data only.

### Working conventions for every resident here

- Environment: the project virtualenv (`.venv/Scripts/python.exe`,
  Python 3.11.9 with torch 2.14.1+cu130).
- Test scripts accept `--smoke` (fast self-check) and `--seed` (fixed
  seeds); a smoke run that needs an artifact writes only its own
  `<test>_smoke.json` path (gitignored) and never a test's frozen record.
- Commit messages carry no automated footers; memory notes live
  append-only under `.agent_context/memory/`.

## 8. Decisions pending (product owner)

1. Benchmark-demo inputs: ARC generation/attempt rule + HLE snapshot,
   text-only subset, dataset terms (blocks the Beta demo).
2. Alpha source-list curation order (GO / UMLS / DBpedia beyond the
   lifecycle record's naming).
3. The Rust pull-forward decision, after the benchmark demo measures the
   Python line's latency at 10K+.

## 9. Glossary (research-phase term → product term)

| Research record term | This spec's term |
|---|---|
| gate (G1, G2 ..., X0–X32, M0–M3, S1G–S5G, ...) | release test (full inventory: `results/results.json`) |
| bar / frozen bars | acceptance threshold / frozen criteria |
| PASS/FAIL as measured | measured outcome (never re-graded) |
| SR — shapes registered | Registered Concepts |
| runner | test script |
| smoke | fast self-check |
| ledger (results.json) | results record |
| board card | release-board entry |
| GAP-10 | criteria-first rule (R-P7) |
| zero-byte / digest == H0 | zero-growth learning (R-P2) |
| amendment row | dated change-log entry |
| landing | a test's publication (record + board + brief + commit) |
| freeze | Reference Freeze (immutable manifest milestone) |
| LOOP-1..4 / act() | the cognitive loop and its validated emission |
| S01/S02 (System 1 / System 2) | the fast decision system / the deliberative reasoning system |
| G7 / SY-1..SY-9 | the dual-system capability test (typed API + System 2 reasoning bars) |
| WiRULE / X28 / X31 | the WNN learning core and its gate series (the learning mechanism) |
| ZB1 / FIXED-SIZE-1 | the zero-growth composition test and its recalibrated revision |
| HDC / VSA | hyperdimensional computing / vector-symbolic architecture (the Clay's representation) |
| WNN | weightless neural network (not wavelet) — the neuro part of the neuro-symbolic model |

## 10. Provenance

Derived from: `specs/AGI_PROPOSAL.md` (Goal: AGI; Aspiration:
Super-intelligence; Tasks 1–5; the E/F/S gap taxonomy), the owner's
position statements (the release board `specs/AGI_CHECKLIST.md` and its
captured rulings), `specs/AGI_DERIVATION.md` (§66–§107; the
learning-mechanism series' verdicts are mirrored in
`specs/AGI_FINDINGS.md` §4), `specs/AGI_FINDINGS.md` (the laws, substrate
facts, X20–X32 as "the AGI core", the loop machinery inventory),
`specs/AGI_BENCHMARK.md` (the five calibrated axes), the capacity-gate
record chain, and the sweep instrument. This file is inert to the tests:
no script reads it, no ledger key points at it, and editing it never
moves a threshold.





