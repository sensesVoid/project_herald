# AGI_HANDOFF — read this first in a new session (written 2026-10-19)

Project: **an AGI that doesn't consume bytes to learn — shapes represent
knowledge, and the decision-solution loop runs end to end.**
think → decide → act → debug/solve → repeat → complete.

This replaces the archived `handoff.md`. It is the briefing for the next
task; the board is `AGI_CHECKLIST.md`; the facts are `AGI_FINDINGS.md`.

---

## 1. Retrieval procedure (in order)

1. Read `specs/AGI_CHECKLIST.md` — the source of truth. Pick up the
   top card of NOW (currently **N1: NTWD-1 pre-registration**).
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
.sqac/project.sqac  project memory, 200 entries
```

| Interpreter | `.venv\Scripts\python.exe` (py 3.11.9, torch 2.14.1+cu130, GPU RTX 3050 Ti) |
|---|---|

## 3. The next task delegations (in order)

1. **N1 — draft `derivation.md` §66: NTWD-1 pre-registration.** The
   atomic act of the loop: per-position candidate scoring by measured
   margin (min z), winner ≥ 5.0 emits, else refuse → escalate. Bars
   frozen BEFORE any runner exists (GAP-10): slot-level exact-or-refuse
   on frozen candidate sets; unit-level structural refusal (P0 law — a
   failed slot refuses the whole unit); escalation resolves 100% of
   refusals; digest H0 at session end; wrong 0 end-to-end; the decide
   certificate mapping frozen (min_z ≥ 6.5 for clay-decode decisions,
   WiRULE-v2 coverage certificate where a family classifier applies,
   both fail-closed to escalate per §8.4 ruling); a gate-running
   mutation that flips. §62.3-style pre-data predictions published
   beside outcomes. **Deliverable: the section written, bars frozen,
   runner `experiments/ntwd.py` named and ABSENT, owner sign-off.**
2. **N2 — build `experiments/ntwd.py`** against the frozen §66 bars;
   smoke first (mutation flips), then 3-seed run; landing order:
   ledger → sqac teach → footer-free commit.
3. **L1/L2 (LOOP-1/LOOP-2) pre-registrations** follow N2 — the loop
   driver and the learning-closure experiment (the decisive one). See
   AGI_CHECKLIST NEXT lane for their bar sketches.
4. **B1** — AGI_BENCHMARK v1 suites run once L2 lands (spec frozen in
   `AGI_BENCHMARK.md`).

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
