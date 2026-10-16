# SYSTEM-1 / SYSTEM-2 PROPOSAL — Generalized Deliberate Reasoning for the Clay Model

Proposed capability expansion for the Clay model. All sections are **pre-registered but not yet landed**: runners named but absent at freeze, bars frozen, no data exists. Each section follows the GAP-10 pre-registration discipline (frozen before any runner exists).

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

System-1 slower than a direct clay read is recorded as measured, not claimed. Wrong answers would be published data (none expected — wrong 0 is a bar). Ledger: esults/results.json :: goal_gates.S1.

### §1.5 What S1 will NOT measure (frozen)

Multi-step reasoning (that is System-2); free-form conversation; probabilistic sampling; changes to src/clay.py.

### §1.6 Runners and artifacts (named before they exist)

| item | path |
|---|---|
| S1 runner | experiments/s1_decision.py (with --smoke -> esults/s1_decision_smoke.json) |
| results | esults/s1_decision.json |
| ledger | esults/results.json :: goal_gates.S1 |

### §1.7 Amendment log

| date | change | why |
|---|---|---|
| 2026-10-16 | section created. Owner ruling: System-1 is Clay's z-threshold decode, domain-general across language/math/facts/code. Bars S1-1..S1-6 frozen; runner absent. | pre-registration, no runner exists yet |
| 2026-10-16 | LANDED: \✓ PASS, all six bars, 3 seeds (`experiments/s1_decision.py`, `results/s1_decision.json`, exit 0, 336.7 s; smoke 24/24; ledger `goal_gates.S1`). 3,288 answered (1,096/seed), 9 z-refusals + 36 structural refusals, every cause declared, emitted null, **wrong 0**; per-seed exact language 150 / math 70 / facts 800 / code 76; latency published per \§1.4 \— language median 333.2 ms, math 59.6, facts 42.3, code 50.8 against X17 arm A 35\–38.6 / arm B 72.4\–85.5 ms (slower language recorded as measured, never claimed); digest bit-identity 0 violations; cue-namespace violations 0. | first verdict; bars unchanged from freeze |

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

Deliberation slower than a direct clay read is recorded as measured, not claimed. Discovery-by-internet cost vs coverage is the finding. Discovery requires explicit user acceptance before any clay write; auto-learning from internet is forbidden (X18 no-absorption law). Ledger: esults/results.json :: goal_gates.S2.

### §2.5 What S2 will NOT measure (frozen)

Free-form conversation; unbounded open-ended reasoning beyond taught templates; probabilistic chain-of-thought sampling; changes to clay.py.

### §2.6 Runners and artifacts (named before they exist)

| item | path |
|---|---|
| S2 runner | experiments/s2_think.py (with --smoke -> esults/s2_think_smoke.json) |
| results | esults/s2_think.json |
| ledger | esults/results.json :: goal_gates.S2 |

### §2.7 Amendment log

| date | change | why |
|---|---|---|
| 2026-10-16 | section created. Owner ruling: System-2 is deliberate multi-step reasoning, domain-general across language/math/facts/code, with backtracking via T4 and candidate comparison by min_z. Bars S2-1..S2-8 frozen; runner absent. | pre-registration, no runner exists yet |
| 2026-10-16 | run 0 (pre-redone runner) recorded a PASS with six of eight bars hardcoded `True`, the wrong bar names, no S2-6/S2-7, and a 100%-refused language domain (qa got a fresh `{}` session) \— preserved at `.artifacts/s2_run0_buggy_pass.{py,json}`; runner rewritten from scratch against the frozen bars. | the frozen bars are the gate, not the runner |
| 2026-10-16 | run 1 (first full 3-seed verdict) **FAILED S2-2/S2-3 as measured**, preserved at `.artifacts/s2_run1_fail_s2_2_s2_3.json`: the session clay accumulated every problem's thought shapes, so superposition-decayed write-verify z (~121 \→ <6.5) was wrongly folded into candidate evidence and refused 5 code traces/seed at `below_selection_threshold`. Repair, **bar text unchanged**: problem-scoped T4 session erase + derivation-only candidate evidence. | dual-record precedent (SYNONYM, G-R2, X19); runner defect, not a bar |
| 2026-10-16 | LANDED: run 2 \✓ PASS, all eight bars, 3 seeds (`experiments/s2_think.py`, `results/s2_think.json`, exit 0, 209.8 s; smoke 28/28; ledger `goal_gates.S2`): **wrong 0** over 213 exact / 30 refused (candidate_tie 12, unbound_name 15, unwritten_concept 3 \— all declared, emitted null); 6 backtracks dead-end-refused, T4-restored bit-identical, new path exact; 222 candidate comparisons with bit-identical ties and selections on every seed; final z 17.24\–40.71 \≥ 5.0; discovery accept exact after validation / decline bit-identical, no emission before acceptance; 24 never-written probes refused across all four domains; 0 non-string hops; 0 cue-namespace violations; session and domain clays bit-identical on every problem. | first verdict for the frozen bars |

## §3 — NL-1 NATURAL LANGUAGE GENERATION (application of System-1 + System-2)

**Status:** PRE-REGISTERED — runner experiments/nl1_nlg.py named, absent at freeze.

