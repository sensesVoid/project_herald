# HERALD-R — the Rust build lane

Reserved for the Rust implementation of Herald (the future Herald 1.0),
created 2026-10-25 (Build phase, B2 downtime) — the production form of the
same AGI model the Python lane builds. The product story lives in
`PRODUCT_SPEC.md` right here.

## What the lifecycle says about Rust's timing

- Keep Beta Python; **Rust lands as 1.0.** The Rust port first appears as a
  **SHADOW in late Beta** — built alongside, mirroring the frozen Python
  reference, never the shipping artifact until the bars pass; it lands
  post-Beta as HERALD-1.0 (SR ≥ 50K hierarchical, G6 scaling beyond 64K).
- Pull-forward exception (the ONLY one): if the G8 benchmark demo shows
  Python cannot hit latency at 10K+ SR, the Rust port pulls forward.
  G8 (§90) is DRAFTED and FROZEN pending owner inputs — until it measures,
  this lane stays untouched.
- Port target = the python-ref-freeze manifest: the 7-file frozen reference
  (`src/{clay,paths,recall_fresh}.py` + `experiments/{m3_shape_bytes,
  c3_context,x28_wirule,decide_stage}.py`) by content-sha; the manifest is
  published by `experiments/pyref_freeze.py` at B3.

## Status

Empty on creation 2026-10-25. No Rust toolchain wired. First resident only
after B3 publishes the reference freeze (or earlier, G8-pull-forward-only).
