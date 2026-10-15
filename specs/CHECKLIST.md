# CHECKLIST — consolidated task tracker

Created **2026-10-15** at the user's request. This is a **tracking view**; the
source of truth stays with each spec (`PLAN.md` §7, `clay.md` §2/§5/§6,
`handoff.md` §3). Regenerate the open sets with
`grep -n "^- \[ \] " specs/PLAN.md specs/clay.md`.

Status classes:

- **DONE — ticked**: finished, evidence verified, `[x]` marked
- **OPEN**: real pending work
- **DEFERRED by ruling**: needs a user ruling to reopen
- **UNTICKED BY RULE**: measured FAIL/RECORD rows — never tick

---

## 1. DONE — were finished but left `[ ]`; marked `[x]` on 2026-10-15

| Row | Closed by | Evidence |
|---|---|---|
| PLAN §7 "Three-clay driver: math/code + the bridge domain" | gate X2 (2026-10-14) | ledger `goal_gates.X2`, clay.md §6.6 X2 box, derivation §33 — 45/45 three-clay exact, unbridged refused at the seam with 0 MCLay cues; mode B refuted and recorded, mode A load-bearing |
| PLAN §7 "Negative literals" | gates X4 → X7 → X10 | ledger `goal_gates.X4/X7/X10` — sign-in-address closed the silent-wrong risk (21/21 + 21/21 mutations), depth × operator crossed, signed store landed with the spine saving back |
| PLAN §7 "The revocation path (§3.3 step 7)" | gate X6 (2026-10-14) | ledger `goal_gates.X6`, clay §6.6 box, derivation §37 — four barred claims C1–C4 |
| PLAN §7 "DCT harvest / SEAL path" | gate X5 (2026-10-14) | ledger `goal_gates.X5` (entry repaired 2026-10-15), clay §6.6 box, derivation §36 |
| PLAN §7 "Reconcile the three legacy goal-trace rows" | this pass (2026-10-15) | G5/G6/G7 boxes below now carry their evidence |
| clay.md §2 G5 box | moved to `derivation.md` D1 | R1 caps 400/400/500 (p=2) and 300/300/300 (p=3); M0 330 pairs = 4.85× vs the 3× bar |
| clay.md §2 G6 box | **duplicate of C0–C2** | ledger `goal_gates.{C0,C1,C2}` all PASS — similarity ≥5× (C0), corruption findability (C1), misspelled-headword fuzzy lookup 0 wrong/500 (C2) |
| clay.md §2 G7 box | moved: W0 + TRAINING G-R0/G-R4 | W0 dictionary 800/800 exact per seed (clay §6.5 box ticked, `substrate_gates.W0`) |
| PLAN §7 "Recursive recall's two measured properties" | gate X12 (2026-10-15) | ledger `goal_gates.X12`, clay §6.6 box, derivation §45 — claim bar held on **all 3 seeds at both frozen cells** (dag-64 7/5/5 reads vs control 305/349/351; HIGH scale-3 87/87/87 vs 444/448/434); end-to-end HIGH 266/268/266 vs EMPTY 654/658/644, LOW honestly no-win (785 vs 681); control 0 hits |
| PLAN §7 "X13 — cross-clay at depth" | gate X13 (2026-10-15) | ledger `goal_gates.X13`, clay §6.6 box, derivation §46 — all 9 bars, claim bar held on 2/3 seeds at (64, LEFT) (642.3 vs 687.3 ms, reads 156 → 139; 353.3 vs 654.6, 176 → 92; seed-3 loss published), anchor bit-matches X3's rows on status/cause/reads/recalls/min_z at all 18 (cell × seed) points; attempt-1 FAIL (3 runner defects) preserved and disclosed in §46.7 |
| PLAN §7 "X14 — comprehension front-end" | gate X14 (2026-10-15) | ledger `goal_gates.X14`, clay §6.6 box, derivation §47.8, commit `2efb5ed` — **450/450 comprehensions + 1,800/1,800 QA exact, wrong 0, min z 6.696–7.036, all nine bars green, gate-running mutation flips**; goal.md's 2026-10-15 amendment records the north-star (rival/beat LLMs axis by axis) with comprehension as the first named unlock — **now measured on the closed template** |
| PLAN §7 "The coding clay (X15)" | gate X15 (2026-10-15) | ledger `goal_gates.X15`, clay §6.6 box, derivation §48.7, commit `d1a40e7` — HD_MOE's CODE_LADDER C0–C4 gold shapes ported through this repo's drivers (their engines not imported); **wrong 0, G0 40/40 kinds + case law, G1 88/88 forms and classes, G2 balance 120/120 executed, G3 21/21 env traces, G4 detect/classify/locate 1.000 with 0 clean false positives, seam + bit-identical restore, vacuity 0 FA, min z 20.556–20.731, all nine bars green, and the gate-running kind-binding mutation FLIPS** — kind is load-bearing |
| handoff §3 "Revocation on a real error stream" → **gate X16** | gate X16 (2026-10-15) | ledger `goal_gates.X16`, clay §6.6 box, derivation §49.12 — closes X6's first honesty bullet; **all eight bars, wrong 0 in both barred arms, the explicit-address control 300/300 per seed proving the knowledge is present and only the activation fails, error coverage 300/300 both policies**; the headline: REVOKE refuses **300/300** correct-sense queries (all policy-caused, zero clay reads) vs SCOPE's **0/0/2** — revocation stops the wrong answer by destroying the concept; the frozen decision rule fires **`TIE`** on all three seeds because the axes disagree (SCOPE wins collateral, REVOKE wins cost 2,424 vs 3,886) and neither wins both; every X6 safety invariant holds on real errors; the policy-bypass mutation flips to 298/298/296 wrongs |

