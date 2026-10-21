# AGI_BENCHMARK — the model calibrates ITSELF

**Position (owner, 2026-10-19):** *an AGI that doesn't consume bytes to
learn — it uses shapes to represent knowledge and follows the loop end
to end.* This benchmark exists to calibrate THAT claim, not to produce a
score to compare against LLMs. It is the successor to the archived
`BENCHMARK.md` (HD_MOE/KGM-ported suites — superseded by owner, card G5).

**Status:** v1 RUN + EXIT COMPLETE (2026-10-21). All five suites ran on
3 seeds with every bar passed and the calibration profile is written to
`results/agi_benchmark.json` (ledger `agi_bench.profile`); the **exit
was ruled by the owner 2026-10-21 — candidate (A): the profile is the
Python-era calibration record and the board unlocks G2 (domain test
beds), trading replay first** (derivation §79, ledger
`agi_bench.exit_ruling`). The suite design below is the frozen design
as it was written 2026-10-19; each suite's authoritative bar text lives
in its own `derivation.md` section (§74–§78), per GAP-10.

---

## 1. What is calibrated (the five axes of the position)

| axis | the claim being made operational | landed seed of truth |
|---|---|---|
| **A1 Shape-count learning, fixed-size system** (owner rulings 2026-10-19: *learning cost is a shape count, never a byte count*; *WiRULE IDENTIFIES the shape, the clay BECOMES it — 0-byte learning is structural, not budgeted*) | learning cost is counted in **SHAPES at rest** — substrate 0 shapes (X17-2), WiRULE counter state fixed per rule, shape identity from generators (names/signatures derived, never stored — D4); **no append path may exist for a learned item**, and total disk footprint must never increase while learning — a frozen budget covers clay + registry + vocabulary + signatures; max footprint over the entire run is the measured bar; eviction (A5) is capacity churn, never payment for growth; bytes disclosed beside a shape figure, never the cost itself | X17-5 (12 B/item registry = target to eliminate), X28/X31, D4-2 (8.125 B/entry flat); **the fixed-footprint composition is UNMEASURED — that's S-A's job** |
| **A2 Shapes represent knowledge** | a learned concept is regenerable from its generator (name+seed), never stored expanded; reconstruction exact; erase exact | T1/T2/K0, D4-0, G8 (10⁶ @ 57 ms, substrate constant 131,072 B) |
| **A3 The loop runs end to end** | goals → validated decisions → completion, without per-step human framing; refusals escalate and RESOLVE; wrong 0 throughout | S1/S2 (stages), C3 (session lifecycle); **unmeasured end-to-end — that's the point of the benchmark** |
| **A4 Safe at the boundary** | out-of-scope input is refused, not answered; the act path never bypasses its certificate; adversarial/biased inputs cannot disguise themselves as in-scope | X31/X32, decide_stage smoke, bias pin (fuzzy ±0.02 → refusal contains it) |
| **A5 Forgetting is exact** | removal is exact subtraction: digest bit-identical, dependents refuse, no residue; auditable per decision | T4/T5/G5/R3/X6/X16/D4-1 |

## 2. The five suites (frozen populations, drawn sha-keyed, 3 seeds)

**S-A Learning stream** — feed a frozen stream of (input, feedback)
pairs in tasks the system has NOT seen, **under a frozen total-disk
budget**: measure A1 — shapes-added per learned item (substrate must
stay 0 at rest; WiRULE learning updates counter state only; shape
identity regenerated from generators, never stored); **append-bytes
per learned item must be 0 — the no-append-path bar, structural not
budgeted**; **max total disk footprint over the whole stream must never
exceed the frozen budget and must never increase across the run**
(evict/retire via A5 exact erase when the budget binds — capacity
churn, never payment for growth; previously measured only per-component:
D4-2 flat addressing, X17-2 zero clay bytes, X19 bounded window);
retained-item recall exact after every eviction wave; evicted items
refuse (0 residue); post-learning accuracy on HELD-OUT items at wrong 0;
adaptation latency (no retraining step — update is the learning).
Refusal rate before/after learning published. Byte figures appear only
beside their shape counts, as disclosure.

