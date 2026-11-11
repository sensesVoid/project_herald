# AGI_HANDOFF — read this first in a new session (written 2026-10-19; refreshed 2026-10-23, post-G5 land)

Project: **an AGI that doesn't consume bytes to learn — shapes represent
knowledge, and the decision-solution loop runs end to end.**
think → decide → act → debug/solve → repeat → complete.

This replaces the archived `handoff.md`. It is the briefing for the next
task; the board is `AGI_CHECKLIST.md`; the facts are `AGI_FINDINGS.md`.

---

## 1. Retrieval procedure (in order)

1. Read `specs/AGI_CHECKLIST.md` — the source of truth.
   **STATUS 2026-10-24: Development PAUSED with G8 open (owner inputs
   pending: ARC-AGI subset + HLE token/license; no simulated G8);
   BUILD PHASE ENTERED (owner delegated the phase call), and the
   phase's first gate LANDED: SR1 (§107) ✓ PASS AS MEASURED — the SR
   verification gate, the first REAL substrate-measured gate since
   G7 (after 17 simulated mechanism gates). SR = 10,000 from a
   117,659-id pinned WordNet registry (E0 sha b4b8fe7c...d133d23a3),
   256 name-hash shards, frozen budget 33,554,432 B, z 6.5 both
   sides: 3 fresh-subprocess seeds, bars 18/18, mutations 9/9, wrong
   0 everywhere; full battery 10,000/10,000 decode-exact at min z
   11.392; refusal ladder 0/300 (max raw z 5.040); close→H0 all 256 +
   disk reload + leak 0; predictions 14/15 (P1 non-binding miss:
   seed 3 load 63 > 62). Ledger `goal_gates.SR1` (sr1_pass true, SR =
   10,000 publish), artifact `results/sr1_verify.json`, outcome
   §107.9. Pre-verdict repairs disclosed §107.8 (house law 5). B1
   rulings ADOPTED 2026-10-24: freeze-in-place 7-file reference
   (src/{clay,paths,recall_fresh} + experiments/{m3,c3,x28,
   decide_stage}), pipeline finalized BY sr1_verify.py's measured
   stages, manifest+tag+repair law. NEXT (Build): B2 cleanup +
   must-not-drop-bars sweep → B3 freeze (experiments/pyref_freeze.py),
   then Registration phase.**
   Then the prior trail: **G3 §85
   LANDED 2026-10-22 — run 2 ✓ PASS, DUAL RECORD** (8/8 bars GA-1..GA-8
   + P1..P8 all HIT + mutations (a)(b)(c) all flip, 3 seeds, 1338.6 s;
   ledger `g3_beds.CORP1R` PASS=true; run-1 FAIL stands at
   `g3_beds.CORP1` — seed 2's mutation (c) stuck by the R12
   battery-family population defect; owner ruled the dual record).
   General-agency lane now: G1 LANDED ✓, G2 COMPLETE (3/3 beds),
   G3 LANDED ✓, **G4 LANDED 2026-10-23 ✓ PASS — scan-time learning
   (AGI_PROPOSAL Task 1 / §89): 24/24 bars SL-1..SL-8, P1..P8 all
   HIT, mutations 9/9, 3 seeds, 57.7 s, wrong 0; ledger
   `goal_gates.SL1`** — **G5 LANDED 2026-10-23 ✓ PASS, run 2 DUAL
   RECORD — speculative dual-system learning (AGI_PROPOSAL Task 2 /
   §86, outcome §86.9): 7/7 bars SS-1..SS-7 + mutations 3/3 flip on
   every seed, 3 seeds, 4622.2 s; verify_tree 17/17/17 vs serial
   claims 726/731/739 (≈ 43×), smoke 16 vs 646/660/659 claims,
   t_max EXACT 590/602/612, crossing +3/+5/+6 rows (≤ 5%),
   emissions 180/seed == serial at wrong 0; ledger
   `goal_gates.SS1R` PASS=true; run-1 FAIL stands at
   `goal_gates.SS1` (STUCK on the pre-draft probe's P6 pin legs —
   undeclared hash key vs frozen §86.2.6's declared key; the
   mechanism held the frozen chain on every seed; FAIL never
   re-graded, §85.9-style); repairs R1-R5 + the probe-model defect
   class disclosed in §86.9 + the runner docstring** — **NEXT: MATH-1 pre-registration (GAP-10)
   (coarse-to-fine concept hierarchy, AGI_PROPOSAL Task 3 / §87)**,
   **§87 LANDED 2026-10-24** — G6 coarse-to-fine PASS (CF-1..CF-6, 3 seeds, 646.0 s, overlap 1.0, wrong 0); bars
   CF-1..CF-6 (coarse refuses >= 90% of full-level refusals at < 10%
   compute, bit-exact, 0 bytes, byte-identical, S1 never blocks S2);
   runner `experiments/cf_hierarchy.py` build AUTHORIZED, artifact
   `results/cf_hierarchy.json`, ledger `goal_gates.CF1` reserved
   (GAP-10: runner verified ABSENT at the freeze; population reuses
   §85.3 verbatim + coarse codebook at D_COARSE = 1024; probe-pinned
   refusal overlap 1.00, cps_ok 6/6 both levels, D ratio 0.015625,
   wrong 0 both, 454.8 s both walks). Deep architectural change;
   depends on G5 (LANDED). Full sequence: G4 ✓ → G5 ✓ → G6 ✓ → G7 ✓ →
   G8
   (benchmark demo: ARC-AGI + HLE). Owner approved the AGI_PROPOSAL
   2026-10-23; AGI_PROPOSAL.md now lives in specs/. Resolved decisions
   recorded in AGI_PROPOSAL.md (calibration: in-walk only; order: G4 first;
   System 2: tiered; product: research first; initial confidence: 0.4;
   staleness decay: 0.05/scan).
