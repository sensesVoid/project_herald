"""G-R0 -- dictionary data integrity, no clay (TRAINING.md section 4).

Pre-registered BEFORE this runner exists. Bars copied from TRAINING.md
section 4 and frozen here:

  Pass: >= 100,000 words with >= 1 definition; edge count published;
        attribution recorded.  "This gate can fail on data alone and that
        is fine."

  Verify (published counts, ANDed in as structural invariants -- by
  construction they cannot fail unless the loader is broken, so a failure
  is a loader bug, not a data finding):
        - 0 duplicate entry keys (pos, synset_offset)
        - 0 unmappable corpus lines
        - regenerated IDs byte-equal to E0's published registry keys,
          in issuance order (cross-check against .artifacts/e0_registry.json)

Scope decisions frozen with the bars (each is a published measurement, not
a silent choice):

  word    = one sense-level W ID, exactly as E0 issued it (encoding.md
            section 6, O1 default: *bank* financial and *bank* river are
            two words, two definitions, two future codebook slots).
  source  = pinned WordNet 3.0.  TRAINING.md section 4 still says
            "CC BY-SA attribution" because it predates the section 1
            amendment swapping the source; this runner applies that
            amendment and records Princeton WordNet attribution instead
            (license header of every dict file, tarball + dict sha256).
  edges   = definition-token edges: for word w with gloss g, each
            normalized token t of g that resolves to >= 1 W ID through
            the E0 lemma index is an edge w --t--> {sense IDs of t}.
            Published counts: tokens total, resolved edges, expanded
            (word, sense) pairs, stop-class tokens (P/D/#, frozen lists
            from E0), unresolved OOV tokens (top offenders listed).
  verify  "every word with a definition is reachable as an edge target" is
            published both ways: words with >= 1 outgoing resolved edge,
            and words whose lemma is used as a token by >= 1 definition
            (in-degree >= 1).  Neither direction is a pass/fail bar --
            TRAINING.md section 4 lists it under "verify", and its pass
            line names only the three bars above.  A word nobody ever
            cites is a data fact (published), not a loader failure.

Deterministic parse gate: no seeds, no RNG, full population (TRAINING.md
section 5).  Glosses live in RAM here and are written nowhere -- the
registry stays pointers only (goal.md section 11); the corpus holds text.

Run:
  .venv/Scripts/python.exe experiments/gr0_dictionary.py --smoke   # seconds
  .venv/Scripts/python.exe experiments/gr0_dictionary.py           # ~1 min

House pattern: main() writes results/gr0_dictionary.json, updates the
ledger under goal_gates.G-R0, prints, exits 0 on PASS / 1 on FAIL.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402

# E0 owns the corpus pin, the parser constants, and the frozen stoplists;
# re-issuing IDs any other way would let the two gates drift apart.
from e0_registry import (  # noqa: E402
    DATA_FILES,
    DATA_RE,
    DETERMINERS,
    DICT_DIR,
    FILE_POS,
    PRONOUNS,
    REGISTRY_PATH,
    parse_corpus,
)

# ------------------------------------------------------------------- the bars

MIN_WORDS_WITH_DEFINITION = 100_000
EDGES_MUST_BE_PUBLISHED = True  # measured as edges_resolved > 0
ATTRIBUTION_REQUIRED = True     # measured from parse_corpus's attribution

TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:[-'’][A-Za-z0-9]+)*")
POSSESSIVE_RE = re.compile(r"['’]s$")


def _base36(n: int) -> str:
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    if n == 0:
        return "0"
    out = []
    while n:
        n, r = divmod(n, 36)
        out.append(digits[r])
    return "".join(reversed(out))


def load_definitions(dict_dir: str = DICT_DIR) -> dict:
    """One pass over data.*: re-issue IDs exactly as E0 did, keep glosses.

    Glosses are generator-side text held in RAM for this run only; they are
    never written to the registry (goal.md section 11).
    """
    out = {"defs": {}, "unmappable": [], "duplicate_entry_keys": 0,
           "empty_gloss": 0}
    seen_ptrs = set()
    serial = 0
    for stem, cls in DATA_FILES:
        path = os.path.join(dict_dir, f"data.{stem}")
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        start = next((i for i, ln in enumerate(lines)
                      if ln.strip() and ln[:1] != " "), None)
        if start is None:
            raise RuntimeError(f"no data lines found in {path}")
        for lineno in range(start, len(lines)):
            line = lines[lineno]
            if not line.strip():
                continue
            m = DATA_RE.match(line)
            if not m:
                out["unmappable"].append(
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
                lemmas = [toks[4 + 2 * i] for i in range(wcnt)]
                for i in range(wcnt):
                    int(toks[5 + 2 * i], 16)  # lex_id, hex
                int(toks[4 + 2 * wcnt], 10)   # p_cnt, decimal
            except (IndexError, ValueError) as exc:
                out["unmappable"].append(
                    {"file": f"data.{stem}", "lineno": lineno + 1,
                     "snippet": line[:80], "why": str(exc)})
                continue
            ptr = (FILE_POS[pos_letter], offset)
            if ptr in seen_ptrs:
                out["duplicate_entry_keys"] += 1
            else:
                seen_ptrs.add(ptr)
            wid = f"EN-W-{cls}-{_base36(serial).upper().zfill(6)}"
            serial += 1
            text = gloss.strip() if sep else ""
            if not text:
                out["empty_gloss"] += 1
            out["defs"][wid] = {"lemmas": lemmas, "gloss": text}
    return out


def resolve_token(tok: str, lemma_index: dict):
    """(tier, targets): first tier that hits the E0 lemma index wins.

    Tiers are ordered and published -- exact, lower, hyphen->underscore
    (WordNet multiword form), possessive strip.  Miss returns (None, []).
    """
    low = tok.lower()
    for name, cand in (("exact", tok),
                       ("lower", low),
                       ("hyphen_to_underscore", low.replace("-", "_")),
                       ("possessive_strip", POSSESSIVE_RE.sub("", low))):
        if cand and cand in lemma_index:
            return name, lemma_index[cand], cand
    return None, [], None


def walk_definitions(defs: dict, lemma_index: dict) -> dict:
    """Definition-token edges + every count G-R0 must publish."""
    stats = {
        "words_total": len(defs),
        "words_with_definition": 0,
        "tokens_total": 0,
        "edges_resolved": 0,
        "edge_pairs_expanded": 0,
        "tokens_stop_class": 0,
        "tokens_unresolved_oov": 0,
        "tokens_by_tier": {"exact": 0, "lower": 0, "hyphen_to_underscore": 0,
                           "possessive_strip": 0},
        "words_with_outgoing_edge": 0,
        "used_lemmas": set(),
        "oov": {},
        "per_pos": {},
        "lengths": [],
    }
    stop_p = set(PRONOUNS)
    stop_d = set(DETERMINERS)
    for wid, entry in defs.items():
        pos = wid.split("-")[2]
        row = stats["per_pos"].setdefault(
            pos, {"words": 0, "with_definition": 0, "edges": 0, "tokens": 0})
        row["words"] += 1
        gloss = entry["gloss"]
        if not gloss:
            continue
        stats["words_with_definition"] += 1
        row["with_definition"] += 1
        toks = TOKEN_RE.findall(gloss)
        stats["tokens_total"] += len(toks)
        row["tokens"] += len(toks)
        stats["lengths"].append(len(toks))
        out_edges = 0
        for tok in toks:
            low = tok.lower()
            if low in stop_p or low in stop_d or tok.isdigit():
                stats["tokens_stop_class"] += 1
                continue
            tier, targets, used = resolve_token(tok, lemma_index)
            if targets:
                stats["edges_resolved"] += 1
                stats["edge_pairs_expanded"] += len(targets)
                stats["tokens_by_tier"][tier] += 1
                stats["used_lemmas"].add(used)
                row["edges"] += 1
                out_edges += 1
            else:
                stats["tokens_unresolved_oov"] += 1
                stats["oov"][low] = stats["oov"].get(low, 0) + 1
        if out_edges:
            stats["words_with_outgoing_edge"] += 1
    return stats


def run() -> dict:
    ensure_dirs()
    t0 = time.time()
    print("== G-R0: load pinned WordNet definitions ==", flush=True)

    corpus = parse_corpus()          # attribution + independent structural pass
    loaded = load_definitions()      # glosses + independent ID issuance
    with open(REGISTRY_PATH, encoding="utf-8") as fh:
        e0_reg = json.load(fh)
    reg_keys = list(e0_reg["ids"].keys())
    lemma_index = e0_reg["lemma_index"]

    crosscheck_ids = list(loaded["defs"].keys()) == reg_keys
    w = walk_definitions(loaded["defs"], lemma_index)

    # in-degree: defined words whose own lemma is cited by >= 1 definition
    word_lemmas = {wid: e["lemmas"] for wid, e in loaded["defs"].items()}
    reachable = sum(
        1 for wid, lemmas in word_lemmas.items()
        if any(l.lower() in w["used_lemmas"] or l in w["used_lemmas"]
               for l in lemmas))

    attribution = corpus["attribution"]
    attribution_ok = bool(
        attribution["source"] and attribution["download_url"]
        and attribution["license"]
        and attribution["license_header_in_all_data_files"]
        and attribution["tarball_sha256"])
    edges_ok = w["edges_resolved"] > 0

    bars = {
        "words_with_definition": {"bar": f">={MIN_WORDS_WITH_DEFINITION}",
                                  "measured": w["words_with_definition"]},
        "edge_count_published": {"bar": EDGES_MUST_BE_PUBLISHED,
                                 "measured": edges_ok,
                                 "edges_resolved": w["edges_resolved"],
                                 "edge_pairs_expanded":
                                     w["edge_pairs_expanded"]},
        "attribution_recorded": {"bar": ATTRIBUTION_REQUIRED,
                                 "measured": attribution_ok},
    }
    verify = {
        "duplicate_entry_keys": {"bar": 0,
                                 "measured": loaded["duplicate_entry_keys"]},
        "unmappable_lines": {"bar": 0, "measured": len(loaded["unmappable"])},
        "ids_match_e0_registry": {"bar": True, "measured": crosscheck_ids},
    }
    bars_ok = (w["words_with_definition"] >= MIN_WORDS_WITH_DEFINITION
               and edges_ok and attribution_ok)
    verify_ok = all(v["measured"] == v["bar"] for v in verify.values())
    passed = bars_ok and verify_ok

    top_oov = sorted(w["oov"].items(), key=lambda kv: -kv[1])[:15]
    n = w["words_with_definition"]
    result = {
        "gate": "G-R0",
        "namespace": "goal_gates",
        "date": "2026-10-07",
        "question": ("does the pinned WordNet dictionary load into a word set "
                     "with definitions, published edge counts, and recorded "
                     "attribution?"),
        "bars": bars,
        "verify": verify,
        "measurements": {
            "population": "full corpus, no sampling",
            "word_unit": ("one sense-level W ID (encoding.md section 6, O1 "
                          "default); headword + POS + synset = one entry"),
            "edge_definition": ("word w --token t--> sense IDs of t; each "
                                "gloss token that resolves through E0's "
                                "lemma index counts one edge; expanded "
                                "pairs count every target sense. The lemma "
                                "index is POS-agnostic (encoding.md 6: "
                                "lemma -> [IDs]), so one token can resolve "
                                "across POS -- target-sense filtering is a "
                                "regress/role decision for G-R1+"),
            "words_total": w["words_total"],
            "words_without_definition": w["words_total"] - n,
            "empty_gloss_lines": loaded["empty_gloss"],
            "per_pos": w["per_pos"],
            "mean_definition_length_tokens": round(sum(w["lengths"]) / n, 2)
            if n else 0,
            "tokens_total": w["tokens_total"],
            "tokens_by_resolution_tier": w["tokens_by_tier"],
            "tokens_stop_class": w["tokens_stop_class"],
            "tokens_unresolved_oov": w["tokens_unresolved_oov"],
            "top_unresolved_tokens": top_oov,
            "words_with_outgoing_edge": w["words_with_outgoing_edge"],
            "words_cited_by_some_definition": reachable,
            "words_cited_pct": round(100 * reachable / w["words_total"], 2)
            if w["words_total"] else 0,
            "reachability_note": ("in-degree reading: a word counts cited if "
                                  "its headword appears as a resolved token "
                                  "in any gloss; words nobody cites are a "
                                  "data fact (published), not a failure -- "
                                  "TRAINING section 4 lists reachability "
                                  "under verify, and its pass line names "
                                  "only the three bars"),
            "multi_sense_lemmas": sum(
                1 for ids in _lemma_sense_counts(loaded["defs"]).values()
                if ids > 1),
            "unmappable_records": loaded["unmappable"][:10],
            "attribution": attribution,
            "seconds": round(time.time() - t0, 1),
        },
        "PASS": passed,
    }
    return result


def _lemma_sense_counts(defs: dict) -> dict:
    counts = {}
    for e in defs.values():
        for lem in e["lemmas"]:
            counts[lem] = counts.get(lem, 0) + 1
    return counts


# ------------------------------------------------------------------ printing

def _print(r: dict) -> None:
    m = r["measurements"]
    print("\n== G-R0 dictionary integrity -- "
          + m["attribution"]["source"] + " ==")
    b, v = r["bars"], r["verify"]
    print(f"   words with >=1 definition "
          f"{b['words_with_definition']['measured']} "
          f"(bar {b['words_with_definition']['bar']})   "
          f"edges {b['edge_count_published']['edges_resolved']} resolved / "
          f"{b['edge_count_published']['edge_pairs_expanded']} expanded pairs")
    print(f"   mean definition length "
          f"{m['mean_definition_length_tokens']} tokens; "
          f"stop-class tokens {m['tokens_stop_class']}; "
          f"unresolved OOV {m['tokens_unresolved_oov']}; "
          f"cited-by-definition {m['words_cited_by_some_definition']} "
          f"({m['words_cited_pct']}%)")
    print(f"   verify: duplicate keys "
          f"{v['duplicate_entry_keys']['measured']}, "
          f"unmappable {v['unmappable_lines']['measured']}, "
          f"IDs match E0 registry {v['ids_match_e0_registry']['measured']}; "
          f"attribution {b['attribution_recorded']['measured']}")
    print(f"   -> {'PASS' if r['PASS'] else 'FAIL'}")


# --------------------------------------------------------------------- smoke

def smoke() -> bool:
    print("--- smoke: gr0_dictionary plumbing ---")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        mark = "PASS" if cond else "FAIL"
        print(f"  [{mark}] {label}" + (f"  {detail}" if detail else ""))
        ok = ok and bool(cond)
        return bool(cond)

    # tokenizer + resolution tiers (pure functions)
    toks = TOKEN_RE.findall("A dog's well-defined 42 cat-like thing;")
    check("tokenizer keeps hyphens/apostrophes/digits",
          toks == ["A", "dog's", "well-defined", "42", "cat-like", "thing"],
          str(toks))
    check("possessive strip tier",
          POSSESSIVE_RE.sub("", "dog's") == "dog")
    idx = {"dog": ["EN-W-N-000000"],
           "cat": ["EN-W-N-000002"],
           "cat_like": ["EN-W-N-000003"],
           "well_defined": ["EN-W-N-000001"],
           "animal": ["EN-W-N-000004"],
           "friend": ["EN-W-N-000005"]}
    check("resolve: exact hit",
          resolve_token("dog", idx) == ("exact", ["EN-W-N-000000"], "dog"))
    check("resolve: hyphen tier",
          resolve_token("well-defined", idx)
          == ("hyphen_to_underscore", ["EN-W-N-000001"], "well_defined"))
    check("resolve: miss returns (None, [], None)",
          resolve_token("zzz", idx) == (None, [], None))

    # loader on a synthetic dict, same license-header shape as WordNet
    import tempfile
    header = ["  1 This software and database is being provided to you, by",
              "  2 Princeton University under the following license."]
    rows = {
        "noun": ["00000001 03 n 01 dog 0 001 | a cat-like animal  ",
                 "00000002 03 n 01 cat 0 001 | a dog's friend  "],
        "verb": ["00000010 29 v 01 run 0 001 | move fast  "],
        "adj": ["00000020 00 a 01 quick 0 001 | fast  "],
        "adv": ["00000030 02 r 01 quickly 0 001 | fast gloss  "],
    }
    with tempfile.TemporaryDirectory() as td:
        for stem in ("noun", "verb", "adj", "adv"):
            with open(os.path.join(td, f"data.{stem}"), "w",
                      encoding="utf-8") as fh:
                fh.write("\n".join(header + rows[stem]) + "\n")
        loaded = load_definitions(td)
    check("IDs re-issued in E0 order",
          list(loaded["defs"])[:4] == ["EN-W-N-000000", "EN-W-N-000001",
                                       "EN-W-V-000002", "EN-W-A-000003"],
          str(list(loaded["defs"])[:4]))
    check("gloss captured", loaded["defs"]["EN-W-N-000000"]["gloss"]
          == "a cat-like animal")
    check("unmappable recorded", loaded["unmappable"] == [])
    check("duplicates 0", loaded["duplicate_entry_keys"] == 0)

    w = walk_definitions(loaded["defs"], idx)
    # hand-computed truth for the fixture: dog gloss = a(stop) cat-like(hit)
    # animal(hit); cat gloss = a(stop) dog's(hit) friend(hit); verb/adj/adv
    # glosses (move fast / fast / fast gloss) are all OOV.
    check("edges resolved across definitions",
          w["edges_resolved"] == 4 and w["tokens_stop_class"] == 2
          and w["tokens_unresolved_oov"] == 5,
          f"edges {w['edges_resolved']}, stop {w['tokens_stop_class']}, "
          f"oov {w['tokens_unresolved_oov']}")
    check("expanded pairs counts every target sense",
          w["edge_pairs_expanded"] == 4)
    check("outgoing-edge count sane",
          w["words_with_outgoing_edge"] == 2
          and w["words_with_definition"] == 5)

    # printer on PASS-shaped and FAIL-shaped synthetic results
    synth = {
        "bars": {"words_with_definition": {"bar": ">=100000",
                                            "measured": 6},
                 "edge_count_published": {"bar": True, "measured": True,
                                          "edges_resolved": 3,
                                          "edge_pairs_expanded": 4},
                 "attribution_recorded": {"bar": True, "measured": True}},
        "verify": {"duplicate_entry_keys": {"bar": 0, "measured": 0},
                   "unmappable_lines": {"bar": 0, "measured": 0},
                   "ids_match_e0_registry": {"bar": True, "measured": False}},
        "measurements": {
            "attribution": {"source": "synthetic"},
            "mean_definition_length_tokens": 3.5,
            "tokens_stop_class": 1, "tokens_unresolved_oov": 2,
            "words_cited_by_some_definition": 2, "words_cited_pct": 33.3},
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
    ledger.setdefault("goal_gates", {})["G-R0"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)
    with open(os.path.join(RESULTS, "gr0_dictionary.json"), "w",
              encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    _print(result)
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        raise SystemExit(0 if smoke() else 1)
    raise SystemExit(main())
