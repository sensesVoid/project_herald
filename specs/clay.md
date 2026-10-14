# Clay: a fixed-size ternary memory that remembers how to become a shape

Experiment proposal and build guide. Written 6 Oct 2026.

**Scope note, added 2026-10-06.** This document is **layer 1: the box.**
`goal.md` is the project's goal and success criteria; this file specifies only
the substrate those criteria are measured against. Where the two use different
pass bars, both are published — see §0.2. Section 5 describes how to build it,
including the mistakes that cost time.

## 0. Relationship to the rest of the project

### 0.1 The four documents

| file | role |
|---|---|
| `goal.md` | the goal, twelve success criteria, falsification conditions |
| **`clay.md` (this file)** | **layer 1 — the fixed-size substrate. T0–T7.** |
| `TRAINING.md` | the training regime: dictionary as ingredient, infinite regress of definition |
| `derivation.md` | layer 2 — chaining and composition |
| `PLAN.md` | gate order and honest status against goal.md |

### 0.2 Where this file's numbers do and do not apply

The G1–G7 goals below are the original framing. `goal.md` supersedes them where
they conflict, in one specific way worth stating plainly:

**goal.md §4 asks for ≥95% constituent retrieval at ≤1% false positives. This
file asks for zero wrong answers at every load.** These are different bars and
give different capacities. The exact-or-refuse cap measured here is **75 shapes
(600 pairs)** at the current z bar; goal.md's 95% bar sits higher and is
measured separately in PLAN.md §G1. Both numbers get published. Neither replaces
the other.

What is already settled, and no longer a goal but a measurement:

- **G1, G2, G4 pass** (T1, T2) — fixed size, activation without mutation, exact undo.
- **G3 holds at the cap only**, and the bar required to hold it costs capacity.
- **G5 and G7 are superseded** by `TRAINING.md` and `derivation.md`.

## 1. Thesis

A 64K-dimension vote array (the clay) is the only thing on disk, and its size never changes. Shapes are never stored. A shape is rebuilt on demand from seeded atoms, projected as data, then dropped. Phase 2 pushes this further: the clay stores only recipes (which primitives and operators make a concept) and, where possible, only rules plus exceptions. The clay does not remember the shape. It remembers how to become it.

## 2. Goals

*Retained as the original framing; see §0.2 for how goal.md supersedes them.*

