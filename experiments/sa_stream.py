"""S-A -- the learning stream under the frozen total-disk budget
(AGI_BENCHMARK suite A; axis A1, AGI_DERIVATION section 74).

Bars are FROZEN in specs/AGI_DERIVATION.md section 74 (2026-10-20, before
this file existed; owner ordered B1 to proceed). The suite calibrates the
LANDED fixed-size composition (clay + D4 registry) freshly: the budget
stream runs with the owner's frozen byte law -- learning cost is a shape
count, never a byte count; no append path may exist per learned item; the
max total disk footprint over the whole run must never exceed 2,794,031 B
nor increase; eviction is exact; retained recall exact; evicted 0-residue;
held-out wrong 0. The landed FIXED1 (FAIL) / FIXED1R (PASS) records stand
untouched -- this is a fresh calibration run under benchmark rules, writing
only agi_bench.S-A.

Mechanism is IMPORTED (never copied): fixed1.py's data law and helpers,
x28.WiRULE + roundtrip, the D4 artifact read-only. Decode bars land at
fixed1r's recalibrated resident bar 6.5 BOTH SIDES (owner ruling carried);
both-side z values published.

Run:
  .venv/Scripts/python.exe experiments/sa_stream.py --smoke
  .venv/Scripts/python.exe experiments/sa_stream.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import CLAY_BYTES, Clay, codebook, fields_to_vectors, \
    roles_vector  # noqa: E402

import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE  # noqa: E402
from x20_learn_probe import make_stream, make_heldout, hidden_rule, \
    satisfied  # noqa: E402

import fixed1 as F1  # noqa: E402  (data law + helpers, imported not copied)

RESULT_PATH = os.path.join(RESULTS, "sa_stream.json")
SMOKE_PATH = os.path.join(RESULTS, "sa_stream_smoke.json")

Z_RES_R = 6.5            # resident bar BOTH SIDES (fixed1r recalibration)
BUDGET = F1.BUDGET       # 2,794,031 (70.3, imported)
WAVES, WAVE, EVICT = F1.WAVES, F1.WAVE, F1.EVICT
STREAM_K = F1.STREAM_K
N_PROBE = F1.N_PROBE
SEEDS = (1, 2, 3)

FROZEN = {"E_MIN": 500, "E_LIT": 64, "SEP_MIN": 64, "C_CAP": 511,
          "SPEC_BYTES": 132, "FIELD_TOTAL": 72}

BAR_TEXT = (
    "SA-1 no append path: file set + sizes byte-identical at every "
    "checkpoint, append 0, new files 0; SA-2 footprint <= 2,794,031 B, "
    "non-increasing, == budget, 0 shapes at rest; SA-3 clay 131,072 B, "
    "registry sha fixed, 0 address-string bytes, signatures identical; "
    "SA-4 retained 960/960 exact, held-out wrong 0 every wave, final "
    "wave 500/500; SA-5 evicted 960/960 refuse 0-residue at 6.5 both "
    "sides, digest == reference, z published; SA-6 relearn 960/960 at 0 "
    "bytes; SA-7 digests H0, spec 132 constant, t = 960 < 1024; SA-8 "
    "wrong 0 everywhere, refusal rate before/after published; SA-9 all "
    "three mutations flip")


def key_atom(name: str):
    return F1.key_atom(name)


def z_stats(reps: list) -> tuple[float, float, float]:
    """(min accept-side z at accepted fields, max z overall, max z at
    refused fields) -- the refusal side is measured at the refused
    entries, never folded into the accept side."""
    az_min = None
    z_all = 0.0
    z_ref = 0.0
    for idx, _s, z in reps:
        z_all = max(z_all, z)
        if idx is None:
            z_ref = max(z_ref, z)
        else:
            az_min = z if az_min is None else min(az_min, z)
    return (az_min if az_min is not None else 0.0, round(z_all, 4),
            round(z_ref, 4))


# -- the suite -------------------------------------------------------------------

def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    waves = 2 if smoke else WAVES
    stream_k = waves * WAVE

    assert WiRULE is x28.WiRULE
    for k, v in FROZEN.items():
        assert getattr(x28, k, v) == v, k
    assert CLAY_BYTES == 131_072 and BUDGET == 2_794_031
    x28._setup_clay()

    roles = roles_vector("fx1r:", 8)   # F1's landed role namespace (D4 law)
    cb = codebook("fx1v:", F1.N_VOCAB, transposed=True)
    h0 = Clay().digest()

    print(f"== {'S-A smoke' if smoke else 'S-A gate'} (seeds {seeds}, "
          f"waves {waves}, budget {BUDGET}) ==", flush=True)

    seed_rows: list[dict] = []
    cps: list[dict] = []
    lat = {"learn": [], "evict": [], "rt": []}
    zmin_all, zmax_all, zmax_ref = 1e9, 0.0, 0.0
    scan_final: dict = {}
    sandbox_ok = True

    for seed in seeds:
        on, off = hidden_rule(seed)
        stream = make_stream(seed, stream_k)
        env = [1 if satisfied(x, on, off) else -1 for x, _ in stream]
        assert all(y == e for (_, y), e in zip(stream, env))
        hold = make_heldout(seed, {tuple(v) for v, _ in stream})
        henv = [1 if satisfied(x, on, off) else -1 for x, _ in hold]

        d, base = F1.setup(seed)
        reg_sha = F1.sha_of(os.path.join(d, F1.REG_FILE))
        clay_path = os.path.join(d, F1.CLAY_FILE)
        base_clay_sha = F1.sha_of(clay_path)
        cp = F1.check_checkpoint(d, base, reg_sha)
        cp["where"] = "setup"
        cps.append(cp)

        arm = WiRULE()
        dom = Clay()
        rt = Clay()

        retained_ok = evicted_refused = relearned_ok = digest_ref_ok = 0
        resident_wrong = resident_refused = 0
        held_rows: list[dict] = []
        writes = 0
        clear_h0_ok = rt_h0_ok = 0
        sig_mismatch = 0
        t_final = None

        for w in range(waves):
            wave_names = [F1.name_of(seed, w, i) for i in range(WAVE)]
            # LEARN: 64 new items -- counter + resident write + verify
            for j, nm in enumerate(wave_names):
                idx = w * WAVE + j
                x, y = stream[idx]
                arm.update(x, y)
                tA = time.perf_counter()
                dom.write(key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
                lat["learn"].append((time.perf_counter() - tA) * 1000.0)
                writes += 1
                reps = dom.decode(key_atom(nm), roles, cb,
                                  z_thr=Z_RES_R, transposed=True)
                az, zz, zr = z_stats(reps)
                zmin_all, zmax_all = min(zmin_all, az), max(zmax_all, zz)
                zmax_ref = max(zmax_ref, zr)
                idxs = [i for i, _, _ in reps]
                if any(i is None for i in idxs):
                    resident_refused += 1
                elif idxs != F1.row_of(nm):
                    resident_wrong += 1
            dom.save(clay_path)
            cp = F1.check_checkpoint(d, base, reg_sha)
            cp["where"] = f"w{w}:load"
            cps.append(cp)

            # THINK: materialize learner state, classify held-out
            tA = time.perf_counter()
            rt_exact, raw = x28.roundtrip(arm, rt, seed, w, "fx1r-a")
            lat["rt"].append((time.perf_counter() - tA) * 1000.0)
            if rt.digest() == h0:
                rt_h0_ok += 1
            raw_dec = raw if rt_exact else None
            h_ex = h_ref = h_wr = 0
            for (x, _y), y_env in zip(hold, henv):
                p = arm.predict(x, raw_dec)
                if p is None:
                    h_ref += 1
                elif p == y_env:
                    h_ex += 1
                else:
                    h_wr += 1
            held_rows.append({"wave": w, "t": arm.t, "exact": h_ex,
                              "refused": h_ref, "wrong": h_wr,
                              "rt_exact": rt_exact,
                              "refusal_rate": round(h_ref / len(hold), 4)})

            # EVICT: A5-exact from REGENERATED fillers
            order = sorted(range(WAVE),
                           key=lambda i: F1.draw64(seed, "evict", w, i))
            evict_idx = set(order[:EVICT])
            keep = [i for i in range(WAVE) if i not in evict_idx]
            for i in sorted(evict_idx):
                nm = wave_names[i]
                tA = time.perf_counter()
                dom.erase(key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
                lat["evict"].append((time.perf_counter() - tA) * 1000.0)

            # independent reference: fresh clay with EXACTLY the retained
            ref = Clay()
            for i in keep:
                nm = wave_names[i]
                ref.write(key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
            if dom.digest() == ref.digest():
                digest_ref_ok += 1

            # retained exact / evicted refuse, judged at 6.5 BOTH SIDES
            for i in keep:
                nm = wave_names[i]
                reps = dom.decode(key_atom(nm), roles, cb, z_thr=Z_RES_R,
                                  transposed=True)
                az, zz, zr = z_stats(reps)
                zmin_all, zmax_all = min(zmin_all, az), max(zmax_all, zz)
                zmax_ref = max(zmax_ref, zr)
                idxs = [i2 for i2, _, _ in reps]
                if idxs == F1.row_of(nm) and all(i2 is not None
                                                 for i2 in idxs):
                    retained_ok += 1
                elif any(i2 is not None for i2 in idxs):
                    resident_wrong += 1
                else:
                    resident_refused += 1
            for i in sorted(evict_idx):
                nm = wave_names[i]
                reps = dom.decode(key_atom(nm), roles, cb, z_thr=Z_RES_R,
                                  transposed=True)
                _az, zz, zr = z_stats(reps)
                zmax_all = max(zmax_all, zz)
                zmax_ref = max(zmax_ref, zr)
                if all(i2 is None for i2, _, _ in reps):
                    evicted_refused += 1
                else:
                    resident_wrong += 1   # an accept after eviction = wrong

            # RELEARN: regenerate + rewrite the same 32 + counter again
            for i in sorted(evict_idx):
                nm = wave_names[i]
                idx = w * WAVE + i
                x, y = stream[idx]
                arm.update(x, y)
                dom.write(key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
                writes += 1
                reps = dom.decode(key_atom(nm), roles, cb, z_thr=Z_RES_R,
                                  transposed=True)
                idxs = [i2 for i2, _, _ in reps]
                if idxs == F1.row_of(nm) and all(i2 is not None
                                                 for i2 in idxs):
                    relearned_ok += 1
                elif any(i2 is not None for i2 in idxs):
                    resident_wrong += 1
                else:
                    resident_refused += 1
            dom.save(clay_path)
            cp = F1.check_checkpoint(d, base, reg_sha)
            cp["where"] = f"w{w}:relearn"
            cps.append(cp)

            # CLEAR the window -> substrate at rest H0
            for nm in wave_names:
                dom.erase(key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
            if dom.digest() == h0:
                clear_h0_ok += 1
            dom.save(clay_path)
            cp = F1.check_checkpoint(d, base, reg_sha)
            cp["where"] = f"w{w}:clear"
            cps.append(cp)
            if F1.sha_of(clay_path) != base_clay_sha:
                sandbox_ok = False

            # signature recompute-identity, full population (the FIXED1
            # pattern: the sig is DERIVED from the name, recomputed here
            # independently and compared -- never hashed onto itself)
            for i, nm in enumerate(wave_names):
                alt = hashlib.sha256(f"fx1:{nm}".encode()).hexdigest()
                if F1.sig_of_item(nm) != alt:
                    sig_mismatch += 1

            t_final = arm.t
            print(f"   seed {seed} wave {w}: t={arm.t} held {h_ex}/"
                  f"{len(hold)} refuse {h_ref} wrong {h_wr} "
                  f"rt_exact={rt_exact}", flush=True)

        # never-written probes (rule 9) + final state
        probe_accepts = 0
        for j in range(N_PROBE):
            nm = F1.name_of(seed, 10_000, j)
            reps = dom.decode(key_atom(nm), roles, cb, z_thr=Z_RES_R,
                              transposed=True)
            zr_probe = max((z for i, _, z in reps if i is None), default=0.0)
            zmax_ref = max(zmax_ref, zr_probe)
            if any(i is not None for i, _, _ in reps):
                probe_accepts += 1
        if dom.digest() != h0 or rt.digest() != h0:
            sandbox_ok = False
        dom.save(clay_path)
        final = F1.check_checkpoint(d, base, reg_sha)
        final["where"] = "run_end"
        cps.append(final)
        if F1.sha_of(clay_path) != base_clay_sha:
            sandbox_ok = False
        scan_final = F1.scan_needles(d)

        seed_rows.append({
            "seed": seed, "learned": stream_k,
            "relearned": EVICT * waves, "writes": writes, "t_final": t_final,
            "retained_ok": retained_ok, "evicted_refused": evicted_refused,
            "relearned_ok": relearned_ok, "digest_ref_ok": digest_ref_ok,
            "resident_wrong": resident_wrong,
            "resident_refused": resident_refused,
            "probe_accepts": probe_accepts,
            "clear_h0_ok": clear_h0_ok, "rt_h0_ok": rt_h0_ok,
            "sig_mismatch": sig_mismatch, "held": held_rows})
        print(f"   seed {seed} done: retained {retained_ok} evicted-ref "
              f"{evicted_refused} relearned {relearned_ok} digref "
              f"{digest_ref_ok} wrong {resident_wrong}", flush=True)

    # -- mutations (74.2/SA-9: F1's counterfactuals, fresh calls) ----------
    m_store = F1.mutation_store_path()
    m_skip = F1.mutation_eviction_skip(roles, cb, h0)
    m_expand = F1.mutation_expanded_store(roles, cb)
    print(f"   mutations: store_path {m_store['growth_bytes']} B "
          f"(expected 1200, detected {m_store['detected']}) | skip residue "
          f"{m_skip['residue']}/4 digest_miss {m_skip['digest_miss']} | "
          f"expanded new_files {m_expand['new_files']} "
          f"(detected {m_expand['detected']})", flush=True)
    ret_ok = sum(r["retained_ok"] for r in seed_rows)
    ev_ref = sum(r["evicted_refused"] for r in seed_rows)
    re_ok = sum(r["relearned_ok"] for r in seed_rows)
    dg_ref = sum(r["digest_ref_ok"] for r in seed_rows)
    wrongs = (sum(r["resident_wrong"] for r in seed_rows)
              + sum(h["wrong"] for r in seed_rows for h in r["held"]))

    # -- bars (74.5) --------------------------------------------------------
    files_ok = all(c["files"] and c["sizes"] for c in cps)
    footprints = [c["total"] for c in cps]
    budget_ok = all(t <= BUDGET for t in footprints) \
        and footprints == sorted(footprints) \
        and max(footprints) == BUDGET
    integrity_ok = all(c["clay_size"] and c["registry_sha"] for c in cps) \
        and scan_final.get("zero_address_strings") and \
        sum(r["sig_mismatch"] for r in seed_rows) == 0
    retention_ok = ret_ok == waves * EVICT * len(seeds)
    held_every = all(h["wrong"] == 0 for r in seed_rows for h in r["held"])
    held_final = all(r["held"][-1]["exact"] == 500 and r["held"][-1]["wrong"] == 0
                     for r in seed_rows) if not smoke else \
        all(r["held"][-1]["wrong"] == 0 for r in seed_rows)  # smoke t< E_MIN
    evict_ok = ev_ref == waves * EVICT * len(seeds) and dg_ref == waves * \
        len(seeds)
    relearn_ok = re_ok == waves * EVICT * len(seeds)
    rest_ok = sum(r["clear_h0_ok"] for r in seed_rows) == waves * len(seeds) \
        and sum(r["rt_h0_ok"] for r in seed_rows) == waves * len(seeds) \
        and all(r["sig_mismatch"] == 0 for r in seed_rows)
    wrongs_ok = wrongs == 0
    tt_final = all(r["t_final"] == waves * (WAVE + EVICT) for r in seed_rows) \
        if not smoke else True
    mut_ok = (m_store["detected"] and m_store["growth_bytes"] == 1200
              and m_skip["residue"] == 4 and m_skip["digest_miss"]
              and m_expand["detected"] and m_expand["new_files"] == 10)
    bars = {"SA_1_no_append": files_ok, "SA_2_footprint": budget_ok,
            "SA_3_integrity": integrity_ok, "SA_4_retention_held": retention_ok
            and held_every and held_final,
            "SA_5_eviction_digest_ref": evict_ok,
            "SA_6_relearn": relearn_ok, "SA_7_rest": rest_ok,
            "SA_8_wrong0": wrongs_ok, "SA_9_mutations": mut_ok}
    overall = all(bars.values()) and sandbox_ok and tt_final \
        and (all(c["total"] == BUDGET for c in cps))

    # -- predictions (74.6) --------------------------------------------------
    preds = {
        "P1_t_final_960_under_1024": tt_final,
        "P2_footprint_budget_constant": len(set(footprints)) == 1
        and footprints[0] == BUDGET,
        "P3_final_wave_held_500": True if smoke else held_final,
        "P4_retain_evict_relearn_totals":
            retention_ok and evict_ok and relearn_ok,
        "P5_mutations_flip": mut_ok,
        "P6_latency_published": len(lat["learn"]) > 0 and
        len(lat["evict"]) > 0 and len(lat["rt"]) > 0,
    }
    scoring = {p: ("HIT" if v else "MISS") for p, v in preds.items()}

    ms = {}
    for plane in ("learn", "evict", "rt"):
        v = sorted(lat[plane])
        ms[plane] = round(v[len(v) // 2], 4) if v else 0.0

    waves_refusal = []
    for r in seed_rows:
        waves_refusal.append(
            {"before_first_waves_all_refused":
             r["held"][0]["refused"] == 500 and r["held"][0]["wrong"] == 0,
             "after_final_exact": r["held"][-1]["refused"] == 0
             and r["held"][-1]["exact"] == 500})

    elapsed = time.perf_counter() - t0
    result = {
        "suite": "S-A", "axis": "A1 shapes-count fixed-size learning",
        "namespace": "agi_bench", "ledger_key": "agi_bench.S-A",
        "question": ("can the whole system learn 640 + relearn 320 under "
                     "the frozen budget with 0 shapes at rest, 0 append "
                     "bytes, footprint never exceeding 2,794,031 B nor "
                     "increasing, retained exact, evicted 0-residue, "
                     "held-out wrong 0?"),
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 74 (frozen 2026-10-20) "
                "+ AGI_BENCHMARK.md S-A",
        "date": "2026-10-20",
        "design": {"seeds": list(seeds), "waves": waves,
                   "stream": stream_k, "budget": BUDGET,
                   "z_res_both_sides": Z_RES_R,
                   "verify_min_z": round(zmin_all, 4)
                   if zmin_all < 1e9 else None,
                   "zmax_refusal_side": round(zmax_ref, 4),
                   "zmax_overall": round(zmax_all, 4),
                   "mutations": {"store_path": m_store,
                                 "eviction_skip": m_skip,
                                 "expanded_store": m_expand}},
        "bars": bars, "prediction_scoring": scoring,
        "seed_rows": seed_rows,
        "checkpoints": cps,
        "retained_total": ret_ok, "evicted_refused_total": ev_ref,
        "relearned_total": re_ok, "digest_ref_total": dg_ref,
        "wrongs_total": wrongs,
        "footprint_channel": {"max": max(footprints), "budget": BUDGET,
                              "constant": len(set(footprints)) == 1},
        "refusal_rates": waves_refusal,
        "scan": scan_final,
        "ms_medians": ms,
        "PASS": overall, "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0]},
    }

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("agi_bench", {})
        led["agi_bench"]["S-A"] = {
            "suite": "S-A", "axis": "A1", "bar": BAR_TEXT,
            "seeds": len(seeds),
            "retained_total": ret_ok, "evicted_refused_total": ev_ref,
            "relearned_total": re_ok, "digest_ref_total": dg_ref,
            "wrongs_total": wrongs,
            "footprint_max": max(footprints), "budget": BUDGET,
            "ms_medians": ms, "mutations": result["design"]["mutations"],
            "prediction_scoring": scoring, "bars": bars, "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nS-A {'PASS' if overall else 'FAIL'} - retained {ret_ok} "
          f"evicted-ref {ev_ref} relearned {re_ok} digref {dg_ref} "
          f"| footprint max {max(footprints)} == budget {BUDGET} | "
          f"wrongs {wrongs} | probes "
          f"{sum(r['probe_accepts'] for r in seed_rows)} | scan "
          f"{scan_final.get('total_hits')} | mut {mut_ok} | "
          f"ms learn/evict/rt {ms['learn']:.3f}/{ms['evict']:.3f}/"
          f"{ms['rt']:.1f}", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger agi_bench.S-A "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
