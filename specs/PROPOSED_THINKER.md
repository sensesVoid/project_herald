# PROPOSAL — Derived Intelligence via calibration-driven multi-clay thinker

*Status: DRAFT proposal, 2026-10-13. A research/architecture sketch, not a
landed result. Not pre-registered as a gate. Nothing here may be quoted as a
measured outcome of this project.*

*Scope rule: every mechanism referenced as "already in the architecture" is
grounded in this repo's own landed files (clay.md, derivation.md, TRAINING.md,
src/clay.py, the landed experiments), and every "grey archive" reference is
treated as an external note to be checked, not as evidence. Grey_Alien results
are cited only where the clay repo's own handoff.md already cross-references
them; otherwise they are listed as "unverified grey claim" and flagged for
independent reproduction.*

---

## 1. Intent

Build a **thinker** that is the main driver over three domain clays
(language, math/code, reasoning), plus a session-scoped context medium
(§3.4), where:

1. the thinker **analyzes and acts** — decomposes queries, dispatches to
   domain clays, composes and validates answers;
2. the thinker **identifies pattern through calibration** — per-concept
   graduated/sealed state derived from a DCT-style calibration loop, not from
   a weight matrix or a likelihood;
3. the three clays are **separate per domain** — as a *hypothesis to be
   tested*, not a landed decision. The case is the archive's "Fusion Law"
   (superposition fusion erases dense masks; dense masks fuse by corridor),
   which argues against stuffing dense math + language + code rule masks into
   one core. That claim is archive-side (Gap 5): only its corridor-erasure
   half is carried repo-side as A-9.1 (`TRAINING.md` §2.0), and the
   dense-mask-collision half is unverified on this substrate. If it fails to
   reproduce, "three clays" must be argued from this substrate's own evidence
   (S0 sharding, B0 block-cap, per-box capacity) instead.

The honest goal is **exact-or-refuse composition across domains**, with the
thinker's "intelligence" being *calibrated exact derivation*, measurable by
per-domain graduated-concept coverage and by novel-query exactness where
ground truth exists.

This deliberately **rejects** the "LLM proposes → clay verifies" framing: the
clay is not a verifier sitting under an LLM front-end. The clay/domain-clay is
the memory, rules, and state of record; the thinker is the calibration + query
driver on top of it. Where fuzzy/open-world generation is genuinely needed, the
architecture's honest posture is "refuse or require an encoder," not "bolt on a
sampler."

---

## 2. What already exists and is usable as-is (confirmed in this repo)

State these as *usable primitives*, not as the final design. Each is grounded
in a landed file.

1. **The substrate clay.** `src/clay.py`, `specs/clay.md`: D=65536 int16
   counters, 131072 bytes fixed, write/erase exact inverse, activate +
   decode with z-based verdicts, refuse-don't-saturate, digest identity.
   This is the per-clay box. Multi-clay = multiple such boxes (plus per-clay
   codebook/role vocabulary), not one bigger box.

2. **Composition and structural refusal.** `experiments/p0_sentence.py`,
   `experiments/l0_reasoning.py`, `experiments/r0_depth.py`: a query can be
   decomposed into sub-reads, each sub-read can refuse, and a refusing leaf
   refuses the whole composition. This is the query-flow skeleton the thinker
   reuses. Multi-box composition is already pre-registered as **P1**
   (`derivation.md` §26: k ∈ {1,2,3} shards, structural-refusal + file-touch
   bars frozen 2026-10-13, runner `p1_crossshard.py` named, not yet built) —
   the natural vehicle for the cross-clay half of the thinker's gate.

3. **Derivation/composition capacity beyond flat storage.** R0/R1 and the
   derivation.md §2/§3 mechanism: ingredients stored once, answers derived by
   chasing relations; conclusions and derived words are *composed at readout,
   not stored* (M0/M1 provenance). This is the "facts can be rederived from the
   language clay" mechanism.

4. **DCT-style calibration already landed on language.** `specs/TRAINING.md`
   §4 G-R5 + `experiments/gr5_dct.py` + `results/gr5_dct.json`: DCT ≥ 0.95 ∧
   GC = 1.0 ⇒ all-exact graduation; SEAL at the cap; harvest tilts only the
   disagreeing dims; purge leaves no exemplar blobs. This is the thinker's
   calibration primitive, already measured on one domain.

5. **Rule/transformation-as-cheap-storage already landed.** M0
   (`experiments/m0_morphology.py`): a transform is stored as one relation pair
   (or a small bounded set), the transform *value* is derived from the rule
   name/seed at readout, and the derived word is computed, not stored. This is
   the shape math/code "rule clay" should copy: store the operator cheaply,
   apply at readout, verify by recomputation.

6. **Addressing that grows with knowledge, not with entries.** D4 signature
   addressing (`specs/derivation.md` §10, `experiments/d4_registry.py`,
   `experiments/d4_erase.py`): address = `atom("sig:" + hex(SHA-256(canonical
   payload)))`, no allocated id strings, uniqueness structural, erase == recall
   at the operating cap (measured safe there). This is the 0-byte-learning
   addressing layer each domain clay inherits.

