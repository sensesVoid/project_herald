# HANDOFF — read this first in a new session (written 2026-10-06)

Project: **Clay** — a fixed-size ternary memory that remembers how to become a
shape. Clean-room rebuild from `clay.md`, which is the source of truth.

---

## 1. Retrieval procedure (do these in order)

1. Read `specs/goal.md`. It is the **goal** — twelve success criteria and the
   falsification conditions.
2. Read `specs/clay.md`. It is **layer 1, the substrate**, and the source of
   truth for every gate bar and reference number in T0–T7.
3. Read this file top to bottom.
4. Run the gates **from the repo root** (each writes its own raw numbers into
   `results/results.json`):
   ```
   .\.venv\Scripts\python.exe experiments\gates.py T0
   .\.venv\Scripts\python.exe experiments\gates.py T1
   .\.venv\Scripts\python.exe experiments\gates.py T2
   .\.venv\Scripts\python.exe experiments\gates.py T3
   ```
5. Query the project memory for prior findings. **`sqac` is NOT on PATH, and
   `~/bin/sqac` is a BASH guard script — from PowerShell it dies with "Cannot
   run a document in the middle of a pipeline."** The real binary is the
   Python 3.12 user install (it is **not** in `.venv`, and `python -c "import
   sqac"` fails — do not go looking for a module):
   ```
   & "C:\Users\geral\AppData\Roaming\Python\Python312\Scripts\sqac.exe" search "<topic>" --db .sqac/project.sqac
   & "C:\Users\geral\AppData\Roaming\Python\Python312\Scripts\sqac.exe" teach "<content>" --key "<key>" --source "<src>" --db .sqac/project.sqac
   ```
   **`--db` is never optional.** `teach`/`search`/`stats`/`compact` default to
   `./memory.sqac`, so omitting it silently writes a STRAY cartridge instead of
   the project's; that exact failure swallowed 60 unique facts on
   2026-09-17..27, unrecovered until 2026-10-02 (the guard's own header
   documents it — read `~/bin/sqac` if the behaviour ever looks wrong).
   `init` and `pack` are the only two subcommands that take **no** `--db` and
   require an explicit `-o` / `--out-dir`. Cartridge: **173 entries** after the
   X15 landing (2026-10-15); `stats` prints the count.
6. Check `results/results.json` for recorded gate outcomes.

---

## 2. Where things are

```
specs/        the five documents that define the work
src/          the substrate and the fresh-process verifier
experiments/  gate runners and diagnostics
results/      the evidence ledger and reports
.artifacts/   regenerable working files (gitignored)
```

| Thing | Path |
|---|---|
| **THE GOAL** | `specs/goal.md` |
| **Layer-1 substrate (source of truth for the box)** | `specs/clay.md` |
| Training regime (dictionary, infinite regress) | `specs/TRAINING.md` |
| Layer 2 — derivation and composition | `specs/derivation.md` |
| Gate order and status against goal.md | `specs/PLAN.md` |
| Encoding: word/shape IDs, dataset swap, gates E0–E3 | `specs/encoding.md` |
| Substrate: atoms, codebook, Clay, decode | `src/clay.py` |
| Folder layout, single source of truth | `src/paths.py` |
| Gates, one function each | `experiments/gates.py` |
| Fresh-process verifier for T2 | `src/recall_fresh.py` |
| Investigations whose answers became law | `experiments/diag_*.py` |
| 24-seed threshold comparison | `experiments/t3_wide_seeds.py`, `experiments/t3_report.py` |
| Recorded gate numbers | `results/results.json` |
| Wide-seed report | `results/t3_wide_report.json` |
| Project memory cartridge | `.sqac/project.sqac` (gitignored — rebuild with `sqac init . -o .sqac`). **Binary: `C:\Users\geral\AppData\Roaming\Python\Python312\Scripts\sqac.exe`, NOT on PATH**; `~/bin/sqac` is a bash guard that also enforces `--db` (§1 step 5) |
| Interpreter | `.venv\Scripts\python.exe` |

**Reference material, NOT source of truth** (read if a question comes up,
never cite as a result):
- `Grey_Alien\Project_SynthQuant\HD_MOE` — a related but *different* program.
  Its SR-2..SR-7 tested "cue drives the clay"; note the owner's ruling on that
  series: SR-2 declared its own probe **vacuous**, SR-6 was **falsified by its
  own run**, and SR-6b found a **second leak axis** the SR-5 law did not have.
  Treat SR's conclusions as *unproven*, not settled — but its two useful
  measurements stand: CONTAINMENT-0 (≥128 role-bound slots clean, depth 6) and
  the DCT graduation regime reused in `specs/TRAINING.md`.
- `Grey_Alien\_archive` — retired work (KGM, HRR/SDD literature notes). Source of
  the BAG law (definitions are order-free sets) and the A-9.1 law (never snap a
  bind/unbind product).

---

## 3. State at handoff (2026-10-06)

**Prioritized pending tasks (2026-10-07):**

1. ~~**G2 full run**~~ **DONE 2026-10-07: FAIL — measured, as pre-registered.**
   4 seeds × 3 loads × K ∈ {128…4096}: no K meets ≥95%; best 10.2% at the
   operating load 100 (K=4096), 79% at load 50; wrong = 0 and FP = 0
   throughout (all refusals). Signal retained flat 0.53–0.59 = top-K selects
   crosstalk. Recorded: `goal_gates.G2`, `results/g2_sparsity.json`, PLAN §1
   row 5.
2. ~~**T4 exact undo vs full manifest**~~ **DONE 2026-10-07: two results,
   both published.** z 5.5: **150/150 PASS** (= clay.md reference). Headline
   z 6.5: **142/150 FAIL** — refusals only, 0 wrong, because load 100 sits
   above T3's cap of 75; all 8 failed trials repaired back to H0 after the
   digest was recorded. First build had a seed-blind tag (3 identical
   "seeds") — fixed and recorded as clay.md §5.3 item 12. **Diagnostic
   confirms the diagnosis: base 75 at headline z → 150/150. K0 DONE: 15,000
   cycles, drift 0, 0 wrong (2,250/2,250 recalls exact).** G4 **RAN**: FAIL
   as-pre-registered on the 10% reset-time line alone (measured 10.3–10.5%),
   then bar 6 was **decided: amended to 25%, logged** (item 6) → **final
   PASS at the decided bar**. drift 0 over 30,000 resets, accuracy delta
   ≤ +0.001, reused == fresh, FP 0 — every other bar passed on all 3 seeds.
3. ~~**E0 → G-R1**~~ **E0–E3 DONE 2026-10-07** (`experiments/e0_registry.py`,
   results `results/e0_registry.json`): E0/E1/E2 **PASS**, E3 published —
   117,659 WordNet 3.0 word IDs, 0 collisions / 0 non-canonical / 0
   unmappable; fresh process regenerated byte-identical atom + row digests
   on every ID (0 variant IDs); routing 118,731/118,731. **Next: G-R1**
   (codebook RAM) — still blocks G-R2…G-R6. **G-R0 ✅ same day** (word set
   and edges, no clay): 117,659 words, 801,193 resolved edges.
   **G-R1 ✅ 2026-10-08** (`experiments/gr1_codebook.py`, results
   `results/gr1_codebook.json`): PASS, K* = 1,024 words (0.500 GiB of the
   4 GiB bar); z* = 5.0 recalibrated on ternary probes; top-1 rises with K
   (0.977→0.998) but wrong == 0 binds — larger K accepted 1–5 non-target
   winners, so exact-or-refuse passes only at K = 1,024. First launch was
   killed by an OS teardown mid-run; runner gained a per-point crash
   checkpoint (progress persistence only, disclosed in TRAINING §7).
   **G-R2 ❌ 2026-10-08 FAIL as measured** (`experiments/gr2_depth.py`,
   `results/gr2_depth.json`, exit 1): one z-refusal (z = 6.474 vs 6.5,
   short 0.026) in seed 3's depth-1 population broke 100%-exact — 1
   refusal in 11,904 walks. Record both ways: wrong = 0 everywhere,
   capped arm refused 100% beyond MAX_DEPTH=4 (depth_cap), uncapped arm
   100% exact at EVERY depth through 16 — capability did not break;
   first_break_depth = 1 by rule, published as a margin event not a
   depth event. **Decision 2026-10-08: KEEP THE FAIL — no bar moves.**
   No spec gap existed (contrast G4), so lowering z after a 0.026 miss is
   post-hoc tuning; §5's vehicle applies instead — any recalibrated hop-z
   is a fresh pre-registration using this run's distribution as evidence.
   MAX_DEPTH stays at the §3 default 4; the ≥16 capability record feeds
   that future pre-registration.
   **G-R3 + G-R4 pre-registered 2026-10-08** in TRAINING §4, before any
   runner: G-R3 freezes the R-CTX head extractor (clause split at
   punctuation, last non-stop token as head, ctx: namespace), paired vs a
   fresh R-DEF arm at K = 1,024, z* = 5.0, Δ ≥ +5.0 points pooled; G-R4
   freezes constituent readback (protocol A), query-level exact-or-refuse,
   pass = ≥90% exact AND wrong 0 AND ≥ +10 points over BOTH controls
   (C1 shuffled-definition derangement, C2 unbound bundle — literal order
   shuffle is a BAG-law no-op, disclosed).
   **G-R4 ✅ 2026-10-08 PASS** (`experiments/gr4_composition.py`, results
   `results/gr4_composition.json`, exit 0): 1,412 composed queries full
   population — main 95.75% exact, **wrong 0**, C1 collapsed to exactly 0
   (graph-use proof), C2 at 70.61% with 415 control-wrongs; deltas
   +95.75 / +25.14 pts vs +10 bars. "Wrong = 0" read as the main arm's
   (all-arms reading would be unsatisfiable by construction — disclosed in
   §4). Main arm asserted integer-equal to G-R1's K=1,024 probes per seed
   before any verdict was written.
   **G-R3 ❌ 2026-10-08 FAIL as measured** (`experiments/gr3_headrole.py`,
   `results/gr3_headrole.json`, exit 1): **R-CTX dropped per the frozen
   gate** — pooled Δ = **-12.66 pts** against the +5.0 bar (R-DEF
   97.35% vs R-CTX 84.69% at 2,417 probes/arm, full eligible
   population), **wrong = 363 in the R-CTX arm** (R-DEF wrong = 0;
   byte- AND integer-cross-checked against G-R1's published 748/731,
   572/558, 1,097/1,064); per-seed Δ -9.49 / -6.82 / -17.87; R-CTX
   refusals only 7 — clause-shared roles accepted one cleanup winner
   per clause and turned non-dominant constituents into accepted
   wrongs (the single-clause mechanism, measured). Loader edge list +
   stats byte-equal to `gr1.load_edges` (117,659 words); smoke 42/42.
   Negative recorded, no bar moved.
   **G-R5 + G-R6 pre-registered 2026-10-08** in TRAINING §4, before any
   runner: G-R5 freezes the battery (REORDER/DROP/SYNONYM constructions,
   verdict answers, DCT ≥ 0.95 ∧ GC = 1.0 ⇒ all-exact graduation,
   the probe-space harvest — synthetic-checked pre-runner, §7 row —
   plus the 50-loop SEAL rule and purge/§11 accounting); G-R6 freezes
   the 100 ms budget (goal.md §12 named no number — chosen here,
   disclosed), ≤1.5× activated-shape flatness at every seed × K, the
   N/K grids, and the no-cache synchronized timing protocol.
   **G-R5 ✅ 2026-10-08 PASS** (`experiments/gr5_dct.py`,
   `results/gr5_dct.json`, exit 0, 180 s): full population K = 1,024,
   seeds 1-3 — **829/845 graduated = 98.1%** (per-seed 98.2 / 97.8 /
   98.2% vs the ≥90% bar on EVERY seed), 16 sealed published
   separately and asserted disjoint, never-re-tilt byte check passed,
   purge audit clean (0 of 7,032 gloss/mutant sequences found in the
   artifact); battery 5,620 items (2,360 REORDER / 1,595 DROP /
   1,665 SYNONYM), 567 battery_empty excluded from the denominator
   per the frozen table; DCT = GC = 1.0 at the median; population
   paired with G-R4 exactly (442/383/587 words, 748/572/1,097
   constituents).
   **G-R6 ❌ 2026-10-08 FAIL as measured** (`experiments/gr6_latency.py`,
   `results/gr6_latency.json`, exit 1, 427 s wall under the §7-amended
   < 10 min schedule, bars unchanged): flatness failed at **every one
   of the 15 (seed × K) points**, ratios **67.1–162.8×** against
   the 1.5× bar (N=1 11.4–31.8 ms, N=256 1,656–2,276 ms;
   reconstruct ≈6 ms/shape uncached = ~67% of every cycle — the
   no-cache clause makes the bar unreachable by arithmetic).
   Vocabulary curve at N = 8 did NOT break: **no crossing ≤ K = 15,360
   on any seed** (59.7–87.1 ms, published never barred). Audits clean
   at all 45 points (atom_calls == cycles × N; workspace zeros).
   Schedule/N-grid amendment logged in §7 before the run; old-protocol
   partial deleted.
   **G-R7 pre-registered 2026-10-08** in TRAINING §4, before any
   runner: the bounded-reuse follow-up to G-R6's flatness failure.
   Arm W — the workspace snapshot (bundled M, 131,072 bytes per
   active set, RAM-only, never persisted) restored by copy —
   carries both bars: warm flatness ≤ 1.5× at every seed × K
   AND workspace ≤ 1 MiB per active set (goal.md §10's
   active-memory claim made falsifiable). Arm R — reconstruction
   LRU, capacity 512 = 288 MiB exactly — is diagnostic only
   (expected to STILL fail flatness: write/erase ≈1.7 ms/shape
   survive any reconstruction cache; the arm publishes the
   reconstruction-vs-activation decomposition). The cold arm
   reproduces G-R6's path as a per-point cross-check; reuse is
   answered by endpoints plus the amortization formula, not a live
   reuse-length curve. Run budget < 10 min (standing). **No runner
   is written.**
   **G-R7 ✅ 2026-10-08 PASS** (`experiments/gr7_reuse.py`,
   `results/gr7_reuse.json`, exit 0, 461 s wall incl. 127.5 s
   setup): both frozen bars cleared — warm flatness **15/15**
   (ratios 0.89–1.23 vs 1.5×; N=256 6.7–21.4 ms vs N=1
   6.2–22.6 ms, flat across K ≤ 15,360) and workspace worst
   **133,120 B** vs the 1 MiB bar (snapshot 131,072 + set ids).
   Restore = 0.19 ms of a 6.47 ms warm cycle — G-R6's
   ≈6 ms/shape rebuild never runs. Cold arm 1,732–2,255 ms at
   N=256 (G-R6 path reproduced; 45-point cross-check ratio
   0.751–1.307); arm R **17.8–70.1×** — the frozen
   prediction confirmed (write/erase survive any reconstruction
   cache), decomposition published. Audits clean (atom_calls ==
   cycles × N, restore byte-exact, teardown zeros); amortization
   `total(R)` curves per point — smallest doubling-grid R under
   the 100 ms budget at N=256 is 32 (continuous frozen R* = 21
   at seed 1, K=1,024, both published).
   **G-R8 pre-registered 2026-10-08** in TRAINING §4, before any
   runner: hop-z recalibration with G-R1's calibration rule
   hop-adapted (user choice) — z* = smallest grid z ∈ {4.0…8.0,
   0.25 step} with pooled wrong == 0 AND background FA ≤ 1% on
   seeds 91–93; G-R2's mechanism at depths 1 and 4, one walk
   pass per seed scored offline at every grid z (refusal rates
   published, never a criterion); verdict re-runs G-R2 verbatim
   at z* on seeds 1–3 with unchanged bars; hop-z is
   per-representation — headline 6.5 and every T-gate bar stay
   untouched. **No runner is written.**
   **G-R8 ✅ 2026-10-08 PASS** (`experiments/gr8_hopz.py`,
   `results/gr8_hopz.json`, exit 0, 204.7 s): the frozen rule found
   **z\* = 4.50** — the FA bar binds (4.00: 7.54%, 4.25: 2.65%,
   both > 1%; 4.50: 0.73% with pooled wrong = 0 over 3,840
   calibration walks on seeds 91–93). Verdict at z\* on seeds 1–3
   holds all three G-R2 bars: exact 3,072/1,536/768 at depths
   1/2/4, refused 384/192 at 8/16, wrong 0 both arms, uncapped
   exact through 16. Offline z = 6.5 re-evaluation **ALL MATCHES
   G-R2's stored counts (10/10 rows)**, so the collect-once
   evaluator and the cuda f32 device move are faithful (smoke:
   offline ≡ gr2's live walk; CPU-vs-GPU identical paths,
   max |dz| 1.5e-05). Curve published: refusals 0 ≤ 6.25, 1 at
   6.5, 31 at 8.0 (never a criterion). z\* is per-representation:
   headline 6.5 and T-gates untouched; MAX_DEPTH stays 4.
