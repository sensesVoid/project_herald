# PROPOSED_THINKER.md — reference appendix (external literature scan, 2026-10-13)

*Status: DRAFT addendum to `specs/PROPOSED_THINKER.md`. External references are
**context, not measured results of this project**. The clay repo's own landed
measurements remain the primary ground; no bar in this project is moved on a
literature number.*

*Performed:* focused web scan (Google) for the representation/calibration ideas the
proposal depends on, plus one paper abstract read (arXiv:2301.10352). Grey_Alien
archive claims are treated as "external notes to reproduce," not as evidence.

---

## A. Representation / VSA / HDC grounding

The proposal's per-clay substrate is a high-dimensional vector symbolic architecture
(VSA): dense bipolar structure vectors, ternary cores, elementwise binding, bundling
via accumulation+ternarize. The peer literature most relevant as **context for that
representation choice**:

1. **Kleyko et al., "A Survey on Hyperdimensional Computing aka Vector Symbolic
   Architectures" (2022, Part I; 2023, Part II).**
   - ACM DL: https://dl.acm.org/doi/10.1145/3538531
   - arXiv Part I: https://arxiv.org/abs/2111.06077
   - **What it is used for here:** general framing of HDC/VSA as high-dimensional
     vectors with a bundling-like "addition" and a binding-like "outer-product-like"
     operation. This is the field the clay's representation sits inside. Not a
     substitute for the clay repo's own measured behavior.

2. **Clarkson, Ubaru, Yang, "Capacity Analysis of Vector Symbolic Architectures"
   (2023), arXiv:2301.10352.**
   - https://arxiv.org/abs/2301.10352
   - **What it is used for here:** formal capacity analysis of bundling under
     concentration inequalities — i.e. the kind of "how many vectors can one
   superposition hold cleanly" question the archive's CONTAINMENT-0 already
   operationalized (repo-carried: ≥128 role-bound slots clean, depth 6 clean,
   extrapolated ceiling ~20–25 — `handoff.md` + `TRAINING.md` §5; the
   top-1 = 1.000 at S=1024 / ~100× margin figures are **unverified grey
   detail** not carried repo-side, tagged per the proposal's scope rule).
   Treat the paper as context for
     *why capacity questions are real*, and for the bundling-vs-binding / crosstalk
     framing. **Do not** import its capacity constants as if they applied to this
     substrate without measuring them here.

## B. Memory-as-association / chunked + addressable reference grounding

The thinker's "per-concept trained core + recall from cue" picture is related to
associative-memory and sparse-distributed-memory traditions:

3. **Kanerva, "Sparse Distributed Memory" (1988) and related models (1993).**
   - NASA/NHRC: https://ntrs.nasa.gov/api/citations/19890017031/downloads/19890017031.pdf
   - Redwood report: https://redwood.berkeley.edu/wp-content/uploads/2020/08/KanervaP_SDMrelated_models1993.pdf
   - **What it is used for here:** the general idea of high-dimensional associative
     memory with noisy cue → recall, and the role of error correction / address
     clustering. Context for the cue→recall pattern the clay already implements
     (activate + decode with z-based acceptance). Not a claim that SDM is what the
     clay is.

4. **Holographic / VSA associative memory (general).**
   - Wikipedia overview (binary starting point only):
     https://en.wikipedia.org/wiki/Holographic_associative_memory
   - **What it is used for here:** the broad tradition of storing structured
     knowledge as superposition/binding and recalling by correlation. Context.

## C. Calibration / self-correction / closed-loop neuro-symbolic grounding

The thinker's "DCT-style calibration = per-concept graduated/sealed state derived
from a battery, with error harvest tilting only the disagreeing dims" is a
gradient-free, verification-driven calibration loop. The literature most relevant as
**context for "close the loop without a gradient"**:

5. **Li et al., "Closed Loop Neural-Symbolic Learning via Integrating Neural
   Perception, Grammar Parsing, and Symbolic Reasoning" (ICML 2020 workshop; 2020).**
   - arXiv: https://arxiv.org/abs/2006.06649
   - PMLR: https://proceedings.mlr.press/v119/li20f.html
   - **What it is used for here:** a example of closing the loop between neural
     perception, symbolic parsing/reasoning, and a symbolic prior — the broad
     family the thinker inhabits (perception/recognition → symbolic structure →
     reasoning → verify). Not a claim that this project uses neural nets; the clay
     is symbolic/vector, not neural.

6. **Hu et al., "Efficient Rectification of Neuro-Symbolic Reasoning" (AAAI 2025).**
   - https://ojs.aaai.org/index.php/AAAI/article/view/33905/36060
   - **What it is used for here:** the general theme of *rectifying* symbolic
     reasoning errors rather than only generating. Context for the thinker's
     validation-before-emit + harvest-on-failure posture. Not a claim that the
     clay does neuro-symbolic rectification in their sense.

7. **"Gradient-Free Optimization of Recurrent / Active Memory Feedback Loop for
   Fast–Slow Dynamics" (NeurIPS 2026 downloads page, as a lead only).**
   - https://neurips.cc/Downloads/2026
   - **What it is used for here:** a pointer to the broader "active memory feedback
     loop / fast-slow dynamics / gradient-free optimization" neighborhood the
     thinker's calibration loop conceptually resembles. Needs a concrete paper
     before it can be cited as anything more than a lead.

## D. Where the literature supports the proposal (and where it does not)

**Supported-as-context:**
- capacity / crosstalk / bundling-vs-binding questions are real and studied
  (Clarkson 2023; Kleyko surveys) → supports treating "how many concepts per clay /
  per core" as a measured question, not a hand-wavy one;
- cue→recall associative memory is a known framing (Kanerva SDM; holographic/VSA
  memory) → supports the activate+decode pattern;
- closed-loop neuro-symbolic + rectification themes exist (Li 2020; Hu 2025) →
  supports the architectural posture of "compose, then verify, then harvest on
  failure" as a known design neighborhood.

**Not claimed / not transferred:**
- None of these papers validate this project's specific substrate (ternary int8
  cores, int16 counters, z-based verdicts, DCT ≥0.95∧GC=1.0 graduation, D4
  signature addressing). The clay repo's own measurements are the only evidence for
  those.