7. **Fast resident-path latency already measured at scale.** G7/G8
   (`results/g7_latency.json`, `results/g8_kb_scale.json`): warm sharded path
   p50 36–46 ms at 800/1600/3200 (flatness 1.05–1.27×) and 55.5–57.4 ms at
   10²→10⁶ (flatness ≤1.03×), wrong 0. **Scope caveat:** both gates measure
   *one file per query*; the disclosed diagnostic
   (`experiments/diag_crossshard.py`) is linear in files touched
   (1/2/3/4 → 1.00/1.96/3.03/3.89×, decode-bound 98%), so a serialized
   3-clay composition lands ~3× (~110–170 ms) and is **not yet covered** by
   the ≤100 ms budget — P1's latency record is the vehicle for that number.
   The warm-path budget is real for single-box queries; the cold path's G-R6
   failure is the known caveat.

8. **Validation-before-emit pattern already landed.** L0's per-path-edge
   exactness, M0's apply-rule-then-compare-to-truth, D4-1's mutation check
   (wrong-field erase moves the digest). The thinker's validation step is the
   same family: after composing, re-probe the used cores or recompute where
   possible, and refuse the answer if any validation leaf fails.

9. **Shape-replaces-bytes (projection) measured on the clay.** M3
   (`experiments/m3_shape_bytes.py`, `results/m3_shape_bytes.json`,
   2026-10-14, PASS): a scan assigns each data row either shape-only
   (address, **0 pairs**) or bytes (8 pairs); a 200-row table is answered
   **exactly from ONE stored pair** (1,600x saving), substrate **131,072 B at
   every one of 42 builds**, wrong 0, refusal-only past 1,201 pairs, saving
   break exactly the frozen prediction; sequential vs batched queries
   verdict-identical (reads are stateless). The memory model this grounds --
   and the thinker's memory model should state explicitly: **names are
   unlimited and free** (D4/atom: SHA-256, zero bytes); **the resident window
   is small and cycles through time** (G8: 10^6 concepts through constant
   bytes via generate -> write -> use -> erase); **structure is projected on
   demand** (M0/M3: derived at readout, never stored); **bytes are spent only
   on irregularity** (M3's exception rows). Interference (~sqrt N crosstalk)
   bounds the *resident* window -- measured as the refusal wall -- and never
   bounds what is *addressable* or *derivable*. M3R (`derivation.md` §29,
   PASS 2026-10-14) ran it on **real WordNet rows**: same-synset conformance
   is **43% corpus-wide (89,319/206,978)** and 22-60% per frozen window; a
   200-row window answered **200/200 exact from 633 pairs**; wrong 0 across
   all windows; the morphology law measured 0-2/200 (this artifact carries
   no surface plurals - index.noun needed), honest-flagging that real
   conformance depends on which law the domain supplies.

---

## 3. The proposal, concretely

### 3.1 Topology

- **Language clay:** owns dictionary entries (word → fields), morphology/grammar
  rules, sentence/role vocabulary, provenance (derived/remembered). Facts that
  are language-bound (definitions, relations between terms) live here as recipe
  edges. Calibrated by a language-appropriate battery (the G-R5 surface-mutation
  pattern is the existing example). **World facts ruled here (Gap 10):** all
  symbolic, linguistically-expressible facts — including incidental world
  knowledge ("Paris is the capital of France") — are language-clay recipe
  rows; a world-clay split is a sharding decision if volume demands it, not
  an architecture change. Post-M3R the owner also tracks this domain's
  projection laws and measured conformance (synonym-structure **43%**
  corpus-wide on the WordNet registry; morphology ~0 on today's artifact —
  needs index.noun).

- **Math/code clay:** owns symbol vocabulary, operator roles, and a transform
  set stored the M0 way (cheap operator bindings + computed results). Exactness
  is checkable by recomputation. Calibrated by a math/code-appropriate battery
  (operand/operator variants + recomputation truth), **not** by surface mutation
  of a gloss. Post-M3 note: this domain has the strongest projection law
  (everything is recomputable by construction), so its stored set should
  trend to exceptions + arbitrary constants only — a measurable prediction,
  not an assumption.

- **Reasoning clay:** owns the orchestration primitives and the derivation-rule
  concepts (the L0/R0 family). Calibrated by a reasoning-appropriate battery
  (derivation-structure mutations: premise drop/reorder/perturb, rule-cue
  variants, chain break/restore). A rule that graduates is one whose dependency
  structure is clean across that battery; a sealed rule is one the thinker has
  determined is unreliable at current load.

  **Co-location tension (resolve before freezing):** L0's landed result is
  titled *rules live with their facts* and was measured with rules AND facts
  in ONE clay. Splitting derivation rules (here) from the facts they operate
  on (language clay) makes every derivation cross-clay — a surface L0 never
  measured. Either keep a rule's recipes co-located with its facts, or
  pre-register cross-clay derivation as its own P1-style gate before reusing
  L0 as evidence for this topology. Post-M3 note: reasoning's projection
  law IS the L0 rule class; conformance = conclusions derived rather than
  stored (L0: 52 pairs vs 170 flat) — toy-measured only.

- **Bridge/mapping knowledge (Gap 10 ruling):** word↔symbol mappings
  ("plus" → operator, unit conversions, vocabulary alignment) are recipe
  edges in the clay that owns the SOURCE vocabulary — the term being
  translated. A cross-domain query with no bridged mapping refuses at the
  seam (exact-or-refuse), and bridge rows get their own battery item class
  (end-to-end cross-domain cases with ground truth, per Gap 9).

- **Context clay (the temporal medium):** session-scoped working knowledge —
  bindings, focus, session assumptions — as a SAME-SUBSTRATE clay with a
  different lifecycle, designed in §3.4. No new mechanism: T4 digest reset,
  G4 reset cost, G5 selective forgetting, C0/C1 resonance all carry over.

- **Explicit refuse class (Gap 10 ruling, frozen):** statistical/rate
  knowledge ("most X are Y", probabilities, trends) is owned by nobody and
  answered by refusal — it cannot be exact, so it refuses by policy, not
  improvisation (post-data scope invention is the G-R2 failure mode applied
  to taxonomy).

**Per-domain projection laws (post-M3/M3R; conformance is measured, never
assumed):**

| domain | projection law | conformance |
|---|---|---|
| language (incl. world facts) | synonym-set structure, BAG order-free sets, morphology | **43%** corpus-wide (M3R, pointer law); morphology ~0 today (needs index.noun) |
| math/code | recomputation from operators | ~100% by construction; real-table number unmeasured |
| reasoning | L0 rule class | toy-measured (52 vs 170 pairs) |
| bridges | source-vocabulary mapping rows | unmeasured — own battery class |
| context | session lifecycle (write/erase by log) | **measured: C3 PASS** 2026-10-14 (leak 0, H0 digest 75/75, wrong 0 — `results/c3_context.json`) |


- **Thinker:** the DCT calibration regime generalized across domains, plus the
  query driver. It owns:
  - per-concept trained core + battery + calibration state (graduated/sealed/
    battery_empty/non-graduating, loops-to-graduation, DCT/GC distribution,
    battery-mutation profile) per domain;
  - the query decomposer (builds a dependency graph of sub-queries across clays);
  - the refusal propagator (structural, P0/L0/R0 style);
  - the composer (assembles the answer only after every leaf resolved);
  - the validator (re-probe or recompute, refuse if any leaf fails);
  - the cross-clay handoff rule — how a value decoded under clay A's
    codebook/role vocabulary is re-encoded before clay B cues it (currently
    unspecified; Gap 9).

### 3.2 Calibration as the thinker's pattern-identification mechanism

For each concept in each domain, the thinker runs the DCT loop:

- score the full battery through the concept's trained core;
- if the concept reaches DCT ≥ 0.95 ∧ GC = 1.0, mark it **graduated** — it may
  be cued in queries;
- else harvest `(1 − DCT) · ΔV` into the disagreeing dims with the frozen
  difference form `ΔV = role ⊗ (V_target − V_wrong)` (the archive's literal
  product form was tested and rejected pre-runner —
  `experiments/gr5_harvest_check.py`), re-ternarize, re-test;
- at the loop cap, majority-mask remaining noisy dims and mark the concept
  **sealed** — logged separately, never counted as graduated;
- a concept with an empty battery is published as **battery_empty** and excluded
  from the graduated fraction's denominator (the G-R5 convention).

The thinker's "pattern identification through calibration" is then:
it knows, per concept per domain, *what that concept has calibratedly learned to
be robust on* (the battery it graduated under) and *which concepts are sealed*.
That is the thinker's model of its own expertise — a table, not a weight matrix.

### 3.3 Query flow (thinker as driver)

1. Receive a query.
2. Decompose into sub-queries per domain, building a dependency graph.
3. Dispatch each sub-query to the responsible domain clay, cueing only
   **graduated** concepts.
4. Propagate refusal structurally: a refusing leaf refuses the composition it
   belongs to; a missing or sealed concept refuses rather than guessing.
5. Compose the answer only after every leaf resolved.
6. Validate: re-probe the used cores against the query's battery-equivalent, or
   recompute where recomputation is available (M0's apply-rule-then-compare
   pattern). If any validation leaf fails, refuse the answer.
7. Record the validation outcome. Where a leaf failed, **revoke** that
   concept's graduated status first (query-time validation failure means it
   is no longer graduated), then queue its battery item for a **pre-registered**
   re-calibration pass — never an ad-hoc re-tilt: `TRAINING.md` §4 freezes
   *graduated cores are never re-tilted*, and G-R2's ruling allows
   recalibration only via a future pre-registration (the §5   vehicle). Still
   **not** a gradient step.

   **Status: MEASURED 2026-10-14 — gate X6** (`derivation.md` §37, PASS). This
   step was decomposed into **four separable claims**, each barred separately,
   because "it revokes and re-tilts" hides three different things:
   - **C1 revoke** — a query-time validation failure revokes *exactly* the
     concept whose leaf failed (2/seed; the other 6 stay graduated).
   - **C2 refuse** — a revoked concept is never cued again (**0 cues** across
     the whole post-revocation sweep) and a query needing it refuses *whole*,
     **0 partial emissions, zero clay reads**.
   - **C3 inert queue** — the failing item is queued exactly once and the queue
     is **inert**: no harvest counter advances while it is live.
   - **C4 vehicle** — resolution only through the **pre-registered**
     re-calibration pass, which drained the queue to **0** with both concepts
     re-graduating *and correct when cued*.

   The bar that makes this more than bookkeeping is **X6-3: revocation moves
   ZERO clay bytes.** The digest is bit-identical immediately before and after
   every revocation — which is exactly what an in-query re-tilt could not do.
   And **X6-6 makes the refusal meaningful rather than lucky**: the revoked
   concept's clay data is **INTACT** (a direct read of its key still graduates
   it), so the refusal is provably the registry's doing and not coincidental
   breakage. **Honest limit:** X6 shows revocation is safe and mechanical, **not
   that it is the right response** — that needs a real error stream. Queue
   exhaustion and scheduling policy, revocation by a non-validation cause, any
   comparison against a gradient, and cross-clay revocation all remain open
   (§37.7).

