"""B3 tooling - the Python-reference freeze manifest (Build phase; B1
ruling 3).

Owner rulings 2026-10-24 (all three adopted as recommended):
  (1) The frozen Python reference is FREEZE-IN-PLACE - the 7 files below,
      NO promotion to src/: x28's WiRULE rule state is module-level, so a
      shim + direct-import dual module identity is a real state hazard;
      the manifest's content-sha is all the Rust port ever consumes.
  (2) The registration pipeline is FINALIZED-BY-MEASUREMENT:
      experiments/sr1_verify.py IS the pipeline (arrive -> corroborate ->
      dedup/merge -> register-at-0-bytes -> byte-neutrality -> refusal
      ladder) and enters the freeze set; no src/registration.py
      duplicate. True 3-source corroboration is a Registration-phase
      gate EXTENDING the measured pattern.
  (3) The freeze artifact is this manifest + ledger key
      build_phase.python_reference_freeze + board card + sqac teach
      `pyref-freeze` + git tag python-ref-freeze-<date>.

NOT a gate (no bars): bookkeeping the B3 landing runs. It refuses to
run before the SR1 artifact exists (B3 follows the landing) and
refuses to overwrite an existing manifest - a re-run IS a new disclosed
Build landing (repair law), never a silent rewrite.

REPAIR LAW (post-freeze): any edit of a frozen file is published as a
NEW Build landing with a fresh sweep (results/build_sweep.json); never
a silent edit, never a regrade of landed gates.

Run: .venv/Scripts/python.exe experiments/pyref_freeze.py
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess  # noqa: F401  (kept out of the hot path; tag made by hand)
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

RESULT_PATH = os.path.join(ROOT, "results", "python_reference_freeze.json")
SR1_RESULT = os.path.join(ROOT, "results", "sr1_verify.json")

FROZEN = [
    "src/clay.py",
    "src/paths.py",
    "src/recall_fresh.py",
    "experiments/m3_shape_bytes.py",
    "experiments/c3_context.py",
    "experiments/x28_wirule.py",
    "experiments/decide_stage.py",
]
MAYBE = [  # enters the set iff landed by freeze time (B1 ruling 2)
    ("experiments/sr1_verify.py", "registration pipeline (measured; B1 ruling 2)"),
]

EXCLUDED = [
    "the ~100 landed gate runners (evidence generators; keep evolving "
    "through Registration/Ladderization)",
    "benchmark/corpus data and artifacts (.artifacts/, results/*.json contents)",
    "experiments/gates.py - a gate runner (T0), NOT shared machinery",
    "experiments/smoke.py - printer-path hygiene; the sweep drives each "
    "landed runner's own --smoke mode",
]


def main() -> int:
    if not os.path.exists(SR1_RESULT):
        print("refuse: results/sr1_verify.json does not exist yet - B3 "
              "follows the SR1 landing (B1 ruling 2 puts the pipeline's "
              "measured implementation INTO the freeze set)")
        return 1
    if os.path.exists(RESULT_PATH):
        print("refuse: manifest already exists - a re-run is a NEW "
              "disclosed Build landing (repair law), never a silent "
              "rewrite")
        return 1
    file_set = []
    for p in FROZEN:
        full = os.path.join(ROOT, p)
        if not os.path.exists(full):
            print(f"refuse: frozen file missing: {p}")
            return 1
        raw = open(full, "rb").read()
        file_set.append({"path": p, "sha256": hashlib.sha256(raw).hexdigest(),
                         "bytes": len(raw), "lines": len(raw.splitlines()),
                         "role": "substrate/machinery (frozen)"})
    for p, role in MAYBE:
        full = os.path.join(ROOT, p)
        if not os.path.exists(full):
            print(f"refuse: {p} missing (expected landed)")
            return 1
        raw = open(full, "rb").read()
        file_set.append({"path": p, "sha256": hashlib.sha256(raw).hexdigest(),
                         "bytes": len(raw), "lines": len(raw.splitlines()),
                         "role": role})
    manifest = {
        "artifact": "python_reference_freeze",
        "generation": 1,
        "phase": "Build/B3",
        "date": datetime.now().isoformat(timespec="seconds"),
        "file_set": file_set,
        "excluded": EXCLUDED,
        "repair_law": "any post-freeze edit of a frozen file = a NEW "
                      "disclosed Build landing + full sweep re-run "
                      "(results/build_sweep.json); never a silent edit, "
                      "never a regrade of landed gates",
        "sweep_reference": "results/build_sweep.json (B2)",
        "styled_tag": "python-ref-freeze-"
                      + datetime.now().strftime("%Y-%m-%d"),
    }
    os.makedirs(os.path.dirname(RESULT_PATH), exist_ok=True)
    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1, ensure_ascii=False)
    print(f"Python-reference freeze manifest written: {RESULT_PATH}")
    for e in file_set:
        print(f"  {e['path']}  sha256 {e['sha256'][:16]}...  "
              f"{e['bytes']:,} B  {e['lines']} lines")
    print("next: ledger key build_phase.python_reference_freeze, board "
          "card, sqac teach pyref-freeze, git tag (by hand).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