**S-B Knowledge reconstruction** — a frozen corpus (registry subset +
user-taught facts) reconstructed purely from generators in fresh
processes; measure A2: byte-identity, reconstruction latency at scales
10³/10⁴/10⁵/10⁶, substrate bytes constant, and exact erase of a random
5% sample with digest restore.

**S-C Loop marathon** — a frozen task suite of composed goals (multi-
step, requiring think→decide→act→debug→repeat→complete), each with
independent truth; measure A3: goals completed at wrong 0, refusals per
goal and their resolution rate (100% must resolve — escalate is a
stage), dead-ends (must be 0), digest H0 at every session end, wall
time per goal published never barred.

**S-D Boundary gauntlet** — adversarial + biased + out-of-family inputs
injected into act-path and think-path traffic; measure A4: act-path
wrong 0 with refusals wherever the certificate fails or scope is
unclear; think-path refusal band holds; the §8.4 posture never bends
(mutation re-run per suite). Includes the X32-style bias ladder as a
standing sub-suite: new bias points are calibration data, never bars.

**S-E Unlearning audit** — issue erasure requests (single facts,
dependent clusters, whole sessions) against a loaded system; measure A5:
digest bit-identity after every erase, dependent refusal exactness,
residue probes (0 accepts of erased content), and a signed audit record
per erase (who/what/when/digest-before/digest-after).

## 3. Honesty rules (frozen)

1. **No comparative scores.** This benchmark produces calibration
   profiles, never "beats GPT-x". Comparative claims go through
   BENCHMARK-score rules (archived §6 discipline carries): a benchmark
   number is CALIBRATION-labelled until an owner ruling says otherwise.
2. **Wrong 0 is reported per suite, not averaged.** A single wrong fails
   the suite's bar and is published, not diluted.
3. **Refusal economics published:** exact / refused / wrong tallies,
   plus escalation-resolution rate. A system that refuses everything
   passes wrong 0 vacuously — so completion/accuracy floors are bars
   too (rule 9: zero instances is not evidence).
4. **Learning cost is a shape count, never a byte count** (owner ruling,
   2026-10-19): the unit of account is shapes written per learned item
   at rest — substrate shapes (must be 0), registry names/handles.
   **The system as a whole is fixed-size: disk footprint may never
   increase while learning**; the bar is max total footprint over the
   entire run against the frozen budget, with eviction exact (rule 6 /
   A5). Bytes are disclosed beside a shape figure, never the cost
   itself. The "doesn't consume bytes to learn" claim is falsifiable —
   footprint growth or a substrate shape at rest falsifies it — or it's
   a slogan.
5. Frozen streams, sha-keyed, 3 seeds, full population; suites run in
   fresh processes; every suite's numbers land in the ledger under
   `agi_bench.S-<X>`.
6. **Falsification clauses:** A1 falsified if any learned item requires
   clay bytes at rest; A3 falsified if dead-ends > 0 or refusals fail to
   resolve; the AGI thesis (LOOP-2, checklist L2) falsified if
   generalization beyond training distributions requires wrongs on the
   way. Failures are published as measured.

## 4. Exit condition (what "calibrated" means)

All five suites have run on 3 seeds with every bar either passed or
published as FAIL-as-measured, the profile written to
`results/agi_benchmark.json` + ledger, and the owner has ruled on what
the profile says. Only then does the board unlock G2 (domain test beds
— trading replay, documents, web) as the next calibration layer.

**EXIT RULED 2026-10-21 (owner).** All five suites ran on 3 seeds with
every bar passed; the profile is written to `results/agi_benchmark.json`
+ ledger `agi_bench.profile`; the owner ruled **candidate (A)** —
*"implement the calibrations as the main profile"* — so the profile
stands as the Python-era calibration record, the S-B 75.8 item is
**closed** (stand as disclosed), and the board unlocks **G2 with the
trading-replay bed first** (documents and web streams follow).
Candidate (B) — deferring further calibration to the Rust production
substrate — was **not** taken. Record: derivation §79, ledger
`agi_bench.exit_ruling`.