4. ~~**D2 decision**~~ **DECIDED 2026-10-09 (user): sentences and facts** (LLM-like) — recipe format = `EN[id id ...]` sentence framing + fact records. Decided together with **D1**: shape_ids are PRODUCED BY clay as the cue and HARVESTED when a shape forms during training — never stored in the clay (“the clay remembers how to become the shape”). **Unblocks M0–M2 and R0/R1.** Scope on the record: clay as **expert** modules, registry of harvested shape_ids bindable into ONE combined concept, ids ≤ 1 byte and updateable (“our version of weights”), speed deferred — Python proves, **Rust is the target runtime**. 1-byte scope RESOLVED same day — two-level (encoding.md §11 point 4): global 6-base-36 names + 1-byte live cue handles, 256 live shapes per scope. D3 decided the same day (declined - no global z lowering; exact-or-refuse stays at the headline z 6.5), recorded in section 8.
5. *Landed 2026-10-07:* G1 PASS now reflected in PLAN §1 row 4 (was stale);
   encoding.md cross-refs done — TRAINING §7 amendment row, PLAN E0–E3 gate
   entry, and this file's map row. 6 base-36 IDs **decided**
   (`specs/encoding.md` §1.1, §11).
6. ~~**Decide G4's bar 6**~~ **DECIDED 2026-10-07: amended 10% → 25%,
   logged with the finding** (reset ≥ 4× cheaper than query; headroom over
   ~1.4 points of wall-clock noise; goal.md §8 names no number). Re-evaluated
   offline from stored values: G4 **PASS at the decided bar**;
   as-pre-registered FAIL preserved as `PASS_as_pre_registered`; measured
   10.3–10.5% stays published unchanged.

