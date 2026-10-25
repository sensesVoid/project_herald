# Herald-R — Product Specification (Rust Build Lane)

**Status:** published 2026-10-25, Build phase. This document describes the
Rust implementation line of the Herald product for its future readers. It
is a product summary: all authoritative acceptance criteria live in the
frozen research record, and the port's own authority anchor is the
**Python Reference Freeze** manifest (`results/python_reference_freeze.json`,
published at the Reference Freeze milestone). This spec never creates or
amends a threshold.

---

## 1. What Herald-R is

Herald-R is the **production implementation of the same AGI model** — not
a second product. Herald (see `../HERALD-P/PRODUCT_SPEC.md` §1–§3) is an
AI model and AGI aspirant on a fixed-size 65,536-coordinate VSA memory,
running the think → decide → act → debug/solve → repeat → complete loop
with a fast typed decision system (System 1) and a deliberative reasoning
system (System 2). Herald is **neuro-symbolic**: the weightless neural
network WiRULE (the learning core — fixed-size counter state, regenerated
rules) identifies the right shape, and the HDC/VSA Clay (65,536
coordinates) *becomes* it, at zero appended bytes. Herald-R compiles that
**same model, same loop, both systems, same guarantees** into Rust: the
future **Herald 1.0** release ship form, built so behavior is identical to
the Python reference it mirrors — a production stack, still the same
intelligence.

Its timing is already settled in the lifecycle record, and it is unusual
on purpose:

- **Beta stays Python.** The whole release ladder up to Beta is built and
  measured in Python (see `../HERALD-P/PRODUCT_SPEC.md`).
- **The Rust build starts as a shadow during late Beta.** The shadow compiles
  and runs beside the Python product, mirrors it exactly, and ships
  nothing. It becomes the shipping implementation only after two things
  are proven: byte-level **parity** with the Python reference and the
  release capability thresholds passing at the 1.0 floor
  (Registered Concepts ≥ 50,000, hierarchical layout; the concept-hierarchy
  scaling beyond 65,536 coordinates is a 1.0 capability).
- **One early-start exception exists:** if the benchmark demonstration
  proves Python cannot meet the product's latency target at 10K+ registered
  concepts, the Rust build pulls forward. The decision data for that comes
  from the benchmark demo itself (§90), so the lane stays empty by
  design until that question is measured.

## 2. Requirements (product-level; the frozen research record is the authority)

| ID | Requirement | Backed by |
|---|---|---|
| R-R1 | The port target is exactly the 7-file Python Reference Freeze manifest (by sha256 content pin): `src/{clay,paths,recall_fresh}.py` + `experiments/{m3_shape_bytes,c3_context,x28_wirule,decide_stage}.py`. The port mirrors **the manifest**, never a moving tree. | Build-phase ruling 1 (freeze-in-place); the Reference Freeze tool |
| R-R2 | Verdict parity: same pinned inputs → same outcomes. Parity is judged at the **decision level** — identical accept/refuse/register decisions, identical checksums, identical registry rows — never by float tolerances. Decision-level divergence is published as a fail with its cause; no tolerance fudging. The loop's two systems must behave identically too: same System-1 typed decisions and calibrations, same System-2 composed plans and hypothesis verdicts, same refusal causes. | Standing no-tolerance rule; the dual-system capability record (§88) |
| R-R3 | No new claims: the shadow mirrors; it must not invent tests, thresholds or product claims. New capability enters only as pre-registered tests in the research record (the 1.0 additions: hierarchical 50K, beyond-64K scaling, latency). | Criteria-first rule; the 2026-10-15 repair precedent (a runner the freeze never stated is not a source of thresholds) |
| R-R4 | Format compatibility: the registry record and the 131,072-byte Clay checkpoint layout are byte-compatible across the port for the shared checksum-pinned corpora; a format change is a disclosed landing on BOTH implementations. | Capacity-gate registry pin (§107.3); checkpoint layout in the landed records |
| R-R5 | Latency, non-binding until the benchmark demo measures it: the Python demo latency is the pull-forward trigger; the shadow's benchmark protocol is the demo's own pinned setup. Until then no latency claim exists. | §90 (drafted) |
| R-R6 | Toolchain discipline (engineering choice declared here, amendable): cargo workspace; `unsafe` = none by default (any use needs a named module + written reason); no FFI into the Python runtime (parity is artifact-mediated); numerics mirror first (same widths, same order), optimize only after decision parity is proven. | This spec's own declared choice |
| R-R7 | Determinism: same seeds → same outputs; no wall-clock, no network, no entropy in the decision path. Checksums and refusal ladders are the test. | The zero-growth test family already enforces this in Python |

## 3. Architecture

