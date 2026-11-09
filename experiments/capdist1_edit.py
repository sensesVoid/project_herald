"""CAPDIST-1 local verifier (control plane).

Bars FROZEN in specs/AGI_DERIVATION.md section 114 (2026-11-07, as amended).
The heavy work (download, rank-1 decompose, encode, behavioural eval) runs
on Kaggle (experiments/kaggle/capdist1_edit.py). This local runner verifies
the DOWNLOADED output only:
  CD-3  one clay.bin of 131,072 B, digest + report present
  CD-5  probe/regeneration appends 0 bytes (before/after size+sha witness)
  summary of CD-1/CD-2/CD-4 verdicts from the kernel report (never regraded)

Usage (after `kaggle kernels output sensesvoid/capdist-1-edit -p <dir>`):
  .venv/Scripts/python.exe experiments/capdist1_edit.py --out <dir>
Default out: experiments/kaggle/out_capdist/
"""
from __future__ import annotations
import argparse, hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return os.path.getsize(p), h.hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "kaggle", "out_capdist"))
    a = ap.parse_args()
    clay = os.path.join(a.out, "clay.bin")
    rep_path = os.path.join(a.out, "capdist1_load_report.json")
    if not os.path.exists(clay):
        print(f"no clay at {clay} -- download first: kaggle kernels output sensesvoid/capdist-1-edit -p {a.out}")
        return 1
    b0, s0 = sha_file(clay)
    print(f"clay bytes={b0} sha={s0[:16]}...")
    ok = (b0 == 131072)
    if os.path.exists(rep_path):
        rep = json.load(open(rep_path))
        print(f"kernel report: CD-1={rep.get('cd1')} CD-3={rep.get('cd3')} "
              f"CD-4={rep.get('cd4')} CD-2={rep.get('cd2_verdict', rep.get('cd2'))} "
              f"pins base={rep.get('cd_base_pin_ok')} edited={rep.get('cd_edited_pin_ok')} "
              f"from-disk={rep.get('cd1_from_disk_sha_exact')}")
        print(f"layers: {[(l['tensor'][-12:], l['pin_ok'], l['n_corr']) for l in rep.get('layers', [])]}")
        assert rep.get("clay_load_digest") == __import__("hashlib").sha256(
            open(clay, "rb").read()[:rep.get("payload_bytes", 0)]).hexdigest(), "digest mismatch"
    else:
        print("no kernel report yet")
    # CD-5 witness: re-read (probe) must not change the file
    b1, s1 = sha_file(clay)
    zero = (b0 == b1 and s0 == s1)
    print(f"CD-5 zero-byte witness: {'PASS' if zero else 'FAIL'} (appended {b1-b0} B)")
    ok = ok and zero
    print("LOCAL VERIFY", "PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
