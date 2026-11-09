"""CODE-1R full run -- Kaggle loader kernel (CPU).

Bars FROZEN in specs/AGI_DERIVATION.md section 118 (2026-11-09).
Same loader pattern as MATH-1R/OWG-1R/COT-1R: unpack frozen datasets, assemble
repo tree, run the landed runner byte-identical (full 3 seeds).
  code: sensesvoid/math1r-code (v7: + code1r_gen.py)
  data: sensesvoid/math1r-frozen-data (snapshot + registry, sha-pinned)
  he:   sensesvoid/code1r-he (HumanEval.bin, sha b796127e...06979ef)
Outputs to /kaggle/working: code1r_gen.json, results.json (CODE1R row), code1r_run.log
Estimated wall: ~60-90 min (per-seed Alpha rebuild + 164 compile/test gates/seed).
"""
from __future__ import annotations
import os, shutil, subprocess, sys, time, traceback
OUT = "/kaggle/working"; REPO = os.path.join(OUT, "repo")
def log(m): print(f"[CODE1R] {m}", flush=True)
def find(name):
    hits = []
    for root, _dirs, files in os.walk("/kaggle/input"):
        if name in files: hits.append(os.path.join(root, name))
    return hits
def main():
    t0 = time.time(); os.makedirs(REPO, exist_ok=True)
    log(f"inputs: {os.listdir('/kaggle/input') if os.path.exists('/kaggle/input') else 'MISSING'}")
    clay_hits = find("clay.py"); paths_hits = find("paths.py")
    exp_hits = {n: find(n) for n in ["code1r_gen.py", "alpha_register.py",
                                     "m3_shape_bytes.py", "c3_context.py"]}
    reg_hits = find("e0_registry.json")
    assert clay_hits and paths_hits and reg_hits and all(exp_hits.values()), "dataset file missing"
    os.makedirs(os.path.join(REPO, "src"), exist_ok=True)
    os.makedirs(os.path.join(REPO, "experiments"), exist_ok=True)
    shutil.copy(clay_hits[0], os.path.join(REPO, "src", "clay.py"))
    shutil.copy(paths_hits[0], os.path.join(REPO, "src", "paths.py"))
    for n, hits in exp_hits.items(): shutil.copy(hits[0], os.path.join(REPO, "experiments", n))
    os.makedirs(os.path.join(REPO, ".artifacts"), exist_ok=True)
    shutil.copy(reg_hits[0], os.path.join(REPO, ".artifacts", "e0_registry.json"))
    os.makedirs(os.path.join(REPO, ".artifacts", "humaneval"), exist_ok=True)
    os.makedirs(os.path.join(REPO, "results"), exist_ok=True)
    open(os.path.join(REPO, "results", "results.json"), "w").write("{}")
    log("tree assembled; launching full runner ...")
    logf = open(os.path.join(OUT, "code1r_run.log"), "w")
    proc = subprocess.run([sys.executable, os.path.join(REPO, "experiments", "code1r_gen.py")],
                          cwd=REPO, stdout=logf, stderr=subprocess.STDOUT)
    logf.close()
    log(f"runner exit={proc.returncode} elapsed={time.time()-t0:.1f}s")
    for rel in ["results/code1r_gen.json", "results/results.json"]:
        src = os.path.join(REPO, rel)
        if os.path.exists(src): shutil.copy(src, os.path.join(OUT, os.path.basename(rel))); log(f"copied {rel}")
    log(f"done elapsed={time.time()-t0:.1f}s")
if __name__ == "__main__":
    try: main()
    except Exception: traceback.print_exc(); raise
