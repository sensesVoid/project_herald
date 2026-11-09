# Shared agent context
/mo
This file is auto-read by every coding agent that opens this project
(opencode, cline, freebuff, antigravity, kilo). It is the single shared entrypoint
for the project - treat it as the always-on context.

It is **generated and maintained by `~/.agents/tools/context-janitor.ps1`** -
do not hand-edit the "Memory snapshot" section; edit files under
`.agent_context/memory/` instead, then rerun the janitor to publish changes.

## Project layout

- .agent_context/memory/ — durable facts, decisions, gotchas (one file per topic)
- .agent_context/docs/ — kanban, rules, PRD, histlog (agent instructions)
- .agent_context/research/ — research docs and implementation plans
- (project-specific dirs below)

## Project rules

- Stay inside this project. Do not modify anything outside the working
  directory without asking.
- Durable knowledge lives in `.agent_context/memory/` - read it, and append new
  facts there as `.agent_context/memory/<topic>.md` instead of trusting your own
  session cache.
- Never edit `.agent_context/memory/` files destructively; append. The janitor
  rebuilds `AGENTS.md` from them.

## Memory snapshot
<!-- JANITOR-BEGIN memory -->
## obsidian-vault

# Obsidian vault access

## Facts
- The Obsidian MCP server is `obsidian-mcp@2` (global install at
  `C:/Users/geral/AppData/Roaming/npm/node_modules/obsidian-mcp`).
  It is wired into every CLI config: `~/.agents/mcp.json` (source of truth),
  `~/.config/opencode/opencode.json`, `~/.config/kilo/kilo.jsonc`,
  `~/.cline/data/settings/cline_mcp_settings.json`,
  `~/.gemini/config/mcp_config.json`, and the antigravity mcp_config.
- Two vault ids are configured: `personal` (= `C:/Users/geral/myvault/vault`)
  and `herald` (= `C:/Users/geral/Project_Herald`, this repo).
  The repo doubles as an Obsidian vault so its markdown is agent-readable.
- The server is launched by absolute node path, not `npx`:
  `C:/Users/geral/Node/node.exe` + `dist/main.js serve --vault id=path ...`.
  `npx` fails on Windows here with a spawn EINVAL.
- Tool names are prefixed: `obsidian_list_vaults`, `obsidian_read_note`,
  `obsidian_search_vault`, `obsidian_create_note`, `obsidian_edit_note`,
  `obsidian_move_note`, `obsidian_delete_note`, plus tag/batch helpers.
- Every path argument is relative to the named vault, never absolute.
  `obsidian_search_vault` takes a `vault` id and a `query`.

## Decisions
- Use `obsidian-mcp@2` rather than the older `mcp-obsidian` package.
  Reason: `mcp-obsidian` v1.0.0 required the vault as a positional CLI
  argument and ignored the `OBSIDIAN_VAULT_PATH` env var that was set in
  every config, so it exited with "Usage: mcp-obsidian <vault-directory>"
  and never served a single request. v2 also adds write support, etag-based
  revision checks, and transactions.
- Configure two vaults instead of one. Reason: a junction from the personal
  vault into this repo is rejected with SYMLINK_NOT_ALLOWED, so a single
  root cannot cover both trees. Separate `--vault` ids sidestep that.
- Launch via absolute node path rather than `npx`/`npx.cmd`. Reason: on this
  machine spawning `npx.cmd` from Node fails with EINVAL, and a bare `npx`
  in a config is resolved through a shell. The global install makes the
  direct node entry point both faster and deterministic.

## Gotchas
- The repo needs an `.obsidian/` directory to qualify as a vault. It is
  gitignored, so a fresh clone fails with VAULT_NOT_INITIALIZED until
  Obsidian opens the folder once.
- Symlinks and junctions are refused inside tool paths
  (SYMLINK_NOT_ALLOWED). Never suggest linking the two vaults together.
- Dot-directories are skipped when walking for notes, so `.venv/` and other
  dot-dirs are invisible to search. `.obsidian-mcp/` holds the transaction
  and recovery journal and is reserved from tool access.
- The server writes structured logs to stderr; stdout is MCP-only. Clients
  that merge the streams will see JSON noise.
