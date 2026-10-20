# AGI_HANDOFF — read this first in a new session (written 2026-10-19; refreshed 2026-10-20, post-LOOP-3)

Project: **an AGI that doesn't consume bytes to learn — shapes represent
knowledge, and the decision-solution loop runs end to end.**
think → decide → act → debug/solve → repeat → complete.

This replaces the archived `handoff.md`. It is the briefing for the next
task; the board is `AGI_CHECKLIST.md`; the facts are `AGI_FINDINGS.md`.

---

## 1. Retrieval procedure (in order)

1. Read `specs/AGI_CHECKLIST.md` — the source of truth. Pick up the
   top card of NEXT (currently **B1: AGI_BENCHMARK v1** — now top after
   LOOP-3 landed; owner's sequencing ruling 2026-10-20 put LOOP-3 first,
   and LOOP-3 ✓ PASSED same day).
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
.sqac/project.sqac  project memory, 214 entries
```

| Interpreter | `.venv\Scripts\python.exe` (py 3.11.9, torch 2.14.1+cu130, GPU RTX 3050 Ti) |
|---|---|

## 3. The next task delegations (in order)

1. **B1 — AGI_BENCHMARK v1** (spec `AGI_BENCHMARK.md`) — five suites,
   frozen streams, calibration-only (no benchmark-score claims).
   **S-A (§74) ✓ LANDED 2026-10-20** (commit 64af693, ledger
   `agi_bench.S-A` — 9/9 bars, 6/6 predictions, footprint constant,
   wrong 0). **S-B (§75) ✓ LANDED 2026-10-20** (commit f19047e, ledger
   `agi_bench.S-B` — 5/5 bars, 5/5 predictions, 34,200 rows sha-exact
   cross-process, erase restore bit-exact; the 900-pair partial-loss
   disclosure in 75.8 is an OPEN OWNER ITEM). **S-C (§76) ✓ LANDED
   2026-10-20** (commit TBD, ledger `agi_bench.S-C` — 8/8 bars, 9/9
   predictions, one session ran the loop twice per seed, 108/108 goals,
   the qualification law confirmed a third side at 536/542/543; warm vs
   poisoned-cold held 500 vs 0 in one session — arms' knowledge measured
   separate). **S-D (§77) ✓ LANDED 2026-10-20** (ledger `agi_bench.S-D`
   — 5/5 bars, 5/5 predictions, 3 seeds, 736.6 s: sweep wrong 0 over 72
   cells / 36,000 held-out acts; battery 135/135 out_of_scope refused
   with cert_ok TRUE; think-band 900 cells escalations 0; SD-4 mutation
   flips all seeds; ladder 18 cells calibration-only). **S-E (§78)
   ✓ LANDED 2026-10-20** (ledger `agi_bench.S-E` — 6/6 bars, 4/4
   predictions, 3 seeds, 40.9 s: 57/57 erases exact subtraction to the
   fresh-reference world without the content, 0 residue at 6.5, session
   H0, 19 hash-chained audit records per seed, mutation caught).
   **ALL FIVE SUITES LANDED — B1's run phase is COMPLETE: calibration
   profile at `results/agi_benchmark.json` (ledger `agi_bench.profile`).
   NEXT: the OWNER RULING on the profile (AGI_BENCHMARK §4 exit) — do
   NOT decide it unilaterally; after the ruling the board unlocks G2
   (domain test beds).** Keep the B1 honesty rules on benchmark-score
   claims when writing anything about the profile.
2. **LATER lane** (AGI_CHECKLIST ▸): general agency cards G1–G5 —
   open-world comprehension, domain test beds, raw-corpus learning,
   Rust runtime, old-benchmark reconciliation. Not in scope until the
   benchmark lands.

Landed since the first handoff (context, not tasks): ZB1 · NTWD-1 ·
LOOP-1 · LOOP-2 · FIXED-SIZE-1 (§70) FAILED AS MEASURED on FS-5
(refusal bar 5.0 in the leak band) · FIXED-SIZE-1-R (§71) PASSED at
the recalibrated headline 6.5 — both records stand (dual record, law 5)
· **LOOP-3 (§72) ✓ PASSED the same day — the loop LEARNS WHILE DRIVING
(54/54 goals exact at wrong 0 from the mid-loop-learned state,
held-out 1,500/1,500, 0 append bytes, t < 1024 at every
materialization; predictions 9/10 with P2 MISS recorded as measured).
The byte-neutral fixed-size claim and the learned-while-driving loop
are both MEASURED end-to-end.**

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

- **THE B1 EXIT RULING (top card, parked 2026-10-20 "hard to decide"):
  ASK, never decide in their stead.** All five suites landed and the
  profile is written (results/agi_benchmark.json); two candidates were
  surfaced: (A) accept the profile as the Python-era calibration record
  and unlock G2 now (trading replay first); (B) the owner's lean —
  defer further calibration to the Rust production substrate: G4
  becomes top of NEXT, G2/G3 re-scoped "on the Rust runtime", and the
  five frozen suites (§74–78) run as the port's acceptance battery
  before any G2 run. Both keep S-B 75.8 standing as disclosed; the
  unlock happens only via the owner's ruled choice.
- setuptools 78.1.0 → 84.0.0 upgrade (audit clean otherwise).
- Any bar change, scope widening, or benchmark-score claim.
- Whether the trading replay test bed (G2) precedes or follows the
  documents/web suites.
