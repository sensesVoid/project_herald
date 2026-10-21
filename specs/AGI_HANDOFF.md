# AGI_HANDOFF — read this first in a new session (written 2026-10-19; refreshed 2026-10-21, post-B1-exit + G2-TR land)

Project: **an AGI that doesn't consume bytes to learn — shapes represent
knowledge, and the decision-solution loop runs end to end.**
think → decide → act → debug/solve → repeat → complete.

This replaces the archived `handoff.md`. It is the briefing for the next
task; the board is `AGI_CHECKLIST.md`; the facts are `AGI_FINDINGS.md`.

---

## 1. Retrieval procedure (in order)

1. Read `specs/AGI_CHECKLIST.md` — the source of truth. Pick up the
   top card of NEXT (currently **G2-DOC-R: §82 FROZEN 2026-10-21 —
   build the R-runner `experiments/doc1r_stream.py` → smoke → 3-seed
   run → land in house order** — G2-DOC §81 FAILED AS MEASURED
   2026-10-21 (DOC-6 cert_ok on seed 3; wrong 0 held 3/3 seeds), dual
   record preserved, owner ruled re-register; owner signed off §82 as
   drafted, freeze verified with the runner absent).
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
.sqac/project.sqac  project memory, 231 entries
```

| Interpreter | `.venv\Scripts\python.exe` (py 3.11.9, torch 2.14.1+cu130, GPU RTX 3050 Ti) |
|---|---|

## 3. The next task delegations (in order)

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
     **NEXT TASK: G2-DOC-R — the documents bed re-registration (§82,
     FROZEN 2026-10-21).** G2-DOC §81 FAILED AS MEASURED 2026-10-21
     (`results/doc1_stream.json`, ledger `g2_beds.DOC1` PASS=false):
     7/8 bars + 8/9 predictions, wrong 0 held on all 3 seeds with
     DOC-2/3/4/5/7/8 passing everywhere, but DOC-6 failed on seed 3 —
     every refusal correct yet all 30 spoof battery rows published
     cert_ok FALSE because seed 3's wave-0 arm closed uncertified
     (ARM_BUDGET 660 with `sep` live after
     post-qualification re-affirm passes eroded SEP; seeds 1/2 passed
     8/8). Owner ruling: dual record + re-register — §81's FAIL stands,
     never re-graded; §82 (GAP-10: its own runner `doc1r_stream.py`
     named + absent at freeze, population/bars/predictions/mutations
     frozen verbatim §81, ONE policy change: sticky qualification
     §82.3) owner-signed-off AS DRAFTED and FROZEN 2026-10-21.
     Build → smoke → 3-seed run → land in house order (ledger
     `g2_beds.DOC1R`).** The web-streams bed follows documents,
    each its own pre-registration. Benchmark-labelled throughout,
    never a comparative score (§3 honesty rules).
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
3. **LATER lane** (AGI_CHECKLIST ▸): general agency cards G1, G3, G4,
   G5 — open-world comprehension, raw-corpus learning, Rust runtime,
   old-benchmark reconciliation. **G4 (Rust) is unchanged by the exit
   ruling** — candidate B was not taken, so the port does not become
   top of NEXT and the five suites are not re-scoped as an acceptance
   battery.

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
frozen law-changing trading replay at wrong 0** (8/8 bars, 9/9
predictions, 3 seeds, 1237.1 s; segments re-qualify at t 500–506 with
every switch refusing first; four pre-verdict runner repairs disclosed
§80.8; ledger `g2_beds.TR1`)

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
  (B) was NOT taken** — G4 (Rust) stays in LATER, the five suites are
  not re-scoped as an acceptance battery, and no G2/G3 re-scoping
  happened.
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
- **G2-DOC (§81) — FROZEN, then FAILED AS MEASURED 2026-10-21,
  PARKED as a dual record.** Outcome §81.9: 7/8 bars + 8/9 predictions
  on 3 seeds (wrong 0 everywhere, DOC-6 cert_ok FAIL on seed 3 only —
  battery refusals all correct, cert_ok FALSE on an uncertified
  wave-0 close state); ledger `g2_beds.DOC1` PASS=false. **Owner
  ruling 2026-10-21: dual record + re-register — the FAIL is never
  re-graded; §82 G2-DOC-R was drafted and owner-signed-off AS DRAFTED
  the same day — FROZEN 2026-10-21, no longer parked (runner
  `experiments/doc1r_stream.py` named + absent at freeze, ledger
  `g2_beds.DOC1R` reserved).** Seven pre-gate runner repairs
  are disclosed in §81.8 (house law 5).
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
