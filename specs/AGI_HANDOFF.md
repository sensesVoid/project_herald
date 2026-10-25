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
   PRE-REGISTERED 2026-10-25** — §108 in AGI_DERIVATION.md: 3-source
   corroboration gate (WordNet + ConceptNet + Wikidata, >= 2-of-3 threshold,
   10,000 concepts, 200 poisoned, bars REG-1..REG-3 + inherited SR-1..SR-6,
   mutations (a)-(d)). Runner `experiments/reg1_corr.py` NAMED and ABSENT
   (GAP-10). Next: build the runner, then run at 10K. Then Ladderization
   (10K→25K→50K SR floors). G8 (§90) PRE-REG
   DRAFTED 2026-10-25 -
   the draft is in the derivation (bars BM-1..BM-6 + mutations imported
   verbatim from AGI_PROPOSAL Task 5; two drafting choices declared
   pre-data) and stays **FROZEN pending owner inputs** (ARC pick +
   attempts rule; HLE snapshot/subset/terms under the owner's HF
   account): no simulated G8, the gate waits for real data.

1. **G2-TR — the trading-replay test bed — LANDED 2026-10-21 ✓
   PASS** (board card G2, outcome derivation §80.9): 8/8 bars +
   9/9 predictions, 3 seeds, 1237.1 s — wrong 0 across the 600 stream
   cells + 500 held-out on every seed; all four planted-law segments
   re-qualify in-walk at t 500–506 (decisions-to-re-qualify 66–70
   cells, every switch forced to refuse first); posture 45/45 refused
   with spoof cert_ok TRUE 30/30; H0 4/4, leak probes 0, 6
   byte-identical checkpoints, t_max 506 < 1024; all three mutations
   flip. **FOUR pre-verdict runner repairs disclosed in §80.8 (house
   law 5):** rule-table re-pick from the measured diag chain
   ((2,3,17)/(21,22,4) FAIL the faithful all-seed sim), the TR-2 floor
   count-integrity fix, the study-episode protocol (full-window, one
   episode per label), the FLAG retune. Ledger `g2_beds.TR1`; the scope
   vehicle landed WITH the runner (decide_stage CERTIFIED 24→25
   `tr1` + `tr_spoof` never-certified, §58.7); artifacts
    `experiments/tr1_replay.py` + `results/tr1_replay.json`.
     **G2-DOC-R — LANDED 2026-10-21 — PASS.** §82 frozen then run:
     8/8 bars + 9/9 predictions, 3 seeds, 2505.3 s; ledger
     `g2_beds.DOC1R` PASS=true; cert_ok 30/30 on all seeds (sticky fix
     confirmed: max t 597, no post-qual churn); dtr [3,3,3]; wrong 0
     all seeds. Dual record preserved: §81 FAIL (`g2_beds.DOC1`)
     stands. Artifacts `experiments/doc1r_stream.py`,
     `results/doc1r_stream.json`. **G2-WEB — §83 FROZEN 2026-10-21: owner signed off AS DRAFTED; runner `experiments/web1_crawl.py` named + ABSENT at the freeze, artifact `results/web1_crawl.json` absent, ledger key `g2_beds.WEB1` reserved, scope vehicle frozen (CERTIFIED 26→27 `web1` + `web_spoof` never-certified, both edits land in the same change as the runner). Owner bed-shape rulings: link-graph crawl; redirects + link rot as the staleness law; phishing-spoof pages as the adversarial family.** **G3 (§85) — LANDED 2026-10-22, run 2 ✓ PASS, dual record (see the status block at the top + §85.9).**G1/G2/G3/G4 are complete. **NEXT TASK (LATER lane): G5 (speculative
     dual-system learning, §86)** — §86 FROZEN 2026-10-23 and now
     LANDED 2026-10-23, run 2 ✓ PASS, dual record (status block +
     §86.9).**G1/G2/G3/G4/G5 are complete. **NEXT TASK (LATER lane):
     G6 (coarse-to-fine concept hierarchy, §87; AGI_PROPOSAL Task
     3)** — board card G6: replace the flat 64K vector with a
     learned hierarchy of fixed-size resolutions r1 (coarse,
     System 1, fast refusal) → rK (fine, System 2, exact answer);
     collation becomes coarse-to-fine reconstruction; bars
     CF-1..CF-6 (coarse refuses ≥ 90% of full-level refusals at
     < 10% compute, bit-exact reconstruction, 0 bytes,
     byte-identical). Deep architectural change; depends on G5
     (LANDED). Its own pre-registration (GAP-10: bars frozen before
     the runner exists; ledger key reserved in the pre-registration) —
     §87 FROZEN 2026-10-23, runner build authorized.
     The Rust production port is a separate, unnumbered later item (the
     retired "G4" label — §89.7). Benchmark-labelled throughout, never a
     comparative score (§3 honesty rules).