- The archive's specific "Fusion Law" claim (superposition fusion erases dense rule
  masks) is **not** taken from these literature results; it is an archive-side claim
  that must be reproduced on this substrate or explicitly tagged unverified.

## E. Recommended next external scan (if references are to be used in a landed doc)

If this proposal moves toward a landed/spec'd form, run these follow-up scans and
attach a one-line "what it supports / what it does not" note per reference:

- capacity of bundling in MAP/ternary VSA specifically (Clarkson 2023 + follow-ups);
- role-binding / structured superposition capacity (vs plain bundling) — relevant to
  why separate role vocabularies per domain may help;
- gradient-free / verification-driven correction in vector-symbolic or
  neuro-symbolic systems — relevant to DCT harvest as a non-gradient calibration;
- the "refusal engine" failure mode in evaluation (Grey trap) — search for
  evaluation-design critiques where high refusal / abstention inflates reported
  performance, to ground E-i-style "attempt not abstain" discipline with external
  cites.

## F. Verified addendum (2026-10-14) — capacity, decoding, and the D question

*Added 2026-10-14 under the same rule: context, never a bar moved.* Every
entry below was **found by search and then opened/verified** — see the process
note at the end, because getting this wrong is the whole lesson.

These were sought because **§E's own follow-up list** named them: capacity of
bundling, role-binding vs plain bundling, and the refusal/decode question. Four
of them bear on gates that already landed, so the note on each says which.

**F1. Plate, "Holographic Reduced Representations," IEEE Trans. Neural Networks
6(3):623–641, 1995.**
- Verified: https://ieeexplore.ieee.org/document/377968 (PubMed ID 18263348);
  public copy at https://redwood.berkeley.edu/wp-content/uploads/2020/08/Plate-HRR-IEEE-TransNN.pdf
- **Used for:** the origin of the elementwise/circular-convolution **binding**
  operation and of the clean-up-memory idea — i.e. that a superposition needs a
  separate mechanism to be read back rather than being directly readable.
- **Does NOT support:** anything about *this* substrate. The clay binds
  elementwise into int16 counters and reads with a z-gated argmax, which is not
  Plate's convolution or his clean-up memory.

