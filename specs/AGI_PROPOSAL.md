# AGI_Proposal — Dual-System Architecture for Herald

> **Goal:** Artificial General Intelligence.
> **Aspiration:** Super-intelligence.
> **Core claim:** A fixed-size, byte-neutral substrate can support both fast intuition (System 1) and deep deliberation (System 2), validated end to end, without growing.

---

## Why this proposal

Herald's existing work (LOOP-1 through LOOP-4, NTWD-1, ZERO-BYTE-1, FIXED-SIZE-1, TR-1, DOC-1, WEB-1, CORP-1, AGI Benchmark S-A..S-E) has demonstrated that a fixed 64K ternary substrate ("Clay") can learn, reason, refuse, and unlearn at zero bytes. But the current architecture is implicitly **System-1-heavy**: fast shape matching, single-pass verification, refuse-or-emit decisions. It has System-2 elements (backtracking in LOOP-1, hypothesis resolution in LOOP-3) but they are not first-class, measured capabilities.

Three recent research threads — speculative decoding, Next Concept Modeling (NCM), and decision models (Jev/Laya) — each capture a piece of the dual-system split, but none puts both systems together on a fixed-size substrate. This proposal does.

### The key insight

**Speculative decoding is already a System 1/System 2 split.** The draft model (System 1, fast) proposes; the target model (System 2, deep) verifies. The decoupling of draft quality from final quality means System 1 can be cheap without compromising System 2's correctness. This is the architecture Herald needs.

**NCM's coarse-to-fine hierarchy is System 1 → System 2.** The coarse level (System 1) gives a fast answer; the fine level (System 2) refines it. The "concept" lives in the coarse level; the detail lives in the fine level.

**Jev is System 1 only.** It is a useful benchmark and a useful *component* — but it is not AGI. Herald should *expose* a Jev-style System 1 API as its fast path, while retaining and strengthening its System 2 reasoning loop (which Jev has no equivalent of).

### Why both systems matter for AGI

- **System 1 without System 2 is a classifier.** Jev is impressive but it can't plan, backtrack, or reason. AGI needs deliberation.
- **System 2 without System 1 is too slow.** Pure search over a 64K shape space for every decision is intractable.
- **The dual-system split is the only architecture that scales.** System 1 handles the 99% of decisions that are fast and pattern-matched; System 2 handles the 1% that need deliberation. Both share the same fixed-size substrate. Neither grows.
- **Byte-neutrality applies to both.** System 1 proposals and System 2 verifications both append 0 bytes. The total footprint never increases, no matter how much the system learns or reasons.
- **Validation applies to both.** System 1 decisions are fail-closed (refuse, don't emit). System 2 reasoning is also fail-closed (a hypothesis that doesn't validate is discarded, not acted on).

---

## Task 2 — "Speculative dual-system learning"

**Adapts:** Speculative decoding (ideas 1, 2, 4) + the System 1/System 2 split.

**Goal:** Make the System 1/System 2 split explicit in Herald's learning path. System 1 proposes (fast, cheap, many candidates); System 2 verifies (deep, thorough, one pass). The verify path becomes batched and tree-shaped.

### What it changes (runner-side only, bars untouched)

