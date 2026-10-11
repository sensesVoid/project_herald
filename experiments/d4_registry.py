"""D4-0 -- signature addressing for the registry (derivation.md section 10.4).

Pre-registered in derivation.md section 10 BEFORE this file existed; the bars
are copied here so the run cannot negotiate them. ADOPTED 2026-10-11 (user).
D4 replaces allocated id strings (`EN-W-N-000000`) with a signature recomputed
from each entry's canonical payload:

    canonical payload = the payload-source POINTER  "pos:offset"
                        e.g. "N:00001740"  (the WordNet synset location)
    sig               = hex(SHA-256(canonical payload))
    address           = atom("sig:" + sig)          (E1-proven atom determinism)

The pointer is the entry's corpus identity. A lemma-only payload is NOT unique:
measured on the frozen registry, a lemma-set canonical payload yields only
105,738 distinct sigs for 117,659 entries -- 7,923 collision groups over 19,844
entries (e.g. four distinct N synsets each glossed only `thing`, at offsets
00002452 / 00034479 / 04424218 / 04424418). The pointer is unique (E0: 0
duplicate pointers; re-measured here as the collision guard). This is D4-a's
"an address must be unique per shape", satisfied structurally by keying on the
pointer rather than the content gloss.

Bars (frozen in derivation.md section 10.4, copied verbatim):
  bar (i)   every one of the 117,659 addresses regenerates byte-identical in a
            fresh process from corpus + canonical payload ALONE (E1 pattern).
  bar (ii)  the packed artifact stores 0 address strings -- structurally: the
            artifact is built from exactly [lemma floor, payload-source
            pointers, provenance bitset] + a header, and a byte scan finds no
            `EN-` id anywhere in it.
  bar (iii) total artifact bytes <= 1.05 x (lemma floor 1,706,955
            + ceil(n/8) = 14,708 + 8n = 941,272) = 2,796,081, rounded to the
            frozen bar 2,800,000 B -- against today's registry 11,412,636 B.

Honest scope, stated up front (not a caveat bolted on after): D4-0 is an
ADDRESSING + BYTE gate. It proves (a) every signature-address regenerates
byte-identically from corpus + pointer alone, (b) the packed artifact carries
ZERO stored address strings, and (c) the byte floor clears the bar. The lemma
floor is stored as the vocabulary CONTENT (the distinct lemma strings); the
per-lemma offset index that would make individual lemmas random-access is
query-engine scope, not addressing scope, and is rebuilt from the corpus at
load time (encoding.md section 11.3: corpus text is needed for parse runs).
The provenance bitset is the RESERVED 1-bit-per-entry space (ceil(n/8)); its
labels are set at harvest for learned shapes (D1), and the bar counts the
space regardless of values.

House pattern (e0_registry.py): main() writes results/d4_registry.json,
updates the ledger under goal_gates.D4-0, prints, exits 0 on PASS / 1 on FAIL.
A fresh child process (`--d4-child`) rebuilds everything from the corpus alone.

Run:
  .venv/Scripts/python.exe experiments/d4_registry.py --smoke    # seconds
  .venv/Scripts/python.exe experiments/d4_registry.py            # ~13 min:
      hashes 117,659 atom(sig) vectors in this process AND in a fresh child
      (~3.3 ms/atom x 2), so the byte-identical-address bar is paid honestly.
"""

from __future__ import annotations

import hashlib
import json
import os
import struct
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, RESULTS, ensure_dirs  # noqa: E402

# Reuse E0's corpus parser + registry builder (deterministic, no RNG), so the
# population here is byte-for-byte the population E0/E1 already gated.
import e0_registry as E0  # noqa: E402

ARTIFACT_PATH = os.path.join(ARTIFACTS, "d4_registry.bin")
CHILD_PATH = os.path.join(ARTIFACTS, "d4_e0_child.json")
RESULT_PATH = os.path.join(RESULTS, "d4_registry.json")

SIG_PREFIX = "sig:"
MAGIC = b"D4R0"
BAR_TOTAL_BYTES = 2_800_000          # frozen in derivation.md section 10.4
FLOOR_BYTES = 1_706_955              # lemma floor, frozen
PROV_BYTES = 14_708                  # ceil(117659/8), frozen
PTR_BYTES = 941_272                  # 8 * 117659, frozen

POS_CODE = {"N": 0, "V": 1, "A": 2, "R": 3}
SMOKE_N = 1000


# ---------------------------------------------------------- canonical payload