**F2. Plate, "Holographic Reduced Representation: Distributed Representation for
Cognitive Structures" (CSLI Lecture Notes 150, 2003).**
- Verified: http://d-reps.org/papers/plate-hrr-book-2003.pdf
- **Used for:** the canonical **capacity** treatment — and specifically its
  Appendices **B** ("The capacity of a superposition memory", incl. B.2
  "similarity among the vectors" and B.3 "Limitations"), **C** (a lower bound
  for superposition memories) and **D** (capacity of convolution-based
  associative memories, incl. D.3 "comments on the variable-binding memory with
  similarity"). This is the reference §E was asking for.
- **Does NOT support:** importing a numeric capacity constant. B.2/D.3 are
  precisely about the case where the stored vectors are **not** mutually
  orthogonal, which is the clay's regime; read them for the *shape* of the
  argument, not for a bound that transfers.

**F3. Frady, Kleyko, Sommer, "Theory of the superposition principle for
randomized connectionist representations in neural networks," arXiv:1707.01429
(2017).**
- Verified: https://arxiv.org/pdf/1707.01429v1
- **Used for:** the most decision-relevant external statement of this project's
  central tension — *"crosstalk noise limits the accuracy of retrieval and
  information capacity"* — with a channel-capacity analysis of superposition
  (§3.2). It also states the superposition/binding division of labour the
  proposal inherits.
- **Does NOT support:** our headline z-bar or cap numbers, which are measured
  here at 75 shapes / 600 pairs and by G-R2/G-R8's own curves.

**F4. "Decoding Superpositions of Bound Symbols Represented by Distributed
Representations," CEUR-WS Vol-3432 (2023).**
- Verified: https://ceur-ws.org/Vol-3432/paper25.pdf
- **Used for:** **external corroboration of X2's mode-B refutation.** It states
  that after binding and superposing, *"decoding such an additive-multiplicative
  vector to the atomic symbols from which it is built is not a trivial task"*, and
  solves it with **sequential decoding by explaining-away steps** rather than a
  single similarity test. That is the same obstacle X2 hit and measured: the
  clay **holds** the elementwise sum (score doubled 1.0056 → 2.0107) but cannot
  **read** it, because the sum vector contains its summands (only 15 of 20
  non-vacuity controls passed). The field's answer is extra decomposition
  machinery, which is exactly the thing mode B declined to assume.
- **Does NOT support:** any claim that our refutation is universal — it is a
  result about *nearest-neighbour decode against a sum vocabulary on this
  substrate*, and an explain-away decoder is untested here.

**F5. Sommer, "Resonator networks, 1: An efficient solution for factoring
high-dimensional, distributed representations of data structures," Neural
Computation 32:2311–2331 (2020).**
- Verified via the CEUR-WS 2023 reference list above (F4 cites it); not
  independently fetched, so it is recorded as a **lead with a verified
  citation**, not a read paper.
- **Used for:** `handoff.md` §7 records that *"resonator network on a shared
  clay failed (31/40 with nothing else loaded, 3/40 with 100 background
  shapes)"*. A named, published solution to factoring superposed distributed
  structures is therefore the obvious thing to read before anyone retries that
  experiment. It also bears on X5's finding that a **shared-role conflict can
  never satisfy GC = 1.0** — factoring is a different operation from scoring.
- **Does NOT support:** retrying the resonator in this build. Nothing here
  changes the measured 31/40.

**F6. Ganesan et al., "Learning with Holographic Reduced Representations,"
NeurIPS 2021.**
- Verified: https://proceedings.neurips.cc/paper/2021/file/d71dd235287466052f1630f31bde7932-Paper.pdf
- **Used for:** bears directly on the **D-expansion ruling** of 2026-10-14.
  Its opening observation is that *"Plate's original theory indicated binding
  capacity would increase linearly with dimension size d, which we found did
  **not** hold for naive HRRs"*. That is consistent with keeping D expansion
  deferred rather than re-registering it — bigger D is not a free capacity win.
- **Does NOT override** our own **D0**, which stands FAIL as measured (caps
  131k 150/125/150 and 262k 300/325/275 against bars 128/255, wrong 0). The clay
  is not a naive HRR — elementwise product, int16 counters, z-gated
  exact-or-refuse — so this is context, not a refutation, and it moves no bar.

**F7. Frady, Kleyko, Sommer, "Variable Binding for Sparse Distributed
Representations: Theory and Applications," IEEE Trans. Neural Networks and
Learning Systems 34(5):2191–2204 (2023).**
- Verified as a citation record via
  https://ieeexplore.ieee.org/document/377968/citations (not independently
  fetched; recorded as a **verified citation, unread paper**).
- **Used for:** the sparse-coding route to binding, i.e. an alternative to the
  dense-MAP route this substrate uses. Relevant if ternary cores are ever
  questioned as the wrong sparsity regime.
- **Does NOT support:** switching regimes. That would be a substrate change
  requiring its own pre-registration.

**F8. Rachkovskij & Kussul, "Binding and normalization of binary sparse
distributed representations."**
- Verified: https://redwood.berkeley.edu/wp-content/uploads/2021/08/RachkovskijKussul.pdf
- **Used for:** the normalization-based binding procedure for *sparse binary*
  codevectors, i.e. a second alternative to elementwise binding on dense ±1
  vectors.
- **Does NOT support:** any claim about the clay's elementwise product, which
  is exact and self-inverse here by T0.

### F.9 Process note — a lesson worth recording

The first attempt at this addendum **guessed three arXiv identifiers** and
fetched them blind. Two were wrong papers (`2005.00815` is a paper on
eco-routing for connected vehicles; `2205.14111` is on optimal polynomial
meshes); only `1706.03762` resolved to the intended paper. The two wrong hits
would have been cited as if relevant.

**Rule adopted for this file: no reference enters here without being found by
search and then opened.** A guessed identifier is indistinguishable from a
correct one until it is read, and the whole point of a reference list is that a
reader can trust the pointer. This is the same discipline as the project's
"never cite an archive claim without reproducing it" — applied to *my own* output
rather than the archive's.

---

*End of reference appendix.*