### 3.4 Context and temporal state — the context clay (design)

**Why a clay, not ad-hoc RAM.** goal.md's success criteria demand *temporal
reuse* and *no state leakage across sequential queries*; a clay makes both
**structurally checkable**: T4's identity means a session's footprint erases
by exact inverse and the digest must return to the fresh baseline H0.
Leak-freedom stops being a statistical claim and becomes a digest comparison.
The decomposer's per-query dependency graph stays RAM-transient (G-R6's
lesson: memoized state makes latency a fiction); the context clay holds what
must survive *within* a session.

**Contents (session-scoped rows, all addressed, none implicit):**
- *bindings*: referent → entity address ("it" → the row decoded two turns
  ago), written explicitly at binding time, overwritten by erase-then-write
  through the thinker's bounded write-log (exact inverse, T4);
- *focus*: the C0/C1 context vector for the current scope — the cue that
  makes resonance selective (measured: related 0.4999 vs unrelated −0.0002,
  top-1 1.000 at 30% noise);
- *session assumptions* ("assume n = 5"): ordinary rows with session scope.

**Lifecycle (four states, all measurable):**
1. session start: digest == H0 asserted (fresh) or restored via erase-log;
2. mid-session: every write recorded in a bounded RAM write-log (the undo
   record's bytes are reported, not hidden — Gap 4's accounting discipline);
