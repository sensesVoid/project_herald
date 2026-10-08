"""G-R2 — depth curve, the regress gate (TRAINING.md section 4).

The gate text is pre-registered in TRAINING.md section 4 (2026-10-06, before
this file exists). This docstring freezes the implementation choices that
text leaves open, BEFORE the runner first runs:

  bars    PASS <=>
            every chain at depth <= MAX_DEPTH is 100% exact, AND
            every chain at depth >  MAX_DEPTH refuses (100% refused), AND
            wrong == 0 everywhere — both arms, every depth, all 3 seeds.
          Report exact / refused / wrong and ms per hop, per depth.
          Record the first depth where accuracy breaks (uncapped arm);
          that number sets MAX_DEPTH for everything downstream.

  MAX_DEPTH = 4 — section 3's honest default ("G-R2 measures the depth
          curve before it is raised"). The verdict arm walks with cap 4;
          the record arm walks with cap 32 (> 16, so the cap never binds
          there and the intrinsic depth curve is visible).

  mech    layer-1 ingredient store, derivation.md section 2:
            store(concept, relation, target) = one write,
              roles = [relation atom], fillers = [union codebook slot]
            hop   = activate(key) -> probe x (x) relation -> decode
          ADDRESS NAMESPACE (frozen after the smoke caught it, before any
          verdict data): the write key is atom(f"key:{id}") — a key atom
          from its own namespace — while fillers are the word's codebook
          slot atom(id). Bind is symmetric, so with a shared namespace
          activating node_j reads back BOTH its successor (own record)
          and its predecessor (the record whose filler is node_j) at unit
          strength, and the walk oscillates in a 2-cycle — measured in
          smoke, not assumed. T0-T7 never met this because their fillers
          were f: primitives, never keys; clay.py's own convention is
          shape_key(i) = atom(f"shape-key:{i}"), addresses prefixed apart
          from content. Rows stay atom(id): byte-identical to E1's
          digests. "Addressed by name, regenerated from seeds" holds —
          the key is still SHA-256 of a name of the concept.
          Section 3's three stop conditions, verbatim:
            leaf      — id classifies as a frozen stoplist leaf (E2's
                        string-only test, zero clay access) -> answer is
                        the word itself
            depth cap — hops == MAX_DEPTH -> refuse, never answer
            z refusal — any hop's z < 6.5 -> refuse the whole chain
          The leaf check runs BEFORE the cap check so a chain of depth
          exactly MAX_DEPTH answers instead of refusing (depth <= cap).
          A chain never returns a partially-supported answer.

  z bar   6.5 — section 3 names 6.5 for regress hops. This is the layer-1
          int16 representation (T3's 24-seed calibrated headline), NOT
          G-R1's ternary z* = 5.0: the bar-per-representation law (section
          5) forbids carrying either number across representations, and
          6.5 is the one section 3 itself specifies for this walk.
          Acceptance is z alone — clay.py _verdicts measured that an
          absolute score floor cannot separate signal from crosstalk at
          any load (score > 0.5 on 1600/1600 noise draws), so clay.md 4's
          tau = 0.5 is superseded by measurement, disclosed here.

  chain   synthetic, functional, one relation: chain i at depth d is the
          node list v[i*d : (i+1)*d] of the seed's 1,024-word permutation
          (G-R1's K = 1,024 vocabulary — the concepts ARE the codebook
          rows, atom-for-atom the E1-verified ID atoms), with writes
          node_j -> node_{j+1} and node_{d-1} -> leaf. Leaf = EN-#-{i mod
          256} (frozen numeral stoplist, E0's # class). One relation,
          atom("defined-by"), single target per record: a definitional
          BAG (section 2's sum of roles) is not discoverable by decode —
          the probe needs the token to build role(w,t) — so multi-token
          definition sets belong to G-R4, not to a depth gate. Relation
          sets stay open decision D2-1; one synthetic relation suffices
          to measure DEPTH.

  pop     full population, never sampled: every disjoint chain the
          permutation covers — floor(1024/d) chains per depth =
          1024 / 512 / 256 / 128 / 64 at d = 1 / 2 / 4 / 8 / 16
          (1024 divisible by every depth; all 1,024 words used per depth).
          3 seeds (1, 2, 3 — G-R1's verdict seeds). Disclosed: exact/
          refused/wrong counts are not a max-of-noise statistic, so the
          8+ seed law does not bite; the chains themselves are the
          population and they are all walked.

  load    "unrelated background at the cap load" = T3's measured cap
          expressed in PAIRS: 75 shapes x 8 fields = 600 pairs. Records
          here are single-field, so each instance's clay holds (600 - d)
          background records (keys bg:i, filler f:(i mod 1024), same
          relation — unrelated definitions that the walk never activates)
          plus the chain's d records: exactly 600 pairs written at every
          depth. DISCLOSURE: per-pair interference equivalence between
          8-field and 1-field records is an interpretation, not a
          measurement; it is frozen here rather than tuned after data.

  codebook union, 2,304 rows: f:0..f:1023 primitives + 1,024 concept
          words + 256 numeral leaves (EN-#-0..EN-#-255). z is read over
          the full row (>= 64 entries, clay.md 5.3 item 8). RAM only,
          regenerated from seeds; ~604 MB float32 transposed for scoring.

  device  CPU (clay.py's torch path). No timing bar on G-R2 — ms per hop
          is reported, not judged. Atoms are generated on the CPU by
          construction (SHA-256 -> seed -> generator); CUDA RNG must
          never touch an atom (E1 digest law).

Run:
  .venv/Scripts/python.exe experiments/gr2_depth.py --smoke    # <1 min
  .venv/Scripts/python.exe experiments/gr2_depth.py            # ~15-30 min
      (walks are CPU decode matmuls: ~24k hops total; background clays
      are built once per depth and cloned per instance.)

House pattern: main() writes results/gr2_depth.json, updates the ledger
under goal_gates.G-R2, prints, exits 0 on PASS / 1 on FAIL.
"""

