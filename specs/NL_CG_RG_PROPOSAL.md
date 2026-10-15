# NL / CG / RG PROPOSAL â€” Natural Language, Code Generation, System-2 Thinking

Proposed capability expansion for the Clay model. All three sections are **pre-registered but not yet landed**: runners named but absent at freeze, bars frozen, no data exists. Each section follows the GAP-10 pre-registration discipline (frozen before any runner exists).

---

## Â§1 â€” NL-1 NATURAL LANGUAGE GENERATION (sentences, paragraphs, poems, books via compositional shapes)

**Status:** PRE-REGISTERED â€” runner `experiments/nl1_nlg.py` named, absent at freeze.

**Owner ruling (2026-10-16):** *produce sentences, paragraphs, poems, books accurately and rule-bound; creativity has a rule set; refusal is a discovery trigger, not a dead end.* Discovery may be supercharged by internet use exactly as X18: retrieve-and-cite, never absorb, 3â€“5 agreeing INDEPENDENT sources, sha256-pinned snapshot, 100% cited answers.

### Â§1.1 The policy (frozen)

- **Generation is shape composition**: a meaning decomposes into slots (subject, verb, object, modifier, tense, meter role, rhyme role), each resolved from clay entries, then rendered as a surface string. Every render is clay-validated: exact-or-refuse, emitted null on any failure.
- **Rules are clay entries**: grammar (agreement, word order), meter (iambic tetrameter), rhyme (ABAB), paragraph structure (topic + support), book hierarchy (chapter â†’ scene â†’ paragraph â†’ sentence) are all clay pairs/roles enforced at generation time. A rule violation refuses the whole output.
- **Lexicon is teachable**: headwords, parts of speech, inflections, semantic neighbors are W0-style dictionary entries. Adding a word = writing a clay entry. No training, no weights.
- **Refusal is discovery**: on an unknown word/concept, search related clay concepts, synthesize a candidate, present for user validation, write to clay on acceptance. Never a dead end.
- **Internet for discovery (X18 pattern)**: retrieve-and-cite, never absorb; 3â€“5 independent sources; sha256-pinned snapshot; 100% cited answers; mirrors are not extra voices.
- **Gap-9 handoff**: only a NAME STRING crosses a clay boundary, resolved through the target's own registry.

### Â§1.2 Population (frozen)

Seeds: (1, 2, 3), worlds built as in X14/X15/X2. Frozen lexicon: expanded P0 vocabulary plus W0 headwords. Frozen templates: sentence, paragraph, poem-stanza, book-chapter templates keyed by intent type. Frozen prompts: "explain why the sky is blue", "write a quatrain about clay", "summarize photosynthesis in one paragraph", "tell a three-sentence story about a seed". Never-written probes throughout (rule 9).
### Â§1.3 Bars â€” NL PASSES iff, on EVERY seed

| # | bar |
|---|---|
| **NL-1** | **Sentence synthesis**: compose a well-formed sentence from frozen meaning slots; surface exact, wrong 0, min z â‰¥ 5.0. |
| **NL-2** | **Paragraph synthesis**: topic sentence + 2â€“4 supporting sentences, each clay-validated, paragraph digest bit-identical across re-render, wrong 0. |
| **NL-3** | **Poem synthesis**: quatrain meeting frozen meter (iambic tetrameter) and rhyme (ABAB) rules stored as clay entries; any violation refuses the whole poem, wrong 0. |
| **NL-4** | **Book/chapter synthesis**: hierarchical composition chapter â†’ scene â†’ paragraph â†’ sentence; character/plot state in clay; cross-chapter references via name strings (Gap-9), wrong 0. |
| **NL-5** | **Discovery-on-refusal**: unknown word triggers related-concept search, candidate synthesis, user validation, clay write on acceptance; never a dead-end refusal. |
| **NL-6** | **Internet citation**: unknown concepts via X18 retrieve-and-cite; 3â€“5 independent sources, sha256-pinned, never absorbed; 100% cited; mirrors not extra voices. |
| **NL-7** | **Digest bit-identity**: non-writing generation leaves `clay.digest()` bit-identical; an accepted discovery write changes digest only by the intended entry. |
| **NL-8** | **Cue discipline**: every clay read logged; only `nl-entry:` / `nl-shape:` cued; 0 cue-namespace violations; 0 non-string hops across clay boundaries. |

### Â§1.4 Honest-outcome rules

