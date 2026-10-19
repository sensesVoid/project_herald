# NICHE-DISCOVERY — Weightless Neural Networks as the neuro-symbolic transition

**Date:** 2026-10-17
**Question asked (owner):** Do Weightless Neural Networks — specifically **TsetlinWiSARD** and **DWN** — fit our architecture as the path into neuro-symbolic AI, given the goal of fully realizing **0-byte learning (shapes instead of bytes)**? If so, transition the goal target mechanism to **think → decide → act → debug/solve → repeat → complete** (decision-solution modeling), and settle whether **next-token decision** is our version of next-token prediction.

**Verdict (one line):** **Tsetlin-family feedback learning fits and is the pick; DWN does not** — DWN trains with approximate gradients, which the frozen laws forbid. Details, honesty caveats, and sources below.

---

## 1. What a Weightless Neural Network is (plain language)

A normal neural network stores knowledge as **weights**: millions of numbers that get nudged by calculus (gradient descent) until it stops making mistakes. Change the numbers, you change the brain.

A **Weightless Neural Network (WNN)** throws the weights away. Its "neurons" are **lookup tables** (RAM): you give it an address (a pattern of bits), it looks up what's stored at that address, and answers. Knowledge is **patterns stored at addresses**, not numbers being optimized. It is closer to a **filing cabinet** than to a brain with adjustable dials.

Two famous examples:

- **WiSARD** (1985): many small RAM tables that each look at a random slice of the input; all vote; highest vote wins (**winner-take-all**). Training is **one-shot**: show it the example once, write the pattern into RAM. Fast, no calculus — but it *memorizes*, and memorized patterns are stored **bytes**.
- **Tsetlin Machine** (Granmo, 2018): replaces "memorize the pattern" with **rules learned from feedback**. Small state machines ("Tsetlin Automata") count successes and failures and flip logical switches on/off. The learned knowledge is literally readable logic: *"if feature A and not B and C, vote class X."* This is the classic **neuro-symbolic** bridge — a neural-style learner that produces **symbolic rules**.

### The two candidates the owner named