```
+--------------------------------------------------------+   +--------------------------------------------+
| Python reference (Reference Freeze manifest, sha pins) |   | Rust shadow (this lane)                    |
|                                                        |   |                                            |
|   src/clay.py          substrate ops                   |   |   herald-core crate: 1:1 modules,          |
|   src/paths.py         path constants                  |   |   in manifest order:                       |
|   src/recall_fresh.py  recall persistence              |   |     src/clay.rs                            |
|   experiments/m3_shape_bytes.py                        |   |     src/paths.rs                           |
|   experiments/c3_context.py                            |   |     src/recall_fresh.rs                    |
|   experiments/x28_wirule.py                            |   |     m3_shape / c3_context /                |
|   experiments/decide_stage.py                          |   |     x28_wirule / decide_stage              |
+--------------------------------------------------------+   +--------------------------------------------+
        each pinned row of the manifest <-> the mirrored module

+------------------------------------------------------------------------+
| PARITY HARNESS (this lane's core instrument)                           |
|                                                                        |
|   in : pinned corpora + pinned registry + pinned cases                 |
|        (the checksum manifests shared with Python)                     |
|   out: per-module parity report - identical decisions and              |
|        checksums; match-score deltas reported, never used              |
|        as tolerance                                                    |
+------------------------------------------------------------------------+
                            |
                            v
     shadow outcomes == Python outcomes (one report per module)
                            |
                            v
     Herald 1.0 landing gate: parity proven + capability thresholds
     pass (Registered Concepts >= 50,000, hierarchical) + the benchmark
     demo's latency context published. No early start unless the demo
     proves the need.
```

## 4. Build guide

### Preconditions (do not start the port before all three hold)

1. **Reference Freeze landed** — `results/python_reference_freeze.json`
   exists (that manifest IS the port target; the freeze runs after the
   clean-tree acceptance sweep, which is currently in flight).
2. **The benchmark demo is measured, or its timing is resolved** — either
   the demo lands and Python latency at 10K+ Registered Concepts is known,
   or the owner rules on the pull-forward question. The demo is never
   simulated.
3. **Beta's Python thresholds pass** — the shadow builds beside a healthy
   Beta, so the parity target is real.

### Port recipe (once the preconditions hold)

1. `cargo init` in this directory — one crate (`herald-core`) plus the
   parity harness, **zero dependencies on the first run** (standard
   library only), so the mirror cannot hide behind library behavior.
2. Port in manifest order: one module per landing; each landing publishes
   its parity report vs the Python module on the pinned fixtures, updates
   the project knowledge index, commits, pushes.
3. Parity fixtures come from the shared checksum-pinned corpora (the
   checksum manifests already on the Python side); nothing is re-derived
   locally.
4. The beyond-64K hierarchical scaling (a 1.0 capability) is a separate
   pre-registered test in the research record — not a silent port feature.
5. Nothing in this lane writes into the results record until its own test
   lands; the shadow's parity reports live under this lane's own directory,
   never as release-verdict records.

### Working conventions (same as `../HERALD-P/PRODUCT_SPEC.md` §5)

Project virtualenv conventions for the Python side; commit-message
discipline; knowledge-index updates (`--db .sqac/project.sqac` always);
the criteria-first rule; append-only memory notes; and the acceptance
sweep's integrity guard (a fast self-check that writes a frozen release
artifact is a defect — it is restored and recorded).

## 5. Decisions pending (product owner)

1. The benchmark demo's latency outcome → the pull-forward decision (the
   single timing trigger on record).
2. Packaging/deployment shape for 1.0 (single binary? checkpoint + registry
   bundle?) — owner call when the late-Beta shadow starts.
3. Whether the shadow may adopt the beyond-64K hierarchical work before
   1.0 as a research-lane item, or strictly after parity — owner call;
   default per R-R3 is strictly after parity.

## 6. Glossary (research-phase term → product term used here)

| Research record term | This spec's term |
|---|---|
| Rust 1.0 / port | Herald-R / the production implementation |
| shadow (late Beta) | the Rust shadow build |
| python-ref-freeze manifest | Python Reference Freeze |
| gate runner | test script |
| parity verdict | decision-level parity report |
| goal_gates (results.json) | results record |
| GAP-10 | criteria-first rule |
| z-score thresholds | match-strength thresholds |
| amendment log | dated change-log |
| S01/S02 (System 1 / System 2) | the fast decision system / the deliberative reasoning system |
| WiRULE / X28 / X31 | the WNN (weightless neural network) learning core and its gate series |
| think→decide→act→debug→repeat→complete | the cognition loop (preserved identically in the port) |

## 7. Provenance

Derived from: the lifecycle record ("Keep Beta Python; Rust lands as 1.0.
Shadow in late Beta. Pull-forward only if the benchmark demo proves Python
cannot hit latency at 10K+."), build-phase rulings 1–3 (freeze-in-place +
manifest + repair law), research §90 (drafted benchmark demo), §107 (the
measured 10K capacity pattern + registry pin), and the sweep instrument's
integrity rules. This file is inert to the tests: no script reads it, no
ledger key points at it, and editing it never moves a threshold.