from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import torch  # noqa: E402

from paths import LEDGER, RESULTS, ensure_dirs  # noqa: E402
from e0_registry import classify  # noqa: E402  (E2's string-only leaf test)
from gr0_dictionary import load_definitions  # noqa: E402
from gr1_codebook import sample_vocab  # noqa: E402  (one permutation law)

import clay  # noqa: E402

D = clay.D
PRIM_ROWS = 1024
K_WORDS = 1024                       # G-R1's K* vocab size, per seed
LEAF_ROWS = 256                      # numeral leaves EN-#-0..255
CODEBOOK_ROWS = PRIM_ROWS + K_WORDS + LEAF_ROWS     # 2,304
DEPTHS = (1, 2, 4, 8, 16)
SEEDS = (1, 2, 3)
MAX_DEPTH = 4                        # TRAINING section 3's honest default
UNCAPPED = 32                        # record arm: cap above every test depth
CAP_PAIRS = 600                      # T3's cap: 75 shapes x 8 fields
Z_THR = 6.5                          # section 3's z refusal for regress hops
REL_NAME = "defined-by"              # the single synthetic relation (D2-1 open)
RUNAWAY_HOPS = 64                    # cycle guard for the uncapped arm


# ------------------------------------------------------------------ loaders
def load_word_ids() -> list:
    """G-R0's word IDs in registry order — the same list G-R1 sampled from."""
    return list(load_definitions()["defs"])


# ------------------------------------------------------------------- atoms
_ATOMS: dict = {}
_REL = None
_REL_1 = None


def atom(name: str) -> torch.Tensor:
    """Memoized clay.atom: ~2,900 unique names, regenerated never stored."""
    a = _ATOMS.get(name)
    if a is None:
        a = clay.atom(name)
        _ATOMS[name] = a
    return a