- Legacy clients negotiate the 2025-era protocol and print a
  LEGACY_MCP_PROTOCOL warning. Harmless for now; add
  `--legacy reject` only after the clients upgrade to 2026-07-28.
- `obsidian_read_note` returns an `etag`. Pass it as `if_match` when
  editing so concurrent edits surface as REVISION_CONFLICT instead of
  silently overwriting.
## context-janitor

## Facts
- The janitor script is LOST: `~/.agents/tools/context-janitor.ps1` was
  erased before 2026-10-23 (only its docs survive; the scheduled task is
  disabled). Owner ruling 2026-10-23: do NOT recreate it; AGENTS.md
  regeneration is manual until replaced (edit inside these JANITOR markers
  only, mirroring `.agent_context/memory/` files).

## Decisions
- Commits are FOOTER-FREE (no Codebuff footer, no co-author trailer) -
  owner standing rule 2026-10-23, every future session.
- `.agent_context/memory/*.md` stay untracked; this snapshot is the
  committed view. Keep snapshots concise and mirroring the memory files.

## lifecycle-recommendations (G6 landed 2026-10-24)

## Facts
- Phases: Development (G1-G8 gates) -> Build (finalize pipeline, promote the
  SR metric, freeze the Python reference) -> Registration ("training" feeds
  diversified concept corpora at 0 bytes; 3-source corroboration) ->
  Ladderization (same fixed substrate, capability bars pass at each SR
  floor) -> Rust 1.0 (shadow in late Beta).
- SR = Shapes Registered = concepts in the fixed workspace, NOT parameters.
  Ladder floors: HERALD-0 >= 10K (WordNet+ConceptNet+Wikidata) -> Alpha
  >= 25K -> Beta >= 50K -> 1.0 Rust >= 50K hierarchical.
- Rust pull-forward only if G8 shows Python can't hit latency at 10K+.
- Priority lanes landed 2026-10-24: MATH-1, OWG-1, COT-1, F2G-1, E4G-1,
  CODE-1, F1b, F3G-F6G, S1G-S5G (simulated research-grade); G8 benchmark
  demo (ARC-AGI + HLE) remains, real data only.

## Gotchas
- 10K accumulation is 5x the tested 1,920 (FIXED-SIZE) - the rec's own
  flagged verification gap; SR1 (AGI_DERIVATION section 107) is that gate.

## build-entry (2026-10-24)

## Decisions
- SR1 LANDED 2026-10-24 PASS AS MEASURED: SR = 10,000 (3 seeds, 18/18
  bars, 9/9 mutations, predictions 14/15 with P1 non-binding miss on
  seed 3). Ledger goal_gates.SR1; artifact results/sr1_verify.json;
  outcome AGI_DERIVATION 107.9. NEXT Build: B2 cleanup + sweep ->
  B3 freeze (experiments/pyref_freeze.py).
- Owner delegated the phase call ("Your call... Make the best choice"):
  Development PAUSED with G8 open; Build entered; SR1 is Build's first
  gate. G8 stays FROZEN pending owner inputs (ARC-AGI subset, HLE token +
  license acceptance). No simulated G8, ever.
- SR1 design: 10,000 WordNet-registry concepts, 256 name-hash shards, z 6.5
  both sides, sandbox budget 33,554,432 B (256 x CLAY_BYTES). Population
  pin: .artifacts/e0_registry.json sha256 b4b8fe7c...d133d23a3
  (117,659 ids; FULL sha in 107.3 - a 62/64 transcription defect was
  caught by the runner's pin check pre-run, disclosed in 107.8, commit
  1869462).
  SR1 measures SUBSTRATE REGISTRATION CAPACITY (planted-truth fields), not
  semantic knowledge.