2. Read `specs/AGI_FINDINGS.md` — every load-bearing law, number and
   ruling. If a fact is not there and not in sqac, it is unestablished.
3. Read this file top to bottom.
4. Query project memory (sqac is NOT on PATH; `--db` NEVER optional):
   ```
   PYTHONIOENCODING=utf-8 "C:\Users\geral\AppData\Roaming\Python\Python312\Scripts\sqac.exe" search "<topic>" --db .sqac/project.sqac
   PYTHONIOENCODING=utf-8 "C:\Users\geral\AppData\Roaming\Python\Python312\Scripts\sqac.exe" teach "<content>" --key "<key>" --source "<src>" --db .sqac/project.sqac
   ```
5. `git log --oneline -5` for state; ledger is `results/results.json`.

## 2. Where things are

```
specs/            AGI_CHECKLIST (board) · AGI_FINDINGS (facts) ·
                  AGI_HANDOFF (this) · AGI_BENCHMARK (calibration spec)
specs/archive/    the 15 pre-AGI specs (clay.md substrate, derivation.md
                  §8–§65 pre-registrations, goal.md, old trackers...)
src/              clay.py (substrate), paths.py, recall_fresh.py
experiments/      gate runners + diagnostics; decide_stage.py (wired)
results/          results.json (ledger) + per-gate artifacts
.artifacts/       regenerable working files (gitignored)
.sqac/project.sqac  project memory, 247 entries
```

| Interpreter | `.venv\Scripts\python.exe` (py 3.11.9, torch 2.14.1+cu130, GPU RTX 3050 Ti) |
|---|---|