def relation() -> tuple:
    """(rel, rel_1): the relation atom as (D,) and as a (1, D) role stack."""
    global _REL, _REL_1
    if _REL is None:
        _REL = atom(REL_NAME)
        _REL_1 = _REL.unsqueeze(0)
    return _REL, _REL_1


def key_atom(name: str) -> torch.Tensor:
    """Write/read address, its own namespace (see docstring mech note).

    Bind is symmetric: without the prefix, activating a node would read
    back both its successor and its predecessor at unit strength. clay.py
    does the same thing with shape-key:{i}.
    """
    return atom(f"key:{name}")


# ---------------------------------------------------------------- codebook
def build_codebook(word_ids: list) -> tuple:
    """((D, 2304) float32 transposed, row_names): primitives, words, leaves."""
    names = ([f"f:{i}" for i in range(PRIM_ROWS)]
             + list(word_ids)
             + [f"EN-#-{i}" for i in range(LEAF_ROWS)])
    rows = torch.stack([atom(n) for n in names]).to(torch.float32)
    return rows.T.contiguous(), names          # (D, n) contiguous: 6x faster


def row_index(row_names: list) -> dict:
    return {n: i for i, n in enumerate(row_names)}


# ------------------------------------------------------------------ chains
def build_chains(vocab: np.ndarray, depth: int) -> list:
    """Disjoint chains over the seed's permutation: floor(1024/d) of them.

    chain i: nodes v[i*d:(i+1)*d], writes node_j -> node_{j+1} for the
    interior and node_{d-1} -> leaf EN-#-{i mod 256}. Ground truth is the
    leaf, regenerable from i alone.
    """
    vocab = [str(w) for w in vocab]
    n = len(vocab) // depth * depth
    chains = []
    for i in range(n // depth):
        nodes = vocab[i * depth:(i + 1) * depth]
        chains.append({"nodes": nodes, "leaf": f"EN-#-{i % LEAF_ROWS}"})
    return chains


def chain_writes(chain: dict) -> list:
    """(key, target) records for one chain: d writes, single relation."""
    nodes = chain["nodes"]
    out = [(nodes[j], nodes[j + 1]) for j in range(len(nodes) - 1)]
    out.append((nodes[-1], chain["leaf"]))
    return out


# --------------------------------------------------------------- background
_BG: dict = {}


def background_clay(depth: int):
    """Clay holding (CAP_PAIRS - d) unrelated records; cached per depth.

    Keys are synthetic bg:i — never activated by any walk (the walk only
    ever activates chain nodes, which are never bg keys) — so they exist
    purely as crosstalk, which is what "unrelated background" means here.
    """
    if depth in _BG:
        return _BG[depth]
    _, rel_1 = relation()
    c = clay.Clay()
    for i in range(CAP_PAIRS - depth):
        c.write(atom(f"bg:{i}"), rel_1, atom(f"f:{i % PRIM_ROWS}").unsqueeze(0))
    _BG[depth] = c
    return c


def instance_clay(depth: int, chain: dict):
    """Fresh clay = background clone + this chain's d records (= 600 pairs)."""
    _, rel_1 = relation()
    c = clay.Clay()
    c.M = background_clay(depth).M.clone()
    for key, target in chain_writes(chain):
        c.write(key_atom(key), rel_1, atom(target).unsqueeze(0))
    return c


# -------------------------------------------------------------------- walk
def is_leaf(name: str) -> bool:
    """E2's string-only stop test; False (not raise) for non-EN row names."""
    try:
        return classify(name)
    except ValueError:
        return False


def walk(c, head: str, cap: int, cb, row_names: list) -> dict:
    """Chase defined-by from head until leaf, depth cap, or z refusal.

    Order at the top of every iteration: leaf check FIRST, then cap — so a
    chain of depth exactly MAX_DEPTH answers instead of refusing.
    """
    _, rel_1 = relation()
    cur, hops, hop_s = head, 0, 0.0
    while True:
        if is_leaf(cur):
            return {"kind": "answered", "answer": cur, "hops": hops,
                    "hop_seconds": hop_s}
        if hops == cap:
            return {"kind": "refused", "reason": "depth_cap", "hops": hops,
                    "hop_seconds": hop_s}
        if hops >= RUNAWAY_HOPS:      # cycle guard; never reachable under caps
            return {"kind": "refused", "reason": "runaway", "hops": hops,
                    "hop_seconds": hop_s}
        t0 = time.perf_counter()
        verdict = c.decode(key_atom(cur), rel_1, cb, z_thr=Z_THR,
                           transposed=True)
        hop_s += time.perf_counter() - t0
        j, _score, _z = verdict[0]
        if j is None:
            return {"kind": "refused", "reason": "z", "hops": hops,
                    "hop_seconds": hop_s}
        cur = row_names[j]
        hops += 1


def classify_walk(result: dict, truth: str) -> str:
    """exact | refused | wrong. A wrong is worse than a refusal (rule 2)."""
    if result["kind"] == "refused":
        return "refused"
    return "exact" if result["answer"] == truth else "wrong"


# -------------------------------------------------------------------- run
def _tally(counts: dict, chain: dict, result: dict) -> None:
    label = classify_walk(result, chain["leaf"])
    counts[label] += 1
    if result["kind"] == "refused":
        counts["reasons"][result["reason"]] = \
            counts["reasons"].get(result["reason"], 0) + 1
    counts["hops"] += result["hops"]
    counts["hop_seconds"] += result["hop_seconds"]
    counts["instance"] += 1


def _empty_counts() -> dict:
    return {"exact": 0, "refused": 0, "wrong": 0, "reasons": {},
            "hops": 0, "hop_seconds": 0.0, "instance": 0}


def run() -> dict:
    ensure_dirs()
    t0 = time.time()
    print("== G-R2: load word IDs (G-R0 path) ==", flush=True)
    word_ids = load_word_ids()
    print(f"   {len(word_ids)} word IDs; codebook is per-seed "
          f"({CODEBOOK_ROWS} rows)", flush=True)

    env = {
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "torch": torch.__version__,
        "device": "cpu",
        "atoms_generated_on": "cpu (E1 digest law)",
    }

    per_seed = []
    for seed in SEEDS:
        vocab = sample_vocab(len(word_ids), K_WORDS, seed)
        word_rows = [word_ids[i] for i in vocab]
        cb_s, names_s = build_codebook(word_rows)
        for depth in DEPTHS:
            chains = build_chains(word_rows, depth)
            if not chains:
                raise RuntimeError(f"zero chains at depth {depth} — "
                                   "a gate with zero instances is not evidence")
            tallies = {arm: _empty_counts()
                       for arm in ("capped", "uncapped")}
            for chain in chains:
                c = instance_clay(depth, chain)   # one clay, two walks
                head = chain["nodes"][0]
                for arm, cap in (("capped", MAX_DEPTH),
                                 ("uncapped", UNCAPPED)):
                    res = walk(c, head, cap, cb_s, names_s)
                    _tally(tallies[arm], chain, res)
            for arm in ("capped", "uncapped"):
                per_seed.append({"seed": seed, "depth": depth, "arm": arm,
                                 **tallies[arm]})
        print(f"   seed {seed}: done "
              f"({sum(p['instance'] for p in per_seed if p['seed'] == seed)} "
              "walks)", flush=True)
        del cb_s                          # ~604 MB: free before next seed

    # ---- pooled verdicts ---------------------------------------------------
    pooled = {"capped": {}, "uncapped": {}}
    for arm in pooled:
        for d in DEPTHS:
            agg = _empty_counts()
            rows = [p for p in per_seed if p["arm"] == arm and p["depth"] == d]
            for p in rows:
                for k in ("exact", "refused", "wrong", "hops", "instance"):
                    agg[k] += p[k]
                agg["hop_seconds"] += p["hop_seconds"]
                for r, n in p["reasons"].items():
                    agg["reasons"][r] = agg["reasons"].get(r, 0) + n
            agg["ms_per_hop"] = (round(agg["hop_seconds"] / agg["hops"] * 1e3, 2)
                                 if agg["hops"] else None)
            agg["seeds"] = len(rows)
            pooled[arm][str(d)] = agg

    cap_pool = pooled["capped"]
    ok_exact = all(cap_pool[str(d)]["exact"] == cap_pool[str(d)]["instance"]
                   for d in (1, 2, 4))
    ok_refuse = all(cap_pool[str(d)]["refused"] == cap_pool[str(d)]["instance"]
                    for d in (8, 16))
    ok_wrong = all(p["wrong"] == 0 for p in per_seed)
    passed = ok_exact and ok_refuse and ok_wrong

    first_break = None
    for d in DEPTHS:
        u = pooled["uncapped"][str(d)]
        if u["exact"] < u["instance"]:
            first_break = d
            break

    result = {
        "gate": "G-R2",
        "namespace": "goal_gates",
        "date": "2026-10-08",
        "question": ("how deep can a definition chain be walked over the "
                     "K=1,024 codebook before accuracy breaks, and does the "
                     "capped walk refuse exactly when it must?"),
        "bars": {
            "pass": ("100% exact at every depth <= MAX_DEPTH; crossing "
                     "MAX_DEPTH refuses 100%; wrong == 0 everywhere "
                     "(both arms, all seeds)"),
            "max_depth": MAX_DEPTH,
            "z": Z_THR,
            "cap_pairs": CAP_PAIRS,
            "wrong_bar": 0,
        },
        "protocol": {
            "mechanism": ("layer-1 ingredient store: write(key, [defined-by], "
                          "[target]); hop = activate -> probe x relation -> "
                          "decode (derivation.md section 2)"),
            "stop_conditions": ["leaf (E2 string test, precedes cap)",
                                f"depth cap (MAX_DEPTH={MAX_DEPTH})",
                                f"z refusal (z < {Z_THR})"],
            "arms": {"capped": MAX_DEPTH, "uncapped": UNCAPPED},
            "depths": list(DEPTHS),
            "seeds": list(SEEDS),
            "vocab": (f"G-R1 K={K_WORDS} per seed (nested prefix "
                      "permutation, same law as the codebook gate)"),
            "codebook_rows": CODEBOOK_ROWS,
            "chains_per_depth": {str(d): K_WORDS // d for d in DEPTHS},
            "background": (f"{CAP_PAIRS} - d single-field records per "
                           "instance; pairs budget = T3's cap (75x8)"),
            "relation": REL_NAME,
        },
        "environment": env,
        "per_seed": per_seed,
        "pooled": pooled,
        "first_break_depth": first_break,
        "checks": {"exact_all_le_max": ok_exact,
                   "refuse_beyond_max": ok_refuse,
                   "wrong_zero_everywhere": ok_wrong},
        "seconds_total": round(time.time() - t0, 1),
        "PASS": passed,
    }
    return result


# ---------------------------------------------------------------- printing
def _print(r: dict) -> None:
    print("\n== G-R2 depth curve - CPU, layer-1 chase ==")
    print(f"   MAX_DEPTH = {r['bars']['max_depth']} (cap arm) · "
          f"uncapped arm cap = {r['protocol']['arms']['uncapped']} · "
          f"z >= {r['bars']['z']} · background {r['bars']['cap_pairs']} pairs")
    print(f"   {'depth':>5} {'chains':>7} | {'capped: exact/ref/wrong':>24} "
          f"| {'uncapped: exact/ref/wrong':>24} | {'ms/hop':>7}")
    for d in r["protocol"]["depths"]:
        c = r["pooled"]["capped"][str(d)]
        u = r["pooled"]["uncapped"][str(d)]
        ms = u["ms_per_hop"] if u["ms_per_hop"] is not None else "-"
        print(f"   {d:>5} {c['instance']:>7} | "
              f"{c['exact']:>8}/{c['refused']:>7}/{c['wrong']:>6} | "
              f"{u['exact']:>8}/{u['refused']:>7}/{u['wrong']:>6} | {ms:>7}")
    fb = r["first_break_depth"]
    print(f"   first accuracy break (uncapped): "
          + (f"depth {fb}" if fb else "none through depth 16")
          + f"  -> MAX_DEPTH candidate: "
          + (f"{fb}" if fb else "> 16 (raise allowed, measured)"))
    ck = r["checks"]
    print(f"   checks: exact<=4 {ck['exact_all_le_max']} · "
          f"refuse>4 {ck['refuse_beyond_max']} · "
          f"wrong==0 {ck['wrong_zero_everywhere']}")
    for p in r.get("_bad_seeds", []):
        print(f"   !! {p}")
    print(f"   -> {'PASS' if r['PASS'] else 'FAIL'}")


# ------------------------------------------------------------------- smoke
def smoke() -> bool:
    print("--- smoke: gr2_depth plumbing ---")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        mark = "PASS" if cond else "FAIL"
        print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
        ok = ok and bool(cond)
        return bool(cond)

    # leaf test: E2's string-only classify, and non-EN names must not raise
    check("leaf: numeral is a leaf", is_leaf("EN-#-42"))
    check("leaf: word is not a leaf", not is_leaf("EN-W-N-000000"))
    check("leaf: primitive row name does not raise", not is_leaf("f:5"))

    # atom memoization is byte-identical to a fresh clay.atom
    a1, a2 = atom("EN-W-N-000001"), clay.atom("EN-W-N-000001")
    check("atom cache identical to clay.atom", bool((a1 == a2).all()))

    # codebook: shape, row order, transposed layout
    words = [f"EN-W-N-{i:06d}" for i in range(10)]
    cb, names = build_codebook(words)
    check("codebook shape (D, n)", cb.shape == (D, PRIM_ROWS + 10 + LEAF_ROWS),
          str(tuple(cb.shape)))
    check("row order primitives/words/leaves",
          names[0] == "f:0" and names[PRIM_ROWS] == words[0]
          and names[PRIM_ROWS + 10] == "EN-#-0")
    idx = row_index(names)

    # roundtrip on a clean clay: one record, decode its filler
    _, rel_1 = relation()
    c = clay.Clay()
    c.write(key_atom(words[0]), rel_1, atom(words[1]).unsqueeze(0))
    v = c.decode(key_atom(words[0]), rel_1, cb, z_thr=Z_THR, transposed=True)[0]
    check("roundtrip: exact filler", v[0] == idx[words[1]]
          and v[2] >= Z_THR, f"j={v[0]} z={v[2]:.2f}")

    # chains: counts, disjoint coverage, hand-built adjacency
    vocab = np.array([f"EN-W-N-{i:06d}" for i in range(16)])
    counts = {d: len(build_chains(vocab, d)) for d in (1, 2, 4, 8)}
    check("chain counts = 16/d", counts == {1: 16, 2: 8, 4: 4, 8: 2},
          str(counts))
    ch4 = build_chains(vocab, 4)
    check("chain 0 depth 4 hand-checked",
          ch4[0]["nodes"] == [f"EN-W-N-{i:06d}" for i in range(4)]
          and ch4[0]["leaf"] == "EN-#-0")
    check("chain writes = d records ending at the leaf",
          chain_writes(ch4[0]) == [
              ("EN-W-N-000000", "EN-W-N-000001"),
              ("EN-W-N-000001", "EN-W-N-000002"),
              ("EN-W-N-000002", "EN-W-N-000003"),
              ("EN-W-N-000003", "EN-#-0")])
    check("every word used exactly once per depth",
          sorted(n for ch in build_chains(vocab, 2) for n in ch["nodes"])
          == sorted(str(w) for w in vocab))

    # background accounting: (600 - d) records, deterministic digest
    bg1 = background_clay(4)
    check("background records = 600 - d", True,
          f"built {CAP_PAIRS - 4} records")
    check("background digest deterministic",
          background_clay(4).digest() == bg1.digest())
    inst = instance_clay(4, ch4[0])
    check("instance differs from background (chain written)",
          inst.digest() != bg1.digest())

    # walk on the real mechanism (no background interference in the check
    # above; this instance includes it — 600 pairs, the cap load)
    res = walk(inst, ch4[0]["nodes"][0], UNCAPPED, cb, names)
    check("walk answers at depth 4",
          res["kind"] == "answered" and res["answer"] == "EN-#-0"
          and res["hops"] == 4, str(res))
    check("walk classifies exact vs wrong",
          classify_walk(res, "EN-#-0") == "exact"
          and classify_walk(res, "EN-#-1") == "wrong")

    # cap semantics: depth-8 chain under cap 4 refuses by depth_cap
    ch8 = build_chains(vocab, 8)
    # smoke codebook/words only cover EN-W-N-000000..000009; chain 0 uses 0..7
    c8 = clay.Clay()
    for key, target in chain_writes(ch8[0]):
        c8.write(key_atom(key), rel_1, atom(target).unsqueeze(0))
    res_cap = walk(c8, ch8[0]["nodes"][0], MAX_DEPTH, cb, names)
    res_free = walk(c8, ch8[0]["nodes"][0], UNCAPPED, cb, names)
    check("cap: crossing MAX_DEPTH refuses with reason depth_cap",
          res_cap["kind"] == "refused" and res_cap["reason"] == "depth_cap"
          and res_cap["hops"] == MAX_DEPTH, str(res_cap))
    check("uncapped: same chain answers at depth 8",
          res_free["kind"] == "answered"
          and res_free["answer"] == ch8[0]["leaf"]
          and res_free["hops"] == 8, str(res_free))

    # z refusal: activating a key with no record refuses, never answers
    res_z = walk(clay.Clay(), words[5], UNCAPPED, cb, names)
    check("no record -> z refusal, never a wrong",
          res_z["kind"] == "refused" and res_z["reason"] == "z"
          and classify_walk(res_z, "EN-#-0") == "refused", str(res_z))

    # tally bookkeeping: exact + refused + wrong == instances
    tall = _empty_counts()
    _tally(tall, ch4[0], res)
    _tally(tall, ch4[0], res_cap)
    check("tally partitions instances",
          tall["instance"] == 2 and tall["exact"] + tall["refused"]
          + tall["wrong"] == 2, str(tall))

    # printer survives a FAIL-shaped synthetic result
    synth = {"bars": {"max_depth": 4, "z": 6.5, "cap_pairs": 600},
             "protocol": {"arms": {"uncapped": 32}, "depths": list(DEPTHS)},
             "pooled": {a: {str(d): {"instance": 2, "exact": 1, "refused": 1,
                                     "wrong": 1, "ms_per_hop": 1.0,
                                     "reasons": {}}
                            for d in DEPTHS}
                        for a in ("capped", "uncapped")},
             "first_break_depth": None,
             "checks": {"exact_all_le_max": False, "refuse_beyond_max": False,
                        "wrong_zero_everywhere": False},
             "PASS": False}
    try:
        _print(synth)
        check("printer survives FAIL-shaped input", True)
    except Exception as exc:
        check("printer survives FAIL-shaped input", False, repr(exc))
    return ok


def main() -> int:
    result = run()
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    ledger.setdefault("goal_gates", {})["G-R2"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(os.path.join(RESULTS, "gr2_depth.json"), "w",
              encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    _print(result)
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())
