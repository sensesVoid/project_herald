# DERIVATION — layer 2, pre-registered 2026-10-06

*Copyright (c) 2026 Gerald B. Aton. See RESULTS header for terms.*

Layer 2 sits **on top of** `clay.md`, which stays the layer-1 substrate and the
source of truth for the box: 65,536 int16 counters, 131,072 bytes, fixed size,
exact undo, exact-or-refuse. Everything here assumes that box and measures
nothing about it. T0–T3 are layer 1 and stay as they are.

---

## 0. What layer 1 is for, stated plainly

`clay.md` builds a **record store**. Each shape is a template written into the
counters and addressed by its own key. `activate(key)` returns one record.
There is no mechanism to combine two stored things into a third.

Measured capacity (T3, 24 seeds, full population): **75–100 shapes = 600–800
pairs**, depending on the z bar. That number is the capacity of *flat
templates*. It is not the capacity of the machine layer 2 wants.

## 1. What layer 2 is

An **ingredient store**. The clay holds raw concepts and the relations between
them. Nothing else is stored.

> sylvia —isa→ bird —isa→ animal

"Sylvia is an animal" is a **2-hop answer that costs zero new storage.** The
multiplier is the point: one stored ingredient serves unboundedly many
derivations. Flat storage pays `N x pairs` per record; derivation pays
`pairs` per ingredient and gets queries for free.

### 1.1 The neutral default state

**An all-zero clay is the neutral state.** It refuses every query: a zero probe
has no contrast, so z is undefined and nothing is accepted. This is the
cleanest possible neutral default and the substrate already provides it — no
work required.

This answers the original image directly. The clay is a fixed lump that holds
nothing until an ingredient is written; each write adds a fact, and a fact is
never overwritten by a later one. Neutrality is the state *before* any write,
and the clay returns to refusal wherever no answer is supported.

### 1.2 Honest limit, stated up front

Derivation multiplies capacity but **every hop adds crosstalk**. Measured in
this programme's own archive (HD_MOE `CONTAINMENT-0`): nesting works to depth 6
with no cliff, extrapolating to ~20–25 layers before the innermost items
drown.

**So the real budget is derivation DEPTH, not shape count.** The gates below
measure depth. Any claim about "how much can it hold" that omits depth is
misleading.

---

## 2. Mechanism

```
store(concept, relation, target)   -> one write, roles=[relation atom],
                                      fillers=[union codebook slot of target]
chase(concept, relation, depth)    -> depth hops, each = activate + decode
```

- **Codebook is a union** of primitives and concept slots, kept at 1–2K entries
  (clay.md §6). `f:` primitives occupy `[0, n_prim)`; `c:` concept slots occupy
  `[n_prim, n_prim + n_concepts)`.
- **A concept is addressed by name**, regenerated from SHA-256, never stored.
- **Each hop is one `activate` + one `decode`** at roughly 10 ms with batching
  (T2 measured 62 ms unbatched, 9.4 ms batched).
- **Refusal is structural.** If any hop refuses, the whole chain refuses. A
  chain never returns a partially-supported answer.

---

## 3. Track A — explicit binding (the working path)

Input names which ingredients to bind. The superposition is *constructed
deliberately*, not discovered.

### D0. Depth of explicit chaining *(primary gate)*

**Build:** `n` concepts in a chain `c0 —r→ c1 —r→ … —r→ c_{n-1}`, plus 40
distractor concepts holding unrelated relations so the clay is not trivially
clean.

**Pass, all of:**
- every 1-hop answer exact
- 2-hop and 4-hop answers exact, 100% on the full population
- breaking one link makes **every dependent** refuse: 100% refused, 0 wrong
- re-adding the broken link restores all dependents exactly

**Record:** exact count, refused, wrong (wrong **must** be 0), ms per hop,
capability depth (first depth where any answer is wrong).

### D1. Ingredients versus flat records *(the capacity claim)*

**Build:** store `n` concepts as relations, then ask every reachable query.
Compare against flat storage of the same answers.

**Pass:** at least **3x** the queries per stored pair versus flat.
**This is clay.md G5 and it is the main hypothesis of the whole project.**
It may fail. If it does, the honest result is that derivation did not pay for
its complexity and layer 1 stands alone as the deliverable.