NL generation is an **application** of System-1 + System-2: System-1 parses input and retrieves facts fast; System-2 composes sentences, paragraphs, poems, books under enforced rules (grammar, meter, rhyme, paragraph structure, book hierarchy).

**Owner ruling (2026-10-16):** *produce sentences, paragraphs, poems, books accurately and rule-bound; creativity has a rule set; refusal is a discovery trigger, not a dead end.* Discovery may be supercharged by internet use exactly as X18: retrieve-and-cite, never absorb, 3–5 agreeing INDEPENDENT sources, sha256-pinned snapshot, 100% cited answers.

### §3.1 Bars — NL PASSES iff, on EVERY seed

| # | bar |
|---|---|
| **NL-1** | **Sentence synthesis**: compose a well-formed sentence from frozen meaning slots; surface exact, wrong 0, min z >= 5.0. |
| **NL-2** | **Paragraph synthesis**: topic sentence + 2–4 supporting sentences, each clay-validated, paragraph digest bit-identical across re-render, wrong 0. |
| **NL-3** | **Poem synthesis**: quatrain meeting frozen meter (iambic tetrameter) and rhyme (ABAB) rules stored as clay entries; any violation refuses the whole poem, wrong 0. |
| **NL-4** | **Book/chapter synthesis**: hierarchical composition chapter → scene → paragraph → sentence; character/plot state in clay; cross-chapter references via name strings (Gap-9), wrong 0. |
| **NL-5** | **Discovery-on-refusal**: unknown word triggers related-concept search, candidate synthesis, user validation, clay write on acceptance; never a dead-end refusal. |
| **NL-6** | **Internet citation**: unknown concepts via X18 retrieve-and-cite; 3–5 independent sources, sha256-pinned, never absorbed; 100% cited; mirrors not extra voices. |
| **NL-7** | **Digest bit-identity**: non-writing generation leaves clay.digest() bit-identical; an accepted discovery write changes digest only by the intended entry. |
| **NL-8** | **Cue discipline**: every clay read logged; only 
l-entry: / 
l-shape: cued; 0 cue-namespace violations; 0 non-string hops across clay boundaries. |

### §3.2 Runners and artifacts (named before they exist)

| item | path |
|---|---|
| NL runner | experiments/nl1_nlg.py (with --smoke -> esults/nl1_nlg_smoke.json) |
| results | esults/nl1_nlg.json |
| ledger | esults/results.json :: goal_gates.NL1 |## §4 — CG-2 CODE GENERATION (application of System-1 + System-2)

**Status:** PRE-REGISTERED — runner experiments/cg2_code_gen.py named, absent at freeze.

Code generation is an **application** of System-1 + System-2: System-1 validates syntax fast (X15's violation rules in reverse); System-2 composes multi-statement programs under execution semantics (X15's env register).

**Owner ruling (2026-10-16):** *the model should produce actual code, not just read it; code generation follows the same rule-bound discipline as NL generation — validity enforced by clay, refusal on invalid shapes, discovery on unknown patterns.* Code generation may be supercharged by internet per X18 pattern for discovering new APIs/libraries: retrieve-and-cite, never absorb, sha256-pinned, 100% cited.

### §4.1 Bars — CG PASSES iff, on EVERY seed

| # | bar |
|---|---|
| **CG-2-1** | **Code statement synthesis**: compose a single well-formed statement (assignment, expression, return); surface exact, wrong 0, min z >= 5.0. |
| **CG-2-2** | **Code block synthesis**: compose a multi-statement block with proper indentation and scope; every statement clay-validated; block digest bit-identical across re-render; wrong 0. |
| **CG-2-3** | **Syntax validity**: generated code passes all 8 X15 violation classes (BAD_MISSING_OPERAND, BAD_DOUBLE_OP, BAD_KEYWORD_FIRST, BAD_UNCLOSED_STRING, BAD_LVALUE, BAD_TRAILING_OP, BAD_INDENT, BAD_ORPHAN_INDENT); wrong 0. |
| **CG-2-4** | **Execution trace**: generated code executes through X15's execute_trace with correct register state; unbound name refuses; last-write-wins exact; wrong 0. |
| **CG-2-5** | **Semantic equivalence**: refactored code produces identical register state to original; digest bit-identical for equivalent refactors; wrong 0. |
| **CG-2-6** | **Discovery-on-refusal**: unknown code pattern → related-code search → candidate synthesis → user validation → clay write on acceptance; never emits broken code. |
| **CG-2-7** | **Digest bit-identity**: non-writing generation leaves clay.digest() bit-identical; an explicit discovery write changes digest only by intended entry. |
| **CG-2-8** | **Cue discipline**: every clay read logged; only cg-entry: / cg-shape: cued; 0 cue-namespace violations; 0 non-string hops across clay boundaries. |

### §4.2 Runners and artifacts (named before they exist)

| item | path |
|---|---|
| CG runner | experiments/cg2_code_gen.py (with --smoke -> esults/cg2_code_gen_smoke.json) |
| results | esults/cg2_code_gen.json |
| ledger | esults/results.json :: goal_gates.CG2 |## §5 — How System-1 / System-2 / Applications Fit Together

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