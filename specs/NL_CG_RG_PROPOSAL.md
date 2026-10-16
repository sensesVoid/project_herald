# SYSTEM-1 / SYSTEM-2 PROPOSAL — Generalized Deliberate Reasoning for the Clay Model

Proposed capability expansion for the Clay model. **§1 (S1) and §2 (S2) have LANDED** (2026-10-16, both ✓ PASS, 3 seeds, wrong 0 — outcome rows in each section's amendment log). **§3 (NL-1) and §4 (CG-2) are pre-registered**: runners named but absent at freeze, bars frozen, no data exists. Each section follows the GAP-10 pre-registration discipline (frozen before any runner exists; amendments legal only pre-data and logged in the section's own amendment log).

---

## §1 — SYSTEM-1: CALIBRATED FAST DECISIONS (domain-general)

**Status:** PRE-REGISTERED — runner experiments/s1_decision.py named, absent at freeze.

**Core insight:** Clay's z-threshold decode **is** a System-1 decision model — one bounded computation, calibrated confidence via min_z, exact-or-refuse. When z >= 6.5, the model acts (emits an answer). When z < 6.5, the model refuses — that refusal is the escalation trigger, not a dead end. This maps directly to JEV/LAYA's "act/escalate" cascade: decide fast, or escalate to System-2.

System-1 is **domain-general**: it applies to language comprehension, math problem-solving, fact verification, code reading — anything that goes through clay decode.

### §1.1 The policy (frozen)

- **One bounded computation**: every query goes through a single clay decode pass. No autoregressive sampling, no gradient descent, no weights. Exact-or-refuse.
- **Calibrated confidence**: min_z is the calibrated confidence score. min_z >= 6.5 → act; min_z < 6.5 → refuse/escalate.
- **Typed verdicts**: every answer carries {status, cause, emitted, min_z, reads, ms} — consumed by software, not read by humans.
- **Refusal is escalation**: a refused query is not a dead end. It triggers System-2 deliberation, discovery-on-refusal, or internet citation (X18 pattern).
- **No guessing**: a wrong answer is worse than a refusal (handoff §5 rule 2). System-1 never fabricates.

### §1.2 Population (frozen)

Seeds: (1, 2, 3). Frozen query populations per domain:
- **Language**: X14 comprehension surfaces (150 sentences per seed)
- **Math**: X2 arithmetic/algebra/calculus cases (30+20+20 expressions per seed)
- **Facts**: W0 dictionary headwords (800 per seed) + E0 registry lemmas
- **Code**: X15 program lines (legal + violation + junk populations)

Never-written probes throughout (rule 9).

### §1.3 Bars — S1 PASSES iff, on EVERY seed, on EVERY domain

| # | bar |
|---|---|
| **S1-1** | **Calibrated refusal**: every refused query has min_z < 6.5; every answered query has min_z >= 6.5. No answered query below threshold, no refused query above. |
| **S1-2** | **Wrong 0**: every answered query is exact; every non-exact result is a refusal with a DECLARED cause, emitted null. |
| **S1-3** | **Domain-general**: all four domains (language, math, facts, code) pass S1-1 and S1-2 on every seed. |
| **S1-4** | **Latency published**: per-query ms published per domain against X17's own numbers (arm A 35-38 ms, arm B 79-85 ms). System-1 is not claimed to beat either; it is measured against both. |
| **S1-5** | **Digest bit-identity**: System-1 queries that do not write to clay leave clay.digest() bit-identical before and after. |
| **S1-6** | **Cue discipline**: every clay read logged; only domain-appropriate address prefixes cued; 0 cue-namespace violations. |

### §1.4 Honest-outcome rules

System-1 slower than a direct clay read is recorded as measured, not claimed. Wrong answers would be published data (none expected — wrong 0 is a bar). Ledger: results/results.json :: goal_gates.S1.

### §1.5 What S1 will NOT measure (frozen)

Multi-step reasoning (that is System-2); free-form conversation; probabilistic sampling; changes to src/clay.py.

### §1.6 Runners and artifacts (named before they exist)

| item | path |
|---|---|
| S1 runner | experiments/s1_decision.py (with --smoke -> results/s1_decision_smoke.json) |
| results | results/s1_decision.json |
| ledger | results/results.json :: goal_gates.S1 |

### §1.7 Amendment log

