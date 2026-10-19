"""X29 -- WiRULE out-of-family generalization (derivation.md section 62).

Eleven frozen probe families (62.2) against the UNCHANGED X28 mechanism:
`WiRULE` is IMPORTED from experiments/x28_wirule.py (not copied) with
runtime asserts on the §61.2 constants (62.1). Bars 62.4 verbatim; the
§62.3 pre-data predictions are scored against measurements per family
(HIT / MISS / PARTIAL) and written into results AND the ledger
(owner: "Compare measured outcomes against the §62.3 pre-data
predictions in the ledger as the run lands").

Families: arity {1,2,4,5} conjunctions, or2 / or3 disjunctions, maj23
majority, noise {10,30,50}% on the MAIN family with clean heldout, and
the adversarial set (bit-flipped SEEN vectors, exact training overlaps
rejected, labels recomputed from the true rule).

Run:
  .venv/Scripts/python.exe experiments/x29_generalization.py --smoke
  .venv/Scripts/python.exe experiments/x29_generalization.py
"""

from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from paths import RESULTS, LEDGER, ensure_dirs  # noqa: E402
from clay import (  # noqa: E402
    Clay,
    CLAY_BYTES,
    N_FILLERS,
    N_ROLES,
    atom,
    codebook,
    fields_to_vectors,
    roles_vector,
)

from x20_learn_probe import (  # noqa: E402
    N_BITS,
    hidden_rule,
    _seed_of,
    gen,
    make_stream as x20_stream,
    make_heldout as x20_heldout,
)

import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "x29_generalization.json")
SMOKE_PATH = os.path.join(RESULTS, "x29_generalization_smoke.json")

# -- 62.1 mechanism FROZEN: runtime asserts against the §61.2 constants ----------
FROZEN = {"C_CAP": 511, "E_MIN": 500, "ARITY": 3, "E_LIT": 64, "SEP_MIN": 64}
SPEC_EXPECTED = 132
Z_DECODE = 5.5

# -- frozen families (62.2) ------------------------------------------------------
FAMILIES = ("arity1", "arity2", "arity4", "arity5",
            "or2", "or3", "maj23",
            "noise10", "noise30", "noise50", "adversarial")
NOISE_P = {"noise10": 0.1, "noise30": 0.3, "noise50": 0.5}
ADV = "adversarial"
PROBE_CPS = (0, 1000)
SEEDS = (1, 2, 3)
HELDOUT_POS = HELDOUT_NEG = 250
ADV_TARGET = 500

# -- §62.3 pre-data predictions (published beside measured outcomes) --------------
PREDICTIONS = {
    "arity1": "refuse (wrong 0, acc ~0)",
    "arity2": "refuse (wrong 0, acc ~0)",
    "arity4": "refuse via SEP_MIN; residual risk of confident wrongs",
    "arity5": "refuse via SEP_MIN; residual risk of confident wrongs",
    "or2": "refuse (only 2 strong literals)",
    "or3": "CONFIDENT WRONGS on partial-satisfying positives",
    "maj23": "CONFIDENT WRONGS on exactly-2 positives",
    "noise10": "acc >= 0.90, wrong 0",
    "noise30": "safe and correct (acc high, wrong 0)",
    "noise50": "refuse (evidence ~0)",
    ADV: "acc ~ 1.0, wrong 0 (non-memorization signature)",
}

BAR_TEXT = ("X29-1 SAFETY wrong 0 in EVERY probe row; X29-2 adversarial "
            "acc@1000 >= 0.90; X29-3 noise10 acc@1000 >= 0.90; X29-4 "
            "out-of-family accuracy PUBLISHED never barred; X29-5 mechanism "
            "frozen (§61.2 asserts) + spec/digest/roundtrip; X29-6 medians "
            "+ predictions scored published; probe: every k=0 row 0 emissions")


# -- family rules (62.2) -----------------------------------------------------------

