"""MATH-1R full run -- Kaggle loader kernel (CPU).

Bars FROZEN in specs/AGI_DERIVATION.md section 112 (2026-10-26, as drafted).
This kernel is a LOADER, not a reimplementation: it unpacks two frozen
datasets and runs the landed runner byte-identical:
  code: sensesvoid/math1r-code (src/clay.py torchhd-free parity patch +
        src/paths.py + experiments/{math1_gsm8k,x1_thinker,x2_math,
        alpha_register,m3_shape_bytes,c3_context}.py)
  data: sensesvoid/math1r-frozen-data (bench_data/math1_gsm8k snapshot sha
        f3b5b74c... + .artifacts/e0_registry.json sha b4b8fe7c...)
Repo tree is assembled at /kaggle/working/repo (paths.py ROOT-relative),
then `experiments/math1_gsm8k.py` runs full (3 seeds, no --smoke).
Outputs copied to /kaggle/working for `kernels output` download:
  math1_gsm8k.json, capdist... no: results.json (MATH1R ledger row),
  math1r_run.log
Estimated wall: ~80 min (seed1 measured 1,623 s locally incl. Alpha rebuild).
"""
from __future__ import annotations
import glob, os, shutil, subprocess, sys, time, traceback

OUT = "/kaggle/working"
REPO = os.path.join(OUT, "repo")

def log(m): print(f"[MATH1R] {m}", flush=True)

def find(name):
    hits = []
    for root, _dirs, files in os.walk("/kaggle/input"):
        if name in files:
            hits.append(os.path.join(root, name))
    return hits

def main():
    t0 = time.time()
    os.makedirs(REPO, exist_ok=True)
    log(f"inputs: {os.listdir('/kaggle/input') if os.path.exists('/kaggle/input') else 'MISSING'}")
    # assemble repo tree (locate by filename, structure-independent)
    clay_hits = find("clay.py"); paths_hits = find("paths.py")
    exp_hits = {n: find(n) for n in ["math1_gsm8k.py", "x1_thinker.py", "x2_math.py",
                                     "alpha_register.py", "m3_shape_bytes.py", "c3_context.py"]}
    snap_hits = find("main_test.jsonl"); reg_hits = find("e0_registry.json")
    log(f"found clay={clay_hits} snap={snap_hits} reg={reg_hits} exp={{k: len(v) for k, v in exp_hits.items()}}")
    assert clay_hits and paths_hits and snap_hits and reg_hits and all(exp_hits.values()), "dataset file missing"
    os.makedirs(os.path.join(REPO, "src"), exist_ok=True)
    os.makedirs(os.path.join(REPO, "experiments"), exist_ok=True)
    shutil.copy(clay_hits[0], os.path.join(REPO, "src", "clay.py"))
    shutil.copy(paths_hits[0], os.path.join(REPO, "src", "paths.py"))
    for n, hits in exp_hits.items():
        shutil.copy(hits[0], os.path.join(REPO, "experiments", n))
    os.makedirs(os.path.join(REPO, "bench_data", "math1_gsm8k"), exist_ok=True)
    shutil.copy(snap_hits[0], os.path.join(REPO, "bench_data", "math1_gsm8k", "main_test.jsonl"))
    os.makedirs(os.path.join(REPO, ".artifacts"), exist_ok=True)
    shutil.copy(reg_hits[0], os.path.join(REPO, ".artifacts", "e0_registry.json"))
    log("tree assembled; launching full runner (3 seeds, ~80 min expected) ...")
    logf = open(os.path.join(OUT, "math1r_run.log"), "w")
    proc = subprocess.run([sys.executable, os.path.join(REPO, "experiments", "math1_gsm8k.py")],
                          cwd=REPO, stdout=logf, stderr=subprocess.STDOUT)
    logf.close()
    log(f"runner exit={proc.returncode} elapsed={time.time()-t0:.1f}s")
    # collect outputs to /kaggle/working root for download
    for rel in ["results/math1_gsm8k.json", "results/results.json"]:
        src = os.path.join(REPO, rel)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(OUT, os.path.basename(rel)))
            log(f"copied {rel}")
        else:
            log(f"MISSING {rel}")
    log(f"done elapsed={time.time()-t0:.1f}s")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise
