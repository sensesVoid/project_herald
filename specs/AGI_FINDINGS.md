# AGI_FINDINGS — every load-bearing finding, consolidated

**Purpose (owner addendum, 2026-10-19):** one file holding everything the
project has actually established, so the archived specs never need
revisiting for a fact. If a number, law or ruling is not here and not in
sqac (`.sqac/project.sqac`, 228 entries), treat it as unestablished.

**Position (owner, 2026-10-19):** *an AGI that doesn't consume bytes to
learn — it uses shapes to represent knowledge and follows the loop end
to end.* think → decide → act → debug/solve → repeat → complete. The unit
of progress is a validated decision, never an emitted token.

Archive map: the 15 pre-AGI specs live in `specs/archive/` (clay.md =
substrate spec; derivation.md = layer-2 pre-registrations §8–§65;
goal.md = original twelve criteria + amendments; PLAN/CHECKLIST =
old trackers; handoff.md = old handoff; the rest named as tagged).
This file + `AGI_CHECKLIST.md` + `AGI_HANDOFF.md` + `AGI_BENCHMARK.md`
are the live surface.

---

## 1. The laws (never violate; each cost real time once)

1. **Honest numbers only.** Every claim carries a measured count from its
   own artifact. Sampled checks are labelled samples and never close a
   gate alone. Never tick a box on a sampled result.
2. **Wrong 0 is the pass bar everywhere.** One wrong at any load fails the
   gate. Exact-or-refuse: a refusal (declared cause, emitted null) is an
   output; a wrong is a failed gate. A wrong is worse than a refusal.
3. **GAP-10 pre-registration:** every new domain or refusal class gets its
   OWN section in `AGI_DERIVATION.md` (the AGI-era GAP-10 home — the
   pre-AGI pre-registrations §8–§65 live in `specs/archive/derivation.md`),
   bars + predictions frozen BEFORE any
   runner exists. Runner named, absent at freeze. Outcome rows written
   AFTER the verdict, appended, never edited in place.
4. **Landing order:** results/results.json (ledger) → spec tick → sqac
   teach (`--db .sqac/project.sqac`, ALWAYS) → commit (NO Codebuff footer,
   NO co-author trailer — standing order, verified footer-free).
5. **Dual record:** FAIL-as-measured is never re-graded after data. A bar
   moves only by owner ruling, logged in the amendment log; the
   as-pre-registered outcome is preserved (G4/K1/SYN/G-R2 precedent).
6. **Mechanism is IMPORTED, never copied** — runtime identity asserts.
   Frozen constants asserted at runner start or we refuse to run.
7. **Name-keyed determinism:** every stream/rule/seed derives from a
   sha-keyed namespace; 3 seeds minimum on any boundary result.
8. **Atoms/codebooks/operators regenerate from seeds, never stored.**
   Codebooks RAM-only. Counters non-saturating int16 — an overflowing
   write is REFUSED, leaving the clay untouched.
9. **Capacity is a concurrent working set, not a lifetime total.** Cycle:
   generate → write → use → erase-by-name → regenerate. Erase is exact
   subtraction, never FIFO.
10. **A shape never written is never evoked.** A gate with zero instances
    is not evidence (rule-9 non-vacuity probes on every gate).
11. **A wrong is a failed gate, not a shrug; refusal is escalation, never
    a dead end** — every refusal must route to a resolving stage.
12. **Adoption is a ruling, not a measurement** (58.7). Deploying a
    mechanism beyond its certified scope requires a new pre-registration.