Earlier same-day ticks for context: PLAN §7 X10 (commit `24879f0`), X11
(commit `42725a7`), X12 (pre-reg `b96fa78`, amendment `c703549`, runner
`9753b24`, fix `408e913`, landing commit) and X13 (pre-reg `854ee7c`,
pre-runner amendment `8b248df`, runner, fix, landing commit); clay.md §6.6
X11/X12/X13 boxes; handoff rows X10/X11/X12/X13; then **X14** (pre-reg
`a3c6ea1`, runner, landing `2efb5ed`, narrative fix `3fe3da2`) and **X15**
(pre-reg `2152de7`, runner, landing `d1a40e7`).

**Correction recorded in the same pass:** the docs-only row claimed the G6
matching measurements were in "ledger `goal_gates.G6`" — that key is the
STORAGE-accounting gate (goal 11); the matching measurements are C0–C2.
Mis-cite corrected in the row's closure note and in the clay.md G6 box.

## 2. OPEN — real pending work

> **THE NEXT TASK (as of the X16 landing, 2026-10-15).** Every named gate has
> now run and landed. **TWO items remain open**, and neither needs a new gate to
> be *created* first:
>
> 1. **Clay-side multiplication or division** — docs only, no experiment: write
>    the ARGUMENT that mode B is refuted for multiplication too. Mode B is
>    already refuted for addition because the sum vector contains its operands;
>    multiplication is **not a per-position operation**, so nothing in this
>    substrate routes it. The sharp form to write is **ROUTED vs DERIVED** — the
>    clay can express a product only as a difference-of-squares recipe over a
>    doubled axis (`s = b^(a+b)`, `d = b^(a−b)`, `a·b = (c1² − c2²)/16`, the
>    archived KGM/HA-4b construction), never as a single routed operation,
>    because elementwise bind superposes into SUMS. **Restate it in this repo's
>    terms (torchHD bind, `Clay`'s int16 counters) — do not cite it as a
>    result**: the construction comes from reference material, not source of
>    truth (handoff §2). Supporting measurements already landed and should be
>    cited rather than re-run: X7 (mul exact through 64 under the W=64 store
>    cap; fdiv 24/24 zero-divisor refusals), X8 (depth beyond 64), X11 (the math
>    remainder incl. its pole/zero-divisor refusals).
> 2. **Cross-clay derivation** — conditional: fires only IF the topology ever
>    needs rules separated from their facts (§32.1 co-location ruling). Do not
>    open it speculatively; it is a P1-style gate, not a cleanup task.
>
> **The parked benchmark phase (§3) is now one ruling away.** Its condition —
> "runs ONLY after every other deliverable closes" — is met apart from the two
> docs-level items above, neither of which is a gate. Un-parking needs a **user
> ruling**; harness task **BM-0.2** is the first unit of work when it does (per
> `specs/BENCHMARK.md`, frozen before any of these closed).

| Task | Where | What would close it |
|---|---|---|
| **1. Clay-side multiplication or division** | PLAN §7 | the ARGUMENT, sharp form ROUTED vs DERIVED — docs, not an experiment; X7/X8/X11 numbers cited, not re-run |
| Cross-clay derivation | PLAN §7 | a P1-style gate IF the topology ever needs rules separated from their facts (§32.1 co-location ruling) |

## 3. DEFERRED by user ruling — do not reopen without a ruling

| Task | Where | Ruling |
|---|---|---|
| D expansion (D = 131k/262k+) | PLAN §7 | **RULED 2026-10-14 (user): stays DEFERRED, explicitly NOT re-registered.** D0 stands FAIL as measured (capacity miss, wrong 0 everywhere); goal.md falsification 1 is the live constraint, not dimensionality |
| Track B / cue-driven reshaping | PLAN §7 | not being done; reasons PLAN §5, redesign sketch derivation §4 |
| The benchmark phase (BM-0..BM-E) | PLAN §7 + `specs/BENCHMARK.md` | **RULED 2026-10-15 (user): runs ONLY after every other deliverable closes.** Plan frozen first (KGM methodology reused, refusal suite + HD_MOE corpus/ladder shapes ported, GSM8K-class suites deliberately out — no generation path); harness BM-0.2 is the first task when this row unblocks. **Status note 2026-10-15 (X15 landing):** every named gate has landed; what remains is §2's three items (one experiment, one argument, one conditional gate) — un-parking needs a **user ruling** |

## 4. UNTICKED BY RULE — measured FAIL/RECORD rows (never tick these)

| Row | Status |
|---|---|
| clay.md §5.4 "Hash-shard 200 shapes across 2 files at 2 × 128 KB" | RECORD at z 6.5 (184/182/187 of 200, wrong 0); clean 200/200 at z 5.0; the frozen rule keeps the box unticked |
| clay.md §6.4 S0 8-shard original | FAIL as measured (743/746/745 of 800 at 6.5, load wall, wrong 0); superseded by the 16-shard revision, whose box IS ticked |
| clay.md §6.4 B0 block-code sparsity | FAIL as measured (cap dense 75 → block 50, ratio 0.667 vs the 1.3× bar); scheme dropped per the box's own instruction |
| clay.md §6.4 D0 scale with D | FAIL as measured (seed-2 miss on the 131k bar; wrong 0 at all 39 grid points) |
| PLAN §7 "`clay.md` D0/B0 boxes remain unticked as measured" | standing marker so nobody re-opens them — not a task |
| G-R2 / G-R3 / G-R6 (TRAINING) | FAIL as measured, records preserved; recalibration only via a future pre-registration |
| SYN first run (vacuity half) | FAIL_as_pre_registered preserved; passed on the re-run under the pre-registered bar amendment (user per §14) |
| X2 mode B ("the clay computes") | REFUTED on this substrate — the load-bearing result of §33, recorded not softened |
| G5 ratio sub-bar (goal 7 selective forgetting) | FAIL 0.307–0.309 vs ≤ 0.10 preserved; row CLOSED on §7's alternative clause (dual record) |

## 5. Standing conventions (handoff §5 / PLAN housekeeping)

- **Landing order (§5 rule 8):** `results/results.json` → clay.md tick →
  PLAN §7 → derivation outcome row → handoff row → sqac teach → commit
  (no footer).
- A box ticks only on a **full-population PASS**; a sampled check never
  closes a gate ("Never tick a box on a sampled result alone", clay.md §6).
- FAIL-as-measured rows are never re-graded after data; a change goes through
  a NEW pre-registration, and bars move only by user ruling (§14).
- Check `git status` for untracked runners before recording a number.