Generation slower than a direct clay read is recorded as measured, not claimed. Discovery-by-internet cost vs coverage is the finding, not hidden. Discovery requires explicit user acceptance before any clay write; auto-learning from internet is forbidden (X18 no-absorption law). Ledger: `results/results.json :: goal_gates.NL1`.

### Â§1.5 What NL will NOT measure (frozen)

Free conversation/dialogue beyond single-turn prompts; essay coherence beyond book/chapter hierarchy; probabilistic fluency; changes to `clay.py` for gradient descent or weights.

### Â§1.6 Runners and artifacts (named before they exist)

| item | path |
|---|---|
| NL runner | `experiments/nl1_nlg.py` (with `--smoke` -> `results/nl1_nlg_smoke.json`) |
| results | `results/nl1_nlg.json` |
| ledger | `results/results.json :: goal_gates.NL1` |

### Â§1.7 Amendment log

| date | change | why |
|---|---|---|
| 2026-10-16 | section created. Owner ruling: compositional NL generation, discovery-on-refusal, internet-supercharged discovery per X18 pattern, refusal never a dead end. Bars NL-1..NL-8 frozen; runner absent. | pre-registration, no runner exists yet |

---

## Â§2 â€” CG-2 CODE GENERATION (compositional code shapes from intent)

**Status:** PRE-REGISTERED â€” runner `experiments/cg2_code_gen.py` named, absent at freeze.

**Owner ruling (2026-10-16):** *the model should produce actual code, not just read it; code generation follows the same rule-bound discipline as NL generation â€” validity enforced by clay, refusal on invalid shapes, discovery on unknown patterns.* Code generation may be supercharged by internet per X18 pattern for discovering new APIs/libraries: retrieve-and-cite, never absorb, sha256-pinned, 100% cited.

### Â§2.1 The policy (frozen)

- **Code generation is shape composition**: an intent decomposes into code slots (function name, parameters, statements, return, indentation level), each resolved from clay code lexicon entries, then rendered as surface code. Every render is clay-validated: exact-or-refuse, emitted null on any failure.
- **Syntax rules are clay entries**: X15's violation taxonomy (8 line classes + 2 block classes) stored as clay recipes, used **in reverse** â€” generation must produce shapes that pass every class, never a silent-invalid verdict.
- **Execution semantics are clay entries**: X15's env register (ASSIGN/COPY, literal write, read-then-write, unbound refusal, last-write-wins) stored as clay entries; generated code must execute within these semantics.
- **Code lexicon is teachable**: keywords, operators, builtins, variable names, API calls are W0-style dictionary entries. Adding a code capability = writing clay entries. No training, no weights.
- **Refusal is discovery**: on an unknown code pattern/API, search related clay code shapes, synthesize a candidate, present for user validation, write to clay on acceptance. Never emit broken code.
- **Internet for discovery (X18 pattern)**: unknown APIs/libraries resolved via retrieve-and-cite, never absorb, 3â€“5 independent sources, sha256-pinned, 100% cited answers.
- **Gap-9 handoff**: only a NAME STRING crosses a clay boundary (code clay â†” NL clay â†” reasoning clay).

### Â§2.2 Population (frozen)

Seeds: (1, 2, 3). Frozen code lexicon: keywords, operators, builtins, variable names, API signatures. Frozen templates: function, class, loop, conditional, expression templates keyed by intent type. Frozen intents: "write a function that adds two numbers", "sort a list of integers", "compute factorial recursively", "read a file line by line", "validate an email address". Never-written probes throughout (rule 9).
### Â§2.3 Bars â€” CG PASSES iff, on EVERY seed

| # | bar |
|---|---|
| **CG-2-1** | **Code statement synthesis**: compose a single well-formed statement (assignment, expression, return); surface exact, wrong 0, min z â‰¥ 5.0. |
| **CG-2-2** | **Code block synthesis**: compose a multi-statement block with proper indentation and scope; every statement clay-validated; block digest bit-identical across re-render; wrong 0. |
| **CG-2-3** | **Syntax validity**: generated code passes all 8 X15 violation classes (BAD_MISSING_OPERAND, BAD_DOUBLE_OP, BAD_KEYWORD_FIRST, BAD_UNCLOSED_STRING, BAD_LVALUE, BAD_TRAILING_OP, BAD_INDENT, BAD_ORPHAN_INDENT); wrong 0. |
| **CG-2-4** | **Execution trace**: generated code executes through X15's `execute_trace` with correct register state; unbound name refuses; last-write-wins exact; wrong 0. |
| **CG-2-5** | **Semantic equivalence**: refactored code produces identical register state to original; digest bit-identical for equivalent refactors; wrong 0. |
| **CG-2-6** | **Discovery-on-refusal**: unknown code pattern â†’ related-code search â†’ candidate synthesis â†’ user validation â†’ clay write on acceptance; never emits broken code. |
| **CG-2-7** | **Digest bit-identity**: non-writing generation leaves `clay.digest()` bit-identical; an explicit discovery write changes digest only by intended entry. |
| **CG-2-8** | **Cue discipline**: every clay read logged; only `cg-entry:` / `cg-shape:` cued; 0 cue-namespace violations; 0 non-string hops across clay boundaries. |

