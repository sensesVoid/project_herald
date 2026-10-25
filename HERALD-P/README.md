# HERALD-P — the Python build lane

Workspace for Herald's Python-built releases (Herald Zero → Alpha →
Beta), created 2026-10-25 (Build phase, B2 downtime). The product story —
what Herald is, the release ladder, requirements, architecture, build
guide — lives in `PRODUCT_SPEC.md` right here.

## What the lifecycle says goes here

- By the lifecycle rec: **HERALD-0 → Alpha → Beta are ALL Python-built.**
  SR floors: HERALD-0 ≥ 10K concepts (WordNet+ConceptNet+Wikidata) →
  Alpha ≥ 25K (+ GO + UMLS + DBpedia; science/medicine) →
  Beta ≥ 50K (+ ATOMIC + YAGO + curated; near the flat cap).
- The planned resident, per the settled pipeline (B1 ruling 2):
  candidate extraction → 3-source corroboration (poisoned → refuse) →
  dedup/merge (cross-part collation) → register at 0 bytes →
  byte-neutrality check → refusal-ladder verification.
  `sr1_verify.py` (the landed B2 sweep scope) measured the 1,920-concept
  pattern and SR = 10,000; this lane carries the scale-up machinery and the
  Registration-phase gates that extend the measured pattern with true
  3-source corroboration.
- The Rust shadow harness that runs during late Beta is ALSO staged here
  (the shadow mirrors the frozen Python reference; see ../HERALD-R/README.md).

## What explicitly does NOT live here

- The frozen Python reference: `src/{clay,paths,recall_fresh}.py` +
  `experiments/{m3_shape_bytes,c3_context,x28_wirule,decide_stage}.py`
  stay frozen-in-place under `src/` and `experiments/` (B1 ruling 1).
  Post-freeze edits of those files are never silent — a new disclosed
  Build landing + sweep re-run, never a regrade.
- Nothing simulated: benchmark G8 (AGI_DERIVATION §90, drafted) is
  real-data-only, and every gate's verdict is FAIL-as-measured forever.

## Status

Empty on creation 2026-10-25. First resident: the Registration-phase
pipeline extension (nothing scheduled while B2/B3 are in flight).
