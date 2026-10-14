"""P1 -- cross-shard sentence production: k-shard composition.

Pre-registration: the BAR lives in clay.md section 6.1 (P1 box) and the
DESIGN is frozen in derivation.md section 26 (frozen 2026-10-13), written
BEFORE any version of this file existed.

Bar (clay.md 6.1): compose a sentence whose pieces live on k different
128 KB shard files. Pass: all sentences read back exact in slot order; the
derived slot word is present and never stored; forgetting an ingredient
refuses the whole sentence (no partial readout), 0 wrong; one file per
piece; restore returns the shard's M bit-identical.

Concrete PASS (derivation.md 26.1), per seed, at z* = 5.0:
  (a) all 150 sentences exact in slot order, AND per k stratum, wrong 0
  (b) 150/150 surface verbs derived at readout and 0 of them stored
      (direct-cue refusal AND codebook membership both checked: M1)
  (c) erase one sentence's verb-stem ENTRY from ITS shard -> that sentence
      refuses WHOLE, all other 149 stay exact (full-population re-probe),
      wrong 0, and bytes changed in exactly ONE file
  (d) restore returns that shard's digest bit-identical and every sentence
      exact again
  (e) file-touch violations 0 across every query of every phase: each piece
      loads exactly its own shard, never another file

Mechanism: byte-for-byte P0 run 2's readout (cue the verb-stem entry, cue
the rule's suffix leaf, compose the surface verb at readout), except every
piece is read through the hash-shard file of the piece's own key instead of
one resident clay.

SHARD RULE (frozen, S0/W0's exact rule):
    shard_of(key) = int(sha256(key).hexdigest(), 16) % 16
applied to the piece's STORED KEY -- `p0-entry:{name}` for a dictionary
entry, `p0-sent:{id}` for a sentence. One rule, no special cases; the
reading of "entries go to their own name's shard" as "the key that stores
them" is disclosed in derivation.md 26.4 as a pre-run amendment, because
the alternative (hashing the bare word) would move the k strata.

k = the number of DISTINCT files one composed query must open, over the
three pieces (sentence shape, verb-stem entry, rule entry). The hash
decides k, never this runner; an empty stratum is disclosed, never hidden.

LATENCY IS REPORTED PER k, NEVER BARRED (26.1). The pre-freeze diagnostic
`experiments/diag_crossshard.py` measured linear-in-k, decode-bound cost;
P1's own numbers supersede it for sentence-scale claims.

Run:
  .venv/Scripts/python.exe experiments/p1_crossshard.py --smoke   # seconds
  .venv/Scripts/python.exe experiments/p1_crossshard.py          # ~1-2 min
"""

from __future__ import annotations

import hashlib
import json
import os
import statistics
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_artifacts, ensure_dirs  # noqa: E402

import clay  # noqa: E402
from clay import D, CLAY_BYTES, Clay, atom  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "p1_crossshard.json")
SMOKE_PATH = os.path.join(RESULTS, "p1_crossshard_smoke.json")

# -- frozen design (derivation.md 26.1), copied verbatim ----------------------
N_SHARDS = 16
N_STEMS = 40
N_RULES = 15
N_SENT = 150
N_SLOTS = 4
SEEDS = (1, 2, 3)
Z_PRIMARY = 5.0               # verdict z* (derivation 8.1 carry)
Z_DIAG = (6.5, 4.5)           # disclosed diagnostics, never verdicts
K_VALUES = (1, 2, 3)          # distinct files one composed query may open
ENTRY_PREFIX = "p0-entry:"
SENT_PREFIX = "p0-sent:"
LEAF_PREFIX = "suffix_"          # P0's vocabulary verbatim: suffix_<form>

# M0 mechanism, carried verbatim from P0: a word is stem + suffix; rules are
# written once and pair to their suffix-leaf row.
SUFFIX = {0: "ed", 1: "s", 2: "ing", 3: "er", 4: "est", 5: "ly",
          6: "en", 7: "ful", 8: "less", 9: "ous", 10: "ive",
          11: "al", 12: "ic", 13: "ish", 14: "y"}