### D2. Cost of depth

Recall time and refusal rate for depth 1, 2, 4, 8 at 50% and 100% of the D1
cap. Pass: 0 wrong; latency and refusal rate published.

### D3. Dependency-safe forgetting

Forget a mid-level concept. Pass: every dependent refuses, 0 wrong, no residue
that would let a later query see a forgotten fact.

---

## 4. Track B — cue-driven reshaping (the original image)

*The neutral lump, reshaped on demand by a cue.* HD_MOE's SR-series tested this
and **falsified it on this substrate**: SR-5's leak dichotomy found read
accuracy perfectly predicted by *address leak* — a cue carrying information
about the stored key answers well, which is amplification of something the query
already held, not derivation.

This track is re-run **not to overturn that result but to price it**, with the
one control SR-5 lacked the discipline to enforce everywhere.

### D4. Leak-free cue reshape

**Three arms, identical atoms, identical clay, identical load, differing only
in what the role knows about the item:**

| arm | construction |
|---|---|
| `ALIGNED` | role correlated with its item at `rho` — the SR-5 positive |
| `MISALIGNED` | role carries **nothing** about the item — the honest control |
| `RANDOM` | role is a fresh atom per cell |

**Measured, never assumed:** `leak` = Pearson r between `sign(cue)` and
`role_i` on their shared support. Published for every cell.

**Pass conditions — both are conclusions, not just green:**
- some `MISALIGNED` cell >= 0.90 top-1 → *the vision has a route on this
  substrate*, and that is a result worth having
- every `MISALIGNED` cell <= 0.10 → *SR-5's null replicates*, and explicit
  binding is the only route

### D5. Separability with no pre-chosen cut

Let `hi` = cells reading >= 0.90, `lo` = cells reading <= 0.10. Require
`max(leak over lo) < min(leak over hi)` with both sets non-empty. The
separating cut is **found, not asserted**.

### D6. The guard

**Every control gate is a precondition of every positive branch — not only of
the branch it is compared against.** The positive verdict string is emitted
only if the control gates pass; otherwise the runner prints
`NO VERDICT -- a control gate is at FAIL` and exits non-zero.

SR-6 guarded S6-a and S6-b and still printed a win over a failed S6-d. This is
that failure turned into a mechanical gate.

---

## 5. Standing rules inherited from layer 1

- **Exact-or-refuse.** One wrong answer at any load fails the gate.
- **Honest numbers only.** Every claim carries a measured count.
- **A sampled check never closes a gate.** Verify the whole population.
- **3 seeds minimum** on any boundary result. *(T3 showed 3 seeds is not
  enough for a max-of-noise statistic: 3 seeds sampled a 24-seed tail and read
  a noise ceiling of ~5.3 when the true value was 6.4. For boundary statistics
  here, use **8+** seeds, and prefer reporting the whole distribution.)*
- **Gate files reused across seeds hold the last seed's content.** Give each
  seed its own file.
- **Landing order:** `results/results.json` → tick → sqac teach → commit.
- **A gate with zero instances is not evidence.**

---

## 6. Order of work

1. **D0** first. If 4-hop chaining does not read exactly, depth does not work
   and D1–D3 are moot.
2. **D1** second. This is the capacity claim (clay.md G5). It decides whether
   layer 2 justifies itself at all.
3. **D2, D3** — cost and safety.
4. **D4, D5, D6** — Track B, published whichever way it lands.
5. Layer-1 gates T4–T7 continue in parallel; they test the box, not the
   derivation.

## 7. Open decisions

- [x] **D2-1.** DECIDED 2026-10-09 (user): **fixed set `isa`, `part_of`,
      `causes`** - every recipe pair draws its OP from these three; relation
      atoms are `atom(f"rel:{op}")`, regenerated from seeds. Free-form
      relations rejected for R0/R1: a bounded role vocabulary keeps the union
      codebook's crosstalk statement honest.
- [x] **D2-2.** ANSWERED 2026-10-09 via clay.md section 8 **D1**: a
      rule-generated shape counts as written, and a derived answer is returned
      labeled as derived from harvest provenance (M1 owns the label test). It
      does not block R0's refusal semantics: refusal is structural - any
      refusing hop refuses the chain, and a chain never returns a
      partially-supported answer (section 2).


