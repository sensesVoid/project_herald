# CAPABILITY AUDIT — NL-1 Natural Language Generation

Maps every conducted test code / letter to what it tests and how it is used in the NL generation pipeline. Codes are stable references; they appear in runner output, ledger keys, sqac entries, and artifact filenames.

## 1. NL capability test codes (frozen — `NL_CG_RG_PROPOSAL.md` §3.3, bars NL-1..NL-8, restructured pre-runner 2026-10-16 per §3.7)

| Code | What it tests | How it is used |
|---|---|---|
| **NL-1** | Sentence synthesis: compose well-formed sentence from meaning slots; surface exact, wrong 0, min z ≥ 5.0 | Base unit of all longer generation; every paragraph/poem/book is built from NL-1-validated sentences |
| **NL-2** | Paragraph synthesis: topic sentence + 2–4 supporting sentences, each clay-validated; paragraph digest bit-identical across re-render; wrong 0 | Unit of explanatory prose; used for facts explanation and short summaries |
| **NL-3** | Poem synthesis: quatrain under frozen meter (iambic tetrameter) + rhyme (ABAB) rules stored as clay entries; violation refuses whole poem | Creative generation under hard constraints; proves rule-bound creativity rather than token sampling |
| **NL-4** | Book/chapter synthesis: chapter → scene → paragraph → sentence hierarchy; character/plot state in the session clay (C3 lifecycle, erased to H0 at book end); cross-chapter name-string references (Gap-9) | Long-form generation; validates that state persists across structure without digest corruption |
| **NL-5** | Discovery-on-refusal: unknown word → related-concept search → candidate synthesis → user validation → clay write on acceptance | Refusal-as-learning; converts a refusal into taught knowledge instead of a dead end |
| **NL-6** | Internet citation: unknown concepts via X18 retrieve-and-cite; 3–5 independent sources, sha256-pinned, never absorbed; 100% cited | Discovery supercharger; expands the lexicon/fact base from valid external sources with full provenance |
| **NL-7** | Digest bit-identity: non-writing generation leaves `clay.digest()` unchanged; accepted discovery write changes digest only by intended entry | Safety invariant; proves generation does not corrupt the substrate unless an explicit, intended write occurs |
| **NL-8** | Cue discipline: every clay read logged; the NL clay cues only `nl-entry:` / `nl-shape:`, each source clay only its own frozen prefixes (`p0-entry:`, `x14-sent:`, `key:`, `l0-entry:`, `x18-entry:`); 0 namespace violations; 0 non-string cross-clay hops | Security invariant; proves only name strings cross clay boundaries (Gap-9), no side-channel leakage |

## 2. Conducted diagnostic test codes (pre-bench, CALIBRATION)

These ran before the NL gate; they informed the NL design but are **not** NL bars and carry no ledger entry.

| Code | What it tests | How it is used |
|---|---|---|
| **PC-LC** | Language coherence response: parse-and-answer well-formed input; refuse ill-formed input with declared cause (X14 comprehension + P0 dictionary clay) | Baseline for NL-1 sentence parsing and input validation |
| **PC-SG** | Sentence generation: compose novel fills through P0, validate by produce + string round-trip; dispatch refusal with zero cues | Direct precursor to NL-1 surface rendering |
| **PC-FE** | Facts explanation: W0 dictionary lookups exact at z 6.5; L0 rule conclusions exact; never-written refusal with margin | Direct precursor to NL-2 paragraph synthesis and NL-6 citation |
| **PC-MA** | Math solution (mode A): kernel computes, clay orchestrates; kernel truths exact (47, 10000000, 2/3, 1009/7); unbound variable refused | Baseline for factual accuracy that NL-2/NL-4 explanations must preserve |
| **PC-CO** | Coding skills (X15's bar-linkage frozen in proposal §4.1, CG-2-1..CG-2-8): copy-chain register exact via execute_trace; `unbound_name` refused; executed balance counter exact; bug class + line located; kind case law both directions; unknown token/kind refuses with 0 cues | Baseline for code read that the generation path must compose from (CG-2-1..CG-2-3); the block shape and block digest tests mirror NL-2's compose-twice test over code; the violation taxonomy is the LAN law's L-value and string law (cf NL-3's meter/rhyme LAN laws) |

**Pre-bench result:** 75/75 rows met, wrong 0, 3 seeds, 20.2 s (`results/prebench.json`, CALIBRATION label, no ledger entry). Codes `PC-LC`, `PC-SG`, `PC-FE`, `PC-MA`, `PC-CO` are referenced in sqac under the pre-bench key.

## 3. Cross-referenced gate codes (conducted, landed)

| Code | Gate | Relevance to NL |
|---|---|---|
| **X14** | Comprehension front-end (text → shapes → QA) | Inverse path used by NL for input parsing and QA rendering |
| **X15** | Coding clay (program comprehension) | Tokenizer, kind binding, balance, env trace, debug rungs reused by NL surface renderer |
| **P0** | Sentence production (slot composer) | Source of the 4-slot sentence skeleton NL-1 expands |
| **W0** | Dictionary (headword → recipe, sharded) | Lexicon and fact base NL draws from; teachable by writing entries |
| **L0** | Reasoning rules (conclusion groups, vacuity refused) | Rule chains NL-2/NL-4 use for paragraph explanation and book plotting |
| **X18** | Internet retrieve-and-cite (3–5 sources, never absorb) | Basis for NL-6 discovery supercharger |
| **X19** | Two-tier policy (hot AT_WRITE over cold AT_SCAN) | Basis for caching rendered sentences vs. on-demand composition |
| **C3** | Context lifecycle (session clay, leak 0) | Basis for NL-4 character/plot state tracking across chapters |

## 4. How a test code flows through generation

```
User prompt
   │
   ├─► PC-LC / X14 parse (string-side dispatch, declared-cause refuse)
   ├─► NL-1 sentence composition (slots → clay-validated render)
   ├─► NL-2 paragraph assembly (topic + supports, digest-checked)
   ├─► NL-3 poem constraint (meter + rhyme clay rules)
   ├─► NL-4 book hierarchy (chapter → scene → paragraph → sentence)
   │
   ├─► unknown word?
   │       ├─► NL-5 discovery (related-concept search → candidate → user validation → clay write)
   │       └─► NL-6 internet citation (X18 pattern: 3–5 sources, sha256-pinned, cited)
   │
   ├─► NL-7 digest bit-identity check (unless explicit write)
   └─► NL-8 cue discipline audit (namespace violations = 0)
```

Every emitted answer carries its test code(s), min z, reads, ms, and source citations (for NL-6 items) in the per-item row of `results/nl1_nlg.json`.