| Candidate | What it actually is | Source |
|---|---|---|
| **TsetlinWiSARD** | WiSARD's RAM discriminators, but trained by **Tsetlin Automata** instead of one-shot memorization: *probabilistic, feedback-driven, iterative* learning. Fixes WiSARD's overfitting; 1000× faster training than classic WiSARD on FPGA. DAC 2026 (Duan, Sartori, Shafik, Yakovlev). | arXiv:2603.24186 (2026-03-25), github.com/nsd5g13/TsetlinWiSARD |
| **DWN** | **Differentiable** Weightless Neural Networks (the name is "Differentiable" in the ICML 2024 paper; some sources shorten it to "Differential"). Interconnected lookup tables trained by **Extended Finite Difference** — a way to approximate calculus gradients on binary values — plus learnable mappings and spectral regularization. Great edge/FPGA numbers (up to 135× energy reduction, per Google's WNN survey). | arXiv:2410.11112, ICML 2024 (Bacellar et al.); research.google WNN edge survey |

---

## 2. Fit analysis against our frozen architecture

Our laws that any candidate must respect (goal.md, handoff §5, NL_CG_RG_PROPOSAL §3.1/§4.3):

1. **No gradients, no weights, no next-token sampling.**
2. **0-byte learning** = knowledge regenerated from compact generators/seeds; the clay is the temporary medium; **X17-5 honesty bar**: "0-byte" means 0 *clay* bytes at rest and is never quoted without total bytes beside it (registry: 12 B/item measured).
3. **Exact-or-refuse, wrong 0**; every emission validated by a fresh re-decode; declared-cause refusal otherwise.
4. **Rules live in the clay, applied at readout** (L0/M0 law).
5. **Deterministic** — seeds regenerate everything; bit-identical undo (T4, K0, G4).
6. **Feedback-driven revision already landed**: X5 harvest, X9 harvest under capacity, X6 revocation, X16 revocation on a *real* error stream (WordNet polysemy).

| Criterion | TsetlinWiSARD / Tsetlin Automata | DWN | Classic WiSARD |
|---|---|---|---|
| No gradients | ✅ counts and flips, no calculus | ❌ Extended Finite Difference **is** approximate gradient descent | ✅ |
| No learned weight vectors | ✅ automata are logic switches driven by counters | ❌ learnable mapping = trained parameters | ✅ |
| Feedback-revision fits our X5/X6/X9/X16 machinery | ✅ **direct match** — binary feedback (right/wrong) moves counters, rules grow/shrink | ❌ revision happens by backprop, not by declared feedback | ⚠️ one-shot write, no revision loop |
| Reversible / undo-able learning | ✅ automaton state = **counter** state; our clay counters already do exact-subtraction erase (the −1 arm of `_accumulate`) | ❌ gradient updates are not exact-subtraction reversible | ⚠️ RAM write, erasable but stored bytes |
| 0-byte at rest | ⚠️ **only with our AT_SCAN materialization**: TAs/rules stay generator-side (registry spec), the discriminator composes at scan, decodes, erases (X17 arm B pattern) | ❌ model parameters trained into the artifact | ❌ RAM tables hold every seen pattern (bytes that grow with data) |
| Determinism | ⚠️ **must be seed-deterministic** — TA feedback is probabilistic in the papers; we take the *update rule* but drive it from our seeds, never from ambient randomness | ❌ | ✅ |
| Neuro-symbolic output | ✅ learned clauses **are** readable rules → same shape as our L0/M0 clay entries | ⚠️ lookup logic, but trained opaquely | ❌ memorized patterns, no rules |
| Matches winner-take-all decision (min z + bar) | ✅ discriminator votes ≈ our decode argmax with an exact-or-refuse bar | ✅ (inference side only) | ✅ |

### The verdict

- **Pick: the Tsetlin Automaton feedback rule (as used inside TsetlinWiSARD), grafted onto the Clay — not a replacement substrate.** The clay stays the substrate; WiSARD-style winner-take-all discrimination is already what our cue → decode → argmax-with-a-bar path does; the *new* part is formalizing **feedback-driven rule revision as a Tsetlin-style counting rule on clay counters**. This makes the neuro-symbolic claim concrete: learning writes **rules** (symbolic, readable, teachable, revocable), never floating-point weights.
- **Reject: DWN.** Its whole training trick (Extended Finite Difference) is gradient approximation. Adopting it would break law 1 and the "learning is an erase+write, not an optimization trajectory" identity of the clay. Its **inference** structure (lookup tables) is already the family we're in; we don't need its training.
- **Borrow-with-caution: classic WiSARD's one-shot memorization is exactly the "bytes grow with data" failure mode** our X17 gate measured and refused (arm A hits the capacity wall; arm B's digest stays bit-identical). WiSARD's *structure* (addressed lookups, winner-take-all) we already have; its *training* we replace with Tsetlin feedback + AT_SCAN.

### The honesty caveat (X17-5 discipline applies here too)

Tsetlin Automata are **state** — counters/switches that persist between feedback events. They are not magic-free: wherever the automaton state lives at rest, **those are bytes**. The 0-byte claim survives only in the exact form X17-5 already bars: **0 clay bytes at rest, with generator/registry bytes published beside it**. Any future WNN-style learning gate must carry both numbers, same as X17/X19 did. "Shapes instead of bytes" stays true only while the shape regenerates from its seed — which is precisely why the Tsetlin state belongs **generator-side (seeded counters/spec)**, with the discriminator materialized transiently at scan.

---

## 3. The goal target mechanism transition (recorded owner ruling)

**Ruling (2026-10-17, owner):** *since a fitting family was found (Tsetlin feedback learning), transition the goal target mechanism from the usual LLM way (generate-until-stop, next-token autoregression) to*

> **think → decide → act → debug/solve → repeat → complete**

— **decision-solution modeling**: the unit of progress is a *decision that was validated or refuted*, not a *token that was emitted*.

Mapping onto machinery that already exists (each stage has a landed measurement):

