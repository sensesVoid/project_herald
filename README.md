# Herald

> Toward AI that learns without growing. Knowledge is a shape, not a file.

## What is this?

Herald is a research project asking one simple question: **can a system learn
continuously, in a fixed amount of memory, and show its work every time it
answers?**

Most AI grows in order to learn — more weights, more embeddings, more rows.
The more it knows, the bigger it gets. Deleting is guesswork, relearning is
expensive, and nobody can see *why* a model said what it said.

Herald does it a different way. It has one small, fixed workspace — 65,536
numbers, called **Clay** — that gets reshaped on demand to hold whatever
knowledge is needed right now. Nothing is added. Nothing accumulates. The
same 64K workspace serves every question, in any domain, forever.

And the thing Herald counts is not text generated — it's **checked answers**:
questions it answered exactly, and questions it refused because it didn't
know. Guessing doesn't count. A wrong answer is a failure, not a lucky day.

## The problems it takes on

1. **Memory that grows forever.** Herald's workspace stays the same size no
   matter how much it learns.
2. **Forgetting is guesswork.** Herald removes a fact *exactly*: the workspace
   ends up byte-for-byte identical to what it would have been if the fact had
   never been there — and it checks nothing was left behind.
3. **Relearning is expensive.** Herald's knowledge is rebuilt from compact
   recipes, so getting it back is regeneration, not re-storage.
4. **Decisions can't be explained.** Every Herald answer passes a final check
   against its current state before it's given, and every refusal comes with a
   stated reason.
5. **Tricking AI is easy.** Out-of-scope or spoofed requests are refused
   against a formal certificate of what the system is allowed to answer —
   not a hunch.
6. **"Learning" is measured badly.** Most benchmarks count tokens. Herald
   counts checked answers, refused guesses, and bytes added (always zero).

## How it works, in plain words

- **Clay** — the fixed workspace. Like a whiteboard that gets erased and
  redrawn, never replaced with a bigger one.
- **Shapes** — how knowledge is stored: compact patterns rebuilt from tiny
  recipes, never kept as big expanded copies.
- **The loop** — think → decide → act → check → repeat → done. When Herald
  doesn't know something it says so, finds the answer, checks it against
  independent sources, learns it (adding zero bytes), and tries again. There
  is no separate training phase — learning happens mid-task.
- **Checking** — knowledge only counts once several independent sources agree.
  Poisoned or unconfirmed information is refused, never trusted.
- **Unlearning** — removing a fact returns the workspace to exactly the state
  it would have been in without that fact. Proven, not hoped for.
- **Zero growth** — every learning step adds zero bytes. The total footprint
  never increases — by design, not by deleting old things to make room.

## What's been built

