# g1-open-landed

# Facts
- G1-OW gate LANDED 2026-10-22: `experiments/g1_open.py` + `results/g1_open.json`
  PASS, ledger `results/results.json` key `g1_beds.OW1` PASS (seeds 1/2/3,
  6,848 s; max_t 604; arrival violations 0; all bars G1-1..G1-6 ok, P1..P8 HIT).
  Board card G1 ticked; Funeral 84.8 has the pre-verdict amendment row +
  outcome row; checklist G1 card updated.
- Runner physics on this box: per-`x28.roundtrip` ~0.45 s (9 shapes x
  (8x65536)@(65536x1024) f32 GEMM, memory-bound at 268 MB codebook reads, ~31-34
  ms/shape at 8 threads; erase 29 + atom 28 + write 25 + fill 17 ms).
  `torch.set_num_threads(4)` per bed worker x 4-way pool was the right pairing
  (1-thread was 12x slower; 4x4=16 logical cores saturated).
- The narrow-decode materializer (per-shape 8-column slice of `_CB_T`) is
  WITHDRAWN forever: `clay.decode`'s z = (best - mean(rest))/std(rest) depends
  on the WHOLE codebook column set; the landed argmax may report an atom not
  among the shape's own written values, and slicing < 64 candidates violates
  clay.md 5.3 item 8 (codebook floor). The landed `x28.roundtrip` runs as-is.
- Smoke now is a real smoke: `--smoke` runs seed 1 with SMOKE_IN_PER_PHASE=4 /
  SMOKE_OUT_PER_PHASE=2 arrivals per phase (24 utts), QCOM/QANS pairs kept,
  all 30 injected cells, held 8+8, all 20 fake toks, all 10 probes, 4 mutation
  beds, 4-way parallel -> ~166 s wall. Structural slice equivalents in
  score_seed are smk-guarded (discovery count 8, held-in barrier refusals
  allowed, first-emission clause dropped). Gate path unchanged (no smoke flag
  reaches the gate branch).
- Windows/PowerShell gotchas held: no `&&`, no nested-quote `python -c` (use
  temp script files), colons illegal in dir names (`s1-clean` suffixes, NOT
  `s1:clean`), ProcessPoolExecutor under `Start-Process` stdio redirect
  DEADLOCKS (spawn workers hang on inherited handles) - run the gate in the
  foreground shell instead; bash tool timeout kills the process tree
  (orphans verified dead afterward).

# Decisions
- Landing order used: gate PASS -> ledger (runner-written) -> board tick ->
  84.8 amendment (pre-verdict disclosures incl. withdrawn narrow-decode,
  warm lex cache, 4-way pool, smoke slice) -> memory -> footer-free commit.
- Mutation (b) flip=False is BY DESIGN (fake windows are refused; a flip would
  be a violation) - recorded in the ledger, not twisted into a bar.