SLOT_ROLES = ("slot:det", "slot:subj", "slot:verbstem", "slot:rule")
DETS = ("the", "a", "this", "that")
BAR_TEXT = ("all sentences exact in slot order AND per k stratum; derived "
            "slot word present and never stored; forgetting an ingredient "
            "refuses the whole sentence; one file per piece, violations 0; "
            "restore digest bit-identical; wrong 0 (clay.md 6.1)")

ENTRY_ROLES = torch.stack([atom("rel:entry")])    # determiner/stem entries
RULE_ROLES = torch.stack([atom("rel:has_prop")])  # rule -> suffix leaf


# --------------------------------------------------------------- shard layout
def entry_key(name: str) -> str:
    return f"{ENTRY_PREFIX}{name}"


def sent_key(sid: int) -> str:
    return f"{SENT_PREFIX}{sid}"


def shard_of(key: str) -> int:
    """S0/W0's exact rule, applied to the piece's stored key."""
    return int(hashlib.sha256(key.encode()).hexdigest(), 16) % N_SHARDS


def shard_path(seed: int, shard: int) -> str:
    return os.path.join(ARTIFACTS, f"p1_s{seed}_shard{shard}.bin")


def shard_index(path) -> int:
    """Inverse of shard_path, so a tapped path can be scored against a piece."""
    return int(os.path.basename(os.fspath(path)).split("_shard")[1].split(".")[0])


def file_digest(path) -> str:
    """SHA-256 of the file BYTES -- literal for "bytes changed in one file"."""
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


# ------------------------------------------- file-touch instrumentation (S0)
# The only path that opens clay bytes is Clay.load; wrap it with a tap so
# "one file per piece" is OBSERVED, not asserted by the caller.
_load_tap: list[str] = []
_ORIG_LOAD = Clay.load.__func__


def _tapped_load(cls, path, *, dimensions=D):
    _load_tap.append(os.fspath(path))
    return _ORIG_LOAD(cls, path, dimensions=dimensions)


Clay.load = classmethod(_tapped_load)


def tap_mark() -> int:
    return len(_load_tap)


def tap_since(mark: int) -> list[str]:
    return _load_tap[mark:]


# --------------------------------------------------------------------- setup
def vocabulary():
    """(words, index, rows, cb_T, stems, rules, leaves) -- P0's population.

    59 names are WRITTEN as dictionary entries (4 determiners, 40 stems,
    15 rules); 15 suffix leaves are written as the rules' paired fillers.
    The 600 surface verbs are never written -- only produced at readout, so
    no codebook row and no cue exists for them.
    """
    stems = [f"stem_{i}" for i in range(N_STEMS)]
    rules = [f"rule_{i}" for i in range(N_RULES)]
    leaves = [f"{LEAF_PREFIX}{SUFFIX[i]}" for i in range(N_RULES)]
    words = list(DETS) + stems + rules + leaves
    index = {w: i for i, w in enumerate(words)}
    rows = torch.stack([atom(f"p0:{w}") for w in words]).to(torch.float32)
    cb_T = rows.T.contiguous()                # (D, n) transposed, fast path
    return words, index, rows, cb_T, stems, rules, leaves


def derived_word(stem: str, rule_i: int) -> str:
    return stem + SUFFIX[rule_i]


def sentences(seed: int, stems: list, rules: list) -> list[dict]:
    """N_SENT sentences, each (det, subject, verb_stem, rule_i).

    Determiners cycle; subjects and verb stems are drawn from the
    dictionary; every sentence's surface verb is derived at readout (M1),
    never stored. Identical population and RNG stream to P0 run 2.
    """
    rng = torch.Generator()
    rng.manual_seed(clay._seed_of(f"p0-s{seed}-sent"))
    out = []
    for i in range(N_SENT):
        det = DETS[i % len(DETS)]
        subj = stems[int(torch.randint(0, N_STEMS, (1,), generator=rng))]
        vstem = stems[int(torch.randint(0, N_STEMS, (1,), generator=rng))]
        rule_i = int(torch.randint(0, N_RULES, (1,), generator=rng))
        out.append({"det": det, "subj": subj, "vstem": vstem,
                    "rule_i": rule_i, "id": i})
    return out


