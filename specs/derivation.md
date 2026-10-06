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

- [ ] **D2-1.** Which relations are primitives and which are derived? A fixed
      set (`isa`, `part_of`, `causes`) or free-form?
- [ ] **D2-2.** Is a derived answer allowed to be returned as if remembered?
      This is clay.md's **D1** and it blocks D0's refusal semantics: a chain
      that succeeds did not store its answer.