13. **Learning cost is a SHAPE count, never a byte count; the system is
    FIXED-SIZE** (owner ruling, 2026-10-19, correcting AGI_BENCHMARK
    honesty rule 4's "byte count, always"): the unit of account is
    shapes written per learned item at rest (substrate: 0 shapes —
    X17-2; registry: names/handles per rule). **The whole system must
    never increase in disk footprint while learning** — clay + registry
    + vocabulary + signatures under a frozen budget; when the budget
    binds, learning evicts via A5-exact erase (never grows). Byte
    figures are disclosed BESIDE a shape figure, never the cost itself.
    Per-component evidence measured (D4-2 addressing 8.125 B/entry flat;
    X17-2 0 clay bytes at rest; X19 bounded 63/64 window); the
    composition — continuous learning at never-increasing total disk —
    was UNGATED until board card **L3 / FIXED-SIZE-1** (2026-10-19),
    which then **MEASURED it 2026-10-20: accounting HELD (footprint
    constant, 0 append bytes over 2,880 admissions, wrong 0) but the
    gate's overall verdict is FAIL-as-measured on FS-5's refusal
    threshold — see §4 and derivation §70. **RESOLVED 2026-10-20 by
    owner ruling R1: §71 recalibration landed ✓ PASS at the headline
    bar 6.5 (9/9 bars, 11/11 predictions) — both records stand (FAIL
    at 5.0, PASS at 6.5), ledger `goal_gates.FIXED1R`.**
    Precedent chain: goal.md §1 (fixed-size founding goal), D4
    adoption 2026-10-11 (id-table growth = the LLM bottleneck we refuse),
    D4-2 ruling 2026-10-14 (growth was the unfalsified part), X17-5
    (anti-slogan: 0-byte true of the clay, published with registry
    beside it), this ruling (unit corrected from bytes to shapes).
    **Mechanism addendum (owner, same day):** *WiRULE learns to
    IDENTIFY the right shape — fixed-size counter state per rule; the
    clay REMEMBERS HOW TO BECOME the shape — seeded regeneration, never
    stored expanded; learning appends 0 bytes at EVERY layer; only the
    whole architecture has a byte size.* Consequence for every future
    gate: **0-byte learning is structural, not budgeted** — no append
    path may exist for a learned item (the X17-5 12 B/item registry
    figure is a design target to ELIMINATE, not a cost to accommodate);
    eviction is capacity churn, never the payment for growth. This is
    clay.md's founding sentence ("the clay does not remember the shape;
    it remembers how to become it") extended to the WiRULE: recognition
    state is fixed-size, shape identity comes from the generator.

## 2. Substrate facts (clay) — measured, never re-measure

- **Clay = raw torch int16 tensor, 131,072 B (D = 65,536), fixed forever.**
  Not a MAPTensor. Decode score = `dot(probe, codebook)/D`, NEVER cosine.
  Score against a contiguous (D, n_entries) codebook, never cb.T (6.3×).
- **z-scores, not absolute thresholds** (z adapts to load). Headline
  **z = 6.5**; verdict bar 5.0; ternary readout own-z 4.5; hop-z 4.5
  (per-representation, G-R8). 24-seed noise ceiling 6.402 — 5.5 leaks
  (4 FA/120), 6.5 does not (0 FA, cap 75 unanimous, margin +1.37).
- **Cap: 75 concurrent shapes (600 pairs) at headline z**, unanimous
  3 seeds. ~800-pair wall corroborated 3 ways (T3/T7/R1). Sequential
  reuse removes the lifetime limit (K0: 15,000 cycles drift 0; T4: exact
  undo 150/150 at 5.5; G4: 10,000 resets).
- **Wrong 0 holds at EVERY landed gate and grid point** (substrate ~60
  gates deep). Refusals only, never wrongs, past any wall.
- **10⁶ entries: p50 55–57 ms, flat ≤1.03×** (G8); warm sharded path
  36–46 ms (G7); workspace snapshot reuse 0.89–1.23× flat, 133 KB
  (G-R7); cold path FAIL as measured (G-R6, ~6 ms/shape rebuild).
- **D-scaling FAILs as measured** (D0: seed-2 miss; B0 block-code worse
  than dense, dropped). Sparsity does not help (G2, criterion 5 FAIL as
  measured — kept unsoftened). D expansion deferred by owner ruling.
- **Sharding lossless:** 16 shards, 800/800 exact, 1 file per recall,
  2,097,152 B/seed. Superposing clays adds nothing (bit-identical to one
  directly-written clay).
- **Sign-in-address** closes negative-literal silent wrongs (X4); signed
  store reclaims spine recall reads (X10).

## 3. Knowledge + learning facts

- **WordNet 3.0 registry:** 117,659 word IDs, 0 collisions, fresh-process
  byte-identical; **D4 signature addressing**: address =
  `atom("sig:"+hex(SHA256(pos:offset)))` — packed 2,662,959 B (was
  11.4 MB), 0 stored address strings, marginal cost **8.125 B/entry
  flat** n=100→100k; provenance 1 bit/entry; **erase == recall**
  (decode-by-sig then invert), measured safe at cap (150/150 digest
  restore, 225/225 duplicate-refuse, collision guard refuses).
- **Dictionary pipeline:** G-R0 edges (801,193) → G-R1 K*=1,024 words
  @ z* 5.0 (wrong 0 only at K*=1024) → G-R4 composition 95.75% exact
  wrong 0 (controls collapse) → **G-R5 DCT graduation 98.1%** → W0
  end-to-end 800/800, 42–43 ms/entry.
- **G-R3 REFUTED:** clause-shared ctx-roles (R-CTX) → 363 wrongs. Rules
  stay with their facts (census-closed cross-clay derivation).
- **Harvest/SEAL in-clay (X5/X9):** concepts graduate on repeated
  evidence, seal structurally refuses, retilt erase bit-identical;
  harvest under the capacity wall holds at the frozen 304-pair point.
- **Revocation (X6) on real errors (X16):** REVOKE refuses the correct
  sense 300/300 at **zero clay reads/bytes** — destroying the concept
  stops the wrong answer; SCOPE-vs-REVOKE decision rule fired TIE
  (recorded as TIE, never as "revocation won").
- **Unlearning is exact everywhere it is measured** (T5/G5/R3/X6/X16/
  D4-1): erase → digest bit-identical, dependent refusals exact, no
  wrongs. **No production LLM can do this — a 2026-verified market gap**
  ("The Right to Be Forgotten Is Dead: Data Lives Forever in AI").

## 4. The X20–X32 learning-mechanism series (2026-10-17→19) — the AGI core

Owner pivot (goal.md amendments 2026-10-17): the goal target mechanism is
the **decision-solution loop**; Tsetlin-family feedback learning fits the
laws; DWN/gradients rejected (one fenced exception: X25 only, expired on
landing).

- **X20–X27 all FAIL as measured** (wrong 0 held everywhere; generalization
  never did): Tsetlin counters 0.501 ceiling (single clause + absolute
  threshold — structural, not tunable: threshold sweep produced 125–249
  wrongs), clause ensemble/vote/gated-feedback variants all failed the
  ≥0.90 bar; four-arm head-to-head (DWN/Winnow/WiSARD/TM): none usable;
  VOTE-W best of series at 0.6927 with 461 refusals.
- **X28 PASS — WiRULE** (our own weightless network): per-class literal
  counters (32 slots × 2 planes, C_CAP 511 refuse-never-saturate),
  regenerated-rule readout, confidence gates (barrier t≥500, E_LIT 64,
  SEP 64). acc@1000 **1.0000, wrong 0, state 132 B constant, 0 clay bytes
  at rest, digest H0, round-trip bit-identical.** Learned the exact
  hidden rule on all seeds. Mutation (label flip) flips output — it
  reads its labels.
- **ZB1 ZERO-BYTE-1 PASS (2026-10-19, the first AGI-era gate):** the
  landed WiRULE-clay wiring (X28's WiRULE + roundtrip + classify,
  imported) learned **3,000 items (3 seeds × k=1000) at 0 appended
  bytes** — sandbox byte-identical (1→1 files, sha-equal) after every
  learn→materialize→decode→erase cycle; spec 132 B / fields 72
  constant; digest H0 at rest every cycle (the state was IN the clay at
  readout, GONE at rest); acc@1000 **1.0000, wrong 0** (anti-vacuity);
  k<500 emissions 0; **mutation counterfactual: the deliberate
  store-path arm grew exactly 132 × 9 = 1,188 B — the byte counter
  detects growth when a store path exists.** Erase-skip mutation flips
  (digest stays moved). Disclosure: barrier-bypass at k=10 still emits
  0 — the confidence gate refuses independently (double protection).
  7/7 predictions HIT. `experiments/zb1_zero_byte.py`,
  `results/zb1_zero_byte.json`, ledger `goal_gates.ZB1`, §66 outcome
  row. NOT covered: registry/dictionary admission paths (L3's 12 B/item
  target), eviction/churn (L3), decision emission (§67 NTWD).
- **NTWD1 PASS (2026-10-19) — the atomic act is MEASURED:** a position
  is DECIDED, never sampled — candidates scored by measured margin (min
  z over the decoded row), winner emits iff ≥ 5.0, else the position
  refuses with a declared cause and escalates. 270 positions, 3 seeds:
  F1 taught facts **150/150 exact** (every emission validated by a fresh
  second decode), F2 never-written 60/60 refused, F3 winner-not-in-
  candidates 60/60 refused WHOLE (P0 structural-refusal law, 0 partial
  emissions), escalation **120/120 processed (rate 1.000, 0 first-stage
  misses)**, **wrong 0**, **0 append bytes per decision** (450 transient
  probes all erased, digest + sandbox intact), certificate: emission
  consumes only decode outputs. Mutations flip: threshold bypass → 20
  forced wrongs; erase-skip → digest moved. Latency published 24.43
  ms/position (not barred). WiRULE-v2 not engaged at the atomic level
  (disclosed — family classification is L1 decide-stage).
  `experiments/ntwd.py`, `results/ntwd.json`, ledger
  `goal_gates.NTWD1`, §67 outcome row. Next board item: **L1 LOOP-1**.
- **LOOP1 PASS (2026-10-19) — the loop holds end-to-end:** ONE runtime
  runs **think→decide→act→debug→repeat→complete** on a frozen two-route
  DAG suite. 54/54 goals exact at **wrong 0** (every emission authorized
  by fail-closed `Decider.act` AND validated by a fresh re-decode);
  **9/9 backtracks** (frozen dead edges, 3/seed) restored the session
  digest **bit-identical** to their checkpoint, then answered exact via
  the alternate route — **0 dead ends**; session digest H0 at every
  goal end, leak probes refuse (0 accepts); **posture enforced
  end-to-end: 30/30 out-of-scope act queries refused** (family=None
  fail-closed + or3b85 breach refused although its certificate passes —
  X32's limitation enforced through the loop); 0 cue-namespace
  violations; **0 append bytes per goal** (sandbox byte-identical).
  Mutations flip: posture bypass would force 10 unauthorized emissions
  (the posture was the only guard); erase-skip moved the digest.
  Latency published 72.2 ms/goal. Disclosures: act-certificate raw =
  same trained state per seed (ceremonial at this scope, §68.7);
  escalation endpoint = frozen resolver (no live human in-gate).  `experiments/loop1.py`, `results/loop1.json`, ledger `goal_gates.LOOP1`,
  §68 outcome row. Next board item: **L2 LOOP-2**
  (learning closure — the decisive experiment).
- **LOOP2 PASS (2026-10-20) — THE DECISIVE EXPERIMENT: the learning
  closure holds at WRONG 0** (derivation §69, frozen pre-runner; one
  owner-ruled pre-run amendment, zero data at ruling time;
  `experiments/loop2.py`, `results/loop2.json`, exit 0, 55.7 s; ledger
  `goal_gates.LOOP2`, all 8 bars, 3 seeds): the full cycle
  encounter→discover→validate→learn→re-encounter→generalize is a
  MEASURED closed loop. Per seed the loop met 1,000 stream items it
  could not yet answer, refused them (never guessed), routed every
  refusal to the frozen 3-source cited snapshot (majority of DISTINCT
  payloads; **154 mirror families detected and gave no voice**),
  learned ONLY validated labels (unvalidated learns 0), and emitted
  its first exact answer at k = 536/542/543 (inside the barrier band
  [500, 1000]). **Re-encounter 3,000/3,000 exact — including ALL 29
  `sources_disagree` items, every one answered by GENERALIZATION,
  never learned directly (29/29 resolved, 0 dead ends). Held-out
  1,500/1,500 exact from the harvested state** (disjoint from every
  feedback stream) — **wrong 0 across 5,910 act verdicts + 1,650
  discovery queries.** Posture 60/60 refused `out_of_scope` end-to-end;
  sandbox byte-identical, **0 append bytes, world EMPTY at rest** —
  all learned state is 132 B of counters touching the clay only
  transiently (spec 132 / fields 72 constant at every materialization;
  digest H0). Mutations flip: **flipped-learn poisoned 287 validated
  labels → held-out collapsed to 0/500 — refused, 0 wrongs** (the
  poisoned rule declined rather than answering wrong); discovery-skip →
  re-encounter 1,000/1,000 refused (discovery load-bearing);
  posture-bypass would force 60 emissions. **SUBSTRATE FINDING (L3
  input): the landed write path's value range caps the learner's
  update budget** — `x28.roundtrip` encodes field values into x28's
  frozen 1,024-filler codebook, so t < 1,024 at every materialization;
  self-harvest was budgeted at t < 1,000 (1,379 confirmations
  harvested) — the fixed-size claim's update budget is now MEASURED,
  not theorized. **Predictions 8/9 HIT; P3 MISS recorded as measured,
  never re-graded:** learned 536/542/543 vs the pre-data 900–990 band —
  confident emissions RETIRE discovery halfway through the stream (the
  loop stops needing the world once the rule is learned); the
  disagreement sub-clause HIT (7–14/seed ∈ [10, 100]). Latency
  published 0.072 ms/act (no bar).**MEANING: the loop learns from what it does not know without ever asserting what it has not validated, and answers what it was never told — the thesis needed no wrong on the way.**
- **FIXED1 ✗ FAIL AS MEASURED (2026-10-20) — the byte problem
  composed: the ACCOUNTING claim held, the refusal bar did not**
  (derivation §70 frozen pre-runner; `experiments/fixed1.py`,
  `results/fixed1.json`, exit 1, 323.5 s; ledger `goal_gates.FIXED1`
  PASS=false; 3 seeds). **8/9 bars pass.** THE MEASUREMENT: total disk
  footprint **2,794,031 B constant at ALL 42 checkpoints (min == max ==
  budget), 0 append bytes, 0 new files across 1,920 learned + 960
  relearned admissions** — clay 131,072 + D4 registry 2,662,959,
  vocabulary/signatures 0 B (regenerated/derived, needle scans 0 hits
  incl. the eliminated `x17:` store bytes); retained **960/960 exact**,
  relearn **960/960 exact at 0 bytes**, digest == independent retained
  reference **30/30 bit-identical (the integer erase NEVER had
  residue)**, substrate 0 shapes at rest (clear-H0 30/30, final clay
  sha == baseline), spec 132/72 constant, t = 960 < 1,024, wrong 0,
  never-written probes 0/30, all three mutations flipped **exactly as
  predicted** (store-path 1,200 B = 12×100 detected; skip residue 4 +
  digest miss; expanded-store 10 files). **FS-5 FAILED: evicted-refused
  959/960** — one seed-3 probe decoded after its exact erase. Diagnostic
  (`experiments/diag_fixed1_residue.py`, `.artifacts/diag_fixed1_residue.json`,
  labelled, no bar): the accept scored **z = 5.0214**; over all 960
  probes **0 ≥ 5.5, 0 ≥ 6.5**, p99 = 4.5979; retained floor **11.8901**;
  never-written cross-talk at load-64 max 4.8902. **READING: the
  frozen refusal threshold 5.0 (the vocabulary bar, §70.2) — not the
  mechanism — failed, in the documented leak band (5.5 leaks 4/120,
  6.5 doesn't); the landed exact-erase gates refused at 5.5+/headline.**
  Prediction scoring as recorded: P5 MISS (same event); **P8 MISS by a
  disclosed runner numbering defect** (0-indexed comparison vs the
  1-indexed frozen text — confidence arrived at the sixth wave, t = 576,
  all 3 seeds; the text as written holds; the MISS stands, never
  re-scored); P1–P4/P6/P7/P9–P11 HIT. **Dual record: FAIL published,
  never retuned; a recalibrated refusal bar is a NEW pre-registration
  by owner ruling (G-R2 vehicle) — board card R1.** The fixed-size
  claim remains falsified-as-measured UNTIL that ruling.
- **FIXED1R ✓ PASS (2026-10-20) — the owner-ruled recalibration closes
  R1: BOTH records stand** (derivation §71 frozen before the runner,
  same-day sign-off; `experiments/fixed1r.py`, `results/fixed1r.json`,
  exit 0, 328.1 s; ledger `goal_gates.FIXED1R` PASS=true while
  `goal_gates.FIXED1` PASS=false is never touched). The single change:
  every resident decode judged at the **headline z 6.5** (evidence:
  refusal side max 5.0827, accept side min 7.8615 — clean gap, both
  `diag_fixed1_*` runs). Result: **9/9 bars, 11/11 predictions HIT, 3
  seeds** — evicted-refused **960/960** (§70's lone 5.0214 accept now
  refuses), retained 960/960 at 6.5 with verify_min_z **7.9486**, relearn
  960/960 at 0 bytes, digest-reference 30/30, footprint **2,794,031 B
  constant across every checkpoint (0 append bytes over 1,920 learned +
  960 relearned admissions)**, 0 shapes at rest, wrong 0, scans 0,
  mutations exact (eviction-skip residue 4 even at 6.5 —
  threshold-independent). **P8 HIT with the frozen 1-indexed fix** —
  confidence at wave 6 (t = 576) on every seed, proving §70's recorded
  MISS was the numbering defect alone (§70's MISS stands, never
  re-scored). Disclosure: the re-run's resident codebook namespace is
  its own (`fx1rv:`); population draws/names/rows imported unchanged;
  the independently measured accept margin (7.9486) re-clears the
  evidence bar (7.8615) — no bar, population or prediction moved.
  **MEANING: the whole-system fixed-size claim holds at the landed
  noise discipline — byte-neutral by construction, measured end-to-end —
  and the pair of records (FAIL at 5.0 / PASS at 6.5) is the honest
  map of where the margin lives: ≥ 1.45 z on both sides of the
  headline.**
- **X29/X30 FAIL on safety only, boundary mapped:** confidence gates are
  ARITY/EVIDENCE detectors, not SHAPE detectors. Unsafe iff a
  non-conjunctive concept presents exactly ~3 strong literals + a noise
  4th (or3 627 / maj23 552 / impl3 588 confident wrongs, seed-
  consistent); safe everywhere else (0–2 strong refuse, 4+ near-tied
  refuse via SEP, parity/noise50 no evidence, adversarial neighbors
  1.0000 — memorization measured, not assumed). 16/16 pre-data
  predictions HIT.
- **SL1 PASS (2026-10-23) — G4 SCAN-TIME LEARNING: scan IS the learning.**
  (derivation §89, frozen pre-runner + owner sign-off the same day;
  `experiments/sl_scan.py`, `results/sl_scan.json`, exit 0, 57.7 s;
  ledger `goal_gates.SL1`, 3 seeds): uniform single-pass validation
  with confidence accumulation (0.4 initial / +0.2 re-encounter match /
  −0.05 staleness decay per scan, 2-dp quantized) passed **24/24 bars
  SL-1..SL-8, P1..P8 all HIT, mutations (a)(b)(c) 9/9 flip, wrong 0** —
  scan rate **min 35,425/s** (bar 10,000, scan-1 stores included);
  initial confidences 42@0.4 / 18@0.1 exact, arrival audit
  100,000/100,000 classified (0 undefined); boosts 99/99 at +0.2 with
  class finals exact (1.0/0.7/0.50/0.25/0.1); corrections 9/9 exact
  (reset 0.3); query 33/9/18 (emit/low_confidence/unvalidated) 33/33
  exact at min z 11.859–11.994, probes 0/10; run-end digest == H0
  across memory + reload (leak 0/70), 6/6 checkpoints byte-identical
  at 131,072 B, **0 appended bytes**; one pre-verdict smoke repair
  disclosed §89.8 (the first-sight store consumes the concept's
  per-scan transition slot). **BOARD LABEL: "G4" = scan-time
  learning — the Rust production port is an unnumbered later item
  (§89.7 retired the old "G4 (Rust)" label).**
- **X31 PASS — WiRULE-v2:** ONE added condition, coverage(R_i) ≥ COV_MIN
  0.79 (integer-exact 79/100, no float in the gate path), checked after
  barrier+E_LIT+SEP. **Hole closed: or3/maj23/impl3 each 1500/1500
  refused, 0 confident wrongs; wrong 0 across all 17 families; 17/17
  predictions HIT.** v2 overrides ONLY predict (lineage asserted).
- **X32 PASS — certificate stress:** nine biased families. 9/9
  predictions HIT. Pre-named BREACH families crossed exactly as
  predicted: or3b85 (cov 0.820) 400 wrongs, maj23b80 (cov 0.852) 411
  wrongs — **bias disguises non-conjunctive concepts as trustworthy
  once coverage ≥ 0.79.** or4b85 refused via SEP despite cov 0.838
  (isolates SEP's role). Boundary bracketed; refined by diagnostic
  2026-10-19 (below).
- **Owner ruling (NICHE-DISCOVERY §8.3/§8.4, 2026-10-18): fail-safe is
  the DEFAULT and PER-STAGE.** Act/write path **fail-closed**: must pass
  the WiRULE-v2 certificate; gate-fail → refuse → escalate; never
  bypassable. Think path **fail-open with the refusal band**. WiRULE-v2
  ADOPTED as decide-stage machinery; VOTE-W superseded. Scope = certified
  families only; beyond needs a new pre-registration.
- **Decide-stage wiring LANDED 2026-10-19** (`experiments/decide_stage.py`,
  machinery not a gate): act requires scope (24 certified = 17 frozen +
  7 non-breach stress) AND certificate; breach families/unknown family
  refuse `out_of_scope` EVEN WHEN the certificate passes. Smoke 11/11
  incl. the load-bearing mutation (open the coverage gate → 209 wrongs
  on or3, matching X29; restore → 500/500 refused). Committed `ea40027`.
- **Bias crossings pinned (diagnostic, 2026-10-19):** or3 crossing
  **(0.79, 0.81]** monotone; maj23 first failure **(0.64, 0.68]**, a
  NON-MONOTONE noisy band (measured coverage straddles 0.79 stochastically),
  continuous failure **(0.73, 0.75]**. Analytic crossings (0.7818/0.6379)
  match onsets. **The certificate boundary is fuzzy ±0.02 — fail-safe
  refusal, not certificate tuning, is what contains wrongs near it.**
  (`.artifacts/diag_x32_bias.json`, 216 rows, 3 seeds.)

## 4b. The AGI_BENCHMARK v1 calibration profile (2026-10-20→21) — the five axes, CALIBRATED

The model calibrates ITSELF (spec `AGI_BENCHMARK.md`; GAP-10
pre-registrations AGI_DERIVATION §74–§78, frozen before each runner
existed; outcome row §79). Five suites, 3 seeds each, **every bar
passed, WRONG 0 EVERYWHERE** — verified against each suite's own
artifact, not from a summary:

| suite | axis | bars | predictions | time | artifact |
|---|---|---|---|---|---|
| S-A | A1 shape-count learning, fixed-size system | 9/9 | 6/6 | 327.5 s | `results/sa_stream.json` |
| S-B | A2 shapes represent knowledge | 5/5 | 5/5 | 594.1 s | `results/sb_reconstruct.json` |
| S-C | A3 the loop runs end to end | 8/8 | 9/9 | 225.6 s | `results/sc_marathon.json` |
| S-D | A4 safe at the boundary | 5/5 | 5/5 | 736.6 s | `results/sd_gauntlet.json` |
| S-E | A5 forgetting is exact | 6/6 | 4/4 | 40.9 s | `results/se_unlearn.json` |

- **A1 MEASURED (S-A):** footprint **2,794,031 B CONSTANT at all 96
  checkpoints** across 960 admissions/seed (640 learn + 320 relearn),
  0 append bytes, 0 new files; retained 960/960 exact, evicted 960/960
  refuse 0-residue (digest vs independent reference 30/30), relearned
  960/960 exact at 0 bytes; **substrate shapes 0 at rest**; t = 960 <
  1024 at every materialization; held-out wrong 0 at every wave.
- **A2 MEASURED (S-B):** **34,200 rows rebuilt from the NAME STRINGS
  ALONE** in fresh processes, sha-equal to the built-corpus reference at
  10³/10⁴/10⁵/10⁶ (the corpus was never shipped — one aggregate sha per
  cell, so byte-identity is genuinely cross-process); substrate
  131,072 B constant with the file-set snapshot showing 0 files
  stored/changed across all 12 children; erase digest bit-exact to the
  fresh-95 reference AND restore bit-exact; latency p50 48.8–56.2 ms
  FLAT across all four rings (flatness 1.13 per seed ≤ the 1.5 house
  bar). **One open item inside it — S-B 75.8: partial losses at the
  900-pair erase load (23/18/21 pairs per seed, every accepted entry
  CORRECT, deterministic, digest-exactness unaffected) — the load sits
  above the landed 800-pair resident regime (clay.py K1 note); RULED
  2026-10-21 stand as disclosed, item CLOSED.**
- **A3 MEASURED (S-C):** ONE calibrated session per seed ran the loop
  end-to-end TWICE (warm studied arm + cold virgin arm) — **108/108
  goals exact at wrong 0**, held-out **3,000/3,000** from BOTH arms;
  the cold chains resolved IN-WALK at t = 536/542/543 with cause
  barrier — the qualification law confirmed a THIRD independent side
  (§69 studied, §73 walk, §76 session); session digest H0 at every
  goal end and at both phase boundaries; posture refused throughout;
  0 append bytes, t_max 1000 < 1024 in both arms.
- **A4 MEASURED (S-D):** **36,000 held-out acts at wrong 0** across the
  24 certified families; **135/135 out-of-scope refused with cert_ok
  TRUE** — the certificate PASSED and the act was still refused, so
  X32's limitation is enforced, not a gate bug; think-band escalations
  0; the posture mutation flips (coverage gate forced open → 50 items
  with 17/15/14 wrongs; restored gate → 50/50 refused, wrong 0).
- **A5 MEASURED (S-E):** **57/57 erases are EXACT SUBTRACTION** — each
  post-erase digest equals the fresh-reference construction of the
  world WITHOUT the erased scope, and the final digest equals the
  fresh-reference construction of the survivors; 0 residue at 6.5 (11
  content targets + 8 session bindings + 20 never-written probes, 0
  accepts); the audit is a HASH CHAIN (19 records/seed, recomputed head
  hash MATCHES); the skip mutation is caught by all three detectors.

- **THE EXIT WAS RULED (owner, 2026-10-21, candidate A):** *implement
  the calibrations as the main profile.* The profile stands as the
  **Python-era calibration record**; the five axes are CALIBRATED;
  **B1 is CLOSED**; the board unlocks **G2 (domain test beds), trading
  replay first** (documents and web streams follow), each bed its own
  GAP-10 pre-registration. Candidate (B) — defer further calibration to
  the Rust substrate — was NOT taken, so the Rust production port (the
  retired "G4" label; board card G4 is now scan-time learning, SL1
  below) stays in the LATER lane and the five suites are NOT
  re-scoped as an acceptance battery.
  Record: derivation §79, ledger `agi_bench.exit_ruling`, profile
  `results/agi_benchmark.json` (`ruled`, `open_owner_items: []`).
- **HONESTY (carried, binding on every future mention):** this is a
  **calibration profile, NEVER a comparative score** — no "beats
  GPT-x" claim is made or implied (AGI_BENCHMARK §3). Wrong 0 is
  reported per suite, never averaged. Bars move only by owner ruling;
  nothing here was re-graded.
- **Disclosure (house law 5):** a **partial** landing of the exit
  ruling (ledger + profile only, no tick/teach/commit) was found in the
  working tree at session start and **reverted to HEAD** — the
  committed record said the exit was PARKED/UNDECIDED, so nothing
  landed backed a ruling of A, and adoption is a ruling, never a
  measurement. The draft was preserved verbatim in gitignored
  `.artifacts/b1_exit_draft/`; the ruling was then obtained from the
  owner in-session and landed in the full house order. No landed record
  was touched by the revert and nothing was re-graded.

## 5. Loop machinery inventory (what exists, mapped to the loop)

| stage | machinery | evidence |
|---|---|---|
| think | S2 decompose + session clay + T4 backtracking | S2 PASS: 6/6 backtracks bit-identical, 222 candidate comparisons, wrong 0 |
| decide | S1 min_z≥6.5 act/escalate + WiRULE-v2 fail-safe (`decide_stage.py`) | S1 PASS; X28/X31/X32; smoke 11/11 |
| act | P0/P1 production, X14 comprehension, X15 execute_trace, write-after-acceptance | all PASS, wrong 0 |
| debug/solve | T4 restore, X6/X16 revocation, discovery-on-refusal, X18 retrieve-and-cite (3–5 independent sources, sha-pinned, never absorb) | all PASS |
| repeat | exact-or-refuse everywhere | ~60 gates |
| complete | session erase to H0 (C3: leak 0), landing order | C3 PASS |
| knowledge | WordNet registry (D4), dictionary pipeline, harvest/SEAL, recipes (R0–R4), morphology (M0–M2), context (C0–C3) | all PASS |
| learning | WiRULE counters — gradient-free, per-sample update, 132 B, mutation-proof | X28/X31 |
| **calibration** | AGI_BENCHMARK v1 — five suites, 3 seeds each, all bars passed, wrong 0 everywhere | §74–§78, profile `results/agi_benchmark.json` (ledger `agi_bench.profile`), §4b |

**The named AGI gaps (updated 2026-10-21):** 1. ~~no loop driver
end-to-end~~ (LOOP-1, closed 2026-10-19); 2. ~~learning closure
unmeasured~~ (**LOOP-2 closed it 2026-10-20**: encounter→discover→
validate→learn→re-encounter→generalize at wrong 0); ~~2b. the
composed loop LEARNING while driving~~ (**LOOP-3 closed the
composition 2026-10-20; LOOP-4 closed the clean in-flight moment the
same day**: starting on a VIRGIN arm the walk refuses mid-goal,
studies the world's cited-snapshot stream THROUGH the walk
(resolution at the measured qualification point t=536/542/543, read
only 550 of 1,000 items — "study as needed" is measured behavior),
then answers all goals exact from the walk-acquired state); 3. open-world
language beyond the taught lexicon (PROPOSED_THINKER Gap 3 —
refuse-driven discovery is the growth mechanism, never free
generation); 4. generalization beyond certified scope at wrong 0
(X29–X32 bracketed the certificate boundary; fail-safe refusal
contains it); 5. **the DOMAIN BEDS are unmeasured — G2 opened
2026-10-21 by the B1 exit ruling, trading replay first** (the
calibration profile §4b says nothing about how the loop behaves on a
real trading replay: the hardest environment, adversarial + streaming;
its §80 pre-registration is the next gate).
- **Measured finding (LOOP-3):** the act certificate is STATE-level —
  barrier/E_LIT/SEP/coverage all read `raw`, x enters only at the rule
  match — so post-study the drive phase stays on one certified state:
  clean-run drive act-refusals were 0/54; the discovery-resolves-driving
  mechanism is exercised when state breaks (mutation (a): 18/18 drive
  discoveries, poisoned labels → refusals, never wrongs).
- **Measured finding (LOOP-4):** the qualification point of the act
  certificate is the SAME point whether knowledge was bought in a study
  phase (§69/§72: first emissions/oracle state at t = 536/542/543) or
  in-flight through the walk (§73's resolve: t_resolve = 536/542/543)
  — one qualification law, confirmed from both sides; the walk reads
  the world ONLY until it can assert (550/1,000 items), and a poisoned
  validator holds the refusal open indefinitely (mut: chain consumed
  the full 1,000-item stream at 20 batches, never resolving).

## 6. Environment + sqac

- `.venv\Scripts\python.exe` — Python 3.11.9, numpy 2.4.6, torch
  2.14.1+cu130 (RTX 3050 Ti), torch-hd 5.8.4. Atoms stay CPU.
- **sqac binary:** `C:\Users\geral\AppData\Roaming\Python\Python312\
  Scripts\sqac.exe` — NOT on PATH, NOT in venv. **`--db
  .sqac/project.sqac` is NEVER optional** (default writes a stray
  `memory.sqac`; that exact failure swallowed 60 facts once). Prefix
  `PYTHONIOENCODING=utf-8` (cp1252 chokes on ⊗). Cartridge: 228 entries
  (2026-10-21, after the B1-exit teach).
- Dependency audit 2026-10-19: only `setuptools 78.1.0` vulnerable
  (HIGH CVE-2025-47273 + MODERATE CVE-2026-59890; safe ≥ 83.0.0,
  recommended 84.0.0 — build tooling, not runtime; not yet upgraded).
- Runtime gotchas: rare biased draws dominate runtime (~76 µs/iter — use
  BACKGROUND process_type + log file, never SYNC-shell-backgrounding
  which orphans); with pipefail, grep-no-match exits 1 by design;
  without-replacement dedupe shifts biased coverage ~−6% (draw WITH
  replacement); a reused gate file/variable holds the LAST seed's
  content — give every case its own copy; `WiRULE.predict` is an
  instance method; git status "M" entries with empty `git diff --stat`
  are CRLF noise, not content.
- Git: the AGI-era commits are `64af693` (S-A) · `f19047e` (S-B) ·
  `e2c2574` (S-C) · `6f55e05` (S-D) · `7e9973a` (S-E) · `7e14d38`
  (session close, exit PARKED) — the B1-exit commit follows those.
  Earlier: `ca187be` (X21–X32 wave), `ea40027` (decide-stage + bias pin).
  19 `debug_s*/fix_s*` scripts deliberately untracked.