# ------------------------------------------------------------------- writing
def write_shards(seed: int, stems: list, rules: list, leaves: list,
                 rows: torch.Tensor, index: dict,
                 sents: list[dict]) -> dict:
    """Every piece written to ITS OWN shard; 16 files of CLAY_BYTES saved.

    Returns the per-shard shape count so the load can be published against
    T3's cap of 75 shapes per clay.
    """
    slot_roles = torch.stack([atom(r) for r in SLOT_ROLES])
    shards = [Clay() for _ in range(N_SHARDS)]
    shapes = [0] * N_SHARDS

    for nm in list(DETS) + stems:
        s = shard_of(entry_key(nm))
        shards[s].write(atom(entry_key(nm)), ENTRY_ROLES,
                        torch.stack([rows[index[nm]]]))
        shapes[s] += 1
    for rule, leaf in zip(rules, leaves):
        s = shard_of(entry_key(rule))
        shards[s].write(atom(entry_key(rule)), RULE_ROLES,
                        torch.stack([rows[index[leaf]]]))
        shapes[s] += 1
    for sd in sents:
        s = shard_of(sent_key(sd["id"]))
        names = [sd["det"], sd["subj"], sd["vstem"], f"rule_{sd['rule_i']}"]
        shards[s].write(atom(sent_key(sd["id"])), slot_roles,
                        torch.stack([rows[index[w]] for w in names]))
        shapes[s] += 1

    bytes_ok = True
    for s in range(N_SHARDS):
        shards[s].save(shard_path(seed, s))
        if os.path.getsize(shard_path(seed, s)) != CLAY_BYTES:
            bytes_ok = False
    del shards
    return {"shapes_per_shard": shapes,
            "max_shapes_in_one_shard": max(shapes),
            "bytes_per_file": CLAY_BYTES,
            "files": N_SHARDS,
            "bytes_total": N_SHARDS * CLAY_BYTES,
            "bytes_ok": bytes_ok}


def entry_write(name: str, rows: torch.Tensor, index: dict) -> torch.Tensor:
    return torch.stack([rows[index[name]]])


# ------------------------------------------------------- the composed query
class Querier:
    """One composed sentence query, spread over the k files its pieces live on.

    Holds no clay across queries: the cache lives for exactly one query, so
    every query re-reads its k files from disk and the per-k latency is a
    faithful cold measurement. S0's law -- one file per piece -- is checked
    by observing which file each piece's load actually touched.
    """

    def __init__(self, seed: int, cb_T: torch.Tensor):
        self.seed = seed
        self.cb_T = cb_T
        self.slot_roles = torch.stack([atom(r) for r in SLOT_ROLES])

    def _open(self, key: str, cache: dict):
        """Load the piece's OWN shard. Returns (clay, own_shard, touched)."""
        s = shard_of(key)
        touched: list[str] = []
        if s not in cache:
            mark = tap_mark()
            cache[s] = Clay.load(shard_path(self.seed, s))
            touched = tap_since(mark)
        return cache[s], s, touched

    def raw(self, sd: dict, rows: torch.Tensor, index: dict,
            words: list) -> dict:
        """Decode all three pieces at z_thr = 0 (ONE raw collection).

        Returns the raw per-piece readouts plus the observed file touch.
        Offline classification happens at every z bar from this record, so
        the verdict bar and the diagnostic bars cost one decode, not three.
        """
        cache: dict[int, Clay] = {}
        pieces: list[tuple[str, int]] = []
        violations: list[str] = []

        # piece 1: the sentence shape, in its own shard
        sk = sent_key(sd["id"])
        sc, s_shard, touched = self._open(sk, cache)
        pieces.append(("sentence", s_shard))
        violations += [f"sentence loaded shard {shard_index(p)} != {s_shard}"
                       for p in touched if shard_index(p) != s_shard]
        rep = sc.decode(atom(sk), self.slot_roles, self.cb_T, z_thr=0.0,
                        transposed=True)

        # the last two pieces' keys come from the decoded slots
        got = [None if b is None else words[int(b)] for b, _s, _z in rep]
        slot_z = [z for _b, _s, z in rep]
        stem_w, rule_w = got[2], got[3]

        stem_idx = leaf_idx = None
        stem_z = leaf_z = float("-inf")
        if stem_w in index:
            ek = entry_key(stem_w)
            ec, e_shard, touched = self._open(ek, cache)
            pieces.append(("verb-stem entry", e_shard))
            violations += [f"stem loaded shard {shard_index(p)} != {e_shard}"
                           for p in touched if shard_index(p) != e_shard]
            r = ec.decode(atom(ek), ENTRY_ROLES, self.cb_T, z_thr=0.0,
                          transposed=True)[0]
            stem_idx, stem_z = r[0], r[2]
        if rule_w in index:
            ek = entry_key(rule_w)
            ec, e_shard, touched = self._open(ek, cache)
            pieces.append(("rule entry", e_shard))
            violations += [f"rule loaded shard {shard_index(p)} != {e_shard}"
                           for p in touched if shard_index(p) != e_shard]
            r = ec.decode(atom(ek), RULE_ROLES, self.cb_T, z_thr=0.0,
                          transposed=True)[0]
            leaf_idx, leaf_z = r[0], r[2]

        files = [shard_path(self.seed, s) for _n, s in pieces]
        return {
            "got": got, "slot_z": slot_z,
            "stem_idx": stem_idx, "stem_z": stem_z,
            "leaf_idx": leaf_idx, "leaf_z": leaf_z,
            "k": len({s for _n, s in pieces}),
            "files_opened": len(set(files)),
            "loads": len(cache),
            "violations": violations,
        }


