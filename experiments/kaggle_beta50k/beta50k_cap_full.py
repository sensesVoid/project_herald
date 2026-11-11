"""BETA50K-CAP full run -- Kaggle loader kernel (CPU).

Bars FROZEN in specs/AGI_DERIVATION.md section 120 (2026-11-11).
Same loader pattern as MATH-1R/OWG-1R/COT-1R/E4G-1R/CODE-1R.
  code: sensesvoid/math1r-code (v11: + beta50k_cap.py)
  data: sensesvoid/math1r-frozen-data (snapshot + registry, sha-pinned)
Outputs to /kaggle/working: beta50k_cap.json, results.json (BETA50K_CAP row), beta50k_cap_run.log
Estimated wall: ~90-120 min (3 seeds x 50K registration + capability shapes).
"""
from __future__ import annotations
import os, shutil, subprocess, sys, time, traceback
OUT = "/kaggle/working"; REPO = os.path.join(OUT, "repo")
def log(m): print(f"[B50KCAP] {m}", flush=True)
def find(name):
    hits = []
    for root, _dirs, files in os.walk("/kaggle/input"):
        if name in files: hits.append(os.path.join(root, name))
    return hits
def main():
    t0 = time.time(); os.makedirs(REPO, exist_ok=True)
    log(f"inputs: {os.listdir('/kaggle/input') if os.path.exists('/kaggle/input') else 'MISSING'}")
    clay_hits = find("clay.py"); paths_hits = find("paths.py")
    exp_hits = {n: find(n) for n in ["beta50k_cap.py", "beta1_register.py", "e4g1r_base.py",
                                     "code1r_gen.py", "owg1r_gen.py",
                                     "alpha_register.py", "m3_shape_bytes.py", "c3_context.py"]}
    reg_hits = find("e0_registry.json"); snap_hits = find("main_test.jsonl")
    assert clay_hits and paths_hits and reg_hits and snap_hits and all(exp_hits.values()), "dataset file missing"
    os.makedirs(os.path.join(REPO, "src"), exist_ok=True)
    os.makedirs(os.path.join(REPO, "experiments"), exist_ok=True)
    shutil.copy(clay_hits[0], os.path.join(REPO, "src", "clay.py"))
    shutil.copy(paths_hits[0], os.path.join(REPO, "src", "paths.py"))
    for n, hits in exp_hits.items(): shutil.copy(hits[0], os.path.join(REPO, "experiments", n))
    facts_hits = find("e4g_facts.json")
    if facts_hits:
        shutil.copy(facts_hits[0], os.path.join(REPO, "experiments", "e4g_facts.json"))
    os.makedirs(os.path.join(REPO, ".artifacts"), exist_ok=True)
    shutil.copy(reg_hits[0], os.path.join(REPO, ".artifacts", "e0_registry.json"))
    wn_hits = find("data.noun")
    if wn_hits:
        os.makedirs(os.path.join(REPO, ".artifacts", "wordnet-src", "dict"), exist_ok=True)
        shutil.copy(wn_hits[0], os.path.join(REPO, ".artifacts", "wordnet-src", "dict", "data.noun"))
    os.makedirs(os.path.join(REPO, "bench_data", "math1_gsm8k"), exist_ok=True)
    shutil.copy(snap_hits[0], os.path.join(REPO, "bench_data", "math1_gsm8k", "main_test.jsonl"))
    os.makedirs(os.path.join(REPO, "results"), exist_ok=True)
    open(os.path.join(REPO, "results", "results.json"), "w").write("{}")
    log("tree assembled; launching full runner ...")
    logf = open(os.path.join(OUT, "beta50k_cap_run.log"), "w")
    proc = subprocess.run([sys.executable, os.path.join(REPO, "experiments", "beta50k_cap.py")],
                          cwd=REPO, stdout=logf, stderr=subprocess.STDOUT)
    logf.close()
    log(f"runner exit={proc.returncode} elapsed={time.time()-t0:.1f}s")
    for rel in ["results/beta50k_cap.json", "results/results.json"]:
        src = os.path.join(REPO, rel)
        if os.path.exists(src): shutil.copy(src, os.path.join(OUT, os.path.basename(rel))); log(f"copied {rel}")
    log(f"done elapsed={time.time()-t0:.1f}s")
if __name__ == "__main__":
    try: main()
    except Exception: traceback.print_exc(); raise
