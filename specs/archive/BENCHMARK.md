# BENCHMARK.md — the external evaluation phase (runs AFTER all deliverables)

Owner directive (2026-10-15): "Formulate a benchmark plan for this model.
Check if you can use the benchmark used by HD_MOE or KGM in
Grey_Alien/Project_SynthQuant. The benchmark shall be conducted after all
the deliverables are done. This is to finetune the model and see the
training opportunities that fits this model. Make it fast."

POSITION (inherited from KGM's `BENCHMARK_PLAN.md`, which this plan adapts
wholesale where the methodology transfers): benchmarks are not a
graduation ceremony — they are the MEASUREMENT INSTRUMENT for refinement.
Every suite below is chosen to produce a diagnosable signal (which
domain is weak, in which way), not a leaderboard number.

TIMING LAW: this phase fires ONLY when `specs/CHECKLIST.md` §2 is empty —
cross-clay derivation, revocation on a real error stream and the mul/div
docs argument all closed. No benchmark runs against a half-delivered
model; scores from a partial model are noise (KGM plan, HA-t2 lesson).
This document is written now, before any deliverable closed, so the plan
cannot be reshaped after the numbers exist.

WHAT "FINETUNE" MEANS HERE, precisely: this model has **no weights and no
gradient path** (mode A: the kernel computes, the clay orchestrates; mode
B is refuted, derivation §33). Training for this model is **WRITES**:
dictionary entries (W0), rule recipes (R0/L0/M0), harvest/tilt (X5/X9),
revocation + re-calibration (X6), z-bar recalibration (K1 discipline),
sharding (S0), codebook padding (§5.3 item 8). KGM's plan §3 point 3
states the same law for Grey: "Forge action: NOT gradient training; WRITE
the missing knowledge — learning is a write, not an epoch." Every suite
below maps its signal to one of these write actions. That mapping IS the
"training opportunities" the owner asked for.

---

## 1. Reuse verdict — what from HD_MOE / KGM transfers, and what does not

Checked 2026-10-15 against `Grey_Alien/Project_SynthQuant/HD_MOE` and
`Grey_Alien/_archive/kanervan_generative_model/docs/BENCHMARK_PLAN.md`.