def classify(rec: dict, sd: dict, words: list, bar: float) -> str:
    """exact / refused / wrong at one z bar, from the raw record.

    Structural refusal is P0's: a slot, the stem cue or the rule cue that
    declines at this bar refuses the WHOLE sentence -- never a partial
    readout. A cue that accepts but returns a different word is also a
    refusal (nothing is emitted), which is P0 run 2's own rule.
    """
    if any(z < bar for z in rec["slot_z"]):
        return "refused"
    det_w, subj_w, stem_w, rule_w = rec["got"]
    if None in (det_w, subj_w, stem_w, rule_w):
        return "refused"
    if rec["stem_z"] < bar:
        return "refused"
    if rec["stem_idx"] is None or words[int(rec["stem_idx"])] != stem_w:
        return "refused"
    if rec["leaf_z"] < bar:
        return "refused"
    if rec["leaf_idx"] is None:
        return "refused"
    leaf = words[int(rec["leaf_idx"])]
    if not leaf.startswith(LEAF_PREFIX):
        return "refused"
    surface = [det_w, subj_w, stem_w + leaf[len(LEAF_PREFIX):]]
    truth = [sd["det"], sd["subj"], derived_word(sd["vstem"], sd["rule_i"])]
    return "exact" if surface == truth else "wrong"


def truth_surface(sd: dict) -> list[str]:
    return [sd["det"], sd["subj"],
            derived_word(sd["vstem"], sd["rule_i"])]


# ------------------------------------------------------------------------ run
def probe_seed(seed: int, sd_list: list[dict], rows: torch.Tensor,
               index: dict, words: list, cb_T: torch.Tensor) -> dict:
    """One full-population sweep of composed queries. Bars evaluated offline."""
    q = Querier(seed, cb_T)
    out = {"records": {}, "k_hist": Counter()}
    violations: list[str] = []
    times_by_k: dict[int, list[float]] = {k: [] for k in K_VALUES}
    loads_total = 0
    files_opened_total = 0

    for sd in sd_list:
        t0 = time.perf_counter()
        rec = q.raw(sd, rows, index, words)
        ms = (time.perf_counter() - t0) * 1000.0
        out["records"][sd["id"]] = rec
        out["k_hist"][rec["k"]] += 1
        times_by_k[rec["k"]].append(ms)
        loads_total += rec["loads"]
        files_opened_total += rec["files_opened"]
        violations += [f"sent {sd['id']}: {v}" for v in rec["violations"]]

    out["violations"] = violations
    out["loads_total"] = loads_total
    out["files_opened_total"] = files_opened_total
    out["times_by_k"] = {k: times_by_k[k] for k in K_VALUES}
    return out