---

## 8. Pre-registration: R0 and R1 (clay.md section 6.1)

*Frozen 2026-10-09, before any `experiments/r0_*` or `experiments/r1_*` file
exists. clay.md section 6.1 owns the bars (quoted verbatim below); this
section freezes everything clay.md leaves unspecified. Once data exists,
nothing here changes - amendments go in the log at the bottom, before any
runner is written.*

### 8.1 The forks, decided before writing

| open item | decision | who / when |
|---|---|---|
| z bar for layer-2 recipes | **z\* = 5.0** - intra-representation carry: compiled ternary probe, role-bound filler decode, union codebook, `dot/D`; the representation G-R1/G-R4/G-R5 already calibrated at 5.0. TRAINING section 5's bar-per-representation law permits the carry only because the representation is unchanged. | user, 2026-10-09 |
| section 7 D2-1 (which relations are primitives) | **DECIDED: fixed set {isa, part_of, causes}.** | user, 2026-10-09 |
| section 7 D2-2 (may a derived answer be returned as if remembered) | **Answered by clay.md D1 (2026-10-09)**: it counts as written and is labeled derived from harvest provenance; R0's refusal semantics are structural and unaffected. | resolved via clay.md section 8 |
| 1-byte handle (encoding.md section 11 point 4, 256 live shapes) vs R1's 300-concept bar | **Handles do not bind recipe concepts.** derivation.md section 2: a concept is addressed by name, regenerated from SHA-256, never stored - recipe keys are name atoms and fillers are union-codebook slots. The 256 cap scopes layer 1's harvested cue handles. R1 nevertheless publishes its measured cap next to the number 256, so the tension stays visible if the machine stops short. | decided here, disclosed |

### 8.2 Representation and mechanism (frozen)

- **`store(concept, relation, target)`** = one clay write: `key = atom(name)`,
  `roles = [atom(f"rel:{op}")]`, `fillers = [union_slot(target)]`.
- **Recipe** = the set of stored pairs for one concept; clay.md section 6:
  pairs `OP, ARG1, ARG2`, an argument being a primitive atom or another
  concept's key.
- **Union codebook**: `f:` primitives in `[0, n_prim)`, `c:` concept slots in
  `[n_prim, n_prim + n_concepts)`; always >= 64 entries (clay.md section 5.3
  item 8), target 1-2K (clay.md section 6 build note).
- **Evocation** decodes the recipe, evokes arguments recursively, applies the
  operator. **Refusal is structural**: any refusing hop refuses the chain; a
  chain never returns a partially-supported answer (section 2).
- **Depth** of a concept = hops from its recipe down to a primitive leaf.
- **Verdict classes** per recall: exact / refused / wrong. **wrong must be 0**
  (R0's own bar, quoted below).
- **Timing** is published as ms per hop; clay.md's "~37 ms per level" is a
  CPU-era reference and is **not a bar**.
- **R0 subsumes section 3's D0**: same mechanism (chain, 40 distractors,
  break-link, restore). One runner, both spec lines, so the two documents do
  not measure the same claim twice.

### 8.3 R0 - Depth

Verbatim bar (clay.md section 6.1): *"200 concepts at recipe depth 1, 2, 4, 8.
Pass: 100% exact at every depth; breaking one link makes dependents refuse
(100% refused, 0 wrong). Record: time per depth (expect about 37 ms per
level)."*