7. ~~**R0 + R1 (the derivation gates)**~~ **DONE 2026-10-09: both PASS.** Pre-registered in `derivation.md` section 8 before either runner existed (z\* = 5.0 intra-representation carry; relations fixed to isa/part_of/causes, closing derivation's D2-1; handles ruled non-binding for recipe concepts, disclosed). **R0** (`experiments/r0_depth.py`, 268 s): 600/600 exact at depths 1/2/4/8, break-link 100% refused with wrong 0, restore M byte-identical. **R1** (`experiments/r1_recipe_size.py`, 1,121 s): cap 400/400/500 at p=2 and 300/300/300 at p=3 clears the 300-concept bar on every seed, flat control measured 100/100/100 and so reproduces clay.md's reference. Ledger `goal_gates.R0` and `goal_gates.R1`. **Next: M0 to M2 – DONE, item 9.**

8. **Cue-address question asked and answered (2026-10-11).** *Can we drop shape_id and cue the clay from words?* Measured in `experiments/diag_cue_address.py` (diagnostic, non-binding, exit 0): addressing on `key:SH-…`, `key:W…` or `key:EN[…]` (frame of word_ids) is **count-identical at every (seed, z)** - 450/450 exact per arm, wrong 0, mean z 12.74-12.86, 540/540 unwritten cues refused - because the key atom is SHA-256 of its string. One constraint found: 8 shapes under ONE shared word read **wrong at z 6.5**, so an address must be unique per shape. **Landed as amendments:** encoding.md §12 row + clay.md D1 amended (shape_id = emitted cue + 1-byte binding handle + M1 provenance tag, never the address) + **new open D4** in clay.md §8 (flat model, *0 bytes beyond the vocabulary*, proposed shape-signature layer). Byte audit the same day: registry 10.88 MiB ~74% JSON overhead, packed equivalent 3.83 MiB (2.84x), ID strings 1.53 MiB 100% derivable from position, lemma floor 1.63 MiB, clay fixed 131,072 B. **Diagnostic:** `experiments/diag_cue_address.py` (committed with the M0-M2 landing). **Next: M0-M2 pre-registration in derivation.md §9 – DONE, item 9.**

9. ~~**M0 + M1 + M2 (the large-gain gates)**~~ **DONE 2026-10-11: M0 PASS, M1 and M2 RECORD, 3 seeds.** Pre-registered in `derivation.md` §9 before any runner existed (z\* = 5.0 carry, flat reference 1600 → bar 400, storage 170 + 8E, prediction-driven grid containing E = 79). **Run 1 FAILED** on a runner bug in `verdict()` - the decoded rule *position* was used as the affix *value* (60/600 exact, 540 wrong) - disclosed in derivation §9.8 first, fixed, and smoke extended with verdict-level mutation-checked tests (BUG A and BUG B both caught) before run 2. **M0** (`experiments/m0_morphology.py`, 146.7 s): 200/200 exact, refused 0, **wrong 0** every seed, splits exception 20/20 + derived 180/180, **330 pairs = 20.625% of 1600** (bar 400), 5.2-5.9 ms/word, 3 distinct digests. **M1**: evoked 180/180, labels {derived 180, remembered 0} on all seeds - D1 label test clean, address flag only, no shape_id. **M2**: break **E = 79 on all 3 seeds** (802 pairs, saving 1.995, rate 0.395) = the pre-registered prediction; pairs = 170 + 8E everywhere, **wrong 0 across 16 E x 3 seeds**; past the break only refusals appear (first per seed at E = 100/100/79; E = 200 exact 62-69, refused 131-138, wrong 0). Ledger `goal_gates.{M0,M1,M2}`. **Next: C0 to C2 (context matching, clay.md §6.3).**

10. ~~**M2 refusal-onset probe**~~ **DONE 2026-10-11: diagnostic, non-binding** (`experiments/diag_m2_onset.py`, 111.2 s, exit 0, artifact `.artifacts/diag_m2_onset.json`). Re-cut the landed builds at 10 E-points x 3 seeds; **all 30 (seed, E) tallies reproduce the landed M2 rows exactly** (in-code determinism assert); every refusal in every point is an ingredient read below bar; wrong 0. Findings: per-seed first refusal at **E = 100/100/79** - the earlier landing prose "first refusal at E = 100" was seed-1/2-only (**correction landed in clay.md §6.2, this file's item 9 + gate row, and PLAN §3; no landed number moved** - the landed rows always carried seed 3's 199/1/0 at E = 79); no single bottleneck (exception reads dip first on seeds 1/3, stem reads on seed 2); past onset derived refusals are stem-dominated while **rule reads never dip below bar on seed 3** and only at E >= 140 on seeds 1/2; exception reads degrade first and hardest (min-z 2.91-3.02 at E = 200). Reading: past the break it is a plain substrate load wall, not a morphology-mechanism failure. **Next: D4 design (item 11).**

11. **D4 ADOPTED 2026-10-11 (user) - runners next.** Signature addressing: the address is `atom("sig:" + hex(SHA-256(canonical payload)))`, killing the 1,529,567 B id-string block (100% derivable from position, byte audit); uniqueness structural (same payload = same shape = duplicate write refused; collision guard = decode-and-compare per write); erase = decode-by-sig then invert, the T4/K0-measured path, so **erase capacity == recall capacity** (refusal-only past load, per item 10's probe); provenance = 1 bit/entry bitset (14,708 B at 117,659); 1-byte handles kept, live table maps handle -> sig. Frozen gates in derivation.md §10: **D4-0** (fresh process regenerates all 117,659 addresses from corpus + payload alone; artifact <= 2,800,000 B vs today's 11,412,636; 0 stored address strings) and **D4-1** (sig-erase at T3's cap 75, 50 trials x 3 seeds at headline 6.5, digest-identical undo, wrong 0, duplicate-sig and collision-guard refusals). Runners named, none written: `experiments/d4_registry.py`, `experiments/d4_erase.py`. **ADOPTED** over shape_id (rationale: id-table scaling with knowledge = the LLM parameter bottleneck; zero-byte learning; erase == recall non-blocking under sequential-reuse discipline). **D4-0 PASSED 2026-10-11** (`experiments/d4_registry.py`, 927.5 s, exit 0, artifact `.artifacts/d4_registry.bin`): **117,659/117,659 unique signatures** (collision guard holds); a fresh child process regenerates every address **byte-identical** (sig digest + atom digest both match the parent); packed artifact **2,662,959 B** (lemma floor 1,706,955 + pointers 941,272 + provenance 14,708 + header 24) vs bar 2,800,000, with **0 stored address strings** (byte scan for EN- prefixes: 0 hits) – **8,749,677 B under today's registry 11,412,636**. Design constraint surfaced: the canonical payload **must be the pointer `pos:offset`** – a lemma-only payload collides (105,738 distinct for 117,659; 7,923 groups / 19,844 entries share a pos+lemma-set, e.g. four N synsets each glossed only `thing`). **D4-1 PASSED 2026-10-11** (`experiments/d4_erase.py`, 115.6 s, exit 0, artifact `.artifacts/d41_run.log`): erase-from-decoded-fields restores the baseline digest **150/150** (50 trials x 3 seeds) at z 6.5 **and** at z 5.5 / 5.0 diagnostics, **wrong 0**; recall at cap **225/225 exact** (75 x 3 seeds); duplicate-sig re-write refused **225/225** (full manifest, never sampled) with the clay byte-identical; the synthetic collision guard (write a different payload at a live address) refused with the clay intact on all 3 seeds; the smoke/verdict mutation check (erase subtracting WRONG fields) moved the digest, so the bar is not vacuous. **D4 is fully landed: both gates PASS.** The erase == recall limitation is now MEASURED safe at the operating cap. **C0-C2 PASSED 2026-10-11** (`experiments/context_gates.py`, 24.2 s, exit 0, ledger `goal_gates.{C0,C1,C2}`): **C0** related cosine 0.4999 vs unrelated -0.0002 (denominator published), far above 5x, z-separation 148, sharing curve linear in k/8; **C1** top-1 1.000 at 10/20/30% noise, **0 false accepts** / 600 nulls, margin 0.600 · 0.30 · 0.018 (threshold not load-bearing), 1.27 ms/query; **C2** exact 460/500, refused 40 (37 ambiguous, 3 typo-is-a-word), **wrong 0** · edit alphabet = the vocabulary's 69-char inventory (an a-z-only alphabet gave 1 spurious wrong, disclosed + fixed before the verdict). **S0 RAN 2026-10-12 – ❌ FAIL as measured** (`experiments/s0_shard.py`, 105.1 s, exit 1; `results/s0_shard.json`, ledger `substrate_gates.S0`): 800 headwords hash-sharded over 8 files, 3 seeds, full population — exact **743/746/745 of 800** at z 6.5, refused 57/54/55, **wrong 0**; both structural bars held — one file touched per recall **2,400/2,400 (0 violations)** and bytes **8 × 131,072 = 1,048,576 per seed**; refusals track per-shard load (86–113 entries = 688–904 pairs vs the 600-pair exact cap at 6.5), a load wall not a sharding defect; diagnostic z 5.5: 796–797/800. Bar unchanged, box unticked; disclosed pre-run in `derivation.md` §12. **Next in clay.md §7's order: B0** (D0, K1, K2 follow; W0 last).** **S0R RE-RAN 2026-10-12 — ✓ PASS at 16 shards** (user decision, derivation.md §14; `experiments/s0_shard.py --shards 16`, 121.8 s, exit 0; `results/s0_shard_r16.json`): exact **800/800 every seed (2,400/2,400)**, refused 0, wrong 0, one file per recall 2,400/2,400, bytes **16 × 131,072 = 2,097,152 per seed**, loads 38–63 under the cap; ledger `substrate_gates.S0` now carries the PASS with a pointer to the 8-shard FAIL.** **B0 RAN 2026-10-12 – ❌ FAIL as measured, scheme DROPPED** (`experiments/b0_blockcode.py`, 148.4 s, exit 1; `results/b0_blockcode.json`, ledger `substrate_gates.B0`): cap dense **75** → cap block **50** on every seed (ratio 0.667 vs the 1.3× bar), **wrong 0 at all 54 grid points**, dense arm reproduces T3’s cap 75 exactly. **Next in clay.md §7’s order: D0** (K1, K2 follow; W0 last).** **D0 RAN 2026-10-12 – ❌ FAIL as measured (one seed, one field)** (`experiments/d0_scale.py`, 503.4 s, exit 1; `results/d0_scale.json`, ledger `substrate_gates.D0`): caps **150/125/150** at 131k (bar 128) and **300/325/275** at 262k (bar 255); seed 2 missed by a single refused field at N = 150; **wrong 0 at all 39 grid points**; 262k mean = the linear 300 exactly; decode 17–18 / 29–34 ms/shape (first derivation §10.7 speed data point). **Next in clay.md §7’s order: K1, K2** (W0 last).** **K1 + K2 RAN 2026-10-12** — **K1 dual record** (`experiments/k1_margin.py`, offline over the T3 collect-once cache, 8 seeds × 14 loads): strict same-cap clause FAILS on 5/8 seeds (5.0→5.5 costs ≤25 shapes), documented-trade-off clause HOLDS (5.0: 41 FA + 1 wrong; 5.5: 1 FA, 0 wrong; 6.5: 0 FA, 0 wrong, cap 75 every seed; noise ceiling 6.0453 over 8 seeds) — box ticked with same-cap_strict false preserved. **K2 PASS** (`experiments/k2_ternary.py`, 53.3 s, exit 0): calibrated z 4.5, 75/75 exact at load 75 on every seed (seed 3: 100/100 at load 100), wrong 0 at all 36 points, FA ≤ 0.5625% — exact-or-refuse at the integer cap, not dropped. **Next in clay.md §7’s order: W0** (last).** **W0 RAN 2026-10-12 – ✓ PASS, the final gate** (`experiments/w0_dictionary.py`, 133.2 s, exit 0; `results/w0_dictionary.json`, ledger `substrate_gates.W0`): exact **800/800 every seed (2,400/2,400)**, refused 0, **wrong 0**; 16 files = 2,097,152 B/seed; one file per recall 2,400/2,400; median 42–43 ms/entry; clay vs TSV 2,097,152 : 38,496 (\~54× bigger — published per the box). **clay.md §7’s order (steps 1–6) is now COMPLETE.** Remaining open: G5/G6/G7 goal-closing gates + the §10 scale half; §5.4 side results; R2–R4.** **G5 RAN 2026-10-12 – ❌ FAIL as measured (ratio bar), substrate PERFECT** (`experiments/g5_forget.py`, 307.1 s, exit 1; `results/g5_forget.json`, ledger `goal_gates.G5`): 150 trials at load 75 — retained **1.000**, B refused **150/150**, digest bit-identical **150/150**, wrong 0; ratio mean 0.307–0.309 vs ≤ 0.10 — argmax-noise floor ~0.29 (B-after-erase == never-written key, diagnostic; true-row ~0.01–0.07). Measure question = user decision. **Next in the goal-closing chain: G6 storage accounting.** **G6 RAN 2026-10-12 – ✓ PASS, criterion 11 closed** (`experiments/g6_accounting.py`, 0.8 s, exit 0; `results/g6_accounting.json`, ledger `goal_gates.G6`): ratios **49.8×** (W0 set) and **5,519.6×** (registry) vs the 10× bar, every component published even the zeros, §0.2 caveat stated. **Next in the goal-closing chain: G7 latency vs knowledge size.** **G7 RAN 2026-10-12 – ✓ PASS, criterion 12 closed, goal-closing chain COMPLETE** (`experiments/g7_latency.py`, 404.1 s, exit 0; `results/g7_latency.json`, ledger `goal_gates.G7`): arm A per-shape ratio **0.295** on every seed (bar ≤ 1.5×, batching helps); arm B p50 **36–46 ms** at 800/1,600/3,200 entries ≤ the 100 ms budget, flatness **1.05–1.27×** (bar ≤ 1.5×), wrong 0, one file per query; budget break **not reached in the tested range** (published); cross-check reproduces W0’s 42–43 ms. Warm sharded path only — G-R6’s cold FAIL stands. **Remaining open: criterion 10’s 10⁶ scale half; §5.4 side results; R2–R4.** **G8 RAN 2026-10-12 – ✓ PASS, criterion 10 closed, the last unattempted scale half measured** (`experiments/g8_kb_scale.py`, 193.0 s, exit 0; `results/g8_kb_scale.json`, ledger `goal_gates.G8`): ladder 10² → 10⁶, p50 **55.5–57.4 ms** at every scale ≤ the 100 ms budget, flatness **≤ 1.03×** (bar ≤ 1.5×), **wrong 0** over 3,000 queries, exact 3,000/3,000, erase restores the resident digest at every point, substrate 131,072 B constant; §0.3’s superposition prediction checked as arithmetic (~16 h/query for the rejected route). **Remaining open: §5.4 side results; R2–R4.** D expansion ships post-PoC; bigger-D speed open (Rust target).

12. **G5 measure question DECIDED + §5.4 side results DONE 2026-10-13.** The measure decision was delegated by the user; recorded in `derivation.md` §22 (decision) and §23 (S1 pre-registration, frozen before `experiments/side_54.py` existed). **Criterion 7 CLOSED on goal.md §7's own alternative clause** (predefined statistical separation: B refused 150/150, z_after ≤ 4.808 < 6.5 FP bar, retained z ≥ 9.732, digest bit-identity 150/150, wrong 0); the ratio sub-bar stays FAIL in the record (`goal_gates.G5` keeps PASS false + `ratio_bar_pass: false` + decision fields, K1 dual-record precedent); no re-run, no bar moved. **S1** (`experiments/side_54.py`, 391.3 s, exit 1; `results/side_54.json`, ledger `side_results.s54`): box 1 sum identity **bitwise 3/3**; box 2 **not all exact at the headline** (184/182/187 of 200 at 6.5, 200/200 at 5.0, structural bars held, S0 load wall) — box unticked per the frozen rule; box 3 **wrong 0** everywhere, item 10's claim reproduces (key25 ≈ dense, all25 clearly worse), pre-registered claim rule fired 2 floor-level counterexamples (published). **Remaining open: R2–R4 only.** D expansion ships post-PoC.

13. **R2 + R3 + R4 RAN 2026-10-13 — the derivation layer complete, the last gate queue drained** (pre-registered in `derivation.md` §24 before any runner existed). **R2 PASS** (`experiments/r2_verify.py`, 46.1 s, exit 0; `results/r2_verify.json`, ledger `goal_gates.R2`): 600/600 bad recipes refused (4 kinds x 50 x 3 seeds), rollback digest bit-identical 600/600, good-control 600/600 kept, wrong 0; **the dup corruption is byte-identical to the source after binding** (repeated role = elementwise sum of fillers) and is refused only by pre-write drainability verification. **R3 PASS** (`experiments/r3_forget.py`, 115.5 s, exit 0; `results/r3_forget.json`, ledger `goal_gates.R3`): primitive + mid-level removals on the d=4 build, dependents 770/770 refused (wrong 0), non-dependents exact, restore byte-identical 6/6. **R4 PASS** (`experiments/r4_depth_cost.py`, 875.7 s, exit 0; `results/r4_depth_cost.json`, ledger `goal_gates.R4`): depths 1-8 x loads 200/400 x 3 seeds = 48 cells, wrong 0 everywhere; refusals only at load 400 (≤0.5%, load wall reported); median ms/query 35.6→45.3 d1→d8 at load 200, ms/hop flat ~30-35 (cold hops 1…255). **Every gate in clay.md §7 and §6.1 has now been run; the gate queue is empty.** Remaining open outside the queue: criterion 5 stands FAIL as measured; D expansion ships post-PoC.

14. **The 2026-10-13 → 2026-10-15 wave — derivation-layer gates, the thinker X-series, and two rule gates: ALL LANDED; this handoff was behind and was refreshed 2026-10-15.** *Pre-registration discipline for this whole wave is GAP-10 (PROPOSED_THINKER Gap 10, frozen before any thinker runner): every new domain or refusal class gets its OWN pre-registration in `derivation.md`, frozen BEFORE the runner exists — sections §25–44 hold them all.* **Sentence/reasoning layer:** **P0 run 2** PASS (450/450 sentences exact, derived present 450 / stored 0, dict self-check 59/59 each seed, wrong 0; run-1 deviations disclosed in §25.4 before run-2 data); **P1** PASS (450/450 exact across the hash-decided k=1/2/3 strata, one file per piece with **0 file-touch violations**, 16 files = 2,097,152 B, latency flat in k, wrong 0); **L0** PASS (120/120 groups exact, 360/360 conclusions, vacuity 360/360 refused, erase-a-rule refused exactly its 20 dependent groups with the other 20 exact, restores bit-identical, 32 shapes/52 pairs vs the 170 flat reference); **M3** PASS (pairs = 8E+1 from `write()` calls, 0 conforming addresses, 131,072 B at every point, wrong 0); **M3R** PASS on real data (corpus 206,978 rows, **43.15% global same-synset** = the measurement that triggered T-5, wrong 0, bytes constant); **C3** context lifecycle PASS (25 trials/seed, **leak 0**, H0 digest at start and both session ends, cross-session refuse, wrong 0; session log 960 B derived vs 31,457,760 B naive tensor). **Thinker X-series (PROPOSED_THINKER §3.3's query flow, mechanism by mechanism):** **X0** PASS — one synthetic domain, compose→validate→refuse, 90/90 answerable exact, 60/60 structural refusals, wrong 0, 0 partial emissions; **X1** PASS — language + reasoning on two clays with **Gap 9's name-string handoff rule** (only a NAME crosses a clay boundary), 162/162 exact, 36/36 declared-cause refusals, vacuity 219/219, hop ≈1.2–1.7 ms (cheaper than one clay read); **X2** ❌ **FAIL AS MEASURED on mode B alone** (10/13 bars pass: 210/210 arithmetic/algebra/calculus exact against the exact kernel, three-clay 45/45 across two boundaries, bridge 10/10 + 10/10 unbridged refused at the seam with zero cues into MCLAY) — **mode B ("the clay computes") is REFUTED**: the clay holds the elementwise sum (score 1.0056 → 2.0107) but cannot read it because the sum contains its operands; **the clay orchestrates, the exact kernel computes**; **X3** PASS — depth to 64, 42/42 cells, wrong 0, **no refusal onset**, z flat with depth (depth adds reads, not load), reads governed by node count, spine recall 176→91 reads; **X4** PASS — sign-in-address closes the latent negative-literal silent wrong structurally (72/72 signed round-trips, both mutation routes refuse `missing_sign`, wrong 0); **X5** PASS — harvest and SEAL run **in the clay** for the first time (4 graduated/3 sealed/1 `battery_empty` per seed, THIN concepts graduate after 6 harvests, sealed refuse structurally, retilt erase returns the digest bit-identical); **X6** PASS — revocation decomposed into four barred claims (revokes exactly the failed concept, **0 cues** after revocation with **zero clay bytes moved**, inert queue, resolution only via the pre-registered re-calibration); **X7** PASS — depth × operator, wrong 0 across 300 verdicts, mul exact through 64 under the frozen W=64 store cap with width-wall onsets 16/32/16 exactly as the pre-runner analysis predicted, fdiv's 24/24 zero-divisor instances refused; **X8** PASS — depth beyond 64 to 256, wrong 0 across 36 cells, **no refusal onset through 256**, z exactly flat, the depth-64 cell bit-matches X3's ledger rows on all 3 seeds, recall saving limited by the pre-X4 non-negative store guard (a signed store would revisit it); **X9** PASS — harvest under the capacity wall (derivation §42, run 2026-10-15): all 8 bars on 3 seeds, **X9-5 held at the frozen 304-pair point on every seed** (THIN graduated after ≥1 harvest while its paired no-harvest control did not), harvest arm ≥ control at **all 12 (seed, load)** points (decline above 304 pairs = RECORD per 42.5), background decode exact at 304/448/600 pairs wrong 0, OK controls loop-1 through 600 pairs, 4,313 harvests, undo bit-identical at all 12 harvest-bearing points; disclosed: X9 drives **before** the erase (core installed), unlike X5's landed runner, which cues after uninstall — published for the user to scope; **X10** PASS — the signed store revisit (derivation §43, run 2026-10-15): all 8 bars, **X10-6 held on 2 of 3 seeds** (256-LEFT recall reads 602 → 315 and 700 → 358, seed 2 flat at 356), BAL Δ 0 everywhere (spine-shaped), `negative_stored` 9/10/15 with the `missing_sign` mutation probe live on every seed, empty-arm replication 6/6 with min_z +0.106 published not barred, digest bit-identical at all 18 (cell × seed) points; **X11** PASS — the math remainder (derivation §44, run 2026-10-15): all 9 bars — F1 10/10 substitution-verified per seed (30/30) with singulars 2/2 refusing `zero_divisor`; F2 12/12 sig-exact and F3 10/10 exact with 2/2 poles refusing `pole`, both truth paths mutation-flipped pre-verdict (DIFF 12/12, LIMIT 10/12); fn grammar 3/3 grounded with 4/4 unwritten refusing, 0 FA; rationals 4/4 `non_integral` with the digest bit-identical and the address probe-refusing while 24/24 integrals stored exact (6 signed); min z 18.756, wrong 0, namespace 0. **X12** PASS — the interned store (derivation §45, run 2026-10-15): all 9 bars — the claim bar held on **all 3 seeds at both frozen cells** (dag-64 INTERNED 7/5/5 reads vs CONTROL 305/349/351; HIGH scale-3 87/87/87 vs 444/448/434), end-to-end HIGH 266/268/266 vs EMPTY 654/658/644 while LOW's no-sharing battery honestly shows **NO net win** (785 vs 681), the X3-style control finds **0 hits** on both families, and the interned DAG query is **flat at 5–7 reads at every depth**. **Rule/addressing gates:** **D4-2** PASS (addressing-layer marginal cost **8.125 B/entry flat over n = 100 → 100,000**, 3 seeds, fresh-process byte-identical at all 4 points, only the vocabulary floor grows so total B/entry falls 25.82 → 22.94); **SYNONYM** (T-5) first RAN **FAIL as measured** on SYN-2's vacuity half (one K1 z-tail probe at 5.0467 — the mechanism itself held everywhere: wrong 0 over 4,341 verdicts), then **PASSED on the re-run after the pre-registered vacuity-z amendment (bar 5.0 → 6.5, above K1's documented tail 5.2149; 0 false accepts in 346 probes)** with the first run preserved as FAIL_as_pre_registered — the G-R2/G4 dual-record precedent; the amendment was **the user's per §14**, never a threshold moved after seeing data. **§6 ruling pass (user, 2026-10-14):** TRAINING §6's T-1 (set) / T-2 (detect-and-refuse) / T-4 (reconciled against D1+M1) / T-5 (synonym as a derivation rule, never a stored edge) all closed with faithfulness arguments in place; GAP-10 close-out discipline now active. **What is still open lives in `PLAN.md` §7** (revocation on a real error stream, cross-clay derivation — cross-clay at depth closed 2026-10-15 by gate X13). **X14 — the comprehension front-end (text → shapes → QA) — LANDED 2026-10-15: ✓ PASS, all nine bars, 3 seeds** (`experiments/x14_comprehension.py`, `results/x14_comprehension.json`, exit 0, 1,176.0 s; smoke 22/22 first with the gate-running mutation flipping; ledger `goal_gates.X14`) — the north-star's first named unlock, now measured (450/450 comprehensions + 1,800/1,800 QA exact, wrong 0, min z 6.696–7.036; derivation §47.8 outcome row). **The gate queue is EMPTY as of 2026-10-15 — X16, the last named gate, LANDED ✓ PASS.** **X16 — revocation on a real error stream** (`derivation.md` §49 frozen pre-runner with its own absence proof, §49.12 outcome; `experiments/x16_real_errors.py`, `results/x16_real_errors.json`, exit 0, 459.6 s; smoke 15/15, all eight bars, 3 seeds; ledger `goal_gates.X16`) closed X6's own first honesty bullet — the mechanism was proved safe and mechanical, but nothing showed a revoked concept *should* be revoked. The error is **real, not manufactured**: X6's failures came from a tamper hook and sabotage is forbidden here; the stream is **WordNet polysemy** from the source-pinned E0 registry (sha256 `b4b8fe7c…`, 26,349 polysemous lemmas, 84,098 error-candidate rows), 300 items/seed by sha256 rank. **The explicit-address control answers the other sense 300/300 on every seed**, so the knowledge is present and only the activation fails — the precondition that makes the question real. Wrong 0 in both barred arms, 0 partial emissions, error coverage 300/300 both policies; NO-ACTION's 892 wrongs published as the cost of asserting. **The headline**: REVOKE refuses **300/300** of the *correct*-sense queries, every one policy-caused, at **zero clay reads** — revocation stops the wrong answer by **destroying the concept**; SCOPE's policy-caused collateral is **0/0/2**. The frozen decision rule fires **`TIE`** on all three seeds because the axes disagree (SCOPE wins collateral 0 vs 300; REVOKE wins cost 2,424 vs 3,886) and it declares an arm right only when it wins both — **TIE is recorded as TIE, never as "revocation won"**. Every X6 safety invariant held on real errors (zero clay bytes, inert queue, 0 cues while revoked, data intact, re-calibrated concepts correct when cued), and the policy-bypass mutation flips to 298/298/296 wrongs with coverage collapsing to 2/2/4. Four runner repairs disclosed in §49.12, including one hypothesis of mine that measurement refuted. **What is left is ONE user ruling.** Every named gate has now run and landed, and the three that had been defined-with-bars but never run (**T5/T6/T7** - see the status table) have been run; the clay-side mul/div row closed by argument (**ROUTED vs DERIVED**, in PLAN section 7: addition is *routed* because `M += sum role (x) filler` literally contains the summands, while multiplication is not routed because every clay primitive is Theta(D) or Theta(D*n) and `bind` is elementwise - it computes position-wise products of *vectors*, never a product of two *values*, which would need Theta(D^2) cross terms (4.3e9 at D = 65,536) - and division needs an inverse the substrate does not have, `erase` being a write's inverse and not an accumulation's). **Cross-clay derivation is CLOSED BY CENSUS** (2026-10-15) rather than left as an open maybe. That row named its own trigger - "if the topology ever needs rules separated from their facts" - so the trigger was tested against every landed rule-writing mechanism: L0 (`l0:`), M0 (`m0-`), X1 (`x1r:`/RCLAY, which section 32.1 has holding the L0 facts *and* rules together), X2 (`mc:` and `x1r-` only, the four-clay touch being query-level), X15 (`x15-sig:`/`x15-entry:`), X5 (registry-side). **0 instances** - every rule lives in the clay that holds its facts. What exists instead is cross-clay *composition*, and it is already measured (X1's Gap-9 name handoff, X2's bridge, X13's `x13v`/`x13res` crossings). The re-open condition is written into PLAN section 7: a design needing a recipe library shared across domains whose tokens live in different clays - X15's signature recipes are the near-miss, being shared *within* one domain. **Therefore the parked benchmark phase (`specs/BENCHMARK.md`) has no open deliverable in front of it**, and un-parking is purely a **user ruling**, with harness task **BM-0.2** as the first unit of work. That ruling is the only decision left in this project. **Repair disclosed 2026-10-15 (this refresh):** `goal_gates.X5` was claimed by `clay.md` §6.6 and `derivation.md` §36 but **missing from `results/results.json`** — the X5 commit (`35a5f58`) did not include the ledger file, a landing-order violation (§5 rule 8). Fixed by copying `results/x5_harvest.json` verbatim into `goal_gates.X5` (inserted between X4 and X6 to match the run order; the insert is byte-identical to what `x5_harvest.py` lines 586–592 would have written, 527 added lines, **0 deletions**, no other key touched). sqac facts for **X7, X8, D4-2** were also absent despite their commits claiming "sqac taught" — taught 2026-10-15 with this refresh.

15. **S1 + S2 — the proposal's first two gates — LANDED 2026-10-16, both ✓ PASS, 3 seeds, wrong 0.** Pre-registered in `NL_CG_RG_PROPOSAL.md` §1/§2 with bars frozen before any runner existed. **S1** (`experiments/s1_decision.py`, `results/s1_decision.json`, exit 0, 336.7 s; smoke 24/24; ledger `goal_gates.S1`): all six bars — 3,288 answered (1,096/seed), 9 z-refusals + 36 structural refusals all declared with emitted null, per-seed exact language 150 / math 70 / facts 800 / code 76, latency **published** against X17's arms (language median 333.2 ms vs arm A 35–38.6 / arm B 72.4–85.5 — §1.4 honest-outcome: recorded as measured, never claimed), digest + cue violations 0. **S2** (`experiments/s2_think.py`, `results/s2_think.json`, exit 0, 209.8 s; smoke 28/28; ledger `goal_gates.S2`): all eight bars — **the honest-outcome chain is the headline**: run 0 recorded a PASS with six of eight bars hardcoded `True` and a 100%-refused language domain (fresh `{}` session), redone from scratch; run 1 then **FAILED S2-2/S2-3 as measured** (preserved `.artifacts/s2_run1_fail_s2_2_s2_3.json`) because session superposition decayed the thought write-verify z (~121 → <6.5) and it was wrongly folded into candidate evidence, refusing 5 code traces/seed — repaired with **bars unchanged** (problem-scoped T4 session erase + derivation-only candidate evidence, the X19/line of runner-defect repairs); run 2 passes: **wrong 0** over 213 exact / 30 declared refusals (candidate_tie 12, unbound_name 15, unwritten_concept 3), 6 backtracks dead-end-refused → T4-restored → new path exact, 222 candidate comparisons with **bit-identical** ties and selections on every seed, final z 17.24–40.71 ≥ 5.0, discovery accept exact after user validation / decline bit-identical with no emission before acceptance, 24 never-written probes refused across all four domains, session and domain clays bit-identical on every problem, 0 cue-namespace violations, 0 non-string hops. Both run-0 and run-1 evidence preserved in `.artifacts/` (dual record). Landing per §5 rule 8: ledger → no clay.md box exists for proposal gates → sqac taught → footer-free commit. **Next of §5's sequence: NL-1 (§3), then CG-2 (§4).**

| Gate | Status | Result |
|---|---|---|
| **T0 substrate** | ✅ **PASS**, 3 seeds | cosine max 0.0179 (bar 0.0195, ref 0.0169) · bind self-inverse 3/3 · vote 50/50 exact set, member 0.119 (ref 0.112), best non-member 0.013 (ref 0.013), separation 8.0–9.3× against a 4× bar · ternary zeros 11%/33%/68% (ref identical) |
| **T1 round trip** | ✅ **PASS**, 3 seeds | 131,072 bytes at load 0, 1 and 500 (ref identical) · 250 activations left the digest unchanged · reload from file matched the digest exactly |
| **T2 fresh process** | ✅ **PASS at z=5.0**, ⚠️ 98–100/100 at z=5.5, 3 seeds | 100/100 exact at the original bar; at the current bar seed 1 reads 98/100 (2 fields at min_z 5.232 refuse), seeds 2–3 stay 100/100. **0 wrong everywhere.** Separate interpreter given only the clay file · min z 5.23–6.16, mean z ~9.05 · 66–76 ms/shape |
| **T3 load curve** | ✅ **PASS** at headline z=6.5, 3 seeds **unanimous** | cap **75 shapes (600 pairs)** on all 3 seeds, confirmed full-population (75/75 each) · noise ceilings 5.072-5.127, margins **+1.37 to +1.43** · 0 wrong and 0 never-written false accepts at every load 25-1,000 · at the looser z=5.5 bar cap is 100/75/100 with margins as thin as +0.07, which is why 6.5 is the headline |
| T4 exact undo | ✅ **PASS at z 5.5** (150/150 = reference) · ❌ **FAIL at headline 6.5** (142/150) | refusals only, 0 wrong; load 100 > cap 75; repairs all landed; 3 seeds |
| T5–T7 | ✓ **ALL THREE RAN 2026-10-15, all PASS, 3 seeds** (a 2026-10-15 audit found them defined-with-full-bars in `clay.md` §5.2, never run, and **absent from every open list**; runner `experiments/gates.py`, ledger `substrate_gates.T5/T6/T7`) | **T5 forgetting**: 150 erase trials (50 × 3 seeds) — **0 fields answered after erase**, digest back to H0 every trial; **0 of 600** never-written keys accepted; the never-written noise ceiling measures **4.599/4.530/4.723** against the frozen reference 4.73 (probed with the bar dropped — at 6.5 nothing answers at all). **T6 admission**: rollback digest **bit-identical 3/3**; the **16-key sample MISSED the bad write 3/3** (`clay.md` §5.3 item 5's lesson, now a gate with a negative control) while the **full manifest caught it 3/3**; 800/800 pairs in the header budget. **T7 projection**: flat 26/27/27 instances of 23 fields vs pointer **159/165/162** of (1 pointer + 3 own) → **6.0–6.1×** against the ≥2× bar (reference 5.0×). **Worth-including verdicts: T6 carries the new information** (nothing landed covered admission-time verification or rollback-on-detected-damage); **T5 is confirmation-only** (K0's 15,000 write-and-forget cycles and T3's 200-unwritten-key probe are strictly stronger on both its claims); **T7's ratio is arithmetic-by-construction** (23 vs 4 fields ⇒ ~5.75) so the informative part is exactness at 6× the population — and all arms land at 698–760 pairs, an independent third corroboration of T3's ~800-pair cap from a different field width |
| K0 churn | ✅ **PASS**, 3 seeds | 15,000 write-and-forget cycles, **drift 0** after every forget · 10 recalls/seed → 2,250/2,250 exact, 0 refused, 0 wrong |
| **E0–E3 encoding** | ✅ **E0/E1/E2 PASS**, E3 report | WordNet 3.0 → **117,659** word IDs (N 82,115 · V 13,767 · A 18,156 incl. 10,693 satellites · R 3,621), 0 collisions / 0 non-canonical / 0 unmappable, 117,659 with ≥1 definition · fresh process: atom+row digests identical on all IDs, 0 variant IDs · routing 118,731/118,731 · E3: whole 30.84 GB vs prefix-N 21.53 GB vs hash256 max 0.147 GB |
| **G-R0 dictionary** | ✅ **PASS** | 117,659 words with ≥1 definition (bar ≥100k) · 801,193 resolved definition-token edges / 4,642,845 expanded pairs, mean 12.43 tokens · 0 duplicates, 0 unmappable, IDs byte-equal to E0's registry · cited-by-definition 66,151 (56.22%) published, not a bar · runner `experiments/gr0_dictionary.py` |
| **G-R1 codebook sizing** | ✅ **PASS** | K* = 1,024 words = 0.500 GiB (bar 4.000 GiB) · z* = 5.0 on 17,879 pooled calib probes (ceiling 4.9538) · top-1 0.977/0.976/0.970 at K*=1024, 0.998 at K=15360 · wrong = 0 only at K = 1,024 (larger K: 1–5 non-target winners) · 3 seeds × 5 K points, full population · runner `experiments/gr1_codebook.py` |
| **G-R2 depth curve** | ❌ **FAIL as measured** | 11,904 walks (3 seeds × 2 arms × 1,984 chains, K=1,024 vocab, 600-pair background) · 1 refusal of 11,904 (z 6.474 vs 6.5, margin −0.026, post-hoc diagnostic) broke 100%-exact at depth 1 · wrong **0** everywhere · capped arm refused 100% at depths 8/16 (depth_cap) · uncapped arm **100% exact through depth 16** · ms/hop ≈ 32 · runner `experiments/gr2_depth.py` |
| **G-R3 head-role** | ❌ **FAIL as measured** | 2,417 probes/arm (3 seeds × full K=1,024 eligible population, z* = 5.0) · R-DEF **97.35%** (wrong 0; byte + integer cross-check vs G-R1 OK) vs R-CTX 84.69% with **363 wrong** · pooled Δ **-12.66** pts vs the +5.0 bar (per-seed -9.49 / -6.82 / -17.87) · R-CTX dropped, negative recorded · runner `experiments/gr3_headrole.py` |
| **G-R4 composition** | ✅ **PASS** | 1,412 queries (3 seeds × every K=1,024 word with ≥1 in-vocab edge; 2,417 constituents) · main **95.75% exact, wrong 0** (60 honest refusals) · C1 shuffled-definition **0.00%** (+95.75 pts) · C2 unbound 70.61% w/ 415 control-wrongs (+25.14 pts) · bars ≥90% / wrong 0 / ≥+10 each · G-R1 probe integers matched 748/731, 572/558, 1,097/1,064 · runner `experiments/gr4_composition.py` |
| **G-R5 DCT graduation** | ✅ **PASS** | full population, K = 1,024, seeds 1-3, z* = 5.0, 180 s · **829/845 graduated = 98.1%** (per-seed 98.2 / 97.8 / 98.2% vs ≥90% bar on every seed) · 16 sealed, published separately and asserted disjoint · battery 5,620 items (2,360 REORDER / 1,595 DROP / 1,665 SYNONYM, 752 synonym skips), 567 battery_empty excluded from the denominator per the frozen table · DCT = GC = 1.0 at the median · never-re-tilt byte check passed, purge audit clean (0 of 7,032 sequences in the artifact) · population paired with G-R4 exactly (442/383/587 words, 748/572/1,097 constituents) · runner `experiments/gr5_dct.py` |
| **G-R6 regeneration and cost** | ❌ **FAIL as measured** | 45 points (3 seeds × 5 K × N ∈ {1, 8, 256}), §7-amended schedule, 427 s · flatness **15/15 FAIL**, ratios **67.1–162.8×** vs ≤ 1.5× (reconstruct ~67% of every cycle, ≈6 ms/shape uncached) · vocabulary curve N = 8: **no crossing ≤ K = 15,360 on any seed** (59.7–87.1 ms; published, never barred) · atom-call + zeros audits clean at all points · runner `experiments/gr6_latency.py` |
| **R0 depth (clay 6.1)** | ✅ **PASS**, 3 seeds | 600/600 exact at depths 1/2/4/8 (200 queried x 3 seeds) at z\* 5.0, refused 0, **wrong 0** · break-link erased one real link one level below the queried set: dependents refused 3/152/156/161 = 100%, wrong 0, non-dependents 597/448/444/439 exact · restore M byte-identical · 480/496/528/592 pairs · 24.2 ms/hop, cold 1/3/15/255 hops · z 6.5 and 4.5 diagnostics also 600/600 wrong 0 · runner `experiments/r0_depth.py` |
| **R1 recipe size (clay 6.1)** | ✅ **PASS**, 3 seeds | cap per file at z\* 5.0, wrong 0, every concept checked: **p=2 400/400/500, p=3 300/300/300**, p=4 200/200/200 (seeds 1-3) - p=3 clears the 300 bar on every seed · flat 8-field control **measured 100/100/100**, reproducing clay.md's reference 100 · caps 800-900 pairs vs the 800-pair reference · recipe caps exceed the 256 handle cap, published per derivation 8.1 · runner `experiments/r1_recipe_size.py` |
| **R2 verified derivation (clay 6.1)** | ✅ **PASS**, 3 seeds | 600/600 bad recipes refused (swap/relop/del/dup × 50 × 3), rollback digest bit-identical 600/600, good-control 600/600 kept, wrong 0 · dup binds byte-identical to source, refused only by pre-write drainability check · `results/r2_verify.json` |
| **R3 dependency-safe forgetting (clay 6.1)** | ✅ **PASS**, 3 seeds | primitive + mid-level removals on d=4: dependents 770/770 refused, wrong 0, non-dependents exact, restore byte-identical 6/6 · `results/r3_forget.json` |
| **R4 cost of depth (clay 6.1)** | ✅ **PASS**, 3 seeds | 48 cells (d1-8 × loads 200/400 × 3), wrong 0 everywhere · refusals only at load 400 (≤0.5% load wall) · median ms/query 35.6→45.3 d1→d8 (load 200), ms/hop flat ~30-35 · `results/r4_depth_cost.json` |
| **M0 toy morphology (clay 6.2)** | ✅ **PASS**, 3 seeds | **200/200 exact, refused 0, wrong 0** every seed at z\* 5.0 · splits exception 20/20 + derived 180/180 · **330 pairs = 20.625% of the 1600-pair flat** (bar 400) = 170 + 8E at E = 20 · z 6.5 / 4.5 diagnostics also 200/200 wrong 0 · 5.2-5.9 ms/word · run-1 runner bug disclosed derivation §9.8 before the fix · runner `experiments/m0_morphology.py` |
| **M1 unwritten-by-rule (clay 6.2)** | ✅ **RECORD**, 3 seeds | evoked **180/180** per seed from never-written combinations (vacuity guard held), refused 0, **wrong 0** · labels **{derived: 180, remembered: 0}** on all 3 seeds from the entry's own address flag, no shape_id (D1 as amended 2026-10-11) |
| **M2 exception drift (clay 6.2)** | ✅ **RECORD**, 3 seeds | break **E = 79 on all 3 seeds** (802 pairs, saving 1.995, rate 0.395) = the pre-registered prediction, resolved on the grid · pairs = 170 + 8E at every E, **wrong 0 across 16 E x 3 seeds** · past the break only refusals: first per seed at E = 100/100/79, E = 200 exact 62/65/69 with 131-138 refused, wrong 0 |
| **D4-0 signature registry (derivation 10.4)** | ✅ **PASS** | **117,659/117,659 unique signatures** (collision guard holds) · fresh child regenerates every address **byte-identical** (sig + atom digests) · packed artifact **2,662,959 B** (bar 2,800,000), **0 stored address strings**, 8,749,677 B under today's 11,412,636 · canonical payload = the pointer `pos:offset` (a lemma-only payload collides: 105,738 distinct for 117,659) · runner `experiments/d4_registry.py` |
| **D4-1 sig-erase (derivation 10.4)** | ✅ **PASS** | erase-from-decoded restores baseline digest **150/150** (50 x 3 seeds) at z 6.5, cap 75 · **wrong 0**, recall **225/225 exact** at cap · duplicate-sig refused **225/225** (full manifest, clay intact) · collision guard refused + intact, all 3 seeds · mutation check CAUGHT (wrong-field erase moves digest) · runner `experiments/d4_erase.py` |
| **C0-C2 context matching (derivation 11)** | ✅ **PASS** | C0 related 0.4999 vs unrelated -0.0002, far above 5x, z 148, curve linear in k/8 · C1 top-1 1.000 at 10/20/30%, 0 false accepts / 600 nulls, margin 0.600 · 0.30 · 0.018, 1.27 ms/query · C2 exact 460/500, refused 40, wrong 0 (edit alphabet = vocabulary's 69-char inventory) · runner `experiments/context_gates.py` |
| **S0 sharded dictionary (clay 6.4)** | ✓ **PASS at 16 shards** (revised per user; 8-shard FAIL preserved, derivation 12 → 14) | exact **800/800 per seed (2,400/2,400)** @ z 6.5, refused 0, **wrong 0** · one file touched per recall 2,400/2,400 · bytes **16 × 131,072 = 2,097,152/seed**, loads 38–63 under the cap · revision `results/s0_shard_r16.json`; original 8-shard FAIL `results/s0_shard.json` |
| **B0 block-code sparsity (clay 6.4)** | ❌ **FAIL as measured, scheme dropped**, 3 seeds | cap dense **75** → block **50** every seed (ratio 0.667 vs the 1.3× bar) · **wrong 0** at all 54 grid points · dense arm reproduces T3's cap 75 (cross-check) · `results/b0_blockcode.json` |
| **D0 scale with D (clay 6.4)** | ❌ **FAIL as measured** (seed 2, one field), 3 seeds | caps 131k **150/125/150** (bar 128) · 262k **300/325/275** (bar 255) · **wrong 0** at all 39 points · 262k mean = linear 300 exactly, 131k mean 94.5% of linear · decode 17–18 / 29–34 ms/shape · `results/d0_scale.json` |
| **K1 margin (clay 6.4)** | ♿ **PASS on the documented-trade-off clause** (strict same-cap FAIL 5/8 seeds), 8 seeds | offline T3 cache re-eval · caps@5.0 100–125 vs @5.5 75–100 (≤25 cost) · FA/wrong: 5.0 = 41/1, 5.5 = 1/0, 6.5 = 0/0 at cap 75 · noise ceiling **6.0453** (24-seed: 6.402) · `results/k1_margin.json` |
| **K2 ternary readout (clay 6.4)** | ✓ **PASS**, 3 seeds | calibrated z **4.5** (G-R1/G-R8 rule) · 75/75 exact at load 75 every seed (seed 3: 100/100 at 100) · **wrong 0** at all 36 points · FA ≤ 0.5625% · at headline 6.5 ternary would refuse 10–12 of 75 — own z required · `results/k2_ternary.json` |
| **W0 end-to-end dictionary (clay 6.5)** | ✓ **PASS**, 3 seeds (final gate) | exact **800/800 every seed (2,400/2,400)**, refused 0, **wrong 0** · 16 files = 2,097,152 B/seed, one file per recall · median 42–43 ms/entry · clay vs TSV 2,097,152 : 38,496 (\~54× bigger — published per the box) · `results/w0_dictionary.json` |
| **G5 selective forgetting (goal 7)** | ✅ **CLOSED 2026-10-13 on §7's alternative clause** (user-delegated; dual record; derivation.md §22), 3 seeds × 50 trials | retained **1.000**, B refused **150/150**, digest bit-identical **150/150**, wrong 0 · ratio sub-bar stays FAIL 0.307–0.309 vs ≤ 0.10 (argmax-noise floor ~0.29 above the bar; `ratio_bar_pass: false` preserved) · separation z_after ≤ 4.808 vs FP bar 6.5, retained z ≥ 9.732 · `results/g5_forget.json` |
| **G6 storage accounting (goal 11)** | ✓ **PASS**, explicit accounting | set A 800 words: 2,107,394 B vs 104,857,600 B = **49.8×** · set B 117,659: 2,794,031 B vs 15,421,800,448 B = **5,519.6×** · all components incl. zeros published, §0.2 caveat stated · `results/g6_accounting.json` |
| **G7 latency vs knowledge (goal 12)** | ✓ **PASS** | arm A activated shapes 1→75: per-shape 38.6→11.4 ms, ratio **0.295×3 seeds** (bar ≤ 1.5) · arm B total knowledge 800/1,600/3,200 entries: p50 **36–46 ms** ≤ 100 ms budget, flatness **1.05–1.27×** (bar ≤ 1.5×) · exact 3,600/3,600, wrong 0, one file per query · budget break not reached in tested range; warm path only (G-R6 cold FAIL stands) · `results/g7_latency.json` |
| **G8 KB scaling to 10^6 (goal 10)** | ✓ **PASS** | ladder 10² → 10⁶, 3 seeds × 200 queries/point: p50 **55.5–57.4 ms** ≤ 100 ms at every scale, flatness **1.02–1.03×** (bar ≤ 1.5×) · wrong 0, exact 3,000/3,000, erase restores digest every point · substrate **131,072 B identical at every K** · superposition@10⁶ ~16 h/query (design-rejected, arithmetic only) · `results/g8_kb_scale.json` |
| **P0 sentences (clay 6.1, run 2)** | ✅ **PASS**, 3 seeds | 450/450 sentences exact (150×3), derived present **450** / derived stored **0**, direct cue refused 450/450, dict self-check 59/59 each seed, **wrong 0**, median ~42 ms · run-1 deviations disclosed in `derivation.md` §25.4 before run-2 data · `results/p0_sentence.json` |
| **P1 cross-shard (clay 6.1)** | ✅ **PASS**, 3 seeds | 450/450 exact **per k stratum** (k decided by the hash), one file per piece **0 violations**, 16 files = 2,097,152 B/seed, latency flat in k (26.6 → 27.6 ms medians), **wrong 0** · `results/p1_crossshard.json` |
| **L0 reasoning rules (clay 6.1)** | ✅ **PASS**, 3 seeds | 120/120 groups exact, 360/360 conclusions, vacuity **360/360 refused**, erase-a-rule refused its 20 dependents with the other 20 exact, restore bit-identical, **wrong 0**, 32 shapes/52 pairs vs 170 flat · `results/l0_reasoning.json` |
| **M3 shape-replaces-bytes (derivation 28)** | ✅ **PASS**, 3 seeds | pairs = **8E+1** from `write()` calls, 0 conforming addresses, **131,072 B at every (arm, seed, E)**, arm-B wrong 0, saving break matches the frozen prediction · `results/m3_shape_bytes.json` |
| **M3R on real data (derivation 29)** | ✅ **PASS**, 3 seeds | corpus 206,978 rows, **43.15% global same-synset** (the T-5 trigger), derived exact in-window, pairs = 8E+1, bytes constant, **wrong 0** · `results/m3r_wordnet.json` |
| **C3 context lifecycle (derivation 30)** | ✅ **PASS**, 3 seeds | 25 trials/seed, **leak 0** (0 session addresses accepted after session end), H0 digest at start and both ends, cross-session refuse, **wrong 0**, log 960 B vs 31,457,760 B naive · `results/c3_context.json` |
| **X0 thinker driver (derivation 31)** | ✅ **PASS**, 3 seeds | **90/90 answerable exact**, **60/60 refused** (unknown/sealed declared causes), **wrong 0**, 0 partial emissions, sub-query count == node count 150/150, 0 cue violations · `results/x0_thinker.json` |
| **X1 domains 2+3 + Gap 9 handoff (derivation 32)** | ✅ **PASS**, 3 seeds | **162/162 answerable exact**, **36/36 declared-cause refusals**, vacuity **219/219**, 0 non-string hops of 60/seed, **wrong 0**; hop ≈ **1.2–1.7 ms** (cheaper than a clay read) · `results/x1_thinker.json` |
| **X2 third clay + CACE (derivation 33)** | ❌ **FAIL AS MEASURED on mode B alone**, 3 seeds | 10/13 bars pass: A0–A3 **210/210 exact**, three-clay **45/45** across two boundaries, bridge 10/10 + unbridged 10/10 refused **at the seam, zero MCLay cues**, vacuity clean; **mode B REFUTED** — the sum is held (1.0056 → 2.0107) but unreadable because it contains its operands (15/20 controls); **the clay orchestrates, the kernel computes** · `results/x2_math.json` |
| **X3 depth (derivation 34)** | ✅ **PASS**, 3 seeds | 42/42 cells exact through depth 64, **wrong 0**, refusal onset **NONE**; z flat (21.775 → 20.741); reads = node count, not chain length; spine recall **176 → 91 reads** · `results/x3_depth.json` |
| **X4 sign representation (derivation 35)** | ✅ **PASS**, 3 seeds | 72/72 signed literals round-trip; erase-sign-pair → **21/21 `missing_sign`**; bare-digit write → **21/21 refused**; negative prior results now store/recall; erase restores digest bit-identical; **wrong 0** · `results/x4_signed.json` |
| **X5 harvest + SEAL in the clay (derivation 36)** | ✅ **PASS**, 3 seeds | 4 graduated / 3 sealed / 1 `battery_empty` per seed (disjoint partition); 147–152 harvests over 49–50 events; **THIN concepts graduate after 6 harvests** (loops 4, 7); sealed refuse with **0 emissions**; retilt erase returns the digest **bit-identical**; emission **wrong 0** · `results/x5_harvest.json` · *ledger entry repaired 2026-10-15, see §3 item 14* |
| **X6 revocation path (derivation 37)** | ✅ **PASS**, 3 seeds | C1 exactly-the-failed-concept, C2 **0 cues** + 0 partial emissions + zero clay reads, C3 queue inert, C4 drained only by the pre-registered pass; **revocation moves ZERO clay bytes** and the clay data stays **INTACT** (registry's doing, not breakage); emission wrong 0 · `results/x6_revoke.json` |
| **X7 depth × operator (derivation 40)** | ✅ **PASS**, 3 seeds | **300 verdicts, wrong 0**: mul exact through depth 64 under the frozen W = 64 store cap (widths ≤ 49), width-wall onsets **16/32/16 = the analytic prediction** (14 skips = analytic 14), fdiv exact at depth with **24/24 zero-divisor instances refused**; sign rule transplanted to `m_res` · `results/x7_opdepth.json` |
| **X8 depth beyond 64 (derivation 41)** | ✅ **PASS**, 3 seeds | 36 cells (64/128/256 × LEFT/BAL × 2 arms × 3 seeds), **wrong 0**, refusal onset **NONE through 256**, z exactly flat, depth-64 cells **bit-match X3's ledger rows**; recall saving limited by the pre-X4 non-negative guard (seed 2: 704 → 356 reads) · `results/x8_beyond64.json` |
| **X9 harvest under the capacity wall (derivation 42)** | ✅ **PASS**, 3 seeds | all 8 bars · emission wrong **0**, 0 partial across 2 arms × 4 loads · background full-manifest decode **304/448/600 exact, refused 0, wrong 0** at every load (T3's cap ≠ a background wall here) · **X9-5 at the frozen 304-pair point held on every seed** (THIN graduated after ≥1 harvest, paired control did not; control harvests == 0 asserted) · harvest ≥ control at **all 12 (seed, load)** points — decline above 304 pairs = RECORD per 42.5 · OK controls loop-1 through 600 pairs · 4,313 harvests · undo bit-identical at all 12 harvest points · 0 below-bar graduated reads · disclosed: drives **before** erase, unlike X5's landed runner · `results/x9_wall.json` |
| **X10 signed store (derivation 43)** | ✅ **PASS**, 3 seeds | all 8 bars, 106.4 s, smoke 17/17 · **claim held on 2/3 seeds: (256, LEFT) 602 → 315 (s1) and 700 → 358 (s3), s2 flat at 356** (its X8 saving was already guard-free) · LEFT Δ at 64/128/256 = 56/133/287 (s1), 79/167/342 (s3); **BAL Δ 0 everywhere** — spine-shaped saving, §34's account · `negative_stored` 9/10/15 now STORED (X8 skipped them); `missing_sign` probe refused then restored exact every seed · empty arm replicates X8 **6/6 per seed**, min_z **+0.106** (codebook +1 row, not barred) · wrong 0, all skip causes 0, min z 17.8+, digest bit-identical all 18 points · `results/x10_signed_store.json` |
| **X11 math remainder (derivation 44)** | ✅ **PASS**, 3 seeds | all 9 bars, 59.4 s, smoke 18/18 first (DIFF mutation 12/12, LIMIT 10/12 — poles correctly unaffected) · **wrong 0, no partial emissions** — only declared causes (`zero_divisor` 2/2, `pole` 2/2 per seed) · F1 **10/10 exact + substitution 30/30**, ≥1 store-served hit per seed · F2 **12/12 sig-exact**, F3 **10/10 exact** · fn rows **3/3 grounded** (z 23.8+), unwritten **4/4 refused, 0 FA** (probe z 2.09–3.13) · rationals **4/4 `non_integral`, digest bit-identical, probe refused**; integrals **24/24 exact (6 signed)** · min z 18.756, namespace 0, diagnostics z 6.5/4.5 wrong 0 · `results/x11_math_remainder.json` |
| **X12 interned store (derivation 45)** | ✅ **PASS**, 3 seeds | all 9 bars, 229.5 s, smoke 19/19 (gate-running mutation flips) · **claim bar held on all 3 seeds at both frozen cells: dag-64 INTERNED 7/5/5 reads vs CONTROL 305/349/351; HIGH scale-3 87/87/87 vs 444/448/434** · **sharing dependence, end-to-end: HIGH 266/268/266 vs EMPTY 654/658/644 (populate amortizes); LOW 785 vs 681 (no win, published)** · X3-style control **0 hits** everywhere (§34's BAL account, structural) · interned DAG query **flat 5–7 reads at every depth** · negatives signed-stored, 0 skips, digests bit-identical · vacuity 24/24 0 FA, wrong 0, min z 13.6+ · `results/x12_interned_recall.json` |
| **X13 cross-clay at depth (derivation 46)** | ✅ **PASS**, 3 seeds | all 9 bars, 135.0 s, smoke 25/25 (crossing-bypass mutation flips) · **claim bar at (64, LEFT) held on 2/3 seeds: CROSSED-RECALL 642.3 vs DIRECT 687.3 ms (reads 156 → 139) and 353.3 vs 654.6 (176 → 92); seed 3 loss published (706.7 vs 705.5, reads 178 → 173) — the hop cost eats a thin store** · **anchor: DIRECT and LOCAL-RECALL bit-match X3's ledger rows on status/cause/reads/recalls/min_z at all 6 cells × 3 seeds** · both crossings as families: F1 leaf values R→M via `x13v:` + `handoff`, F2 store hits via `x13res:` · seams refuse-and-restore both directions, digests bit-identical (F1 instances 22/16/16) · hops == leaf count, hop tuples all strings, vacuity 6/6 + 6/6 0 FA, wrong 0, min z 19.29+ · store = X3's populate verbatim, negatives skipped 3/9/9 published · attempt-1 FAIL (3 runner defects) preserved and disclosed §46.7 · `results/x13_crossclay_depth.json` |
| **X14 comprehension front-end (derivation 47)** | ✅ **PASS**, 3 seeds | all 9 bars, 1,176.0 s, smoke 22/22 (gate-running tamper mutation flips) · **450/450 comprehensions exact, 1,800/1,800 QA answers exact, wrong 0 across every class and arm** · min z 6.696/6.944/7.036 vs the 5.0 bar · refusal battery **20/20** (0 false accepts, sealed names refused at dispatch with 0 cues) · seam: erase one frozen dictionary entry refuses exactly its dependent sentences, restore digest bit-identical · cue-namespace violations 0 (only `p0-entry:` on MAIN, `x14-sent:` on SESSION cued), reads > 0 everywhere · vacuity 0 false accepts · provenance strings on every answer, string-only control arm published per class · inverse of P0/P1 (PRODUCTION 450/450 → COMPREHENSION) with P0/M0/X0/C3 machinery imported verbatim + 3 declared additions (frozen tokenizer, inverse composition path, control arm) · disclosed §47.8: 3 pre-verdict runner repairs (leftover conditional, seam restore at my own address prefix instead of P0's `p0-entry:`, Tokenizer parameter swap) — no bar text changed · `results/x14_comprehension.json` |
| **D4-2 byte-growth rule (derivation 38)** | ✅ **PASS**, 3 seeds | addressing-layer marginal cost **8.125 B/entry flat** over n = 100…100,000, fresh-process byte-identical at all 4 points, collision guard fires, total B/entry **25.82 → 22.94** as only the vocabulary grows · `results/d4_growth.json` |
| **SYNONYM derivation rule (T-5, derivation 39)** | ✅ **PASS on the re-run** (amended per §14; first run FAIL_as_pre_registered preserved) | **wrong 0 across 4,341 verdicts**, positives **426/426** derive exact, negatives **3,915/3,915** refuse (near-miss 89/89), rule pairs flat at 1, min z 10.98–11.58; vacuity fixed by the pre-registered bar amendment 5.0 → 6.5 (K1 tail 5.2149; 0 FA in 346 probes) · `results/synonym_rule.json` |
| Layer 2 D-series (derivation §3–§4) | **Track A (D0–D3): RAN, all PASS** · **Track B (D4–D6): deferred, never run** | Track A's gates ran under their clay.md §6.1 runner names — **R0 subsumes D0** (derivation §8.2: same mechanism, one runner, 600/600 exact + break-link refused), **R1 + M0 carry D1's capacity claim** (R1 caps 400/400/500 at p=2, 300/300/300 at p=3 ≥ the 300 bar; M0 measured **330 pairs = 20.625% of the 1600-pair flat** ≈ 4.85× against D1's 3× bar; clay.md's legacy G5 box stays unticked pending PLAN §7's docs-only reconciliation — never retouched here), **R4 = D2** (48 cells, wrong 0, ms/hop flat ~30–35), **R3 = D3** (dependents 770/770 refused, restore bit-identical). Track B's D4–D6 (leak-free cue reshape / separability / guard) **never ran — deferred by decision** (PLAN §7; reasons derivation §5, the SR-5 leak dichotomy); the redesign sketch in derivation.md §4 is the standing note. The clay.md §6.4 `D0 scale with D` row is a different D0 (substrate namespace) and stays FAIL as measured. |
| Training regime (G-R0…G-R8) | **G-R0 ✅, G-R1 ✅, G-R2 ❌ FAIL as measured** | **G-R2 record: wrong = 0 over 11,904 walks; uncapped 100% exact through depth 16; the FAIL is one z-margin refusal (−0.026) at depth 1** — bars frozen, no move after data. **Decision 2026-10-08: FAIL kept, no bar change; MAX_DEPTH stays 4; recalibration only via a future pre-registration (§5 vehicle).** **G-R4 ✅ PASS 2026-10-08** (95.75% exact, wrong 0, both controls cleared); **G-R3 ❌ FAIL 2026-10-08** (R-CTX dropped: Δ -12.66 vs +5.0, wrong 363); **G-R5 ✅ PASS 2026-10-08** (829/845 = 98.1% graduated, 16 sealed, purge clean); **G-R6 ❌ FAIL 2026-10-08** (flatness 15/15, ratios 67–163×; vocab curve no crossing ≤ K = 15,360); **G-R7 ✅ PASS 2026-10-08** (warm flat 15/15 at 0.89–1.23×, workspace 133,120 B ≤ 1 MiB); **G-R8 ✅ PASS 2026-10-08** (z\* = 4.50 by the frozen rule — FA bar binds at 0.73%; all three G-R2 bars hold at z\*; z = 6.5 rerun matches G-R2 10/10); T-3 answered (K = 1,024) |

**T0, T1, T2 and T3 are recorded in `specs/clay.md` §5.2.** Every gate in
`clay.md` §7 and §6.1 has now run (see §3 item 13) — **the gate queue is
empty**; what is open is `PLAN.md` §7's post-queue list (revocation on a
real error stream, cross-clay derivation —
cross-clay at depth, harvest-under-wall, the signed-store revisit,
2×2/limits/rational priors and the docs-only reconciliation all closed
2026-10-15; the consolidated tracker is `specs/CHECKLIST.md`). This table
covers gates through X13 (2026-10-15).

Timing note: 66–76 ms/shape against clay.md's 37 ms reference, on CPU with no
GPU. The gap is the codebook matmul; see law 8 below before chasing it.

**Threshold history — do not compare runs across these without checking.**
z = 5.0 (original) → 5.5 (after the 3-seed T3 run) → **6.5 (headline)**. Pure
noise over 1,600 draws peaks at z = 4.78. The 3-seed sweep read the noise ceiling
as ~5.3; the 24-seed sweep measured **6.402**, so 5.5 leaks (4 false accepts
across 120 full checks) and 6.5 does not.

| bar | cap | false accepts | worst margin | stable? |
|---|---|---|---|---|
| 5.0 | 0–125 | 65 | −1.40 | no — 3 seeds at 0 |
| 5.5 | 75–100 | 4 | −0.90 | no — 100/75/100 |
| **6.5** | **75, unanimous** | **0** | **+1.37** | **yes** |

| **S1 calibrated fast decisions (proposal §1)** | ✅ **PASS**, 3 seeds | wrong 0 · 3,288 answered (1,096/seed) + 9 z-refusals + 36 structural, all declared, emitted null · latency published: language 333.2 / math 59.6 / facts 42.3 / code 50.8 ms median vs X17 arm A 35–38.6 / arm B 72.4–85.5 (recorded, never claimed) · digest + cue violations 0 · `results/s1_decision.json` |
| **S2 deliberate multi-step reasoning (proposal §2)** | ✅ **PASS on run 2**, 3 seeds (run 0 redone — six of eight bars hardcoded; run 1 FAIL S2-2/S2-3 preserved) | wrong 0 over 213 exact / 30 declared refusals · 6 T4 backtracks restored bit-identical, new path exact · 222 candidate comparisons, ties bit-identical · discovery accept exact / decline bit-identical · 24 never-written probes refused · session + domain clays bit-identical per problem · `results/s2_think.json` |

Every gate result records its own bar in `results.json`.

**Two namespaces in the ledger, deliberately separate.**
`substrate_gates` (T-series) = *is the box sound*. `goal_gates` (G-series) =
*is the goal met*. The T-series would all pass on a design that stores
everything flat and never reshapes anything, so **passing them is not evidence
for goal.md's thesis** — they are preconditions, not results.

**T3 performance note.** The gate collects each (seed, load) once and caches raw
z values to `.artifacts/t3_stats_s{seed}.json`, then evaluates any threshold
offline. Decoding does not depend on the bar — only the accept/refuse decision
does. Collection is 78 s per seed; a new bar costs ~14 s. The earlier version
re-decoded everything per bar and took ~2 hours. Do not add a threshold to a
gate that decodes inside its loop.

---

## 4. Environment

```
.venv\Scripts\python.exe       Python 3.11.9
numpy 2.4.6
torch 2.14.1+cu130             CUDA available (RTX 3050 Ti Laptop GPU, 4,294,443,008 B VRAM);
                               the old '+cpu / no CUDA' line was stale, corrected 2026-10-08
torch-hd 5.8.4
```

**GPU present (corrected 2026-10-08):** RTX 3050 Ti, torch 2.14.1+cu130,
`CUBLAS_WORKSPACE_CONFIG=:4096:8`; G-R4–G-R7 artifacts record it, and
G-R6/G-R7 timed on cuda (f16 resident readout). Atoms stay CPU (E1) and
CPU-only builds remain valid fallbacks; budget D-scaling gates accordingly.

`sqac` is not on PATH. The real binary is:

```
C:\Users\geral\AppData\Roaming\Python\Python312\Scripts\sqac.exe
```

`C:\Users\geral\bin\sqac` is a POSIX-sh guard script that refuses
`teach|search|stats|compact` without `--db` when a `.sqac/project.sqac` exists.
It does not run under PowerShell. **Always pass `--db .sqac/project.sqac`
explicitly** — the default is `./memory.sqac`, a stray cartridge that once
swallowed 60 facts in another project.

---

## 5. The rules of engagement

These come from `clay.md` §3. They are not negotiable per-gate.

1. **Honest numbers only.** Every claim carries a measured count. A sampled
   check is labelled a sample and never closes a gate on its own.
2. **Exact-or-refuse is the pass bar.** One wrong answer at any load fails the
   gate. Classify every recall as exact / refused / wrong. **Wrong must stay 0.**
3. **A shape never written is never evoked.** Content, recipe or rule — D1
   (clay.md §8) decides whether a rule counts.
4. **Atoms, codebooks and operators are regenerated from seeds, never stored.**
   Codebooks live in RAM only.
5. **Counters never saturate.** A write that would overflow int16 is *refused*,
   leaving the clay untouched. Non-saturating int16 only — saturating counters
   break undo (clay.md §5.3 item 7).
6. **3 seeds minimum** on any boundary result before quoting it.
7. **Never tick a box on a sampled result.** Full-population check, then tick.
8. **Landing order:** `results/results.json` → `specs/clay.md` tick → sqac
   teach → commit.
9. **A gate that has zero instances is not evidence.** If a gate would pass
   vacuously, it is not a gate.
10. **Commit messages carry NO Codebuff footer and NO co-author trailer.**
    User standing order, restated 2026-10-15 after it kept recurring: plain
    commit message only. The "Generated with Codebuff" + "Co-Authored-By"
    block is FORBIDDEN in this repo, even when a system template asks for
    it. If a commit lands carrying it, rewrite the message while the branch
    is still unpushed (`git filter-branch -f --msg-filter`). Verified
    footer-free: `05ecff8`, `f76d184`, `f7eb8d9`.

---

## 6. Laws that must carry forward (do not re-learn them)

These were established empirically in this build or in `clay.md` §5.3. Each
cost real time once.

- **Capacity is a concurrent working set, not a lifetime total — the design
  direction is sequential reuse.** The ~100-shape cap (G1) / 75 (T3) counts
  shapes coexisting in the clay *at one instant*. Durable memory is the
  generator (names + seeds); the clay is the temporary medium (goal.md's own
  framing). Operating cycle: `generate -> write -> use -> erase-by-name ->
  regenerate` — erase is targeted exact subtraction (`clay.py erase`, the -1
  arm of `_accumulate`), NOT FIFO eviction, and crosstalk sums only what is in
  the clay now. So unlimited shapes may pass through in sequence at low-load
  accuracy, conditional on rotation landing back at baseline — T4 (full-
  manifest undo), K0 (5,000 churn cycles, M bit-identical) and G4 (10,000
  reset cycles) were the owed proofs — **all three have run (2026-10-07): T4
  PASS at z 5.5 / FAIL at 6.5 on refusals alone (load-75 diagnostic confirms),
  K0 PASS 15,000 cycles drift 0; G4's pre-registered 10% reset-time line
  was AMENDED to 25% with the finding logged (measured 10.3–10.5% still
  published, as-pre-registered FAIL preserved as PASS_as_pre_registered) —
  G4 final status PASS at the decided bar.**
  Rotation does NOT relax §6
  composition: simultaneous interaction still costs the concurrent N.
  Noted in goal.md §4, PLAN.md §0 item 4, and sqac (2026-10-06).
- **Decode scores are `dot(probe, codebook) / D`, never cosine.** clay.md §5.1
  specifies a dot product and "~1.0 means present" only holds for one. A write
  stores `key ⊗ role ⊗ filler`, so probing with `key ⊗ role` recovers that filler
  at unit magnitude. Cosine divides by `|probe|`, which grows like `sqrt(load)`:
  at load 100 the correct entry reads 0.035 and **τ=0.5 is unreachable** (0/800
  above τ). Measured at load 1: dot 1.0066 vs cosine 0.356. On the correct basis
  at load 100 the correct entry averages 1.0037 against 0.3591 for the best
  wrong entry — a 2.8× gap with τ=0.5 sitting inside it. `diag_t2_tau.py`.
- **Score against a contiguous `(D, n_entries)` codebook, not `cb.T`.** A
  transposed view is stride-swapped and torch cannot hand it to BLAS without
  materializing it. 8 × 1024 at D=65,536: **285.3 ms against `cb.T`, 45.6 ms
  against a contiguous copy — 6.3×.** Use `codebook(..., transposed=True)` and
  pass `transposed=True` to `decode`. This is most of the 37 ms → 62 ms gap.
- **T0 vote scoring is `cos(atom, sign(sum))`.** Theory `sqrt(2/(pi·S))` =
  0.112 at S=50. Scoring against the *raw int sum* gives `1/sqrt(50)` = 0.1414,
  inflated by self-correlation. Both were measured; the ternary reading
  reproduces the reference. `diag_t0_vote.py` holds the derivation.
- **The clay is a raw torch int16 tensor, never a MAPTensor.** MAP is float32
  and cannot hold int16 counters. torchHD supplies atoms, bind and scoring;
  counter arithmetic stays torch-native int32 with explicit overflow refusal.
- **`torchhd.bind` overrides `__eq__`.** `torch.equal(a, b)` is **False** for
  identical MAP tensors. Every digest and identity check goes through numpy
  bytes or `(a == b).all()`. This would silently break T1 and T4.
- **`torchhd.random` takes a `torch.Generator`, not `seed=`.** Name-keyed
  determinism therefore works via `manual_seed(seed_of(name))`.
- **A gate file reused across seeds holds the LAST seed's content.** Reading it
  with another seed's tag gives *inverted* scores — the correct entry scoring
  below the wrong entries — which reads like a physics failure rather than a
  tag mismatch. This is what made T2's first failure look like a decode bug.
  Give each seed its own file, or always read with the last seed's tag.
- **Ground truth is field *indices*, not vectors.** `shape_ground_truth()`
  returns indices; `fields_to_vectors(cb, fields)` indexes the codebook for a
  write. Keeping them apart is what lets ground truth be regenerated without
  the codebook in RAM.
- **Absolute thresholds fail; z-scores read from the same row adapt to load.**
  (clay.md §5.3 item 1.) This is why decode computes z, not just score ≥ τ.
- **Codebooks need ≥ 64 entries** or z has nothing to standardize against.
  Pad, never shrink below it. (clay.md §5.3 item 8.)
- **Every codebook scoring basis must be stated.** τ = 0.5 in clay.md §4 is
  calibrated against a particular normalization; a different basis makes τ
  meaningless.

---

## 7. Known traps ahead (from clay.md §5.3 and §9)

- **Capacity estimate.** Predicted D/25 ≈ 2,600 pairs; measured 800 (D/81).
  z itself fluctuates ±1, so the mean must sit near 9 for all 8 fields to pass.
- **Timing.** Time only the decode calls. Dividing by a loop count misled once.
- **Sampled write verification is unsafe** — checking 16 old keys per write let
  a degrading write through. Verify the whole manifest or nothing.
- **Resonator network on a shared clay failed** (31/40 with nothing else loaded,
  3/40 with 100 background shapes). Decode composites through roles; keep the
  resonator out of the gates.
- **Sparsity did not help.** 50%, 25%, 6% all gave the same SNR and slightly
  lower capacity. All-atoms-at-25% was clearly worse.
- **Superposing clays adds nothing.** Summing two clays is bit-identical to one
  written directly. Hash-sharding across files is lossless and is the way to go.
- **Recipes are information.** An unrelated concept cannot be shortened. Expect
  2–5× on dictionary-like data; larger gains depend on rules.

---

## 8. Open decisions still owed (clay.md §8)

- [x] **D1.** DECIDED 2026-10-09 (user): **a shape generated during training counts as written — and its `shape_id` is PRODUCED BY clay and HARVESTED when the shape forms, never stored in the clay.** Standing, user verbatim: *the clay is not storing the memory of the shapes; the clay remembers how to become the shape.* The id is the cue (resonator) that tells clay what to become: once a shape is formed during training its id is harvested into the GENERATOR-side registry, and `atom(shape_id)` later cues the clay to become that shape again. M1 labels derived results as derived from harvest provenance — the clay itself holds only bindings. Unblocks M0–M2 together with D2.
- [x] **D2.** DECIDED 2026-10-09 (user): target payload = **sentences and facts** (LLM-like), which picks the recipe format for R0/R1: the sentence framing `EN[id id ...]` (encoding.md §3) plus fact records. Declared with the decision — scope expansion: clay is to act as an **expert** as well as mold concepts: a registry of harvested shape_ids, bindable so a combination of shapes resolves into ONE concept; shape_ids are the system's *weights* (lightweight, ≤ 1 byte preferred, easily updateable) and, per D1, live only outside the clay. Speed explicitly deferred: Python proves the design, **Rust is the target runtime**. The ≤ 1-byte width vs encoding.md §11's locked 6-base-36 ids is logged in encoding.md §12; its scope was resolved the same day, user choice: two-level — global 6-char base-36 names kept, the cue clay emits is a 1-byte live handle (256 live shapes per clay/expert scope); encoding.md §11 point 4, §12 log.
- [x] **D3.** DECIDED 2026-10-09 (user): **declined — no global z lowering; exact-or-refuse stands at layer 1 (headline z = 6.5).** Evidence weighed (brief of the same day): the whole ladder buys only 75 → 200 concurrent shapes — 6.5: 75 exact, 0 wrong / 0 false accepts, +1.37 margin, stable across 24 seeds; 5.5: 100 with 4 false accepts per 120 checks and an unstable cap; 5.0: 65 false accepts + 1 confident wrong; 4.5: 200 at 96.95% retrieval / 0.36% FP = goal.md's loose bar only. Meanwhile the live set is already capped at 256 by the 1-byte handle decision (encoding.md §11 point 4), lifetime knowledge is registry-side and z-independent (goal §10's 10⁶ untouched by z), and speed is measured independent of both K (G-R6: flat ≤ 15,360) and live N (G-R7: 0.89–1.23× over N = 1→256). Capacity therefore comes from sequential reuse plus per-representation recalibration (established: 5.0 ternary, 4.5 hops, 4.5 layer-2 with published wrongs); wrong stays 0 at layer 1 — rule 2: a wrong is worse than a refusal. No wrong=0 bar changes anywhere.

---

## 9. Definition of done for Phase 1

Rebuild T0–T7 matching clay.md's reference results within a few counts, then
tick the boxes in `clay.md` §5.2 one gate at a time. Order per §7:

1. Phase 1 T0 → T7. *(T0–T3 done; T4 next — see the prioritized list in §3.)*
2. R0 and R1. If recipes cannot reach 300 concepts per file, the derivation
   hypothesis is weaker than hoped and the rest changes.
3. M0–M2. Where the large gain could appear.
4. C0–C2, once derivation works.
5. S0, B0, D0, K0–K2 as supporting work.
6. W0 last.

**The one sentence:** *fixed size, exact undo, exact-or-refuse — and never claim
a number without its artifact.*