> **LANDED 2026-10-24 — SR1 (§107), the SR verification gate: ✓ PASS
> AS MEASURED.** Build phase's first gate; first real substrate-measured
> landing since G7. 3 seeds, 18/18 bars, 9/9 mutations, **SR = 10,000
> published** (ledger `goal_gates.SR1`, artifact
> `results/sr1_verify.json`, outcome §107.9). B1 rulings adopted the
> same day (freeze-in-place reference, pipeline finalized by measured
> code, manifest+tag+repair law); `experiments/pyref_freeze.py` staged
> for B3.
>
> **LANDED 2026-10-23 — G4 (§89) scan-time learning: ✓ PASS.**
> 24/24 bars SL-1..SL-8 + P1..P8 all HIT + mutations (a)(b)(c) flip,
> 3 seeds, 57.7 s, wrong 0; scan rate min 35,425/s (bar 10,000);
> 0 appended bytes, 6/6 byte-identical checkpoints; ledger
> `goal_gates.SL1`, artifact `results/sl_scan.json`. NOTE: the board
> label "G4" now means scan-time learning; the Rust production port
> is a separate, unnumbered LATER item (§89.7 retired the old label).
>
> **LANDED 2026-10-22 — G3 (§85) raw-corpus learning: run 2 ✓ PASS,
> DUAL RECORD.** 8/8 bars GA-1..GA-8 + P1..P8 all HIT + mutations
> (a)(b)(c) all flip on 3 seeds (1338.6 s); ledger `g3_beds.CORP1R`
> PASS=true, artifact `results/g3_corpus.json`. Run-1 FAIL-as-measured
> STANDS at `g3_beds.CORP1` (seed 2 mutation (c) stuck by the R12
> battery-family population defect; owner ruled the CORP1/CORP1R dual
> record 2026-10-22; evidence `.artifacts/g3_run1_fail_mutc_seed2.json`).
> Repairs R1-R12 + the loop2-shape update reading + the 606/611/619
> token arithmetic: §85.9 Outcome row. Session state:
> `.agent_context/memory/g3-wip.md`, sqac `g3-*` keys. (G2-WEB landed
> earlier the same day: §83.9, commit 3904f70.)

## 3. The next task delegations (in order)

0. **Build phase (active lane).** SR1 landed (see the status block).
   **B2 LANDED 2026-10-25** — cleanup commit f8523e4 + the
   must-not-drop-bars sweep published `results/build_sweep.json`:
   94 runners, 0 drop signals, verdict PASS (84 ok, 1 disclosed tail at
   L0, 9 consistent-fail-replays of honest-FAIL gates, 2 disclosed skips
   G1/G6). The only blocker found was a stale D4 artifact (1,715,104 B
   vs landed 2,662,959 B); regenerated via `d4_registry.py` (D4-0 PASS),
   FIXED1/FIXED1R re-verified ok. **B3 LANDED 2026-10-25** — Python
   reference freeze: 8 files pinned by content sha256 in
   `results/python_reference_freeze.json` (src/{clay,paths,recall_fresh}.py +
   experiments/{m3_shape_bytes,c3_context,x28_wirule,decide_stage,sr1_verify}.py).
   Tag `python-ref-freeze-2026-10-25` pushed. Repair law live. **REG1
   LANDED 2026-10-25** — §108 in AGI_DERIVATION.md: 3-source
   corroboration gate (WordNet + ConceptNet + Wikidata, >= 2-of-3 threshold,
   10,000 concepts, 200 poisoned, bars REG-1..REG-3 + inherited SR-1..SR-6,
   mutations (a)-(d)). Runner `experiments/reg1_corr.py` LANDED 2026-10-25
   (PASS, 3 seeds, 27/27 bars, 12/12 mutations, SR=9,718). **ALPHA1
   LANDED 2026-10-25** — §109 in AGI_DERIVATION.md:
   Alpha registration gate (25K: 10K Tier 0 + 15K Tier 1, GO+UMLS+DBpedia,
   >= 2-of-3 threshold, 400 poisoned, bars ALPHA-1..ALPHA-6 + inherited
   REG-1..REG-3 + SR-1..SR-6, mutations (a)-(e)). Runner
   `experiments/alpha_register.py` ADOPTED 512 SHARDS (section 111) + RE-RAN 2026-10-26
   (PASS: SR-3 fidelity, 24,220-24,284/24,220-24,284 exact, 0 refused,
   min z 10.588-11.139; bars 39/39; mutations 15/15; predictions as recorded per artifact/ledger: P1 false x3 (coded <= 62
   vs frozen <= 75 - HIT at the frozen bar), P3 false x2 (5.2604/5.2634 > 5.1),
   P4 unrecorded (walls 1,631.2/1,634.6/1,458.1 s <= 3,600 -> HIT),
   P2/P5/P6/P7/P8 HIT).
   SR = 24,284. The 512-shard adoption fixes the fidelity issue. Z-bar 6.5
   holds at 25K. Next: Ladderization capability bars at 25K (MATH-1, OWG-1,
   COT-1, E4G-1, CODE-1) with real data. G8 (section 90) PRE-REG DRAFTED 2026-10-25 - bars BM-1..BM-6
   + mutations imported verbatim from AGI_PROPOSAL Task 5; two pre-data drafting
   choices declared (HLE score per-SUBMITTED with refusals published; ARC pass@2);
   runner `experiments/bench_g8.py` / artifact `results/bench_g8.json` / ledger
   `goal_gates.BM1` verified ABSENT at drafting; FROZEN pending owner inputs only
   (ARC pick + attempts rule; HLE snapshot + terms under owner HF account) - real
   data only, no simulated G8.


   **2026-10-26 HYGIENE BATCH landed (owner-approved):** AGI_DERIVATION.md
   re-encoded (ASCII + BOM-less UTF-16LE mix -> UTF-8, content-identical; §110
   heading typo repaired; one §107 mojibake pair restored to "×"), §111.4
   amendment row records the §111.5 summary mis-statements ("24/24 predictions",
   "total wall 4,503.9 s"), ledger goal_gates.ALPHA1 stale fields refreshed,
   runner P1 constant aligned to the frozen <= 75, THIS FILE's §4 body + §5
   (parked owner questions) restored (both deleted in the ALPHA1-512 landing
   commit; source 0b8813c) with the two stray LF lines normalized to CRLF,
   board cards REG1/ALPHA1/ALPHA1-R/ALPHA1-512 added (AGI_CHECKLIST.md), stale
   untracked probe copy experiments/alpha_register_512.py deleted, sqac
   correction entry taught.