3. overwrite: erase-by-log then write — recency by explicit replacement,
   never decay-saturation (refuse-don't-saturate extends to context);
4. session end: erase every logged write → digest == H0, else the session
   FAILS its leak bar (G5's pattern: selective erase, digest bit-identical).

**Capacity and eviction:** same wall as every box (M3R: refusal-only past
~970 pairs at z* 5.0). The thinker applies a session budget; eviction =
explicit erase-by-log (G5 measured selective forgetting), and an unresolvable
binding refuses — context never guesses a referent, even mid-session.

**Calibration battery (C3's lifecycle gate is now pre-registered — `derivation.md` §30 — and measured PASS 2026-10-14; focus-corruption mutations remain unmeasured):**
rebind-mid-session, drop-a-binding, cross-session bleed probes (every session
address probed after erase-to-H0 must refuse — the vacuity guard as a leak
test), focus-corruption mutations. Graduation conjunction unchanged
(DCT ≥ 0.95 ∧ GC = 1.0); leakage probes grade like vacuity probes (0 false
accepts).

**Cost evidence already landed:** reset ≈ 0.295–0.30× query (G4, G7 arm A);
warm workspace restore = copy of one 131,072 B snapshot (G-R7 arm W);
session-cycle flatness measured at 10⁶ (G8). C3 measures the lifecycle — it
invents no new medium.

**Honest limit (updated 2026-10-14):** the C3 lifecycle itself is measured —
pre-registered in `derivation.md` §30 and **PASS** (leak accepts 0, digest ==
H0 on all 75 trials, wrong 0, `results/c3_context.json`). What remains a
design: focus-corruption calibration, and high-session-load behavior — the
report-only mid-B bleed probe already caught K1's tail in action (a single
role peaked at z 5.396 above z* 5.0 while the 8-role conjunction held), so the
tail is real and disclosed, not hypothetical.

---

## 4. Gaps, and how each can be solved (without breaking the current architecture)

### Gap 1 — The thinker is sketched, not built or measured

**What's missing:** no runner, no bar, no measurement that the thinker actually
composes across three clays with wrong staying 0.

**How to solve without breaking architecture:** pre-register the thinker as a
gate the way P0/L0/M0/G-R5 were pre-registered — freeze the query-flow protocol,
the per-domain battery definitions, the graduation conjunction, the SEAL rule,
the validation step, and the "wrong = 0" standing law, *before* any runner
exists. Start with **one synthetic domain** (a toy math-clay with recomputable
transforms) so the whole compose→validate→refuse loop can be measured end to
end before three real domains are involved. For the cross-clay half, build
**on P1's already-frozen protocol** (`derivation.md` §26) rather than a fresh
freeze — reuse its composition, structural-refusal, and file-touch bars; only
the thinker-specific bars (calibration state, handoff rule, revocation,
validation) are new.

**Risk if done wrong:** inventing a bar after seeing data (the G-R2/G-R3 failure
mode). Avoid by freezing the bar and the battery definitions first.

---

### Gap 2 — Per-domain battery design is undefined for math/code/reasoning

**Status: RESOLVED and MEASURED 2026-10-14 (`derivation.md` §32, gate X1).**
Each domain now earns its own battery and its own graduation numbers, and
G-R5's numbers explicitly do **not** transfer. What was frozen: language =
identity / apply / **swap-sensitivity** (applying rules in either order must
give two *different* exact strings — this is what catches a rule-cue mix-up
that would otherwise answer silently); reasoning = identity / group-read /
**reorder** (the same fillers read through reversed slot roles must give the
same *sorted* group — the BAG law, since probing `isa:2` first returns
`top_2` first); handoff = end-to-end only. **The verdict rule is frozen as
option (a): every item declares an expected verdict AND cause, and counts only
when both match** — premise-drop / chain-break / erase items are *correctly*
answered by refusal, so silently mixing them with G-R5's "refusals count
against DCT" bar would make graduation impossible on any battery containing
them. Measured: L 16+2 of 18, R 24+2 of 26, `graduated ∪ sealed` a disjoint
complete partition, loops-to-graduation 1, wrong 0.

**Original gap text, kept for the record.**

**What's missing:** G-R5's battery is gloss surface mutation. Math/code/reasoning
need their own battery definitions, and "graduation" must mean something domain-
coherent, not "copy G-R5 verbatim."

**How to solve without breaking architecture:** define each domain's battery as a
set of *meaning-preserving* or *meaning-perturbing* transformations that the
domain's core is expected to be robust to, judged by the domain's own exactness
criterion:

- math/code: operand variants, operator-cite variants, input-rounding variants,
  with **recomputation truth** as the judge (the M0 pattern);
- reasoning: premise drop/reorder/perturb, rule-cue variant, chain break/restore,
  with the derivation exactness criterion (L0/R0 pattern).

**Battery-verdict rule (freeze it with the battery):** G-R5's frozen definition
counts refusals *against* DCT, but premise-drop/chain-break items are
*correctly* answered by refusal. So the reasoning battery must either (a)
declare a per-item expected verdict — expected-refusal items count as exact
exactly when they refuse, an explicit pre-registered deviation from the G-R5
bar — or (b) restrict itself to meaning-preserving mutations with
recomputation truth. Mixing them silently would make graduation impossible
on any battery containing correctly-refusing items.

**Honest limit:** this is design work, not a copy. The G-R5 numbers do **not**
transfer; each domain must earn its own graduation numbers.

---

### Gap 3 — "Fluidity" on owned material is plausible; open-world generation is unsolved

**What's missing:** P0/M0 show fluent composition over owned material; the
archive's Emission Law and the unresolved HTEA-1 encoder scope (**both
unverified grey claims** — tagged here per Gap 5's rule) say novel-concept
feeding / open-ended paraphrase / idiomatic generation are not solved by the core
alone.

**How to solve without breaking architecture:** scope "fluid human-like answer" to
**composition over graduated owned material** (P0 sentence, M0 derived surface,
derivation chains), and treat open-world generation as a **separate encoder
problem** that the architecture currently refuses rather than fakes. If a query
needs material not representable by graduated owned concepts, the honest answer is
refusal (or a future encoder path), not hallucination.

**Why this is the right call:** the Grey trap (refusal engine scoring well on
refusal-weighted exams) is the cautionary case; E-i-style "attempt not abstain"
and E-e-style "core agreement" are the guards to carry forward. All three
(Grey trap, E-i, E-e) are **unverified grey claims** — carried as cautions to
reproduce, never as evidence for this proposal.

---

### Gap 4 — Multi-clay capacity/scaling is not measured

**What's missing:** the clay's per-box capacity is bounded (T3/G1: 75 shapes =
600 pairs at z 6.5, G1's best 200 shapes = 1,600 pairs at z 4.5; note K = 1,024
is the G-R line's *vocabulary/population* size, not a box capacity). Three clays
each have their own box, but calibration holds state per concept, and the resident
path's cost at real scale is not yet measured for the multi-clay topology.

**How to solve without breaking architecture:** treat each domain clay as its own
box under the already-measured scaling levers (sharding flat in vocabulary,
D-expansion as a ship-time action, Rust target). Measure the thinker's RAM cost as
*per-concept accumulator + core + battery metadata* and report it, rather than
claiming 0-byte-everything. D4 addressing keeps *address* bytes at 0; it does not
make the trained core or the accumulator free. Scale note for that report: the
DCT float32 accumulator is D × 4 = **256 KiB per concept** (1,024 concepts →
256 MB), while G8's own gate demonstrates *constant active memory* by streaming
generate → write → use → erase — calibration can be streamed per concept the
same way instead of holding every core + battery at once. **Projection lever
   (measured, M3):** the stored set can shrink to *irregularity only* — a
   200-row table served from 1 pair at constant substrate — so the bytes/RAM
   question is about the exception fraction and the calibration state, not
   about any table's flat size.

**Honest limit:** "0-byte learner" is true for addressing and for M0-style transform
storage; it is **not** true for the DCT accumulator/core held during training.

---

### Gap 5 — Grey archive claims must not be trusted blindly

**What's missing:** the proposal leans on the archive's Fusion Law, Containment-0,
DCT regime, Emission Law, AM-18, and the Grey-trap finding. Some of these are
already echoed by the clay repo (DCT in TRAINING.md, composition/refusal in
derivation.md, D4 addressing). Others (Fusion Law as stated, Containment-0 numbers,
the decoder-read-rule lesson, the refusal-engine exam finding) are **archive-side
claims** that the clay repo does not itself own.

**How to solve without breaking architecture:**

- Carry forward only what the clay repo **already cross-references** via
  `specs/handoff.md` (DCT regime, CONTAINMENT-0 ≥128 role-bound slots clean depth 6,
  SR-series as unproven-but-two-useful-measurements).
- Treat the rest as **unverified grey claims** and either (a) reproduce them on
  the clay substrate before building on them, or (b) restate them as external
  hypotheses with an explicit "needs independent reproduction" tag.
- Do **not** cite grey run JSONs as evidence for any clay repo claim.

**Specific flag:** the archive's "Fusion Law" conclusion (superposition fusion
erases dense rule masks; dense masks fuse by corridor) is the main architectural
justification for separate clays. If that claim is genuinely archive-side and not
yet reproduced on this substrate, the honest move is to reproduce the collision
behavior on this clay before making "separate clays per domain" a landing-level
decision. I am **not** assuming it holds here. Partial repo-side echo to account
for: the corridor-erasure half exists as A-9.1 (`TRAINING.md` §2.0, four
KGM-archive sightings, compile-only, non-negotiable) — but A-9.1 governs a
compile step, not domain-mixing collisions; the dense-mask-collision half still
needs its own experiment on this substrate.

---

### Gap 6 — Validation step is described but not standardized

**Status: the two validation families are now BOTH exercised and measured.**
Re-probe validation carries X2's A4(c) — **3/3 injected tampered prior results
caught by a clay re-decode + recompute in both mode A and mode C, 0 wrong
emitted**, which is exactly Gap 6's "independent view" requirement made
falsifiable. Recompute validation carries X2's A1/A2/A3 (**210/210 exact
against an independent `int`/`Fraction` recompute**) and X3's depth ladder
(**42/42, no refusal onset through depth 64**). The *label* Gap 6 asks for —
"which queries get which kind" — is still not standardized as a written rule;
what exists is two pre-registered gates that each chose one family and said so.

**Original gap text, kept for the record.**

**What's missing:** the thinker's validation step says "re-probe or recompute and
refuse if any leaf fails," but there is no standard for which queries get which
kind of validation, what "recompute truth" means per domain, or how validation
failure is recorded as a learning opportunity without turning refusal into a
gradient.

**How to solve without breaking architecture:** standardize on two validation
families already in the architecture:

- **re-probe validation:** re-probe the used graduated concepts' cores against a
  battery-equivalent construction of the query (the DCT language) — with two
  hard requirements: it must be an **independent view** (clay decode is
  deterministic on unchanged counters, so re-cueing with the identical cue is
  a tautology that just returns the first verdict — use a surface mutation of
  the query, an alternate role/cue, or a held-out battery item), and
  "battery-equivalent" must be **defined per domain for a one-off novel
  query**. Where no independent view exists, the honest label is "not validated
  by re-probe" and only recompute validation counts;
- **recompute validation:** where the answer is computable from decoded operands +
  operator, recompute and compare (M0's apply-rule-then-compare pattern).

Record validation failure as *which leaf failed, which battery item / operand
variant it corresponded to, and the disagreeing dims if harvestable* — that is the
learning-opportunity record. Keep refusal structural: a validation failure refuses
the answer, and separately (after revoking graduated status, per §3.3 step 7)
queues the failing leaf for the next pre-registered DCT pass.

---

### Gap 7 — "Super-intelligent thinker" is not yet earned

**Status: substantially advanced, and one CACE posture REFUTED (2026-10-14,
gate X2).** Three clays now run the thinker loop: A0 symbol grounding 30/30,
A1 arithmetic 30/30, A2 algebra 20/20, A3 calculus 20/20 (**210/210 exact, 0
wrong**) against an independent exact kernel, bridge 10/10 bridged with 10/10
unbridged refusing **at the seam**, three-clay **45/45** across two clay
boundaries, vacuity 0 false accepts, and the hand-in-hand bar measured and
non-zero (the exact-core-only control answered 4 unbound-symbol expressions the
clay refused; prior-result recall served 4 subexpressions). What is **not**
earned: the intelligence claim still rests on synthetic single-domain
populations, so per the original framing this remains a goal statement rather
than a result.

**The refutation matters more than the passes.** CACE posture **B ("the clay
computes") is refuted at D = 65,536**: the clay genuinely *holds* the
elementwise sum (probe score doubles 1.0056 → 2.0107 on the second write — the
superposition signature) but cannot *read* it as a distinct answer, because the
sum vector contains its operands and only 15 of 20 single-write
non-vacuity controls avoided falsely reporting a sum. **The clay must
orchestrate; the exact kernel must compute.** Postures **A** and **C** both
hold and are measured.

**Depth is also settled now (gate X3, `derivation.md` §34).** The original Gap 7
caution about G-R2's depth-16 refusal does **not** reproduce on the third clay:
depths {1…64} x {LEFT spine, BALanced}, 3 seeds, **42/42 exact, wrong 0, no
refusal onset through 64**, z flat at 19.3–21.8 against the 5.0 bar. Two
structural readings worth carrying: **depth adds reads, not load** (a fixed leaf
pool keeps the store constant), and **reads scale with node count, not chain
length** — so a 64-long chain costs what a 7-long one does. Recursive
prior-result recall then pays off exactly where the DAG has sharing: on the
spine the largest cached subtree subsumes the rest (176 → 91 reads at depth 64),
while on a balanced tree it barely helps, because the smaller balanced trees are
not subtrees of the larger one.

**Original gap text, kept for the record.** *Earn it incrementally and
measurably: one domain first (language already has G-R5; math/code toy next),
then composition across two domains, then three. Make the intelligence claim
measurable: per-domain graduated-concept coverage, novel-query exactness where
ground truth exists, validation pass rate, refusal sparsity / informativeness.
Avoid the Grey trap of scoring on refusal-weighted metrics.*

**What's missing:** a calibrated exact reasoner across three domains is a strong
claim; the architecture has the primitives, but not the integrated demonstration.

**How to solve without breaking architecture:** earn it incrementally and
measurably: one domain first (language already has G-R5; math/code toy next),
then composition across two domains, then three. Make the intelligence claim
measurable: per-domain graduated-concept coverage, novel-query exactness where
ground truth exists, validation pass rate, refusal sparsity / informativeness.
Avoid the Grey trap of scoring on refusal-weighted metrics.

**Honest limit:** until that demonstration exists, "super-intelligent thinker" is a
goal statement, not a result. Say so.

---

### Gap 8 — External literature is not yet grounded

**Status: PARTIALLY CLOSED 2026-10-14.** The reference appendix now carries a
verified section F (`specs/PROPOSED_THINKER_REFERENCES.md`) covering the gaps
§E itself named: superposed-memory **capacity** (Plate 1995; Plate 2003 book
appendices B–E), a channel-capacity treatment of crosstalk (Frady, Kleyko,
Sommer 2017), **decoding** a superposition (CEUR-WS 2023), **factoring** /
resonator networks (Sommer 2020), and the **D-scaling** question (Ganesan et
al. 2021). Each note says what it supports and what it does not, and **no bar
in this repo moves on a literature number.**

Two entries bear on gates that already landed, which is the point of having
done it: the CEUR-WS decoding paper is **external corroboration of X2's mode-B
refutation** (decoding a superposed bind is "not a trivial task" and is solved
by explain-away steps, not a single similarity test), and Ganesan et al.
finding that binding capacity does **not** scale linearly in dimension is
consistent with the ruling to keep **D expansion deferred**. Neither overrides
a measured result here — D0 stands FAIL as measured, and the mode-B finding is
a result about *this* substrate.

**Still open per §E:** gradient-free / verification-driven correction
specifically *within* VSA or neuro-symbolic systems, and the "refusal engine"
failure mode in evaluation design — where high abstention inflates reported
performance. The latter matters directly to how this repo's exact-or-refuse
numbers should be read by someone else.

**A process lesson is recorded with it.** The first attempt at this scan
**guessed arXiv identifiers and fetched them blind**; two of three were
unrelated papers and would have been cited as if relevant. The rule now adopted:
**no reference enters the appendix without being found by search and then
opened.** A guessed identifier is indistinguishable from a correct one until
read.

**Original gap text, kept for the record.**

**What's missing:** the request asked to also search online for references, and the
proposal currently has no external citations (the archive had none usable).

**How to solve:** run a focused external literature scan for the representation and
calibration ideas the proposal depends on — high-dimensional / hyperdimensional
vector symbolic architectures (HDC/VSA), ternary / holographic representations,
item-memory and cleanup/nearest-neighbor recall, superposition capacity and
bundling/role-binding, and error-harvest / self-correct / curriculum calibration
regimes — and attach a short reference list plus a one-line note on what each
reference is used for. Keep the clay repo's own measurements as the primary ground;
use the literature as context, not as substitutes for measured behavior.

**Risk if done wrong:** over-claiming that a literature result transfers to this
substrate. Avoid by labeling every external reference as "context, not a measured
result of this project," and by not moving any bar based on a literature number.

---

### Gap 9 — The cross-clay handoff interface is undefined

**Status: RESOLVED and MEASURED 2026-10-14 (`derivation.md` §32, gate X1).**
**Rule (a) is frozen**: the only value that crosses a clay boundary is a **NAME
STRING** composed in the source clay, resolved through the *target's* own
registry to the target's own address, and only then cued — in the target's own
namespace, role atom and codebook. Rule (b), a shared cross-clay filler space,
is rejected: it is a substrate change, and a vector crossing is precisely the
hole this gap names, because no graduation ever covered a foreign atom in a
local probe. In the runner `handoff()` is typed `str -> str` and the handoff
log is asserted to be strings only — 60 hops per seed, 0 non-string, target
always in R's namespace. The required **handoff battery class** exists and
passed: end-to-end, unknown-at-target, sealed-at-target, sealed-at-source
(refusing the source and producing **no hop at all**), erase-at-target
(refusing exactly the dependents, digest bit-identical on restore), and
name-identity.

**The cost measurement Gap 9 asked for:** a hop costs **~1.2–1.7 ms** against
~15.9 ms per dispatch cue and ~16.5 ms of validation per query. So rule (a)'s
"encode step per hop" is real but **cheaper than a single clay read** — which
is the argument that makes it affordable rather than merely correct.

**What this still does not cover:** cross-clay **derivation**. X1 resolves the
§3.1 co-location tension by keeping each rule's recipes with its facts (as L0
measured them), so no rule derives across clays. That surface is unmeasured by
construction and cannot be inherited from L0.

**Original gap text, kept for the record.**

**What's missing:** each clay has its own codebook/role vocabulary (§2 item 1),
yet §3.3 dispatches decoded sub-query results between clays with no rule for
re-encoding them. Graduation is per-concept per-clay and no battery exercises
the interface, so composition errors introduced *between* clays fall outside
both calibration and the validator. This is the largest unmeasured surface in
this proposal — P0/L0/M0 are single-clay results being leaned on for a
multi-clay design.

**How to solve without breaking architecture:** freeze a handoff rule together
with the query-flow protocol (Gap 1): either (a) the thinker re-encodes every
crossing value through the target clay's own vocabulary (cost: an encode step
per hop; benefit: each clay's graduation still covers everything it cues), or
(b) a shared cross-clay filler space is declared part of the substrate (cost: a
substrate change; benefit: no re-encode). Whichever is chosen, add a **handoff
battery item class** — end-to-end cross-clay compositions with ground truth —
so the interface itself can be graduated, sealed, or refusing under a frozen
bar. Do not build the three-domain driver before this rule is frozen.

---

### Gap 10 — The domain inventory is not closed

**What's missing (found by auditing §3.1 against goal.md and the M3/M3R
results):** (a) world/encylopedic facts had no explicit owner; (b) bridge/
mapping knowledge was unowned, so every cross-domain query would refuse at
the seam; (c) context/temporal knowledge was absent although goal.md makes
temporal reuse a success criterion; (d) no refuse-policy existed for
statistical/rate knowledge; (e) domains were listed without their projection
laws, and M3R proved conformance is law- and data-dependent (43% vs ~0% on
the same corpus).

**How to solve without breaking architecture:** resolved in this draft by
rulings, each testable: world facts → language clay (a sharding split later,
not an architecture change); bridges → source-vocabulary recipe edges with
their own battery class (§3.1); context → the context clay of §3.4 (same
substrate, lifecycle as the only new design); statistics → frozen refuse
class; projection laws → per-domain table in §3.1 with conformance measured
per domain, never assumed.

**Risk if done wrong:** a domain invented after data exists becomes a
post-hoc scope expansion — the G-R2 failure mode applied to taxonomy. The
close-out discipline: the five rulings above are frozen HERE, before any
thinker runner, and any further domain needs a §5-vehicle pre-registration.

---

## 5. What would make this proposal real (next concrete steps, no editing yet)

1. Freeze a pre-registration for "thinker DCT across one synthetic domain" —
   battery (with Gap 2's verdict rule), graduation conjunction, SEAL rule,
   query-flow protocol (including Gap 9's handoff rule and §3.3's revocation
   of graduated status on validation failure), validation step, wrong = 0 —
   before any thinker runner exists (S2 discipline), reusing P1's frozen
   composition bars (`derivation.md` §26) instead of duplicating them.
2. Reproduce or explicitly tag-as-unverified each archive claim the design depends
   on (Fusion Law collision behavior especially), on the clay substrate.
3. Build the thinker query driver for one synthetic math/code domain with
   recomputable transforms, measure compose→validate→refuse end to end, then
   extend to language and reasoning; pre-register C3 (the §3.4 context
   lifecycle, leak bar included) alongside it.
   **Landed 2026-10-14:** C3 pre-registered (`derivation.md` §30) and
   **PASS** (leak 0, H0 digest 75/75, wrong 0); the driver X0 pre-registered
   in §31 and **PASS** (90/90 exact, 60/60 structural refusals, wrong 0,
   partial emissions 0 — `results/c3_context.json`,
   `results/x0_thinker.json`); **X1** pre-registered in §32 and **PASS** — the
   language and reasoning domains on two clays, with **Gap 2's per-domain
   batteries** (each domain its own battery and its own graduation numbers) and
   **Gap 9's handoff rule** frozen, implemented and measured: **162/162
   answerable exact, 36/36 declared-cause refusals, 219/219 vacuity, 0 partial
   emissions, 0 non-string hops, wrong 0** (`results/x1_thinker.json`).
   **Next in this step: the third clay.** That means the math/code domain plus
   the **bridge/mapping** knowledge Gap 10 left unowned — which must get its
   own battery class pre-registered first (`derivation.md` §33), because adding
   a domain after its data exists is the G-R2 failure mode applied to taxonomy.
   **Landed 2026-10-14: X1 then X2 closed both.** §33 pre-registered the third
   clay (math/code) *merged with CACE*, ran, and **FAILED AS MEASURED on mode B
   alone** with 10 of 13 bars passing: 210/210 exact on arithmetic, algebra and
   calculus against an exact kernel; bridge 10/10 with 10/10 unbridged words
   refusing at the seam; **three clays, 45/45 across two boundaries**; vacuity
   clean; hand-in-hand measured and non-zero. **Mode B — "the clay computes" —
   is REFUTED**: the clay holds the elementwise sum (score doubles 1.0056 →
   2.0107) but cannot read it, because the sum vector contains its operands
   (only 15 of 20 non-vacuity controls passed). **The clay orchestrates; the
   exact kernel computes.** Two other measurements now sit underneath it: P1's
   cross-shard protocol (§26, one file per piece, ~0.4–0.5 ms per extra file)
   and X1's name-crossing handoff (§32, ~1.2–1.7 ms per hop, reconfirmed at
   ~0.15 ms/40 hops in X2). Four readings are settled and worth reusing:
   composed-query cost is **flat in distinct files and linear in pieces** (P1);
   a **name** crossing is cheaper than a clay read and keeps every cue inside a
namespace whose graduation was measured (X1); **every concept graduating is
    not evidence the harvest works** — which is what X1 showed, and what gate
    **X5** then settled (`derivation.md` §36, PASS 2026-10-14) by putting the
    core **in the clay**: per seed 4 graduated / 3 sealed / 1 `battery_empty`,
    5 concepts failing at loop 1 drawing **147–152 harvests over 49–50 events**,
    two **THIN** concepts failing on a *threshold* (not a conflict)
    **graduating after 6 harvests at loops 4 and 7**, every sealed concept
    refusing structurally when cued (0 emissions), and — the reason the core
    lives in the clay — **erasing a retilted concept's pairs returning the
    digest bit-identical**, so a clay-side retilt is reversible under T4. Two
    structural readings worth keeping: a **shared-role conflict can never satisfy
    GC = 1.0** (one decode row, so at most one of an `m > 1` group's targets is
    exact) and the harvest resolves it into a *winner*, not into satisfaction;
    and **`Clay.decode` returns the filler**, so a core must be stored as
    `role ⊗ core` or the role cancels and the probe collapses (storing `core`
    directly put every probe at z 2.57). Still open per §36.6: the **revocation
    path** (3.3 step 7) and harvesting **under the capacity wall**. And **a VSA
    sum is
    unreadable because it contains its summands** — the one measurement that
    should stop anyone from re-trying "let the clay do the arithmetic" (X2).
4. Run the external literature scan and attach a short reference list with usage
   notes, clearly separated from the repo's measured results.

---

*End of proposal. This is a DRAFT architecture sketch. It is consistent with the
current clay architecture's primitives and standing laws (exact-or-refuse, structural
refusal, write-time learn, D4 addressing, DCT calibration, validation-before-emit),
but it is not a landed result and not pre-registered as a gate.*