| Asset | Verdict | Why |
|---|---|---|
| KGM plan METHODOLOGY (suites→signal→lever table, harness rules G1–G6, contamination scan, CALIBRATION label, score→diagnosis→write→re-run loop, ≤30 min CPU budget) | **REUSED WHOLESALE** | engine-agnostic; identical to this repo's own honesty laws (S2/GAP-10, rule 9, wrong 0) |
| KGM's Refusal-calibration suite (synthetic, labeled unknown set, adversarial near-misses) | **PORTED** (BM-A) | measures the exact-or-refuse envelope — this model's central claim; the gates already run vacuity probes, the benchmark formalizes them into precision/recall |
| KGM suite DATA (GSM8K/MMLU/HumanEval/TinyStories/ARC JSONLs) | **NOT USED as headline suites** | those suites measure GENERATION; this model emits exact values or refusals and has no synthesis path (KGM's own Grey scored "HumanEval 0% by design" for the same reason). Named unlock below (§6) |
| HD_MOE corpus (`HD_MOE/corpus/`, Gutenberg train 2.5 MB / heldout 5.4 MB, 5+5 books) | **REUSED as data** (BM-B) | real prose, train/heldout split already frozen; sha256 pinned in §4 |
| HD_MOE ladder curricula (MATH M0–M4, REASONING G0–G4, READING R0–R1 shapes) | **REUSED as suite shapes, not code** | their engines are independent by their README's standing law ("no shared code"); the gold-table shapes are re-instantiated through THIS repo's drivers |
| HD_MOE/HeralD ladder runners (`mathladder.py`, `ladder.py`, …) | **NOT IMPORTED** | cross-repo code reuse is barred by their header law and unnecessary: X2/X3/X7/X11 and L0 already implement the clay-side mechanisms |
| WordNet 3.0 registry (E0, already pinned in-repo) | **REUSED** (BM-D ground truth) | hypernym chains are real taxonomy edges — the reasoning suite leaves get off synthetic |

---

## 2. The suites (five, fast, each signal → a write action)

| Suite | Measures | Signal | Training lever (the write) |
|---|---|---|---|
| **BM-A Refusal calibration** (synthetic, ours; port of KGM's suite) | honesty under pressure: labeled KNOWN / UNKNOWN / NEAR-MISS probes across L/R/M clays — off-by-one values, wrong-operator probes, sealed names, unmapped targets | refusal precision/recall vs the labeled set; false-accept tail against K1's documented z-5.0 margin | z-bar recalibration (K1 rule, never post-data); dictionary gap writes |
| **BM-B Dictionary on real text** (HD_MOE corpus) | coverage of held-out prose: what fraction of heldout-book tokens are answerable from the W0 dictionary, exact-or-refuse, never guessing | per-book answerable coverage + refusal precision; the coverage GAP is the finding | dictionary expansion curriculum (W0 mechanism at scale); sharding if the load wall binds (S0) |
| **BM-C Math ladder replay** (HD_MOE MATH_LADDER gold shapes through X2/X11's driver) | end-to-end exactness per rung: single-digit facts → multi-digit ops → fractions/percent → one-step algebra, plus out-of-band refusals. **Honest label: the KERNEL computes, the clay orchestrates (mode A)** — the measurement is the pipeline's exactness, refusal discipline and read cost, NOT calculator-independence (that claim belongs to HD_MOE's engine) | per-rung reads/ms/refusals; first refusing rung; store-width hits | rule recipes for the weak rung; store-width caps (X7's W=64 law) |
| **BM-D Reasoning on real taxonomy** (L0 mechanism on WordNet hypernym chains from E0) | chain-walk depth 2–5 on REAL edges, polarity/contradiction items, proof-path citation (X1's hop log) | exactness by chain depth; refusal on gap edges; hop count == chain length | rule-recipe count/depth curriculum (L0); contradiction handling (X6 adjacent) |
| **BM-E Capacity under real load** (T3-style ladder on corpus vocabulary) | where refusals begin on real vocabulary at growing loads — load wall vs z-tail, told apart exactly as T3/K1 taught | cap in entries; refusal onset load; margin distribution | sharding (S0), recipe size (R1), harvest (X9), codebook padding |

Every suite runs **seed-frozen full populations of a frozen sample** (the
sample IS the population of that suite — same rule the gates use for
frozen batteries; a benchmark never closes a gate, it feeds the repair
queue).

---

## 3. The harness (BM-0 — built when the phase opens, cheap by design)

`experiments/bm0_harness.py`:

- loads each suite's frozen config + manifest from `bench_data/` (hash-
  verified at start; mismatch = refuse to run);
- every query goes through the SAME drivers the gates use (X-driver,
  W0/E0 machinery, L0 rules) — no suite-special code path (KGM rule G2);
- scripted graders only, no LLM judge anywhere (G3) — this model emits
  exact values or refusals, so grading is exact-match by construction;
- per-suite: exact/refused/wrong counts, refusal precision/recall,
  reads, ms, min z → `results/bm/<suite>.json`;
- emits `results/bm/SCORECARD.md`: one table, per suite: score vs prior
  run vs diagnosis line, every number traceable to its JSON;
- checkpoint/resume: each suite writes its JSON the moment it finishes
  (KGM BENCH-0's harness lesson, carried);
- **total runtime budget: ≤ 25 min CPU** for the full battery (A <1 min,
  B ~5 min over a frozen 2k-sentence sample, C ~3 min over 300 items,
  D ~5 min over 200 chains, E ~10 min load ladder). Any suite exceeding
  its budget gets batched/cached before the battery is called done.

---

## 4. Frozen data and anti-cheat (KGM G1–G6, adapted — non-negotiable)

- **Corpus** (copied into `bench_data/` at harness build, one pass, then
  self-contained): `train.txt` sha256
  `e41ac4963b9dc47274925dc87fcfdfdefcc3267b4f6d64ba923dcd909514e5c7`;
  `heldout.txt` sha256
  `f3fc38c9e4947cc66731b52668743a9e1d51b00f6c0efb76db236ade6971a747`;
  `manifest.json` sha256
  `251c0d62186c1505732f1c1c943187f79dfc80d530b6ce41913055a90d6fd36c`.
  Source: Project Gutenberg, 5 train books (Alice, P&P, Frankenstein,
  Sherlock, Moby Dick) / 5 heldout (Great Expectations, Dracula, Tom
  Jones, War and Peace, Tale of Two Cities). Public domain.
- **Contamination scan (G4)**: before every run, every benchmark item is
  checked against the model's stored content (E0 registry overlap, W0
  dictionary overlap, X-series leaf pool); hit rate reported per suite;
  a contaminated suite is RE-DRAWN, never scored (the honesty boundary
  is the product).
- **Heldout discipline (G1)**: the heldout split is never taught from —
  BM-B's whole point is answering prose the model was never trained on,
  or refusing it honestly.
- Frozen seeds, frozen configs, frozen manifests committed to git.
- **CALIBRATION label (G5)**: every BM number is labeled CALIBRATION
  until the exit condition (§5) is met; no BM number is quotable in any
  doc without its artifact path (G6) and the label.

---

## 5. The refinement loop and the exit condition

score → diagnosis → WRITE action → re-run the failing suite only:

1. per-suite failure triage: unknown-atom rate (dictionary gap), chain
   break depth (rule gap), width/slot skips (store cap), z-tail refusals
   (calibration), false accepts (K1 territory);
2. the write is chosen from landed mechanisms only — dictionary entry
   (W0), rule recipe (R0/L0/M0), harvest/tilt (X5/X9), revocation +
   re-calibration (X6), z recalibration (K1, never post-data), shard
   (S0), codebook pad;
3. full battery re-runs only at milestones; otherwise the failing suite.

EXIT CONDITION (all three, then the numbers become quotable):
- **wrong 0 across every suite** (the standing law, unchanged);
- **refusal precision ≥ 95%** on BM-A's labeled set (KGM's bar, adopted);
- every suite has produced its diagnosis line and every diagnosis maps
  to a lever or is explicitly ruled "no write exists yet" (published,
  never silently dropped).

---

## 6. What this plan deliberately does NOT do (frozen honesty list)

- **No GSM8K / MMLU / ARC / HumanEval / TinyStories headline runs.**
  Those measure natural-language understanding and code synthesis; this
  model has a sentence PRODUCER (P0, 450/450) but no comprehension
  front-end — prose questions have no route into the drivers. Running
  them would score 0% by design and teach nothing (KGM's own Grey
  recorded the identical verdict). The named unlock: a comprehension
  front-end over P0's sentence machinery would make GSM8K-arith and
  ARC runnable later as honest ports; that is a new gate with its own
  pre-registration, not a benchmark tweak — **now frozen as gate X14,
  `derivation.md` §47 (2026-10-15), sequenced before this phase**.
- **No leaderboard chasing, no GPU, no gradient anything.** The battery
  is CPU-native, matching the thesis that intelligence should not need
  a furnace.
- **No fine-tuning against benchmark splits** — there is nothing to
  fine-tune; learning here is a write.
- **No gate closes from a benchmark number.** BM feeds the repair queue;
  repairs land as pre-registered gates (GAP-10), never as doc edits.

---

## 7. Execution order (the fast path)

| Step | What | When | Cost |
|---|---|---|---|
| BM-0.1 | this plan (done now, before deliverables close) | 2026-10-15 | — |
| BM-0.2 | harness + corpus copy + frozen configs/manifests | when CHECKLIST §2 empties | ~half a session |
| BM-0.3 | dry run, CALIBRATION label, SCORECARD emitted | after BM-0.2 | ≤ 25 min |
| BM-1 | refinement loop iterations (failing suite only) | post-deliverables | ≤ 25 min/battery |
| BM-P | **pre-bench**: 5 dimensions × 5 items capability snapshot (diagnostic, §8) | **DONE 2026-10-16** — 75/75 rows met, wrong 0, 3 seeds (`experiments/prebench.py`, `results/prebench.json`, CALIBRATION, no ledger entry). **Sequenced BEFORE BM-0.2.** | minutes |
| BM-0.2 | harness + corpus copy + frozen configs/manifests | when CHECKLIST §2 empties | ~half a session |
| BM-0.3 | dry run, CALIBRATION label, SCORECARD emitted | after BM-0.2 | ≤ 25 min |
| BM-1 | refinement loop iterations (failing suite only) | post-deliverables | ≤ 25 min/battery |

**BM-P ran 2026-10-16 → DONE** (`experiments/prebench.py`, `results/prebench.json`):
**75/75 rows met, wrong 0**, smoke 25/25, 20.2 s — CALIBRATION, no verdict, no
ledger entry (§8's nature rule). One disclosed post-run reporting repair
(CO-5 detail keys `if`/`If` → `if:KW`/`If:ID` for PowerShell's case-insensitive
JSON reader; probe, expectation and grading unchanged; run-1 preserved at
`.artifacts/prebench_run1_casekeys.json`). Sequencing now: **BM-0.2**.


## 8. Pre-bench — the five-question capability snapshot (owner request; frozen BEFORE any runner exists)

**Owner ruling (2026-10-15, recorded at un-parking):** *"before we proceed with
proper benchmark, let's conduct a pre-bench to measure its language coherence
response, it's sentence generation, facts explanation, math solution and coding
skills... Maybe 5 items for each."* Sequencing: the pre-bench runs BEFORE
BM-0.2. It does not un-park, amend or loosen anything by itself.

**Nature (frozen):** a DIAGNOSTIC snapshot, **not a gate**: no goal.md bars, no
PASS/FAIL verdict, no ledger `goal_gates` entry. Every number carries the
**CALIBRATION** label (§4 G5) and its artifact path (G6). Wrong answers are
**published data** (the NO-ACTION precedent: wrongs measured, never hidden),
not gate failures. Anything this result motivates is repaired only as a
pre-registered gate (§6's last law), never as a doc edit.

**Freeze proof:** at freeze, `experiments/prebench.py` does not exist (absence
proof, the GAP-10 form the gates use). §8 may be amended only until the first
pre-bench run produces data; after that, amendments are forbidden.

**Population (frozen):** exactly 5 dimensions × 5 items = 25 items; seeds
(1, 2, 3) — worlds are seed-built exactly as in the gates; per-item
expectations are frozen with the item (a no-bar diagnostic still freezes its
questions before its answers exist).

| dim | question | what is measured | machinery (imported verbatim — no suite-special code) | item rule (frozen) |
|---|---|---|---|---|
| **PC-LC** language coherence response | does it parse-and-answer well-formed input and REFUSE ill-formed input with the declared cause? | comprehension + refusal discipline on coherence probes | X14's comprehension path + frozen tokenizer (derivation 47.x), P0's dictionary clay | 2 well-formed novel sentences drawn from P0's closed grammar by sha256 rank (comprehension exact + one QA each from the four frozen Q forms); 2 ill-formed probes (a sealed name; a token outside the grammar) expected `sealed_token` / `unknown_token`; 1 determiner-law probe expected to refuse by the frozen det-law — **flagged PROBE**: its expectation comes from the tokenizer's frozen law, and if it comprehends instead, that is published data |
| **PC-SG** sentence generation | can it produce a well-formed NOVEL sentence from frozen slots and validate its own output? | production + self round-trip | P0's compose path (the landed production law), X14's string round-trip validator | 4 novel fill-combinations composed through P0, each validated by fresh re-decode + exact surface round-trip; 1 refusal item (sealed/unknown fill refused at dispatch, 0 cues) |
| **PC-FE** facts explanation | does it retrieve stored facts exactly and refuse unstored ones? | dictionary + rule-fact recall | W0's dictionary machinery (recipe/read path), L0's rule query | 2 dictionary lookups (headwords drawn from W0's 800 by sha256 rank, definition recall exact); 1 L0 rule-derived conclusion (leaf → mid → prop, exact); 1 refusal: a word outside the dictionary drawn from E0-minus-W0, expected `unknown` with 0 cues |
| **PC-MA** math solution | does it solve short expressions exactly and refuse undeclared input? **Honest label: mode A — the kernel computes, the clay orchestrates.** | arithmetic/algebra pipeline exactness | X2's expression builders + `mode_a` (the landed driver, unchanged) | 1 order-of-operations arithmetic; 1 multi-digit addition with carry; 1 one-step algebra solve; 1 division/fraction evaluation; 1 refusal probe (sealed operator or unbound variable, declared cause); expected values by X2's own kernel truth |
| **PC-CO** coding skills | does it read code correctly: kinds, balance, execution state, bugs? | program comprehension (X15's landed rungs) | X15's kind table, balance counter, env tracer, bug classifier | 1 predict-output of a 3-line env program (exact); 1 use-before-declare (declared `unbound_name`); 1 balance judgment on an unbalanced snippet (exact class); 1 single-bug program (class + LOCATE line exact, from the 8-class taxonomy); 1 dual-kind token case (`for` as KW and as ID, case law exact both directions) |

**Grading (frozen):** exact-match per item against the frozen expectation;
refusals graded by DECLARED CAUSE (never "refused-ish"); min z published per
clay read; per-item row (status / cause / emitted / min z / ms) and a
per-dimension tally (exact / refused / wrong / probe-flag) over 3 seeds; the
score IS the table — **no aggregate threshold, no verdict**.

**Not measured (frozen):** free-form prose beyond P0's closed grammar (no
synthesis path exists — mode A); code generation beyond X15's landed line
families (this snapshot measures READING, not writing); latency beyond ms
published per item (no budget bar); truth of facts (exactness against the
stored answer only); benchmark-suite statistics (BM-0.3's job, not this).

**Runners and artifacts (named before they exist):**

| item | path |
|---|---|
| pre-bench runner | `experiments/prebench.py` (with `--smoke` → `results/prebench_smoke.json`) |
| results | `results/prebench.json` |
| ledger | **NONE** — not a gate, by §8's nature rule |

### 8.1 Amendment log (append before the first run, never after data)

| date | change | why |
|---|---|---|
| 2026-10-15 | section created. Dimensions, 5-item counts, machinery, selection rules, grading, not-measured list and runner names all frozen; `experiments/prebench.py` absent. | owner request recorded at un-parking; no runner exists yet |

### 8.2 Exact items (appended BEFORE any runner ran — no data existed to protect)

**Four corrections, all pre-run:** (1) §8's FE row lists 2 lookups + 1 L0 + 1
refusal = 4; the fifth FE item is the SECOND L0 conclusion kind, so FE = 2
dictionary lookups + L0 `props` + L0 `tops` + 1 refusal = 5. (2) §8's CO-5
example word corrected: the landed CL-3 dual-kind case law is **`if`(KW) /
`If`(ID)** — the taught table gives `for` only its KW reading, so "both
directions" runs on `if`/`If`. (3) FE runs on ONE in-memory clay holding only
the drawn entries, through W0's entry recipe/write/read path verbatim
(`content`, `fields_to_vectors`, `key:<headword>` addressing, raw decode at
z 0.0 then `classify_offline` at 6.5); sharding is W0's own gate question, not
this snapshot's. (4) SG's refusal item is graded through X14's string-side
`dispatch` (zero cues by construction, asserted by cue-log delta) — the one
deliberate SG↔LC crossover, declared.

| dim | # | exact item (frozen) | expectation |
|---|---|---|---|
| PC-LC | LC-1 | `(det, subj, vstem, rule) = ("the", stems[0], stems[1], 0)`, verb-stem index bumped +1 (mod 40) until the tuple is NOT among the seed's 150 drawn sentences; `comprehend` at sid 9001, then QA `det_of` | comprehension exact AND QA exact = the determiner |
| PC-LC | LC-2 | `("that", stems[5], stems[7], 3)` with the same novelty bump; comprehend sid 9002, QA `subj_verb` (qarg = subject) | comprehension exact AND QA exact = (subject, `stem_7er`-form verb) |
| PC-LC | LC-3 | `the seal_a seal_as` | refused `sealed_token`, reads 0 |
| PC-LC | LC-4 | `the zzzq stem_1ed` | refused `unknown_token` |
| PC-LC | LC-5 | `stem_3 stem_4 stem_5ed` — **PROBE** | refused `malformed_slots` (det-law: known non-determiner in slot 1); if it comprehends instead, that is published data |
| PC-SG | SG-1..4 | novel fills at `p0-sent:` ids 9501–9504: (`the`,`stem_2`,`stem_4`,rule 0), (`a`,`stem_6`,`stem_9`,rule 1), (`this`,`stem_11`,`stem_13`,rule 2), (`that`,`stem_17`,`stem_19`,rule 5), each verb-stem bumped for novelty vs the seed's 150; `produce` + string round-trip via `comprehend` | produce verdict exact, surface `[det, subj, stem+suffix]`, round-trip comprehension exact |
| PC-SG | SG-5 | dispatch `the seal_b stem_1s` | refused `sealed_token`, cue-log delta 0 |
| PC-FE | FE-1,2 | the two lowest `sha256("<h>\|prebench-fe")` ranks in W0's 800-headword population; entries written with W0's own recipe; raw decode vs `content(i,…)` truth | `classify_offline` exact at 6.5 |
| PC-FE | FE-3 | L0 `props` conclusion for `leafs[0]` (20-leaf world, seed-drawn population) | query verdict exact |
| PC-FE | FE-4 | L0 `tops` conclusion for `leafs[0]` | query verdict exact |
| PC-FE | FE-5 | third-ranked headword, key NEVER written, decoded | refused, cause `decode`, margin (max z) published |
| PC-MA | MA-1 | `add(mul(7,6),5)` | exact; emitted = kernel truth 47 |
| PC-MA | MA-2 | `add(9999999,1)` (carry family) | exact; 10000000 |
| PC-MA | MA-3 | `solve_linear(3,5,x)` = `fdiv(sub(x,5),3)` at x=7 | exact; kernel truth 2/3 |
| PC-MA | MA-4 | `fdiv(1009,7)` | exact; 1009/7 |
| PC-MA | MA-5 | `add(V(p),5)` — unbound variable | refused, declared cause published (structural-scan or `decode`) |
| PC-CO | CO-1 | first 3-statement `copy` trace from `env_traces(seed)` | `execute_trace` returns the expected register exactly |
| PC-CO | CO-2 | first `unbound` trace (`b = a`, `a` undeclared) | refused `unbound_name` |
| PC-CO | CO-3 | first UNBALANCED stream from `balance_streams(seed,120)` (fallback: first balanced, flagged PROBE) | executed counter agrees (got == expect) |
| PC-CO | CO-4 | first bugged program from `debug_programs(seed)` (id 0: `BAD_MISSING_OPERAND`) | verdict `bug`, class exact, LOCATE line exact |
| PC-CO | CO-5 | case law both directions: `if`→KW, `If`→ID via `kind_of` + `read_token` | both exact |

Z per driver (each module's landed verdict bar): LC/SG 5.0 (X14/P0), FE 6.5
(W0) + 5.0 (L0), MA 5.0 (X2), CO 5.0 (X15). Truths for MA-1..4 are X2's own
kernel `ev(node, VS)` (§8's frozen rule); MA-5 needs none (refusal expected).