## 4. Rules of engagement (restated; full set in FINDINGS §1)

1. Honest numbers only — every claim carries its measured count.
2. Wrong 0 is the pass bar everywhere; exact-or-refuse; refusal
   escalates, never dead-ends.
3. Bars freeze before runners; outcome rows append after verdicts.
4. Landing order: ledger → tick → sqac teach (`--db`!) → footer-free
   commit. NO Codebuff footer, NO co-author trailer — standing order.
5. Dual record: FAIL-as-measured is never re-graded; bars move only by
   owner ruling, as-pre-registered outcome preserved.
6. Import mechanisms, never copy; assert frozen constants at runner start.
7. 3 seeds minimum on any boundary result; full population, never samples.
8. Adoption = owner ruling; certified scope never widened in passing.

## 5. Open questions parked for the owner (do not decide unilaterally)

- **THE B1 EXIT RULING — RULED 2026-10-21, no longer parked.**
  Candidate (A) taken: *implement the calibrations as the main
  profile*. The profile stands as the Python-era calibration record; the
  S-B 75.8 item is closed as disclosed; G2 unlocked, trading replay
  first (derivation §79, ledger `agi_bench.exit_ruling`). **Candidate
  (B) was NOT taken** — the Rust production port (the retired "G4"
  label; card G4 is now scan-time learning, §89) stays in LATER, the
  five suites are not re-scoped as an acceptance battery, and no
  G2/G3 re-scoping happened.
- **The G2-TR pre-registration (§80) — FROZEN then LANDED 2026-10-21
  ✓ PASS, no longer parked.** The section froze owner-signed-off AS
  DRAFTED before the runner existed (GAP-10); the bed then passed 8/8
  bars + 9/9 predictions on 3 seeds (outcome §80.9, artifact
  `results/tr1_replay.json`, ledger `g2_beds.TR1`). **Four pre-verdict
  runner repairs are disclosed in §80.8 (house law 5):** the
  rule-table re-pick from the measured diag chain
  (`(2,3,17)`/(21,22,4) FAIL the faithful all-seed sim), the TR-2
  floor count-integrity fix, the study-episode protocol (full-window, one
  episode per label), the FLAG retune (ra/rr over-fired on natural
  cells → rv [0.85,1.09] + rg). Nothing re-graded; no bar text moved.
- **G2-DOC (§81) + G2-DOC-R (§82) — DUAL RECORD, BOTH LANDED.**
  §81 FAILED AS MEASURED 2026-10-21 (7/8 bars, 8/9 predictions;
  ledger `g2_beds.DOC1` PASS=false) and stands untouched. §82
  G2-DOC-R FROZEN 2026-10-21 then LANDED 2026-10-21 PASS (8/8 bars,
  9/9 predictions, 3 seeds, 2505.3 s; ledger `g2_beds.DOC1R`
  PASS=true; cert_ok 30/30 all seeds; wrong 0 all seeds) — sticky
  qualification (§82.3) confirmed the attribution. Artifacts
  `experiments/doc1r_stream.py`, `results/doc1r_stream.json`. Seven
  pre-gate runner repairs disclosed in §81.8 (house law 5).