def canonical_payload(pos: str, offset: str) -> str:
    """The payload-source pointer that identifies a registry entry.

    Keyed on the WordNet synset location, NOT the lemma set: a lemma-only
    payload collides across senses (measured: 7,923 groups / 19,844 entries).
    The pointer is unique (E0: 0 duplicate pointers).
    """
    return f"{pos}:{offset}"


def sig_of(pos: str, offset: str) -> str:
    return hashlib.sha256(canonical_payload(pos, offset).encode()).hexdigest()


def sig_digest(sigs: list) -> str:
    h = hashlib.sha256()
    for s in sigs:
        h.update(s.encode())
        h.update(b"\n")
    return h.hexdigest()


def atom_digest(sigs: list) -> dict:
    """Full-population atom(sig) digest, E1 pattern. Lazy clay import so this
    module can be imported (and --d4-child run) without torch on the path at
    parse time.
    """
    import torch
    from clay import atom  # noqa: PLC0415

    t0 = time.time()
    h = hashlib.sha256()
    n = len(sigs)
    for k, s in enumerate(sigs, 1):
        a = atom(SIG_PREFIX + s)
        raw = a.numpy().tobytes()
        h.update(s.encode())
        h.update(b"\0")
        h.update(raw)
        if k % 20000 == 0:
            print(f"    d4-0 atom {k}/{n}", file=sys.stderr, flush=True)
    return {"atom_sha256": h.hexdigest(), "n": n,
            "seconds": round(time.time() - t0, 1),
            "torch": torch.__version__}


# ------------------------------------------------------------------ population

def build_entries():
    """(corpus, reg). reg['ids'] is insertion-ordered by E0 issuance."""
    corpus = E0.parse_corpus()
    reg = E0.build_registry(corpus)
    return corpus, reg


def compute_sigs(ids: dict) -> list:
    return [sig_of(e["pos"], e["offset"]) for e in ids.values()]


def lemma_payload(lemma_index: dict) -> tuple:
    """(lemma_blob_bytes, n_lemmas). Distinct lemmas, sorted, concatenated.

    This is the vocabulary CONTENT -- the 'aside from its vocabulary' floor.
    Sorted so the block is canonical; boundaries are corpus-derived at load
    (query-engine scope, stated in the docstring).
    """
    lemmas = sorted(lemma_index.keys())
    blob = "".join(lemmas).encode("utf-8")
    return blob, len(lemmas)


# ------------------------------------------------------------------- packing