def tally(sweep: dict, sd_list: list[dict], words: list, bar: float) -> dict:
    """exact/refused/wrong overall AND per k stratum, at one bar."""
    overall = {t: 0 for t in ("exact", "refused", "wrong")}
    by_k = {k: {t: 0 for t in ("exact", "refused", "wrong")} for k in K_VALUES}
    k_hist = Counter()
    for sd in sd_list:
        rec = sweep["records"][sd["id"]]
        v = classify(rec, sd, words, bar)
        overall[v] += 1
        by_k[rec["k"]][v] += 1
        k_hist[rec["k"]] += 1
    return {"overall": overall, "by_k": by_k,
            "strata_sizes": {k: k_hist[k] for k in K_VALUES}}


def provenance(sweep: dict, sd_list: list[dict], seed: int, cb_T: torch.Tensor,
               words: list) -> dict:
    """M1's test, per exact sentence: membership AND a direct clay cue.

    Each probe opens exactly one file -- the probed key's own shard -- so it
    is also a file-touch check, counted separately from the composed query
    (a provenance probe is not part of k).
    """
    q = Querier(seed, cb_T)
    wordset = set(words)
    present = stored = refused = probed = 0
    violations: list[str] = []
    for sd in sd_list:
        rec = sweep["records"][sd["id"]]
        if classify(rec, sd, words, Z_PRIMARY) != "exact":
            continue
        surface = truth_surface(sd)[2]
        present += 1
        if surface in wordset:
            stored += 1
        clay_p, s_shard, touched = q._open(entry_key(surface), {})
        got = clay_p.decode(atom(entry_key(surface)), ENTRY_ROLES, cb_T,
                            z_thr=Z_PRIMARY, transposed=True)[0][0]
        probed += 1
        refused += 1 if got is None else 0
        violations += [f"probe {surface} loaded shard {shard_index(p)} "
                       f"!= {s_shard}" for p in touched
                       if shard_index(p) != s_shard]
    return {"derived_present": present, "derived_stored": stored,
            "direct_cue_refused": refused, "probes": probed,
            "violations": violations}


def erase_entry(seed: int, name: str, rows: torch.Tensor,
                index: dict, before: dict) -> tuple[int, list[int]]:
    """Erase ONE dictionary entry from ITS shard, on disk. Returns
    (the shard, which shard files' bytes changed vs ``before``)."""
    key = entry_key(name)
    s = shard_of(key)
    path = shard_path(seed, s)
    c = Clay.load(path)
    c.erase(atom(key), ENTRY_ROLES, entry_write(name, rows, index))
    c.save(path)
    after = {i: file_digest(shard_path(seed, i)) for i in range(N_SHARDS)}
    changed = [i for i in range(N_SHARDS) if before[i] != after[i]]
    return s, changed


def write_entry(seed: int, name: str, rows: torch.Tensor,
                index: dict) -> int:
    """Exact inverse: re-write the entry to ITS shard. Returns the shard."""
    key = entry_key(name)
    s = shard_of(key)
    path = shard_path(seed, s)
    c = Clay.load(path)
    c.write(atom(key), ENTRY_ROLES, entry_write(name, rows, index))
    c.save(path)
    return s