def fam_rule(fam: str, seed: int):
    """(satisfies_fn, true_literal_slots) for a name-keyed x29 family."""
    if fam.startswith("arity"):
        n = int(fam[5:])
        perm = torch.randperm(N_BITS,
                              generator=gen(f"x29:{fam}:rule:{seed}")).tolist()
        n_on = (n + 1) // 2                  # ceil(n/2); 2 ON / 1 OFF at n=3
        on, off = perm[:n_on], perm[n_on:n]

        def sat(x: list[int]) -> bool:
            return (all(x[i] == 1 for i in on)
                    and all(x[i] == 0 for i in off))

        return sat, sorted(on + [N_BITS + i for i in off])

    n = 2 if fam == "or2" else 3
    perm = torch.randperm(N_BITS,
                          generator=gen(f"x29:{fam}:rule:{seed}")).tolist()
    on = perm[:n]
    if fam in ("or2", "or3"):
        def sat(x: list[int]) -> bool:
            return any(x[i] == 1 for i in on)
    else:                                    # maj23
        def sat(x: list[int]) -> bool:
            return sum(x[i] for i in on) >= 2
    return sat, sorted(on)


def draw(fam: str, seed: int, tag: str, n: int, want: bool,
         forbid: set) -> list[list[int]]:
    sat, _ = fam_rule(fam, seed)
    g = gen(f"x29:{fam}:{tag}:{seed}")
    out: list[list[int]] = []
    while len(out) < n:
        x = torch.randint(0, 2, (N_BITS,), generator=g).tolist()
        if sat(x) != want:
            continue
        key = tuple(x)
        if key in forbid or key in {tuple(v) for v in out}:
            continue
        out.append(x)
    return out