- B1 rulings (owner, 2026-10-24; all three adopted as recommended):
  (1) FREEZE-IN-PLACE reference (NO src/ promotion): src/{clay,paths,
  recall_fresh}.py + experiments/{m3_shape_bytes,c3_context,x28_wirule,
  decide_stage}.py = 7 files pinned by content sha256. WiRULE rules
  state is module-level, so dual module identity is a real hazard,
  not cosmetics; the manifest's content-sha is all the Rust port needs.
  (2) Pipeline finalized-by-measurement: sr1_verify.py IS the pipeline
  (arrive->corroborate->dedup/merge->register-at-0-bytes->byte-neutral->
  refusal ladder); no src/registration.py duplicate; true 3-source
  corroboration is a Registration-phase gate extending it.
  (3) Freeze artifact results/python_reference_freeze.json (sha256/
  bytes/lines per file + exclusions); ledger
  build_phase.python_reference_freeze; board card; sqac teach
  pyref-freeze; git tag python-ref-freeze-<date>. REPAIR LAW: any
  post-freeze edit of a frozen file = new disclosed Build landing +
  sweep re-run; never silent, never a regrade. B2 sweep =
  ledger-enumerated --smoke re-run published as
  results/build_sweep.json (cleanup must not drop bars).

## Gotchas
- Archive "1M concepts @ 131 KB" (g8_kb_scale.py) is an OPERATING-CYCLE
  result (resident 50 shapes); never cite it as a simultaneous-residency
  capacity proof.
- PowerShell ConvertFrom-Json dies on e0_registry.json (case-colliding
  keys); parse with Python json.
## architecture-canon

## Facts
- Herald is an AI model and AGI aspirant (Goal: AGI; Aspiration:
  Super-intelligence, `specs/AGI_PROPOSAL.md` header) — NEVER a
  "decision engine"; decision-making is one capability of many.
- Neuro-symbolic model: WNN learning core **WiRULE** (weightless neural
  network, fixed 132 B counter state, regenerated-rule readout; X28/X31)
  + HDC/VSA Clay (65,536 ternary coordinates, checkpoint 131,072 B,
  shapes regenerate from compact generators). WiRULE IDENTIFIES the
  shape; the Clay BECOMES it — neither part grows; zero appended bytes.
- Dual-system on one substrate: S1 fast typed calibrated decisions (G7:
  typed API 100%, ECE 0.0, order stability 0%); S2 deliberate reasoning
  (composed goals 9/9). Loop end to end: think → decide → act →
  debug/solve → repeat → complete; the unit of progress is a validated
  decision, never an emitted token (owner 2026-10-19).
- WNN = WEIGHTLESS neural network, never wavelet. Live authority = the
  `specs/AGI_*.md` set; `specs/archive/*` is superseded (history only).

## Decisions
- Anything framing Herald narrower (decision engine, HDC-only) gets
  rewritten before landing (2026-10-25 owner audit; HERALD-P/R spec
  rev 2 is the reference tone). Full canon:
  `.agent_context/memory/architecture.md`.

## conventions

## Facts
- Commits are ALWAYS footer-free (owner, 2026-10-23): no Codebuff footer,
  no co-author trailers, none regardless of tool defaults.
- Gate landing order: ledger -> board card tick -> outcome row -> handoff
  -> sqac teach -> footer-free commit.
- Every decision point shown to the owner carries an explicit
  recommendation first, with a one-line why (owner ruling 2026-10-26).

## Gotchas
- LONG git commit messages go through `git commit -F <file>` - inline
  multi-line messages truncated/garbled twice on 2026-10-26 (16c9d73,
  9b19bc3; both fixed by -F amends).
- sqac teach needs `--db .sqac/project.sqac`; `./memory.sqac` default is a
  guarded stray cartridge that once swallowed 60 facts.
- Pre-registrations pin population numbers with a landed/read-only probe
  BEFORE drafting (GAP-10 bars-then-runner; probes fine) - 85/89/112
  precedent.

## ladderization (2026-10-26 session takeover)

## Facts
- Ladder: SR1 (10K §107 PASS) -> REG1 (10K 3-source §108, SR=9,718) ->
  ALPHA1 25K (§109 FAIL -> §110 recal FAIL -> §111 512-shard adoption
  PASS 2026-10-26: SR=24,284, 39/39 bars, 15/15 mutations). Alpha/Beta
  constants: 512 shards, budget 67,108,864 B, z-bar 6.5 both sides.