def run(seed: int, smoke: bool) -> dict:
    words, index, rows, cb_T, stems, rules, leaves = vocabulary()
    n_sent = 12 if smoke else N_SENT
    sents = sentences(seed, stems, rules)[:n_sent]
    ensure_artifacts()

    layout = write_shards(seed, stems, rules, leaves, rows, index, sents)

    # dictionary self-check: every entry reads back exact, from its own shard.
    # A determiner/stem entry must return ITSELF; a rule entry must return
    # its own suffix-leaf row (M0's pairing) -- P0 run 2's check, verbatim.
    dict_checks = dict_exact = 0
    dict_violations = 0
    q = Querier(seed, cb_T)
    entry_expect = ([(n, ENTRY_ROLES, n) for n in list(DETS) + stems]
                    + [(r, RULE_ROLES, lf) for r, lf in zip(rules, leaves)])
    for nm, roles, expect in entry_expect:
        cache: dict[int, Clay] = {}
        shard_clay, s_shard, touched = q._open(entry_key(nm), cache)
        dict_violations += len([p for p in touched
                                if shard_index(p) != s_shard])
        rep = shard_clay.decode(atom(entry_key(nm)), roles, cb_T,
                                z_thr=Z_PRIMARY, transposed=True)[0]
        dict_checks += 1
        dict_exact += 1 if (rep[0] is not None
                            and words[int(rep[0])] == expect) else 0

    # (a)+(e): one full-population sweep, bars evaluated offline
    sweep = probe_seed(seed, sents, rows, index, words, cb_T)
    t_primary = tally(sweep, sents, words, Z_PRIMARY)
    t_diag = {str(z): tally(sweep, sents, words, z) for z in Z_DIAG}

    # (b): derived verbs present, never stored
    prov = provenance(sweep, sents, seed, cb_T, words)

    # (c): erase the target's verb-stem ENTRY from ITS shard.
    # Target = a sentence whose verb stem is unique in the population, so
    # the frozen "all other 149 stay exact" holds literally.
    stem_counts = Counter(s["vstem"] for s in sents)
    singletons = [s for s in sents if stem_counts[s["vstem"]] == 1]
    assert singletons, ("no sentence with a unique verb stem - the frozen "
                        "(c) clause cannot be satisfied by this population")
    target = singletons[0]
    t_stem = target["vstem"]
    pre_digests = {i: file_digest(shard_path(seed, i))
                   for i in range(N_SHARDS)}
    erase_shard, changed_files = erase_entry(seed, t_stem, rows, index,
                                             pre_digests)

    after = probe_seed(seed, sents, rows, index, words, cb_T)
    a_primary = tally(after, sents, words, Z_PRIMARY)
    refused_ids = sorted(s["id"] for s in sents
                         if classify(after["records"][s["id"]], s, words,
                                     Z_PRIMARY) == "refused")
    wrong_after = a_primary["overall"]["wrong"]
    one_file_only = changed_files == [erase_shard]
    erase_ok = (refused_ids == [target["id"]]
                and a_primary["overall"]["exact"] == n_sent - 1
                and wrong_after == 0 and one_file_only)

    # (d): restore the entry; that shard's digest bit-identical + all exact.
    # Checked against the PRE-ERASE digests, and against every shard, which
    # is the frozen clause plus the fact that no other file ever moved.
    restore_shard = write_entry(seed, t_stem, rows, index)
    restored_digests = {i: file_digest(shard_path(seed, i))
                        for i in range(N_SHARDS)}
    shard_digest_match = (restored_digests[erase_shard]
                          == pre_digests[erase_shard])
    digest_match = restored_digests == pre_digests
    restore = probe_seed(seed, sents, rows, index, words, cb_T)
    r_primary = tally(restore, sents, words, Z_PRIMARY)
    restore_ok = (shard_digest_match and digest_match
                  and restore_shard == erase_shard
                  and r_primary["overall"]["exact"] == n_sent)

    # file-touch totals across every phase (erase/restore setup loads are
    # counted separately -- they are maintenance, not composed queries)
    violations = (sweep["violations"] + after["violations"]
                  + restore["violations"] + prov["violations"])
    violations += [f"dict {i}" for i in range(dict_violations)]

    k_sizes = t_primary["strata_sizes"]
    empty_strata = [k for k, n in k_sizes.items() if n == 0]
    stratum_ok = all(t_primary["by_k"][k]["exact"] == k_sizes[k]
                     for k in K_VALUES if k_sizes[k] > 0)

    wrong = (t_primary["overall"]["wrong"] + a_primary["overall"]["wrong"]
             + r_primary["overall"]["wrong"])
    passed = (t_primary["overall"]["exact"] == n_sent and wrong == 0
              and stratum_ok
              and prov["derived_present"] == n_sent
              and prov["derived_stored"] == 0
              and prov["direct_cue_refused"] == n_sent
              and dict_exact == dict_checks
              and erase_ok and restore_ok
              and not violations
              and sweep["files_opened_total"] == sum(k * n for k, n
                                                     in k_sizes.items()))

    def med(ms):
        return round(statistics.median(ms), 2) if ms else None

    return {
        "seed": seed, "smoke": smoke, "n_sentences": n_sent,
        "layout": layout,
        "k_strata": k_sizes,
        "empty_strata": empty_strata,
        "k_of_first_10": [sweep["records"][sd["id"]]["k"]
                          for sd in sents[:10]],
        "shards_of_first_10": [shard_of(sent_key(sd["id"])) for sd in sents[:10]],
        "counts": t_primary["overall"],
        "by_k": t_primary["by_k"],
        "stratum_ok": stratum_ok,
        "provenance": {k: v for k, v in prov.items() if k != "violations"},
        "dictionary": {"entries_written": N_STEMS + len(DETS) + N_RULES,
                       "self_check": f"{dict_exact}/{dict_checks}",
                       "file_touch_violations": dict_violations},
        "min_z": round(min(min(sweep["records"][sd["id"]]["slot_z"])
                           for sd in sents), 3),
        "diagnostic_bars": {z: d["overall"] for z, d in t_diag.items()},
        "latency_ms_median_by_k": {k: med(sweep["times_by_k"][k])
                                   for k in K_VALUES},
        "latency_ms_median_all": med([t for ms in sweep["times_by_k"].values()
                                      for t in ms]),
        "loads": {"per_query_sum": sweep["loads_total"],
                  "distinct_files_per_query_sum":
                      sweep["files_opened_total"],
                  "expected_sum": sum(k * n for k, n in k_sizes.items()),
                  "violations": len(violations)},
        "erase": {"target_id": target["id"], "stem": t_stem,
                  "stem_unique_in_population": True,
                  "stem_use_count": stem_counts[t_stem],
                  "shard": erase_shard,
                  "files_changed": changed_files,
                  "bytes_changed_in_exactly_one_file": one_file_only,
                  "refused_ids": refused_ids,
                  "expected_refused_ids": [target["id"]],
                  "exact_after": a_primary["overall"]["exact"],
                  "wrong_after": wrong_after, "ok": erase_ok},
        "restore": {"shard": restore_shard,
                    "shard_digest_match": shard_digest_match,
                    "all_shard_digests_match": digest_match,
                    "exact_after": r_primary["overall"]["exact"],
                    "ok": restore_ok},
        "violations_sample": violations[:10],
        "wrong": wrong, "PASS": passed,
    }