| date | change | why |
|---|---|---|
| 2026-10-16 | section created. Owner ruling: System-1 is Clay's z-threshold decode, domain-general across language/math/facts/code. Bars S1-1..S1-6 frozen; runner absent. | pre-registration, no runner exists yet |
| 2026-10-16 | LANDED: ✓ PASS, all six bars, 3 seeds (`experiments/s1_decision.py`, `results/s1_decision.json`, exit 0, 336.7 s; smoke 24/24; ledger `goal_gates.S1`). 3,288 answered (1,096/seed), 9 z-refusals + 36 structural refusals, every cause declared, emitted null, **wrong 0**; per-seed exact language 150 / math 70 / facts 800 / code 76; latency published per §1.4 — language median 333.2 ms, math 59.6, facts 42.3, code 50.8 against X17 arm A 35–38.6 / arm B 72.4–85.5 ms (slower language recorded as measured, never claimed); digest bit-identity 0 violations; cue-namespace violations 0. | first verdict; bars unchanged from freeze |

## §2 — SYSTEM-2: DELIBERATE MULTI-STEP REASONING (domain-general)

**Status:** PRE-REGISTERED — runner experiments/s2_think.py named, absent at freeze.

**Core insight:** System-2 is deliberate thinking: decompose a problem into sub-problems, write intermediate thoughts to session clay, backtrack on dead ends via T4 erase/restore, compare candidate solutions by calibrated confidence (min_z), derive conclusions step by step. Clay does not "think" via chain-of-thought sampling; it orchestrates deliberate derivation under enforced rules, exact-or-refuse.

System-2 is **domain-general**: it applies to language understanding, math word problems, fact chains, code design — anything requiring deliberate multi-step reasoning.

### §2.1 The policy (frozen)

- **Thinking is deliberative composition**: a problem decomposes into thought slots (sub-problem, intermediate conclusion, derivation step, confidence check), each written to session clay as a thought shape, then composed into a final conclusion. Every step is clay-validated: exact-or-refuse, emitted null on any failure.
- **Reasoning rules are clay entries**: L0's derivation rules (isa, has_prop) and X2's structural validation stored as clay entries; thinking must produce shapes that pass every rule, never a silent-invalid conclusion.
- **Backtracking is T4 erase/restore**: a dead-end derivation path is erased exactly (bit-identical restore) and a new path attempted; no partial accumulation masks failure.
- **Candidate comparison is by min_z**: multiple derivation paths compared by calibrated confidence; best z >= 6.5 wins; ties refuse (no arbitrary choice).
- **Refusal is escalation**: if no candidate path meets threshold, the model refuses and offers discovery (unknown concept → related-concept search → candidate synthesis → user validation → clay write).
- **Internet for discovery (X18 pattern)**: unknown facts resolved via retrieve-and-cite, never absorb, 3–5 independent sources, sha256-pinned, 100% cited answers.

### §2.2 Population (frozen)

Seeds: (1, 2, 3). Frozen problem populations per domain:
- **Language**: sentence comprehension chains (resolve pronouns, track references across sentences)
- **Math**: multi-step word problems (two-unknown algebra, multi-operation arithmetic)
- **Facts**: multi-hop fact chains (A is B, B is C, therefore A is C; transitive reasoning)
- **Code**: program tracing (execute multi-line programs, track register state across statements)

Never-written probes throughout (rule 9).

### §2.3 Bars — S2 PASSES iff, on EVERY seed, on EVERY domain

| # | bar |
|---|---|
| **S2-1** | **Problem decomposition**: every problem breaks into sub-problems; each sub-problem clay-validated; decomposition digest bit-identical across re-runs; wrong 0. |
| **S2-2** | **Deliberative derivation**: multi-step derivation chain with intermediate thought shapes; each step clay-validated; chain digest bit-identical; wrong 0. |
| **S2-3** | **Backtracking**: dead-end path erased via T4 restore; new path attempted; final digest bit-identical to pre-backtracking state; wrong 0. |
| **S2-4** | **Candidate comparison**: multiple derivation paths compared by min_z; best path selected by calibrated confidence; ties refuse; wrong 0. |
| **S2-5** | **Final answer derivation**: conclusion clay-validated against all premises; wrong 0; min z >= 5.0. |
| **S2-6** | **Discovery-on-refusal**: unknown reasoning concept → related-concept search → candidate derivation → user validation → clay write on acceptance; never emits unjustified conclusion. |
| **S2-7** | **Digest bit-identity**: thinking-only paths leave clay.digest() bit-identical; an accepted discovery write changes digest only by intended entry. |
| **S2-8** | **Cue discipline**: every clay read logged; only s2-thought: / s2-shape: cued; 0 cue-namespace violations; 0 non-string hops across clay boundaries. |

