"""X18 fetch step (ONE TIME, not a gate): build the pinned response snapshot.

Frozen by specs/derivation.md section 51.3: live networks cannot be gate data,
so this runs ONCE, writes every raw payload plus a sha256 manifest under
bench_data/x18/, and is never edited afterwards. The gate then runs OFF that
snapshot, hash-verified; the live path is a separate published probe.

TRANSPORT, and why it is PowerShell: the venv's Python TLS trust REJECTS these
hosts -- `CERTIFICATE_VERIFY_FAILED: certificate has expired` -- while
PowerShell validates the same URLs against the Windows certificate store. Rather
than disable certificate verification (which would quietly weaken the integrity
of a corpus the gate is about to pin), the fetch runs through PowerShell and the
responses are recorded exactly as received.

Sources (the KGM HL-2 internet-validation shape, not a search engine):
  Wiktionary REST definition API, Wikipedia REST summary, Wikidata wbsearchentities.

Usage:
  .venv/Scripts/python.exe experiments/x18_fetch_snapshot.py
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "bench_data", "x18")
RAW = os.path.join(OUT, "raw")

AGREE_WORDS = [
    "cat", "dog", "river", "tree", "stone", "cloud", "chair", "bread",
    "engine", "island", "ladder", "meadow", "needle", "orange", "planet",
    "rabbit", "silver", "tunnel", "valley", "window", "anchor", "bridge",
    "candle", "desert", "eagle", "forest", "garden", "harbor", "insect",
    "jungle", "kettle", "lantern", "mirror", "orchid", "pencil", "quarry",
    "ribbon", "saddle", "temple", "violin", "walnut", "pumpkin", "compass",
]
THIN_WORDS = ["zorble", "quiffle", "flurb", "glorp", "snork", "brel",
              "ximble", "wompus", "yeck", "vantablack"]
BOGUS_WORDS = ["qzxvi", "plarn", "woombat", "krindle", "uxby"]

SOURCES = {
    "wiktionary": lambda w: (
        "https://en.wiktionary.org/api/rest_v1/page/definition/"
        + urllib.parse.quote(w)),
    "wikipedia": lambda w: (
        "https://en.wikipedia.org/api/rest_v1/page/summary/"
        + urllib.parse.quote(w.capitalize())),
    "wikidata": lambda w: (
        "https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json"
        "&language=en&limit=1&search=" + urllib.parse.quote(w)),
}

# X18-5 needs MIRROR instances or the independence bar is vacuous (rule 9). For
# these words a fourth source is added whose payload is BYTE-IDENTICAL to
# Wikidata's -- the classic "three sources that are really one" case.
MIRROR_WORDS = ["anchor", "forest", "garden", "harbor", "island", "meadow",
                "planet", "ribbon"]


def build_ps1(words):
    """One generated PowerShell script fetches every (source, word) pair.

    Pacing and retries are REQUIRED, not politeness: a first pass fired all 174
    URLs back to back and was throttled into uselessness (wikidata 50/56
    failures, wiktionary 48/56, wikipedia 37/56), which would have produced a
    snapshot that looks populated and measures nothing."""
    lines = [
        "$ErrorActionPreference = 'SilentlyContinue'",
        "$ua = @{ 'User-Agent' = 'HERALD-X18-snapshot/1.0 (automated benchmark "
        "data collection; one pass, pinned by sha256)' }",
        "New-Item -ItemType Directory -Force -Path "
        f"'{RAW}' | Out-Null",
    ]
    for w, _cls in words:
        for src, fn in SOURCES.items():
            url = fn(w)
            dest = f"'{RAW}\\{src}__{w}.txt'"
            lines.append(
                f"$ok = $false; for ($try = 1; $try -le 5; $try++) {{ "
                f"if ($ok) {{ break }}; Start-Sleep -Milliseconds 1200; "
                f"try {{ $r = Invoke-WebRequest -Uri '{url}' -Headers $ua "
                f"-TimeoutSec 25 -UseBasicParsing; "
                f"[System.IO.File]::WriteAllText({dest}, $r.Content); "
                f"$ok = $true }} catch {{ "
                f"[System.IO.File]::WriteAllText({dest}, "
                f"('FETCH_ERROR ' + $_.Exception.GetType().Name)) }} }}")
    return "\n".join(lines)


def main() -> int:
    reuse_raw = "--reuse-raw" in sys.argv
    os.makedirs(RAW, exist_ok=True)
    words = ([(w, "agree") for w in AGREE_WORDS]
             + [(w, "thin") for w in THIN_WORDS]
             + [(w, "bogus") for w in BOGUS_WORDS])
    if not reuse_raw:
        ps1 = os.path.join(tempfile.gettempdir(), "x18_fetch.ps1")
        with open(ps1, "w", encoding="utf-8") as fh:
            fh.write(build_ps1(words))
        print(f"fetching {len(words) * len(SOURCES)} URLs through PowerShell ...",
              flush=True)
        t0 = time.time()
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy",
                            "Bypass", "-File", ps1], capture_output=True,
                           text=True, timeout=3600)
        print(f"transport finished in {time.time() - t0:.1f}s (rc={r.returncode})")
    else:
        print("--reuse-raw: rebuilding the manifest from cached payloads")

    manifest = {"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "transport": "powershell Invoke-WebRequest (Windows trust "
                             "store); python urllib rejected these hosts with "
                             "CERTIFICATE_VERIFY_FAILED, and verification was "
                             "NOT disabled",
                "mirror_words": list(MIRROR_WORDS),
                "sources": list(SOURCES) + ["wikidata_mirror"],
                "items": {}}
    ok_counts = []
    for w, cls in words:
        entry = {"class": cls, "sources": {}}
        for src in SOURCES:
            path = os.path.join(RAW, f"{src}__{w}.txt")
            if os.path.exists(path):
                raw = open(path, "rb").read()
            else:
                raw = b'FETCH_ERROR NoResponse'
            entry["sources"][src] = {
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes": len(raw),
                "payload": raw.decode("utf-8", errors="replace"),
            }
        if w in MIRROR_WORDS:          # byte-identical mirror of wikidata
            src = entry["sources"]["wikidata"]
            entry["sources"]["wikidata_mirror"] = dict(src)
            entry["sources"]["wikidata_mirror"]["origin"] = \
                "https://mirror.example/wikidata-clone"
        manifest["items"][w] = entry
        n_ok = sum(1 for s in entry["sources"].values()
                   if not s["payload"].startswith("FETCH_ERROR"))
        ok_counts.append((cls, n_ok))
        manifest["items"][w] = entry
    blob = json.dumps(manifest, indent=1, sort_keys=True, ensure_ascii=False)
    path = os.path.join(OUT, "snapshot.json")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(blob)
    # Hash the FILE, not the in-memory blob: on Windows the text-mode write
    # converts \n to \r\n, so the two differ -- and the pinned constant has to
    # be the one a verifier recomputes from disk (section 51.3 / X18-7).
    file_sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    with open(os.path.join(OUT, "snapshot.sha256"), "w", encoding="utf-8") as fh:
        fh.write(file_sha + "\n")
    from collections import Counter
    print("\nsources responding, by class:")
    for (cls, n), c in sorted(Counter(ok_counts).items()):
        print(f"   {cls:6s} {n}/3 sources -> {c} words")
    print("\nsnapshot FILE sha256 (this is the pinned constant):", file_sha)
    return 0


if __name__ == "__main__":
    sys.exit(main())