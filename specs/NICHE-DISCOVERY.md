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