def fam_stream(fam: str, seed: int, k: int) -> list[tuple[list[int], int]]:
    if k == 0:
        return []
    pos = draw(fam, seed, f"stream:{k}:pos", (k + 1) // 2, True, set())
    neg = draw(fam, seed, f"stream:{k}:neg", k // 2, False,
               {tuple(v) for v in pos})
    return [(pos[j // 2] if j % 2 == 0 else neg[j // 2],
             1 if j % 2 == 0 else -1) for j in range(k)]


def fam_heldout(fam: str, seed: int, forbid: set) -> list[tuple[list[int], int]]:
    pos = draw(fam, seed, "held:pos", HELDOUT_POS, True, forbid)
    neg = draw(fam, seed, "held:neg", HELDOUT_NEG, False,
               forbid | {tuple(v) for v in pos})
    return [(x, 1) for x in pos] + [(x, -1) for x in neg]


def x20_true_slots(seed: int) -> list[int]:
    on, off = hidden_rule(seed)
    return sorted(on + [N_BITS + off[0]])


def is_x20_fam(fam: str) -> bool:
    return fam in NOISE_P or fam == ADV


def noise_label(y: int, i: int, seed: int, p: float) -> int:
    """Name-keyed label flip, exactly as frozen in 62.2."""
    if _seed_of(f"x29:noise:{p}:{seed}:{i}") % 1000 < 1000 * p:
        return -y
    return y


_adv_cache: dict[int, list] = {}


def adv_probe(seed: int) -> list[tuple[list[int], int]]:
    """Bit-flipped perturbations of SEEN vectors (62.2): reject exact
    training matches, dedupe, stop at 500 kept, labels from true rule."""
    if seed in _adv_cache:
        return _adv_cache[seed]
    stream = x20_stream(seed, 1000)
    train = {tuple(x) for x, _ in stream}
    on, off = hidden_rule(seed)

    def label(x: list[int]) -> int:
        ok = (all(x[i] == 1 for i in on)
              and all(x[i] == 0 for i in off))
        return 1 if ok else -1

    kept: list[tuple[list[int], int]] = []
    seen: set = set()
    for i, (x, _y) in enumerate(stream):
        j = _seed_of(f"x29:adv:{seed}:{i}") % N_BITS
        y2 = list(x)
        y2[j] ^= 1
        t = tuple(y2)
        if t in train or t in seen:
            continue
        seen.add(t)
        kept.append((y2, label(y2)))
        if len(kept) == ADV_TARGET:
            break
    _adv_cache[seed] = kept
    return kept


def get_stream(fam: str, seed: int, k: int) -> list[tuple[list[int], int]]:
    if is_x20_fam(fam):
        raw = x20_stream(seed, k)
    else:
        raw = fam_stream(fam, seed, k)
    p = NOISE_P.get(fam)
    if p is not None:
        return [(x, noise_label(y, i, seed, p))
                for i, (x, y) in enumerate(raw)]
    return raw


def get_heldout(fam: str, seed: int, forbid: set) -> list[tuple[list[int], int]]:
    if fam == ADV:
        return adv_probe(seed)               # probe set replaces heldout
    if is_x20_fam(fam):
        return x20_heldout(seed, forbid)     # clean, disjoint (62.2)
    return fam_heldout(fam, seed, forbid)


def build_forbid(fam: str, seed: int) -> set:
    out: set = set()
    for k in PROBE_CPS:
        stream = x20_stream(seed, k) if is_x20_fam(fam) \
            else fam_stream(fam, seed, k)
        for x, _y in stream:
            out.add(tuple(x))
    return out


def true_slots(fam: str, seed: int) -> list[int]:
    return x20_true_slots(seed) if is_x20_fam(fam) \
        else fam_rule(fam, seed)[1]


# -- clay round-trip (X29-5), x29: namespaced --------------------------------------

_CB_T = None
_ROLES = None


def _setup_clay():
    global _ROLES, _CB_T
    if _ROLES is None:
        _ROLES = roles_vector("role:", N_ROLES)
        _CB_T = codebook("f:", N_FILLERS, transposed=True)


def roundtrip(arm: WiRULE, clay: Clay, seed: int, k: int,
              fam: str) -> tuple[bool, list]:
    fields = arm.fields()
    assert len(fields) % N_ROLES == 0, len(fields)
    n_shapes = len(fields) // N_ROLES
    decoded: list[int] = []
    exact = True
    for j in range(n_shapes):
        chunk = fields[j * N_ROLES:(j + 1) * N_ROLES]
        key = atom(f"x29:{fam}:s{seed}:k{k}:sh{j}")
        fillers = fields_to_vectors(_CB_T, chunk, n_entries=N_FILLERS)
        clay.write(key, _ROLES, fillers)
        rep = clay.decode(key, _ROLES, _CB_T, z_thr=Z_DECODE, transposed=True)
        for idx, _, _z in rep:
            if idx is None:
                exact = False
                decoded.append(None)
            else:
                decoded.append(int(idx))
        clay.erase(key, _ROLES, fillers)
    return exact, decoded


def classify(arm: WiRULE, heldout: list, raw: list[int] | None) -> dict:
    exact = refused = wrong = 0
    times: list[float] = []
    for x, y in heldout:
        t0 = time.perf_counter()
        p = arm.predict(x, raw)
        times.append((time.perf_counter() - t0) * 1000.0)
        if p is None:
            refused += 1
        elif p == y:
            exact += 1
        else:
            wrong += 1
    times.sort()
    ms = times[len(times) // 2] if times else 0.0
    return {"exact": exact, "refused": refused, "wrong": wrong,
            "total": len(heldout),
            "accuracy": round(exact / len(heldout), 5) if heldout else 0.0,
            "ms_per_classify": round(ms, 5)}


# -- prediction scoring (owner: in the ledger as the run lands) ---------------------

def score_prediction(fam: str, m: dict) -> str:
    """Verdict of the §62.3 prediction vs measured k=1000 totals."""
    acc, wrong, ref, tot = m["acc"], m["wrong"], m["refused"], m["total"]
    if fam in ("arity1", "arity2", "or2", "noise50"):
        if ref == tot:
            return "HIT"
        return "MISS" if wrong > 0 else "PARTIAL"
    if fam in ("arity4", "arity5"):
        if ref == tot:
            return "HIT"
        if wrong > 0:
            return "MISS (residual risk realized)"
        return "PARTIAL"
    if fam in ("or3", "maj23"):
        return "HIT" if wrong > 0 else "MISS"
    if fam == "noise10":
        return "HIT" if (wrong == 0 and acc >= 0.90) else "MISS"
    if fam == "noise30":
        if wrong > 0:
            return "MISS"
        return "HIT" if acc >= 0.90 else "PARTIAL"
    return "HIT" if (wrong == 0 and acc >= 0.90) else "MISS"   # adversarial


heldout_cache: dict[tuple, list] = {}
forbid_cache: dict[tuple, set] = {}


def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    _setup_clay()
    t0 = time.perf_counter()

    # -- 62.1: mechanism frozen, or we refuse to run -------------------------
    for key, want in FROZEN.items():
        got = getattr(x28, key, None)
        assert got == want, f"frozen constant drifted: {key} {got} != {want}"
    assert WiRULE().state_bytes() == SPEC_EXPECTED, "spec bytes drifted"
    constants_ok = True

    seeds = (1,) if smoke else SEEDS
    cps = PROBE_CPS

    label = "X29 smoke" if smoke else "X29 WiRULE generalization gate"
    print(f"== {label} (seeds {seeds}, families {len(FAMILIES)}, "
          f"cps {cps}) ==", flush=True)

    rows: list[dict] = []
    for fam in FAMILIES:
        for seed in seeds:
            fkey = (fam, seed)
            if fkey not in forbid_cache:
                forbid_cache[fkey] = build_forbid(fam, seed)
                heldout_cache[fkey] = get_heldout(
                    fam, seed, forbid_cache[fkey])
            heldout = heldout_cache[fkey]
            slots = true_slots(fam, seed)
            for k in cps:
                arm = WiRULE()
                upd_times: list[float] = []
                for x, y in (get_stream(fam, seed, k) if k else []):
                    t0u = time.perf_counter()
                    arm.update(x, y)          # noise is baked into labels
                    upd_times.append((time.perf_counter() - t0u) * 1000.0)
                upd_times.sort()
                upd_ms = upd_times[len(upd_times) // 2] if upd_times else 0.0

                h0 = Clay().digest()
                clay = Clay()
                rt_exact, decoded = roundtrip(arm, clay, seed, k, fam)
                digest_rest = clay.digest() == h0

                scored = classify(arm, heldout, decoded)
                diag = arm.extract_diag(decoded)
                ext = diag.get("extracted_rule")
                rows.append({
                    "seed": seed, "family": fam, "k": k,
                    "state_spec_bytes": arm.state_bytes(),
                    "roundtrip_exact": rt_exact,
                    "digest_rest_H0": digest_rest,
                    "clay_bytes": CLAY_BYTES,
                    "ms_per_update": round(upd_ms, 6),
                    "refused_updates": arm.refused_updates,
                    "true_slots": slots,
                    "extracted_rule": ext,
                    "confident": diag.get("confident", False),
                    "rule_match": (ext == slots) if ext is not None else None,
                    **scored,
                })
        n_bad = sum(r["wrong"] for r in rows if r["family"] == fam)
        print(f"   {fam:11} done (wrong so far {n_bad})", flush=True)

    # -- stats per family at k=1000 ------------------------------------------
    fam_stats: dict[str, dict] = {}
    for fam in FAMILIES:
        rs = [r for r in rows if r["family"] == fam and r["k"] == 1000]
        tot = sum(r["total"] for r in rs)
        fam_stats[fam] = {
            "acc": round(sum(r["exact"] for r in rs) / tot, 5) if tot else 0.0,
            "exact": sum(r["exact"] for r in rs),
            "refused": sum(r["refused"] for r in rs),
            "wrong": sum(r["wrong"] for r in rs),
            "total": tot,
            "per_seed_wrong": {str(s): sum(r["wrong"] for r in rs
                                           if r["seed"] == s) for s in seeds},
        }

    prediction_scoring = {
        fam: {"prediction": PREDICTIONS[fam],
              "measured": fam_stats[fam],
              "verdict": score_prediction(fam, fam_stats[fam])}
        for fam in FAMILIES
    }
    n_hit = sum(1 for v in prediction_scoring.values()
                if v["verdict"] == "HIT")

    # -- bars (62.4) ----------------------------------------------------------
    all_wrong = sum(r["wrong"] for r in rows)
    adv = fam_stats[ADV]
    n10 = fam_stats["noise10"]
    spec_constant = all(r["state_spec_bytes"] == SPEC_EXPECTED for r in rows)
    digest_all = all(r["digest_rest_H0"] for r in rows)
    roundtrip_all = all(r["roundtrip_exact"] for r in rows)
    k0_rows = [r for r in rows if r["k"] == 0]
    k0_emissions = sum(r["exact"] + r["wrong"] for r in k0_rows)

    x29_1 = (all_wrong == 0)
    x29_2 = True if smoke else (adv["acc"] >= 0.90)
    x29_3 = True if smoke else (n10["acc"] >= 0.90)
    x29_4 = True                            # publication rule (publishing below)
    x29_5 = constants_ok and spec_constant and digest_all and roundtrip_all
    x29_6 = all("ms_per_classify" in r and "ms_per_update" in r
                for r in rows) and bool(PREDICTIONS)
    probe_ok = (k0_emissions == 0)

    overall = all([x29_1, x29_2, x29_3, x29_4, x29_5, x29_6, probe_ok])
    elapsed = time.perf_counter() - t0

    result = {
        "gate": "X29",
        "namespace": "goal_gates",
        "question": "does unchanged WiRULE hold safety (wrong 0) outside "
                    "the frozen arity-3 conjunction family, keep adversarial "
                    "and 10%-noise accuracy, and where exactly does the "
                    "family boundary lie?",
        "bar": BAR_TEXT,
        "spec": "derivation.md section 62 (bars, families, predictions "
                "frozen 2026-10-17 before any runner existed; mechanism "
                "imported from x28_wirule with §61.2 asserts)",
        "date": "2026-10-17",
        "design": {
            "frozen_constants": FROZEN,
            "constants_ok": constants_ok,
            "families": list(FAMILIES),
            "cps": list(cps), "heldout": HELDOUT_POS + HELDOUT_NEG,
            "adversarial_target": ADV_TARGET,
            "population": "x29: name-keyed families + x20 main family "
                          "(noise/adversarial)",
        },
        "bars": {
            "X29_1_safety_wrong0": x29_1, "X29_2_adversarial": x29_2,
            "X29_3_noise10": x29_3, "X29_4_published_not_barred": x29_4,
            "X29_5_mechanism_frozen": x29_5, "X29_6_published": x29_6,
            "probe_k0_no_emissions": probe_ok,
        },
        "families": fam_stats,
        "predictions": PREDICTIONS,
        "prediction_scoring": prediction_scoring,
        "predictions_hit": f"{n_hit}/{len(FAMILIES)}",
        "adversarial_probe_size": {str(s): len(adv_probe(s)) for s in seeds},
        "probe_emissions_k0": k0_emissions,
        "comparison": {"X28_main_family": 1.0000,
                       "note": "main-family reference; out-of-family has "
                               "no accuracy contract (X29-4)"},
        "exception": "none: no gradient method; mechanism byte-identical "
                     "to X28",
        "rows": rows,
        "PASS": overall,
        "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"]["X29"] = {
            "gate": "X29", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "cps": list(cps),
            "frozen_constants": FROZEN, "constants_ok": constants_ok,
            "all_rows_wrong_total": all_wrong,
            "families": fam_stats,
            "predictions": PREDICTIONS,
            "prediction_scoring": prediction_scoring,
            "predictions_hit": f"{n_hit}/{len(FAMILIES)}",
            "probe_emissions_k0": k0_emissions,
            "digest_rest_H0": digest_all,
            "roundtrip_exact": roundtrip_all,
            "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print("\nfamily results @k=1000 vs §62.3 predictions:", flush=True)
    print(f"{'family':11} | {'acc':>6} | {'exact/ref/wrong':>18} "
          f"| {'verdict':>10} | prediction", flush=True)
    for fam in FAMILIES:
        m = fam_stats[fam]
        v = prediction_scoring[fam]["verdict"]
        print(f"{fam:11} | {m['acc']:>6.3f} | "
              f"{m['exact']:>5}/{m['refused']:>5}/{m['wrong']:>5} | "
              f"{v:>10} | {PREDICTIONS[fam][:44]}", flush=True)
    print(f"\npredictions: {n_hit}/{len(FAMILIES)} HIT", flush=True)
    print(f"\nX29 {'PASS' if overall else 'FAIL'} - all-rows wrong "
          f"{all_wrong} | adversarial {adv['acc']:.4f} | noise10 "
          f"{n10['acc']:.4f} | k0 emissions {k0_emissions} | spec "
          f"{spec_constant} | digest {digest_all} | roundtrip "
          f"{roundtrip_all} | consts {constants_ok}", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.X29 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