- System 1 arm proposes a *tree* of candidate shapes (adaptive draft length, analogous to SD).
- System 2 validator verifies the whole tree in one pass; accepted leaves feed the learned state; rejected leaves are discarded with cause.
- Proposal (System 1) and verifier (System 2) are decoupled: a cheaper arm (fewer bits, smaller t) proposes; the validator holds the bar. (SD's headline: draft quality ≠ speculative quality.)
- Batch validation across a phase's records instead of per-item serial calls.

### Frozen bars (rough)

- SS-1: tree-verify produces ≥ the same emission count as serial verify, at wrong 0.
- SS-2: adaptive draft length reduces validator calls by ≥ 2× on the smoke slice.
- SS-3: cheaper proposal arm (half the bits) still crosses E_MIN at the same t (within 5%).
- SS-4: 0 bytes appended (inheritance from ZERO-BYTE-1).
- SS-5: sandbox byte-identical at every checkpoint.
- SS-6 (new, S1/S2): System 1 proposal latency < 10% of System 2 verification latency per act.

### Mutations

- (a) Poisoned System 1 arm → tree collapses to 0 emissions at wrong 0.
- (b) Validator threshold raised → all proposals refused, 0 wrong emissions.
- (c) Proposal arm bits halved → still crosses barrier (proves decoupling).

### Dependencies

Builds on existing LOOP/CORP machinery. No spec changes.

### Effort and order

Medium. **First** (lowest risk, highest throughput payoff, and it establishes the S1/S2 split that Tasks 2 and 3 build on).

---

## Task 3 — "Coarse-to-fine concept hierarchy"

**Adapts:** NCM (idea 3) + System 1 → System 2.

**Goal:** Replace Herald's flat 64K vector with a *learned hierarchy of fixed-size resolutions* — coarse concept (System 1, fast refusal) first, fine details (System 2, exact answer) on demand. Parts A (lemmas) and B (fields) become levels 1 and K of a learned hierarchy instead of an accidental 2-part split.

### What it changes

- Shapes become multi-level: r₁ (coarse, small, System 1) → r_K (fine, 64K, System 2). Each level is a fixed-size vector; the hierarchy is fixed-size at every level.
- "Is this the right concept?" is answerable from r₁ alone (cheap refusal before materializing the full shape) — this is System 1 doing its job.
- Collation (GA-5) becomes coarse-to-fine reconstruction: coarse match first, fine merge only if coarse passes — System 1 gates System 2.
- New bar: coarse-level refusal rate ≥ 90% of full-level refusals, at < 10% of the compute.

### Frozen bars (rough)

- CF-1: coarse level alone refuses ≥ 90% of the concepts the full level refuses.
- CF-2: coarse-level compute < 10% of full-level compute per act.
- CF-3: full hierarchy reconstructs bit-exactly (same digest as flat 64K).
- CF-4: 0 bytes appended (inheritance).
- CF-5: sandbox byte-identical at every checkpoint.
- CF-6 (new, S1/S2): System 1 coarse level never blocks System 2 fine level from running when invoked directly.

### Mutations

- (a) Coarse codebook corrupted → full-level refusals rise (proves coarse is load-bearing).
- (b) Fine level skipped → collation fails (proves fine is needed for exactness).
- (c) Hierarchy depth doubled → compute scales sub-linearly (proves the hierarchy pays for itself).

### Dependencies

Deep architectural change. Should follow Task 2 (so the verify path is already batched). Touches the shape representation — highest risk.

### Effort and order

High. **Second** (after Task 2 stabilizes).

---

## Task 4 — "Dual-system reasoning and decision API"

**Adapts:** Decision models (ideas 5, 6, 7, 8) + System 2 reasoning.

**Goal:** Expose Herald as a complete dual-system capability — System 1 (fast, typed, calibrated decisions) AND System 2 (deliberate multi-step reasoning, planning, hypothesis testing) — both byte-neutral, both validated. This is the AGI surface, not just a decision API.

### System 1 path (fast, automatic)

- Jev-style API: choice / score / noul primitives with calibrated probabilities (not raw z-scores). Target: ECE < 0.06 (matching Jev's published 0.0588).
- Option-order robustness: validation votes over permutations; order-stability bar < 5% (vs. Laya's 30%).
- Channel-aware posture: out_of_scope becomes channel-conditioned.
- Latency target: < 10ms per decision (vs. Jev's 70–500ms).

### System 2 path (slow, deliberate)

- Multi-step reasoning: compose goals, backtrack when stuck, test hypotheses, select the best. (LOOP-1 already has backtrack and composition — make it explicit and measured as a System 2 capability.)
- Hypothesis testing: propose multiple hypotheses (System 1), evaluate each (System 2), select with calibrated confidence.
- Self-reflection: the system examines its own decisions and corrects (already partially in LOOP-3's resolve chain — make it a measured bar).
- Deliberate search over the shape space: when System 1 refuses, System 2 can do a deeper search before escalating.

### Frozen bars (rough)

- SY-1: System 1 API returns valid typed distributions for choice/score/noul on 100% of inputs.
- SY-2: calibrated ECE < 0.06 on held-out (matching Jev's published figure).
- SY-3: option-order permutation changes < 5% of decisions.
- SY-4: channel-aware posture reduces false refusals by ≥ 20% on multi-channel inputs, at wrong 0.
- SY-5: System 2 multi-step reasoning solves ≥ 90% of composed goals at wrong 0 (building on LOOP-3's 54/54).
- SY-6: System 2 hypothesis testing selects the correct hypothesis ≥ 95% of the time on held-out.
- SY-7: System 2 self-reflection corrects ≥ 80% of initially-wrong decisions.
- SY-8: 0 bytes appended (inheritance).
- SY-9: System 2 latency published (no hard bar — it's slow by design, but must be measured).

### Mutations

- (a) Calibration set poisoned → ECE degrades, flagged.
- (b) Option order shuffled → System 1 decisions stable.
- (c) Channel flipped → posture adjusts.
- (d) System 2 hypothesis set corrupted → System 2 selects correctly from remaining (proves robustness).

### Dependencies

Builds on existing act() interface. System 2 bars build on LOOP-3/LOOP-4 machinery. Calibration requires a held-out set — needs owner ruling (see open questions).

### Effort and order

Medium-high. **Can run in parallel with Task 2**; System 2 bars can be defined early (they build on existing LOOP work).

---

## Task 1 — "Scan-time learning" (the unlock)

**Goal:** Make learning happen during scanning, not in a separate training phase. The scan *is* the learning. Zero bytes appended. No upfront validation. No binary eager/lazy split.

### The problem it solves

Current Herald validates every concept during scan (multi-source voting, confidence checks, refusal gating). This makes scanning **slow** because every concept goes through a validation pipeline. Scan-time learning removes this bottleneck by deferring validation to re-encounter.

### The mechanism: uniform single-pass validation with confidence accumulation

**During scan (uniform, single pass):**
- Read → shape → single-source check → store at initial confidence → next
- Every concept gets exactly **one cheap validation** (not multi-source voting, not zero)
- If the single-source check passes → store at confidence 0.4
- If it fails → store at confidence 0.1 (tentative, likely wrong)
- No refusal gating during scan. No multi-source voting. No choosing which concepts get what.

**On re-encounter (accumulate evidence):**
- Compare stored shape to new evidence
- Match → confidence += 0.2 (boost) — two matching re-encounters promote from 0.4 to 0.8 (emit)
- Mismatch → correct shape + reset confidence to 0.3
- No match → mark refuted, confidence = 0
- Staleness decay: confidence -= 0.05 per scan without re-encounter (0.4 → 0.3 in 2 scans)

**On query (gate by confidence):**
- Confidence ≥ 0.7 → emit (trusted)
- Confidence 0.3–0.7 → refuse with cause "low_confidence" (tentative)
- Confidence < 0.3 → refuse with cause "unvalidated" (untrusted)

**Staleness decay:** Confidence decreases over time without re-encounter. Unvalidated beliefs fade.

### Why this is the middle ground

| Property | Pure eager | Uniform single-pass (new) | Pure lazy |
|---|---|---|---|
| Scan speed | Slowest | Fast | Fastest |
| Validation during scan | Multi-source | Single-source | None |
| Trustworthiness | Highest | Medium | Lowest |
| Binary choice? | No | No | No |
| Confidence model | Binary (valid/invalid) | Continuous (0.0–1.0) | Binary (0 or boosted) |

No binary "eager vs lazy" split. Every concept gets the same treatment. Confidence is continuous — it grows with evidence, not with a pass/fail gate.

### Why this is the fastest possible (that's still trustworthy)

- **Slower than pure lazy** — single-source check adds a small constant to scan time
- **Faster than pure eager** — single-source check is ~10× cheaper than multi-source voting
- **More trustworthy than pure lazy** — every concept gets at least one validation
- **Less trustworthy than pure eager** — single-source check can be fooled (but re-encounter catches it)

This is the **Pareto frontier**: you can't get more trustworthy without being slower, and you can't get faster without being less trustworthy. It's the best point on the speed-trustworthiness curve.

### The "false belief" handling

A wrong shape stored at confidence 0.5 will be refused (threshold 0.7) until re-encounter validates it. If it's never re-encountered, it stays at 0.5 — inert, not harmful, but wasted space. Staleness decay eventually drops it to 0.3 (unvalidated), freeing the slot.

This is the human-like behavior: we hold beliefs with varying confidence, update them on new evidence, and let unvalidated beliefs fade.

### Frozen bars (rough)

- SL-1: scan rate ≥ 10,000 concepts/second at 0 bytes (measures the "fastest possible" claim).
- SL-2: every scanned concept has an initial confidence score (no unvalidated concepts).
- SL-3: re-encounter validation boosts confidence for matching shapes (≥ 90% of matching re-encounters boost).
- SL-4: re-encounter validation corrects mismatched shapes (100% of mismatches trigger correction).
- SL-5: stale concepts (no re-encounter in N scans) decay to unvalidated (confidence < 0.3).
- SL-6: 0 bytes appended (inheritance from ZERO-BYTE-1).
- SL-7: sandbox byte-identical at every checkpoint.

### Mutations

- (a) Single-source check disabled → all concepts stored at confidence 0.5 (no validation, proves the check is load-bearing).
- (b) Re-encounter disabled → confidence never boosts (proves re-encounter is the validation path).
- (c) Staleness decay disabled → stale beliefs persist (proves decay is needed for slot reclamation).

### How this maps to the dual-system split

- **System 1 (scan):** Fast, tentative, stores everything at initial confidence. Single-source check. O(input) time.
- **System 2 (re-encounter):** Slow, validating, corrects false beliefs. Accumulates evidence. O(re-encounters) time, which is << O(input).

The ratio of System 1 to System 2 work is roughly N:1 (scan N concepts, validate the ones that recur). This is the same ratio as human cognition (we encounter millions of facts, validate the hundreds that matter).

### Dependencies

Builds on the existing learning path. Replaces the eager validation approach in all three previous tasks. No spec changes.

### Effort and order

Medium. **Can run in parallel with Task 2** — scan-time learning is independent of the speculative tree verify. In fact, they complement each other: Task 2 makes the verify path batched, Task 1 makes the scan path fast.

---

## Task 5 — "Benchmark demo" (ARC-AGI + Humanity's Last Exam)

**Goal:** Prove Herald's AGI claim on two of the hardest public benchmarks. ARC-AGI tests fluid reasoning and generalization from few examples. Humanity's Last Exam (HLE) tests expert-level knowledge and reasoning across all domains. Together they are the ultimate demo: if Herald can score meaningfully on both, the fixed-size, byte-neutral, validated-decision approach has crossed from research prototype to credible AGI candidate.

### Why these two benchmarks

**ARC-AGI** (Abstraction and Reasoning Corpus):
- Tests fluid intelligence, not memorization. Each task is a grid-based visual puzzle with 2-3 training examples and a novel test input.
- The system must infer the transformation rule from few examples and apply it to a new input.
- No amount of training data helps — the test is pure generalization.
- This directly tests the "novel concept invention" gap (F2): can Herald invent a concept it was never taught?
- Current state-of-the-art LLMs score ~5-15% on ARC-AGI-2. A human scores ~85%. An AGI should score competitively.

**Humanity's Last Exam (HLE):**
- Expert-level questions across mathematics, physics, chemistry, biology, computer science, humanities, and more.
- Designed to be the "last exam" — questions that require deep knowledge AND reasoning, not just pattern matching.
- Tests both breadth (common sense, domain knowledge) and depth (multi-step reasoning, proof construction).
- This tests the "world model" gap (F5) and the "language generation" gap (E1): Herald must answer in natural language, not just emit/refuse.
- Current frontier LLMs score ~10-20% on HLE. Human experts score ~90%.

### What Herald needs to tackle each

**For ARC-AGI:**
- Multi-modal perception (E2): grid patterns must be encoded as shapes. The visual reasoning is abstract — colors, positions, symmetries, transformations.
- Coarse-to-fine hierarchy (Task 3): coarse level identifies the transformation family (rotate, reflect, fill, etc.); fine level applies it.
- Novel concept invention (F2): the transformation rule is a new concept Herald must invent from 2-3 examples, validate, and apply.
- System 2 reasoning (Task 4): multi-step hypothesis testing — propose candidate transformations, test against examples, select the best.
- No language generation needed — output is a grid, not text.

**For HLE:**
- Language generation (E1): Herald must produce natural-language answers, not just typed decisions. This requires the shape-to-text decoder.
- Common sense (E4): bootstrap base knowledge (physics, math, biology facts) as shapes.
- World model (F5): causal reasoning about physical and mathematical systems.
- System 2 reasoning (Task 4): multi-step proof construction, not just single decisions.
- Multi-modal (E2): some HLE questions include images, diagrams, code.

### The AGI argument for these benchmarks

ARC-AGI and HLE test different things:
- ARC-AGI tests **fluid intelligence** — the ability to reason about novel patterns with minimal data. This is the "invention" capability.
- HLE tests **crystallized intelligence** — deep knowledge + reasoning across domains. This is the "expertise" capability.

An AGI needs both. A system that aces ARC-AGI but fails HLE is a pattern-matcher, not a general intelligence. A system that aces HLE but fails ARC-AGI is a memorizer, not a general intelligence.

Herald's approach is uniquely positioned:
- **Byte-neutrality** means it can learn the entire HLE knowledge base without growing — LLMs need billions of parameters.
- **Exact unlearning** means it can remove outdated knowledge and relearn — critical for a "last exam" that tests current knowledge.
- **Validated decisions** mean it refuses what it doesn't know — on HLE, refusing is better than hallucinating (HLE penalizes wrong answers).
- **Fail-closed** means it won't emit a wrong answer when uncertain — on ARC-AGI, a wrong grid is worse than no answer.

### Frozen bars (rough)

- BM-1: ARC-AGI-1 (or ARC-AGI-2) score ≥ 30% (above current LLM baselines, below human ceiling).
- BM-2: HLE score ≥ 15% (above current LLM baselines, below human expert ceiling).
- BM-3: Both benchmarks run on the fixed 64K substrate (no growth during benchmark).
- BM-4: 0 bytes appended during benchmark runs.
- BM-5: All answers are validated (refused if confidence < 0.7, not hallucinated).
- BM-6: Sandbox byte-identical before and after benchmark runs.

### Mutations

- (a) Substrate size halved → scores degrade but don't collapse (proves the approach is robust to capacity reduction).
- (b) Validation disabled → scores drop (proves validation is load-bearing, not decorative).
- (c) Language generation disabled → HLE score collapses to 0 (proves generation is needed for HLE, not just decisions).

### Dependencies

- ARC-AGI: Requires Tasks 1-4 (scan-time learning, speculative verify, coarse-to-fine hierarchy, dual-system API) plus the "novel concept invention" capability (fundamental gap F2).
- HLE: Requires Tasks 1-4 plus language generation (engineering gap E1), common sense (E4), and world model (F5).

### Effort and order

Very high. **Last** — this is the capstone. Only attempted after Tasks 1-4 are complete and the fundamental gaps (F2, E1, E4, F5) are addressed.

### The demo

The ultimate demo is simple: run Herald on ARC-AGI and HLE, publish the scores, and show that a fixed-size, byte-neutral, validated-decision system can compete with trillion-parameter models on the hardest benchmarks in AI. If it scores meaningfully on both, the AGI claim is no longer theoretical — it's measured.

---

## Sequencing and dependencies

```
Task 1 (scan-time learning) ─────────────────┐
                                              ├──→ Task 2 (speculative dual-system learning) ──┐
                                              │                                                ├──→ Task 3 (coarse-to-fine hierarchy)
Task 4 (dual-system API + reasoning) ────────┘                                                │
                                                                                               │
                                                                                               └── (Task 4 System 2 bars build on Task 3)
                                                                                               │
                                                                                               └──→ Task 5 (benchmark demo: ARC-AGI + HLE)
```

**Decided order: Task 1 → Task 2 → Task 3 → Task 4 → Task 5.** Task 5 is the capstone — only attempted after all previous tasks are complete and the fundamental gaps (F2, E1, E4, F5) are addressed.

- Task 2 and Task 4 are independent — can run in parallel. Task 4's System 1 path can start immediately; System 2 path builds on existing LOOP work.
- Task 3 depends on Task 2 (verify path must be batched before hierarchy can use it).
- Task 4's calibration sub-task needs an owner ruling before the full run.

---

## What this does NOT touch

- Bars, predictions, or mutations from any existing gate (G1, G2, G3, LOOP-*, NTWD, ZB1, FIXED, AGI Benchmark S-A..S-E) — all remain frozen and ungraded.
- The 64K Clay dimension — every task preserves "fixed size" (Task 3 makes it a fixed *hierarchy* of fixed sizes, which is still fixed).
- The byte-neutrality claim — every task inherits the 0-bytes-appended bar.
- The "no study phase" principle — Task 4's calibration uses a held-out *set*, not a study *phase* (needs owner ruling).
- The scan-time learning (Task 1) does not replace eager validation — it makes it optional. Eager validation remains available for high-stakes domains.

---

## The AGI argument

The reason this matters for AGI, not just "fast AI":

- **System 1 without System 2 is a classifier.** Jev is impressive but it can't plan, backtrack, or reason. AGI needs deliberation.
- **System 2 without System 1 is too slow.** Pure search over a 64K shape space for every decision is intractable.
- **The dual-system split is the only architecture that scales.** System 1 handles the 99% of decisions that are fast and pattern-matched; System 2 handles the 1% that need deliberation. Both share the same fixed-size substrate. Neither grows.
- **Byte-neutrality applies to both.** System 1 proposals and System 2 verifications both append 0 bytes. The total footprint never increases, no matter how much the system learns or reasons.
- **Validation applies to both.** System 1 decisions are fail-closed (refuse, don't emit). System 2 reasoning is also fail-closed (a hypothesis that doesn't validate is discarded, not acted on).

This is the thing Jev, NCM, and speculative decoding each capture a piece of — but none of them put both systems together on a fixed-size substrate. That's the Herald claim.

---

## Resolved decisions (owner ruled 2026-10-23)

The following open questions were resolved with the recommended options. Each decision is recorded here as the canonical value for the pre-registration.

1. **Calibration set vs. study phase (Task 4): DECIDED — Option A (in-walk calibration only).** Calibration thresholds are derived from data the system already encountered during its walk. No held-out set. Preserves LOOP-4 purity. The calibration is slightly noisier (smaller sample) but architecturally honest.

2. **Order: DECIDED — Task 1 first.** Scan-time learning is the unlock. Get the speed first (pure single-pass scan with confidence accumulation), then optimize (Task 2 speculative tree verify), then architecture (Task 3 coarse-to-fine), then surface (Task 4 dual-system API). Sequence: Task 1 → Task 2 → Task 3 → Task 4.

3. **System 2 depth: DECIDED — Option C (tiered).** Bar SY-5 is "more of the same" (extends LOOP-3's 54/54 goals). Bars SY-6 and SY-7 are genuinely new (hypothesis generation + self-reflection). Gets both coverage and novelty.

4. **Product vs. research: DECIDED — Option C (research first, product later).** Build the API as a research tool now. If the AGI claim holds (scale test, open-ended stream, novel invention, self-modification), revisit productization. Defers the decision.

5. **Scan-time learning initial confidence: DECIDED — 0.4.** Below the 0.7 emit threshold (refused until validated). Above 0.3 (not immediately unvalidated). Gives a 0.3-wide window for re-encounter validation to boost or decay. Balanced: not too trusting, not too conservative.

6. **Staleness decay rate: DECIDED — 0.05 per scan without re-encounter.** A concept at 0.5 decays to 0.3 (unvalidated) in 4 scans without re-encounter. Fast enough to reclaim stale slots, slow enough to survive brief gaps.

---

## Next steps

1. ~~Owner rules on the open questions above.~~ **DECIDED** (see "Resolved decisions" section above).
2. Draft pre-registrations §89 (Task 1, scan-time learning), §86 (Task 2, speculative dual-system), §87 (Task 3, coarse-to-fine hierarchy), §88 (Task 4, dual-system API + reasoning), §90 (Task 5, benchmark demo) following GAP-10 discipline (freeze bars/predictions/mutations before any runner exists).
3. Name runners and verify they are absent at freeze.
4. Build runners, smoke, 3-seed gate, land per house order.
5. Address fundamental gaps F2 (novel concept invention), E1 (language generation), E4 (common sense), F5 (world model) before attempting Task 5.

---

## Gaps vs. AGI and superintelligence

This section lists what Herald currently lacks, separated into **engineering gaps** (solvable with work) and **fundamental gaps** (might not scale). Each gap includes a proposed solution.

### Engineering gaps (solvable with work)

| # | Gap | Why it's engineering | Proposed solution |
|---|---|---|---|
| E1 | **No language generation** | Herald refuses/emits typed decisions but doesn't generate text, code, or explanations. Adding a generative head on top of the substrate is a separate module. | Add a shape-to-text decoder that reads validated shapes and generates natural language. The substrate stays byte-neutral; only the decoder adds bytes (and it can be swapped/removed). |
| E2 | **No multi-modal perception** | Herald operates on symbolic tokens (lemmas, fields). No vision, audio, or sensors. | Add modality-specific encoders (vision, audio) that map into the same shape space. The substrate doesn't care what produced the shape — a shape is a shape. |
| E3 | **No transfer learning** | Each test bed is isolated by design (for measurement). Cross-domain shape reuse is an indexing problem, not an architectural one. | Build a cross-domain shape index. When a new concept arrives, check if an existing shape family covers it. Reuse + refine instead of relearn from scratch. |
| E4 | **No common sense** | Herald has no baseline understanding of everyday facts. Every concept must be explicitly learned. | Bootstrap a base knowledge layer (common-sense shapes) that ships with the substrate. Selective refinement replaces relearning. Unlearning (already proven) can remove outdated base knowledge. |
| E5 | **No social intelligence** | No theory of mind, collaboration, or negotiation. | Model other agents as shape-compositions. Herald's validation loop can verify whether a proposed action is consistent with a modeled agent's state. |
| E6 | **No open-ended goal formation** | Herald runs pre-defined goals. No intrinsic motivation. | Add a goal-generation module that proposes goals from unexplained observations (high refusal rate on a topic → propose a learning goal). The existing refuse→discover→learn loop handles the rest. |
| E7 | **No mathematical reasoning** | Math is a well-defined, verifiable domain, but Herald has no math capability registered as shapes. (X2 proved Mode A works: 210/210 exact; Mode B refuted — clay orchestrates, kernel computes.) | Add a math shape-family (numbers, ops, identities, proofs). System 2 constructs proof chains (G7 multi-step); System 1 validates each step. A math checker is the validator. Mode A only. Pre-registration reuses CACE (PLAN.md §6, gates A0–A5). |
| E8 | **No code generation / understanding** | Code is symbolic, verifiable (compile + run + test), and compositional — but entirely unaddressed. Refuse→discover→learn→retry maps directly to write→test→fix→retry. | Add a code shape-family (syntax, types, APIs, patterns). System 2 generates; System 1 validates via compiler/test runner. Passing code registers as a validated shape. Start HumanEval-style, graduate to SWE-bench-lite. |
| E9 | **No chain-of-thought emission** | Multi-step reasoning exists (G7 SY-5/6/7), but emitting intermediate steps as validated, auditable traces is not a named capability. | Extend G7: System 2 emits a reasoning trace (step 1 → … → conclusion). Each step is a validated shape (E1 generation + G7 reasoning). Trace is auditable; refusal at any step halts the chain. Reuse X1 three-clay handoff + X2 three-clay pattern. |

### Fundamental gaps (might not scale)

| # | Gap | Why it's fundamental | Proposed solution | How to test |
|---|---|---|---|---|
| F1 | **Scale of the substrate** | 64K is tiny. Real AGI might need 1M+ dimensions. The claim "fixed size can work" is unproven at scale. | Scale the substrate to 1M+ dimensions. If byte-neutrality and validation hold, the approach scales. If not, find the ceiling and determine if it's fundamental. | Scale test: 1M dimensions, same properties, same bars. |
| F2 | **Creativity / novel discovery** | Herald validates known patterns. Generating *novel* concepts requires search over shape space that may be exponential. | Add a generative search layer: System 2 proposes novel shape combinations, System 1 validates them cheaply. If a novel combination validates, it becomes a new concept. | Novel concept invention test: give Herald a problem whose solution requires a concept it was never taught. Measure invention rate. |
| F3 | **Open-ended learning** | Tested on frozen populations. Real-world learning is noisy, non-stationary, adversarial. The validation loop might not survive real-world noise. | Run Herald on a live, open-ended stream (news feed, code repository) for weeks. Measure degradation, adaptation rate, and refusal calibration. | Open-ended stream test: weeks of live data, measure degradation. |
| F4 | **Recursive self-improvement** | Herald doesn't modify its own architecture. Superintelligence implies this. Self-modification risks breaking validation guarantees. | Add a self-modification gate: Herald proposes changes to its own parameters, validates them against a held-out set, and only applies changes that improve metrics without breaking bars. | Self-modification test: Herald proposes and validates a parameter change. Measure improvement and bar integrity. |
| F5 | **World model / physical grounding** | Shapes are abstract. Grounding in physics requires a causal model of the world — a different representation than HDC vectors. | Add a causal world model as a shape-family (not a separate system). Physical concepts become shapes with causal roles. The substrate stays fixed; the world model is a set of validated shapes. | Physical grounding test: concepts must be grounded in simulation. Measure whether Herald's shapes can encode and reason about physical causality. |
| F6 | **No embodied interaction** | No actuators, no physical feedback loop. AGI in the real world needs to act on and observe the physical environment. | Add an action/observation interface: Herald proposes actions (System 1), observes outcomes (System 2), validates the causal link. The loop already supports this (think→decide→act→debug). | Embodiment test: connect Herald to a simple physical environment (simulation first). Measure task completion rate. |

### The gaps vs. superintelligence (beyond AGI)

| # | Gap | What it requires |
|---|---|---|
| S1 | **Scientific discovery beyond human capability** | Generating novel hypotheses, designing experiments, discovering new physics/mathematics. Requires creativity (F2) + open-ended learning (F3) + scale (F1). |
| S2 | **Recursive self-improvement that accelerates** | Not just improving, but improving the improvement rate. Requires self-modification (F4) + meta-learning + safety guarantees. |
| S3 | **Social coordination at superhuman scale** | Managing millions of agents, negotiating complex multi-party agreements. Requires social intelligence (E5) + scale (F1). |
| S4 | **Novel mathematics and formal reasoning** | Proving theorems, discovering new mathematical structures. Requires creativity (F2) + world model (F5) + scale (F1). |
| S5 | **Creative generation at superhuman quality** | Art, literature, music, design exceeding human capability. Requires language generation (E1) + creativity (F2) + scale (F1). |

### What would make me more confident

1. **Scale test** — show the substrate works at 1M+ dimensions with the same properties.
2. **Open-ended stream test** — run Herald on live data for weeks.
3. **Novel concept invention test** — give Herald a problem requiring an untaught concept.
4. **Self-modification test** — let Herald propose and validate changes to its own parameters.

Until these are run, Herald is a promising research direction with measured results on toy domains. The properties it has — fixed size, byte-neutrality, exact unlearning, fail-closed decisions, auditable reasoning — are properties that any trustworthy AGI/superintelligence *must* have. Even if Herald itself hits a ceiling, the *principles* it's testing will matter.

### Proposed new gates (added from the gap analysis above)

These gates address gaps E7–E9 and the open-word-generation capability. Each
follows GAP-10 discipline: bars frozen before any runner exists; runner named
and verified ABSENT at freeze.

| Gate | Tests | Adaptable from | Already answered? |
|---|---|---|---|
| **OWG-1 open-word generation** | Herald generates novel words/tokens outside the certified vocabulary (inverse of G1). Shape-to-text decoder produces a word not in the taught lexicon, validated before emission. | G1 (refuse side) | Partially — G1 proves refuse-and-record; generation side new. (`results/g1_open.json`, `g1_beds.OW1`, §84) |
| **MATH-1 mathematical reasoning** | Graded math (arithmetic → algebra → calculus → proof) at wrong 0, validated by an independent checker. Intermediate proof steps emitted. Mutation: disable checker → wrongs appear. | X2 Mode A (210/210 exact) + CACE (PLAN.md §6, gates A0–A5) | Partially — X2 Mode A passes on synthetic single-domain; diversified population needed. (PROPOSED_THINKER caveat) |
| **COT-1 chain-of-thought** | Multi-step problem → Herald emits a validated reasoning trace (≥N steps) → final answer at wrong 0. Mutation: disable step-validation → invalid steps appear. | X1 three-clay handoff + X2 three-clay pattern + G7 (SY-5/6/7) | Partially — G7 covers multi-step reasoning; explicit CoT emission new. |
| **CODE-1 code generation** | Code generation on a graded benchmark (HumanEval → SWE-bench-lite) at wrong 0 (wrong = fails tests). Every emission passes compile + test. Mutation: disable test validator → wrongs appear. | New (X2 pattern generalizes: parse → validate → register/refuse) | No. |

**Priority order (next up after G6):** MATH-1 → OWG-1 → COT-1 → F2G-1 (novel concept invention) → E4G-1 (base-knowledge bootstrap) → CODE-1 → (F1b, F3–F6, S1–S5).

**Key constraints (from archive):**
- X2 Mode B is refuted — "clay orchestrates, kernel computes" is the law. MATH-1 uses Mode A only.
- PROPOSED_THINKER caveat: intelligence claim rests on synthetic single-domain populations. MATH-1 must test on diversified populations.
- CACE listed "proof search" as out of v0 — MATH-1 adds proof construction as a stretch sub-bar, not a headline bar.

### Honest assessment

Herald is a **candidate substrate** for AGI. Whether it can scale to superintelligence depends on the fundamental gaps (F1–F6) and whether their proposed solutions work. The engineering gaps (E1–E6) are solvable with sufficient effort. The fundamental gaps are empirical questions, not theoretical impossibilities — but they are also not yet answered.

The path forward is clear: run the four confidence tests, then decide whether the approach has a ceiling or a future.