- [x] G1. Fixed file size regardless of what is trained. — **PASS** (T1: 131,072 bytes at load 0, 1, 500)
- [x] G2. Activate and deactivate a shape on demand with no change to the clay. — **PASS** (T1: 250 activations left the digest unchanged)
- [x] G3. Perfect remembering as exact-or-refuse: no confident wrong answer at any load. — **PASS at cap only** (T3, 24 seeds, 0 wrong at every load, but requires z ≥ 6.5 and costs capacity: 75 shapes, not 100)
- [x] G4. Active forgetting by exact subtraction (bit-identical undo). — **verified** (T1 digest round-trip; the G-gate for goal.md §7's ≥90% bar is not yet written)
- [ ] G5. Store recipes and rules, not content, and measure the capacity gain over flat storage. → moved to `derivation.md` D1
- [ ] G6. Use derived-shape similarity for context matching, including fuzzy lookup. → not started
- [ ] G7. Show a working dictionary (word to definition) on the final design. → moved to `TRAINING.md` G-R0/G-R4

## 3. Ground rules

- Honest numbers only. Every claim carries a measured count. A sampled check is labelled as a sample and never closes a gate on its own.
- Exact-or-refuse is the pass bar. One wrong answer at any load fails the gate.
- A shape never written (as content, recipe or rule) is never evoked. Decision D1 (section 8) settles whether a rule counts as written.
- Atoms, codebooks and operators are regenerated from seeds and never stored. Codebooks live in RAM only.
- Counters never saturate. A write that would overflow is refused.
- ~~Run a boundary result with at least 3 seeds before quoting it.~~ **Amended 2026-10-06 to 8+ seeds for any max-of-noise statistic.** Three seeds read a noise ceiling of ~5.3 on a 24-seed set where the truth was 6.402 — the sample missed the tail entirely. Report the distribution, not a point.

## 4. Specification

| Item | Value |
|---|---|
| Dimensions D | 65,536 |
| Clay | 65,536 int16 counters = 131,072 bytes |
| Atoms | dense ±1, generated from SHA-256 of the name |
| Bind | elementwise product (self-inverse) |
| Write / erase | add / subtract `key ⊗ Σ(role ⊗ filler)` |
| Activate | `M ⊗ key`, held in RAM only |
| Decode | score against a 1,024-atom codebook; accept if score ≥ 0.5 and z ≥ 5 |
| z | (best − mean of the rest) / std of the rest, read from the same row |
| Shape | 8 fields: roles `role:0..7`, fillers from `f:0..1023` |
| Hardware I used | 2 CPU cores, 8 GB RAM, NumPy only |

The 1,024-atom float32 codebook is 268 MB in RAM. Recall was about 37 ms per 8-field shape.

## 5. How I built it (Phase 1 guide)

Build in this order. Run each gate before moving on.

### 5.1 Atoms and the clay

```python
import hashlib, numpy as np
D = 65536

def seed_of(name):                      # name -> 64-bit seed
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")

def atom(name):                         # dense +-1 int8, regenerated, never stored
    rng = np.random.default_rng(seed_of(name))
    return (rng.integers(0, 2, D, dtype=np.int8) * 2 - 1).astype(np.int8)

class Codebook:                         # names f:0..V-1, built in RAM only
    def __init__(self, prefix, V):
        self.mat = np.stack([atom(f"{prefix}{i}") for i in range(V)]).astype(np.float32)
    def scores(self, probes):           # (n, D) -> (n, V); ~1.0 means "present"
        return (probes.astype(np.float32) @ self.mat.T) / D

class Clay:
    def __init__(self): self.M = np.zeros(D, np.int16)
    def digest(self): return hashlib.sha256(self.M.tobytes()).hexdigest()
    def _add(self, key, shape, sign):   # shape is an int32 vector
        new = self.M.astype(np.int32) + sign * key.astype(np.int32) * shape
        if abs(new).max() > 32767: raise OverflowError("would saturate: refuse")
        self.M = new.astype(np.int16)
    def write(self, key, roles, fillers):
        s = sum(r.astype(np.int32) * f.astype(np.int32) for r, f in zip(roles, fillers))
        self._add(atom(key), s, +1)
    def erase(self, key, roles, fillers):   # exact inverse of write
        s = sum(r.astype(np.int32) * f.astype(np.int32) for r, f in zip(roles, fillers))
        self._add(atom(key), s, -1)
    def activate(self, key):            # transient; the caller discards it
        return self.M.astype(np.int32) * atom(key).astype(np.int32)
    def decode(self, key, roles, cb, z_thr=5.0, tau=0.5):
        x = self.activate(key)
        sc = cb.scores(np.stack([x * r.astype(np.int32) for r in roles]))
        out = []
        for row in sc:
            j = int(np.argmax(row)); rest = np.delete(row, j)
            z = (row[j] - rest.mean()) / max(rest.std(), 1e-12)
            out.append((j if (z >= z_thr and row[j] >= tau) else None, float(row[j]), float(z)))
        return out                      # None = refused
```

Ground truth must be regenerable without storing it:

```python
def content(i, m, V, tag="shape"):      # deterministic fields of shape i
    rng = np.random.default_rng(seed_of(f"{tag}-content:{i}"))
    return [int(v) for v in rng.integers(0, V, m)]
```

Classify every recall as exact (all fields equal ground truth), refused (any field is None) or wrong (all accepted, at least one differs). Wrong must stay at 0.

### 5.2 Gate-by-gate method and reference results

| Gate | What to do | Pass criteria | Reference result |
|---|---|---|---|
| T0 Substrate | 500 atoms: max and mean abs cosine; check `(a*b)*b == a`; vote 50 atoms with `sign(sum)` (tie-break atom) and score members against non-members; ternarise with dead zones θ = 0, 0.5, 1.0 × std | max abs cos below 5/√D = 0.0195; bind exact; members at least 4× best non-member | max cos 0.0169; vote members 0.112 (theory √(2/(π·50)) = 0.113), best non-member 0.013; zeros 11%, 33%, 68% |
| T1 Round trip | `M.tofile`, check size at 0, 1, 500 shapes; 250 activations; reload and compare digests | size constant; digest unchanged | 131,072 bytes each time; digest unchanged |
| T2 Fresh process | save M; start a new process that loads only the file, rebuilds codebook from seeds, checks every shape against `content()` | all exact | 100 of 100 |
- [x] **PASS at the z = 5.0 bar** (original build) — 100/100 exact, 3 seeds.
- ⚠️ **98–100/100 at the current z = 5.5 bar**, 3 seeds: seed 1 reads 98/100
  (2 fields at min_z 5.232 refuse), seeds 2 and 3 remain 100/100. **0 wrong
  everywhere.** The bar was raised from 5.0 to 5.5 by the 24-seed T3 run
  (`findings_T3_noise_ceiling`), and this is what that cost at load 100. The
  reference above was measured at 5.0; the current number is 98–100/100 at 5.5.
  Both are published. The bar is now recorded in every T2 result so the two can
  never be compared as if they were the same measurement. |

**T0, T1, T2 rebuilt — all PASS, 3 seeds each. Findings from the rebuild:**

1. **Decode scores are `dot(probe, codebook)/D`, not cosine.** §5.1 specifies a dot product and "~1.0 means present" only holds for one. A write stores `key ⊗ role ⊗ filler`, so probing with `key ⊗ role` recovers that filler at unit magnitude. Cosine divides by `|probe|`, which grows as `√load`: at load 100 the correct entry reads 0.035 and **τ = 0.5 is unreachable** (0/800 above τ). At load 1: dot 1.0066, cosine 0.356. On the correct basis at load 100 the correct entry averages 1.0037 against 0.3591 for the best wrong entry — a 2.8× gap with τ = 0.5 inside it.
2. **Score against a contiguous `(D, n_entries)` codebook, not `cb.T`.** A transposed view is stride-swapped and torch cannot feed it to BLAS. 8 × 1024 at D = 65,536: 285.3 ms against `cb.T`, 45.6 ms contiguous — **6.3×**. This is most of the 37 ms → 62 ms gap.
3. **T0's vote must be scored against `sign(sum)`, not the raw sum.** `√(2/(π·50))` = 0.112 is the ternary reading; the raw sum gives `1/√50` = 0.1414, inflated by self-correlation. Derivation in `diag_t0_vote.py`.
4. **A gate file reused across seeds holds the last seed's content.** Reading it with another seed's tag gives *inverted* scores that read as a physics failure rather than a tag mismatch. This is what made the first T2 run look like a decode bug.
5. **`torchhd.bind` overrides `__eq__`**, so `torch.equal()` is False on identical MAP tensors. Every digest check must compare numpy bytes, or T1/T4 silently report mismatch.

| T3 Load curve | write shapes incrementally; at loads 25 to 1,000 recall a sample (all shapes up to 100); also test never-written keys; then check every shape at the candidate cap | zero wrong at every load; cap = largest load with all exact, checked on the full population | cap 100 (800 pairs); 150 gave 93 exact, 7 refused; 0 wrong everywhere |
- [x] **PASS at the headline bar z ≥ 6.5**, 3 seeds, **unanimous**: cap **75 shapes = 600 pairs** on all three seeds, confirmed on the full population (75/75 exact). Noise ceilings 5.072–5.127, so **margins of +1.37 to +1.43**. Zero wrong answers and zero never-written false accepts at every load from 25 to 1,000.
- **At the looser bar z ≥ 5.5** (published for comparison): cap 100 on 2 seeds, **75 on seed 2** — unstable — with noise margins as thin as +0.07. That instability is why the headline is 6.5.
- ⚠️ **This is not goal.md §4.** §4 asks how many shapes superpose at ≥95% retrieval with ≤1% false positives; T3 asks how many coexist with *zero* wrong answers. G1 in `PLAN.md` answers §4. Both numbers are published; neither replaces the other. |
| T4 Exact undo | 100 shapes loaded, save digest H0; 50 trials: write a new shape, decode it, erase using only the decoded fields, compare digest to H0 | digest equals H0 every time | 50 of 50 |
- ❌ **FAIL at the current headline bar z ≥ 6.5, 3 seeds** (rebuilt 2026-10-07,
  `gates.py T4`): **142/150** digests identical to H0 (seed 1: 49/50, seed 2:
  46/50, seed 3: 47/50). Every failure is a **refusal, 0 wrong** — the trial's
  decode declined one field (min_z 5.788–6.466, just under 6.5), so an erase
  using only the decoded fields could not be exact. Load 100 sits **above
  T3's cap of 75** at this bar, so refusal is exact-or-refuse working as
  designed: the reference's 50/50 is a property of the bar it was measured
  at (5.0, where cap = 100), not of the substrate alone.
- ✅ **PASS at the comparison bar z ≥ 5.5: 150/150** (50/50 on all 3 seeds),
  matching the reference above. Both bars published per PLAN §4.
- Disclosed repair: failed trials were restored to H0 only *after* the digest
  was recorded, never counted as success — 8/8 repairs landed exactly, so
  H0 is always reachable; the residue is exactly (true write − decoded erase).
- 🔎 **Diagnostic, pre-registered before it ran: T4 at base 75 — inside the
  cap — gives 150/150 at the same headline z 6.5 bar** (3 seeds), and the
  base-100 rerun reproduced 142/150 exactly, trial for trial. The
  load-above-cap diagnosis is confirmed: refusals, not undo, were the whole
  headline failure. (`substrate_gates.T4 :: diagnostic_at_load_75`.)
| T5 Forgetting | after each erase, decode the key; also decode 200 never-written keys | every field refused | 50 of 50 refused; 0 of 200 accepted; max noise z 4.73 |
| T6 Admission | write with verification (new shape plus old keys); on failure erase it and compare digest; compare sampling 16 old keys with checking the whole manifest; add a header budget of 800 pairs | rollback bit-identical; all accepted shapes exact | rollback identical; sampled check let one bad write through (124 exact, 1 refused); full manifest 116 of 116; budget 100 of 100 |
| T7 Projection, prototype plus delta | 100 sentences of 8 words decode to text; 5 prototypes of 20 fields; each instance stores 1 pointer to a prototype plus 3 own fields; compare capacity with flat 23-field records | exact projection; at least 2× flat | 100 of 100; flat 40 instances, by reference 200 (5.0×, every instance checked) |

### 5.3 What went wrong, in order

1. **Absolute thresholds failed.** I first used score ≥ 0.5 and a best-versus-second margin of 0.25. At 300 shapes only 8 of 100 were accepted and never-written keys were falsely accepted. The z-score read from the same row fixed both, because it adapts to load.
2. **My capacity estimate was wrong.** I predicted about D/25 = 2,600 pairs. Measured: 800. A field needs z ≥ 5 and z itself fluctuates by about ±1, so the mean must be near 9 for all 8 fields to pass. That gives D/81 ≈ 810.
3. **A timing bug.** I divided 250 recalls by 50. Time only the decode calls.
4. **Resonator network on a shared clay failed.** 31 of 40 composites recovered with nothing else loaded, 3 of 40 with 100 background shapes. Decode composites through roles and keep the resonator out of the gates.
5. **Sampled checks hid errors.** A 60-instance sample at 250 by-reference instances looked clean. Checking all 250 found 2 refusals. The real cap was 200.
6. **Sampled write verification is unsafe.** Checking 16 old keys per write let a degrading write through.
7. **Saturating counters break undo.** Use non-saturating int16 and refuse overflow.
8. **A 5-entry codebook gives a useless z.** The z-score needs enough other entries. I padded the prototype codebook to 64 entries.
9. **Ternary readout needs its own gate.** `sign(x)` costs signal-to-noise and gave confident wrong answers once load passed the cap, because refusal was switched off for that test.
10. **Sparsity did not help.** Sparse keys and atoms at 50%, 25% and 6% kept the same signal-to-noise and gave slightly lower capacity. All atoms at 25% was clearly worse.
11. **Superposing clays adds nothing.** Summing two clays is bit-identical to writing everything into one, and it refuses about half of 200 shapes. Hash-sharding across files is lossless.
12. **A gate whose tag omits the seed runs one experiment N times.** T4's
    first build used a fixed `tag="t4"`, so all three "seeds" produced
    byte-identical failures — same trials, same min_z — which showed up in
    the output itself before anything was recorded. The tag carries the
    content stream, so the seed must reach it: `tag=f"t4-s{seed}"`.

### 5.4 Side results worth re-checking

- [x] Sum two clays and confirm the result equals one clay written directly (bitwise). — **PASS, 3 seeds** (2026-10-13, `experiments/side_54.py`, `results/side_54.json`, ledger `side_results.s54`): 200 shapes split even/odd into clays X and Y, digest(X+Y) == digest(direct write) on seeds 1/2/3, zero write refusals, non-vacuity check (X+X) mismatched the reference as required. Design frozen in `derivation.md` §23 first.
- [ ] Hash-shard 200 shapes across 2 files and confirm all exact at 2 × 128 KB. — **RECORD: not all exact at the headline z 6.5** (2026-10-13, same run): **184/182/187 of 200** on seeds 1/2/3 (refusals only, **wrong 0**), clean 200/200 at z 5.0 and 198–200 at 5.5; structural bars held — one shard file per recall 600/600, 2 × 131,072 B. ~100 shapes/shard sits above the 75-shape cap at the headline: the same load wall S0 hit at 8 shards (disclosed pre-run in `derivation.md` §23); per the frozen rule the box stays unticked, and S0R at 16 shards (800/800) remains the landed sharding evidence.
- [x] Sparse atoms (sparse keys 25% and 6%, all atoms 50% and 25%) against the dense baseline at 100, 150, 200 shapes. — **RECORD, 3 seeds** (2026-10-13, same run): **wrong 0** over all 45 (arm, load, seed) cells; exact at load 100 — dense 94/96/97, key25 94/92/96 (≈ dense), key6 81/78/82, all50 76/80/82, all25 **34/25/37** (clearly worse). §5.3 item 10's "sparsity did not help" reproduces and "all atoms at 25% clearly worse" is confirmed. The pre-registered claim rule FIRED: key25 and key6 each scored the single stray exact 1/200 at load 200 seed 2 where dense read 0/200 — both counterexamples sit at the total-refusal floor; published per the frozen rule, not rationalised away.

## 6. Phase 2 plan

Recipe format: a concept's shape stores pairs `OP`, `ARG1`, `ARG2`. An argument is a primitive atom or the key of another concept. Evoking decodes the recipe, evokes the arguments recursively, applies the operator and returns the vector.

Build notes from Phase 1:
- Decode each argument against a union codebook of primitives plus concept names. Keep it at 1 to 2K entries at first.
- Keep every codebook at 64 or more entries so z is meaningful (the op codebook needs padding).
- Add a total-pair budget header and refuse writes beyond it.

### 6.1 Derivation gates (the main hypothesis)

*Bars, grids, seeds, z and the two pre-run decisions are frozen in*
*`derivation.md` section 8 (2026-10-09), written before any R0/R1*
*runner existed. Amend there, never here, and never after data.*

- [x] **R0. Depth.** 200 concepts at recipe depth 1, 2, 4, 8. — **PASS, 3 seeds** (2026-10-09, `experiments/r0_depth.py`, `results/r0_depth.json`, exit 0, 268 s).
  - Pass: 100% exact at every depth; breaking one link makes dependents refuse (100% refused, 0 wrong).
  - Record: time per depth (expect about 37 ms per level).
  - Result: **600/600 exact at every depth** (200 queried x 3 seeds at d = 1/2/4/8), refused 0, **wrong 0** at the verdict bar z* = 5.0 (derivation.md 8.1). Break-link erased one real link one level below the queried set: dependents refused **3/152/156/161 = 100%** with wrong 0 at d = 1/2/4/8, non-dependents exact 597/448/444/439, wrong 0. Restore returned M byte-identical to the pre-break digest with all queried exact again (R0.restore reported separately, derivation.md section 3). Storage 480/496/528/592 pairs against the 800-pair flat reference. 9,432 decodes at **24.2 ms/hop**; cold resolution 1/3/15/255 hops at d = 1/2/4/8 (PAIRS = 2 fan-out, disclosed in derivation.md 8.3), so per-level cost sits under clay.md's 37 ms reference. Diagnostics published, never the verdict: z 6.5 and z 4.5 both 600/600 exact, wrong 0.
- [x] **R1. Recipe size versus capacity.** Recipes of 2, 3, 4 pairs per concept in one file. — **PASS, 3 seeds** (2026-10-09, `experiments/r1_recipe_size.py`, `results/r1_recipe_size.json`, exit 0, 1,121 s).
  - Pass: at least 300 concepts per file, all exact, at 3 pairs or fewer (flat 8-field baseline: 100).
  - Record: concepts per file against pairs per recipe. Check every concept.
  - Result: cap per file at z* = 5.0 with every concept checked and **wrong 0** - **p=2: 400/400/500, p=3: 300/300/300, p=4: 200/200/200** (seeds 1/2/3). p=3 clears the 300 bar on every seed and p=2 clears it with headroom; p=4 recorded for the curve only, never a bar. **Flat 8-field control measured 100/100/100** at z 5.0 and 5.5 (50 at 6.5) - it reproduces clay.md's reference baseline exactly. Caps land at 800-900 stored pairs against the 800-pair flat reference, and pairs-per-concept scales inversely with concepts per file as the bar predicts. Recipe caps of 400-500 exceed the 256 live-handle cap: published per derivation.md 8.1, which rules that handles do not bind recipe concepts. Controls published, never a bar: flat arm evaluated offline at z 4.5/5.0/5.5/6.5 from one collection.
- [x] **R2. Verified derivation.** At write time derive the concept and compare with the source. Refuse and roll back on mismatch. — **PASS, 3 seeds** (2026-10-13, `experiments/r2_verify.py`, `results/r2_verify.json`, exit 0, 46.1 s; ledger `goal_gates.R2`; design frozen in `derivation.md` §24.1 first): **600/600 bad recipes refused** (200/seed over 4 equal corruption kinds × 50: filler-swap, relation-swap, deleted pair, duplicated pair), every rollback digest **bit-identical 600/600**, good-recipe control **600/600 kept and exact** (verification does not over-refuse), wrong 0. The dup kind is the load-bearing finding: `[isa→f:a, isa→f:b]` binds counters that read back **byte-identical to the source** `[isa→f:a, part_of→f:b]` (a repeated role stores the elementwise sum of its fillers), so decode-then-compare can never see the mismatch - write-time verification refuses it structurally as an undrainable recipe, and the rollback digest check confirms the clay never moved.
  - Pass: 100% of bad recipes refused; M bit-identical after rollback.
- [x] **R3. Dependency-safe forgetting.** Forget a primitive's recipe and a mid-level concept. — **PASS, 3 seeds** (2026-10-13, `experiments/r3_forget.py`, `results/r3_forget.json`, exit 0, 115.5 s; ledger `goal_gates.R3`; design frozen in `derivation.md` §24.2 first): the d=4 build, two removals per seed - one primitive link (pair 0 of a level-1 concept) and one whole mid-level recipe (both pairs of a level-2 concept). Dependents refused **770/770** (primitive 167/191/192, mid-level 87/41/92) with **wrong 0**; non-dependents exact 33/9/8 and 113/159/108, wrong 0; restore returned every dependent exact with M **byte-identical 6/6**. Refusal is genuinely structural, not a crosstalk artifact: the removed node's own decode drops below z\* and refuses, refusing the whole chain upward (measured per-level: level 1 1/1, level 2 4/4, level 3 4/4, level 4 167/167 refused on seed 1's primitive removal).
  - Pass: every dependent refuses; 0 wrong; re-adding the recipe restores them exactly.
- [x] **R4. Cost of depth.** Total recall time and refusal rate for depth 1 to 8 at 50% and 100% of the R1 cap. — **PASS, 3 seeds** (2026-10-13, `experiments/r4_depth_cost.py`, `results/r4_depth_cost.json`, exit 0, 875.7 s; ledger `goal_gates.R4`; design frozen in `derivation.md` §24.3 first): depths 1-8 × loads 200/400 (50%/100% of R1's p=2 cap 400) × 3 seeds = **48 cells, full population, wrong 0 at every cell**. Refusals appear only at load 400 (10 cells with 1-2 refusals, rate ≤ 0.5%; load 200 clean at every depth) - the load wall, reported as measured, never trimmed. Latency: median ms/query **35.6 → 45.3** from d1 to d8 at load 200 (38.6-44.1 at load 400); ms/hop **~30-35 flat in depth** (cold hops 2^d-1 = 1…255 published), so per-query cost grows with hop count exactly as the mechanism predicts and the per-hop cost does not compound. clay.md's ~37 ms/level CPU reference is met on the per-hop measure.
  - Pass: 0 wrong; latency and refusal rate reported.
- [x] **P0. Sentence production.** Compose a sentence as ordered slots with a derived word bound in (T7 + M1). — **bars frozen in `derivation.md` §25 (2026-10-13), before `experiments/p0_sentence.py` exists.**
  - Pass: all sentences read back exact in slot order; the derived slot word is present and never stored; forgetting any slot's ingredient refuses the whole sentence (no partial readout), 0 wrong; restore returns M bit-identical.
  - Result: **PASS, 3 seeds (run 2)** (2026-10-13, `experiments/p0_sentence.py`, `results/p0_sentence.json`, exit 0, 72.3 s; ledger `goal_gates.P0`; design frozen in `derivation.md` §25 before any runner existed): **450/450 sentences exact in slot order** (150 x 3 seeds) at z* = 5.0, refused 0, **wrong 0**; the dictionary itself was written to the clay and self-checked **59/59 exact per seed**; **450/450 surface verbs derived at readout and 0 stored** – codebook membership AND a direct cue of every surface verb **refused 450/450** (M1's provenance test, both clauses); readout re-cues the verb-stem entry and the rule's suffix leaf FROM THE CLAY, so erasing the stem entry (exact subtraction) refused **exactly the target sentence** on each seed (full-population re-probe: 149 exact, 0 wrong, 1 refused – ids 12/21/53); restore returned the clay digest **bit-identical** (T4) with all 150 exact. **Run 1 (same day, 20.0 s) is superseded**: it wrote no dictionary entries, erased the sentence shape rather than the verb-stem word, and probed provenance by membership only – disclosed in derivation.md §25.4 before run 2, bars unchanged. 150 sentences x 4 ordered slots (determiner | subject | verb stem | tense rule), single clay; k-shard latency disclosed from `experiments/diag_crossshard.py` – linear in files touched (1/2/3/4 files -> 1.00/1.96/3.03/3.89x) and decode-bound at 98%, non-binding; P1 freezes the cross-shard form (derivation.md §26).
- [x] **P1. Cross-shard sentence composition.** A sentence whose pieces live on k different 128 KB shard files. — **bars frozen in `derivation.md` §26 (2026-10-13), before `experiments/p1_crossshard.py` exists; runner named, not yet built (user-directed freeze-first).** — **PASS, 3 seeds** (2026-10-14, `experiments/p1_crossshard.py`, `results/p1_crossshard.json`, exit 0, 53.2 s; smoke 12/12 after two pre-verdict runner repairs, both disclosed in §26.4: the suffix-leaf name prefix was written `leaf_` where the frozen vocabulary says `suffix_`, and the dictionary self-check compared a rule entry against itself instead of against its own suffix-leaf row): **450/450 sentences exact in slot order** (150 × 3 seeds) at z\* = 5.0, refused 0, **wrong 0**, **and exact in every non-empty k stratum** (k = distinct files one composed query opens: strata 2/17/131, 2/20/128, **0**/27/123 — seed 3's k = 1 stratum is **EMPTY and disclosed as empty, the hash decides k not the runner**); 450/450 surface verbs **derived at readout**, 0 stored, 450/450 direct cues refused; dictionary self-check **59/59 every seed**, each entry from its own shard; **file-touch violations 0** — loads summed 429/426/423 = the exact sum of k over the 150 queries, so each query opened each of its k files once and no piece ever loaded another file; erase a verb-stem entry from **its** shard refused **exactly** the target sentence (ids 12/21/53, shards 15/11/8 — three different shards) with 149 exact and 0 wrong, and **bytes changed in exactly one file** each time; restore returned **that shard's digest bit-identical and all 16 file digests identical** with all 150 exact again. Substrate 16 × 131,072 B = 2,097,152 B per seed, **max 18 shapes in any one file** (against T3's cap of 75). **Latency, reported per k and never barred: FLAT in k** — 26.59 / 26.94 / 27.55 ms at k = 1/2/3 (seed 1), 30.85 / 29.53 / 30.84 (seed 2), — / 30.20 / 30.56 (seed 3): ≈ 0.4–0.5 ms per extra file against a ~9 ms per-piece decode, so I/O is ~1.6% of the query. This **supersedes the pre-freeze diagnostic's "linear in k" for sentence-scale claims** (that diagnostic varied the number of *pieces*; P1 holds pieces at 3 and varies only file-sharing) — §26.2 anticipated exactly this. P1 is also **faster than P0** (27.5–30.7 ms vs 40.8–42.0 ms median) despite touching up to 3 files, because load per file drops from 209 shapes to ≤ 18 and min z rises to 26.9–29.2.
  - Pass: all sentences exact in slot order per k stratum; derived verb present and never stored; erase a stem entry from its shard refuses that sentence with the other 149 exact; restore bit-identical; file-touch violations 0.
  - Result: **(pending)** 16-shard hash rule (S0/W0), k in {1,2,3} decided by the hash; per-k latency reported, never barred (diagnostic: linear in files, decode-bound at 98%).
- [x] **L0. Reasoning rules as recipes.** Transitivity and property-inheritance rules live in the same clay as the facts, written once; conclusions derived at readout. — **bars frozen in `derivation.md` §27 (2026-10-13), before `experiments/l0_reasoning.py` exists.**
  - Pass: all conclusion groups exact, conclusions never stored (write-log count + 120/120 vacuity refusals); erase a rule refuses only ITS conclusions; erase a premise refuses only ITS dependents; both restores bit-identical; wrong 0, over-refusal fails.
  - Result: **PASS, 3 seeds** (2026-10-13, `experiments/l0_reasoning.py`, `results/l0_reasoning.json`, exit 0, 42.8 s; ledger `goal_gates.L0`; design frozen in `derivation.md` §27 first, mechanism clarified in §27.4 before this runner existed): **120/120 group-queries exact** (40 x 3 seeds) at z* = 5.0, wrong 0 everywhere; write log **32 shapes / 52 pairs** exactly as frozen (facts + two rule recipes, no conclusion ever written); vacuity probes **360/360 refused** (max z 3.79 / 3.84 / 4.15 against the bar 5.0); erase R_T refused **all 20 tops-groups with all 20 props-groups exact** (rule-level dependency with specificity); erasing one leaf's premise refused **exactly its 2 groups** with the other 38 exact; both restores returned the clay digest **bit-identical** with all 40 groups exact again. Honest footnote, published not hidden: the 10-leaf smoke build saw one vacuity false-accept at z = 5.062 - the unwritten-key tail K1 documented for z 5.0 (clay.py `_verdicts`, whose default is 5.5); the frozen population's 360 probes stayed under 4.20, so no bar moved. Storage: 52 pairs against the 170-pair flat reference (reported, never barred).

### 6.2 Rules plus exceptions (the large-gain hypothesis)

- [x] **M0. Toy morphology.** 20 stems and 10 affix rules give 200 derived words; 10% are exceptions. Store the rules once, the stems, and only the exceptions. — **PASS, 3 seeds** (2026-10-11, `experiments/m0_morphology.py`, `results/m0_morphology.json`, exit 0, 146.7 s).
  - Pass: all 200 exact; stored pairs at most 25% of flat storage.
  - Result: **200/200 exact, refused 0, wrong 0 on every seed** at z\* = 5.0 (derivation.md 9.3), splits exception 20/20 and derived 180/180 per seed; stored **330 pairs = 20.625% of the 1600-pair flat reference** (bar 400), the frozen 170 + 8E build prediction at E = 20. Diagnostics z 6.5 and 4.5 also 200/200 with wrong 0. 5.2 / 5.4 / 5.9 ms per word; 3 distinct clay digests (seed-blindness guard). Run-1 runner bug disclosed in derivation.md 9.8 before the fix.
- [x] **M1. Unwritten-by-rule boundary.** Ask for a combination the rule allows but nobody wrote.
  - Record: whether it is evoked and whether the system labels it as derived, not remembered. This tests D1.
  - Result: **RECORD: evoked 180/180 per seed** from the excluded combinations - rule and stem present, word never written (vacuity guard held, 180 non-empty per seed), refused 0, **wrong 0**; provenance labels **{derived: 180, remembered: 0} on all 3 seeds**, read from the entry's own address flag with no shape_id (D1 as amended 2026-10-11). D1's label test is clean.
- [x] **M2. Exception drift.** Add exceptions until the saving falls below 2× flat. — **RECORD, 3 seeds** (2026-10-11, same run).
  - Record: the exception rate where the rule stops paying.
  - Result: **break at E = 79 on every seed** - 802 pairs, saving 1.995, exception rate 0.395 - exactly the pre-registered prediction (derivation.md 9.5), resolved on the grid rather than bracketed. Stored pairs matched 170 + 8E at every E on every seed; **wrong 0 across all 16 E x 3 seeds**. Past the break accuracy degrades by refusal, never wrong: first refusal per seed at E = 100/100/79 (970/970/802 pairs; at E = 100 exact 199/193/198), at E = 200 exact 62/65/69 with 131-138 refused - the onset sits just above the flat reference's own measured capacity (800 pairs = 100 shapes at z\* 5.0, R1's flat control). Published, never a bar.

- [x] **M3. Shape replaces bytes (table -> shape assignment, constant substrate).** Feed a 200-row x 8-field table; the scan assigns each row either shape-only (address, 0 pairs) or bytes (8 pairs); the clay stays 131,072 B while rows are answered by law-projection (resonance read of ONE stored pair) or stored decode. Arm B (store-all 1,600 pairs) is a record-only control. — bars B1-B6 frozen in `derivation.md` §28 (2026-10-14), before the runner existed. — **PASS, 3 seeds** (2026-10-14, `experiments/m3_shape_bytes.py`, `results/m3_shape_bytes.json`, exit 0, 156.1 s; smoke 52/52 first, after one pre-verdict runner repair: the pair counter counted write() calls, corrected to count bindings — the frozen 401 check unchanged): **wrong 0 across all 21 builds**; whole 200-row table exact from **1 stored pair** at E=0 (saving 1,600x), exact through E=100 (801 pairs); conforming rows exact at EVERY E (projection never degraded; law z 259 -> 6.0 as load went 1 -> 1,201 pairs); exceptions exact at E<=100, **refusal-only past the wall** (onset E=150 = 1,201 pairs), never wrong; pairs = 8E+1 counted from write() calls, zero conforming addresses written; scan/plant mismatch 0/21; saving break **E=100 = the frozen prediction exactly**; substrate **131,072 B at every one of the 42 builds**, one file. Arm B (RECORD): 93-112/200 rows exact in one box at 1,600 pairs (capacity wall), would need 2 files (262,144 B) flat. B6 (smoke): erase the law -> 150/150 conforming refused, exceptions unaffected; tampered law slot -> conforming WRONG, zero exact. Non-binding diagnostic `.artifacts/diag_m3_sequential.json`: sequential/time-sliced vs batched queries verdict-identical row-for-row, z bit-identical (max abs dz = 0.0), digest unmoved, sequential ~2.7-3.2x slower. Disclosures: unwritten-address z max 5.2149 at E=100 (K1's documented z-5.0 tail; routing is scan-based, grading unaffected); the law read itself fell below z* at 1,601 pairs on seed 1 (no conforming rows left to serve at E=200); seeded stand-in for idiosyncratic bytes (mechanism, not one-wayness).- [x] **M3R. Shape replaces bytes on REAL data (WordNet-derived rows).** The M3 mechanism on real corpus rows: 200-row windows of the E0 registry's (lemma, id) stream; the frozen law is same-synset projection (co-synset lemmas have byte-identical pointer fields — real duplication in WordNet); scan assigns base (bytes) vs derived (shape, 0 pairs); the morphology law is measured and disclosed as vacuous on this artifact (no surface plurals in data-file word lists — needs index.noun). — bars B1'-B6' frozen in `derivation.md` §29 (2026-10-14), before the runner existed. — **PASS, 3 windows** (2026-10-14, `experiments/m3r_wordnet.py`, `results/m3r_wordnet.json`, exit 0, 58.2 s; smoke 20/20 after four disclosed pre-verdict runner repairs — see §29's changelog): **wrong 0 across all 3 windows**; **derived fraction: 77/121/43 of 200 per window (40% pooled); corpus-wide same-synset conformance 89,319/206,978 = 43%**; W1 (79 base) answered **200/200 exact from 633 pairs**; W0 (985 pairs) 197/200 and W2 (1,257 pairs) 181/200 — refusals only past the 970-pair ceiling, never wrong; pairs = 8*base+1 counted from write() calls, zero derived addresses written; substrate **131,072 B at every build**, one file; Arm B (RECORD): 94-107/200 in one box; **L1 morphology 0/0/2 per window — the frozen no-plurals disclosure holds (index.noun needed for a real morphology law)**; B6' (smoke): erase base → its dependent refuses, erased row reads never-written, no other row harmed, restore exact; tampered base decode → derived WRONG. B2' evaluated with §29's qualifier: derived grade == base grade on all 241 derived rows (strict equal-count published per window).

### 6.3 Context matching

- [x] **C0. Similarity from shared structure.** — **PASS, 3 seeds** (2026-10-11, `context_gates.py C0`).
  - Pass: related pairs score at least 5× unrelated pairs (z-scores reported).
  - Result: related cosine **0.4999** (n 600) against unrelated **-0.0002** (denominator published, std 0.0039) – ratio far above 5· **z-separation 148**; sharing curve linear in k/8: k = 0 → 0.00, 1 → 0.125, 2 → 0.250, 3 → 0.375, 4 → 0.500, 6 → 0.750.
- [x] **C1. Noisy context lookup.** Flip 10%, 20%, 30% of a context vector and find the concept among 1,000 derived candidates. — **PASS, 3 seeds** (2026-10-11, `context_gates.py C1`).
  - Pass: top-1 at least 95% at 20% noise; 0 false accepts for contexts matching nothing.
  - Result: top-1 **1.000** at 10 / 20 / 30% noise, **0 false accepts** / 600 nulls; margin min-signal **0.600** – threshold 0.30 – max-null **0.018** (threshold not load-bearing); **1.27 ms/query** to score 1,000 candidates.
  - Note: scoring 1,000 candidates costs compute, not disk. Record the time.
- [x] **C2. Fuzzy headword.** A misspelled headword finds the right entry or refuses. — **PASS** (2026-10-11, `context_gates.py C2`).
  - Pass: 0 wrong across 500 misspellings.
  - Result: exact **460/500** (92%), refused **40** (37 ambiguous, 3 typo-is-a-word, 0 too-far), **wrong 0**; edit alphabet = the vocabulary's own 69-char inventory (WordNet lemmas carry `-`, `_`, `'`, digits, uppercase), so every drawn target stays one edit away – an a-z-only alphabet gave 1 spurious wrong (target `November_2`), disclosed and fixed before the verdict.

- [x] **C3. Context clay lifecycle (temporal medium).** A same-substrate clay as session-scoped working state: write through a bounded RAM write-log; overwrite = erase-by-log + rewrite; eviction = erase-by-log; session end erases every logged write and the digest must return to H0 — leak-freedom checked by digest (T4), not statistics. Leak probes of every session address after session end must refuse. — **bars C3-1..C3-5 frozen in `derivation.md` §30 (2026-10-14), before `experiments/c3_context.py` existed (freeze-first).** — **PASS, 3 seeds** (2026-10-14, `experiments/c3_context.py`, `results/c3_context.json`, exit 0, 174.1 s; smoke 10/10): **leak accepted 0, H0 mismatches 0, wrong 0, live refused 0 over 75 trials** (3 seeds × 25 trials; sessions A = 20 rows + 5 overwrites + 5 evictions, B = 15 rows); the digest returned bit-identical to H0 at trial start and both session ends on every trial; evicted rows, overwritten rows (old truth never accepted), and every post-session address behaved exactly as the bars demand; write-log count asserted throughout — 0 violations, max 15 live entries = 960 B derived log vs 31.5 MB naive tensor log (Gap 4's undo-cost record). REPORT-ONLY, disclosed in §30's changelog and never a bar: a mid-session-B bleed probe (erased session-A addresses while B is resident) accepted 0 but peaked at role-z 4.999 / 5.396 / 4.834 — K1's z-5.0 tail is real at single-role level; the 8-role conjunction held everywhere.

### 6.4 Supporting gates

- [x] **S0. Sharded dictionary.** Hash the headword to one of 8 files, 800 entries.
  - Pass: 800 of 800 exact; one file touched per recall; total 8 × 128 KB.
  - Result: **FAIL as measured 2026-10-12** (`experiments/s0_shard.py`, 105.1 s, exit 1; `results/s0_shard.json`, ledger `substrate_gates.S0`), 3 seeds, full population: exact **743 / 746 / 745 of 800** at the headline z 6.5 (2,234/2,400), refused 57/54/55, **wrong 0**. Both structural bars **held** — one file touched per recall **2,400/2,400, 0 violations**; bytes **8 × 131,072 = 1,048,576 per seed**. Refusals track per-shard load exactly (loads 94/113/110/86/105/97/97/98 → refused 2/18/15/1/9/4/3/5, seed 1): 86–113 entries per file = 688–904 pairs exceeds the measured exact cap (T3: 75 shapes = 600 pairs at 6.5), so this is a load wall, not a sharding defect. Diagnostic z 5.5 (cannot pass/fail): 796/797/796. Box stays unticked, bar unchanged; the shortfall was disclosed pre-run in `derivation.md` §12, and any change (shard count, payload, per-representation z) is a user decision.
  - **REVISION - PASS 2026-10-12** (user decision, `derivation.md` §14: 16 shards, everything else unchanged; `experiments/s0_shard.py --shards 16`, 121.8 s, exit 0; `results/s0_shard_r16.json`): exact **800/800 on every seed** (2,400/2,400) at z 6.5, refused 0, **wrong 0**; one file per recall 2,400/2,400 (0 violations); bytes **16 × 131,072 = 2,097,152 per seed**; per-shard loads 38–63, all under the 75-shape cap. The 8-shard FAIL above stands as measured. **Box ticked under the revised design.**
- [ ] **B0. Block-code sparsity.** Fixed blocks, binding by shift inside a block.
  - Pass: capacity at least 1.3× dense at the same D. Otherwise drop it and record the negative result.
  - Result: **FAIL as measured 2026-10-12** (`experiments/b0_blockcode.py`, 148.4 s, exit 1; `results/b0_blockcode.json`, ledger `substrate_gates.B0`), 3 seeds, full population at every grid point N ∈ {50, 75, 100, 125, 150, 200, 256, 300, 400}: **cap dense 75 → cap block 50 on every seed** (ratio 0.667 against the 1.3× bar) — fixed-block shift binding is WORSE than dense binding at the same D, so the scheme is **dropped** per this box's own instruction. **wrong 0 at all 54 grid points**; the dense arm reproduces T3's cap of 75 exactly on all 3 seeds (machinery cross-check). The section-13 prediction (equal capacity under ideal noise) was optimistic: scoring inside a 1,024-dim block costs more z separation than the block structure saves in crosstalk. Bar unchanged; nothing tuned.
- [ ] **D0. Scale with D.** Repeat T3 at D = 131,072 and 262,144.
  - Pass: cap within 15% of linear (about 2× and 4×).
  - Result: **FAIL as measured 2026-10-12** (`experiments/d0_scale.py`, 503.4 s, exit 1; `results/d0_scale.json`, ledger `substrate_gates.D0`), 3 seeds, full population at every grid point: caps **150/125/150** at D = 131,072 (bar 128) and **300/325/275** at D = 262,144 (bar 255). Seed 2 missed the 131k bar by one refused field (exact 149/150 at N = 150 → cap 125); every other seed passed both bars, and the 262k caps average exactly 300 = the linear prediction. **wrong 0 at all 39 grid points.** Reading: capacity IS linear in D within boundary noise (mean 131k cap 141.7 = 94.5% of linear; mean 262k cap 300 = 100%), but the bar is per-seed and seed 2 is a genuine miss — published as measured, nothing tuned, box unticked. Decode cost (published, not barred): 17–18 ms/shape at 131k, 29–34 ms/shape at 262k — 2× D costs ~1.8× time, the first data point on derivation §10.7’s bigger-D speed question.
- [x] **K0. Churn.** 5,000 write-and-forget cycles with periodic full recall. — **PASS, 3 seeds** (2026-10-07, `gates.py K0`).
  - Pass: M bit-identical to baseline after each forget; no counter drift; 0 wrong.
  - Result: 15,000 cycles total — **drift 0 after every one of the 5,000 forgets
    per seed** (post-forget sha256 == H0); 10 full recalls per seed at cycles
    500…5000 → **2,250/2,250 shape recalls exact, 0 refused, 0 wrong** at the
    headline bar. No clay.md reference number exists — this build's first run,
    bar pre-registered in the runner before the code ran.
- [x] **K1. Margin.** The T5 noise z was 4.73 against 5.0.
  - Pass: z threshold of at least 5.5 with the same cap, or the trade-off documented.
  - Result: **2026-10-12 — dual record (G4 pattern)** (`experiments/k1_margin.py`, 3.0 s, exit 1; `results/k1_margin.json`, ledger `substrate_gates.K1`), offline re-evaluation of the T3 collect-once cache over **8 seeds × 14 loads** (nothing re-decoded): the strict *same-cap* clause **FAILS on 5/8 seeds** (caps@5.0 = 100/100/125/125/125/125/100/100 vs caps@5.5 = 100/75/100/100/100/100/100/100 — raising 5.0→5.5 costs ≤25 shapes of cap); the *documented-trade-off* clause **holds**: z 5.0 costs **41 false accepts + 1 wrong** over the 8 seeds, z 5.5 costs **1 FA, 0 wrong**, z 6.5 (headline) costs cap to **75 on every seed** and buys **0 FA, 0 wrong** everywhere; noise ceiling **6.0453** over 8 seeds (24-seed run: 6.402), so the headline 6.5 sits above the noise ceiling with margin. **Box ticked on the documented-trade-off clause; same-cap_strict recorded false.** T5’s margin question is now measured, not asserted.
- [x] **K2. Ternary readout.** Give it its own calibrated gate.
  - Pass: exact-or-refuse at the same load as the integer readout, or document the loss and drop it.
  - Result: **PASS 2026-10-12** (`experiments/k2_ternary.py`, 53.3 s, exit 0; `results/k2_ternary.json`, ledger `substrate_gates.K2`), 3 seeds × loads {25, 50, 75, 100}, refusal ON: calibrated z (smallest grid z with wrong 0 and unwritten-key FA ≤ 1%, the G-R1/G-R8 rule) = **4.5**; at z 4.5 every seed reads **75/75 exact at load 75** (the integer cap) — seed 3 even reads 100/100 at load 100 — **wrong 0 at every (seed, load, z) point**, FA ≤ 0.5625% at the operating point. The ternary readout **needs its own z**: at the headline 6.5 it would refuse 10–12 of 75 at load 75 (median stored z ~8.5, min ~5.5) — sign() costs margin, not correctness. Exact-or-refuse at the same load as the integer readout — **not dropped.**

### 6.5 Dictionary demonstration (final)

- [x] **W0. End to end.** Headwords as keys, definitions as recipes or rules, sharded across files.
  - Report: entries evoked exactly, file count, total bytes, recall time, refusals, and the same dictionary compressed as plain text for comparison.
  - Pass: stated honestly even if the clay is bigger than plain text. The claim is fixed size, exact undo and refusal, not compression.
  - Result: **PASS 2026-10-12** (`experiments/w0_dictionary.py`, 133.2 s, exit 0; `results/w0_dictionary.json`, ledger `substrate_gates.W0`), 3 seeds, full population: **800/800 exact every seed (2,400/2,400)**, refused 0, **wrong 0**; 16 shard files × 131,072 = **2,097,152 B per seed**, exactly one file touched per recall (2,400/2,400, 0 violations); median recall **42–43 ms/entry**. Plain-text comparison, published as the box demands: the same dictionary as TSV = **38,496 B** — the clay is **~54× BIGGER** than the text (generator storage = the 800-headword list, ~10 KB). Fixed size, exact undo and refusal — not compression, exactly as this section states. Headwords from the E0 lemma list; definitions = flat 3-pair recipes (R1 p=3 format) at the headline z 6.5. **The final gate of §7’s order: ticked.**

### 6.6 Thinker driver

- [x] **X0. Compose → validate → refuse, one synthetic math/code domain.** A thinker query driver over 12 named constants + 4 operators: decompose the expression tree into post-order sub-queries, dispatch cues only graduated concepts (registry-structural refusal for sealed/unknown — no clay read), compose from the DECODED values and op codes, validate by fresh re-decode + recompute before emit, refuse structurally on any failure. — bars X0-1..X0-5 frozen in `derivation.md` §31 (2026-10-14), before `experiments/x0_thinker.py` existed (freeze-first). — **PASS, 3 seeds** (2026-10-14, `experiments/x0_thinker.py`, `results/x0_thinker.json`, exit 0, 25.8 s; smoke 19/19 first): **wrong 0 and 0 partial emissions over 150 queries**; **90/90 answerable exact**; **60/60 unanswerable refused** (per seed 10 unknown + 5 sealed + 5 mixed; mixed queries record both causes present); X0-5 sub-query count == node count on **150/150**; cue log **494 cues, 0 to sealed/unknown, 0 violations**; graduation at loop 1 on every seed; zero-divisor rejections 1/1/0 disclosed; X0-4 (smoke): a tampered compose-path leaf decode made the validator refuse, never emit. ms/query published (dispatch 83–89, validate 72–80, decompose/compose <0.01 — per-node decode dominates). Disclosures: node counts are 3/5/7 (binary trees; the frozen 2–7 read as a bound), and validation re-decodes operator cues as well as leaves (stronger than §31's leaf-only text).
- [x] **X1. Thinker domains 2 and 3 (language, reasoning) + the GAP-9 cross-clay handoff rule.** Two clays — `LCLAY` (language: word formation, M0/P0's mechanism) and `RCLAY` (reasoning: L0's conclusion groups, rules co-located with their facts as L0 measured them). The thinker loop runs across both under a FROZEN handoff rule: **the only value that crosses a clay boundary is a NAME STRING**, composed in the source clay and resolved through the TARGET's own registry to the target's own address. — bars X1-1..X1-9 frozen in `derivation.md` §32 (2026-10-14), before `experiments/x1_thinker.py` existed (freeze-first). — **PASS, 3 seeds** (2026-10-14, `experiments/x1_thinker.py`, `results/x1_thinker.json`, exit 0, 19.1 s; smoke 24/24): **162/162 answerable queries exact — 18 L + 18 R + 18 X per seed — wrong 0 everywhere**; **36/36 refusal-class queries refused with the DECLARED cause** (sealed/unknown source, sealed/unknown target), **0 partial emissions**, and **0 handoff hops produced by a refused source**; **vacuity 219/219** (73 never-written probes per seed across both clays, **0 false accepts**); cue discipline **1,702 cues per seed, 0 violations**, every cue inside its own clay's namespace; handoff log **strings only, 0 non-string hops** of 60/seed — `handoff()` is typed `str -> str` and the target always resolved into R's namespace; accounting **sub-query count == node count, 0 violations**; X1-7 (smoke): a tampered compose path in **each** clay made the validator refuse, never emit; X1-8: erasing one `wprop` row (`x1r-wprop:s00ed`) refused **exactly** the 3 dependent X-queries with all others exact, wrong 0, and the clay digest returned **bit-identical** (T4); X1-9: every non-empty-battery concept graduated at loop 1, and per domain `graduated ∪ sealed` is a **disjoint, complete** partition (L 16+2 of 18; R 24+2 of 26). Store: L 16 shapes/16 pairs, R 28 shapes/44 pairs; **both codebooks padded to 64 entries** per clay.md §5.3 item 8 (P0's 59 unpadded not repeated). Min z 30.4–50.7 against the 5.0 bar. **The measured handoff cost: ~1.2–1.7 ms per hop** (0.07–0.10 s over 60 hops/seed) against ~15.9 ms per dispatch cue and ~16.5 ms of validation per query — so Gap 9 rule (a)'s "encode step per hop" is real but **cheaper than a single clay read**, which is the cost argument Gap 9 asked for. Disclosures: `LCLAY`'s population is seed-INDEPENDENT by construction (fixed stems/rules, no seed-drawn draws), so L's three seeds are three identical measurements and only R varies across seeds; node counts are L 3 / R 8 / X 3 (implementation-disclosed, §32 left them to the runner); H-b1's 6 items are the same 6 forms the X sweep walks 3× each.
- [x] **X6. The revocation path (§3.3 step 7), and the queue that must stay inert.** Does a query-time validation failure revoke a graduated concept, make it refuse structurally, queue its battery item *inertly*, and resolve only through a pre-registered re-calibration pass? — bars X6-1..X6-7 frozen in `derivation.md` §37 (2026-10-14), before `experiments/x6_revoke.py` existed. — **PASS, 3 seeds** (2026-10-14, `experiments/x6_revoke.py`, `results/x6_revoke.json`, exit 0, ~2 s; smoke 8/8 after one pre-verdict counter repair). The step-7 claim is decomposed into **four separable parts** and each is barred: **C1** a query-time validation failure revokes **exactly** the concept whose leaf failed (2/seed; the other 6 stay `graduated`); **C2** a revoked concept refuses — **0 cues to a revoked address across the whole post-revocation sweep**, and a query needing one refuses **whole with 0 partial emissions and zero clay reads**; **C3** the queue is **inert**: the failing item is queued exactly once and **no harvest counter advances while the queue is live**; **C4** resolution happens only through the **pre-registered** re-calibration pass, which drained the queue to **0** with both revoked concepts re-graduating **and correct when cued**. **The anti-ad-hoc-retilt bar (X6-3): revocation moves ZERO clay bytes** — the digest is bit-identical immediately before and after every revocation, which is exactly what an in-query re-tilt could not do. **X6-6 makes the refusal meaningful rather than lucky: after revocation the concept's clay data is INTACT — a direct read of its own key still graduates it on its own — so the refusal is provably the registry's doing and not coincidental breakage.** A validation failure is produced honestly by changing the clay *between dispatch and validation*, since decode is deterministic and a fresh re-decode cannot otherwise disagree (X0's X0-4 probe, X2's A4(c)); nothing is emitted, because validation precedes emit. Emission wrong 0; 6 control queries per seed all emitted; the episode's undo returns the baseline digest bit-identically. Disclosures per §37.7: X6 shows revocation is **safe and mechanical, not that it is the RIGHT response** — that needs a real error stream; and queue exhaustion/scheduling policy, revocation by a non-validation cause, any gradient comparison, and cross-clay revocation all remain unmeasured.
- [x] **X5. The harvest and SEAL path, in the clay.** Does `PROPOSED_THINKER` §3.2's calibration loop work when a concept genuinely fails to graduate — and does the clay's undo identity survive a retilt? — bars X5-1..X5-7 frozen in `derivation.md` §36 (2026-10-14), before `experiments/x5_harvest.py` existed. — **PASS, 3 seeds** (2026-10-14, `experiments/x5_harvest.py`, `results/x5_harvest.json`, exit 0, ~5 s; smoke 8/8 after **three** pre-verdict repairs, all disclosed in §36.8). G-R5's landed `ternarize`, harvest difference form `role ⊗ (V_target − V_wrong)` and per-dim strict-majority seal are **imported, not reinvented**; the novelty is that the core now lives **in the clay** as the concept's filler, so a harvest is a real erase+write and SEAL is a real clay write. Per seed: **4 graduated / 3 sealed / 1 `battery_empty`** (published, excluded from the denominator), a disjoint complete partition. **The harvest fires and does real work:** 5 concepts fail at loop 1, harvests total **147–152** across **49–50 events**, and the two THIN concepts — which failed at loop 1 on a *threshold* (z under bar), not a conflict — **graduated after 6 harvests at loops 4 and 7**, so X5-5 has genuine instances rather than being vacuous. **Emission wrong 0** across every concept a driver cues, with calibration-internal `wrong` (350/seed) counted as the harvest's *fuel* rather than failures. **X5-4: every sealed concept refuses structurally when cued — it never emits** (0 partial emissions), since only graduated concepts are ever cued. **X5-6, the reason the core lives in the clay: erasing every concept's final pairs returns the digest bit-identical to before the concept existed (max |M| = 0), so a clay-side retilt is fully reversible under T4.** Conflicts behave exactly as the mechanism predicts — an `m > 1` shared-role group yields one decode row, so at most one of its targets can be exact, GC can never reach 1.0, and the harvest can only resolve a conflict into a *winner* (sealed masked fractions 0.875–0.940, i.e. the strict majority masks most dims off). Disclosures: three pre-verdict repairs (the clay's `decode` returns the **filler**, so the filler must be `role ⊗ core` or every probe scores ~0 at z 2.57; `uninstall` must erase the *installed* core, not the current one, or a retilt leaves residue; and the frozen "k items on one role" population was inexpressible since `decode` returns one row per role — corrected in §36.8 before any verdict data). Not measured per §36.6: the revocation path (§3.3 step 7), harvesting under the capacity wall, G-R5's gloss-surface battery semantics, a merely *slow* seal seed, and `battery_empty` beyond a count.
- [x] **X4. The SIGN representation, closing the silent wrong.** Can a negative number be represented so the positive-magnitude silent wrong is *structurally* impossible rather than merely not-yet-tripped? — bars X4-1..X4-8 frozen in `derivation.md` §35 (2026-10-14), before `experiments/x4_signed.py` existed. — **PASS, 3 seeds** (2026-10-14, `experiments/x4_signed.py`, `results/x4_signed.json`, exit 0, 1.9 s; smoke 9/9 after two pre-verdict repairs, both disclosed in §35.8). **The landmine, stated:** `digits_of(n)` is `str(abs(n))`, so a negative written under a positive address would read back as the positive magnitude. Nothing in the repo had tripped it — X2's recall guard skipped negatives and no negative literal was ever written, so negatives simply **refused** — making it a landmine with no guardrail rather than a bug that had fired. **The frozen fix:** (1) the **sign lives in the ADDRESS** — `mc:num:-247` and `mc:num:247` are different addresses, so a negative's magnitude can never be read from a positive's; (2) digit rows stay magnitude-only; (3) a negative carries exactly one extra pair under `mc:sign` → `sign:neg`; (4) **the reader REQUIRES the sign row for a negative address** and refuses if it is absent — the load-bearing clause. Two's complement was rejected because it would leave `abs` as the only route by which a negative can be misread, which is precisely the route being closed. **Results: wrong 0; 72/72 signed literals round-trip exact** (24 per seed: 17 non-negative re-checked plus 7 negative); **X4-3 21/21** — erasing only the sign pair made every negative read **REFUSE with `missing_sign`**, never the positive magnitude; **X4-4 21/21** — a bare-digit write under a negative address (the second route to the same silent wrong) also refused; **X4-5 4/4** — capability reopened: `sub` producing a negative is exact and a **negative prior result can now be stored and recalled**, both impossible before this gate; X4-6 erase/restore of a negative returns the digest **bit-identical**; X4-7 vacuity 12/12 with 0 false accepts on unwritten magnitudes and unwritten negatives; X4-8 cue discipline and accounting clean. Disclosures: rational prior results are still out (a `Fraction` is not a digit row, so it refuses), mode B stays refuted (X4 changes the *representation*, not the computation), and the **depth × operator cross is now unblocked but deliberately not run here** — mixing a capability gate into a safety gate dilutes both.
- [x] **X3. Depth.** Does the third clay stay exact-or-refuse as expression DAGs deepen to 64, where is the onset, and does the addressed prior-result store buy anything at depth? — bars X3-1..X3-7 frozen in `derivation.md` §34 (2026-10-14), before `experiments/x3_depth.py` existed. — **PASS, 3 seeds** (2026-10-14, `experiments/x3_depth.py`, `results/x3_depth.json`, exit 0, 28.5 s; smoke 14/14 after one pre-verdict repair: the `balanced` builder over-counted nodes): **42/42 cells exact, wrong 0, refusal onset NONE through depth 64** — the first `depth`-free result in the program and the direct answer to PLAN §6.4's named risk. Depths {1,2,4,8,16,32,64} x shapes {LEFT spine, BALanced}, two arms (EMPTY-STORE and RECALL), at z\* 5.0. **z is essentially FLAT with depth** (21.775 at depth 1 → 20.741 at depth 64; overall min **19.288–19.54** against the 5.0 bar), so **G-R2's z-margin worry does not reproduce in mode A** — and the reason is structural: depth adds *reads*, not *load*, because a fixed leaf pool keeps MClay's distinct-shape count constant. **Reads are governed by NODE COUNT, not chain length**: LEFT and BALANCED have byte-identical read counts at every depth (5/5, 7/7, 11/11, 20/20, 40/40, 78/78, 156/156 at seed 1), so a 64-long chain costs exactly what a 7-long chain costs. Latency tracks reads at ~4.5 ms/read (704 ms at 156 reads). **Recursive prior-result recall works and its saving is structural, not uniform**: on the LEFT spine the largest cached subtree **subsumes** the smaller ones, so one maximal recall replaces the whole tail — 176 → **91 reads at depth 64 on seed 2** (a 48% cut, 833 → 417 ms) — whereas on the BALANCED tree the smaller balanced trees are **not** subtrees of the larger one, so it saves only ~6 reads. X3-7 holds everywhere: recall **never increased reads and never produced a wrong**. Disclosures: ops are **add/sub only** (mul explodes values to hundreds of digits by depth 64, fdiv adds a zero-divisor axis — both declared out, so the depth axis is pure chain length); depth beyond 64, operator variety crossed with depth, cross-clay at depth, and negative literals (out since X2) all remain unmeasured per §34.7.
- [x] **X2. The THIRD CLAY (math/code) merged with CACE, plus the bridge domain.** Three clays — `LCLAY` (extended with bridge rows), `RCLAY`, and a new `MCLAY` (digits, operators, multi-digit numbers, bound variables, prior results) — running the thinker loop plus PLAN §6's CACE postures under a frozen exact kernel. — bars X2-1..X2-13 frozen in `derivation.md` §33 (2026-10-14), before `experiments/x2_math.py` existed; PLAN §6's draft-only non-action lifted by user directive the same day. — **❌ FAIL AS MEASURED, refuted on mode B alone — 10 of 13 bars PASS, identically on all 3 seeds** (2026-10-14, `experiments/x2_math.py`, `results/x2_math.json`, exit 1, 67.5 s; smoke 16/16). **PASSING:** A0 symbol grounding **30/30**; A1 arithmetic **30/30** and A2 algebra **20/20** and A3 calculus **20/20** against an independent `int`/`Fraction` recompute — **210/210 exact, 0 wrong, 0 refused** across all three symbolic classes; bridge **10/10** word→operator→compute exact and **10/10 unbridged words refused at the seam with ZERO cues into MClay** (Gap 10's ruling made measurable); three-clay **45/45 exact**, crossing **two** clay boundaries per query (R→M for the recalled operand, L→M for the bridged operator), every hop a name-string under rule (a); vacuity **24 probes/seed, 0 false accepts** across all three clays; cue discipline 0 violations with **0 non-string hops** of 40/seed; accounting **0 violations of 70**; X2-8 hand-in-hand all three sub-bars measured and non-zero — the exact-core-only control **answered 4** unbound-symbol expressions where the clay **refused 4** (a refusal the control has no path to), prior-result recall served **4** subexpressions as single-shape reads, and **3/3 injected tampered prior results were caught by a clay re-decode + recompute in BOTH mode A and mode C, 0 wrong emitted**; X2-12 erase of a prior-result row refused exactly its dependent with the other 4 exact and MClay's digest **bit-identical** on restore. Min z 17.4–19.6 against the 5.0 bar. **FAILING, all three on mode B:** X2-1 (wrong 0), X2-4 (B1 must be exact), X2-5 (mode-B wrong 0). **THE MEASUREMENT: the clay DOES hold the elementwise sum — the probe score doubles from 1.0056 on a single write to 2.0107 on two writes, the exact superposition signature — but it CANNOT READ the sum as a distinct answer, because the sum vector CONTAINS its operands.** Only 15 of 20 single-write non-vacuity controls avoided falsely reporting a sum: 3+4 reported `sumval:6` when the true sum is 7, 8+7 reported 16 when it is 15. B1 8 exact / 2 wrong, B2 4 exact / 4 refused / 2 wrong. **Conclusion recorded, not softened: mode B ("the clay computes") is refuted on this substrate at D = 65,536; a codebook closed under addition is not separable from its own components, so the exact kernel must compute and the clay must orchestrate — mode A is the load-bearing design.** PLAN §6.4's named risk (carries) is now settled with evidence rather than left as a worry. Disclosures: negative literals are **out of scope** and the quadratic uses a factored solve, because `digits_of` takes abs and a `mc:num:-1` row would have silently read back as `1`; `negated` is excluded from the three-clay compose (binary table) and exercised in A2/A3 instead; one warm-up expression was skipped because its exact `Fraction` result cannot be stored as a digit row; four bars were **corrected pre-verdict** and disclosed in §33.11 (X2-3 was a tautology, X2-5 demanded a refusal and so punished success, X2-8(c) predicted mode A would go wrong, X2-11 counted logical nodes instead of clay reads).

## 7. Order of work

1. Rebuild Phase 1 (T0 to T7), matching the reference results within a few counts.
2. R0 and R1. If recipes cannot reach 300 concepts per file, the derivation hypothesis is weaker than hoped and the rest changes.
3. M0 to M2. This is where a large gain could appear.
4. C0 to C2 once derivation works.
5. S0, B0, D0, K0 to K2 as supporting work.
6. W0 last.

After each gate, record counts. Never tick a box on a sampled result alone.

## 8. Open decisions

- [x] **D1.** DECIDED 2026-10-09 (user): **a shape generated during training counts as written — and its `shape_id` is PRODUCED BY clay and HARVESTED when the shape forms, never stored in the clay.** Standing, user verbatim: *the clay is not storing the memory of the shapes; the clay remembers how to become the shape.* The id is the cue (resonator) that tells clay what to become: once a shape is formed during training its id is harvested into the GENERATOR-side registry, and `atom(shape_id)` later cues the clay to become that shape again. M1 labels derived results as derived from harvest provenance — the clay itself holds only bindings. Unblocks M0–M2 together with D2.
  - **AMENDED 2026-10-11 (user): `shape_id` is not required as the clay's address.** Measured (`experiments/diag_cue_address.py`, diagnostic): keying on `atom("key:" + shape_id)`, on `atom("key:" + word_id)` or on `atom("key:" + frame_of_word_ids)` gives **identical counts at every (seed, z)** - 450/450 exact per arm, wrong 0, mean z 12.74-12.86 - with 540/540 unwritten cues refused, because the key atom is SHA-256 of its string. The address must be **unique per shape**: 8 shapes under one shared word read **wrong** at z 6.5, not refused. So D1's `shape_id` survives **only** as (i) the cue clay emits at harvest, (ii) the 1-byte binding handle of D2 / encoding §11.4, (iii) the provenance tag M1's label reads (clay.md §6.2: "derived, not remembered") - all registry-side, none of them the address. M1's provenance flag and the duplicate-write guard are anchored to **the entry's own address** (word or frame), not to an allocated token. Open follow-on: **D4** below.
- [x] **D2.** DECIDED 2026-10-09 (user): target payload = **sentences and facts** (LLM-like), which picks the recipe format for R0/R1: the sentence framing `EN[id id ...]` (encoding.md §3) plus fact records. Declared with the decision — scope expansion: clay is to act as an **expert** as well as mold concepts: a registry of harvested shape_ids, bindable so a combination of shapes resolves into ONE concept; shape_ids are the system's *weights* (lightweight, ≤ 1 byte preferred, easily updateable) and, per D1, live only outside the clay. Speed explicitly deferred: Python proves the design, **Rust is the target runtime**. The ≤ 1-byte width vs encoding.md §11's locked 6-base-36 ids is logged in encoding.md §12; its scope was resolved the same day, user choice: two-level — global 6-char base-36 names kept, the cue clay emits is a 1-byte live handle (256 live shapes per clay/expert scope); encoding.md §11 point 4, §12 log.
- [x] **D3.** DECIDED 2026-10-09 (user): **declined — no global z lowering; exact-or-refuse stands at layer 1 (headline z = 6.5).** Evidence weighed (brief of the same day): the whole ladder buys only 75 → 200 concurrent shapes — 6.5: 75 exact, 0 wrong / 0 false accepts, +1.37 margin, stable across 24 seeds; 5.5: 100 with 4 false accepts per 120 checks and an unstable cap; 5.0: 65 false accepts + 1 confident wrong; 4.5: 200 at 96.95% retrieval / 0.36% FP = goal.md's loose bar only. Meanwhile the live set is already capped at 256 by the 1-byte handle decision (encoding.md §11 point 4), lifetime knowledge is registry-side and z-independent (goal §10's 10⁶ untouched by z), and speed is measured independent of both K (G-R6: flat ≤ 15,360) and live N (G-R7: 0.89–1.23× over N = 1→256). Capacity therefore comes from sequential reuse plus per-representation recalibration (established: 5.0 ternary, 4.5 hops, 4.5 layer-2 with published wrongs); wrong stays 0 at layer 1 — rule 2: a wrong is worse than a refusal. No wrong=0 bar changes anywhere.

- [ ] **D4.** ADOPTED 2026-10-11 (user): **flat adaptive model - claim "learning with 0 bytes, aside from its vocabulary."** The user wants `shape_id` droppable in future and proposed **a layer that holds a shape's signature without the shape_id byte footprint - a clay-like hypervector addressed by shape signature rather than by an id token** ("a clay for shape_ids"). Status: **designed (derivation.md §10), ADOPTED 2026-10-11 (user), and BOTH GATES PASSED 2026-10-11 (D4-0 registry, D4-1 sig-erase).** D4-1 measured (results/d4_erase.json): erase-from-decoded-fields restores the baseline digest **150/150 trials** (50 x 3 seeds) at the headline z 6.5 and at the operating cap 75, **wrong 0**, recall **225/225 exact** at cap; duplicate-sig re-write refused **225/225** with the clay byte-identical; the synthetic collision guard (decode-and-compare mismatch) refused with the clay intact on all 3 seeds; the mutation check (a wrong-field erase) moved the digest, so the bar is not vacuous. **This measures the erase == recall limitation as SAFE at the operating cap** (the concern the user raised): decode always succeeds within capacity, so erase-from-decode always works; the limitation only binds past load, which the system structurally refuses to enter. D4-0 measured (results/d4_registry.json): **117,659/117,659 unique signatures**, collision guard holds; a fresh process regenerates every address **byte-identical** (sig + atom digests match the parent); packed artifact **2,662,959 B** (bar 2,800,000) with **0 stored address strings**, 8,749,677 B under today's registry 11,412,636. One design constraint the run surfaced: the canonical payload **must be the pointer `pos:offset`** – a lemma-only payload collides (105,738 distinct for 117,659 entries; 7,923 groups / 19,844 entries share a pos+lemma-set), so uniqueness comes from the corpus pointer, not the gloss. M0-M2's bars name no shape_id. Measured facts that bear on it (`experiments/diag_cue_address.py`, byte audit of `.artifacts/e0_registry.json`): the address string is free - SHA-256 of it *is* the key, so a signature works as well as a name **as an address**; an address must be unique per shape (arm D: 8 shapes under one shared word -> confident wrong at z 6.5); and the byte budget motivating the ask is the registry, 10.88 MiB of which ~74% is JSON encoding overhead, ID strings 1.53 MiB and 100% derivable from array position, lemma floor 1.63 MiB, clay fixed 131,072 B. Open sub-questions: (a) what a signature *is* - the shape's own frame? a digest of it? - and how uniqueness is guaranteed or refused; (b) where M1's provenance flag lives if no id exists; (c) how erase-invertibility (encoding §11.1, id -> fields) survives without an id-to-fields map; (d) whether the 1-byte binding handle is replaced by, or rides on, the signature layer.
  - **DESIGN FILED 2026-10-11, ADOPTED 2026-10-11 (user):** signature addressing - the address is `atom("sig:" + hex(SHA-256(canonical payload)))`, so no id string is stored (byte audit: ID strings 1,529,567 B, 100% derivable from position); uniqueness structural (same payload = same shape = duplicate write refused; collision guard = decode-and-compare per write); erase = decode-by-sig then invert - the T4/K0-measured path - so **erase capacity == recall capacity**, refusal-only past load (onset probe 2026-10-11); provenance = 1 bit per entry; 1-byte handles kept whole (handle -> sig). Full design with frozen gates D4-0 / D4-1 and runners named: derivation.md §10. ADOPTED rationale: an id-table growing with knowledge is the LLM parameter-scaling bottleneck; zero-byte learning preferred; erase == recall limitation non-blocking under sequential-reuse discipline. D expansion ships post-PoC; bigger-D speed an open latency question (Rust target). **REMAINING SCOPE RULED 2026-10-14 (user), after checking each option against goal.md:** the flat adaptive model's claim is *learning with 0 bytes, aside from its vocabulary*, and **the word *growth* in that claim was the unfalsified part** — D4-0 measured the registry at ONE point (n = 117,659, 2,662,959 B) and extrapolated, while goal.md §10/§11 require generator/address bytes to be **reported**, not asserted. **D4-2 frozen: the byte-growth rule**, a bytes-per-entry curve over n = 10²…10⁶ with every §11-named component measured separately and the bars on per-component **slopes** rather than totals, because the total MUST grow (the vocabulary grows) and only the non-vocabulary components are claimed flat. Pre-registration `derivation.md` §38. **Rejected alternative:** closing the row as-is, which leaves *growth* as an assertion; and a provenance read path, which is blocked on nothing but is pre-empted by M1's landed flag and by T-4's now-settled semantics (see `TRAINING.md` §6). **T-5 ruling recorded in the same pass:** synonymy is admitted as a DERIVATION RULE and never as a stored edge — see `derivation.md` §39.

## 9. Risks

- Recipes are information. A concept unrelated to anything stored cannot be shortened. Expect 2 to 5× on dictionary-like data, as measured. Larger gains depend on rules.
- Recall cost grows with depth and codebook size. A 50,000-word vocabulary needs a hierarchical or sharded codebook.
- A forgotten dependency breaks everything built on it. R3 and K0 test this.
- A single-seed run near a boundary can shift by a few counts.
- Capacity is small: about 1 KB of payload per 128 KB at 8 fields and 10 bits per field. The pitch is fixed size, exact undo and refusal, plus structure sharing.

## 10. Files

Suggested layout for your own build:

| Path | Purpose |
|---|---|
| `src/clay.py` | atoms, codebook, clay, decode (section 5.1) |
| `src/paths.py` | single source of truth for the folder layout |
| `src/recall_fresh.py` | fresh-process recall for T2, spawned as a subprocess |
| `experiments/gates.py` | one function per gate, results written to `results/results.json` with a PASS flag |
| `experiments/diag_*.py` | throwaway investigations whose answers became law |
| `results/results.json` | the evidence ledger: raw numbers per gate, plus findings |
| `results/t3_wide_report.json` | the 24-seed threshold comparison |
| `.artifacts/` | regenerable working files (clay binaries, seed-stat caches) — gitignored |
| **`specs/derivation.md`** | **layer 2 — the ingredient store and its derivation gates (D0–D6)** |

Run any gate from the repo root:

```
.venv\Scripts\python.exe experiments\gates.py T3
```

**Layers.** This file specifies **layer 1: the box** — fixed 65,536 int16
counters, exact undo, exact-or-refuse. T0–T7 test the box.

`derivation.md` specifies **layer 2: derivation** — the clay as an *ingredient
store* holding concepts and relations, with answers computed by chaining rather
than stored as templates. The flat capacity measured here (T3: 75 shapes = 600
pairs at the current bar) is the capacity of flat templates, **not** of the
derivation machine, and must not be quoted as if it were.

My own build is in the same folder as this file. It also has `experiment.html`, the published Phase 1 log.