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

---

*End of reference appendix.*