### Â§2.4 Honest-outcome rules
### Â§3.3 Bars â€” RG PASSES iff, on EVERY seed

| # | bar |
|---|---|
| **RG-2-1** | **Problem decomposition**: break a task into sub-problems; each sub-problem clay-validated; decomposition digest bit-identical across re-runs; wrong 0. |
| **RG-2-2** | **Deliberative derivation**: multi-step derivation chain with intermediate thought shapes; each step clay-validated; chain digest bit-identical; wrong 0. |
| **RG-2-3** | **Backtracking**: dead-end path erased via T4 restore; new path attempted; final digest bit-identical to pre-backtracking state; wrong 0. |
| **RG-2-4** | **Candidate comparison**: multiple derivation paths compared by min_z; best path selected by calibrated confidence; ties refuse; wrong 0. |
| **RG-2-5** | **Final answer derivation**: conclusion clay-validated against all premises; wrong 0; min z â‰¥ 5.0. |
| **RG-2-6** | **Discovery-on-refusal**: unknown reasoning concept â†’ related-concept search â†’ candidate derivation â†’ user validation â†’ clay write on acceptance; never emits unjustified conclusion. |
| **RG-2-7** | **Digest bit-identity**: thinking-only paths leave `clay.digest()` bit-identical; an accepted discovery write changes digest only by intended entry. |
| **RG-2-8** | **Cue discipline**: every clay read logged; only `rg-entry:` / `rg-shape:` / `rg-thought:` cued; 0 cue-namespace violations; 0 non-string hops across clay boundaries. |

### Â§3.4 Honest-outcome rules

Deliberation slower than direct clay read is recorded as measured, not claimed. Discovery-by-internet cost vs coverage is the finding. Discovery requires explicit user acceptance before any clay write; auto-learning from internet is forbidden (X18 no-absorption law). Ledger: `results/results.json :: goal_gates.RG2`.

### Â§3.5 What RG will NOT measure (frozen)

Free-form conversation; unbounded open-ended reasoning beyond taught templates; probabilistic chain-of-thought sampling; changes to `clay.py` for reasoning-specific weights.

### Â§3.6 Runners and artifacts (named before they exist)

| item | path |
|---|---|
| RG runner | `experiments/rg2_system2_think.py` (with `--smoke` -> `results/rg2_system2_think_smoke.json`) |
| results | `results/rg2_system2_think.json` |
| ledger | `results/results.json :: goal_gates.RG2` |

### Â§3.7 Amendment log

| date | change | why |
|---|---|---|
| 2026-10-16 | section created. Owner ruling: System-2 thinking as deliberative composition, backtracking via T4, candidate comparison by min_z, refusal never emits unjustified conclusion, internet-supercharged discovery per X18 pattern. Bars RG-2-1..RG-2-8 frozen; runner absent. | pre-registration, no runner exists yet |

---

## §3 — RG-2 SYSTEM-2 THINKING (deliberate multi-step reasoning with session clay working memory)

```
User prompt
   â”‚
   â”œâ”€â–º NL-1: language generation (sentences, paragraphs, poems, books)
   â”œâ”€â–º CG-2: code generation (functions, blocks, expressions)
   â””â”€â–º RG-2: System-2 thinking (deliberate multi-step reasoning)
   â”‚
   â”œâ”€â–º unknown word/concept/code/reasoning?
   â”‚       â”œâ”€â–º discovery-on-refusal:
   â”‚       â”‚   related-concept search â†’ candidate synthesis â†’ user validation â†’ clay write
   â”‚       â””â”€â–º internet citation (X18 pattern):
   â”‚           retrieve-and-cite, 3â€“5 independent sources, sha256-pinned, 100% cited
   â”‚
   â”œâ”€â–º digest bit-identity (unless explicit write)
   â””â”€â–º cue discipline (0 namespace violations, 0 non-string hops)
```

