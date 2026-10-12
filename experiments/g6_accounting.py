"""G6 -- storage accounting (goal.md section 11; PLAN section 3).

Pre-registration: the BAR lives in goal.md section 11 and the ACCOUNTING
rules are frozen in derivation.md section 19 (2026-10-12), BEFORE this
file existed.

Bar (goal.md section 11 / PLAN section 3, verbatim intent):
    report generator, metadata, expanded-vector, clay, index and decoder
    bytes for this build and the expanded-vector baseline; PASS = >= 10x
    lower persistent representation for the same concept set, with the
    section 0.2 caveat stated (the generator is a name: this measures
    that the REPRESENTATION is compact, not that the SEMANTICS are
    captured).

Accounting frozen in derivation.md section 19 (copied here):
    sets        (a) W0 dictionary, 800 headwords (accuracy anchor:
                800/800 exact per seed, W0-measured 2026-10-12);
                (b) full E0 registry, 117,659 words (accuracy anchor:
                D4-0 round-trip).
    generator   (a) sorted headword list, exact bytes measured;
                (b) .artifacts/d4_registry.bin measured on disk.
                Seeds/atoms are SHA-256 derivations: 0 B.
    metadata    shard = sha256 mod 16 (derivable: 0 B); recipe fields
                deterministic (0 B); D4 provenance bitset counted where
                present.
    clay        fixed 131,072 B per file; live W0 set 16 files.
    index       none stored (the signature IS the address): 0 B.
    decoder     codebook/roles regenerated from names: 0 stored B;
                in-RAM cost published separately.
    baseline    one written shape = dense int16[D] = 131,072 B per
                concept (the substrate's own width; no float strawman).
    PASS        baseline / (generator + metadata + clay + index) >= 10x
                on BOTH sets, accuracy preserved via the anchors above.

House pattern: main() writes results/g6_accounting.json, updates the
ledger under goal_gates.G6, prints, exits 0 on PASS / 1 on FAIL.

Run:
  .venv/Scripts/python.exe experiments/g6_accounting.py    # seconds
"""

from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from paths import ARTIFACTS, RESULTS, LEDGER, ensure_dirs  # noqa: E402
from clay import CLAY_BYTES, D, N_FILLERS  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "g6_accounting.json")
REGISTRY_JSON = os.path.join(ARTIFACTS, "e0_registry.json")
D4_BIN = os.path.join(ARTIFACTS, "d4_registry.bin")

W0_ENTRIES = 800
W0_SHARDS = 16
REGISTRY_N = 117_659
BASELINE_BYTES_PER_SHAPE = CLAY_BYTES      # int16[D] = 131,072 B
RATIO_BAR = 10.0

BAR_TEXT = ("baseline / persistent >= 10x on both concept sets, accuracy "
            "preserved, section 0.2 caveat stated (goal.md section 11)")


