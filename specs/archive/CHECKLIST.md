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
| PLAN §7 "Clay-side multiplication or division" | this pass (2026-10-15), by ARGUMENT as the row itself specified | **ROUTED vs DERIVED**, closed from the primitive inventory rather than a new experiment: every clay operation is Θ(D) or Θ(D·n) and `bind` is elementwise, so it computes position-wise products of *vectors*, never a product of two *values* — that needs Θ(D²) cross terms (4.3 × 10⁹ at D = 65,536) that no existing primitive produces. Addition is the opposite case and is *routed* because `M += Σ role ⊙ filler` literally contains the summands (X2's mode-B refutation). Division is worse still: it needs an **inverse**, and the substrate's only inverse is `erase` inverting the same stored pair (T4) — a write's inverse, not an accumulation's. X7's own artifact self-declares the boundary (`width_rule.binds`: "the store only; emission is kernel-side"), and `x7_opdepth.py:366` is literally `return a * b` on decoded Python values — so X7/X11 prove the register's and the refusal discipline's exactness, **not** clay-side arithmetic. What would change the answer is a learned cross-term primitive, i.e. a substrate change, not a discoverable fact |
| handoff §3 / `clay.md` §5.2 **T5, T6, T7** (RAN 2026-10-15, all ✓ PASS 3 seeds — found untracked by the audit, then run) | `experiments/gates.py`, ledger `substrate_gates.T5/T6/T7` | **T5 forgetting**: 0 fields answering after 150 erase trials, 0/600 never-written keys accepted, noise ceiling 4.599/4.530/4.723 vs the reference 4.73 — **confirmation-only** (K0's 15,000 cycles and T3's unwritten probe are stronger). **T6 admission**: rollback bit-identical 3/3, the **16-key sample missed the bad write 3/3** while the full manifest caught it 3/3, 800/800 pairs — **the only one with new information**; §5.3 item 5 promoted from anecdote to gate. **T7 projection**: flat 26–27 instances of 23 fields vs pointer 159–165 of 4 → 6.0–6.1× (≥2× bar, reference 5.0×); ratio is arithmetic, the measured part is exactness at 6× the population and a third corroboration of the ~800-pair cap |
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

> **STATE (owner ruling 2026-10-15, second amendment).** Every named gate has
> run and landed — including the three that were defined-with-bars but never run
> (T5/T6/T7), and cross-clay derivation, closed by census. **The owner has since
> ruled that ALL axes are contested**, which re-opens the program deliberately:
> the generation and world-knowledge axes move from "not contested today" to
> contested, tool use (retrieve-and-cite internet) and self-learning join, and
> the representation change is **a comparison, not a replacement**. Two gates are
> **pre-registered with runners named and absent**:
>
> | gate | what | where | next step |
> |---|---|---|---|
> | **X17** | knowledge at scan vs at write, two arms, landed way as baseline | `derivation.md` §50 | **LANDED 2026-10-15 ✓ PASS 3 seeds** — arm A exact to K=64, breaks at K=128, 0 wrong; arm B exact 2,024/2,024 at every K, **0 clay bytes** at rest (digest bit-identical), 12.0 B/item of registry spec, ~2.2× query latency; generation-by-composition legal with 0 unvalidated emissions |
> | **X18** | internet retrieve-and-cite + dictionary admission proven by 3–5 independent sources | `derivation.md` §51 | **LANDED 2026-10-15 ✓ PASS 3 seeds** — retrieval writes **0 clay bytes**; 100% cited; **only 4 of 58 words admitted**, 54 refused (the real ambiguities: "cat"=Catalan vs the animal, "candle"=a video game, "chair"=an officer); mirrors detected and never counted as extra voices; offline 4/4 with 0 network calls; threshold bypass admits 46 vs 4 |
> | **X19** | two-tier policy: hot AT_WRITE window over a cold AT_SCAN tail | `derivation.md` §52 | **LANDED 2026-10-15 ✓ PASS 3 seeds** — promotion exactly on the second query (200/200), bounded window **63/64 resident, pairs 504 = window × 8, drift 0**; reads hot 200 / cold 1,201 per seed at **wrong 0**; **staleness bound 1 held** (revised spec evicted by its next query, answered from the NEW content, **0** superseded); accounting honest — **cold 0 clay bytes, hot 504 pairs ≤ T3's measured 600-pair cap**, clay fixed 131,072 B, registry 14,250 B; latency published per tier (hot 63–70 ms, cold 96–102 ms — neither X17 arm beaten, axis not claimed per §52.5); promotion-disabled mutation degrades hot latency on every seed; disclosed: the first run's `clay_bytes_hot` byte figure was a category error (1,032,192 B > the 131,072 B clay), repaired to pairs-within-cap and re-run PASS, no bar changed |
> **All three have now LANDED (X17, X18, X19 — 2026-10-15): nothing in this table is pending a build.**

>
> **The mul/div row closed by argument; the benchmark phase stays parked** and its
> amendment waits until a gate actually lands (`BENCHMARK.md` §6 is not loosened
> on the strength of a ruling).

| Task | Where | What would close it |
|---|---|---|
| **NL-1 natural language generation (PRE-REGISTERED, runner absent)** — `NL_CG_RG_PROPOSAL.md` sections 3–3.7: sentences/paragraphs/poems/books rule-bound; bars NL-1..NL-8 frozen 2026-10-16 (restructured pre-runner same day, §3.7 — policy/population/honest-outcome added, bar IDs unchanged), runner `experiments/nl1_nlg.py` named, artifacts `results/nl1_nlg.json` + smoke, ledger `goal_gates.NL1` | NL_CG_RG_PROPOSAL §3 | runner lands with smoke + 3-seed run; full landing order (PLAN housekeeping §5 rule 8) |
| **CG-2 code generation (PRE-REGISTERED, runner absent)** — `NL_CG_RG_PROPOSAL.md` sections 4–4.2 (bars CG-2-1..CG-2-8 frozen 2026-10-16; §4.1 re-stated to mirror NL-1's §3.1/§3.2/§3.7 structure so the code generation bar-linkage inherits the NL gate's references: round-trip law, compose-twice digest, rule-9 non-vacuity, discovery-on-refusal no-pre-emission, S2-8 multi-namespace cue reading). Runner `experiments/cg2_code_gen.py` named, artifacts `results/cg2_code_gen.json` + smoke, ledger `goal_gates.CG2` | NL_CG_RG_PROPOSAL §4 | runner lands with smoke + 3-seed run; full landing order (PLAN housekeeping §5 rule 8) |
| ~~S1 + S2 System-1 / System-2~~ — **LANDED 2026-10-16 ✓ PASS 3 seeds each** | `NL_CG_RG_PROPOSAL.md` §1–§2 | six / eight bars, wrong 0, ledger `goal_gates.S1` + `goal_gates.S2`; S2's run 0 (hardcoded-True bars) and run 1 (FAIL S2-2/S2-3, session-z decay in candidate evidence) both preserved in `.artifacts/` (dual record); next in §5's sequence is NL-1 |
| ~~Cross-clay derivation~~ — **CLOSED BY CENSUS 2026-10-15** | PLAN §7 | the trigger condition (a rule in a clay that does not hold its facts) has **0 instances** across every landed gate; re-opens only if a design needs it — the condition is written into the PLAN row |

## 3. DEFERRED by user ruling — do not reopen without a ruling

| Task | Where | Ruling |
|---|---|---|
| D expansion (D = 131k/262k+) | PLAN §7 | **RULED 2026-10-14 (user): stays DEFERRED, explicitly NOT re-registered.** D0 stands FAIL as measured (capacity miss, wrong 0 everywhere); goal.md falsification 1 is the live constraint, not dimensionality |
| Track B / cue-driven reshaping | PLAN §7 | not being done; reasons PLAN §5, redesign sketch derivation §4 |
| The benchmark phase (BM-0..BM-E) | PLAN §7 + `specs/BENCHMARK.md` | **RULED 2026-10-15 (user): runs ONLY after every other deliverable closes.** Plan frozen first (KGM methodology reused, refusal suite + HD_MOE corpus/ladder shapes ported, GSM8K-class suites deliberately out — no generation path); harness BM-0.2 is the first task when this row unblocks. **Status note 2026-10-15 (X15 landing):** every named gate has landed; what remains is §2's three items (one experiment, one argument, one conditional gate) — un-parking needs a **user ruling** |
>
> **RULING RECORDED 2026-10-16: UN-PARKED** (owner, in-session) — §2 is empty, so BENCHMARK.md's timing law holds; owner sequenced a **pre-bench first** (BENCHMARK.md §8: language coherence / sentence generation / facts explanation / math / coding, 5 items each, diagnostic + CALIBRATION, no bars), **then** BM-0.2. **PRE-BENCH RAN 2026-10-16 ✓ — 75/75 rows met, wrong 0 across 3 seeds** (`experiments/prebench.py`, `results/prebench.json`; smoke 25/25, 20.2 s; NO ledger entry by §8's nature rule; the det-law PROBE refused as expected 3/3). Disclosed: one post-run REPORTING repair — CO-5's detail dict keyed the spellings `if`/`If`, which PowerShell's case-insensitive JSON reader rejects as duplicate keys; re-keyed `if:KW`/`If:ID`, probe/expectation/grading untouched, run-1 preserved at `.artifacts/prebench_run1_casekeys.json`. **Next: BM-0.2.**