| Stage | Plain meaning | Our machinery (landed) |
|---|---|---|
| **think** | break the problem apart, hold intermediate thoughts somewhere safe | S2 decompose; thoughts in the **session clay**, problem-scoped (S2 run 2) |
| **decide** | pick a candidate — or refuse | S1: min_z ≥ 6.5 act, below escalate; candidate comparison by min_z (S2, 222 comparisons, ties bit-identical) |
| **act** | do the thing: emit, execute, write | P0/X14 emission after validation; X15 execute_trace; clay write only after acceptance (NL-5/CG-2-6 law) |
| **debug / solve** | if it fails: locate the cause, backtrack, try a corrected path | T4 backtrack on dead ends (S2: 6/6, restored bit-identical); X6/X16 revocation on real errors; discovery-on-refusal (S1/S2/NL-5) |
| **repeat** | loop until exact — never until "feels done" | exact-or-refuse loop; wrong 0 stays the pass bar |
| **complete** | close out: validated, digests back to H0, ledger landed | session erase to H0 (C3), landing order §5 rule 8, wrong 0 published |

Why this is *not* the LLM way: an LLM's loop is **generate → append → generate**, where the only quality control is the model scoring its own next guess. The decision-solution loop **cannot append an unvalidated step** — every "act" passes through a fresh re-decode (or a rule check), and "debug" is a first-class state instead of an apology in the output text. Failure is data: a refusal or backtrack is recorded, declared, and reversible; a wrong is a failed gate, not a shrug.

*(This ruling does not overwrite goal.md's twelve criteria or the 2026-10-15 north-star amendments; it changes the operating loop the model uses to pursue them. Recorded in goal.md's amendment log.)*

---

## 4. Is "next-token decision" our version of next-token prediction?

**Yes — as the *slot-level* analog, with one structural difference that matters more than the similarity.**

