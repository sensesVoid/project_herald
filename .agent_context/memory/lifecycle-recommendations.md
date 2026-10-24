# Lifecycle recommendations (G6 landed 2026-10-24)

## Phases
- Development (current, G1-G8): mechanism proof via gates.
- Build: finalize pipeline + code cleanup, promote SR (Shapes Registered) metric, freeze Python reference.
- Registration (not "training"): feed diversified concept corpora; validate via 3-source corroboration; register at 0 bytes.
- Ladderization: each release more intelligent, same fixed substrate; capability bars pass at each SR floor.
- Rust (1.0): production port; shadow in late Beta, land post-Beta.

## Ladder (SR floors)
- HERALD-0: >=10K (WordNet + ConceptNet + Wikidata; general)
- HERALD-Alpha: >=25K (+ GO + UMLS + DBpedia; science/medicine)
- HERALD-Beta: >=50K (+ ATOMIC + YAGO + curated; near flat cap)
- HERALD-1.0 (Rust): >=50K hierarchical (Rust port + G6 scaling beyond 64K)

## Rust timing
Keep Beta Python; Rust lands as 1.0. Shadow in late Beta. Pull-forward only if G8 benchmark demo shows Python can't hit latency at 10K+.

## Datasets
- Tier 0: WordNet, ConceptNet 5.7, Wikidata
- Tier 1: Gene Ontology, UMLS, DBpedia
- Tier 2: ATOMIC, YAGO, curated domains
- Kaggle: hosting/processing/distribution only; validation runs in fixed substrate.

## Registration pipeline
Candidate extraction -> 3-source corroboration (poisoned -> refuse) -> dedup/merge (cross-part collation) -> register at 0 bytes -> byte-neutrality check -> refusal-ladder verification.

## New gates (from gap analysis + archive)
- OWG-1 open-word generation (G1 inverse; E1)
- MATH-1 mathematical reasoning (X2 Mode A + CACE; E7) -- Mode A only, Mode B refuted
- COT-1 chain-of-thought (X1 + X2 + G7; E9)
- CODE-1 code generation (new; E8) -- HumanEval then SWE-bench-lite
- E4G-1 base-knowledge bootstrap (G3 WordNet; E4)
- F2G-1 novel concept invention (F2) -- unlocks ARC-AGI
- F1b dimension-scale (F1) -- only if 64K dims insufficient
- F3G-1..F6G-1, S1G-1..S5G-1 (research-grade; later)

## Priority order
MATH-1 -> OWG-1 -> COT-1 -> F2G-1 -> E4G-1 -> CODE-1 -> (F1b, F3-F6, S1-S5)

## Archive findings (adaptable)
- X2/CACE: Mode A passes (210/210 exact); Mode B refuted (clay orchestrates, kernel computes). Reuse for MATH-1.
- CACE design (PLAN.md sec 6): modes A/B/C, v0 scope, gates A0-A5. Pre-registration template.
- PROPOSED_THINKER: intelligence claim rests on synthetic single-domain populations. MATH-1 must test diversified.
- X1: three-clay handoff (name-string crossing). Reuse for COT-1.
- WordNet registry (e0_registry.json): E4 base knowledge.
- G8: 1M concepts proven (131KB, 0 wrong). Substrate scale not a risk.

## Guardrails
- 10K accumulation is 5x tested 1,920 (FIXED-SIZE) -- needs verification gate.
- Build cleanup must not drop bars.
- SR = concepts in fixed workspace, not parameters.
- Rename "training" -> "registration".
- G6 landed 2026-10-24: CF-1..CF-6 PASS, 3 seeds, 646.0 s, overlap 1.0, wrong 0.