Herald grows one capability at a time: each piece had to pass its own test
before the next could start. (Names like LOOP-2 are the project's test labels.)

**The core pieces**

- **Clay (the workspace)** — the fixed 64K workspace where everything happens.
  It never grows and never shrinks.
- **WiRULE (the shape engine)** — turns knowledge into a compact recipe and
  rebuilds it on demand. This is what makes learning free of growth.
- **NTWD-1 (the decision core)** — instead of guessing, Herald weighs each
  candidate answer and only speaks when confidence clears a fixed bar.
  Measured: 150/150 decisions exact, zero wrong.

**The loop**

- **LOOP-1 (the runtime)** — compose goals, backtrack when stuck, remember the
  session, know what must be refused. The skeleton everything else builds on.
- **LOOP-2 (learning mid-task)** — refuse → find → check → learn → retry.
  Measured: 3,000/3,000 re-encounters exact (including facts it had never
  seen stated together) and 1,500/1,500 held-out questions exact.
- **LOOP-3 (runtime + learning together)** — multi-step goals completed end to
  end using knowledge learned while working, zero wrong answers.
- **LOOP-4 (study only as needed)** — the walk studies just until it can
  answer, then stops: 550 of 1,000 items read, then every goal answered
  exactly from knowledge bought mid-walk, 1,500/1,500 held-out exact.
- **ZERO-BYTE-1 and FIXED-SIZE-1-R (zero growth)** — the whole system learned
  thousands of items while the total footprint stayed at about 2.8 MB:
  byte-identical snapshots before and after learning, zero bytes added, even
  across learn → erase → relearn cycles. (The first run of the FIXED-SIZE
  test missed a single borderline check; it was re-registered under a
  stricter cutoff, passed all nine checks, and the original failure stays on
  record.)
- **G1 (open-world comprehension)** — asked for something outside its
  vocabulary, Herald refuses and records the request as something to learn —
  it never invents an answer. Measured: every out-of-vocabulary request
  refused and logged as a discovery candidate, held-out 100/100 known
  questions answered and 100/100 unknown ones refused, zero invented answers.

**Test environments — where it's been stressed**

- **TR-1 (trading replay)** — decides a frozen, adversarial market replay:
  600 live questions + 500 held-out, zero wrong, and its rules never bent.
- **DOC-1R (documents)** — a documents stream decided at zero wrong with all
  eight checks passing. The original run failed one certification check on
  one seed; it was fixed and re-registered, and both records are kept.
- **WEB-1 (web crawl)** — a frozen link-graph crawl: 576 stream questions +
  250 held-out, refusals escalated and resolved, zero dead ends.
- **CORP-1R (raw corpus)** — learns 60 concepts straight from raw record
  arrivals: every re-encounter exact, cross-part knowledge merged correctly,
  unseen concepts refused. (Run 1 was published as a failure, then re-run
  after a fix — both records stand.)
- **The five self-check suites (S-A to S-E)** — Herald measuring itself:
  footprint constant while learning (S-A); knowledge rebuilt from names
  alone, byte-exact, across processes (S-B); one session running the loop
  twice, warm and cold (S-C); 36,000 held-out decisions at zero wrong with
  135/135 out-of-scope refusals (S-D); 57 erase operations leaving the
  store byte-identical to a fresh copy (S-E).

## What has been demonstrated (the short version)

- **Fixed memory** — knowing 10× more does not make the workspace bigger.
- **Real answers, zero guesses** — 36,000 held-out decisions, zero wrong.
- **Learning without training** — the loop picks up missing knowledge
  mid-task and uses it immediately.
- **Honest refusals** — it says "I don't know" with a reason; spoofed and
  out-of-scope requests are refused even when everything else checks out.
- **Real forgetting** — erasing returns the workspace byte-for-byte to its
  no-fact-was-here state, with nothing left behind.
- **Attack-resistant** — poisoned sources make it go silent (refuse), never
  wrong.

## How to try it

Herald is Python. From your checkout, with a virtual environment active and
`torch` + `numpy` installed:

```bash
python experiments/smoke.py              # fast sanity check, seconds
python experiments/x6_revoke.py --smoke  # revocation, seconds
python experiments/c3_context.py --smoke # session lifecycle, seconds
```

Most tests accept `--smoke` for a quick check. Full runs take minutes and
write their results into `results/` as JSON.

## How claims are checked

- **Tests are frozen before the code exists.** The success criteria are
  written down first, so a test can't be reshaped to fit the result.
- **Every claim carries a wrong-answer count.** The target is always zero.
- **Failures stay published.** Nothing is quietly retuned. When criteria
  change, the test is re-registered under a new name and the original result
  remains on record — that's why you'll see pairs like FIXED-SIZE-1 /
  FIXED-SIZE-1-R above.
- **Results are internal runs** over multiple random seeds. Nothing here has
  been independently reproduced or peer-reviewed yet.

## What could this be used for?

*Illustrations of the principles — not shipped products. Herald is a research
prototype.*

1. **A phone assistant that learns you without filling your storage.** Your
   routines and preferences live in a fixed workspace that reshapes as you
   change — no "storage full" from the AI.
2. **"Delete my data" that actually deletes it.** Removing a person's
   information returns the workspace to exactly the state it had without it —
   verifiable, not hopeful.
3. **A medical helper that says "I don't know" instead of guessing.** A
   symptom checker that refuses unvalidated questions — and the refusal itself
   is auditable.
4. **Scam filters that check scope instead of trusting wording.** Spoofed
   messages get refused against a certificate, not a hunch.
5. **Support bots that admit ignorance.** Rather than inventing a return
   policy, the bot refuses with a stated reason and escalates.
6. **On-device AI where there's no internet.** The whole system fits in a
   fixed amount of memory — a cheap device, a car, a remote sensor. No cloud,
   nothing leaves the device.
7. **Audit trails for regulated work.** Banks, insurers, and healthcare need
   to show *why* an AI decided something; every Herald answer traces back to
   validated knowledge, and every refusal has a logged cause.

## What's next

In order: **scan-time learning** (learning happens while scanning, with
confidence that grows as evidence arrives), **faster batched verification**,
a **coarse-to-fine concept hierarchy**, a **dual-system interface** (a fast
intuition path and a slow deliberation path), and only then **public
benchmarks** (ARC-AGI, Humanity's Last Exam).

## Status

This is an experimental research project aimed at AGI. It is not a product, a
chatbot, or a deployed service. Its core claims — a fixed-size substrate that
supports reliable, auditable, byte-neutral learning across domains — have been
measured in internal benchmarks, but have not been independently reproduced or
peer-reviewed.

Layout: `experiments/` (the tests), `specs/` (design documents),
`results/` (published results).

## License

Herald is **closed source**. All rights reserved.

Copyright (c) 2026 The Herald Project.

Viewing the code in this repository is permitted for personal, non-commercial
reference. No part of this software may be used, copied, modified, merged,
published, distributed, sublicensed, or sold — in any form or by any means —
without prior written permission from the copyright holder.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED.