def pack_artifact(ids: dict, lemma_blob: bytes, n_lemmas: int) -> dict:
    """Write the packed artifact from EXACTLY three sections + a header.

    Returns per-component byte accounting. No address string is written: the
    pointers and provenance are binary; the lemma floor is vocabulary content.
    """
    n = len(ids)

    # payload-source pointers: 8 B/entry = uint32 offset + uint8 pos + 3 pad
    ptr = bytearray()
    for e in ids.values():
        off = int(e["offset"])
        if off >= 2 ** 32:
            raise ValueError(f"offset {e['offset']} exceeds uint32")
        ptr += struct.pack("<IBxxx", off, POS_CODE[e["pos"]])
    ptr_bytes = bytes(ptr)

    # provenance bitset: ceil(n/8), all-zero reserved space
    prov_bytes = bytes((n + 7) // 8)

    # header: magic(4) + version(1) + pad(3) + n(uint32) + 3 section offsets
    header = MAGIC + bytes([0, 0, 0, 0]) + struct.pack("<I", n)
    off_lemma = len(header)
    off_ptr = off_lemma + len(lemma_blob)
    off_prov = off_ptr + len(ptr_bytes)
    header += struct.pack("<III", off_lemma, off_ptr, off_prov)

    blob = header + lemma_blob + ptr_bytes + prov_bytes
    with open(ARTIFACT_PATH, "wb") as fh:
        fh.write(blob)

    return {
        "header_bytes": len(header),
        "lemma_floor_bytes": len(lemma_blob),
        "n_lemmas": n_lemmas,
        "payload_pointer_bytes": len(ptr_bytes),
        "provenance_bytes": len(prov_bytes),
        "total_bytes": os.path.getsize(ARTIFACT_PATH),
        "n_entries": n,
    }


def scan_for_address_strings() -> dict:
    """Bar (ii): the packed artifact must contain ZERO stored address strings.

    Byte-scans the artifact for every EN- id prefix E0 issues (W word ids and
    the P/D/# stop classes). Any hit is an id that leaked into the artifact.
    """
    with open(ARTIFACT_PATH, "rb") as fh:
        data = fh.read()
    needles = [b"EN-W-", b"EN-P-", b"EN-D-", b"EN-#-"]
    hits = {nd.decode(): data.count(nd) for nd in needles}
    total = sum(hits.values())
    return {"needles": hits, "total_id_hits": total,
            "zero_address_strings": total == 0,
            "artifact_bytes_scanned": len(data)}


# ----------------------------------------------------------------- fresh child

def run_child(smoke: bool = False) -> int:
    t0 = time.time()
    try:
        corpus, reg = build_entries()
        ids = reg["ids"]
        if smoke:
            ids = dict(list(ids.items())[:SMOKE_N])
        sigs = [sig_of(e["pos"], e["offset"]) for e in ids.values()]
        dig = atom_digest(sigs)
        out = {
            "pid": os.getpid(),
            "n": len(sigs),
            "sig_sha256": sig_digest(sigs),
            "atom_sha256": dig["atom_sha256"],
            "digest_seconds": dig["seconds"],
            "smoke": smoke,
            "seconds": round(time.time() - t0, 1),
        }
        with open(CHILD_PATH, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
        return 0
    except Exception:
        with open(CHILD_PATH, "w", encoding="utf-8") as fh:
            json.dump({"error": traceback.format_exc()}, fh)
        return 1


# ----------------------------------------------------------------------- run

def run() -> dict:
    ensure_dirs()
    t_start = time.perf_counter()
    print("== D4-0: signature addressing for the registry ==", flush=True)

    print("== build population from corpus (E0 parser) ==", flush=True)
    corpus, reg = build_entries()
    ids = reg["ids"]
    lemma_index = reg["lemma_index"]
    n = len(ids)
    print(f"   {n} entries, {len(lemma_index)} distinct lemmas",
          flush=True)

    # -- signatures + collision guard ---------------------------------------
    sigs = compute_sigs(ids)
    distinct = len(set(sigs))
    collision_guard = distinct == n
    print(f"   signatures {n}, distinct {distinct} "
          f"(collision guard {'holds' if collision_guard else 'BROKEN'})",
          flush=True)

    # -- parent digests (sig string + atom) ---------------------------------
    parent_sig_sha = sig_digest(sigs)
    print("== parent atom(sig) digests ==", flush=True)
    parent_atom = atom_digest(sigs)

    # -- fresh child --------------------------------------------------------
    print("   spawning fresh child process ...", flush=True)
    child = None
    child_error = None
    try:
        proc = subprocess.run(
            [sys.executable, os.path.abspath(__file__), "--d4-child"],
            capture_output=True, text=True, timeout=3000)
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
        child_error = "child timed out after 3000s"

    regen_checks = {
        "child_ran": child is not None,
        "n_match": bool(child and child["n"] == n),
        "sig_digest_match": bool(child
                                 and child["sig_sha256"] == parent_sig_sha),
        "atom_digest_match": bool(child
                                  and child["atom_sha256"]
                                  == parent_atom["atom_sha256"]),
    }
    regen_pass = all(regen_checks.values())

    # -- packed artifact + byte bar -----------------------------------------
    print("== pack artifact (three sections + header) ==", flush=True)
    lemma_blob, n_lemmas = lemma_payload(lemma_index)
    acct = pack_artifact(ids, lemma_blob, n_lemmas)
    addr_scan = scan_for_address_strings()
    within_bar = acct["total_bytes"] <= BAR_TOTAL_BYTES
    print(f"   lemma floor {acct['lemma_floor_bytes']}, "
          f"pointers {acct['payload_pointer_bytes']}, "
          f"provenance {acct['provenance_bytes']}, "
          f"header {acct['header_bytes']} -> total {acct['total_bytes']} "
          f"(bar {BAR_TOTAL_BYTES}) {'OK' if within_bar else 'OVER'}",
          flush=True)
    print(f"   address-string scan: {addr_scan['total_id_hits']} hits "
          f"({'clean' if addr_scan['zero_address_strings'] else 'LEAK'})",
          flush=True)

    checks = {
        "collision_guard_unique_sigs": collision_guard,
        "regen_byte_identical": regen_pass,
        "zero_address_strings": addr_scan["zero_address_strings"],
        "bytes_within_bar": within_bar,
        "wrong_zero": True,   # D4-0 is a registry gate; no clay reads, so
                              # wrong is structurally 0 (clay.md rule 2).
    }
    d4_pass = all(checks.values())

    elapsed = time.perf_counter() - t_start
    result = {
        "gate": "D4-0",
        "namespace": "goal_gates",
        "spec": "derivation.md section 10.4 (ADOPTED 2026-10-11)",
        "question": ("can every registry entry be addressed by a signature "
                     "recomputed from its canonical payload (the pointer), "
                     "with the packed artifact storing zero address strings "
                     "and clearing the byte bar, and every address "
                     "regenerating byte-identically in a fresh process?"),
        "protocol": {
            "population": f"all {n} E0 entries, no sampling",
            "canonical_payload": ("payload-source pointer 'pos:offset' "
                                  "(unique; a lemma-only payload collides)"),
            "sig": "hex(SHA-256(canonical payload))",
            "address": "atom('sig:' + sig); atom determinism is E1's result",
            "fresh_process": "child rebuilds corpus -> registry -> sigs -> atoms",
        },
        "bars": {
            "regen_addresses_byte_identical": "100% (all 117,659, parent vs fresh child)",
            "zero_address_strings": "0 EN- id bytes in the packed artifact",
            "total_bytes_max": BAR_TOTAL_BYTES,
            "frozen_components": {
                "lemma_floor": FLOOR_BYTES, "provenance": PROV_BYTES,
                "payload_pointers": PTR_BYTES,
                "sum": FLOOR_BYTES + PROV_BYTES + PTR_BYTES,
                "one_point_oh_five_x": int(1.05 * (FLOOR_BYTES + PROV_BYTES + PTR_BYTES)),
            },
        },
        "measurements": {
            "n_entries": n,
            "n_distinct_sigs": distinct,
            "collision_guard_holds": collision_guard,
            "sig_sha256_parent": parent_sig_sha,
            "atom_sha256_parent": parent_atom["atom_sha256"],
            "parent_atom_seconds": parent_atom["seconds"],
            "child": child,
            "child_error": child_error,
            "artifact_accounting": acct,
            "artifact_address_scan": addr_scan,
            "registry_bytes_today": 11_412_636,
            "byte_reduction_vs_registry": (11_412_636 - acct["total_bytes"]),
        },
        "checks": checks,
        "elapsed_s": round(elapsed, 1),
    }

    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    ledger = os.path.join(RESULTS, "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["D4-0"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    print(f"\nD4-0 {'PASS' if d4_pass else 'FAIL'} - "
          f"{distinct}/{n} unique signatures, "
          f"{'regen byte-identical' if regen_pass else 'REGEN MISMATCH'}, "
          f"{addr_scan['total_id_hits']} address strings, "
          f"{acct['total_bytes']} B (bar {BAR_TOTAL_BYTES})")
    print(f"wrote {RESULT_PATH} and ledger goal_gates.D4-0 in {elapsed:.1f}s")
    return 0 if d4_pass else 1


# --------------------------------------------------------------------- smoke

def smoke() -> int:
    """Seconds: a SMOKE_N-entry slice exercising every D4-0 mechanism."""
    ensure_dirs()
    print("== D4-0 smoke ==", flush=True)
    corpus, reg = build_entries()
    ids = dict(list(reg["ids"].items())[:SMOKE_N])
    lemma_index = reg["lemma_index"]
    n = len(ids)

    sigs = [sig_of(e["pos"], e["offset"]) for e in ids.values()]
    assert len(set(sigs)) == n, "collision guard broken in smoke"
    assert sigs == [sig_of(e["pos"], e["offset"]) for e in ids.values()], \
        "sig not deterministic"

    # determinism: recompute atom(sig) for a subsample twice, compare bytes
    from clay import atom  # noqa: PLC0415
    sub = sigs[:8]
    a1 = [atom(SIG_PREFIX + s).numpy().tobytes() for s in sub]
    a2 = [atom(SIG_PREFIX + s).numpy().tobytes() for s in sub]
    assert a1 == a2, "atom(sig) not deterministic"

    lemma_blob, n_lemmas = lemma_payload(lemma_index)
    acct = pack_artifact(ids, lemma_blob, n_lemmas)
    addr_scan = scan_for_address_strings()

    ok = (len(set(sigs)) == n and addr_scan["zero_address_strings"]
          and acct["total_bytes"] <= BAR_TOTAL_BYTES)
    print(f"   {n} entries, {len(set(sigs))} unique sigs, "
          f"atom deterministic on subsample", flush=True)
    print(f"   artifact {acct['total_bytes']} B, "
          f"{addr_scan['total_id_hits']} address strings", flush=True)
    print(f"   smoke {'OK' if ok else 'BROKEN'}", flush=True)
    return 0 if ok else 1


def main() -> int:
    if "--d4-child" in sys.argv:
        return run_child(smoke="--smoke" in sys.argv)
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    sys.exit(main())