- **B1 bar re-verification (2026-10-21): all 33 frozen bars hold, 0
  verdict changes** — field-by-field against the artifacts incl. runner
  gate source; report at `.artifacts/b1_bar_reverify_2026-10-21.md`.
  Seven documentation/evidence drift items (D1–D7), none re-scoring.
  **Parked owner decisions from it:** (i) **D6 (substantive)** — SD-3's
  frozen text says think-band covers refusal-band AND breach families,
  but think cells were measured only on the 18 ladder states (breach
  families have act-battery rows only); owner rules: accept the bar as
  measured with disclosure, or schedule a think-on-breach addendum (a
  §80 TR-6 think-cell design already exists to copy). (ii) D3 — S-B
  artifact rows carry stale `rows[].PASS false` (top-level verdict and
  ledger unaffected); owner rules whether to publish a field-fix or
  leave the post-verdict artifact untouched. (iii) D1/D5/D7 — count-unit
  and frozen-text residue mislabels in §74.9/§76.9 prose and §77.4/5;
  owner may order disclosure rows or text repairs; nothing re-graded
  without a ruling.
- setuptools 78.1.0 → 84.0.0 upgrade (audit clean otherwise).
- Any bar change, scope widening, or benchmark-score claim.

---

## 6. Session updates

- **2026-11-08 — CAPDIST-1 CLOSED (regeneration-proven).** CD-1/CD-3/CD-4/CD-5
  PASS stand (payload 57,188 B in one 131,072 B Clay, residual 0, 0 bytes
  runtime, ablation flips). CD-2/CD-2R FAIL as measured on invalid harnesses
  (93%-loop baseline never materialised under transformers; vLLM absent);
  closed by owner, no re-run, behavioural recovery deferred to G8. Ledger
  \goal_gates.CAPDIST1\ verdict CLOSED; §114.9 amendment appended;
  board card closed.
- **2026-11-08 — 25K battery so far:** MATH-1R PASS, OWG-1R PASS, COT-1R PASS
  (all 3 seeds, wrong 0, Alpha reproduced 24220/24284/24233).
- **2026-11-08 — E4G-1R pre-reg DRAFTED (§117) for owner freeze.** Real
  WordNet hypernym facts (400: 200 bootstrap / 100 refine / 100 unlearn),
  population pinned by probe (23,759 in-set hypernym facts; 23,408 single /
  351 multi; facts sha \5c861d5...a62ab\). §95 E4G-1 disclosed as
  count-level (stub, no substrate writes); no regrade. Board card
  E4G-1@25K opened. Runner build awaits freeze.

- **2026-11-08 — §117 FROZEN as drafted (owner); runner RESUME POINT.**
  Runner `experiments/e4g1r_base.py` (compiles; fact-query via
  `rel:isa:0/1` roles + taught-index encoding; z-bar 6.0 = ar.Z_BAR).
  Loader kernel `experiments/kaggle/e4g1r_full.py` + push dir
  `experiments/kaggle_e4g1r/` (metadata: id sensesvoid/e4g1r-base,
  datasets math1r-code + math1r-frozen-data + e4g1r-wn).
  Local smoke STARTED (background shell sh_1bba4f3ad001riCXloMvK5rpGO,
  out file showed "seed 1" in progress; check
  results/e4g1r_base_smoke.json at resume).
  sensesvoid/e4g1r-wn does NOT exist yet (403) — create when smoke passes:
  data.noun sha 489f145e...b614cc; then math1r-code v4 + push kernel.
  NEXT SESSION: (1) check smoke result; (2) if PASS, create wn dataset,
  bump code dataset, push sensesvoid/e4g1r-base; (3) on COMPLETE verify
  artifact + land §117.9/board/ledger. If smoke FAIL, fix harness defect
  first (never the bars).

- **2026-11-09 — E4G-1R LANDED PASS (Kaggle).** Kernel `sensesvoid/e4g1r-base`
  v2 COMPLETE: all 3 seeds, 200/200 real WordNet hypernym facts wrong 0,
  100/100 refine in place 0 stale, 100/100 unlearn refused, 0 bytes +
  posture, 4 mutations flip; Alpha reproduced (24220/24284/24233). Artifact
  `results/e4g1r_base.json`, ledger `goal_gates.E4G1R`. §95 disclosed as
  count-level stub, not regraded. Board card + §117.9 landed.