- **LLM next-token prediction:** compute a probability over every word in the vocabulary, **sample** one, append it, repeat. It must always emit *something* — that is why hallucination is structural. Quality control is internal (the model's own probabilities).
- **Our next-token *decision*:** for each position (slot/token in a composed unit), **score the candidates that context + rules allow** — context = the clay cues actually read, rules = clay entries applied at readout — take the **winner by min z**, and emit it **only if it clears the bar (5.0 verdict / 6.5 act)**; otherwise **refuse or escalate**. No sampling, no probability distribution to draw from; the "weighting" is the decode score (dot(probe, codebook)/D) plus rule gating.

So the phrase is right: we **weight the most likely candidate by context and rules and then decide** — versus predicting and hoping. The differences to never blur:

1. **Refusal is an output.** A prediction loop has no "none of these"; our decision does, by construction (exact-or-refuse, wrong 0).
2. **The score is a measured margin, not a probability.** z is a dot-product margin over a seed-regenerated codebook; it is auditable and reproducible, not calibrated uncertainty.
3. **Unit-level, not token-level.** P0/P1 compose whole validated units (NL-1/CG-2 bars); "next-token" is the per-slot step *inside* one unit composition, and a failed slot refuses the whole unit (structural-refusal law) rather than emitting a patched continuation.

Honest limit: today the composition is taught-grammar slot filling (P0 450/450), not open-vocabulary chat — so "next-token decision" is a **real mechanism at slot scale**, and the open-vocabulary version remains the named gap (PROPOSED_THINKER Gap 3), not a landed claim.

---

## 5. What a first experiment would look like (named, not run)

If/when the owner pre-registers it (GAP-10: bars frozen **before** a runner exists, in `derivation.md` with its own section):

- **Gate sketch "W0-TL" (Tsetlin-rule learning in the clay):** teach a rule set from k ∈ {1, 3, 5} feedback exemplars (the HTEA-0 "3 exemplars → rule" precedent), automaton state carried as **generator-side seeded counters**, discriminator materialized AT_SCAN (X17 arm B pattern), measure: rules learned exact, feedback revision correct (wrong answer flips the counter/rule to the corrected one), undo bit-identical after revision (T4-style), **0 clay bytes at rest with registry bytes published** (X17-5 discipline), wrong 0, 3 seeds.
- Rejected alternative to record honestly: adopting DWN's Extended Finite Difference — **rejected pre-registration**, because gradients are a frozen-law violation, not an empirical question.

---

## 6. Sources

- TsetlinWiSARD — arXiv:2603.24186 (Duan, Sartori, Shafik, Yakovlev; DAC 2026) — https://arxiv.org/abs/2603.24186 ; code: https://github.com/nsd5g13/TsetlinWiSARD
- Differentiable Weightless Neural Networks (DWN) — arXiv:2410.11112, ICML 2024 (Bacellar et al.) — https://arxiv.org/abs/2410.11112 ; code: https://github.com/alanbacellar/DWN
- Weightless Neural Networks: An Efficient Edge Inference Architecture — Google Research (mentions DWN's 135× FPGA energy reduction) — https://research.google/pubs/weightless-neural-networks-an-efficient-edge-inference-architecture/
- LogicWiSARD: Memoryless Synthesis of Weightless Neural Networks — Miranda et al., ASAP 2022 (WiSARD without stored RAM) — https://labs.engineering.asu.edu/advent/wp-content/uploads/sites/123/2023/09/LogicWisard_ASAP22_May20.pdf
- What are Tsetlin machines? — Literal Labs explainer (Granmo 2018 origin, clauses as readable logic) — https://www.literal-labs.ai/tsetlin-machines/
- WiSARD background — RAMnets/WiSARD lineage, winner-take-all discrimination — https://en.wikipedia.org/wiki/RAMnets

---

## 7. Round 2 — exploration of the REMAINING candidates (2026-10-17, post-X25)

**Owner ruling (verbatim):** *"explore those candidates. If no one works, we'll
create/engineer one!"*

**Context:** X25's four-arm head-to-head FAILED (DWN 0.4420 / Winnow 0.3647 /
Bloom 0.2093 / TM 0.3353, all arms wrong-0-ineligible; derivation §58.9). The
fenced gradient exception expired on landing. This section explores only what
has NOT been measured: the remaining candidate list. Fit scale: **✓** = plausible
with no new exception, **⚠** = seam/law review before adoption, **❌** = needs a
new explicit owner ruling.

### 7.1 Honesty corrections first (two names did not survive verification)

- **"Span-NN / ED-SPANN"** — REMOVED. Two exact-phrase searches returned zero
  organic results; the name cannot be verified and was likely a false memory.
  No candidate in this document may cite it.
- **"CLIQUE (symbolic baseline in TM benchmarks)"** — REMOVED as named. Two
  searches surfaced only the unrelated subspace-clustering paper  (CLIQUE/DBSCAN, 1998). The *category* it stood for (non-gradient symbolic concept learners) is
  kept, cited instead to the verified modern rule-based line (§7.3).

### 7.2 Tier 1 — recommended for a §59 pre-registration

| # | candidate | mechanism in one line | fit | honest risk |
|---|---|---|---|---|
| 1 | **Kanerva SDM (scaled-down)** | hard locations within a Hamming radius; read = aggregate counters → majority per bit; write = ±delta on selected locations | ✓ | capacity vs address-space size; counters must cap + REFUSE (clay 5.3.7), never saturate; scale (n_locations × word) is the frozen design choice |
| 2 | **LogicWiSARD** | WiSARD discriminator compiled to pure logic functions — zero RAM, zero arithmetic at inference | ✓ | training lineage is one-shot WiSARD (memorization criticism applies unless feedback-gated); reported >80% (target is 0.90); synthesis-flavored, we run CPU |
| 3 | **SCW/AROW (confidence-weighted)** | per-feature Gaussian confidence, closed-form multiplicative updates — NO derivative loop; variance IS the confidence | ⚠ | floats → quantization seam; law-read needed: derived from online convex optimization but computes no derivatives (same class of ruling Winnow got in §58.1) |
| 4 | **Voted perceptron** | additive mistake-driven weight updates; prediction = average of past weight vectors (the vote) | ⚠ | same law-read class as Winnow; averaging directly targets X25's measured regression (Winnow 0.6027 @ k100 → 0.3647 @ k1000 is late-weight drift that voting cancels) |

Why these four: X25 showed the failure was **not** family-specific — it was
(a) confident wrongs at immature checkpoints and (b) readout regression as
training continued. Tiers 1-2 candidates were chosen for a **native confidence
state**: SDM's activation count (margin = how many locations fired),
LogicWiSARD's discriminator agreement, CW's variance, voted-perceptron's
moving average — all give a principled refuse band that can suppress early
emissions without touching frozen bars.

### 7.3 Tier 2 — reserve (lawful, but weaker fit to the measured problem)

| candidate | mechanism | fit | note |
|---|---|---|---|
| Online Naive Bayes | saturating count tables, posterior band → refuse | ✓ | counts grow → needs frozen cap/decay ("leaky" counts); classic interpretable baseline |
| Context-Tree Weighting / KT probability trees | fixed-depth Bayesian multiplicative counts; mid-band → refuse | ✓ | same count-cap seam as NB; beautiful fixed-state story (depth freezes size) |
| LVQ2 / competitive Hebbian | fixed prototype set; mistake moves nearest prototype | ✓/⚠ | prototypes as codebook indices = bounded ints; z-band readout reuses clay machinery |
| Fixed-cap exemplar k-NN over the clay | store ≤ C examples, vote by nearest | ✓ | flagged on principle: this is capped memorization — the same one-shot criticism X17 measured for WiSARD arm A |
| Winnow2 (normalized) | reserved explicitly at §58.7 | ✓ | same family as the tested W arm; its regression risk is inherited, not fixed |

### 7.4 Tier 3 — needs rulings or too costly now

- **STDP spiking classifiers** ⚠ — literature verified active (SSTDP, Liu et al.
  2021; Vigneron survey 2020), fixed synapse count, Hebbian timing rule (no
  gradients). Engineering cost is high for a static 16-bit task: temporal coding
  + name-keyed spike timing must be designed. Reserve for when the task is
  genuinely temporal.
- **Grow-When-Required networks** ⚠ — grow node count = violates fixed-state as
  published; only admissible with a pre-frozen cap.
- **Growing-tree learners (VFDT/C4.5 streaming)** ❌ as published — tree grows
  during learning; frozen max-size redesign needed.
- **Full DWN (multi-layer, Learnable Mapping), any gradient method** ❌ —
  exception expired at X25 landing (derivation §58.5/§58.7).
- **Classic probabilistic TM** ❌ — owner closed the TM chapter (recorded ruling).

### 7.5 The contingency — "create/engineer one" (owner ruling, recorded)

Verbatim ruling: *"If no one works, we'll create/engineer one!"* If every arm
in §59 also fails, the next mechanism is purpose-built rather than adopted.
Named target it would be designed against (X25's measured causes, §58.9):

1. **Evidence-gated emission** — no confident emission until evidence ≥ E
   (state-carried, name-keyed); kills k=10/k=100 confident wrongs at the source.
2. **Stable readout under continued training** — averaging, hysteresis, or
   freeze-on-convergence; kills the regression X25 saw in Winnow/TM.
3. All existing laws unchanged: no gradients, fixed state, exact undo,
   name-keyed determinism, wrong 0, refuse band.

A designed mechanism gets its own pre-registration (GAP-10: bars frozen
BEFORE the runner) like every gate before it — engineering does not waive
pre-registration.

### 7.6 Recommendation for §59

Four arms on the same frozen X20 population (continuity with X20–X25): **SDM
(scaled), LogicWiSARD, SCW-soft, voted-perceptron** + the label-flip mutation,
with evidence-gated emission frozen COMMON to all four arms (it is readout
policy, not a bar change — bars stay X25-style, frozen first). Decision point
for the owner: evidence gate as common policy vs arms as-published.

### 7.7 Round 2 sources

- Kanerva SDM — chapter "Sparse Distributed Memory and Related Models" (1993):
  https://redwood.berkeley.edu/wp-content/uploads/2020/08/KanervaP_SDMrelated_models1993.pdf ;
  training for non-random data — Caraig, arXiv:1207.5774 — https://arxiv.org/abs/1207.5774
- LogicWiSARD — Miranda et al., ASAP 2022 (verified landing pages):
  https://experts.azregents.edu/en/publications/logicwisard-memoryless-synthesis-of-weightless-neural-networks/ ,
  https://repositorio.iscte-iul.pt/entities/publication/99483660-2b08-4ab8-abdd-14586ba4e277 ;
  2026 follow-up "Weightless Neural Networks on Flexible Substrates":
  https://www.computer.org/csdl/journal/si/2026/02/11267783/2bW63Wnh3PO
- CW — Crammer et al., "Exact Convex Confidence-Weighted Learning", NIPS 2008:
  https://proceedings.neurips.cc/paper_files/paper/2008/file/68ce199ec2c5517597ce0a4d89620f55-Paper.pdf
- SCW — Wang et al., ICML 2012, arXiv:1206.4612 — https://arxiv.org/abs/1206.4612
- AROW — Crammer, Kulesza, Pontil, MLJ 2013: https://www.alexkulesza.com/pubs/arow_mlj13.pdf
- STDP line — SSTDP (Liu et al. 2021): https://pmc.ncbi.nlm.nih.gov/articles/PMC8603828/ ;
  survey: https://hal.science/hal-02948642/document
- WNN survey (WiSARD siblings: BSC, n-tuple, stratified) — França, ESANN:
  https://www.esann.org/sites/default/files/proceedings/legacy/es2014-7.pdf
- H-WNN — Jadhao et al. 2025: https://par.nsf.gov/servlets/purl/10636417 —
  ⚠ training-rule PDF fetch timed out this round; **unverified, flagged**: do not
  adopt without reading its training rule.

---

## 8. Round 3 — post-X27 followup analyses (owner: "Do all the suggested followups")

Two pending followups from the X26 verdict, both answered from LANDED data
(results/x26_probe.json, results/x27_witness.json) — no new measurement, no
new bars, nothing frozen.

### 8.1 Evidence comparison: AROW's z-confidence vs VOTE's margin

Apples-to-apples at k=1000 mains (identical barrier E_MIN=500, identical
×2 doubling, same population, both wrong 0):

| evidence | acc@1000 | refusals/1500 | flip acc | median ms |
|---|---|---|---|---|
| AROW z = m/√v (X26) | 0.2907 | 1064 | 0.0000 | 0.028 |
| VOTE margin s (X26) | 0.6060 | 591 | 0.0000 | 0.014 |
| VOTE + witnesses (X27) | 0.6927 | 461 | 0.0000 | 0.014 |

**Verdict: the margin wins decisively on this task** — better accuracy AND
fewer refusals at half the latency, and its derived witness form (VOTE-W)
beat both. The z-scale's theoretical appeal (scale-free, calibrated) did
not survive contact: with the σ-floor frozen at 1/1023, m stayed small
(α = 0.1) relative to √v, so z under-cleared 2σ and the arm over-refused
(1064). z remains attractive as a *concurrence witness* in a future design
— but any such hybrid gate = a NEW pre-registration (owner decision), and
the landed numbers above are the standing evidence for prioritizing margin
-derived confidence over variance-derived confidence at this task scale.

### 8.2 Adoption review: VOTE(-W) as landed subsystem machinery

Review against the frozen criteria (goal.md twelve criteria, X17-5
accounting, T4 exact undo, name-keyed determinism, wrong 0, exact-or-refuse):

| criterion | VOTE-W status |
|---|---|
| fixed state, 0 growth | ✅ 260 B constant at every checkpoint (X27-5) |
| 0 clay bytes at rest | ✅ clay transient, digest H0 after every erase |
| exact undo / bit-identity | ✅ T4 round-trip exact, all seeds, all k |
| name-keyed determinism | ✅ streams, strata perm, all seeds sha-keyed; control reproduced X26 bit-identically (X27-4, zero mismatches) |
| wrong 0 | ✅ mains, both readouts, every checkpoint (X27-1) |
| exact-or-refuse identity | ✅ refusal is an output: 461/1500 refused at k=1000, never guessed (barrier holds k<500) |
| feedback-driven (no gradients) | ✅ mistake-driven averaging; no exception used |
| mutation-proof | ✅ label flip → acc 0.0000 (reads its labels) |
| published constants | ✅ TAU_HI 8, TAU_LO 4, A_MIN 3/4, E_MIN 500 (X17-5 discipline) |
| latency | ✅ 0.014 ms/classify median |

**Review verdict: RECOMMEND adoption of the VOTE-W package (state +
training + dual readout + both gates) as the decide-stage classifier;
VOTE alone (0.6060) is superseded by VOTE-W (0.6927) at zero state cost,
since the two share state and differ only at readout.** Honest caveats the
owner must weigh: (1) 0.6927 on the frozen 16-bit conjunction — open-world
behavior untested (58.7-style scope); (2) ~31% refusal rate at k=1000 is
the price of wrong 0 — consistent with exact-or-refuse identity, but a
subsystem that declines every third question must escalate gracefully
(the decision-solution loop already has that stage: escalate); (3)
adoption is a RULING, not a measurement — precedent 58.7 ("adoption =
separate ruling"). This review recommends; the owner rules.

### 8.3 Fail-safe mode review: should the subsystem refuse out-of-family inputs ENTIRELY?

**Question (owner, 2026-10-17):** *is refusing out-of-family inputs
entirely ("fail-safe mode") the desired subsystem behavior?* Review only —
no measurement, no bars; adoption is a ruling (precedent 58.7).

**What the evidence says out-of-family actually looks like** (X29/X30,
16 probe families, 3 seeds, results/x29_generalization.json +
results/x30_boundary.json): the current detectors already refuse most of it
safely — 0–2 strong literals refuse via E_LIT (xor2, xnor2, impl2 all
refused, wrong 0), 4+ near-tied strong literals refuse via SEP (or4
refused, wrong 0), parity has no evidence to score on, >30% noise has no
evidence. The ONE hole is measured and named: exactly ~3 strong literals
with a noise 4th (or3 627, maj23 552, impl3 588 confident wrongs,
seed-consistent). So "out-of-family" is not a detectable category today —
the three unsafe shapes ARE out-of-family, yet they pass every detector v1
has. **A fail-safe mode keyed on the existing confidence gates would not
have caught the hole;** the coverage test is the first mechanism that
correctly separates them (no unsafe shape presents every true rule literal
in 100% of positives — §63 analysis, frozen pre-data in §64).

**The case FOR fail-safe (refuse-first):**
1. Wrong 0 is a frozen law (goal.md), and clay.md rule 2 — a wrong is
   worse than a refusal. When in-family-ness is uncertain, refuse is the
   only option consistent with the law; attempt-and-hope produced exactly
   the 588-wrong rows.
2. The decision-solution loop already carries the cost of refusal:
   *escalate* is a stage, so a refusal is not a dead end — it routes to a
   higher-capability path rather than dropping the input.
3. Precedent: VOTE-W's ~31% refusal at k=1000 was accepted as the price of
   wrong 0 (§8.2); fail-safe is the generalization of that stance to the
   family boundary.

**The case AGAINST refusing everything unproven:**
1. Coverage/family membership must be *provable per input* — a hard
   "refuse unless certified in-family" gate is only as good as the
   certificate, and until X31 runs, no certificate exists that catches
   or3/maj23/impl3 (see above). Fail-safe declared before the gate is
   verified is theater, not safety.
2. Refusals are not free: a subsystem that refuses everything novel
   degenerates into a verifier of what it already knows — useful and safe
   for the *act* path (writes, validated emissions, where wrong 0 must
   hold absolutely), corrosive for the *think* path, whose job is exactly
   to encounter out-of-family input.
3. Fail-safe is a MODE, not a fact: the same rung that computes the gate
   decides what to do on gate-fail (refuse vs attempt-with-wide-band).
   Mixing the two decisions means a future tuning of the refuse band
   silently rewrites the safety posture — the exact amendment-through-
   measurement pattern §58.7's audit exists to prevent.

**Recommendation (not a ruling):** adopt fail-safe as the DEFAULT and make
it per-stage, not global — **fail-closed on the act/write path** (any input
failing the WiRULE-v2 coverage certificate at COV_MIN refuses → escalate;
zero confident wrongs ever emitted), **fail-open-with-refusal-band on the think path** (v1 behavior: attempt, but every output still subject to
E_LIT/SEP/coverage refusal, wrong 0 enforced at readout either way). This
is exactly the landed architecture — clay.md's exact-or-refuse identity
plus the loop's escalate stage — so no new machinery is required; only the
*ruling* that the act path may never bypass the certificate. The ruling
should be made explicit AFTER X31's verdict: if X31 passes, the
certificate exists and fail-closed on act is enforceable; if X31 fails,
there is no certificate and fail-safe mode would be a blanket abstention —
in that case the redesign proceeds first (§64.5's honest-outcome rule).

**RULING (owner, 2026-10-18):** *Adopted as recommended.* Fail-safe is
the DEFAULT and is PER-STAGE, not global — (a) **act/write path is
fail-closed**: any input failing the WiRULE-v2 coverage certificate
(COV_MIN, §64.1) refuses → escalate; the act path may never bypass the
certificate; (b) **think path is fail-open with the refusal band**: v1
behavior — attempt, every output still subject to E_LIT/SEP/coverage
refusal, wrong 0 enforced at readout either way. Enforcement of (a) is
conditional on §64/X31 passing: no certificate, no fail-closed (§8.3's
verdict-dependence stands). Recorded per 58.7 — adoption is a ruling;
this is it. Cross-reference: outcome of X31 lands in derivation.md §64.8.

**Condition met (2026-10-18): X31 PASS** — wrong 0 across all 17 frozen
families, or3/maj23/impl3 each 1500/1500 refused, continuity kept
(derivation.md §64.8 outcome row). The coverage certificate EXISTS for
the frozen family set, so fail-closed enforcement on the act path is
now live under this ruling; scope remains the 17 frozen families —
open-world input stays think-path territory (§9 of the audit).

### 8.4 Adoption ruling: WiRULE-v2 + fail-safe act path as landed decide-stage machinery

Adoption review against the frozen criteria (evidence: results/x31_coverage.json, results/x28_wirule.json, ledger goal_gates.X28/X31; 58.7 precedent: adoption = separate ruling):

| criterion | WiRULE-v2 status |
|---|---|
| fixed state, 0 growth | ✅ 132 B spec constant at every one of 102 rows (X31-4); no counter caps hit (refused_updates 0 everywhere) |
| 0 clay bytes at rest | ✅ clay transient; digest H0 after every erase, every row |
| exact undo / bit-identity | ✅ round-trip bit-identical incl. barrier t, every row |
| name-keyed determinism | ✅ x29:/x30:/x31: namespaces; population builders imported — v1 vs v2 rows diffable per vector pool |
| wrong 0 | ✅ 102/102 X31 rows; hole points or3/maj23/impl3 each 1500/1500 refused, 0 confident wrongs (v1: 627/552/588) |
| exact-or-refuse identity | ✅ refusal is an output everywhere; barrier at k=0, coverage refuses rather than guesses |
| feedback-driven (no gradients) | ✅ counter updates only; predict is the sole v2 override (runtime lineage assert) |
| mutation-proof | ✅ X28-7: label flip → acc ≤ 0.448 vs main 1.0 (drop ≥ 0.15 bar held) |
| published constants | ✅ C_CAP 511, E_MIN 500, ARITY 3, E_LIT 64, SEP_MIN 64, COV_MIN 79/100 |
| latency | ✅ 0.017–0.046 ms/classify median across 17 families |
| safety certificate | ✅ coverage gate closes the measured three-strong-literal hole (X29/X30 627/552/588 wrongs → X31 0) |

**RULING (owner, 2026-10-18): ADOPTED.** WiRULE-v2 — state + update + regenerated-rule readout + the barrier/E_LIT/SEP/coverage gate chain (COV_MIN 79/100) — is landed **decide-stage machinery** of the decision-solution loop, under the §8.3 fail-safe posture: **act/write path fail-closed** (input must pass the coverage certificate; gate-fail → refuse → escalate; the act path may never bypass it), **think path fail-open-with-refusal-band**. **VOTE-W's §8.2 recommendation is SUPERSEDED on the decide path**: WiRULE-v2 measures 1.0000 vs VOTE-W's 0.6927 at k=1000, with wrong 0 and 132 B vs 260 B state; VOTE-W stays landed evidence, not machinery. Scope discipline (58.7): the certificate is validated on the 17 frozen families ONLY — any deployment beyond that set requires a new pre-registration; §65/X32 (certificate stress beyond the 17) is the next gate, and any X32 breach finding LIMITS this adoption's scope accordingly.

