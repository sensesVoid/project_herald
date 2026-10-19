# Goal

Develop and experimentally validate a **fixed-size 64K-dimensional ternary HDC/VSA cognitive substrate (“Clay”)** that can be repeatedly reshaped for different queries rather than permanently storing expanded information.

The system should learn **reconstructable concept shapes** and use them as raw cognitive materials:

**concept generator → shape → activate → superpose/bind → sparsify → resonate → reason → deactivate/reset**

The primary objective is to determine whether the same 64K Clay can support **reliable query-time recomposition of many concepts** while keeping its active working-state size fixed.

The experiment must measure:

* how many concept shapes can be reliably superposed before crosstalk becomes unacceptable;
* how sparse the Clay can become while retaining semantic recall;
* whether multiple shapes can be composed into meaningful structured representations;
* whether the same Clay can be reused across unlimited sequential queries without state leakage;
* whether concepts can be selectively deactivated and reconstructed on demand;
* whether compact shape generators can represent knowledge without simply moving the storage cost elsewhere;
* the computational and memory cost of reconstruction, composition, sparsification, and resonance.

The ultimate target is **not infinite memory**.

The target is:

> **A reusable cognitive workspace where knowledge is represented by compact, recomputable shapes and the 64K ternary Clay is only the temporary medium through which those shapes become active, interact, and produce cognition.**

Success means demonstrating that **temporal reuse + sparse representation + symbolic composition + resonance** provides a practical advantage over conventional memory for selected AI workloads.

========== 

# Measurable Success Criteria

## 1. Fixed Working-Memory Constraint

**Goal:** The active Clay substrate remains fixed at 64K dimensions regardless of the total knowledge available.

**Pass condition**

* Clay dimension remains exactly **65,536**.
* Active working-state memory does not grow linearly with the number of concepts in the knowledge base.
* Adding 10× more available concepts does not require a 10× larger active Clay.

**Measure**

* `D = 65,536`
* peak active bytes
* peak active nonzero coordinates
* memory growth versus knowledge-base size

---

## 2. Deterministic Shape Reconstruction

**Goal:** A concept can be regenerated from its compact symbolic generator/address rather than storing its expanded vector.

**Pass condition**

* Same generator + same parameters → **100% identical shape** across repeated reconstruction.
* Reconstruction produces no persistent expanded copy in the knowledge store.

**Measure**

* bitwise/coordinate equality
* generator size in bytes
* expanded shape size in bytes
* reconstruction latency

---

## 3. Single-Concept Resonance

**Goal:** The Clay can recognize an activated concept reliably.

For each concept:

1. Generate its shape.
2. Place it into Clay.
3. Generate the corresponding query.
4. Measure resonance against the correct concept and distractors.

**Pass condition**

* Top-1 retrieval accuracy ≥ **99%** over a large held-out test set.
* Correct concept has a statistically significant resonance margin over the nearest distractor.

**Measure**

`margin = similarity(correct) − similarity(best_distractor)`

Track:

* top-1 accuracy
* top-5 accuracy
* mean correct similarity
* mean distractor similarity
* resonance margin

---

## 4. Superposition Capacity

**Goal:** Multiple concepts can coexist in the same Clay without unacceptable crosstalk.

Test:

`N = 2, 4, 8, 16, 32, 64, 128, 256...`

For each `N`, randomly bundle N concept shapes and test retrieval of every constituent.

**Pass condition**

Define usable capacity as the largest `N` satisfying:

* ≥ **95% constituent retrieval accuracy**
* false-positive rate ≤ **1%**
* mean resonance margin ≥ **3 standard deviations** above the distractor distribution

Report capacity separately for each sparsity level.

Example result:

> “At K=1024 active coordinates, Clay reliably stores/retrieves 32 simultaneous shapes.”

This number is more meaningful than the theoretical `3^65536` state count.