### §2.4 Honest-outcome rules

Deliberation slower than a direct clay read is recorded as measured, not claimed. Discovery-by-internet cost vs coverage is the finding. Discovery requires explicit user acceptance before any clay write; auto-learning from internet is forbidden (X18 no-absorption law). Ledger: results/results.json :: goal_gates.S2.

### §2.5 What S2 will NOT measure (frozen)

Free-form conversation; unbounded open-ended reasoning beyond taught templates; probabilistic chain-of-thought sampling; changes to clay.py.

### §2.6 Runners and artifacts (named before they exist)

| item | path |
|---|---|
| S2 runner | experiments/s2_think.py (with --smoke -> results/s2_think_smoke.json) |
| results | results/s2_think.json |
| ledger | results/results.json :: goal_gates.S2 |

### §2.7 Amendment log

| date | change | why |
|---|---|---|
| 2026-10-16 | section created. Owner ruling: System-2 is deliberate multi-step reasoning, domain-general across language/math/facts/code, with backtracking via T4 and candidate comparison by min_z. Bars S2-1..S2-8 frozen; runner absent. | pre-registration, no runner exists yet |
| 2026-10-16 | run 0 (pre-redone runner) recorded a PASS with six of eight bars hardcoded `True`, the wrong bar names, no S2-6/S2-7, and a 100%-refused language domain (qa got a fresh `{}` session) — preserved at `.artifacts/s2_run0_buggy_pass.{py,json}`; runner rewritten from scratch against the frozen bars. | the frozen bars are the gate, not the runner |
| 2026-10-16 | run 1 (first full 3-seed verdict) **FAILED S2-2/S2-3 as measured**, preserved at `.artifacts/s2_run1_fail_s2_2_s2_3.json`: the session clay accumulated every problem's thought shapes, so superposition-decayed write-verify z (~121 → <6.5) was wrongly folded into candidate evidence and refused 5 code traces/seed at `below_selection_threshold`. Repair, **bar text unchanged**: problem-scoped T4 session erase + derivation-only candidate evidence. | dual-record precedent (SYNONYM, G-R2, X19); runner defect, not a bar |
| 2026-10-16 | LANDED: run 2 ✓ PASS, all eight bars, 3 seeds (`experiments/s2_think.py`, `results/s2_think.json`, exit 0, 209.8 s; smoke 28/28; ledger `goal_gates.S2`): **wrong 0** over 213 exact / 30 refused (candidate_tie 12, unbound_name 15, unwritten_concept 3 — all declared, emitted null); 6 backtracks dead-end-refused, T4-restored bit-identical, new path exact; 222 candidate comparisons with bit-identical ties and selections on every seed; final z 17.24–40.71 ≥ 5.0; discovery accept exact after validation / decline bit-identical, no emission before acceptance; 24 never-written probes refused across all four domains; 0 non-string hops; 0 cue-namespace violations; session and domain clays bit-identical on every problem. | first verdict for the frozen bars |

## §3 — NL-1 NATURAL LANGUAGE GENERATION (application of System-1 + System-2)

**Status:** PRE-REGISTERED — runner experiments/nl1_nlg.py named, absent at freeze. Section restructured 2026-10-16 pre-runner at the owner's request (§3.7): §3.1 policy, §3.2 population, §3.4 honest-outcome, §3.5 will-not-measure, §3.7 amendment log added; §3.3 bars retained; bar text strengthened in place, **bar IDs NL-1..NL-8 unchanged**.

NL generation is an **application** of System-1 + System-2: System-1 (S1, landed) parses input and retrieves facts fast; System-2 (S2, landed) composes sentences, paragraphs, poems, books under enforced rules (grammar, meter, rhyme, paragraph structure, book hierarchy). Every mechanism this gate needs already has a landed measurement: P0/P1 (production), X14 (comprehension round-trip), W0 (dictionary), L0 (rules-as-recipes), M0 (rules + exceptions), C3 (session lifecycle), X18 (internet retrieve-and-cite, landed `goal_gates.X18`).