**All three share:** exact-or-refuse, no gradient/weights/next-token sampling, teachable lexicon via clay entries, discovery-on-refusal, internet-supercharged discovery per X18, Gap-9 name-string handoff between clays.

**Sequencing:** NL-1 â†’ CG-2 â†’ RG-2 â†’ BM-0.2 (benchmark harness). Each gate lands independently with its own runner, smoke test, 3-seed run, and ledger entry.

Code generation slower than direct clay read is recorded as measured, not claimed. Discovery-by-internet cost vs coverage is the finding. Discovery requires explicit user acceptance before any clay write; auto-learning from internet is forbidden (X18 no-absorption law). Ledger: `results/results.json :: goal_gates.CG2`.

### Â§2.5 What CG will NOT measure (frozen)

Code generation beyond taught syntax templates; free-form API design without taught library entries; probabilistic code sampling; changes to `src/clay.py` for code-specific weights.

### Â§2.6 Runners and artifacts (named before they exist)

| item | path |
|---|---|
| CG runner | `experiments/cg2_code_gen.py` (with `--smoke` -> `results/cg2_code_gen_smoke.json`) |
| results | `results/cg2_code_gen.json` |
| ledger | `results/results.json :: goal_gates.CG2` |

### Â§2.7 Amendment log

| date | change | why |
|---|---|---|
| 2026-10-16 | section created. Owner ruling: code generation as compositional shapes, X15 violation rules in reverse, refusal never emits broken code, internet-supercharged discovery per X18 pattern. Bars CG-2-1..CG-2-8 frozen; runner absent. | pre-registration, no runner exists yet |

---

## Â§3 â€” RG-2 SYSTEM-2 THINKING (deliberate multi-step reasoning with session clay working memory)

**Status:** PRE-REGISTERED â€” runner `experiments/rg2_system2_think.py` named, absent at freeze.

**Owner ruling (2026-10-16):** *the model should think before it answers; System-2 thinking follows the same rule-bound discipline as generation â€” deliberation enforced by clay, refusal on invalid reasoning paths, discovery on unknown concepts.* System-2 may be supercharged by internet per X18 pattern for discovering new facts: retrieve-and-cite, never absorb, sha256-pinned, 100% cited.

### Â§3.1 The policy (frozen)

- **Thinking is deliberative composition**: a problem decomposes into thought slots (sub-problem, intermediate conclusion, derivation step, confidence check), each written to session clay as a thought shape, then composed into a final conclusion. Every step is clay-validated: exact-or-refuse, emitted null on any failure.
- **Reasoning rules are clay entries**: L0's derivation rules (`isa`, `has_prop`) and X2's structural validation stored as clay entries; thinking must produce shapes that pass every rule, never a silent-invalid conclusion.
- **Backtracking is T4 erase/restore**: a dead-end derivation path is erased exactly (bit-identical restore) and a new path attempted; no partial accumulation masks failure.
- **Candidate comparison is by min_z**: multiple derivation paths compared by calibrated confidence; best z â‰¥ 6.5 wins; ties refuse (no arbitrary choice).
- **Thought lexicon is teachable**: reasoning primitives, inference patterns, domain axioms are W0-style dictionary entries. Adding a reasoning capability = writing clay entries. No training, no weights.
- **Refusal is discovery**: on an unknown reasoning concept, search related clay concepts, synthesize a candidate derivation, present for user validation, write to clay on acceptance. Never emit an unjustified conclusion.
- **Internet for discovery (X18 pattern)**: unknown facts resolved via retrieve-and-cite, never absorb, 3â€“5 independent sources, sha256-pinned, 100% cited answers.
- **Gap-9 handoff**: only a NAME STRING crosses a clay boundary (reasoning clay â†” code clay â†” NL clay).

### Â§3.2 Population (frozen)

Seeds: (1, 2, 3). Frozen reasoning lexicon: inference primitives, axioms, domain rules. Frozen thought templates: decomposition, derivation chain, candidate comparison, backtracking templates keyed by problem type. Frozen problems: "sort a list of numbers", "prove transitivity of isa relation", "solve a word problem with two unknowns", "verify consistency of a rule set", "plan a multi-step task". Never-written probes throughout (rule 9).
