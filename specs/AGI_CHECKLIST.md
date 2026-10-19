# AGI_CHECKLIST — THE source of truth (kanban)

**Position (owner, 2026-10-19):** *an AGI that doesn't consume bytes to
learn — it uses shapes to represent knowledge and follows the loop end
to end:* think → decide → act → debug/solve → repeat → complete. The
unit of progress is a **validated decision**, never an emitted token.

This board replaces every prior tracker (PLAN.md, CHECKLIST.md — both
archived). If a task is not on this board, it does not exist. Facts live
in `AGI_FINDINGS.md`; the next-task briefing lives in `AGI_HANDOFF.md`;
the model's own calibration lives in `AGI_BENCHMARK.md`.

**Board rules:** a card moves DONE only with (a) its ledger/artifact,
(b) wrong 0 or a published FAIL-as-measured, (c) sqac teach, (d) a
footer-free commit. Bars freeze before runners (GAP-10). Anything needing
an owner ruling blocks in NOW with the question stated on the card.

---

## ◉ NOW — the atom

| # | card | state | done when |
|---|---|---|---|
| **N0** | **ZERO-BYTE-1 — prove the 0-byte wiring before NTWD** (owner order 2026-10-19): WiRULE-clay wiring learns at 0 appended bytes — sandbox byte-snapshots, store-path mutation counterfactual. Pre-registered `AGI_DERIVATION.md` §66 | **DONE 2026-10-19 ✓ PASS** — all 7 bars, 3 seeds, 16.8 s: sandbox byte-identical at rest after every cycle (1→1 files, 0 append bytes across 3,000 learned items), acc@1000 1.0000 wrong 0, mutation arm grew exactly 132×9 B (counter detects growth). `experiments/zb1_zero_byte.py`, `results/zb1_zero_byte.json`, ledger `goal_gates.ZB1` (7/7 predictions HIT) | closed |
| **N1** | **NTWD-1 pre-registration** (AGI_DERIVATION §67): Next-Token Weighted Decision | **DONE 2026-10-19** — §67 frozen pre-runner, bars + predictions + mutations; N-5 H0 wording clarified pre-run | closed via N2 |
| **N2** | **NTWD-1 runner** (`experiments/ntwd.py`) + smoke + 3-seed run + landing order | **DONE 2026-10-19 ✓ PASS** — all 7 bars, 3 seeds, 10.5 s: F1 150/150 exact at margin ≥ 5.0, F2/F3 120/120 refused whole, escalation 1.000 (0 first-stage misses), **0 append bytes per decision** (450 probes all erased, digest + sandbox intact), wrong 0, both mutations flip (20 forced wrongs / digest moved), median 24.43 ms/position. Ledger `goal_gates.NTWD1`, 7/7 predictions HIT | closed |

## ▶ NEXT — the loop

| # | card | state | done when |
|---|---|---|---|
| **L1** | **LOOP-1 pre-registration + runner**: the driver — one runtime runs think→decide→act→debug→repeat→complete on a frozen task suite, human only as escalation endpoint. Bars: goals completed at wrong 0; every refusal resolves (no dead ends); session digest H0 at completion; §8.4 posture enforced end-to-end; 0 cue-namespace violations | **DONE 2026-10-19 ✓ PASS** — all 8 bars, 3 seeds, 12.7 s: 54/54 goals exact (act-authorized + fresh re-decode validated), **9/9 backtracks restored bit-identical then answered exact, 0 dead ends**, session H0 + leak probes refuse, 30/30 out-of-scope refused (posture end-to-end), 0 ns violations, **0 append bytes per goal**, both mutations flip. §68 frozen pre-runner + 2 amendments logged; ledger `goal_gates.LOOP1`, 8/8 predictions HIT | closed |
| **L2** | **LOOP-2 pre-registration + runner — THE decisive experiment**: learning closure. Full cycle encounter→discover (X18 retrieve-and-cite / discovery-on-refusal)→validate→learn (WiRULE update + harvest, 0 bytes at rest)→re-encounter→**generalize on held-out distributions** at wrong 0. Falsifies the thesis if generalization requires wrongs on the way | blocked by L1 | gate landed; result published whatever it says |
| **L3** | **FIXED-SIZE-1 pre-registration + runner — the byte problem, composed** (mechanism ruling, owner 2026-10-19: *WiRULE learns to IDENTIFY the right shape — fixed-size counter state; the clay REMEMBERS HOW TO BECOME the shape — seeded regeneration; learning appends 0 bytes at EVERY layer; only the whole system has a byte size*). The claim no single gate has ever measured: **the WHOLE system learns continuously and total disk footprint NEVER increases — byte-neutral BY CONSTRUCTION, not by eviction budget.** The bar is structural: **no append path may exist for a learned item** (names/signatures derived from generators per D4 — 0 stored address strings; WiRULE state fixed per rule; clay recipes regenerated, never stored expanded). The X17-5 12 B/item registry figure is a **design target to ELIMINATE, not a budget to accommodate**; eviction (A5-exact) exists for capacity churn, never to pay for growth. Frozen disk budget (clay + registry + vocabulary + signatures); learn→evict→relearn stream; bars: append-bytes per learned item **0**; max footprint over the whole run ≤ frozen budget AND non-increasing; retained recall exact after every eviction wave; evicted items 0-residue refuse; substrate shapes at rest 0; wrong 0. Per-component evidence exists (D4-2 flat 8.125 B/entry, X17-2 zero clay bytes, X19 63/64 window) — this gate measures the composition, which is the actual AGI claim | blocked by N2 (mechanism: WiRULE + decide_stage + exact erase all landed) | ledger `goal_gates.FIXED1`; result published whatever it says — a FAIL means the fixed-size claim is falsified, not retuned |
| **B1** | **AGI_BENCHMARK v1 runs** (spec `AGI_BENCHMARK.md`): the model calibrates ITSELF — five suites, frozen streams, published wrong-0/refusal-economics/**shape-count learning-cost**/unlearning/adversarial axes | blocked by L2 and L3 | calibration report in results/, no benchmark-score claims (§ honesty) |