- **25K battery: 4/5 PASS (MATH-1R, OWG-1R, COT-1R, E4G-1R).** CODE-1R
  (§118 FROZEN 2026-11-09) runner smoke PASS; code dataset v8; kernel
  `sensesvoid/code1r-gen` v2 RUNNING (download fallback for HumanEval
  snapshot). NEXT SESSION: poll `sensesvoid/code1r-gen` to COMPLETE, download
  output, verify `code1r_gen.json`, land §118.9/board/ledger. If FAIL, fix
  harness defect first (never the bars). Then Beta 50K.

- **2026-11-09 — Owner process decision (Beta 50K and beyond):** single
  consolidated registration run per SR floor (not split); shard count
  increases as knowledge increases (probe first, then decide 512 vs 1024);
  smoke test the pipeline before every full run (local smoke = minutes,
  never half-a-full-run); capability bars at 50K are a consolidated
  "all bars at 50K" gate, not 5 separate gates. Mirrored in
  .agent_context/memory/ladderization.md.

- **2026-11-09 — CODE-1R LANDED PASS (Kaggle).** Kernel `sensesvoid/code1r-gen`
  v2 COMPLETE: all 3 seeds, 164/164 emitted wrong 0, 100% compile, 100%
  test pass, 20/20 tamper refused, 0 bytes + posture, 4 mutations flip;
  Alpha reproduced (24220/24284/24233). Artifact `results/code1r_gen.json`,
  ledger `goal_gates.CODE1R`. Board card + §118.9 landed.
- **25K CAPABILITY BATTERY COMPLETE: 5/5 PASS** (MATH-1R, OWG-1R, COT-1R,
  E4G-1R, CODE-1R). All wrong 0, Alpha reproduced on every gate. §95/§96
  disclosed as count-level stubs, not regraded. CAPDIST-1 closed as
  regeneration-proven.
- **NEXT: Beta 50K.** Owner process decision 2026-11-09: single consolidated
  run, probe shard count first (512 vs 1024), smoke before full run,
  consolidated capability bars at 50K (not 5 separate gates). Then G8
  (frozen on owner inputs: ARC-AGI subset + HLE token/license), then Rust.

- **2026-11-11 — BETA1 LANDED PASS (Kaggle).** Kernel `sensesvoid/beta1-50k`
  v6 COMPLETE: all 3 seeds, 47,694/47,723/47,709 of 50,000 registered
  (SR ~95.4%), wrong 0, refused 0, 0 bytes + posture, mutations (a)-(d)
  flip; Alpha reproduced (24220/24284/24233). Artifact
  `results/beta1_register.json`, ledger `goal_gates.BETA1`. 1024 shards
  (probe-proven). §119.9 + board card landed.
- **Ladder complete: HERALD-0 (10K) -> Alpha (25K) -> Beta (50K) all PASS.**
  6/6 capability bars at 25K PASS. NEXT: Beta 50K capability bars
  (consolidated gate), then G8 (frozen on owner inputs: ARC-AGI subset +
  HLE token/license), then Rust 1.0 (shadow in late Beta).

- **2026-11-12 — BETA50K-CAP LANDED PASS (Kaggle).** Kernel `sensesvoid/beta50k-cap`
  v3 COMPLETE: all 3 seeds, 6/6 bars PASS (B50K-1 MATH, B50K-2 OWG,
  B50K-3 COT, B50K-4 E4G, B50K-5 CODE, B50K-6 zero bytes + posture),
  4 mutations flip; Alpha reproduced (47694/47723/47709). Artifact
  `results/beta50k_cap.json`, ledger `goal_gates.BETA50K_CAP`.
- **LADDER + CAPABILITY BARS COMPLETE.** HERALD-0 (10K) -> Alpha (25K) ->
  Beta (50K) all PASS. 25K capability battery 5/5 PASS. Beta 50K
  capability bars 6/6 PASS. NEXT: G8 (frozen on owner inputs: ARC-AGI
  subset + HLE token/license), then Rust 1.0 (shadow in late Beta).