## 4. UNTICKED BY RULE — measured FAIL/RECORD rows (never tick these)

*Audited 2026-10-15 against `results/results.json`: this list now covers **all 11**
gate records whose pass-flag is false — B0, D0, G-R2, G-R3, G-R6, G5, X2, **G2,
K1, T2, T4** (the last four were missing and are added). The S0 row was checked
and is correct as written: it names the 8-shard ORIGINAL, whose 16-shard successor
passes (`substrate_gates.S0` PASS, 2,400/2,400 exact) and is ticked.*

| Row | Status |
|---|---|
| clay.md §5.4 "Hash-shard 200 shapes across 2 files at 2 × 128 KB" | RECORD at z 6.5 (184/182/187 of 200, wrong 0); clean 200/200 at z 5.0; the frozen rule keeps the box unticked |
| clay.md §6.4 S0 8-shard original | FAIL as measured (743/746/745 of 800 at 6.5, load wall, wrong 0); superseded by the 16-shard revision, whose box IS ticked |
| clay.md §6.4 B0 block-code sparsity | FAIL as measured (cap dense 75 → block 50, ratio 0.667 vs the 1.3× bar); scheme dropped per the box's own instruction |
| clay.md §6.4 D0 scale with D | FAIL as measured (seed-2 miss on the 131k bar; wrong 0 at all 39 grid points) |
| PLAN §7 "`clay.md` D0/B0 boxes remain unticked as measured" | standing marker so nobody re-opens them — not a task |
| G-R2 / G-R3 / G-R6 (TRAINING) | FAIL as measured, records preserved; recalibration only via a future pre-registration |
| G2 capacity curve (read-time top-K) | FAIL as measured — `smallest_passing_K: null`, `passing_K_at_every_load: []`; the 95%-retrieval / 1%-FP bar from goal.md §5 is never met at the operating load 100 at z 6.5, **wrong 0** everywhere. Ledger `goal_gates.G2`. (Note: the prose row in `handoff.md` §3 describes a *depth-chain* walk test — a different measurement than this ledger record; the two need reconciling.) |
| K1 margin trade-off (8 seeds) | FAIL on the strict same-cap clause — `caps_5.0` includes 125 on 6 of 8 seeds while `caps_5.5` never exceeds 100, so cap@5.5 ≥ cap@5.0 fails (seed 2: 125 → 75); **wrong@5.5 = 0**, `fa_5.5_total` = 1, noise ceiling 6.0453 (8 seeds). CLOSED on clay.md §6.4's documented-trade-off clause (dual record, §14 pattern) |
| T2 fresh process | dual record: exact 100/100 at the original bar z 5.0, but **98–100/100 at the current bar 5.5** (seed 1: 98 exact / 2 refused, fields at min_z 5.232; seeds 2–3 stay 100/100), **0 wrong everywhere**. The ledger keeps `PASS: false` because the record is measured at 5.5 |
| T4 exact undo | dual record: **150/150 at z 5.5**, **142/150 at the headline 6.5** — refusals only, **0 wrong**; diagnosed as a load effect (load 100 sits above T3's cap of 75), not an undo defect; repairs land to H0 and are never counted as success |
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