**Reading note (2026-10-06): `N` is a concurrent working set, not a lifetime total.**
N counts the shapes coexisting in the clay *at one instant*. The durable
memory is the generator (names + seeds, never expanded vectors); the clay is
the temporary medium, as stated in the opening. The intended cycle is
sequential: `generate -> write -> use -> erase-by-name -> regenerate`. Erase
is exact subtraction of one named shape — not first-in-first-out eviction —
and crosstalk sums only what is in the clay right now, so accuracy follows
*current* load, not how many shapes have passed through in sequence. Rotation
therefore keeps the live working set below `N` for unlimited sequential
traffic. Two honest limits: the claim is only as good as exact undo under
churn (sections 8–9; clay.md K0, not yet run), and rotation does not relieve
section 6 composition, where shapes must interact *simultaneously* and the
concurrent `N` is the binding number.

---

## 5. Sparsity Efficiency

**Goal:** Determine how aggressively Clay can be sparsified while preserving useful information.

Test:

`K = 128, 256, 512, 1024, 2048, 4096`

For each K measure retrieval accuracy and memory footprint.

**Pass condition**

* Identify the smallest K that maintains ≥ **95% retrieval accuracy** at the target superposition load.
* Prefer configurations achieving ≥ **10× reduction** in active representation relative to dense storage.

Report:

`accuracy / active_coordinates`

and

`accuracy / bytes`.

---

## 6. Composition

**Goal:** Clay should represent combinations of concepts, not merely isolated concepts.

Test structured compositions such as:

`A + B`

`A binds-to B`

`A has-property B`

`A relates-to B`

Use HDC/VSA binding where appropriate rather than relying exclusively on simple bundling.

**Pass condition**

* Composed queries retrieve the correct relationship with ≥ **90% accuracy**.
* Performance remains significantly above a random or unbound baseline.
* Composition survives sparsification within the selected operating range.

---

## 7. Selective Forgetting

**Goal:** A concept can be removed from the active cognitive state without permanently storing a modified expanded representation.

Example:

`Clay = A + B + C`

Remove B:

`Clay' = A + C`

**Preferred implementation:** retain active concept IDs/generators and reconstruct the new Clay.

**Pass condition**

* After removing B:

  * A remains retrievable ≥ **95%**
  * C remains retrievable ≥ **95%**
  * B falls below the false-positive threshold
* No unacceptable residual signal from B.

Measure:

`forgetting_ratio = similarity(B_before) / similarity(B_after)`

Target:

* ≥ **90% reduction** in B's resonance, or a predefined statistical separation from retained concepts.

---

## 8. Reset / State Isolation

**Goal:** Reusing Clay must not cause hidden accumulation of previous queries.

Procedure:

`Query A → reset → Query B`

Compare B's result with:

`fresh Clay → Query B`

**Pass condition**

* No statistically significant difference between reused and fresh Clay.
* State leakage below **1% false-positive rate**.
* Reset time is negligible relative to reconstruction/reasoning time.

This is critical to the “reusable clay” hypothesis.

---

## 9. Temporal Reuse

**Goal:** The same physical/logical Clay substrate can support many sequential cognitive episodes.

Run:

`Q1 → reset → Q2 → reset → ... → Q10,000`

**Pass condition**

* No measurable degradation in retrieval accuracy over time.
* Final-query performance remains within **1%** of first-query performance.
* No cumulative state leakage.

Measure accuracy as a function of query number.

---

## 10. Knowledge-Base Scaling

**Goal:** Demonstrate that expanding available knowledge does not proportionally expand active working memory.

Test knowledge bases of:

`10² → 10³ → 10⁴ → 10⁵ → 10⁶ concepts`

The Clay remains 64K-dimensional.

**Pass condition**

* Active Clay memory remains approximately constant.
* Generator/address storage grows sublinearly relative to expanded vector storage.
* Query-time reconstruction remains computationally feasible.

This experiment distinguishes **temporal reuse** from simply hiding a conventional memory system somewhere else.

