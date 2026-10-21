# AGI_HANDOFF — read this first in a new session (written 2026-10-19; refreshed 2026-10-21, post-B1-exit)

Project: **an AGI that doesn't consume bytes to learn — shapes represent
knowledge, and the decision-solution loop runs end to end.**
think → decide → act → debug/solve → repeat → complete.

This replaces the archived `handoff.md`. It is the briefing for the next
task; the board is `AGI_CHECKLIST.md`; the facts are `AGI_FINDINGS.md`.

---

## 1. Retrieval procedure (in order)

1. Read `specs/AGI_CHECKLIST.md` — the source of truth. Pick up the
   top card of NEXT (currently **G2-TR: the trading-replay test bed** —
   opened by the owner's B1 exit ruling 2026-10-21; B1 is CLOSED, the
   calibration profile is the main profile).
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
.sqac/project.sqac  project memory, 228 entries
```

| Interpreter | `.venv\Scripts\python.exe` (py 3.11.9, torch 2.14.1+cu130, GPU RTX 3050 Ti) |
|---|---|

## 3. The next task delegations (in order)

1. **G2-TR — the trading-replay test bed** (board card G2-TR, opened
   2026-10-21 by the owner's B1 exit ruling: *implement the calibrations
   as the main profile*). G2's FIRST bed and the HARDEST environment —
   adversarial + streaming. **GAP-10 applies as to every gate: write
   §80 (population + bars + predictions + mutations) BEFORE any runner
   exists; the runner is named and ABSENT at that freeze.** The bed
   must exercise the landed loop (think→decide→act→debug→repeat→
   complete) against a frozen replay population at wrong 0, with the
   certificate and the §8.4 posture never bending (X32's limitation
   enforced) and refusals escalating and RESOLVING, never dead-ending.
   Benchmark-labelled, never a comparative score (§3 honesty rules).
   Then: owner sign-off on the frozen §80 → build the runner → smoke →
   3-seed run → land in house order (ledger → tick → sqac teach →
   footer-free commit). Documents and web streams follow the trading
   bed, each its own pre-registration.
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
PROFILE.**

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
- **The G2-TR pre-registration (§80) — FROZEN 2026-10-21, owner
  signed off AS DRAFTED (no text changes). Bars TR-1..TR-8,
  predictions P1..P9, mutations (a)(b)(c) are locked; the runner build
  is authorized.** Population (645 cells/seed: 600 in-scope over 4
  planted-law segments + 45 injected out-of-scope/spoof; held-out 500;
  probes 10; spoof-strength bias ladder); runner
  `experiments/tr1_replay.py` named and ABSENT at the freeze (verified
  2026-10-21; frozen section committed to git BEFORE the runner exists
  — the GAP-10 record); ledger key `g2_beds.TR1` reserved; scope
  vehicle: CERTIFIED += `tr1` (24→25) with `tr_spoof` never-certified,
  both edits land WITH the runner (§58.7). Then: smoke → 3-seed run →
  land in house order.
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
