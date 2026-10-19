# ENCODING — alphanumeric word IDs and the dataset swap

*Pre-registered 2026-10-07, before any registry code or dataset loader exists.
`goal.md` is the goal, `clay.md` the layer-1 substrate, `TRAINING.md` the
training regime, `PLAN.md` the gate order. This file specifies the **naming
layer**: how a token gets a stable ID, how IDs are framed into text, which
dataset issues them, and the gates that check it. Bars are frozen on writing,
like TRAINING.md §5; amendments go in the log at the bottom, before any runner
exists.*

---

## 0. Scope — what this changes and what it does not

**Changes:**
- token identity: word string → stable alphanumeric ID (the seed input for atoms)
- the wire format for sentences: `EN[id id ...]`
- the training dataset: TRAINING.md §1's Wiktionary dump → **WordNet**
  (ConceptNet deferred, §6)

**Does not change:** the clay, the atoms' construction, the codebook mechanism,
the z bars, or superposition capacity. Capacity stays ≈ D/81 pairs
(clay.md §5.3 item 2). This plan targets **vocabulary** (G-R0, G-R1), not
capacity (G1, T3).

**Why it must be frozen first:** here a name is a seed — `atom(name)` is
SHA-256 of the string (clay.md ground rule: "Atoms, codebooks and operators are
regenerated from seeds and never stored"). So this layer decides what every
future atom is derived from. Renumbering IDs later rebinds every atom and
invalidates every clay ever written with them. IDs are issued once, or the
architecture does not work.

---

## 1. The ID grammar

Generalizes the original `EN-000000` idea: language tag + class letter +
fixed-width base-36 serial. The class letter is what the request's `A000` /
`S000` / `E000` patterns already implied — one uniform grammar for every token
class instead of parallel schemes.

```
<id>     := <lang> "-" <class> "-" <serial>        # closed classes (3 fields)
<id_w>   := <lang> "-" "W" "-" <pos> "-" <serial>  # open-class words (4 fields)

<lang>   := "EN"          # ISO 639-1. Reserved now so it never needs retrofitting.
<class>  := W | P | D | A | S | E | #
           # W word · P pronoun · D determiner/article · A letter
           # S symbol/punctuation · E emoji · # numeric literal
<pos>    := N | V | A | R    # WordNet's own POS letters (noun/verb/adj/adv)
<serial> := [0-9A-Z]{6}      # base-36, UPPERCASE, fixed width — class W, P, D
           | <canonical literal>  — closed classes may use the literal itself
```

Examples:

| token | ID |
|---|---|
| *dog* (noun sense) | `EN-W-N-0A0B0C` |
| *run* (verb sense) | `EN-W-V-1D2E3F` |
| *he* | `EN-P-HE` |
| *the* | `EN-D-THE` |
| *A* / *!* / *😀* / *42* | `EN-A-A` / `EN-S-!` / `EN-E-😀` / `EN-#-42` |

Sentence framing (§3): `EN[EN-W-N-0A0B0C EN-W-V-1D2E3F EN-D-THE]` — single
ASCII space separates IDs; IDs contain no space, so parsing is unambiguous.

### 1.1 Why alphanumeric, and how much room it buys

| serial form | ID space per class per language | vs goal.md §10 (10⁶) |
|---|---|---|
| 6 digits — the original `EN-000000` | 10⁶ = 1,000,000 | **exactly the floor, zero headroom** |
| **6 base-36 — `0A0B0C`** | 36⁶ = 2,176,782,336 ≈ 2.18 × 10⁹ | ~2,177× headroom |
| 5 base-36 (if width must shrink) | 60,466,176 | ~60× headroom |
| 6 case-sensitive base-62 | 62⁶ ≈ 5.68 × 10¹⁰ | **rejected** — see law 2 |

The correction to alphanumeric is right and it is load-bearing: pure digits
would run out *exactly* at goal.md §10's target vocabulary with nothing left
for symbols, senses, or growth. Six base-36 positions ≈ 2.18 billion IDs per
class per language. Only the open classes (W, and to a lesser degree P, D)
need that space — letters, symbols, emoji and numerals are bounded sets, so
they take a canonical literal serial instead.

**Decided 2026-10-07 (user approval): 6 base-36 positions for every
open-class ID and for every `shape_id` (§11). The width is now fixed, not a
preference.**

### 1.2 Canonicalization laws

Every law below exists because breaking it produces a **different atom for the
same intended token** — a silent wrong atom, the encoding-layer analogue of
clay.md §5.3 item 4 (a tag mismatch that reads like a physics failure).

1. **IDs are issued once, append-only, never recycled or renumbered.** A
   registry entry maps one ID to one dataset entry for the life of the project.
2. **Exactly one canonical string per token.** Serials are UPPERCASE; all
   literals are Unicode NFC; POS letters are uppercase `[NVAR]`. A variant
   spelling, case, or normalization of an ID must never reach a seed — and E1
   (§8) proves it does not.
3. **Numerals canonicalize to plain decimal ASCII**: `42`, `-7`, no leading
   zeros — `007` and `7` are the same ID or the spec says which is not.
   Floats/fractions have no rule yet (open decision O5).
4. **Emoji and Unicode literals pin a dataset Unicode version.** ZWJ
   sequences, skin-tone modifiers and variation selectors are distinct
   sequences and therefore distinct IDs; the loader emits sequences verbatim.

---

## 2. What an ID is, and is not, in this architecture

- **The clay never parses an ID.** A write binds `key ⊗ role ⊗ filler`, and
  the filler is a *codebook slot*. The mapping `slot ↔ ID ↔ word` lives in a
  classical registry and counts as **metadata bytes** under goal.md §11 and
  PLAN.md G6.
- **The ID carries no semantics.** `atom("EN-W-N-0A0B0C")` is indistinguishable
  from random. Encoding "EN" or "N" into the string does not teach the clay
  that the token is English or a noun — PLAN.md §0.2: *meaning lives in the
  relations*. The registry holds **addresses**; the clay holds **edges**. If
  definitions become readable from the ID table alone, goal.md §11 fails on
  storage displacement.
- **Then why structure the ID at all? Routing, not semantics:**
  - class letter → stoplist leaf test with zero clay access (§5)
  - language/class prefixes → first-cut shard key for G-R1's codebook-RAM
    problem (hash-sharding already measured lossless, clay.md §5.3 item 11)
  - POS field → TRAINING.md §2.1's R-POS role becomes free to implement
    (`atom(f"pos:{pos}")`) — still the trivial baseline; R-DEF stays default
  - human-debuggable manifests and logs
- **Cost contrast for §11:** the registry is tiny — 10⁶ entries × ~20–30 B ≈
  **~25 MB** — while codebook atoms cost 256 KB *per word* (D = 65,536
  float32), i.e. ≈12.8 GB at 50k words (TRAINING.md §2.2). IDs neither fix nor
  worsen G-R1; sharding does.

---

## 3. Sentence framing: `EN[id id ...]`

- The bracketed form is a **wire format** for datasets, manifests and logs —
  not the clay representation. Two different things, kept apart on purpose.
- **Order inside a sentence cannot be bundle position.** The BAG law
  (TRAINING.md §2) forbids position-as-role: positional rotations measured
  cos 0.15–0.36 against 0.80 for plain bundles. On the clay, order must be
  explicit — successor edges (`word --next--> word`), role-per-slot bindings,
  or a recipe. Which one is open decision O3 and gets its own gate before
  anything is written.
- Precedent: T7 already round-tripped 100 sentences of 8 words to text —
  sentence tokens work today; only the framing formalism is new.

---

## 4. The ISA identifiers — two different things wearing one word

The request says *identifiers ISA: noun, verb, adjective, etc.* That single
word covers two mechanisms, and conflating them is the main trap in this plan:

**(a) POS as metadata — goes in the ID.** The `pos` field (§1) gives every
open-class word a POS in its own name. This is coherent only because IDs are
**sense-level** (§6): a noun-*run* and a verb-*run* are different synsets in
WordNet, hence different IDs, hence the POS field is never ambiguous. POS also
enters the dataset as a per-entry column, so a classical loader can filter
`noun` without touching the clay.

**(b) `A isa B` as knowledge — lives only in the clay.** goal.md §6's
composition relation (`A isa B`) is a role-filler binding:
`role:isa ⊗ filler(target's codebook slot)`. It is tested by G3/G-R4, never by
an ID field. Storing *that* in the name would be storage displacement.

A third possibility, for later: POS stored as clay **edges** (`dog --isa-->
noun`). That is a relation-set question (TRAINING.md T-5), costs one stored
pair per edge, and at 10⁵ words can only live sharded (S0) or through
sequential rotation — capacity is ~810 pairs concurrently, not 10⁵. Not part of
this plan; flagged so it is not assumed.

---

## 5. Pronouns and articles — the "hook"

TRAINING.md §3 stop condition 1: *leaf word: in a frozen stoplist of
primitives (function words, numerals)*. The requested special IDs **are** that
stoplist, made addressable: classes `P` (pronoun), `D` (determiner/article),
`#` (numerals).

- Because the class sits in the string, a regress walk classifies a leaf
  **before any clay access**: split the ID, field 2 ∈ {P, D, #} → stop, answer
  is the word itself. One string test, zero decode cost.
- These classes are *type-level* (one ID for the word *he*), while W is
  *sense-level* (two IDs for *bank*). Deliberate: function words are frozen
  leaves and need no senses.
- "Hook them" has two readings — open decision **O2**: (a) hook into the
  regress as terminator/leaf (in scope, above); (b) hook to an antecedent —
  coreference, *"he" → the person* — which is a new edge type needing its own
  pre-registered gate, not an encoding detail.
- The exact frozen lists (English pronouns, determiners) are **published by E0
  from the loader output**, not hand-typed into this spec from memory.
  *(Published 2026-10-07: P 43, D 29, `#` 0–999 — `results/e0_registry.json`)*

---

## 6. Dataset: WordNet chosen; ConceptNet deferred

Judged against what this architecture needs: definitions for the regress,
POS per entry, `isa` structure, and **stability** (IDs are seeds, so the
source's numbering must be reproducible forever).

| need | WordNet | ConceptNet |
|---|---|---|
| definitions (regress edges) | gloss on every synset | sparse / absent |
| POS per entry | native (`n v a r`) | none |
| `isa` structure | hypernym tree, curated | IsA present, machine-extracted |
| size | ~10⁵ (≈117k synsets, ≈155k lemmas) | ~10⁶+ nodes, tens of millions of edges |
| stability for seeds | frozen release, fixed synset numbering | versioned but republished |
| noise | curated | machine-extracted, long tail |
| license | free with Princeton citation | CC BY-SA 3.0 (attribution + share-alike) |

**Decision: WordNet is the primary source.** It is the only one of the two
that answers the request out of the box: POS identifiers are native, glosses
are the definitions the regress walks, hypernyms are the `isa` edges, and a
pinned release makes IDs reproducible (gate E1). ConceptNet is deferred, not
rejected: its value is *relation diversity beyond isa* (UsedFor, PartOf,
AtLocation …), which serves goal.md §6 — but its noise profile needs its own
gate and its CC BY-SA obligations would amend TRAINING.md §1's attribution
clause.

**Sense-level IDs (recommended, open decision O1):** one ID per **synset**, not
per surface string. *bank* (financial) and *bank* (river) get two IDs, two
codebook slots, two atoms. This is what makes POS-in-ID consistent, and it
matches decode: the clay already scores every codebook row independently, so
ambiguity becomes two rows resolved by context or by refusal (§3's z refusal).
The registry keeps `lemma → [IDs]` as an index (metadata bytes).

**Scale honesty:** WordNet ≈ 10⁵ senses is **one order below goal.md §10's
10⁶**. The dataset swap does not solve §10. Two paths (open decision O4):
hybrid corpus (WordNet authoritative, Wiktionary/ConceptNet supplemental), or
reaching 10⁶ mostly through *derived* concepts (derivation.md recipes; T7
measured 5.0× from prototype sharing). Published plainly: **this file is not a
§10 solution.**

---

## 7. What this plan does not change

- **Capacity.** ≈ D/81 pairs is a property of the clay, not of the names
  (clay.md §5.3 item 2). IDs change vocabulary, not pairs.
- **Bars.** This is not a representation change, so z = 6.5 stands —
  TRAINING.md §5's bar-per-representation rule cuts both ways: no new
  representation, no recalibration, and no silent bar move either.
- **The codebook-RAM problem.** IDs are ~25 MB; the atoms are 12.8 GB at 50k
  words. G-R1's bar is untouched. Prefixes only give sharding a semantic first
  cut (class/language prefix, then hash-of-ID within it) — and hash-sharding
  was already measured lossless (clay.md §5.3 item 11).

### 7.1 Fit against goal.md's twelve criteria

| criterion | how this file touches it |
|---|---|
| §2 deterministic reconstruction | E1: id → atom must regenerate byte-identical in a fresh process |
| §10 KB scaling to 10⁶ | word-ID space (36⁶ per class) is sized *above* §10 so naming never becomes the binding limit; the vocabulary itself stays short (WordNet ≈ 10⁵ senses, §6) and the path to 10⁶ is open decision O4 |
| §11 no storage displacement | registry counted as metadata bytes in G6; §11 of this file forbids expanded fields in the registry |
| §12 reconstruction cost | ID parsing is O(1) string work; atom/codebook regeneration unchanged — vocabulary-vs-latency stays G-R6/G7's measurement |
| §1 fixed size, §3–§9 | no interface: the naming layer sits above the substrate, changes no representation, so no bar moves |

---

## 8. Gates (pre-registered before any loader exists)

| gate | what | pass |
|---|---|---|
| **E0. Registry integrity** (no clay) | Load the pinned WordNet release, assign IDs, build the registry; publish per-class and per-POS counts, duplicates, unmappable tokens; record license attribution | 0 ID collisions; 0 non-canonical strings; **≥100k word entries with ≥1 definition** (inherits G-R0's bar); attribution recorded |
| **E1. ID → atom stability** | Fresh process rebuilds the registry from the dataset alone; every ID must regenerate byte-identical atoms and codebook rows; case/NFC variants must not resolve to a second ID | 100% identical; 0 variant IDs |
| **E2. Stop-class routing** | Every P/D/# ID classifies as a regress leaf from the string alone, before any clay access; W IDs do not | 100% correct against the frozen stoplist |
| **E3. Prefix-shard readout** (feeds G-R1; G-R1 owns the bar) | Report bytes materialized per query: whole codebook vs prefix-narrowed shard vs hash shard | report only — pass/fail belongs to G-R1's ≥95% / RAM bar |

E0–E2 are plumbing bars (smoke-grade); none closes a goal.md criterion alone —
G-R0 does, and it needs E0's numbers. **Full population, never a sample, for
any bar that closes a gate** (TRAINING.md §5).

**Results (2026-10-07, `experiments/e0_registry.py`, `results/e0_registry.json`)
— all bars pre-registered above, run against the pinned WordNet 3.0 tarball
(sha256 `658b1ba1…`):**

| gate | verdict | measured |
|---|---|---|
| E0 | ✅ **PASS** | 117,659 synsets parsed (N 82,115 · V 13,767 · A 18,156 incl. **10,693 satellites** mapped from the data-file `s` POS · R 3,621); **0** unmappable, **0** collisions, **0** non-canonical; **117,659** entries with ≥1 definition (bar ≥100k); registry = pointers only, 11,412,636 B, round-trips key-for-key; frozen stoplists published (P 43, D 29, `#` 0–999); 24 stoplist tokens also exist as corpus lemmas (class test must precede lemma lookup); attribution recorded — license header in all four files, tarball + dict sha256s |
| E1 | ✅ **PASS** | fresh process rebuilt all 117,659 IDs from the corpus alone; atom SHA-256 **and** float32 codebook-row digests byte-identical parent↔child (483 s each); variant IDs **0** (lowercase/NFC/NFD never resolve to a second ID) |
| E2 | ✅ **PASS** | routing accuracy **1.000000** over 118,731 IDs (P 43 + D 29 + `#` 1,000 leaves; W 117,659 non-leaves); 0 mismatches, pure string split before any clay access |
| E3 | report only | bytes per query: whole codebook **30.84 GB** vs prefix-N shard **21.53 GB** vs hash256 shard (256 buckets, 407–560 rows) max **0.147 GB** — no verdict; G-R1 owns the ≥95% / RAM bar |

---

## 9. Open decisions

- **O1.** Sense-level vs lemma-level IDs. Default: **sense-level** (§6).
- **O2.** Pronoun "hook": regress leaf only (default) vs coreference edges
  (separate gate, later).
- **O3.** Sentence order on the clay: successor edges vs role-per-slot vs
  recipe. Needs a gate before real-ID sentences are written.
- **O4.** Scale path to 10⁶: hybrid corpus vs derived-concept growth.
  WordNet alone is 10⁵.
- **O5.** Numeral grammar: range, negatives, floats/fractions — exact rule not
  yet written (§1.2 law 3 covers plain decimals only).

---

## 10. Risks

1. **Canonicalization bug = silently wrong atom** — the ID-layer analogue of
   clay.md §5.3 item 4. E1 exists for exactly this.
2. **Storage displacement.** If the registry grows definitions to become
   useful, goal.md §11 fails. Registry = addresses only; its bytes are always
   reported in G6.
3. **POS-in-ID is a false friend.** It lets *classical* code route by POS; it
   teaches the clay nothing (PLAN.md §0.2).
4. **Dataset churn.** A corpus update that renumbers entries rebinds atoms.
   Pin the release; IDs never migrate silently; a version bump is an
   amendment-log event.
5. **License change.** Leaving Wiktionary changes TRAINING.md §1's CC BY-SA
   attribution clause — record WordNet (and later ConceptNet) attribution per
   run, not from memory.
6. **WordNet's 10⁵ ≠ 10⁶.** Publishing the dataset swap without §10's path
   would overstate progress.

---

## 11. Shape IDs — small names, not stored shapes

*Added 2026-10-07, same day as §1–10, still before any registry code.*

With §1's word IDs as the alphabet, a shape is just the framed payload
`EN[id id ...]` bound to its eight roles — so yes: shapes get IDs too, and the
shape registry is `shape_id → payload source`. Three design points, ordered by
how badly they break things if missed:

**1. `shape_id` is a *name*, and the name must stay invertible.**
`atom(shape_id)` derives the key atom (fixed SHA-256 output, always D bits),
and erase-by-name needs id → fields: `Clay.erase(key, roles, fillers)` must
rebuild the exact payload to subtract it. **Pure content addressing is
therefore rejected** — `SHA-256(payload)` cannot be inverted. Legal
generators of id → payload:

- **seed-derived** (synthetic shapes, as `content(i, m, V, tag)` works today):
  the id *is* the seed; nothing stored;
- **dataset-referenced** (real shapes): the registry stores a pointer (synset
  + frame ref); the payload comes from the pinned corpus.

**2. Small is nearly free — but only the registry pays for it.** Key atoms,
decode cost (66–76 ms/shape), capacity (≈ D/81 pairs) and the z bar are all
independent of name length. Length touches only goal.md §11's byte
accounting:

| width | ID space | verdict |
|---|---|---|
| 4 base-36 | 1,679,616 | only ~1.7× goal.md §10's 10⁶ — too tight for lifetime shapes |
| 5 base-36 | 60,466,176 | comfortable |
| **6 base-36 — `SH-0A0B0C`** | 2,176,782,336 | **decided 2026-10-07**: uniform with §1's word-ID width |

`SH-0A0B0C` is 8 bytes; an entry (id + pointer) ≈ 24 B, so 10⁶ shapes ≈
**24 MB of generator-side bytes** — against 128 KB *per shape* expanded
(~128 GB at 10⁶). G6/W0 report those bytes honestly; the ≥10× claim (G6) is
measured against the expanded-vector baseline, never against zero.

**3. Registry stores addresses; the clay stores the bindings; the corpus
stores the text.** If the registry holds the canonical `EN[...]` string inline
instead of a pointer, that is still legal — those bytes are the same ones the
corpus already holds — but they must be counted as generator bytes (goal.md
§11 displacement). What must **never** appear in the registry is the expanded
fields (`role:0..7 × filler` per shape): the payload duplicated outside the
clay would fail §11 outright.

**Teaching lifecycle (2026-10-09, user):** source databases (a science
corpus, a facts DB) are training **inputs**, never system storage. Words
are resolved through word_ids (§3's `EN[id id ...]` framing), shapes are
harvested as id-frames, and the source database is **not saved** — what
persists is the knowledge *pattern* only: registry recipes (generator
bytes, counted) plus live clay bindings. The full corpus text is needed
only during parse runs (and for erasing pointer-style entries, point 1);
runtime stays corpus-free because atoms derive from ids (E1) and
display lemmas come from the registry's `lemma_index` (counted
metadata). Red line unchanged: recipes that only *point into* a
retained database ARE goal §11's displacement cheat — discard-the-DB is
honest only with self-contained (inline) frames, and those bytes are
counted (G6 decides if the strategy clears ≥10×).

**4. Two-level addressing — the 1-byte live handle (decided 2026-10-09).**
The global name stays 6-char base-36 (point 1's invertibility and the
2026-10-07 lock stand). What clay **produces as the cue** — the thing
harvested at training (D1) and the thing bindings address — is a **1-byte
slot handle**: 256 live shapes per clay/expert scope. It fits measured
capacity (T3's cap 75, G1's largest quoted load 200, both < 256), costs
one byte per live slot, and is "our version of weights": the registry
mapping (scope, byte) → global name → payload source is mutable and
easily updatable, while nothing enters the clay (D1). The registry
allocates a handle on write and frees it on erase, so the byte space
tracks the live set — sequential reuse (handoff §6's direction), not
lifetime allocation. A 257th shape live *simultaneously* cannot be
addressed: exact-or-refuse — the manifest refuses the write (clay.md
§5.3 item 7's refuse-don't-saturate law); it is never silently evicted.
A combined concept resolves to ONE registry entry with its own handle
the same way (the expert-registry binding D2 declared).

**Duplicate-write hazard (T6).** Writes are additive: writing the same
`shape_id` twice leaves amplitude 2, and one erase leaves residue. The
manifest — never a sample — must refuse a write whose shape_id is already
live (clay.md T6: sampled verification let a bad write through; the full
manifest did not).

**Boundary note:** the id maps a shape to its *key*; mapping each payload word
to a *filler slot* is the union codebook — G-R1's blocking problem — and is
unchanged by this section.

---

## 12. Amendment log

| date | change | reason |
|---|---|---|
| 2026-10-07 | File created: ID grammar, sentence framing, POS/ISA split, pronoun/article classes, WordNet chosen, E0–E3 pre-registered | before any registry or loader code exists |
| 2026-10-07 | §11 Shape IDs added (registry = pointers, 6-char base-36 ids); amendment log renumbered to §12 | shape_id sizing asked before any registry code exists |
| 2026-10-07 | 6 base-36 locked as **decided** for word and shape IDs (§1.1, §11); §7.1 goal-fit table added | user approved the recommended width — lock it before any registry code exists |
| 2026-10-07 | E0 loader maps WordNet data-file satellite POS `s` → class `A` (satellites are adjective synsets); frozen P/D stoplists + `#` 0–999 range published in `results/e0_registry.json` | `<pos> := N \| V \| A \| R` left satellite handling to the loader; decided at E0 with counts published (10,693 satellites) |
| 2026-10-09 | D1 + D2 decided (clay.md §8): payload = **sentences + facts** (LLM-like); **shape_ids are produced BY clay as the cue and harvested when a shape forms during training — never stored in the clay** (registry entry created at harvest, generator side); expert-registry expansion declared: harvested shape_ids bindable so a combination resolves into ONE concept, ids **≤ 1 byte preferred**, updateable ("our version of weights"); Python proves, **Rust is the target runtime**, speed deferred | the ≤ 1-byte width conflicts with §11's 2026-10-07 6-base-36 lock — scope (live-slot cue handle vs global replacement) pending user answer; recorded before any registry code |
| 2026-10-09 | Two-level shape_id addressing decided (**§11 point 4**): global 6-char base-36 names kept; the cue clay emits and bindings address is a **1-byte live handle** — 256 live shapes per clay/expert scope, allocated on write, freed on erase, 257th live shape refused (exact-or-refuse) | user chose live-handle scope over global replacement — measured caps 75/200 fit under 256; resolves the pending-width item logged earlier today |
| 2026-10-09 | Teaching lifecycle recorded in §11.3: source databases are training **inputs**, never storage — words resolved through word_ids, shapes harvested as self-contained id-frames, source DB not saved; knowledge pattern only persists (recipes + bindings); corpus text needed only for parse runs and pointer-style erase; runtime corpus-free via id-derived atoms + registry `lemma_index` | user design statement on how science/facts get taught after D2; ties §11.3 to goal §11's displacement red line (pointing into a retained DB = cheat; G6 rules on ≥10×) |
| 2026-10-11 | **Cue-address decision: `shape_id` is no longer required as the clay's *address*.** Measured by `experiments/diag_cue_address.py` (diagnostic, non-binding): three address strings for the same 50 shapes and the same payloads - `key:SH-…` (allocated id), `key:W…` (word_id), `key:EN[…]` (frame built from word_ids) - gave **identical counts at every (seed, z)** (450/450 exact each, refused 0, wrong 0, mean z 12.74-12.86), with 540/540 unwritten cues refused, because the key atom is SHA-256 of its string and the counters cannot tell one string from another. What the string does change is collision structure: 8 shapes written under ONE shared word gave a confident **WRONG at z 6.5** (arm D), so **an address must be unique per shape**. Consequence for §11: `shape_id` is retained for **registry-side jobs only** - the cue clay emits at harvest (D1), the 1-byte binding handle (§11 point 4), and the provenance tag M1 reads - and is **dropped as an address** wherever a word or a frame already identifies the thing (rules, reasoning, sentences). Open: D4 in clay.md §8, the flat / 0-bytes-beyond-vocabulary goal. | user 2026-10-11; probe `experiments/diag_cue_address.py`; byte accounting measured the same day: registry 10.88 MiB of which ~74% is JSON encoding overhead, packed equivalent 3.83 MiB (2.84x), ID strings 1.53 MiB and 100% derivable from array position, lemma floor 1.63 MiB, clay fixed 131,072 B |
| 2026-10-11 | **D4 design filed (derivation.md §10): signature addressing** - address = `atom("sig:" + hex(SHA-256(canonical(payload))))`, no allocated id strings; §11 point 1 amended BY ADDITION: a third legal generator of id -> fields is **decode-derived** (decode at the sig address, exact-or-refuse, then invert) - the digest is never inverted, the payload is RECALLED, and the generator is legal only on the T4/K0-measured path, with the stated limitation **erase capacity == recall capacity** (refusal-only past load, onset probe 2026-10-11). Two-level handles (§11 point 4) kept whole: the live table maps handle -> sig. NOT adopted, NOT run; frozen gates D4-0 / D4-1 in derivation §10, runners named there. | user asked for the D4 design 2026-10-11; byte audit + diag_cue_address measurements the same day; recorded before any D4 runner exists |
| 2026-10-11 | **D4 ADOPTED (user)** - signature addressing over shape_id; §11's id-string registry path superseded for addressing (shape_id retains only its registry-side jobs: harvest cue, 1-byte handle, provenance tag). D4-0 / D4-1 un-frozen, runners next. Noted at adoption: D expansion is a ship-time action (post-PoC); whether bigger D slows reads is an open latency question (Rust target may absorb it), measured later with G-R6 / G-R7. | user weighed the shape_id-vs-D4 brief: an id-table scaling with knowledge = the LLM parameter bottleneck; zero-byte learning preferred; erase==recall limitation judged non-blocking under sequential-reuse discipline |

**Owed on adoption** (not done by this file): a TRAINING.md §7 amendment-log
entry for the dataset swap in §1, and cross-references from PLAN.md /
handoff.md file maps.