---

## 11. No “Storage Displacement” Cheat

This is one of the most important criteria.

The system does **not** count as successful if the expanded knowledge has merely been moved into the generator database.

For every representation report:

* generator bytes
* metadata bytes
* expanded-vector bytes
* Clay working-state bytes
* index bytes
* decoder/model parameters

**Pass condition**

For the target workload:

`compact representation + Clay`

must provide a meaningful memory advantage over:

`stored expanded vectors`.

A strong result would demonstrate **≥10× lower persistent representation size** for the same tested concept set, while preserving the required task accuracy.

---

## 12. Reconstruction Cost

**Goal:** Recompute-on-demand must be computationally practical.

Measure:

* shape reconstruction time
* bundling time
* binding time
* sparsification time
* resonance time
* reset time
* total query latency

**Pass condition**

* Median end-to-end latency remains within the predefined application budget.
* Reconstruction cost does not grow prohibitively with knowledge-base size when only a small relevant subset is activated.

Report:

`latency vs number of activated shapes`

rather than merely latency vs total knowledge.

---

# Overall Success Gate

The project should be considered **experimentally successful** only if all of the following are demonstrated:

| Criterion                      |                              Target |
| ------------------------------ | ----------------------------------: |
| Fixed Clay size                |                   65,536 dimensions |
| Deterministic reconstruction   |                                100% |
| Single-concept retrieval       |                                ≥99% |
| Multi-concept retrieval        | ≥95% at declared operating capacity |
| False-positive rate            |                                 ≤1% |
| Composition                    |                                ≥90% |
| Selective forgetting           |                    ≥90% suppression |
| State leakage after reset      |                                 ≤1% |
| 10,000 sequential reuse cycles |                  No >1% degradation |
| Persistent storage advantage   |                         ≥10× target |
| Active working memory          |              Approximately constant |
| Reconstruction                 |           Computationally practical |

## The Most Important Scientific Result

The experiment does **not** need to prove infinite memory.

The strongest defensible result would be:

> **A fixed 64K-dimensional ternary substrate can be repeatedly reused as a cognitive workspace, while compact generators reconstruct relevant concept shapes on demand, and the resulting system maintains measurable retrieval, composition, forgetting, and state-isolation performance without proportional growth of active working memory.**

## Falsification

The hypothesis should be considered unsupported if:

1. Crosstalk makes useful superposition capacity too small.
2. Sparsification destroys semantic/relational information.
3. Composition performs no better than an appropriate baseline.
4. Reset leaves significant information leakage.
5. Reconstruction requires storing essentially the same amount of information as the expanded representations.
6. Query latency grows so rapidly that recomputation eliminates the practical advantage.
7. Performance collapses after repeated reuse.

A **failure is still a useful result** if it identifies the maximum reliable capacity of the 64K Clay and the conditions under which the representation breaks down.

---

## Amendment 2026-10-15 (user ruling) — the north-star target: rival or beat LLMs, axis by axis

**Ruling (verbatim intent, recorded by the owner):** *"I believe our goal is
to make an HDC/VSA model that can rival or even beat LLMs."* Recorded here
as the program's **north-star target**, dated and attributed, so no future
session can silently reinterpret it — and equally so it cannot silently
overwrite the twelve criteria above, which remain the substrate contract.

**What rivaling means, concretely (the axes this architecture contests):**

| axis | LLM | this model's claim |
|---|---|---|
| hallucination | fluent confabulation is structural | **0 wrong by construction** — emission requires a decoded, validated, cited source; otherwise a declared-cause refusal (measured on every landed gate) |
| working memory | GB-scale weights | **131,072 B fixed** (criterion 1) |
| learn-from | corpora, epochs | **3 exemplars → rule** (HTEA-0 precedent; W0 800/800 from a taught list) |
| provenance | post-hoc, unreliable | proof path carried with every answer (X1/X13 hop logs, L0 rule citations) |
| compute | GPU farms | CPU-only by thesis |
| undo/revocation | not really possible | bit-identical erase, measured revocation (T4, X6) |
| **generation** | **the LLM's home ground** | **not contested today** — P0 generates taught-slot sentences only (450/450); open generation is the named gap below |
| **world knowledge** | **LLM's home ground** | **not contested today** — knowledge is taught, not absorbed (standing no-LLM-absorption law) |