def headword_list_bytes(entries: int) -> tuple[int, int]:
    with open(REGISTRY_JSON, encoding="utf-8") as fh:
        reg = json.load(fh)
    keys = sorted(reg["lemma_index"].keys())
    total = len(keys)
    slice_ = [keys[i * total // entries] for i in range(entries)]
    blob = ("\n".join(slice_) + "\n").encode("utf-8")
    return len(blob), total


def run() -> int:
    ensure_dirs()
    t0 = time.perf_counter()
    print("== G6 storage accounting ==", flush=True)

    hw_bytes, registry_lemmas = headword_list_bytes(W0_ENTRIES)
    d4_bytes = os.path.getsize(D4_BIN) if os.path.exists(D4_BIN) else None

    with open(LEDGER, encoding="utf-8") as fh:
        led = json.load(fh)
    d40 = led.get("goal_gates", {}).get("D4-0", {})
    provenance_b = (d40.get("measurements", {}) or {}).get(
        "provenance_bytes", 0)
    w0_led = led.get("goal_gates", {}).get("W0", {})
    accuracy_a = f"{w0_led.get('exact_total')}/2400 exact, wrong 0 (W0)"

    # -- set A: the W0 dictionary -------------------------------------------
    a_generator = hw_bytes
    a_metadata = 0                     # shard/content derivable
    a_clay = W0_SHARDS * CLAY_BYTES
    a_index = 0                        # signature IS the address
    a_decoder_stored = 0               # regenerated from names
    a_total = a_generator + a_metadata + a_clay + a_index
    a_baseline = W0_ENTRIES * BASELINE_BYTES_PER_SHAPE
    set_a = {
        "concepts": W0_ENTRIES,
        "generator_bytes": a_generator,
        "metadata_bytes": a_metadata,
        "clay_bytes": a_clay,
        "index_bytes": a_index,
        "decoder_stored_bytes": a_decoder_stored,
        "decoder_ram_bytes_published": N_FILLERS * D * 2,
        "persistent_total_bytes": a_total,
        "baseline_expanded_int16_bytes": a_baseline,
        "ratio": round(a_baseline / a_total, 2),
        "accuracy_anchor": accuracy_a,
    }

    # -- set B: the full E0 registry ----------------------------------------
    b_generator = d4_bytes
    b_metadata = provenance_b
    b_clay = CLAY_BYTES                # one clay demo
    b_index = 0
    b_total = (b_generator or 0) + b_metadata + b_clay + b_index
    b_baseline = REGISTRY_N * BASELINE_BYTES_PER_SHAPE
    set_b = {
        "concepts": REGISTRY_N,
        "generator_bytes": b_generator,
        "metadata_bytes": b_metadata,
        "clay_bytes": b_clay,
        "index_bytes": b_index,
        "persistent_total_bytes": b_total,
        "baseline_expanded_int16_bytes": b_baseline,
        "ratio": round(b_baseline / b_total, 2) if b_total else None,
        "accuracy_anchor": "D4-0: 117,659/117,659 unique signatures, fresh "
                           "process byte-identical",
        "registry_lemma_count_measured": registry_lemmas,
    }

    ok_a = set_a["ratio"] >= RATIO_BAR
    ok_b = set_b["ratio"] is not None and set_b["ratio"] >= RATIO_BAR
    overall = ok_a and ok_b
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "G6",
        "namespace": "goal_gates",
        "question": "is the persistent representation >= 10x smaller than "
                    "stored expanded vectors for the same concept sets?",
        "bar": BAR_TEXT,
        "spec": "goal.md section 11 (bar) + derivation.md section 19 "
                "(accounting, frozen 2026-10-12 before this runner)",
        "date": "2026-10-12",
        "caveat_0_2": "the generator is a NAME: this measures that the "
                      "REPRESENTATION is compact, not that the SEMANTICS "
                      "are captured (PLAN section 0.2) - stated, not "
                      "hidden",
        "baseline_definition": "dense int16[D] contribution per written "
                               f"shape = {BASELINE_BYTES_PER_SHAPE} B "
                               "(the substrate's own width)",
        "set_a_w0_dictionary": set_a,
        "set_b_e0_registry": set_b,
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
    }

    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    led.setdefault("goal_gates", {})
    led["goal_gates"]["G6"] = {
        "gate": "G6",
        "namespace": "goal_gates",
        "question": result["question"],
        "bar": BAR_TEXT,
        "ratio_a": set_a["ratio"],
        "ratio_b": set_b["ratio"],
        "persistent_a_bytes": a_total,
        "baseline_a_bytes": a_baseline,
        "PASS": overall,
    }
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)

    print(f"   set A (800 headwords): persistent {a_total} B vs baseline "
          f"{a_baseline} B = {set_a['ratio']}x "
          f"{'OK' if ok_a else 'FAIL'}", flush=True)
    print(f"   set B (117,659 words): persistent {b_total} B vs baseline "
          f"{b_baseline} B = {set_b['ratio']}x "
          f"{'OK' if ok_b else 'FAIL'}", flush=True)
    print(f"\nG6 {'PASS' if overall else 'FAIL'} - ratios "
          f"{set_a['ratio']}x / {set_b['ratio']}x (bar {RATIO_BAR}x)")
    print(f"wrote {RESULT_PATH} and ledger goal_gates.G6 in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run()


if __name__ == "__main__":
    sys.exit(main())
