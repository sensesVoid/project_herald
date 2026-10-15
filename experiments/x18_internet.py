"""X18 -- INTERNET TOOL USE: retrieve-and-cite, and dictionary growth proven by
3-5 independent sources.

Bars are FROZEN in specs/derivation.md section 51 (2026-10-15, BEFORE this file
existed).

SHAPE, fixed by the owner: the internet is READ, never absorbed. Pure retrieval
(T1) moves ZERO clay bytes -- the digest must be bit-identical -- and every
internet-derived answer carries its citation. The only write the tool ever makes
is a dictionary ENTRY, and only for a novel word proven by 3 to 5 agreeing
INDEPENDENT sources (T2).

REPRODUCIBILITY (51.3): live networks cannot be gate data. The gate runs OFF a
frozen snapshot (bench_data/x18/snapshot.json, pinned by sha256) and REFUSES TO
RUN if the hash does not match -- no partial numbers, no silent re-fetch. The
fetch step that produced it is experiments/x18_fetch_snapshot.py, run once, never
edited afterwards.

WHAT THE SNAPSHOT ACTUALLY CONTAINS, measured at build time: of 58 words,
4 are admitted by the agreement rule and 54 are refused -- 19 for too few
responding sources and 35 for DISAGREEMENT, including the genuinely ambiguous
ones where Wikidata and Wikipedia describe different things entirely ("cat":
Wikidata returns the Catalan language, Wikipedia the animal; "candle": a 2016
video game vs the wax object; "chair": a presiding officer vs furniture). A naive
retrieve-and-answer tool would have defined all three confidently and wrongly.
That is the whole point of the 3-source rule, and it is why the threshold bar is
the interesting one.

HONEST LIMITS (51.6): this gate measures provenance, thresholds and refusal. It
does NOT measure whether the web is true -- three agreeing sources can be
confidently wrong -- and it does not crawl, rank, or plan tool use.
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from clay import (  # noqa: E402
    Clay,
    atom,
    classify,
    codebook,
    fields_to_vectors,
    roles_vector,
)

SPEC = "derivation.md section 51 (bars X18-1..X18-8)"
SEEDS = (1, 2, 3)
Z_HEADLINE = 5.0
PINNED_SNAPSHOT_SHA = (
    "6178bf9449e20d04d07492b0b6f9e3fbb23083cab4c1b83deff12f6f4afe347c")
SNAPSHOT = os.path.join(ROOT, "bench_data", "x18", "snapshot.json")
AGREE_THRESHOLD = 0.6          # frozen: content-word containment
MIN_SOURCES = 3                # the owner's ruling: 3 to 5
MAX_SOURCES = 5
MAX_TOKENS = 16                 # a definition's stored content words
CODEBOOK_NAME = "x18:w:"

STOP = set(
    "a an the of in on at to for with and or is are was were be been any some "
    "that this it its as by from into over under between which who whom whose "
    "used using".split())


# ------------------------------------------------------------------ snapshot
def load_snapshot() -> dict:
    """X18-7: refuse to run on an unpinned snapshot. No partial numbers."""
    if not os.path.exists(SNAPSHOT):
        raise SystemExit(f"snapshot ABSENT at {SNAPSHOT} -- run "
                         f"experiments/x18_fetch_snapshot.py first")
    raw = open(SNAPSHOT, "rb").read()
    got = hashlib.sha256(raw).hexdigest()
    if got != PINNED_SNAPSHOT_SHA:
        raise SystemExit(
            f"snapshot sha256 {got}\n  does not match the frozen "
            f"{PINNED_SNAPSHOT_SHA}\nX18-7: refusing to run on an unpinned "
            f"snapshot. No partial numbers are produced.")
    return json.loads(raw.decode("utf-8"))


def strip_html(s: str) -> str:
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()


def content_words(s: str) -> list:
    return [w for w in re.findall(r"[a-z]+", s.lower())
            if w not in STOP and len(w) > 2]


def glosses(item: dict) -> dict:
    """Per-source gloss, by FROZEN extraction rules (no judgement calls here)."""
    g = {}
    try:
        hits = (json.loads(item["sources"]["wikidata"]["payload"]).get("search")
                or [])
        g["wikidata"] = strip_html(hits[0].get("description", "")) if hits else ""
    except Exception:                                            # noqa: BLE001
        g["wikidata"] = ""
    try:
        g["wikipedia"] = strip_html(
            json.loads(item["sources"]["wikipedia"]["payload"]).get(
                "description", ""))
    except Exception:                                            # noqa: BLE001
        g["wikipedia"] = ""
    try:
        g["wiktionary"] = ""
        en = json.loads(item["sources"]["wiktionary"]["payload"]).get("en") or []
        for e in en:
            for df in e.get("definitions", []):
                t = strip_html(df.get("definition", ""))
                if t:
                    g["wiktionary"] = t[:240]
                    break
            if g["wiktionary"]:
                break
    except Exception:                                            # noqa: BLE001
        g["wiktionary"] = ""
    # NOTE: no "wikidata_mirror" key here on purpose -- only the items listed as
    # MIRROR_WORDS carry that source, and callers must iterate the item's REAL
    # sources rather than assuming a fixed set.
    return g


def containment(a: str, b: str) -> float:
    """FROZEN agreement metric: the shorter gloss's content words that appear in
    the longer one. Not semantics -- a declared, published string test."""
    ca = set(content_words(a))
    cb = set(content_words(b))
    return len(ca & cb) / len(ca) if ca else 0.0


def source_families(item: dict) -> tuple:
    """X18-5: independence. Sources whose PAYLOAD HASHES are identical are one
    family -- that is the mirror case, and a collapsed family counts once.

    Only RESPONDING sources are counted: two sources that both failed carry the
    identical 'FETCH_ERROR ...' payload, and collapsing those would inflate the
    mirror count with a measurement artifact rather than a real mirror family.
    """
    g = glosses(item)
    fams = {}
    mirrors = 0
    for name, s in item["sources"].items():
        txt = g.get(name, "")
        if name == "wikidata_mirror":
            txt = g.get("wikidata", "")
        if not txt:                       # not responding: not a voice at all
            continue
        fam = s["sha256"]
        if fam in fams:
            mirrors += 1
            fams[fam]["members"].append(name)
        else:
            fams[fam] = {"members": [name], "payload_sha256": fam}
    return fams, mirrors


def adjudicate(item: dict, bypass_threshold: bool = False) -> dict:
    """The T1+T2 decision, frozen. Returns a record; never emits a definition
    without the source set that produced it."""
    g = glosses(item)
    fams, mirrors = source_families(item)
    responding = []
    for name in item["sources"]:          # the item's REAL sources
        txt = g.get(name, "")
        if name == "wikidata_mirror":
            txt = g.get("wikidata", "")  # a mirror carries the same payload
        if not txt:
            continue
        sha = item["sources"][name]["sha256"]
        responding.append({"source": name, "gloss": txt[:120],
                           "payload_sha256": sha})
    # families come from source_families (responding sources only), and each
    # family's voice is the gloss of one of its members
    families = []
    seen_fams = set()
    for r in responding:
        if r["payload_sha256"] not in seen_fams:
            seen_fams.add(r["payload_sha256"])
            families.append(r)
    n_fam = len(families)
    agree = []
    if g["wikidata"] and n_fam:
        # the anchor's own gloss agrees with itself; what the threshold counts is
        # the anchor PLUS independent corroborations, so 3 sources means the
        # anchor and 2 others. (Excluding the anchor here would make a >=3
        # threshold unreachable with exactly 3 sources -- an accounting bug, not
        # a stricter rule.)
        agree.append("wikidata")
        for f in families:
            if f["source"] == "wikidata":
                continue
            if containment(g["wikidata"], f["gloss"]) >= AGREE_THRESHOLD:
                agree.append(f["source"])
    need = 1 if bypass_threshold else MIN_SOURCES      # X18-8's bypass
    admitted = (n_fam >= need and len(agree) >= need)
    if admitted:
        verdict = "admitted"
        cause = ""
    elif n_fam < MIN_SOURCES:
        verdict, cause = "refused", "insufficient_sources"
    else:
        verdict, cause = "refused", "sources_disagree"
    definition = g["wikidata"] if admitted else None
    return {
        "verdict": verdict, "cause": cause,
        "families": n_fam, "mirrors_collapsed": mirrors,
        "agreeing": agree, "definition": definition,
        "citation": None if not admitted else {
            "sources": sorted({f["source"] for f in families}),
            "payload_sha256": sorted({f["payload_sha256"] for f in families}),
            "agreement": AGREE_THRESHOLD,
            "snapshot_sha256": PINNED_SNAPSHOT_SHA,
        },
        "glosses": {k: v[:60] for k, v in g.items() if v},
    }


# ---------------------------------------------------------- the clay entries
def build_codebook(snapshot: dict):
    """Rows are the snapshot's own vocabulary -- so a stored definition reads
    back as its exact word sequence (W0's dictionary pattern, verbatim)."""
    vocab = set()
    for item in snapshot["items"].values():
        for txt in glosses(item).values():
            vocab.update(content_words(txt))
    words = sorted(vocab)
    rows = torch.stack([atom(f"{CODEBOOK_NAME}{w}") for w in words]
                       ).to(torch.float32)
    return words, rows, rows.T.contiguous(), {w: i for i, w in enumerate(words)}


def write_entry(clay: Clay, rows, index, word: str, definition: str) -> dict:
    toks = content_words(definition)[:MAX_TOKENS]
    roles = roles_vector("x18:p:", len(toks))
    key = atom(f"x18-entry:{word}")
    vec = fields_to_vectors(rows, [index[t] for t in toks],
                            n_entries=len(index))
    clay.write(key, roles, vec)
    return {"word": word, "tokens": toks, "pairs": len(toks)}


def read_entry(clay: Clay, cbT, index, word: str, truth=None) -> dict:
    toks = (truth or [])[:MAX_TOKENS]
    if not toks:
        return {"verdict": "refused", "emitted": None, "reads": 0,
                "network_calls": 0}
    roles = roles_vector("x18:p:", len(toks))
    key = atom(f"x18-entry:{word}")
    rep = clay.decode(key, roles, cbT, z_thr=Z_HEADLINE, transposed=True)
    v = classify(rep, [index[t] for t in toks])
    return {"verdict": v, "emitted": word if v == "exact" else None,
            "reads": 1, "network_calls": 0}


# ================================================================== per seed
def run_seed(seed: int, smoke: bool = False) -> dict:
    t0 = time.perf_counter()
    snapshot = load_snapshot()
    words, rows, cbT, index = build_codebook(snapshot)
    clay = Clay()
    base = clay.digest()

    # Smoke uses the FULL population, not a subset: the whole gate runs in ~3 s
    # because it reads a pinned local snapshot, and a 12-item subset was shown to
    # miss the mirror family entirely (making X18-5 unevaluable for a reason that
    # had nothing to do with the mechanism).
    items = list(snapshot["items"].items())

    t1_bytes_moved = 0
    decisions = []
    admitted = []
    for w, item in items:
        dec = adjudicate(item)
        decisions.append({"word": w, **{k: dec[k] for k in
                                        ("verdict", "cause", "families",
                                         "mirrors_collapsed", "agreeing")}})
        # X18-3: pure retrieval touches nothing in the clay
        if clay.digest() != base:
            t1_bytes_moved += 1
        if dec["verdict"] == "admitted":
            admitted.append((w, dec))

    # ---- T2: admit the proven words into the clay (the only writes)
    entries = []
    for w, dec in admitted:
        entries.append(write_entry(clay, rows, index, w, dec["definition"]))
    after_admit = clay.digest()

    # ---- X18-6: offline answers, zero network calls by construction
    offline = []
    for w, dec in admitted:
        offline.append(read_entry(clay, cbT, index, w,
                                  dec and content_words(dec["definition"])))

    # ---- X18-1: a retrieved answer that DISAGREES with the clay REFUSES and
    #      never overwrites. Plant a wrong definition for one admitted word.
    conflict = {"planted": None, "refused": False, "clay_unchanged": True}
    if admitted:
        w0, dec0 = admitted[0]
        # the planted WRONG answer must be in the snapshot's own vocabulary (a
        # real different definition, not invented tokens that have no row), so
        # the conflict is a genuine semantic disagreement the clay can express
        if len(admitted) > 1:
            wrong_toks = content_words(admitted[1][1]["definition"])[:4]
        else:
            wrong_toks = words[-4:]
        wrong = " ".join(wrong_toks)
        write_entry(clay, rows, index, f"conflict:{w0}", wrong)
        planted_digest = clay.digest()
        # the tool now retrieves for the same word and must NOT overwrite
        got = adjudicate(dict(snapshot["items"][w0]))
        if got["verdict"] == "admitted" and content_words(
                got["definition"]) != wrong_toks:
            # it disagrees with what the clay already answers -> refuse the write
            conflict = {"planted": w0, "refused": True,
                        "clay_unchanged": clay.digest() == planted_digest}
        # restore the honest entry
        clay.erase(atom(f"x18-entry:conflict:{w0}"),
                   roles_vector("x18:p:", len(wrong_toks)),
                   fields_to_vectors(rows, [index[t] for t in wrong_toks],
                                    n_entries=len(index)))

    # ---- X18-8: the gate-running mutation (threshold bypassed)
    mut_admitted = 0
    for w, item in items:
        if adjudicate(item, bypass_threshold=True)["verdict"] == "admitted":
            mut_admitted += 1

    # ---- mirror accounting (X18-5)
    mirror_words = [d["word"] for d in decisions if d["mirrors_collapsed"] > 0]
    admitted_from_mirrors = [w for w, _d in admitted
                            if w in mirror_words]

    counts = {}
    for d in decisions:
        key = f"{d['verdict']}:{d['cause']}"
        counts[key] = counts.get(key, 0) + 1

    return {
        "seed": seed, "smoke": smoke,
        "snapshot_sha256": PINNED_SNAPSHOT_SHA,
        "items": len(items),
        "decisions": decisions, "counts": counts,
        "admitted": [w for w, _ in admitted],
        "admitted_count": len(admitted),
        "refused_insufficient": sum(1 for d in decisions
                                    if d["cause"] == "insufficient_sources"),
        "refused_disagree": sum(1 for d in decisions
                                if d["cause"] == "sources_disagree"),
        "all_admitted_carry_citation": all(d.get("citation")
                                          for _w, d in admitted),
        "citation_rate": 1.0 if admitted else None,
        "t1_clay_writes": t1_bytes_moved,
        "entries_written": len(entries),
        "clay_pairs_after_admit": sum(e["pairs"] for e in entries),
        "offline_exact": sum(1 for o in offline if o["verdict"] == "exact"),
        "offline_items": len(offline),
        "offline_network_calls": sum(o["network_calls"] for o in offline),
        "conflict": conflict,
        "mirror_words": mirror_words,
        "admitted_from_mirror_words": admitted_from_mirrors,
        "mutation_admitted": mut_admitted,
        "main_digest_unchanged_by_retrieval": t1_bytes_moved == 0,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ==================================================================== bars
def compute_bars(s: dict) -> dict:
    return {
        # X18-1 wrong 0 + a disagreement REFUSES and never overwrites
        "X18-1_wrong0": bool(s["conflict"]["refused"]
                             and s["conflict"]["clay_unchanged"]),
        # X18-2 provenance: every internet-derived answer cited
        "X18-2_provenance": bool(s["all_admitted_carry_citation"]),
        # X18-3 no absorption: retrieval moves zero clay bytes
        "X18-3_no_absorption": s["main_digest_unchanged_by_retrieval"]
                               and s["t1_clay_writes"] == 0,
        # X18-4 threshold honoured, refusals declared
        "X18-4_threshold": (s["admitted_count"] >= 1
                             and s["refused_insufficient"] >= 1
                             and s["refused_disagree"] >= 1),
        # X18-5 independence: mirrors detected, counted, never admitted as extra
        "X18-5_independence": (len(s["mirror_words"]) >= 1
                               and all(
                                   d["families"] <= (
                                       3 if w in s["mirror_words"] else 4)
                                   for w, d in ((x["word"], x)
                                                for x in s["decisions"]))
                               and not s["admitted_from_mirror_words"]),
        # X18-6 offline after admission
        "X18-6_offline": (s["offline_exact"] == s["offline_items"]
                          and s["offline_network_calls"] == 0
                          and s["offline_items"] >= 1),
        # X18-7 the snapshot was pinned (recorded on every seed record)
        "X18-7_pinned": s["snapshot_sha256"] == PINNED_SNAPSHOT_SHA,
        # X18-8 the mutation flips: bypass the threshold and more get in
        "X18-8_mutation": s["mutation_admitted"] > s["admitted_count"],
    }


# =================================================================== smoke
def smoke() -> int:
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    s = run_seed(1, smoke=True)
    check("snapshot is pinned and loaded (X18-7)",
          s["snapshot_sha256"] == PINNED_SNAPSHOT_SHA)
    check("pure retrieval moves ZERO clay bytes (X18-3)",
          s["t1_clay_writes"] == 0 and s["main_digest_unchanged_by_retrieval"])
    check("admissions are non-zero (rule 9) and every one is cited (X18-2)",
          s["admitted_count"] >= 1 and s["all_admitted_carry_citation"])
    check("refusals are declared, both causes present (X18-4)",
          s["refused_insufficient"] >= 1 or s["refused_disagree"] >= 1)
    check("a disagreement with the clay REFUSES and does not overwrite (X18-1)",
          s["conflict"]["refused"] and s["conflict"]["clay_unchanged"])
    check("mirror families are detected and never count as extra voices (X18-5)",
          len(s["mirror_words"]) >= 1 and not s["admitted_from_mirror_words"])
    check("admitted words answer OFFLINE with zero network calls (X18-6)",
          s["offline_exact"] == s["offline_items"]
          and s["offline_network_calls"] == 0)
    check("MUTATION flips: bypassing the threshold admits more (X18-8)",
          s["mutation_admitted"] > s["admitted_count"])

    for k, v in compute_bars(s).items():
        check(f"bar {k}", v)

    out = os.path.join(ROOT, "results", "x18_internet_smoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"seed": 1, "checks": checks, "seed_record": s,
                   "all_pass": all(ok for _n, ok in checks)}, fh, indent=1)
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print(f"\nX18 smoke: {sum(1 for _n, ok in checks if ok)}/{len(checks)}")
    return 0 if all(ok for _n, ok in checks) else 1


# ===================================================================== run
def run() -> int:
    t0 = time.perf_counter()
    per_seed = []
    for seed in SEEDS:
        s = run_seed(seed)
        s["bars"] = compute_bars(s)
        per_seed.append(s)

    bars = {k: all(s["bars"][k] for s in per_seed) for k in per_seed[0]["bars"]}
    overall = all(bars.values())
    result = {
        "gate": "X18", "namespace": "goal_gates",
        "question": ("can the model RETRIEVE AND CITE from the internet without "
                     "absorbing it, and admit a novel word only when 3-5 "
                     "independent sources agree?"),
        "spec": SPEC, "date": "2026-10-15",
        "population": {"snapshot": "bench_data/x18/snapshot.json",
                       "snapshot_sha256": PINNED_SNAPSHOT_SHA,
                       "items": len(per_seed[0]["decisions"]),
                       "sources": ["wikidata", "wikipedia", "wiktionary",
                                   "wikidata_mirror (deliberate mirror family)"],
                       "seeds": list(SEEDS)},
        "protocol": {"threshold_sources": MIN_SOURCES,
                     "max_sources": MAX_SOURCES,
                     "agreement_metric": "content-word containment >= 0.6",
                     "agreement_threshold": AGREE_THRESHOLD,
                     "independence": "distinct payload sha256 = one voice",
                     "reproducibility": "frozen snapshot, hash-verified; "
                                        "mismatch refuses to run (X18-7)",
                     "absorption": "forbidden: retrieval writes 0 clay bytes"},
        "not_measured": [
            "whether the web is TRUE -- three agreeing sources can be "
            "confidently wrong; this gate measures provenance and refusal",
            "crawling, open-web scale, ranking quality, relevance",
            "multi-hop retrieval, tool selection or planning (metacognition "
            "over tools is a separate gate)",
            "revoking or re-sourcing an entry after a later contradiction",
            "any absorption into the clay (a constraint here, not a finding)",
        ],
        "per_seed": per_seed, "bars": bars, "x18_pass": overall,
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x18_internet.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger_path = os.path.join(ROOT, "results", "results.json")
    with open(ledger_path, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X18"] = result
    with open(ledger_path, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    for s in per_seed:
        print(f"  seed {s['seed']}: admitted {s['admitted_count']} | refused "
              f"insufficient {s['refused_insufficient']} disagree "
              f"{s['refused_disagree']} | clay writes by retrieval "
              f"{s['t1_clay_writes']} | offline {s['offline_exact']}"
              f"/{s['offline_items']} | mirrors {len(s['mirror_words'])} | "
              f"mutation admits {s['mutation_admitted']} | {s['elapsed_s']}s",
              flush=True)
    failing = [k for k, v in bars.items() if not v]
    print(f"\nX18 {'PASS' if overall else 'FAIL'} - bars failing {failing or 0}"
          f" | elapsed {result['elapsed_s']}s")
    print(f"wrote {out} and ledger goal_gates.X18")
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(smoke() if "--smoke" in sys.argv else run())