**The first named unlock (this is a gate, not a hope):** the
**comprehension front-end** — text → tokenized IDs → slot-fills →
sentence-shape → QA — which converts the landed production machinery
(P0/P1) into understanding and is what makes honest runs of the
LLM-class suites possible later (see `specs/BENCHMARK.md` §6 and
`derivation.md` §47, gate X14, pre-registered the same day).

**Honesty clause:** "beat the LLM" is per-axis, never per-fluency; a
fluency contest is conceded by design (mode A). Any future claim of
rivalry must name its axis, its artifact, and its wrong-0 count, or it
is not this program's claim.

## Amendment 2026-10-15 (second user ruling) — ALL AXES CONTESTED, and the representation is a comparison, not a replacement

**Ruling (verbatim intent, recorded by the owner):** *"I want all contested ...
I also want to include self-learning capability, metacognition and tool use,
especially internet ... Let's have the current version and the knowledge-at-scan so
we can have comparison. Internet shape is for retrieve and cite, and maybe
dictionary addition source for unknown words (novel words only that should be
proven by 3 to 5 valid internet sources)."*

This amendment **does not overwrite** the amendment above; it changes three
things in it and leaves the twelve criteria untouched.

**1. The two "not contested today" axes are now CONTESTED.** The table above
says generation and world knowledge are *"the LLM's home ground"* and *"not
contested today"*. **As of this ruling they are contested.** The honesty clause is
unchanged and still binds: a rivalry claim must name its axis, its artifact and
its wrong-0 count, and a fluency contest remains conceded by design (mode A).
What changes is that the program now *tries* on those axes and must publish what
it measures — including, if it turns out, what it cannot do.

**2. The representation change is a COMPARISON, never a replacement.** The landed
knowledge-at-write representation is retained as the **baseline arm** of a
two-arm gate (`derivation.md` §50, gate X17) so that every capacity number
already in the ledger keeps its meaning and the new one has to earn its place.
"0-byte learning" is defined in §50 as a claim about **clay** bytes only, and
§50's X17-5 bars any use of the phrase without the total-bytes figure (spec
bytes included) published beside it.

**3. Two capabilities are added to the program, with their shapes fixed.**
- **Tool use, especially the internet: RETRIEVE-AND-CITE, never absorb.** The
  standing no-absorption law is unchanged and becomes a constraint on the tool
  (§51): the internet is read, the clay does not ingest, and every
  internet-derived answer must carry its citation.
- **Self-learning via source-proven admission:** a novel word may enter the
  dictionary from the internet **only when 3 to 5 valid INDEPENDENT sources
  agree** (§51.4, §51.5). Three mirrors of one page are not three sources.
- **Metacognition** is named as a contested axis; the machinery largely exists
  already (X5's calibration battery, X6/X16's revocation and scoping, X9's
  harvest) and what is missing is the *claim*, not the code.

**Pre-registered, runners named and absent** (freeze-first, per GAP-10):
`derivation.md` §50 = gate **X17** (knowledge at scan vs at write, two arms,
`experiments/x17_scan_vs_write.py`, absent at freeze); §51 = gate **X18**
(internet retrieve-and-cite + source-proven dictionary growth,
`experiments/x18_internet.py`, absent at freeze).