## ▸ LATER — general agency

| # | card | notes |
|---|---|---|
| **G1** | Open-world comprehension (Gap 3) | dictionary-scale lexicon; refuse-driven discovery is the growth mechanism, never free generation; needs its own pre-registration |
| **G2** | Domain test beds as task suites | trading replay (adversarial/streaming — hardest environment), documents, web streams; each a pre-registration; benchmark-labelled until the exit condition |
| **G3** | Knowledge breadth: agent LEARNS a corpus raw | registry was built by construction (WordNet loaders); nothing has learned from raw experience yet — G2/L2 feed this |
| **G4** | Rust target runtime | post-PoC only (D2 ruling); Python proves, Rust ships |
| **G5** | Old-benchmark reconciliation | archived BENCHMARK.md (HD_MOE/KGM-ported) subsumed by AGI_BENCHMARK or explicitly closed by owner |

## ✔ DONE — the floor everything stands on (never re-run)

- **Substrate (clay):** T0–T7, K0, E0–E3, S0(16), W0, G1–G8, C0–C2 —
  wrong 0 throughout; cap 75@z6.5; 10⁶ @ 57 ms; exact undo/erase.
  Criterion 5 (sparsity) FAIL as measured, kept unsoftened.
- **Derivation:** R0–R4, M0–M2 (+onset diag), D4-0/1/2, C3, P0/P1, L0,
  M3/M3R, X0–X19, S1/S2, SYN (T-5) — all landed; X2 mode B refuted
  (the clay orchestrates, the kernel computes).
- **Learning series:** X20–X27 FAIL as measured (wrong 0 held,
  generalization never did); **X28 WiRULE PASS 1.0000/0 wrong**;
  X29/X30 boundary mapped (16/16 predictions); **X31 WiRULE-v2 PASS —
  hole closed, 17/17**; **X32 stress PASS — breach families named,
  boundary bracketed**; bias crossings pinned (or3 (0.79,0.81],
  maj23 noisy band (0.64,0.68]).
- **Rulings on the record:** fail-safe per-stage (act fail-closed /
  think fail-open), WiRULE-v2 adopted as decide-stage machinery,
  VOTE-W superseded, cross-clay derivation census-closed, D expansion
  deferred, benchmark un-parked then superseded by this board's B1.
- **Machinery:** `decide_stage.py` wired + smoke 11/11 (committed
  `ea40027`); X21–X32 wave committed `ca187be`; cartridge 203 entries;
  dependency audit clean except setuptools (upgrade pending owner go).
- **AGI-era gates:** **ZB1 ZERO-BYTE-1 ✓ PASS 2026-10-19** (§66) — the
  landed WiRULE-clay wiring learns at **0 appended bytes** (sandbox
  byte-identical, 3,000 items, acc@1000 1.0000, wrong 0, mutation
  counterfactual 132×9 B detected); the structural 0-byte claim is
  MEASURED, FINDINGS law 13 mechanism addendum vindicated.