| what | frozen |
|---|---|
| depths | d in {1, 2, 4, 8}, a separate build per depth |
| queried population | 200 concepts at depth exactly d, full population, never sampled |
| construction | shared parent pool of 8 concepts per intermediate level (1..d-1); 200 queried concepts at level d; each concept holds 2 pairs (distinct OPs); plus 40 distractor concepts with unrelated relations (section 3 D0's number) |
| storage published | total concepts and total pairs written per depth; any refusal is recorded as measured, never trimmed |
| seeds | 1, 2, 3 - one clay file per seed (law: a reused file holds the last seed's content) |
| z | verdict at z\* = 5.0; raw z collected once per probe, 6.5 and 4.5 evaluated offline as **disclosed diagnostics only** (T3's collect-once pattern) |
| break-link | after the build, erase one link one level below the queried set; every dependent must refuse: 100% refused, 0 wrong |
| restore | re-add that link; every dependent must return exact (section 3 D0's pass line) |
| **R0.pass** | 100% exact at every depth AND break-link 100% refused with 0 wrong |
| R0.restore | reported as its own PASS/FAIL, **not** folded into R0.pass - it is derivation.md's line, not clay.md's |
| record | exact / refused / wrong per depth per seed; ms per hop; capability depth (first depth where any wrong appears) |

### 8.4 R1 - Recipe size versus capacity

Verbatim bar (clay.md section 6.1): *"Recipes of 2, 3, 4 pairs per concept in
one file. Pass: at least 300 concepts per file, all exact, at 3 pairs or fewer
(flat 8-field baseline: 100). Record: concepts per file against pairs per
recipe. Check every concept."*

| what | frozen |
|---|---|
| pairs per recipe | p in {2, 3, 4} |
| load grid | N in {50, 100, 150, 200, 250, 300, 350, 400, 500} at every p |
| file | one clay file, 131,072 bytes; concepts addressed by name atom |
| seeds | 1, 2, 3 |
| population | every concept checked at every N - full population, never sampled |
| z | verdict at z\* = 5.0; raw z collected once, 6.5 and 4.5 published offline as diagnostics only |
| cap(p, seed) | largest N with 100% exact AND wrong = 0 at that p |
| **R1.pass** | cap >= 300 for at least one p <= 3, on **every** seed |
| flat control | 8-field flat templates on the same N grid, same seeds; evaluated offline at z in {5.0, 5.5, 6.5} and published beside clay.md's reference 100 (measured at z 5.5). The control is a **published comparison, never a bar for R1**; its layer-1 behavior is already recorded by G1's z ladder. |
| handle check | publish cap next to 256 (section 8.1's reading) |
| record | cap per p per seed; exact/refused/wrong at each N; ms per query; flat-control cap |

### 8.5 Honest-outcome rules

- cap < 300 at every p <= 3 -> **R1 FAIL as measured**, no bar moves after
  data; report the maximum reliable capacity and the breakdown conditions
  (PLAN section 4, goal.md's falsification clause). clay.md section 7 says the
  stakes plainly: if recipes cannot reach 300 concepts per file, the
  derivation hypothesis is weaker than hoped and the rest changes.
- any wrong at any depth -> **R0 FAIL as measured**; wrong is never traded for
  a refusal after the fact.
- no z, seed, population or grid change after data exists.
- a sampled check never closes either gate.
- Ledger: `results/results.json :: goal_gates.R0` and `:: goal_gates.R1` -
  recorded in the goal namespace per handoff section 3's deliberately-separate
  two-namespace rule (these test whether the goal's thesis holds, not whether
  the box is sound).

### 8.6 Runners and artifacts (named before they exist)

| item | path |
|---|---|
| R0 runner | `experiments/r0_depth.py` |
| R1 runner | `experiments/r1_recipe_size.py` |
| R0 result | `results/r0_depth.json` |
| R1 result | `results/r1_recipe_size.json` |
| ledger | `results/results.json :: goal_gates.{R0,R1}` |

### 8.7 Amendment log (append before any runner exists, never after data)

| date | change | why |
|---|---|---|
| 2026-10-09 | section created; z\* = 5.0, relations {isa, part_of, causes}, handle reading, grids and bars frozen | pre-registration, no runner exists yet |
| 2026-10-09 | **R1 runner fix, disclosed here (log-here-first inverted, as TRAINING section 7 did for G-R1):** `targets_for` originally drew its pool sized by `n`, so the writer and the evaluator disagreed on ground truth at every N below the maximum - a grid-wide fabricated FAIL. Caught by `--smoke` **before any verdict run**; fixed to a pool of primitives plus concepts `0..i-1`, independent of `n` and never referencing a row before it exists in the codebook. | bars, grids, seeds, z, thresholds and population all unchanged; only the runner's ground-truth derivation moved, and no data had been collected when it moved. R0's runner needed no such fix. |
