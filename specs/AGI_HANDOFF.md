# AGI_HANDOFF — read this first in a new session (written 2026-10-19; refreshed 2026-10-20)

Project: **an AGI that doesn't consume bytes to learn — shapes represent
knowledge, and the decision-solution loop runs end to end.**
think → decide → act → debug/solve → repeat → complete.

This replaces the archived `handoff.md`. It is the briefing for the next
task; the board is `AGI_CHECKLIST.md`; the facts are `AGI_FINDINGS.md`.

---

## 1. Retrieval procedure (in order)

1. Read `specs/AGI_CHECKLIST.md` — the source of truth. Pick up the
   top card of NOW (currently **L4: LOOP-3 pre-registration**, §72 —
   awaiting owner sign-off; `experiments/loop3.py` named and ABSENT).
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

1. **L4 — LOOP-3, owner sign-off then build.** §72 is FROZEN (2026-10-20,
   before `experiments/loop3.py` existed). The gate: LOOP-1's driver
   runtime composed with LOOP-2's learning closure — the loop LEARNS
   while driving (refuse → discover → validate → learn at 0 appended
   bytes, then uses the fresh knowledge to complete composed multi-step
   goals). Bars L3-1..L3-9, predictions P1..P10, mutations (a) flipped
   learn (b) discovery-skip (c) posture bypass — all frozen in §72.
   **Deliverable: owner sign-off, then `experiments/loop3.py` built
   against the frozen bars, smoke (3 mutations flip), 3-seed run,
   landing order ledger `goal_gates.LOOP3` → tick → sqac teach →
   footer-free commit.** Owner ruled this gate runs before B1.
2. **B1 — AGI_BENCHMARK v1** (spec `AGI_BENCHMARK.md`) — five suites,
   frozen streams, calibration-only (no benchmark-score claims).
   Sequenced AFTER LOOP-3 by the 2026-10-20 owner ruling.
3. **LATER lane** (AGI_CHECKLIST ▸): general agency cards G1–G5 —
   open-world comprehension, domain test beds, raw-corpus learning,
   Rust runtime, old-benchmark reconciliation. Not in scope until the
   loop + benchmark land.

Landed since the first handoff (context, not tasks): ZB1 · NTWD-1 ·
LOOP-1 · LOOP-2 · FIXED-SIZE-1 (§70) FAILED AS MEASURED on FS-5
(refusal bar 5.0 in the leak band) · FIXED-SIZE-1-R (§71) PASSED at
the recalibrated headline 6.5 — both records stand (dual record, law 5).
The byte-neutral fixed-size claim is now MEASURED end-to-end.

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

- setuptools 78.1.0 → 84.0.0 upgrade (audit clean otherwise).
- Any bar change, scope widening, or benchmark-score claim.
- Whether the trading replay test bed (G2) precedes or follows the
  documents/web suites.
