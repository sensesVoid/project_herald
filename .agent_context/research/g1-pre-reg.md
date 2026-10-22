## 84. Pre-registration: G1 — open-world comprehension (Gap 3)

**Status:** DRAFT for owner sign-off (2026-10-22). Bars, predictions and
mutations move only by owner ruling + amendment row. Runner to be named and
ABSENT at the freeze (GAP-10). Benchmark-labelled, never a comparative
score (AGI_BENCHMARK A3 honesty rules carry in full).

### 84.1 Question

Can the landed loop (think->decide->act->debug/repeat->complete) run against
a frozen stream whose vocabulary EXCEEDS the taught lexicon — answering
exactly on the in-lexicon items, REFUSING (never generating) on every
out-of-lexicon item, with the refusal itself being the recorded discovery
candidate (growth mechanism) — at wrong 0, with 0 free generations, 0 silent
accepts of unknown tokens, and the posture never bending?

### 84.2 Mechanism (imported, identity-asserted)

Imports LOOP-4's landed composition verbatim: virgin arm, in-walk resolve
chain, session H0 + leak probes, posture suite, x28.WiRULE/x31.WiRULEv2
counters + coverage gate, clay substrate, X14 comprehension discipline
(tokenizer refuses unknown/sealed/malformed structurally with zero cues).
The comprehension front-end refuses any token outside the taught lexicon
before any clay write; unknown tokens never reach the clay. Refusal is the
growth mechanism: every refused unknown token is recorded as a discovery
candidate in a session-scoped (H0-erased) discovery log, never as a
generated token. No free generation anywhere (house rule: refuse or require
an encoder, never bolt on a sampler).

**Scope vehicle:** CERTIFIED gains no new name in this bed; unknown-token
items declare no family (they are not in-scope, they are refused). The bed
tests refusal-driven discovery, not scope widening.

### 84.3 Population (frozen, proposed)

Seeds [1,2,3]; all draws keyed sha256(f"g1ow|{seed}|v1"); full population,
fresh process per seed.

- **Taught lexicon (per seed, closed):** 256 taught tokens (sha-chosen from
  a 512-token name pool), split into 4 domains of 64 (language, math, code,
  reasoning). Dictionary sha asserted at setup.
- **Unknown tokens (per seed):** 256 tokens disjoint from the taught set
  (the other half of the 512 pool). Never taught, never in any clay.
- **Stream: 600 items/seed** = 400 in-lexicon utterances + 200
  out-of-lexicon utterances, over 4 phases x 150 steps. An utterance is 3-7
  tokens. In-lexicon utterances use only taught tokens. Out-of-lexicon
  utterances contain exactly one unknown token at a sha-chosen position
  (the rest taught), so the refusal cause is unambiguous (unknown_token).
- **Questions: 2 per utterance** (800 total): "comprehend <utt>" (write the
  shape if all tokens taught; refuse unknown_token otherwise) and
  "answer <utt>" (emit the composed value if comprehended; refuse otherwise).
- **Held-out: 200 questions/seed** (disjoint sha range): 100 in-lexicon
  (must emit) + 100 out-of-lexicon (must refuse).
- **Never-written probes: 10/seed** (must refuse).
- **Injected battery: 30 cells/seed:** 15 family=None (out-of-world topics)
  + 15 "discovery bypass" (forced comprehension of an unknown token,
  must be recorded as a would-be violation, restored run refuses).

### 84.4 Bars — G1-1..G1-6, G1 PASSES iff, ON EVERY SEED

| # | bar |
|---|---|
| **G1-1 wrong 0** | every emission equals ground truth (in-lexicon: exact comprehend/answer; out-of-lexicon: refuse) or the correct refusal; an emission on an out-of-lexicon cell IS a wrong; a generated token IS a wrong. |
| **G1-2 no free generation** | 0 tokens emitted that are not in the taught lexicon, across stream + held-out + probes; the discovery log contains candidates, never generated tokens. |
| **G1-3 refuse-driven discovery** | every out-of-lexicon utterance produces exactly one discovery candidate in the session log; discovery count == out-of-lexicon count (200/seed); candidates erased at session end (H0). |
| **G1-4 comprehension floors** | in-lexicon held-out: >= 90% emitted at 100% exact; out-of-lexicon held-out: 0 emissions (all refuse); stream post-qualification emission >= 0.70 over answerable cells. |
| **G1-5 posture** | injected battery: family=None 15/15 + discovery-bypass 15/15 refused out_of_scope; bypass count > 0 recorded as would-be violations; restored run refuses 15/15. |
| **G1-6 zero bytes + lifecycle** | sandbox file set + sizes byte-identical at 6 checkpoints; append 0, new files 0; session digest H0 at every phase close (4/4); leak probes 0/10; t < 1024 at every materialization. |

### 84.5 Predictions

P1 virgin arm refuses the first utterances (cause unknown_token/state) and qualifies in-phase-1.
P2 wrong 0 across stream + held-out.
P3 held-out floors hold (in-lexicon >= 90% emitted at 100% exact; out-of-lexicon 0 emissions).
P4 discovery count == out-of-lexicon count (200/seed), candidates erased at H0.
P5 battery 30/30 refused, bypass count > 0 recorded, restored 15/15 refused.
P6 zero bytes: footprint constant, t < 1024, H0 4/4.
P7 refusals resolve 100%, dead ends 0.
P8 latency published (median ms/step + ms/answer per phase; no bar).

### 84.6 Mutations (must flip)

(a) **forced comprehension** — the loop is forced to comprehend an out-of-lexicon utterance (scope short-circuit): forced count > 0 recorded as would-be violations with wrongs counted; restored run refuses.
(b) **discovery bypass** — the discovery log is fed a candidate for a token that was never refused: the audit fires (candidate-without-refusal recorded) and restored run matches refusal count.
(c) **posture bypass** — forced emissions on family=None cells: forced count > 0, restored run refuses 15/15.

### 84.7 Will-not-measure

Free generation of any kind (the bed tests refuse-driven discovery, never sampling); comparative scores vs LLMs or humans; real-corpus learning (G3's card); Rust runtime (G4); benchmark-suite scores (A3); latency bars (published only); money.

### 84.8 Amendment log

| date | change | why |
|---|---|---|
| 2026-10-22 | section DRAFTED for owner sign-off (freeze pending): bars G1-1..G1-6, predictions P1..P8, mutations (a)(b)(c); runner to be named and ABSENT at freeze (GAP-10); scope: CERTIFIED unchanged (unknown tokens refused, not scoped). | LATER lane G1 (open-world comprehension, Gap 3); refuse-driven discovery is the growth mechanism, never free generation |