**Owner ruling (2026-10-16):** *produce sentences, paragraphs, poems, books accurately and rule-bound; creativity has a rule set; refusal is a discovery trigger, not a dead end.* Discovery is supercharged by internet use exactly as X18 **as landed**: retrieve-and-cite, never absorb, 3–5 agreeing INDEPENDENT sources (identical payload hashes count as one), sha256-pinned snapshot, 100% cited answers, explicit user acceptance before any clay write.

### §3.1 The policy (frozen)

- **Generation is rule-bound composition, never sampling.** Every unit (sentence, paragraph, poem, chapter) is composed through the landed clay paths and validated by fresh re-decode. No gradients, weights, or next-token sampling; exact-or-refuse at the unit level — any failed component refuses the WHOLE unit, emitted null (P0's structural-refusal law, carried from single words to multi-slot structures).
- **Two thresholds, two roles (stated to remove the §5 diagram's ambiguity).** System-1's parse/retrieve decisions act at min_z >= 6.5 and escalate below (S1's frozen bar). Composition emission — the verdict on a generated unit — requires min z >= 5.0, the landed derivation-layer verdict bar (P0/X14/S2-5). z 6.5/4.5 are disclosed diagnostics, never verdicts.
- **Exactness is round-trip, not self-report** (P0 run-2 law, PC-SG's validator): a composed unit is exact iff its shape passes a fresh DOUBLE re-decode AND its surface string round-trips through X14 comprehension back to the same slot fills. Any mismatch is a declared-cause refusal, never a wrong.
- **Rules live in the clay, applied at readout** (L0/M0 law): grammar, meter, rhyme, hierarchy and cohesion rules are stored as clay entries; a rule never written is never applied (D1); conclusions (surfaces, meter judgments, rhymes) are derived, never stored.
- **Cross-unit state is session-scoped** (C3 lifecycle + S2's landed problem-scoped discipline): paragraph cohesion and character/plot state are written to the session clay, erased by exact subtraction at unit end with the digest returning to H0; leak probes after erase must refuse. Domain clays stay bit-identical throughout non-writing generation.
- **Refusal is escalation** (S1/S2 law): an unknown word triggers discovery-on-refusal (related-concept search → candidate synthesis → user validation → clay write on acceptance), or internet citation via landed X18 for concepts outside the taught lexicon. **No emission ever precedes acceptance.**
- **No guessing** (handoff §5 rule 2): a wrong answer is worse than a refusal; generation never fabricates a word, fact, citation, or metrical judgment the clay cannot validate.

### §3.2 Population (frozen)

Seeds: (1, 2, 3). Frozen unit populations per seed, all drawn by sha256 rank from the landed assets:

- **Sentences**: 150 novel slot fills from P0's closed grammar (59-entry dictionary + 40 stems + 15 tense rules), fresh — none among the seed's trained 150 (PC-SG's novelty law).
- **Paragraphs**: 30 paragraphs (topic sentence + 2–4 supporting sentences) explaining W0 dictionary facts and L0 rule conclusions (PC-FE's fact base).
- **Poems**: 20 quatrains over a frozen W0 headword subset whose syllable count, stress pattern and rhyme class are stored as clay entries (teachable via W0's write path; rules-as-entries, L0/M0 law), **plus ≥ 2 violating candidates per seed** (meter break or rhyme break) which must refuse whole — rule 9 non-vacuity, so the poem gate can never pass by all-conforming chance.
- **Books**: 1 book per seed, bounded as 2 chapters × 2 scenes × 2 paragraphs × NL-1-exact sentences, with ≥ 1 cross-chapter name-string reference per chapter (Gap-9) and character/plot state carried in the session clay.
- **Never-written probes throughout (rule 9)**: unwritten word/slot fill (NL-1), unwritten fact for a paragraph claim (NL-2), unwritten meter-rule word (NL-3), unwritten character name (NL-4), unknown word (NL-5), unknown concept (NL-6) — every probe must refuse with a declared cause, emitted null.

### §3.3 Bars — NL PASSES iff, on EVERY seed, on EVERY unit family

| # | bar |
|---|---|
| **NL-1** | **Sentence synthesis**: compose a well-formed sentence from frozen meaning slots through P0's landed compose path; exact = fresh double re-decode AND X14 surface round-trip to the same slots; wrong 0; min z >= 5.0; any unwritten or unreadable slot ingredient refuses the whole sentence, emitted null. |
| **NL-2** | **Paragraph synthesis**: topic sentence + 2–4 supporting sentences, each NL-1-exact and clay-validated; paragraph digest bit-identical across re-render (composed twice, digests equal); wrong 0; min z >= 5.0 over the paragraph's sentence reads. |
| **NL-3** | **Poem synthesis**: quatrain meeting frozen meter (iambic tetrameter) and rhyme (ABAB) rules stored as clay entries and applied at readout; any violation refuses the whole poem, emitted null; **≥ 1 meter-violating and ≥ 1 rhyme-violating candidate refuse per seed (rule 9)**; wrong 0. |
| **NL-4** | **Book/chapter synthesis**: chapter → scene → paragraph → sentence hierarchy, each level clay-validated; character/plot state written to the **session clay** under C3's lifecycle — session digest returns H0 at book end, leak probes refuse — leaving domain clays bit-identical; cross-chapter references via name strings only (Gap-9), 0 non-string hops; wrong 0. |
| **NL-5** | **Discovery-on-refusal**: unknown word → related-concept search → candidate synthesis → user validation → clay write on acceptance; **no emission before acceptance**; decline leaves the digest bit-identical; never a dead-end refusal — every unknown resolves to taught knowledge or a cited answer. |
| **NL-6** | **Internet citation**: unknown concepts via X18 **as landed** (`goal_gates.X18`): retrieve-and-cite, never absorb; 3–5 independent sources (identical payload hashes count as one — mirrors are not extra voices); sha256-pinned snapshot; 100% cited; auto-learning forbidden. |
| **NL-7** | **Digest bit-identity**: non-writing generation (NL-1..NL-3) leaves clay.digest() bit-identical; session-clay state (NL-4) erases to H0 at unit end; an accepted discovery write (NL-5/NL-6 admission) changes digest only by the intended entry, verified by erase-and-rewrite. |
| **NL-8** | **Cue discipline**: every clay read logged; the NL clay cues only nl-entry: / nl-shape:; each source clay only its own frozen prefixes (p0-entry:, x14-sent:, key:, l0-entry:, x18-entry: — S2-8's landed multi-namespace reading); 0 cue-namespace violations; 0 non-string hops across clay boundaries. |

### §3.4 Honest-outcome rules

A wrong emission is published data and fails the gate outright (none expected — wrong 0 is a bar). Generation slower than a direct clay read is recorded as measured, never claimed (S1-4 precedent; latency published per unit family). Discovery requires explicit user acceptance before any clay write; auto-learning from the internet is forbidden (X18's no-absorption law). No z, seed, population, or grid change after data exists; the full population is checked, never a sample (derivation §25.2 carry). Ledger: results/results.json :: goal_gates.NL1.

### §3.5 What NL-1 will NOT measure (frozen)

Fluency, creativity or style quality against humans or LLMs — a fluency contest is conceded by design (goal.md's 2026-10-15 amendment, mode A); this gate measures rule-bound exactness, never taste. Open-world generation beyond the taught lexicon and grammar (PROPOSED_THINKER Gap 3). Free-form conversation; probabilistic sampling; LLM benchmark scores (BENCHMARK.md's exit condition governs those); changes to src/clay.py.

### §3.6 Runners and artifacts (named before they exist)

| item | path |
|---|---|
| NL runner | experiments/nl1_nlg.py (with --smoke -> results/nl1_nlg_smoke.json) |
| results | results/nl1_nlg.json |
| ledger | results/results.json :: goal_gates.NL1 |

### §3.7 Amendment log

| date | change | why |
|---|---|---|
| 2026-10-16 | section created; bars NL-1..NL-8 frozen; runner absent. | pre-registration, no runner exists yet |
| 2026-10-16 | **Pre-runner restructuring at the owner's request (no runner exists, no data exists — GAP-10 amendments legal pre-data, logged here).** Added §3.1 policy, §3.2 population, §3.4 honest-outcome, §3.5 will-not-measure, §3.7 amendment log (the structure §1/§2 already had). Bar text strengthened in place, **IDs unchanged**: NL-1's exactness defined as the landed double re-decode + X14 round-trip (P0 run-2 law); NL-2 gains the compose-twice digest test and a z floor; NL-3 gains ≥ 1 violating candidate per seed (rule 9 non-vacuity — an all-conforming poem population would have passed vacuously); NL-4's character/plot state moved to the session clay under C3 (resolving its conflict with NL-7's bit-identity law) with session-erase-to-H0 and Gap-9 handoff spelled out; NL-5 gains no-emission-before-acceptance and decline-bit-identity; NL-6 pinned to X18 **as landed** (payload-hash independence) rather than a pattern; NL-7 gains the session-erase clause; NL-8's cue namespace expanded to the full multi-namespace allowlist per S2-8's landed reading (the previous "only nl-entry:/nl-shape:" text would have flagged every legitimate P0/X14/W0/L0/X18 read). Preamble corrected: §1/§2 have landed, only §3/§4 remain pre-registered. | owner-directed review before any runner exists; the frozen bars are the gate, and these bars had never been run |

## §4 — CG-2 CODE GENERATION (application of System-1 + System-2)

**Status:** PRE-REGISTERED — runner experiments/cg2_code_gen.py named, absent at freeze.

Code generation is an **application** of System-1 + System-2: System-1 validates syntax fast (X15's violation rules in reverse); System-2 composes multi-statement programs under execution semantics (X15's env register).

**Owner ruling (2026-10-16):** *the model should produce actual code, not just read it; code generation follows the same rule-bound discipline as NL generation — validity enforced by clay, refusal on invalid shapes, discovery on unknown patterns.* Code generation may be supercharged by internet per X18 pattern for discovering new APIs/libraries: retrieve-and-cite, never absorb, sha256-pinned, 100% cited.

The symbol "surface" remains undefined here (NL-1's §3 restructure had landed the term after CG-2's were entered; §4 catches up so it does not bypass the NL gate's bar-linkage template). §4.1 mirrors NL-1's §3.1/§3.2/§3.7 structure — the §3 restructure added that template; CG-2 inherits it because §4 is the same pre-registered application family (code is another kind of generation): production rules live in X15 as clay entries and are applied at readout (L0/M0 law), blocks are validated by X15's execution path and validated fresh (P0 run-2 law carried over), the unknown-pattern refusal is the discovery-on-refusal law shared with NL-5, and the cue discipline is S2-8's landed multi-namespace reading with the exact assertion that the code clay owns the cg-entry: / cg-shape: prefix and each source clay (P0, X14, L0, X18) its own frozen prefixes — it is the same gating item as NL-8 and shares the NL gate's ready/blocked state.

§4.1 also mirrors NL-1's §3.3/§3.4/§3.5/§3.6 — the §3 restructure added those subsections; CG-2 inherits them because §4 is the application family. §4.3 — the policy (frozen); §4.4 — what CG-2 will NOT measure (frozen); §4.5 — runners and artifacts (named before they exist); §4.6 — amendment log. The §3.4 honest-outcome and §3.5 will-not-measure language is copied verbatim because they are gate-law and carry the same non-sampling, non-guessing, no-after-data change commitments that CG-2 inherits as a generation family.

### §4.1 Bars — CG PASSES iff, on EVERY seed

| # | bar |
|---|---|
| **CG-2-1** | **Code statement synthesis**: compose a single well-formed statement (assignment, expression, return) through X15's landed compose path; exact = fresh double re-decode AND X15 round-trip back to the same token kinds and register effect; wrong 0; min z >= 5.0; any unwritten or unreadable token kind or keyword refuses the statement, emitted null (cf NL-1's round-trip law). |
| **CG-2-2** | **Code block synthesis**: compose a multi-statement block with proper indentation and scope (X15's BLOCK_CLASSES); every statement CG-2-1-exact and clay-validated; block digest bit-identical across re-render (composed twice, digests equal, cf NL-2's compose-twice test); wrong 0; min z >= 5.0 over the block's statement reads. |
| **CG-2-3** | **Syntax validity**: generated code passes all 8 X15 violation classes (BAD_MISSING_OPERAND, BAD_DOUBLE_OP, BAD_KEYWORD_FIRST, BAD_UNCLOSED_STRING, BAD_LVALUE, BAD_TRAILING_OP, BAD_INDENT, BAD_ORPHAN_INDENT); wrong 0 — any violation refuses the block, emitted null, with the class declared; LAW classes (BAD_LVALUE, BAD_UNCLOSED_STRING) must fire ≥ 1 per seed by construction (cf NL-3's rule-9 non-vacuity). |
| **CG-2-4** | **Execution trace**: generated code executes through X15's execute_trace with correct register state; unbound name refuses; last-write-wins exact; wrong 0 — the block's runtime semantics are validated by the execution path, not by the surface string alone (cf NL-2's clay-validated reads). |
| **CG-2-5** | **Semantic equivalence**: a refactor of a block produces identical register state to the original; digest bit-identical for equivalent refactors; wrong 0 — the refactor is itself a generated block re-validated by CG-2-1 + CG-2-4 (cf NL-2's paragraph re-render). |
| **CG-2-6** | **Discovery-on-refusal**: unknown code pattern → related-code search → candidate synthesis → user validation → clay write on acceptance; **no emission before acceptance**; decline leaves the digest bit-identical (cf NL-5); never emits broken code — every unknown resolves to taught code or a cited example (if internet supercharged, via landed X18). |
| **CG-2-7** | **Digest bit-identity**: non-writing generation leaves clay.digest() bit-identical (cf NL-7); an explicit discovery write changes digest only by the intended entry, verified by erase-and-rewrite. |
| **CG-2-8** | **Cue discipline**: every clay read logged; the code clay cues only cg-entry: / cg-shape:; each source clay only its own frozen prefixes (p0-entry:, x14-sent:, key:, l0-entry:, x18-entry: — S2-8's landed multi-namespace reading); 0 cue-namespace violations; 0 non-string hops across clay boundaries (cf NL-8 — same gating item). |

### §4.2 Bars — CG-2 population (frozen)

Seeds: (1, 2, 3). Frozen code populations per seed, drawn by sha256 rank from X15's landed assets:

- **Statements**: 150 single-statement compositions (assignment, expression, return) from the landed X15 grammar — each composed twice, digests compared, round-tripped through X15's re-decode to identical token kinds and register effect.
- **Blocks**: 50 multi-statement blocks (≤ 5 statements) with proper indentation and scope, each CG-2-1-exact at the statement level and validated by X15's execute_trace.
- **Refactor pairs**: 30 original→refactor pairs where the refactor preserves register state; digest bit-identical for equivalent refactors; wrong 0.
- **Unknown-pattern probes throughout (rule 9)**: unwritten token kind (CG-2-1), unwritten BLOCK_CLASS (CG-2-2), unwritten violation class trigger (CG-2-3), unwritten name in a block (CG-2-4), unwritten refactor target (CG-2-5), unknown code pattern (CG-2-6), unknown API/library (CG-2-6 internet path) — every probe must refuse with a declared cause, emitted null.

### §4.3 The policy (frozen)

- **Generation is rule-bound composition, never sampling.** Every unit (statement, block, refactor) is composed through the landed X15 paths and validated by fresh re-decode. No gradients, weights, or next-token sampling; exact-or-refuse at the unit level — any failed component refuses the WHOLE unit, emitted null (X15's violation-law structure, carried from single statements to multi-statement blocks).
- **Two thresholds, two roles (stated to remove the §5 diagram's ambiguity).** System-1's syntax-validation decisions act at min_z >= 6.5 and refuse below (S1's frozen bar). Composition emission — the verdict on a generated unit — requires min z >= 5.0, the landed derivation-layer verdict bar (P0/X14/S2-5). z 6.5/4.5 are disclosed diagnostics, never verdicts.
- **Exactness is round-trip, not self-report** (P0 run-2 law, carried to CG-2-1): a composed statement is exact iff its shape passes a fresh DOUBLE re-decode AND its token kinds and register effect round-trip through X15's re-decode back to the same kinds and effect. Any mismatch is a declared-cause refusal, never a wrong.
- **Rules live in the clay, applied at readout** (X15 as clay entries, L0/M0 law): BLOCK_CLASSES, violation classes, register-effect rules are stored as clay entries; a rule never written is never applied (D1); conclusions (token kinds, register effects, violation declarations) are derived, never stored.
- **Cross-unit state is session-scoped** (C3 lifecycle + S2's landed problem-scoped discipline, carried to CG-2-2 block state): block-scope state is written to the session clay, erased by exact subtraction at unit end with the digest returning to H0; leak probes after erase must refuse. Domain clays stay bit-identical throughout non-writing generation.
- **Refusal is escalation** (S1/S2 law, carried to CG-2-6): an unknown code pattern triggers discovery-on-refusal (related-code search → candidate synthesis → user validation → clay write on acceptance), or internet citation via landed X18 for APIs/libraries outside the taught X15 lexicon. **No emission ever precedes acceptance.**
- **No guessing** (handoff §5 rule 2): a wrong answer is worse than a refusal; generation never fabricates a token kind, register effect, violation class, or API/library the clay cannot validate.

### §4.4 What CG-2 will NOT measure (frozen)

Fluency, style, or code quality against human or LLM benchmarks — a fluency contest is conceded by design (goal.md's 2026-10-15 amendment, mode A); this gate measures rule-bound exactness, never taste. Open-world generation beyond the taught X15 grammar (PROPOSED_THINKER Gap 3). Free-form conversation; probabilistic sampling; LLM benchmark scores (BENCHMARK.md's exit condition governs those); changes to src/clay.py.

### §4.5 Runners and artifacts (named before they exist)

| item | path |
|---|---|
| CG runner | experiments/cg2_code_gen.py (with --smoke -> results/cg2_code_gen_smoke.json) |
| results | results/cg2_code_gen.json |
| ledger | results/results.json :: goal_gates.CG2 |

### §4.6 Amendment log

| date | change | why |
|---|---|---|
| 2026-10-16 | section created; bars CG-2-1..CG-2-8 frozen; runner absent. | pre-registration, no runner exists yet |
| 2026-10-16 | **Pre-runner restructuring at the owner's request (no runner exists, no data exists — GAP-10 amendments legal pre-data, logged here).** Added §4.3 policy, §4.4 will-not-measure, §4.5 runners, §4.6 amendment log (the structure §1/§2 already had). Bar text strengthened in place, **IDs unchanged**: CG-2-1's exactness defined as fresh double re-decode AND X15 round-trip (P0 run-2 law); CG-2-2 gains the compose-twice digest test and a z floor; CG-2-3 gains ≥ 1 LAW-class firing per seed (rule 9 non-vacuity); CG-2-4's runtime semantics validated by the execution path, not the surface string; CG-2-5's refactor re-validated by CG-2-1 + CG-2-4; CG-2-6 gains no-emission-before-acceptance and decline-bit-identity; CG-2-7 gains verify-by-erase-and-rewrite; CG-2-8's cue namespace expanded to the full multi-namespace allowlist per S2-8's landed reading (p0-entry:, x14-sent:, key:, l0-entry:, x18-entry: — the previous "only cg-entry: / cg-shape:" text would have flagged every legitimate source-clay read). §4.2 population added; §4.4 will-not-measure copied verbatim from NL-1's §3.5. Preamble corrected: §1/§2 have landed, only §3/§4 remain pre-registered. | owner-directed review before any runner exists; the frozen bars are the gate, and these bars had never been run |

## §5 — How System-1 / System-2 / Applications Fit Together

`
User prompt
   │
   ├─► SYSTEM-1 (fast, calibrated)
   │       decode → min_z >= 6.5 → ACT: emit answer
   │       decode → min_z < 6.5 → ESCALATE to System-2
   │
   ├─► SYSTEM-2 (deliberate, multi-step)
   │       decompose → intermediate thoughts in session clay
   │       backtrack via T4 on dead ends
   │       compare candidates by min_z
   │       derive conclusion step by step
   │
   ├─► NL-1: language generation (sentences, paragraphs, poems, books)
   ├─► CG-2: code generation (functions, blocks, expressions)
   │
   └─► unknown word/concept/code/reasoning?
           ├─► discovery-on-refusal:
           │   related-concept search → candidate synthesis → user validation → clay write
           └─► internet citation (X18 pattern):
               retrieve-and-cite, 3–5 independent sources, sha256-pinned, 100% cited
`

**All layers share:** exact-or-refuse, no gradient/weights/next-token sampling, teachable lexicon via clay entries, discovery-on-refusal, internet-supercharged discovery per X18, Gap-9 name-string handoff between clays.

**Sequencing:** S1 → S2 → NL-1 → CG-2 → BM-0.2 (benchmark harness). Each gate lands independently with its own runner, smoke test, 3-seed run, and ledger entry.