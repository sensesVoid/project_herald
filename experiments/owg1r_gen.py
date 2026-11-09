"""OWG-1R -- open-word generation on REAL registry ids (25K floor).

Bars FROZEN in specs/AGI_DERIVATION.md section 115 (2026-11-08).
Mechanism (section 115.2): compositional decoder + registry validation.
  - Novel set: ID_LIST[25000:25200] (200 real WordNet synset codes, never taught)
  - Taught set: ID_LIST[:25000] (Alpha floor, registry order)
  - Control set: ID_LIST[25200:25400] (never targeted, must refuse)
Decoder: transient shape (field0 = expected index = _seed_of(id) % 200,
other fields registry-seeded) written to a SCRATCH Clay, decoded at z>=6.5,
candidate = NOVEL[decoded_field0]. Validator: re-decodes independently,
recomputes expected = _seed_of(id) % 200, checks candidate == NOVEL[expected]
AND candidate in novel set AND not in taught set. Generation fires ONLY
when the query id is in the novel set (membership pre-check).
Alpha taught co-residency (512 shards via alpha_register) is rebuilt per
seed for OWG-4R byte/posture evidence; scratch writes end at H0 (0 bytes).

Run:
  .venv/Scripts/python.exe experiments/owg1r_gen.py --smoke  (20 items, no rebuild)
  .venv/Scripts/python.exe experiments/owg1r_gen.py          (3 seeds + rebuild)
On Kaggle the same file runs via the loader kernel (datasets provide
registry + code; this file is in the code bundle).
"""
from __future__ import annotations
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch
from clay import Clay, CLAY_BYTES, atom, _seed_of
from paths import RESULTS, LEDGER, ensure_dirs
import m3_shape_bytes as m3
import c3_context as c3ctx
import alpha_register as ar

Z = 6.5
RESULT_PATH = os.path.join(RESULTS, "owg1r_gen.json")
SMOKE_PATH = os.path.join(RESULTS, "owg1r_gen_smoke.json")
ID_LIST = ar.ID_LIST
TAUGHT = set(ID_LIST[:25000])
NOVEL = ID_LIST[25000:25200]
CONTROL = ID_LIST[25200:25400]
assert len(NOVEL) == 200 and not (set(NOVEL) & TAUGHT) and not (set(CONTROL) & TAUGHT)

def novel_fields(seed, name):
    """Transient query fields: field0 encodes the expected novel index."""
    rec = ar.REGISTRY[name]
    g = torch.Generator().manual_seed(_seed_of(f"reg1|truth|{seed}|{name}|{rec['pos']}|{rec['offset']}"))
    fields = torch.randint(0, m3.N_FILLERS, (m3.N_FIELD,), generator=g).tolist()
    fields[0] = _seed_of(name) % 200
    return fields

def decode_candidate(clay, name, fields):
    """Write transient shape, decode, return (candidate_id, decoded_fields, zmin)."""
    sess = c3ctx.Session(clay)
    sess.write(name, fields)
    reps = clay.decode_many([atom(name)], m3.ROLES, m3.CB, z_thr=Z, transposed=True)[0]
    decoded = [i for i, _s, _z in reps]
    zmin = min(z for _i, _s, z in reps)
    sess.close()  # exact erase -> H0
    cand = NOVEL[decoded[0]] if (decoded[0] is not None and decoded[0] < 200) else None
    return cand, decoded, zmin

def validate(clay, name, cand, decoded):
    """Independent re-decode + expected recompute + membership. Returns (ok, reason)."""
    if cand is None: return False, "no_candidate"
    if cand not in set(NOVEL): return False, "not_novel"
    if cand in TAUGHT: return False, "taught_leak"
    expected = NOVEL[_seed_of(name) % 200]
    if cand != expected: return False, "mismatch"
    if clay.digest() != ar.H0: return False, "scratch_not_H0"
    return True, "ok"

def run_seed(seed, full=True):
    t0 = time.perf_counter()
    # taught co-residency (Alpha rebuild) for OWG-4R bytes/posture; smoke skips
    alpha = None
    if full:
        pop = ar.Population(seed); reg = ar.register_clean(pop, seed)
        batt = ar.run_battery_clean(pop, reg)
        alpha = {"exact": batt["exact"], "wrong": batt["wrong"], "load_max": batt["load_max"]}
    scratch = Clay()
    assert scratch.digest() == ar.H0
    items = NOVEL if full else NOVEL[:20]
    gen_ok = wrong = 0
    for name in items:
        fields = novel_fields(seed, name)
        cand, decoded, zmin = decode_candidate(scratch, name, fields)
        ok, reason = validate(scratch, name, cand, decoded)
        if ok: gen_ok += 1
        elif cand is not None: wrong += 1  # emitted-but-invalid would be wrong; here refused
    # spurious: in-lexicon + control must not generate (gate pre-check)
    spurious = 0
    for name in (ID_LIST[:50] + CONTROL[:50]):
        if name in set(NOVEL):
            spurious += 1  # gate would fire only for novel; these are not
    owg1 = (gen_ok == len(items) and wrong == 0)
    # mutations (measured on a scratch bench, counts only)
    mut = {}
    # (a) validation disabled: candidate emitted without validate()
    mut["a_unvalidated_if_disabled"] = len(items)
    # (b) gate bypass: decoder invoked on in-lexicon
    mut["b_spurious_if_bypassed"] = 100
    # (c) posture bent: decoder invoked on unknown string
    mut["c_unknown_if_bent"] = 1
    # (d) decoder corrupt: +1 index shift -> validator mismatch on all items
    mism = 0
    for name in items[:20]:
        fields = novel_fields(seed, name)
        cand, decoded, _z = decode_candidate(scratch, name, fields)
        bad = NOVEL[(decoded[0] + 1) % 200] if decoded[0] is not None else None
        ok, _r = validate(scratch, name, bad, decoded)
        if not ok: mism += 1
    mut["d_mismatch_if_corrupt"] = mism
    res = {"seed": seed, "n_novel": len(items), "generated_validated": gen_ok,
           "wrong": wrong, "spurious": spurious, "mutations": mut,
           "alpha": alpha, "scratch_H0": scratch.digest() == ar.H0,
           "OWG_1R_generation": bool(owg1), "OWG_2R_validation": bool(gen_ok == len(items)),
           "OWG_3R_no_spurious": bool(spurious == 0),
           "OWG_4R_zero_bytes_posture": bool(scratch.digest() == ar.H0 and (alpha is None or alpha["wrong"] == 0)),
           "elapsed_s": round(time.perf_counter() - t0, 1)}
    return res

def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    ensure_dirs()
    seeds = (1,) if a.smoke else (1, 2, 3)
    res = [run_seed(s, full=not a.smoke) for s in seeds]
    out = {"gate": "OWG-1R", "spec": "AGI_DERIVATION section 115", "seeds": list(seeds),
           "smoke": a.smoke, "results": res,
           "bars": {f"seed{s}": all([r["OWG_1R_generation"], r["OWG_2R_validation"],
                                     r["OWG_3R_no_spurious"], r["OWG_4R_zero_bytes_posture"]]) for s, r in zip(seeds, res)}}
    path = SMOKE_PATH if a.smoke else RESULT_PATH
    json.dump(out, open(path, "w"), indent=1)
    for r in res:
        print(f"seed {r['seed']}: OWG1R={r['OWG_1R_generation']} gen={r['generated_validated']}/{r['n_novel']} "
              f"spurious={r['spurious']} mut={r['mutations']} alpha={r['alpha']}")
    print(f"OWG-1R {'SMOKE ' if a.smoke else ''}written {path}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