- NEXT: capability bars at 25K with REAL data, order MATH-1 -> OWG-1 ->
  COT-1 -> E4G-1 -> CODE-1 (each its own GAP-10 pre-reg); then Beta 50K,
  then G8 (frozen on owner inputs), then Rust 1.0.
- §112 MATH-1R pre-reg FROZEN 2026-10-26 AS DRAFTED (owner "Freeze as
  drafted", presented recommendation-first per the standing owner ruling;
  runner/artifact verified ABSENT at freeze; GAP-10 satisfied; runner
  build authorized). Real data = GSM8K
  main/test snapshot committed bench_data/math1_gsm8k/ (1,319 rows,
  sha256 f3b5b74c...7cbec); frozen filter: PASS 1,088 chains / 3,606 steps
  (excluded paren 127 / gold_absent 86 / no_steps 18); bars
  MATH-1R..MATH-6R (5R = 25K co-residency re-verification, per-seed Alpha
  rebuild); ledger key goal_gates.MATH1R NEW (goal_gates.MATH1 stays, one
  of §91's); probes .artifacts/step0_gsm8k_*.py sha-pinned in the §112
  amendment row (untracked, SR1 precedent); dataset choice GSM8K by owner
  ruling 2026-10-26; no installs made.

## Gotchas
- RESOLVED 2026-10-26 (commit 4f28eb9): AGI_DERIVATION.md is now singly
  UTF-8 CRLF; the encoding-split gotcha below is history.
- specs/AGI_DERIVATION.md is encoding-split: bytes 0-385,629 ASCII, the
  rest (## 108. onward) is UTF-16LE WITHOUT BOM - grep/read see only the
  head until a content-identical re-encode lands (disclosed).
- §111.5 landed prose claims 24/24 predictions + wall 4,503.9 s; the
  artifact/ledger record P1 false x3 (coded <= 62 vs frozen <= 75),
  P3 false x2, P4 unrecorded, elapsed 4,796.2 (sum 4,723.9). Bars 39/39
  PASS unaffected; fix APPEND-only. Ledger ALPHA1 has stale 256-file /
  z_bar 6.0 / date fields; §76791e1 truncated AGI_HANDOFF.md §4-§5
  (restore from 0b8813c); board cards REG1/ALPHA1* missing; untracked
  experiments/alpha_register_512.py is a stale probe copy.
- RESOLVED 2026-10-26 (hygiene commit 4f28eb9): handoff §4/§5 restored,
  board cards added, stale probe deleted, ledger fields refreshed,
  §111.5 correction APPENDED (append-only, nothing regraded); the lines
  above are the pre-batch state, kept for history.

## capability-distillation (2026-11-07)

## Facts
- WSP (Astra edits Qwen3.5-0.8B, rank-1 loop fix, MATH-500 7.9%->48.1%)
  reframed as edit-as-shape generation, not output distillation: encode
  the edit (~8 KB u+masks+lambda) geometry-preservingly into ONE Clay;
  Kaggle host, extract clay+digest+report only. Full-model absorption
  infeasible (0.8B >> 131 KB); frontier weights closed.
- Shard = sizing, not learning: 0-byte claim = at any published capacity,
  learn/forget appends 0 bytes; capacity grows only between gates
  (S0 8->16, ALPHA1 256->512 precedents). Flat 1 GB = dictionary, not
  70B capability; recipes (M3) are the superlinear path.
- Probe done: `.artifacts/probe_z_vs_load.py` — load 75 exact-all at 6.5,
  load 98 still 2-3 refused/shard at 6.5, so balanced 256 would fail;
  512 was intrinsic. Board card CAPDIST-1 added.
- Owner 2026-11-07: NEXT = CAPDIST-1 + MATH-1R, deterministic reproduce,
  ALL dataset training on Kaggle (extract clay/edit/report only). Agent
  does the pipeline. AGI_DERIVATION.md restored whole (+276/0, §113
  re-applied); §114 CAPDIST-1 DRAFTED, awaiting freeze sign-off (GAP-10).
  AGI_DERIVATION.md restored whole 2026-11-07 (HEAD + §113, +276/0);
  §114 drafted on the restored file.
<!-- JANITOR-END memory -->
