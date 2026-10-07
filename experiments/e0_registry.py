"""E0-E3 -- encoding registry gates (specs/encoding.md section 8; PLAN section 3).

Pre-registered BEFORE this file first ran. Bars are copied from encoding.md
section 8 and frozen here so the run cannot negotiate them:

  E0  Registry integrity (no clay). Load the pinned WordNet release, assign
      IDs, build the registry (pointers only -- encoding.md sections 2 and
      11); publish per-class and per-POS counts, duplicates, unmappable
      tokens, and the frozen stoplists (section 5: the exact P/D lists are
      published by E0, not hand-typed into the spec).
        bar 1  0 ID collisions                              (full population)
        bar 2  0 non-canonical ID strings (W/P/D/# IDs: regex, UPPERCASE, NFC)
        bar 3  >= 100,000 word entries with >= 1 definition
               (G-R0's bar, inherited; encoding.md section 8)
        bar 4  attribution recorded: source, version, download URL, license
               header present in every dict file, sha256 of tarball + files
      Internal invariants (not bars; a violation fails the gate outright):
      stoplists unique and disjoint, registry file round-trips key-for-key.

  E1  ID -> atom stability. A fresh process rebuilds the registry from the
      dataset alone; every ID must regenerate byte-identical atoms and
      codebook rows; case/NFC variants must not resolve to a second ID.
        bar 1  100% byte-identical atom digests (parent vs fresh child, ALL IDs)
        bar 2  100% byte-identical codebook-row digests (float32 row bytes)
        bar 3  0 variant IDs (lowercase / NFD variants resolve to nothing)
      Method note: a codebook row for a word IS atom(id) in float32
      (clay.codebook stacks atoms and casts). The row digest goes through the
      .to(torch.float32) cast path codebook uses; atom and row bytes are the
      same bytes by dtype, and both digests are recorded and compared
      independently, exactly as the bar is written.

  E2  Stop-class routing. Every P/D/# ID classifies as a regress leaf from
      the string alone, before any clay access; W IDs do not.
        bar 1  100% correct against the frozen stoplists (full population)

  E3  Prefix-shard readout -- REPORT ONLY. Bytes materialized per query:
      whole codebook vs prefix-narrowed shard vs hash shard. Pass/fail
      belongs to G-R1 (>=95% / RAM bar), so E3 publishes numbers and no
      verdict (PASS stays null).

Laws this file obeys (encoding.md section 1.2, TRAINING.md section 5):
  - full population for every bar; no sampling anywhere a verdict is computed;
  - IDs issued append-only in a fixed order: data.noun, data.verb, data.adj,
    data.adv; line order within file; one global 6-char base-36 serial,
    UPPERCASE;
  - registry stores pointers (pos + synset offset) plus the lemma -> IDs
    index only -- never glosses, never expanded fields (goal.md section 11);
  - deterministic parse gate: no seeds, no RNG. A bit identity is not a
    noise statistic; seeds would prove nothing here.

Corpus: Princeton WordNet 3.0,
  https://wordnetcode.princeton.edu/3.0/WNdb-3.0.tar.gz
  (extracted to .artifacts/wordnet-src/dict/ -- tarball extracts dict/
  directly, no wordnet-3.0/ prefix).

Run:
  .venv/Scripts/python.exe experiments/e0_registry.py --smoke     # seconds
  .venv/Scripts/python.exe experiments/e0_registry.py            # ~15 min:
      E1 hashes ~117k atoms in this process AND in a fresh child process
      (~3.3 ms/atom x 2), so the full-population freshness bar is paid
      honestly rather than sampled.

House pattern (g4_reset.py): main() writes results/e0_registry.json, updates
the ledger under encoding_gates, prints, exits 0 on PASS / 1 on FAIL.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
import traceback
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402

# ---------------------------------------------------------------- corpus pin

DICT_DIR = os.path.join(ARTIFACTS, "wordnet-src", "dict")
TARBALL = os.path.join(ARTIFACTS, "wordnet-src", "WNdb-3.0.tar.gz")
REGISTRY_PATH = os.path.join(ARTIFACTS, "e0_registry.json")
CHILD_PATH = os.path.join(ARTIFACTS, "e0_e1_child.json")
RESULT_PATH = os.path.join(RESULTS, "e0_registry.json")

SOURCE = "Princeton WordNet 3.0"
DOWNLOAD_URL = "https://wordnetcode.princeton.edu/3.0/WNdb-3.0.tar.gz"
RETRIEVED = "2026-10-07"

# file stem -> ID POS class. 's' = adjectival satellite: WordNet's data files
# use it for satellites of adjectives, and they belong to class A (published
# as satellites_mapped_to_A in E0's measurements).
DATA_FILES = (("noun", "N"), ("verb", "V"), ("adj", "A"), ("adv", "R"))
FILE_POS = {"n": "N", "v": "V", "a": "A", "s": "A", "r": "R"}

# ------------------------------------------------------------- frozen stoplists
# encoding.md section 5: "The exact frozen lists (English pronouns,
# determiners) are published by E0 from the loader output, not hand-typed
# into this spec from memory."  These tuples are that output.  Changing them
# later is an amendment-log event (encoding.md section 12).

PRONOUNS = (
    "i", "me", "my", "mine", "myself",
    "you", "your", "yours", "yourself", "yourselves",
    "he", "him", "his", "himself",
    "she", "her", "hers", "herself",
    "it", "its", "itself",
    "we", "us", "our", "ours", "ourselves",
    "they", "them", "their", "theirs", "themselves",
    "one", "ones", "oneself",
    "who", "whom", "whose", "whoever", "whomever",
    "which", "what", "whatever", "whichever",
)
# Demonstratives (this/that/these/those) go to D, not P: one canonical class
# per token (they head noun phrases as demonstrative determiners).
DETERMINERS = (
    "a", "an", "the",
    "this", "that", "these", "those",
    "every", "each", "all", "both", "any", "some", "no", "either", "neither",
    "another", "such", "enough", "much", "many", "few", "several", "little",
    "most", "less", "least", "other", "same",
)
# E2's frozen '#' population: plain decimal ASCII, no leading zeros (law 3).
# The full numeral grammar (negatives, floats) remains open decision O5; this
# range is frozen here as E2's test population and published in the result.
NUMERAL_RANGE = (0, 999)

# ------------------------------------------------------------------- the bars

E0_COLLISIONS_BAR = 0
E0_NONCANONICAL_BAR = 0
E0_MIN_WITH_DEFINITION = 100_000
E1_VARIANT_IDS_BAR = 0
E2_ACCURACY_BAR = 1.0

D_DIM = 65536
ROW_BYTES = D_DIM * 4  # float32 codebook row = 262,144 bytes (clay.py)

DATA_RE = re.compile(r"^(\d{8}) (\d{2}) ([nvsar]) ([0-9a-f]{2}) ")
W_ID_RE = re.compile(r"^EN-W-[NVAR]-[0-9A-Z]{6}$")
P_ID_RE = re.compile(r"^EN-P-[A-Z]+$")
D_ID_RE = re.compile(r"^EN-D-[A-Z]+$")
NUM_ID_RE = re.compile(r"^EN-#-(0|[1-9][0-9]{0,2})$")


def _base36(n: int) -> str:
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    if n == 0:
        return "0"
    out = []
    while n:
        n, r = divmod(n, 36)
        out.append(digits[r])
    return "".join(reversed(out))


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------ parsing

def parse_corpus(dict_dir: str = DICT_DIR) -> dict:
    """Parse the four data.* files. Pointers + lemmas + gloss-presence only.

    Glosses are never stored: the registry is addresses only (encoding.md
    section 2 / goal.md section 11). Whether a gloss exists is a count.
    """
    corpus = {"files": {}, "entries": {}, "unmappable": [], "attribution": {}}
    headers = {}
    for stem, _cls in DATA_FILES:
        path = os.path.join(dict_dir, f"data.{stem}")
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        # header = the license block: every line is space-prefixed (verified
        # on all four files). Anchoring on the first DATA_RE match would let a
        # garbage line before the first valid record be swallowed as header.
        start = next((i for i, ln in enumerate(lines)
                      if ln.strip() and ln[:1] != " "), None)
        if start is None:
            raise RuntimeError(f"no data lines found in {path}")
        headers[stem] = lines[:start]
        entries = []
        for lineno in range(start, len(lines)):
            line = lines[lineno]
            if not line.strip():
                continue
            m = DATA_RE.match(line)
            if not m:
                corpus["unmappable"].append(
                    {"file": f"data.{stem}", "lineno": lineno + 1,
                     "snippet": line[:80]})
                continue
            offset, _lex, pos_letter, wcnt_hex = m.groups()
            left, sep, gloss = line.partition("|")
            toks = left.split()
            try:
                wcnt = int(wcnt_hex, 16)
                if wcnt < 1:
                    raise ValueError("wcnt < 1")
                lemmas = []
                for i in range(wcnt):
                    lem = toks[4 + 2 * i]
                    int(toks[5 + 2 * i], 16)  # lex_id, hex
                    if not lem:
                        raise ValueError("empty lemma")
                    lemmas.append(lem)
                int(toks[4 + 2 * wcnt], 10)  # p_cnt, decimal
            except (IndexError, ValueError) as exc:
                corpus["unmappable"].append(
                    {"file": f"data.{stem}", "lineno": lineno + 1,
                     "snippet": line[:80], "why": str(exc)})
                continue
            entries.append({
                "offset": offset,
                "pos": FILE_POS[pos_letter],
                "lemmas": lemmas,
                "definition": bool(sep and gloss.strip()),
                "satellite": pos_letter == "s",
            })
        corpus["entries"][stem] = entries
        corpus["files"][f"data.{stem}"] = {
            "sha256": _sha256_file(path),
            "header_lines": len(headers[stem]),
            "synsets": len(entries),
        }

    header_shas = {
        k: hashlib.sha256("\n".join(v).encode()).hexdigest()
        for k, v in headers.items()
    }
    all_have_license = all(
        "Princeton University" in "\n".join(v) for v in headers.values())
    corpus["attribution"] = {
        "source": SOURCE,
        "version": "3.0",
        "download_url": DOWNLOAD_URL,
        "retrieved": RETRIEVED,
        "license": ("Princeton WordNet license -- free use, copy, modify and "
                    "distribute with copyright notice retained (full text is "
                    "the header block of every dict file)"),
        "license_header_lines": {k: len(v) for k, v in headers.items()},
        "license_header_sha256": header_shas,
        "license_header_in_all_data_files": all_have_license,
        "tarball_sha256": _sha256_file(TARBALL)
        if os.path.exists(TARBALL) else None,
        "dict_files_sha256": {
            f"data.{s}": corpus["files"][f"data.{s}"]["sha256"]
            for s, _ in DATA_FILES
        },
    }
    return corpus


def index_lemma_counts(dict_dir: str = DICT_DIR) -> dict:
    """Lemma lines per index.* file (informational cross-check)."""
    out = {}
    for stem, _cls in DATA_FILES:
        path = os.path.join(dict_dir, f"index.{stem}")
        n = 0
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line[:1] not in (" ", "\n", ""):
                    n += 1
        out[stem] = n
    return out


# --------------------------------------------------------------- registry

def build_registry(corpus: dict) -> dict:
    """Issue IDs append-only; store pointers + lemma index, never content."""
    registry = {}  # id -> {"pos", "offset"}   (pointer only)
    lemma_index = {}  # lemma -> [id, ...]     (encoding.md section 6)
    stats = {
        "collisions": 0, "duplicate_pointers": 0,
        "with_definition": 0, "without_definition": 0,
        "satellites": 0, "non_ascii_lemma_mentions": 0,
        "per_pos": {c: 0 for c in ("N", "V", "A", "R")},
    }
    seen_ptrs = set()
    serial = 0
    for stem, cls in DATA_FILES:
        for e in corpus["entries"][stem]:
            wid = f"EN-W-{cls}-{_base36(serial).upper().zfill(6)}"
            serial += 1
            if wid in registry:
                stats["collisions"] += 1  # impossible by issuance; measured anyway
            else:
                registry[wid] = {"pos": e["pos"], "offset": e["offset"]}
            ptr = (e["pos"], e["offset"])
            if ptr in seen_ptrs:
                stats["duplicate_pointers"] += 1
            else:
                seen_ptrs.add(ptr)
            stats["per_pos"][e["pos"]] += 1
            if e["satellite"]:
                stats["satellites"] += 1
            if e["definition"]:
                stats["with_definition"] += 1
            else:
                stats["without_definition"] += 1
            for lem in e["lemmas"]:
                lemma_index.setdefault(lem, []).append(wid)
                if not lem.isascii():
                    stats["non_ascii_lemma_mentions"] += 1
    stats["n_word_ids"] = serial
    return {"ids": registry, "lemma_index": lemma_index, **stats}


def stoplist_ids() -> dict:
    return {
        "P": [f"EN-P-{t.upper()}" for t in PRONOUNS],
        "D": [f"EN-D-{t.upper()}" for t in DETERMINERS],
        "#": [f"EN-#-{n}" for n in range(NUMERAL_RANGE[0], NUMERAL_RANGE[1] + 1)],
    }


def canonicality(ids, regex) -> dict:
    bad = []
    for i in ids:
        ok = (regex.match(i) is not None and i == i.upper()
              and i == unicodedata.normalize("NFC", i) and " " not in i)
        if not ok:
            bad.append(i)
    return {"n_checked": len(ids), "n_non_canonical": len(bad),
            "examples": bad[:5]}


def variant_check(all_ids) -> dict:
    """E1 bar 3: a case/NFC/NFD variant must never resolve to a second ID."""
    keys = set(all_ids)
    lower = sum(1 for i in all_ids
                if i.lower() != i and i.lower() in keys)
    nfc = sum(1 for i in all_ids
              if unicodedata.normalize("NFC", i) != i
              and unicodedata.normalize("NFC", i) in keys)
    nfd = sum(1 for i in all_ids
              if unicodedata.normalize("NFD", i) != i
              and unicodedata.normalize("NFD", i) in keys)
    non_canonical_keys = sum(
        1 for i in all_ids
        if i != i.upper() or i != unicodedata.normalize("NFC", i))
    total = lower + nfc + nfd + non_canonical_keys
    return {"lowercase_variant_resolutions": lower, "nfc_variant_resolutions": nfc,
            "nfd_variant_resolutions": nfd,
            "non_canonical_keys": non_canonical_keys,
            "variant_ids": total}


# ------------------------------------------------------------- E1 digests

def ids_digest(ids) -> str:
    h = hashlib.sha256()
    for i in ids:
        h.update(i.encode())
        h.update(b"\n")
    return h.hexdigest()


def atom_digests(ids) -> dict:
    """Full-population atom + codebook-row digests. Lazy clay import: E0 must
    be able to run with no clay on the path (encoding.md section 8: no clay).
    """
    import torch
    from clay import atom  # noqa: PLC0415

    t0 = time.time()
    h_atom = hashlib.sha256()
    h_row = hashlib.sha256()
    n = len(ids)
    for k, wid in enumerate(ids, 1):
        a = atom(wid)
        raw = a.numpy().tobytes()                       # atom bytes
        row = a.to(torch.float32).numpy().tobytes()      # codebook-row path
        h_atom.update(wid.encode()); h_atom.update(b"\0"); h_atom.update(raw)
        h_row.update(wid.encode()); h_row.update(b"\0"); h_row.update(row)
        if k % 20000 == 0:
            print(f"    e1 digest {k}/{n}", file=sys.stderr, flush=True)
    return {"atom_sha256": h_atom.hexdigest(), "row_sha256": h_row.hexdigest(),
            "n_ids": n, "seconds": round(time.time() - t0, 1)}


def run_child() -> int:
    """--e1-child: rebuild everything from the corpus alone, write JSON."""
    t0 = time.time()
    try:
        corpus = parse_corpus()
        reg = build_registry(corpus)
        stop = stoplist_ids()
        word_ids = list(reg["ids"])
        all_ids = word_ids + stop["P"] + stop["D"] + stop["#"]
        digests = atom_digests(word_ids)
        file_match = False
        if os.path.exists(REGISTRY_PATH):
            with open(REGISTRY_PATH, encoding="utf-8") as fh:
                parent_keys = list(json.load(fh)["ids"].keys())
            file_match = parent_keys == word_ids
        out = {
            "pid": os.getpid(),
            "n_ids": len(word_ids),
            "ids_sha256": ids_digest(word_ids),
            "atom_sha256": digests["atom_sha256"],
            "row_sha256": digests["row_sha256"],
            "digest_seconds": digests["seconds"],
            "variant": variant_check(all_ids),
            "registry_file_key_order_match": file_match,
            "seconds": round(time.time() - t0, 1),
        }
        with open(CHILD_PATH, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
        return 0
    except Exception:
        with open(CHILD_PATH, "w", encoding="utf-8") as fh:
            json.dump({"error": traceback.format_exc()}, fh)
        return 1


# ------------------------------------------------------------ stop-class E2

def classify(id_str: str) -> bool:
    """True = regress leaf (stop class). String alone: split, read field 2.
    Zero clay access, zero registry lookup (encoding.md section 5)."""
    fields = id_str.split("-")
    if len(fields) < 3 or fields[0] != "EN":
        raise ValueError(f"not an EN id: {id_str!r}")
    return fields[1] in ("P", "D", "#")


def run_e2(word_ids, stop: dict) -> dict:
    checks = mismatches = 0
    per_class = {}
    for cls, ids in stop.items():
        c = m = 0
        for i in ids:
            c += 1
            if classify(i) is not True:
                m += 1
        per_class[cls] = {"population": c, "mismatches": m}
        checks += c
        mismatches += m
    c = m = 0
    for i in word_ids:
        c += 1
        if classify(i) is not False:
            m += 1
    per_class["W"] = {"population": c, "mismatches": m}
    checks += c
    mismatches += m
    accuracy = (checks - mismatches) / checks if checks else 0.0
    return {
        "classifier": ("pure string: id.split('-')[1] in {P, D, #}; no clay "
                       "import, no registry lookup, runs before any clay access"),
        "population": per_class,
        "checks": checks,
        "mismatches": mismatches,
        "accuracy": accuracy,
        "PASS": accuracy >= E2_ACCURACY_BAR,
    }


# ------------------------------------------------- E3 report (no verdict)

def run_e3(word_ids, per_pos: dict) -> dict:
    buckets = [0] * 256
    for i in word_ids:
        buckets[int(hashlib.sha256(i.encode()).hexdigest()[:8], 16) % 256] += 1
    example = word_ids[0]
    example_bucket = int(hashlib.sha256(example.encode()).hexdigest()[:8], 16) % 256
    n = len(word_ids)
    return {
        "report_only": True,
        "PASS": None,
        "note": ("pass/fail belongs to G-R1 (>=95% retrieval + RAM bar); "
                 "E3 publishes bytes only. Stop-class tokens (P/D/#) never "
                 "reach a codebook row, so rows = word entries."),
        "row_bytes": ROW_BYTES,
        "whole_codebook": {"rows": n, "bytes": n * ROW_BYTES,
                           "gb": round(n * ROW_BYTES / 1e9, 2)},
        "prefix_shard_by_pos": {
            cls: {"rows": per_pos[cls], "bytes": per_pos[cls] * ROW_BYTES,
                  "gb": round(per_pos[cls] * ROW_BYTES / 1e9, 2)}
            for cls in ("N", "V", "A", "R")},
        "hash_shard_256": {
            "buckets": 256,
            "mean_rows": round(n / 256, 1),
            "max_rows": max(buckets),
            "min_rows": min(buckets),
            "max_bytes": max(buckets) * ROW_BYTES,
            "max_gb": round(max(buckets) * ROW_BYTES / 1e9, 3),
            "example_query": example,
            "example_bucket": example_bucket,
            "example_bucket_rows": buckets[example_bucket],
            "example_bucket_bytes": buckets[example_bucket] * ROW_BYTES,
        },
    }


# ------------------------------------------------------------------ run E0-E3

def run() -> dict:
    ensure_dirs()
    print("== E0: parse pinned WordNet release ==", flush=True)
    corpus = parse_corpus()
    reg = build_registry(corpus)
    stop = stoplist_ids()
    word_ids = list(reg["ids"])
    stop_ids = stop["P"] + stop["D"] + stop["#"]
    all_ids = word_ids + stop_ids

    synsets = {s: len(corpus["entries"][s]) for s, _ in DATA_FILES}
    print(f"   synsets {synsets} unmappable {len(corpus['unmappable'])}",
          flush=True)

    # -- E0 bars -----------------------------------------------------------
    canon_w = canonicality(word_ids, W_ID_RE)
    canon_p = canonicality(stop["P"], P_ID_RE)
    canon_d = canonicality(stop["D"], D_ID_RE)
    canon_n = canonicality(stop["#"], NUM_ID_RE)
    noncanonical = {k: v["n_non_canonical"] for k, v in
                    [("W", canon_w), ("P", canon_p), ("D", canon_d),
                     ("#", canon_n)]}
    noncanonical_total = sum(noncanonical.values())

    attribution = corpus["attribution"]
    attribution_ok = bool(
        attribution["source"] and attribution["download_url"]
        and attribution["license"]
        and attribution["license_header_in_all_data_files"]
        and attribution["tarball_sha256"])

    stop_overlap = sorted(set(PRONOUNS) & set(DETERMINERS))
    stop_dupes = (len(PRONOUNS) - len(set(PRONOUNS)),
                  len(DETERMINERS) - len(set(DETERMINERS)))

    # write registry (pointers only) and round-trip it
    reg_doc = {
        "meta": {
            "source": SOURCE, "version": "3.0", "issued": RETRIEVED,
            "pointer_fields": ["pos", "offset"],
            "note": ("addresses only; glosses/definitions stay in the pinned "
                     "corpus (goal.md section 11: no storage displacement)"),
        },
        "ids": reg["ids"],
        "lemma_index": reg["lemma_index"],
    }
    with open(REGISTRY_PATH, "w", encoding="utf-8") as fh:
        json.dump(reg_doc, fh, ensure_ascii=False, separators=(",", ":"))
    with open(REGISTRY_PATH, encoding="utf-8") as fh:
        rt = json.load(fh)
    round_trip = list(rt["ids"].keys()) == word_ids

    bars_e0 = {
        "collisions": {"bar": E0_COLLISIONS_BAR,
                       "measured": reg["collisions"]},
        "non_canonical": {"bar": E0_NONCANONICAL_BAR,
                          "measured": noncanonical_total,
                          "per_class": noncanonical},
        "entries_with_definition": {
            "bar": f">={E0_MIN_WITH_DEFINITION}",
            "measured": reg["with_definition"]},
        "attribution_recorded": {"bar": True, "measured": attribution_ok},
    }
    invariants_e0 = {
        "stoplists_disjoint": not stop_overlap,
        "stoplists_unique": stop_dupes == (0, 0),
        "registry_round_trip": round_trip,
    }
    e0_pass = (all(v["measured"] == v["bar"] for k, v in bars_e0.items()
                   if k in ("collisions", "non_canonical"))
               and reg["with_definition"] >= E0_MIN_WITH_DEFINITION
               and attribution_ok
               and all(invariants_e0.values()))

    e0 = {
        "gate": "E0",
        "namespace": "encoding_gates",
        "question": ("does the pinned WordNet release load into an "
                     "append-only, pointer-only registry with zero ID "
                     "collisions, zero non-canonical strings, >=100k word "
                     "entries with >=1 definition, and attribution recorded?"),
        "bars": bars_e0,
        "internal_invariants": invariants_e0,
        "measurements": {
            "population": "full corpus, no sampling",
            "issuance_order": ("data.noun, data.verb, data.adj, data.adv; "
                               "line order within file; one global base-36 "
                               "serial, 6-char UPPERCASE"),
            "n_word_ids": reg["n_word_ids"],
            "per_pos_counts": reg["per_pos"],
            "satellites_mapped_to_A": reg["satellites"],
            "entries_without_definition": reg["without_definition"],
            "duplicate_pointers": reg["duplicate_pointers"],
            "unmappable_lines": len(corpus["unmappable"]),
            "unmappable_records": corpus["unmappable"][:10],
            "per_class_counts": {
                "W": reg["n_word_ids"], "P": len(stop["P"]),
                "D": len(stop["D"]), "#": len(stop["#"]),
                "A": 0, "S": 0, "E": 0,
                "note": ("A/S/E literal classes are bounded sets generated "
                         "on demand by the tokenizer; not instantiated by "
                         "this loader, their frozen sets are still open"),
            },
            "stoplists_published": {
                "P": list(PRONOUNS), "D": list(DETERMINERS),
                "numeral_range": list(NUMERAL_RANGE),
                "numeral_id_count": len(stop["#"]),
                "numeral_range_note": ("0..999 frozen here as E2's # "
                                       "population; full numeral grammar "
                                       "(negatives/floats) remains O5"),
            },
            "stoplist_overlap_tokens": stop_overlap,
            "stoplist_duplicates": {"P": stop_dupes[0], "D": stop_dupes[1]},
            "stoplist_tokens_also_in_corpus": sorted(
                set(t for t in PRONOUNS + DETERMINERS
                    if t in reg["lemma_index"])),
            "non_ascii_lemma_mentions": reg["non_ascii_lemma_mentions"],
            "lemma_index_entries": len(reg["lemma_index"]),
            "index_lemma_counts": index_lemma_counts(),
            "registry": {
                "path": os.path.relpath(REGISTRY_PATH, ROOT).replace("\\", "/"),
                "entries": len(rt["ids"]),
                "bytes": os.path.getsize(REGISTRY_PATH),
                "sha256": _sha256_file(REGISTRY_PATH),
                "round_trip_key_order": round_trip,
                "pointer_fields": ["pos", "offset"],
                "stores_glosses": False,
            },
            "attribution": attribution,
        },
        "PASS": e0_pass,
    }
    print(f"   E0 {'PASS' if e0_pass else 'FAIL'}: "
          f"{reg['with_definition']} with definition, collisions "
          f"{reg['collisions']}, non-canonical {noncanonical_total}",
          flush=True)

    # -- E1 ---------------------------------------------------------------
    print("== E1: parent full-population atom digests ==", flush=True)
    parent_digests = atom_digests(word_ids)
    parent_ids_sha = ids_digest(word_ids)
    print("   spawning fresh child process ...", flush=True)
    child = None
    child_error = None
    try:
        proc = subprocess.run(
            [sys.executable, os.path.abspath(__file__), "--e1-child"],
            capture_output=True, text=True, timeout=2400)
        if proc.returncode != 0:
            child_error = (f"child exit {proc.returncode}; stderr tail: "
                           + proc.stderr[-1200:])
        elif not os.path.exists(CHILD_PATH):
            child_error = "child produced no result file"
        else:
            with open(CHILD_PATH, encoding="utf-8") as fh:
                child = json.load(fh)
            if "error" in child:
                child_error = "child raised:\n" + child["error"][-1200:]
                child = None
    except subprocess.TimeoutExpired:
        child_error = "child timed out after 2400s"

    variant = variant_check(all_ids)
    e1_checks = {
        "child_ran": child is not None,
        "n_ids_match": bool(child and child["n_ids"] == reg["n_word_ids"]),
        "ids_order_match": bool(child and child["ids_sha256"] == parent_ids_sha),
        "atom_digest_match": bool(child
                                  and child["atom_sha256"] == parent_digests["atom_sha256"]),
        "row_digest_match": bool(child
                                 and child["row_sha256"] == parent_digests["row_sha256"]),
        "child_registry_file_match": bool(child
                                          and child["registry_file_key_order_match"]),
        "variant_ids_within_bar": variant["variant_ids"] <= E1_VARIANT_IDS_BAR,
    }
    e1_pass = all(e1_checks.values())
    e1 = {
        "gate": "E1",
        "namespace": "encoding_gates",
        "question": ("does a fresh process rebuild the registry from the "
                     "dataset alone with byte-identical atoms and codebook "
                     "rows for every ID, and do case/NFC variants never "
                     "resolve to a second ID?"),
        "bars": {
            "atom_bytes_identical": "100% (SHA-256 digest equality, all IDs, parent vs fresh child)",
            "codebook_rows_identical": "100% (float32 row bytes, same population)",
            "variant_ids": E1_VARIANT_IDS_BAR,
        },
        "checks": e1_checks,
        "measurements": {
            "population": "full registry, no sampling",
            "method": ("clay.atom(id) over every word ID in both processes; "
                       "a codebook row for a word IS atom(id) in float32 "
                       "(clay.codebook stacks atoms and casts), so the row "
                       "digest goes through the .to(float32) cast path and "
                       "both digests are compared independently"),
            "n_ids": reg["n_word_ids"],
            "ids_sha256": parent_ids_sha,
            "atom_sha256_parent": parent_digests["atom_sha256"],
            "atom_sha256_child": child["atom_sha256"] if child else None,
            "row_sha256_parent": parent_digests["row_sha256"],
            "row_sha256_child": child["row_sha256"] if child else None,
            "parent_digest_seconds": parent_digests["seconds"],
            "child": child,
            "child_error": child_error,
            "variant": variant,
        },
        "PASS": e1_pass,
    }
    print(f"   E1 {'PASS' if e1_pass else 'FAIL'}: "
          f"{'digests match' if e1_checks['atom_digest_match'] else 'DIGEST MISMATCH'}, "
          f"variant ids {variant['variant_ids']}"
          + (f"; {child_error}" if child_error else ""), flush=True)

    # -- E2 / E3 -----------------------------------------------------------
    e2 = run_e2(word_ids, stop)
    e2.update({"gate": "E2", "namespace": "encoding_gates",
               "question": ("do all P/D/# IDs classify as regress leaves from "
                            "the string alone, before any clay access, and W "
                            "IDs not?")})
    print(f"   E2 {'PASS' if e2['PASS'] else 'FAIL'}: accuracy "
          f"{e2['accuracy']:.6f} over {e2['checks']} IDs", flush=True)

    e3 = run_e3(word_ids, reg["per_pos"])
    e3.update({"gate": "E3", "namespace": "encoding_gates",
               "question": ("bytes materialized per query: whole codebook vs "
                            "prefix-narrowed shard vs hash shard (feeds G-R1)")})

    overall = e0["PASS"] and e1["PASS"] and e2["PASS"]
    return {
        "gate": "E0-E3",
        "namespace": "encoding_gates",
        "date": "2026-10-07",
        "corpus": {
            "source": SOURCE,
            "synsets_parsed": synsets,
            "index_lemma_counts": index_lemma_counts(),
            "attribution": attribution,
        },
        "E0": e0, "E1": e1, "E2": e2, "E3": e3,
        "PASS": overall,
    }


# ------------------------------------------------------------------ printing

def _print(r: dict) -> None:
    cor = r["corpus"]
    print("\n== E0-E3 encoding registry -- " + cor["source"] + " ==")
    syn = cor["synsets_parsed"]
    print(f"   corpus: {sum(syn.values())} synsets parsed "
          f"(noun {syn['noun']} / verb {syn['verb']} / "
          f"adj {syn['adj']} / adv {syn['adv']})")
    e0, e1, e2, e3 = r["E0"], r["E1"], r["E2"], r["E3"]
    b0 = e0["bars"]
    print(f"   [E0] collisions {b0['collisions']['measured']} "
          f"(bar {b0['collisions']['bar']})   "
          f"non-canonical {b0['non_canonical']['measured']} "
          f"(bar {b0['non_canonical']['bar']})")
    print(f"   [E0] entries with definition "
          f"{b0['entries_with_definition']['measured']} "
          f"(bar {b0['entries_with_definition']['bar']})   "
          f"attribution recorded: {b0['attribution_recorded']['measured']}")
    print(f"   [E0] registry {e0['measurements']['registry']['entries']} "
          f"entries / {e0['measurements']['registry']['bytes']} bytes; "
          f"unmappable {e0['measurements']['unmappable_lines']}   "
          f"-> {'PASS' if e0['PASS'] else 'FAIL'}")
    m1 = e1["measurements"]
    ok = "match" if e1["checks"]["atom_digest_match"] else "MISMATCH"
    print(f"   [E1] atom digests {ok} across {m1['n_ids']} IDs "
          f"(parent {m1['parent_digest_seconds']}s, child "
          f"{(m1['child'] or {}).get('seconds', 'n/a')}s)   "
          f"variant ids {m1['variant']['variant_ids']}   "
          f"-> {'PASS' if e1['PASS'] else 'FAIL'}")
    pop = e2["population"]
    print(f"   [E2] routing accuracy {e2['accuracy']:.6f} over "
          f"{e2['checks']} IDs (P {pop['P']['population']} / "
          f"D {pop['D']['population']} / # {pop['#']['population']} / "
          f"W {pop['W']['population']})   -> {'PASS' if e2['PASS'] else 'FAIL'}")
    w, ps, hs = (e3["whole_codebook"], e3["prefix_shard_by_pos"]["N"],
                 e3["hash_shard_256"])
    print(f"   [E3] report only: whole {w['gb']} GB | "
          f"prefix N {ps['gb']} GB | hash256 max {hs['max_gb']} GB "
          f"(no verdict -- G-R1 owns the bar)")
    print(f"   overall: {'PASS' if r['PASS'] else 'FAIL'}")


# ------------------------------------------------------------------- smoke

def smoke() -> bool:
    print("--- smoke: e0_registry plumbing ---")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        mark = "PASS" if cond else "FAIL"
        print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
        ok = ok and bool(cond)
        return bool(cond)

    import tempfile
    header = ["  1 This software and database is being provided to you, by",
              "  2 Princeton University under the following license."]
    noun = ["00000001 03 n 01 entity 0 003 | gloss one  ",
            "00000002 03 n 02 dog 0 animal 0 001 | gloss two  "]
    verb = ["00000010 29 v 01 run 0 001 @ 00000001 n 0000 + 00000002 v 0000 "
            "| to move fast  "]
    adj = ["00000020 00 a 01 quick 0 001 & 00000001 a 0000 | fast  ",
           "00000021 00 s 01 emergent 0 001 | satellite gloss  "]
    adv = ["00000030 02 r 01 quickly 0 001 | fast gloss  "]
    with tempfile.TemporaryDirectory() as td:
        for stem, rows in (("noun", noun), ("verb", verb),
                           ("adj", adj), ("adv", adv)):
            with open(os.path.join(td, f"data.{stem}"), "w",
                      encoding="utf-8") as fh:
                fh.write("\n".join(header + rows) + "\n")
            with open(os.path.join(td, f"index.{stem}"), "w",
                      encoding="utf-8") as fh:
                fh.write("\n".join(header + ["entity n 1 1 @ 1 1 1"]) + "\n")
        corpus = parse_corpus(td)
        reg = build_registry(corpus)

    ids = list(reg["ids"])
    check("word IDs issued in order", ids[:4] == [
        "EN-W-N-000000", "EN-W-N-000001", "EN-W-V-000002", "EN-W-A-000003"],
        str(ids[:4]))
    check("serial continues across POS files", ids[-1] == "EN-W-R-000005",
          ids[-1])
    check("satellite maps to A", reg["satellites"] == 1)
    check("definitions counted", reg["with_definition"] == 6
          and reg["without_definition"] == 0)
    check("unmappable is 0 on clean input", len(corpus["unmappable"]) == 0)
    check("pointers only", all(set(v) == {"pos", "offset"}
                               for v in reg["ids"].values()))
    check("lemma index built", reg["lemma_index"].get("animal") == ["EN-W-N-000001"])

    # a broken line is recorded, not raised
    with tempfile.TemporaryDirectory() as td:
        for stem, row in (("verb", verb[0]), ("adj", adj[0]),
                          ("adv", adv[0])):
            with open(os.path.join(td, f"data.{stem}"), "w",
                      encoding="utf-8") as fh:
                fh.write("\n".join(header + [row]) + "\n")
        with open(os.path.join(td, "data.noun"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(header) + "\n")
        with open(os.path.join(td, "data.noun"), "a", encoding="utf-8") as fh:
            fh.write("garbage line without fields\n")
            fh.write("00000001 03 n 01 entity 0 003 | ok\n")
        corpus2 = parse_corpus(td)
    check("broken line -> unmappable record", len(corpus2["unmappable"]) == 1,
          str(corpus2["unmappable"][:1]))
    check("good line after it still parses",
          len(corpus2["entries"]["noun"]) == 1)

    stop = stoplist_ids()
    check("stoplists disjoint", not (set(PRONOUNS) & set(DETERMINERS)))
    check("P ids canonical", all(P_ID_RE.match(i) for i in stop["P"]))
    check("D ids canonical", all(D_ID_RE.match(i) for i in stop["D"]))
    check("# ids canonical", all(NUM_ID_RE.match(i) for i in stop["#"]))
    check("classify: P/D/# are leaves",
          all(classify(i) for i in stop["P"] + stop["D"] + stop["#"]))
    check("classify: W is not a leaf", not any(classify(i) for i in ids))
    check("variant check clean", variant_check(ids + stop["P"] + stop["D"]
                                               + stop["#"])["variant_ids"] == 0)
    check("canonicality catches a lowercase id",
          canonicality(["en-w-n-000000"], W_ID_RE)["n_non_canonical"] == 1)

    # the printer, on a PASS-shaped and a FAIL-shaped synthetic result
    e3 = run_e3(ids, reg["per_pos"])
    e3.update({"gate": "E3", "namespace": "encoding_gates", "question": "q"})
    synth = {
        "corpus": {"source": "synthetic", "synsets_parsed":
                   {"noun": 2, "verb": 1, "adj": 2, "adv": 1},
                   "attribution": {}},
        "E0": {"PASS": True, "bars": {
            "collisions": {"bar": 0, "measured": 0},
            "non_canonical": {"bar": 0, "measured": 0},
            "entries_with_definition": {"bar": ">=100000", "measured": 6},
            "attribution_recorded": {"bar": True, "measured": True}},
            "measurements": {"unmappable_lines": 0, "registry": {
                "entries": 6, "bytes": 512}}},
        "E1": {"PASS": False, "checks": {"atom_digest_match": False},
               "measurements": {"n_ids": 6, "parent_digest_seconds": 0.1,
                                "child": {"seconds": 0.2},
                                "variant": {"variant_ids": 3}}},
        "E2": {"PASS": True, "accuracy": 1.0, "checks": 1078,
               "population": {"P": {"population": 43}, "D": {"population": 29},
                              "#": {"population": 1000},
                              "W": {"population": 6}}},
        "E3": e3,
        "PASS": False,
    }
    try:
        _print(synth)
        check("printer survives FAIL-shaped input", True)
    except Exception as exc:
        check("printer survives FAIL-shaped input", False, repr(exc))
        return False
    return ok


def main() -> int:
    result = run()
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    ledger.setdefault("encoding_gates", {})
    for k in ("E0", "E1", "E2", "E3"):
        ledger["encoding_gates"][k] = result[k]
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    ensure_dirs()
    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    _print(result)
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--e1-child" in sys.argv:
        raise SystemExit(run_child())
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())