2. **B1 — AGI_BENCHMARK v1 — CLOSED 2026-10-21** (spec
   `AGI_BENCHMARK.md`). All five suites landed and PASSED on 3 seeds
   (S-A §74 9/9 · S-B §75 5/5 · S-C §76 8/8 · S-D §77 5/5 · S-E §78
   6/6 bars; wrong 0 everywhere), the calibration profile is at
   `results/agi_benchmark.json` (ledger `agi_bench.profile`), and the
   **exit was RULED (candidate A)** — the profile stands as the
   Python-era calibration record; the S-B 75.8 item is **CLOSED** (stand
   as disclosed); the board unlocks G2, **trading replay first**
   (derivation §79, ledger `agi_bench.exit_ruling`). Keep the B1
   honesty rules on benchmark-score claims when writing anything about
   the profile.
3. **LATER lane** (AGI_CHECKLIST ▸): general agency cards — G1 ✓ LANDED
   (§84 PASS), G2 ✓ COMPLETE (3/3 beds), G3 ✓ LANDED (§85 run 2 PASS,
   dual record), G4 ✓ LANDED 2026-10-23 (§89 scan-time learning PASS),
   **G5 ✓ LANDED 2026-10-23 (§86 run 2 PASS, dual record — outcome
   §86.9)**, **G6 LANDED 2026-10-24 (§87, CF-1..CF-6 PASS, 3 seeds, 646.0 s)**
   — coarse-to-fine concept hierarchy (AGI_PROPOSAL Task 3): bars CF-1..CF-6 (coarse refuses >= 90% of
   full-level refusals at < 10% compute, bit-exact reconstruction, 0
   bytes, byte-identical, S1 never blocks S2); runner
   `experiments/cf_hierarchy.py` named + verified ABSENT, artifact
   `results/cf_hierarchy.json`, ledger key `goal_gates.CF1` reserved;
   probe-pinned (refusal overlap 1.00, D ratio 0.015625, 6/6 digest
   equality, wrong 0); three declared drafting choices (K=2 in this
   gate, r1 is a deterministic projection of rK, CF-6 by
   construction). Deep architectural change; depends on G5 (LANDED). The
   Rust production port (the retired "G4" label) is a separate
   unnumbered later item, unchanged by the exit ruling** — candidate
   B was not taken, so the port does not become top of NEXT and the
   five suites are not re-scoped as an acceptance battery.

Landed since the first handoff (context, not tasks): ZB1 · NTWD-1 ·
LOOP-1 · LOOP-2 · FIXED-SIZE-1 (§70) FAILED AS MEASURED on FS-5
(refusal bar 5.0 in the leak band) · FIXED-SIZE-1-R (§71) PASSED at
the recalibrated headline 6.5 — both records stand (dual record, law 5)
· **LOOP-3 (§72) ✓ PASSED the same day — the loop LEARNS WHILE DRIVING
(54/54 goals exact at wrong 0 from the mid-loop-learned state,
held-out 1,500/1,500, 0 append bytes, t < 1024 at every
materialization; predictions 9/10 with P2 MISS recorded as measured).
The byte-neutral fixed-size claim and the learned-while-driving loop
are both MEASURED end-to-end.** · **LOOP-4 (§73) ✓ PASSED — the walk
CONTAINS the study** (the virgin-arm refusal resolved in-walk at
t=536/542/543, the SAME qualification points from both sides; 54/54
goals exact, held-out 1,500/1,500, 11/11 predictions) · **AGI_BENCHMARK
v1 — all five suites landed and PASSED (§74–§78, wrong 0 everywhere) and
the exit was RULED 2026-10-21: the calibration profile is the MAIN
PROFILE.** · **G2-TR (§80) ✓ PASSED 2026-10-21 — the loop decides the
frozen law-changing trading replay at wrong 0**   (8/8 bars, 9/9 predictions, 3 seeds, 1237.1 s; segments re-qualify at t 500–506 with
   every switch refusing first; four pre-verdict runner repairs disclosed
   §80.8; ledger `g2_beds.TR1`) · **G2-WEB (§83) ✓ PASSED 2026-10-22 —
   the loop crawls a frozen web graph whose edges change mid-stream at
   wrong 0** (8/8 bars, 10/10 predictions, 3 seeds, 7963.4 s; ledger
   `g2_beds.WEB1`) · **G1-OW (§84) ✓ PASSED 2026-10-22 — refuse-driven
   open-world comprehension** (ledger `g1_beds.OW1`) · **G3 (§85) ✓
   PASSED 2026-10-22 (run 2, dual record) — the loop LEARNS the
   WordNet-derived registry raw: 60/60 concepts learned per seed,
   re-encounters 120/120 exact, cross-part collation 20/20 from the
   merged state, wrong 0, t 590/602/612 < 1024; ledger
   `g3_beds.CORP1R`, run-1 FAIL stands at `g3_beds.CORP1`; §85.9)**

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