**Correction of record, made during this ruling's research:** the internet
capability is **not** in HD_MOE — a full search of that project (files matching
search/internet/web/tool/crawl/retriev/index, and every doc) returns nothing. It
is in the **archived KGM** (`kgm/research/sq/validate_web.py`, the HL-2 internet
validation tool, querying the Wiktionary REST definition API and the Wikidata
API). The reuse verdict in `BENCHMARK.md` §1 therefore stands corrected: the tool
shape ports from **KGM**, not HD_MOE.

**What this ruling does not do:** it does not make any axis won, and it does not
license a benchmark number. Benchmarks stay CALIBRATION-labelled until
`BENCHMARK.md` §5's exit condition is met, and §6's honesty list is amended only
when a gate has actually landed — not on the strength of this ruling.

## Amendment 2026-10-17 (user ruling) — goal target mechanism: think → decide → act → debug/solve → repeat → complete

**Ruling (verbatim intent, recorded by the owner):** *"Next, if we find one [a
weightless-neural family that fits], I want to transition our goal target
mechanism into thinking-decide-act-debug/solve-repeat-complete, instead of
following the usual LLM way. So we are like decision-solution modeling."*
Findings and fit analysis in `specs/NICHE-DISCOVERY.md`: Tsetlin-family
feedback learning (the mechanism inside TsetlinWiSARD) fits our frozen laws;
DWN's Extended Finite Difference is gradient approximation and is rejected.

**What changes:** the operating loop the model uses to pursue goals — the
*decision-solution* loop replaces generate-until-stop autoregression. Each
stage maps to landed machinery: think (S2 decompose, session-clay thoughts),
decide (S1 min_z act/escalate, candidate comparison), act (validated emission /
X15 execute_trace / acceptance-gated writes), debug-solve (T4 backtrack, X6/X16
revocation, discovery-on-refusal), repeat (exact-or-refuse loop, wrong 0),
complete (session erase to H0, ledger landed, §5 rule 8). The unit of progress
is a *validated decision*, never an *emitted token*.

**What this ruling does not do:** it does not overwrite the twelve criteria or
two prior amendments, does not license a benchmark number, and does not itself
land any gate — a Tsetlin-style feedback-revision experiment would be
pre-registered in `derivation.md` (GAP-10: bars frozen before any runner
exists) like every other gate, and would carry X17-5's accounting discipline
(0 clay bytes at rest, registry bytes published beside it).

## Amendment 2026-10-17 (user ruling) — FENCED EXCEPTION to the no-gradient law: probe X25 only

**Ruling (owner, in-session, verbatim choice):** *"Grant fenced exception, 4
arms"* — offered after gate X24 failed its generalization bar and the
conditional in `derivation.md` §57.4 became active: *"One more TM gate first
then DWN head-to-head if the TM gate still failed."*

**What the exception covers, and ONLY this:** the pre-registered head-to-head
probe **X25** (`derivation.md` §58), four arms on the frozen population:
**DWN** (simplified disclosed probe trained by an Extended-Finite-Difference
surrogate — approximate gradients), **Winnow** (mistake-driven multiplicative
weight updates), **Bloom-filter WiSARD** (gradient-free weightless), and
**X24's gated Tsetlin arm**. The exception is **bar-coded**: it exists only
inside X25's pre-registered bars and ceases to have force the moment X25
lands — pass or fail. **DWN's arm results are CALIBRATION-labelled**; DWN (or
any gradient method) does not become an adopted mechanism by running here —
adoption would be a separate owner ruling after a landed verdict.

**What this ruling does not do:** it does not reject or amend the no-gradient
law itself — the law stands unbroken for every other gate, every production
path, and every future probe unless a new exception is explicitly granted;
it does not license a benchmark number; it does not pre-decide X25's winner
(four arms, frozen winner rule, TIE recorded as TIE); it does not touch the
twelve criteria or any prior amendment.

**Why (owner's stated context):** five Tsetlin-family gates (X20–X24) have
not produced a desirable result — best generalization 0.5247, no variant has
held wrong-0 past k=10 with usable accuracy — and the owner ruled a
measurement-based head-to-head rather than continuing on argument.