def main() -> int:
    smoke = "--smoke" in sys.argv
    ensure_dirs()
    t0 = time.time()
    label = "P1 smoke" if smoke else "P1 cross-shard sentence production"
    print(f"== {label} ({N_SHARDS} shards, {N_SENT} sentences x "
          f"{N_SLOTS} slots, 3 pieces/query) ==", flush=True)
    seeds = (1,) if smoke else SEEDS
    per_seed = [run(seed, smoke) for seed in seeds]
    for r in per_seed:
        kk = r["k_strata"]
        ms = {k: r["latency_ms_median_by_k"][k] for k in K_VALUES}
        print(f"   seed {r['seed']}: exact {r['counts']['exact']}/"
              f"{r['n_sentences']} refused {r['counts']['refused']} "
              f"wrong {r['counts']['wrong']} | k {kk} "
              f"{'strata ok' if r['stratum_ok'] else 'STRATUM FAIL'} | "
              f"derived {r['provenance']['derived_present']}/"
              f"{r['n_sentences']} stored {r['provenance']['derived_stored']} "
              f"cue-refused {r['provenance']['direct_cue_refused']} | "
              f"dict {r['dictionary']['self_check']} | loads "
              f"{r['loads']['per_query_sum']} "
              f"(expected {r['loads']['expected_sum']}) | erase refused "
              f"{r['erase']['refused_ids']} files-changed "
              f"{r['erase']['files_changed']} "
              f"{'ok' if r['erase']['ok'] else 'BAD'} | restore "
              f"{'ok' if r['restore']['ok'] else 'BAD'} | ms by k "
              f"{ms} | violations {r['loads']['violations']} | "
              f"{'PASS' if r['PASS'] else 'FAIL'}", flush=True)

    overall = all(r["PASS"] for r in per_seed)
    elapsed = time.time() - t0
    result = {
        "gate": "P1", "namespace": "goal_gates",
        "question": "does a sentence whose pieces live on k different shard "
                    "files still read back exact in slot order with its verb "
                    "derived, refuse structurally on a forgotten ingredient, "
                    "and keep S0's one-file-per-piece law?",
        "bar": BAR_TEXT,
        "spec": "clay.md section 6.1 (P1 box) + derivation.md section 26 "
                "(design, frozen 2026-10-13 before any runner existed)",
        "date": "2026-10-14",
        "design": {"n_shards": N_SHARDS,
                   "shard_rule": "int(sha256(stored_key).hexdigest(), 16) "
                                 "% 16 -- S0/W0's exact rule applied to the "
                                 "piece's stored key",
                   "pieces_per_query": 3,
                   "k_definition": "distinct files one composed query must "
                                   "open (sentence shape, verb-stem entry, "
                                   "rule entry); the hash decides k",
                   "k_values": list(K_VALUES),
                   "n_sentences": N_SENT if not smoke
                   else per_seed[0]["n_sentences"],
                   "n_slots": N_SLOTS,
                   "z_verdict": Z_PRIMARY, "z_diag": list(Z_DIAG),
                   "one_raw_collection": True,
                   "latency": "reported per k, never barred (26.1)"},
        "disclosures": [
            "k strata are decided by the hash, not chosen; an empty stratum "
            "is reported as empty (26.1).",
            "the cache is per query, so every query re-reads its k files cold "
            "and per-k latency is a faithful cold measurement",
            "codebook is P0's 59 entries, carried verbatim; clay.md 5.3 "
            "item 8's >=64 guidance is inherited from P0, unchanged",
            "a cue that accepts but returns a different word is classified "
            "refused, not wrong -- P0 run 2's own rule (derivation 25.4), "
            "replicated byte-for-byte; nothing is emitted either way",
            "erase/restore maintenance loads are counted separately from "
            "composed queries and are not file-touch violations",
            "the pre-freeze diagnostic's linear-in-k ms are context only; "
            "P1's own per-k medians supersede them (26.2)"],
        "per_seed": per_seed,
        "totals": {
            "exact": sum(r["counts"]["exact"] for r in per_seed),
            "sentences": sum(r["n_sentences"] for r in per_seed),
            "wrong": sum(r["wrong"] for r in per_seed),
            "derived_present": sum(r["provenance"]["derived_present"]
                                   for r in per_seed),
            "derived_stored": sum(r["provenance"]["derived_stored"]
                                  for r in per_seed),
            "direct_cue_refused": sum(r["provenance"]["direct_cue_refused"]
                                      for r in per_seed),
            "dict_self_check": [r["dictionary"]["self_check"] for r in per_seed],
            "file_touch_violations": sum(r["loads"]["violations"]
                                         for r in per_seed),
            "loads": sum(r["loads"]["per_query_sum"] for r in per_seed),
            "latency_ms_median_by_k": {
                str(k): [r["latency_ms_median_by_k"][k] for r in per_seed]
                for k in K_VALUES}},
        "PASS": overall, "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }

    out_path = SMOKE_PATH if smoke else RESULT_PATH
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"]["P1"] = result
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    t = result["totals"]
    print(f"\nP1 {'PASS' if overall else 'FAIL'} - exact "
          f"{t['exact']}/{t['sentences']} derived present "
          f"{t['derived_present']}/{t['sentences']} stored "
          f"{t['derived_stored']} cue-refused {t['direct_cue_refused']} "
          f"wrong {t['wrong']} file-touch violations "
          f"{t['file_touch_violations']}")
    print(f"wrote {out_path}" + ("" if smoke else " and ledger goal_gates.P1")
          + f" in {elapsed:.1f}s")
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())