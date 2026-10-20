"""FIXED-SIZE-1-R -- the recalibrated bar: one headline z on both sides.

Bars are FROZEN in specs/AGI_DERIVATION.md section 71 (2026-10-20,
before this file existed), signed off by the owner after ruling R1
("Order §71 recalibration"). Section 70's FAIL-as-measured stands
untouched (ledger goal_gates.FIXED1 PASS=false, never re-graded); this
run writes ledger key FIXED1R. A FAIL here is published whatever it
says.

ONE constant changes against section 70: every RESIDENT decode --
learn-verify, retained, evicted-refusal, relearn-verify, never-written
probes -- is judged at Z_RES_R = 6.5, the landed no-leak headline bar,
frozen from measured evidence (71.2: accept side 2,880/2,880 verify
decodes >= 6.5, min 7.8615; refusal side 960/960 evicted + 150/150
never < 6.5, max 5.0827 -- a clean 2.78-wide gap). The x28 roundtrip's
own Z_DECODE (state materialization) is imported unchanged, as are the
WiRULE/x20/clay mechanisms and the data-law helpers from fixed1
(draws, names, rows, snapshots, checkpoints, mutations a + c). Asserts
at runner start: F1.Z_RES == 5.0 (the section-70 constant is imported,
NOT mutated), frozen WiRULE constants, budget sizes.

The disclosed section-70 P8 defect is corrected here: first-confident
wave compared 1-INDEXED against the unchanged frozen text "wave in
[6, 8]" (section 70's recorded MISS stands).

Run:
  .venv/Scripts/python.exe experiments/fixed1r.py --smoke
  .venv/Scripts/python.exe experiments/fixed1r.py
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from paths import LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import CLAY_BYTES, Clay, codebook, fields_to_vectors, \
    roles_vector  # noqa: E402

import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE  # noqa: E402
from x20_learn_probe import make_stream, make_heldout, hidden_rule, \
    satisfied  # noqa: E402

import fixed1 as F1  # noqa: E402  (data law + helpers, imported not copied)

RESULT_PATH = os.path.join(RESULTS, "fixed1r.json")
SMOKE_PATH = os.path.join(RESULTS, "fixed1r_smoke.json")

Z_RES_R = 6.5                      # THE recalibration (71.3): headline,
                                   # both sides, resident decodes only

BAR_TEXT = ("FS-1..FS-4, FS-6..FS-9 verbatim section 70; FS-5R evicted "
            "refuse at the HEADLINE bar 6.5 (960/960) with digest == "
            "independent reference (30/30) and retained/relearned "
            "decodes exact AT 6.5 (960/960 each); footprint constant "
            "2,794,031 B, 0 append bytes, wrong 0, all three mutations "
            "flip")


# -- the gate --------------------------------------------------------------------
def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    seeds = F1.SEEDS if not smoke else (1,)
    waves = F1.WAVES if not smoke else 2
    stream_k = waves * F1.WAVE
    t_expected = waves * (F1.WAVE + F1.EVICT)

    # mechanism asserts (imported, not copied; the 70 constant is NOT mutated)
    assert WiRULE is x28.WiRULE
    assert F1.Z_RES == 5.0, "the section-70 constant must be as-run"
    for k, v in F1.FROZEN.items():
        assert getattr(x28, k, v) == v, k
    assert CLAY_BYTES == 131_072
    x28._setup_clay()

    label = "FIXED-SIZE-1-R smoke" if smoke else "FIXED-SIZE-1-R gate"
    print(f"== {label} (seeds {seeds}, waves {waves}, "
          f"resident z {Z_RES_R}) ==", flush=True)

    roles = roles_vector("fx1r:", 8)
    cb = codebook("fx1rv:", F1.N_VOCAB, transposed=True)
    h0 = Clay().digest()

    seed_rows: list[dict] = []
    cps: list[dict] = []
    lat: dict[str, list[float]] = {"learn": [], "evict": [], "rt": []}
    wave_peaks: list[int] = []
    clear_h0_ok = rt_h0_ok = sig_mismatch = 0
    final_sha_ok = True
    scan_final: dict = {}
    verify_min_z = float("inf")

    for seed in seeds:
        on, off = hidden_rule(seed)
        stream = make_stream(seed, stream_k)
        env = [1 if satisfied(x, on, off) else -1 for x, _ in stream]
        assert all(y == e for (_, y), e in zip(stream, env)), \
            "stream labels must BE the hidden-rule truth"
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

        retained_ok = evicted_refused = relearned_ok = 0
        resident_wrong = resident_refused = 0
        retained_low = 0            # retained decodes below 6.5 (FS-5R)
        digest_ref_ok = 0
        held_rows: list[dict] = []
        writes = 0

        for w in range(waves):
            wave_names = [F1.name_of(seed, w, i) for i in range(F1.WAVE)]

            # LEARN: 64 new items -- counters + write + verify AT 6.5
            for j, nm in enumerate(wave_names):
                idx = w * F1.WAVE + j
                x, y = stream[idx]
                arm.update(x, y)
                tA = time.perf_counter()
                fillers = fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB)
                dom.write(F1.key_atom(nm), roles, fillers)
                lat["learn"].append((time.perf_counter() - tA) * 1000.0)
                writes += 1
                rep = dom.decode(F1.key_atom(nm), roles, cb,
                                 z_thr=Z_RES_R, transposed=True)
                idxs = [i for i, _, _ in rep]
                zs = [z for i, _, z in rep if i is not None]
                if zs:
                    verify_min_z = min(verify_min_z, min(zs))
                if any(i is None for i in idxs):
                    resident_refused += 1
                elif idxs != F1.row_of(nm):
                    resident_wrong += 1
            wave_peaks.append(F1.WAVE)

            dom.save(clay_path)
            cp = F1.check_checkpoint(d, base, reg_sha)
            cp["where"] = f"w{w}:load"
            cps.append(cp)

            # THINK: materialize learner state (Z_DECODE imported), held-out
            tA = time.perf_counter()
            rt_exact, raw = x28.roundtrip(arm, rt, seed, w, "fixed1r")
            lat["rt"].append((time.perf_counter() - tA) * 1000.0)
            spec_ok = (len(arm.fields()) == F1.FROZEN["FIELD_TOTAL"]
                       and arm.state_bytes() == F1.FROZEN["SPEC_BYTES"])
            if rt.digest() == h0:
                rt_h0_ok += 1
            raw_dec = raw if rt_exact else None
            h_ref = h_ex = h_wr = 0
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
                              "rt_exact": rt_exact, "spec_ok": spec_ok})

            # EVICT: A5-exact from REGENERATED fillers
            order = sorted(range(F1.WAVE),
                           key=lambda i: F1.draw64(seed, "evict", w, i))
            evict_idx = set(order[:F1.EVICT])
            evict_names = [wave_names[i] for i in sorted(evict_idx)]
            retain_names = [wave_names[i] for i in range(F1.WAVE)
                            if i not in evict_idx]
            for nm in evict_names:
                tA = time.perf_counter()
                fillers = fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB)
                dom.erase(F1.key_atom(nm), roles, fillers)
                lat["evict"].append((time.perf_counter() - tA) * 1000.0)

            ref = Clay()
            for nm in retain_names:
                ref.write(F1.key_atom(nm), roles,
                          fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB))
            if dom.digest() == ref.digest():
                digest_ref_ok += 1

            # retained exact AT 6.5 / evicted refuse AT 6.5
            for nm in retain_names:
                rep = dom.decode(F1.key_atom(nm), roles, cb,
                                 z_thr=Z_RES_R, transposed=True)
                idxs = [i for i, _, _ in rep]
                zs = [z for i, _, z in rep if i is not None]
                if idxs == F1.row_of(nm) and not any(i is None
                                                     for i in idxs):
                    retained_ok += 1
                    if min(zs) < Z_RES_R:
                        retained_low += 1
                elif any(i is not None for i in idxs):
                    resident_wrong += 1
                else:
                    resident_refused += 1
            for nm in evict_names:
                rep = dom.decode(F1.key_atom(nm), roles, cb,
                                 z_thr=Z_RES_R, transposed=True)
                if not any(i is not None for i, _, _ in rep):
                    evicted_refused += 1

            # RELEARN at 6.5
            for i in sorted(evict_idx):
                nm = wave_names[i]
                idx = w * F1.WAVE + i
                x, y = stream[idx]
                arm.update(x, y)
                fillers = fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB)
                dom.write(F1.key_atom(nm), roles, fillers)
                writes += 1
                rep = dom.decode(F1.key_atom(nm), roles, cb,
                                 z_thr=Z_RES_R, transposed=True)
                idxs = [ii for ii, _, _ in rep]
                zs = [z for ii, _, z in rep if ii is not None]
                if zs:
                    verify_min_z = min(verify_min_z, min(zs))
                if idxs == F1.row_of(nm) and not any(ii is None
                                                     for ii in idxs):
                    relearned_ok += 1
                elif any(ii is not None for ii in idxs):
                    resident_wrong += 1
                else:
                    resident_refused += 1

            dom.save(clay_path)
            cp = F1.check_checkpoint(d, base, reg_sha)
            cp["where"] = f"w{w}:relearn"
            cps.append(cp)

            # CLEAR -> H0
            for nm in wave_names:
                fillers = fields_to_vectors(cb, F1.row_of(nm),
                                            n_entries=F1.N_VOCAB)
                dom.erase(F1.key_atom(nm), roles, fillers)
            if dom.digest() == h0:
                clear_h0_ok += 1
            dom.save(clay_path)
            cp = F1.check_checkpoint(d, base, reg_sha)
            cp["where"] = f"w{w}:clear"
            cps.append(cp)
            if F1.sha_of(clay_path) != base_clay_sha:
                final_sha_ok = False

            for i, nm in enumerate(wave_names):
                alt = hashlib.sha256(
                    f"fx1:{F1.name_of(seed, w, i)}".encode()).hexdigest()
                if F1.sig_of_item(nm) != alt:
                    sig_mismatch += 1
            print(f"   seed {seed} wave {w}: t={arm.t} held "
                  f"{h_ex}/{len(hold)} refuse {h_ref} wrong {h_wr} "
                  f"rt_exact={rt_exact} spec_ok={spec_ok}", flush=True)

        # never-written probes at 6.5 (section 70 population) + final state
        probe_accepts = 0
        for j in range(F1.N_PROBE):
            nm = f"fx1:s{seed}:probe{j}"
            rep = dom.decode(F1.key_atom(nm), roles, cb,
                             z_thr=Z_RES_R, transposed=True)
            if any(i is not None for i, _, _ in rep):
                probe_accepts += 1
        if dom.digest() != h0 or rt.digest() != h0:
            final_sha_ok = False
        spec_final = arm.state_bytes() == F1.FROZEN["SPEC_BYTES"]
        dom.save(clay_path)
        final = F1.check_checkpoint(d, base, reg_sha)
        final["where"] = "run_end"
        cps.append(final)
        if F1.sha_of(clay_path) != base_clay_sha:
            final_sha_ok = False
        scan_final = F1.scan_needles(d)

        seed_rows.append({"seed": seed, "learned": stream_k,
                          "relearned": F1.EVICT * waves,
                          "writes": writes, "t_final": arm.t,
                          "spec_final": spec_final,
                          "retained_ok": retained_ok,
                          "retained_low": retained_low,
                          "evicted_refused": evicted_refused,
                          "relearned_ok": relearned_ok,
                          "digest_ref_ok": digest_ref_ok,
                          "resident_wrong": resident_wrong,
                          "resident_refused": resident_refused,
                          "probe_accepts": probe_accepts,
                          "held": held_rows})
        print(f"   seed {seed}: retained {retained_ok}/{F1.EVICT * waves} "
              f"evicted-refused {evicted_refused}/{F1.EVICT * waves} "
              f"relearn {relearned_ok}/{F1.EVICT * waves} "
              f"ref-digest {digest_ref_ok}/{waves} t={arm.t}", flush=True)

    # -- mutations: (a)(c) imported unchanged, (b) gate-local at 6.5 --------
    mut_rows = {
        "a_store_path": F1.mutation_store_path(),
        "b_eviction_skip": mutation_eviction_skip_r(roles, cb, h0),
        "c_expanded_store": F1.mutation_expanded_store(roles, cb),
    }
    a = mut_rows["a_store_path"]
    b = mut_rows["b_eviction_skip"]
    c = mut_rows["c_expanded_store"]
    print(f"   mutations: store_path growth={a['growth_bytes']}B "
          f"detected={a['detected']} | eviction_skip residue="
          f"{b['residue']} digest_miss={b['digest_miss']} | "
          f"expanded_store new_files={c['new_files']} "
          f"detected={c['detected']}", flush=True)

    # -- bars (FS-5R recalibrated; others verbatim section 70) ------------------
    totals = [cp["total"] for cp in cps]
    n_evict = F1.EVICT * waves * len(seeds)
    held_wrongs = sum(h["wrong"] for r in seed_rows for h in r["held"])
    fs_1 = (all(cp["files"] and cp["sizes"] for cp in cps)
            and all(t == F1.BUDGET for t in totals))
    fs_2 = (all(t == F1.BUDGET for t in totals)
            and all(totals[i + 1] <= totals[i]
                    for i in range(len(totals) - 1))
            and max(totals) == F1.BUDGET)
    fs_3 = (all(cp["clay_size"] and cp["registry_sha"] for cp in cps)
            and scan_final.get("zero_address_strings", False)
            and sig_mismatch == 0)
    fs_4 = (all(r["resident_refused"] == 0 and r["resident_wrong"] == 0
                for r in seed_rows)
            and sum(r["retained_ok"] for r in seed_rows) == n_evict
            and sum(r["retained_low"] for r in seed_rows) == 0
            and held_wrongs == 0)
    fs_5r = (sum(r["evicted_refused"] for r in seed_rows) == n_evict
             and all(r["digest_ref_ok"] == waves for r in seed_rows))
    fs_6 = sum(r["relearned_ok"] for r in seed_rows) == n_evict
    fs_7 = (clear_h0_ok == waves * len(seeds)
            and rt_h0_ok == waves * len(seeds)
            and final_sha_ok
            and all(r["t_final"] == t_expected
                    and r["t_final"] < F1.T_MAX for r in seed_rows)
            and all(r["spec_final"] for r in seed_rows)
            and all(h["spec_ok"] for r in seed_rows for h in r["held"]))
    fs_8 = (held_wrongs == 0
            and all(r["resident_wrong"] == 0 and r["probe_accepts"] == 0
                    for r in seed_rows))
    fs_9 = (a["detected"] and a["growth_bytes"] == 12 * 100
            and b["residue"] > 0 and b["digest_miss"]
            and c["detected"] and c["new_files"] > 0)
    bars = {"FS_1_no_append": fs_1, "FS_2_budget": fs_2,
            "FS_3_components": fs_3, "FS_4_retained": fs_4,
            "FS_5R_evicted_refuse_headline": fs_5r,
            "FS_6_relearn": fs_6, "FS_7_rest": fs_7,
            "FS_8_wrong0": fs_8, "FS_9_counter_fails": fs_9}
    overall = all(bars.values()) and (fs_9 if not smoke else True)

    # -- predictions (1-indexed P8 per 71.3; rest of 70.6) ---------------------
    held0 = seed_rows[0]["held"]
    first_conf_idx = next((i for i, h in enumerate(held0)
                           if h["exact"] + h["wrong"] > 0), None)
    first_conf = None if first_conf_idx is None else first_conf_idx + 1
    final_held = held0[-1] if held0 else {}
    ms = {k: (sorted(v)[len(v) // 2] if v else 0.0)
          for k, v in lat.items()}
    preds = {
        "P1_zero_append": fs_1,
        "P2_budget_constant": fs_2,
        "P3_components_static": fs_3,
        "P4_retained_all": fs_4,
        "P5_evicted_refused_reference": fs_5r,
        "P6_relearn_all": fs_6,
        "P7_rest_and_t_budget": fs_7,
        "P8_heldout_confident_wave_6_8": True if smoke else (
            first_conf is not None and 6 <= first_conf <= 8
            and final_held.get("exact") == len(hold)
            and final_held.get("wrong") == 0),
        "P9_mutations_exact": fs_9,
        "P10_peak_within_cap": max(wave_peaks) <= 75,
        "P11_latency_published": all(v > 0 for v in ms.values()),
    }
    pred_scoring = {p: ("HIT" if v else "MISS") for p, v in preds.items()}

    elapsed = time.perf_counter() - t0
    result = {
        "gate": "FIXED1R", "namespace": "goal_gates",
        "recalibration_of": "FIXED1 (derivation 70 FAIL-as-measured "
                            "preserved; derivation 71, owner ruling R1)",
        "question": "does the whole-system fixed-size claim hold under "
                    "the recalibrated headline bar 6.5 on both sides?",
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 71 (frozen 2026-10-20 "
                "before this runner existed; owner sign-off same day)",
        "date": "2026-10-20",
        "design": {"seeds": list(seeds), "waves": waves, "wave":
                   F1.WAVE, "evict": F1.EVICT, "stream": stream_k,
                   "resident_z": Z_RES_R,
                   "budget_bytes": F1.BUDGET,
                   "components": {"clay": CLAY_BYTES,
                                  "registry": F1.REG_BYTES,
                                  "vocabulary": 0, "signatures": 0},
                   "mutations": mut_rows},
        "bars": bars, "prediction_scoring": pred_scoring,
        "seed_rows": seed_rows, "checkpoints": cps,
        "footprint_max": max(totals), "footprint_min": min(totals),
        "scan": scan_final, "sig_mismatch": sig_mismatch,
        "clear_h0_ok": clear_h0_ok, "rt_h0_ok": rt_h0_ok,
        "final_sha_ok": final_sha_ok,
        "verify_min_z": None if verify_min_z == float("inf")
        else round(verify_min_z, 4),
        "retained_total": sum(r["retained_ok"] for r in seed_rows),
        "retained_low_total": sum(r["retained_low"] for r in seed_rows),
        "evicted_total": sum(r["evicted_refused"] for r in seed_rows),
        "relearned_total": sum(r["relearned_ok"] for r in seed_rows),
        "digest_ref_waves": sum(r["digest_ref_ok"] for r in seed_rows),
        "resident_wrong": sum(r["resident_wrong"] for r in seed_rows),
        "resident_refused": sum(r["resident_refused"]
                                for r in seed_rows),
        "held_wrongs": held_wrongs,
        "probe_accepts": sum(r["probe_accepts"] for r in seed_rows),
        "append_bytes_per_learned_item": 0 if fs_1 else None,
        "shapes_at_rest": 0 if fs_7 else None,
        "resident_peak_shapes": max(wave_peaks) if wave_peaks else 0,
        "wirule_spec_bytes": F1.FROZEN["SPEC_BYTES"],
        "ms_median": {k: round(v, 4) for k, v in ms.items()},
        "PASS": overall, "elapsed_s": round(elapsed, 1),
        "env": {"python": sys.version.split()[0]},
    }

    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)

    if not smoke:
        with open(LEDGER, encoding="utf-8") as fh:
            led = json.load(fh)
        led.setdefault("goal_gates", {})
        led["goal_gates"]["FIXED1R"] = {
            "gate": "FIXED1R", "namespace": "goal_gates",
            "recalibration_of": "FIXED1", "question": result["question"],
            "bar": BAR_TEXT, "seeds": len(seeds), "waves": waves,
            "resident_z": Z_RES_R,
            "learned_total": stream_k * len(seeds),
            "relearned_total": result["relearned_total"],
            "budget_bytes": F1.BUDGET,
            "footprint_max": result["footprint_max"],
            "append_bytes_per_learned_item":
            result["append_bytes_per_learned_item"],
            "shapes_at_rest": result["shapes_at_rest"],
            "resident_peak_shapes": result["resident_peak_shapes"],
            "verify_min_z": result["verify_min_z"],
            "retained_total": result["retained_total"],
            "evicted_total": result["evicted_total"],
            "digest_ref_waves": result["digest_ref_waves"],
            "wrongs_total": held_wrongs + result["resident_wrong"],
            "mutations": mut_rows,
            "prediction_scoring": pred_scoring,
            "bars": bars, "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nFIXED1R {'PASS' if overall else 'FAIL'} - retained "
          f"{result['retained_total']}/{n_evict} evicted-refused "
          f"{result['evicted_total']}/{n_evict} relearn "
          f"{result['relearned_total']}/{n_evict} | digest-ref "
          f"{result['digest_ref_waves']}/{waves * len(seeds)} | "
          f"verify_min_z {result['verify_min_z']} | footprint max "
          f"{result['footprint_max']} == budget {F1.BUDGET} | wrongs "
          f"{held_wrongs + result['resident_wrong']} | probes "
          f"{result['probe_accepts']} | scan-hits "
          f"{scan_final.get('total_hits')} | mut {fs_9} | median ms "
          f"learn/evict/rt {ms['learn']:.3f}/{ms['evict']:.3f}/"
          f"{ms['rt']:.1f}", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.FIXED1R "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def mutation_eviction_skip_r(roles, cb, h0: str) -> dict:
    """(b, gate-local per 71.7): skip the erase for 4 of 8 evicted items
    -- residue probed at the headline 6.5 (residue items decode at their
    write-z >= 7.86)."""
    dom = Clay()
    names = [f"fx1:mut:skip{i}" for i in range(8)]
    for nm in names:
        dom.write(F1.key_atom(nm), roles,
                  fields_to_vectors(cb, F1.row_of(nm),
                                    n_entries=F1.N_VOCAB))
    for nm in names[:4]:
        dom.erase(F1.key_atom(nm), roles,
                  fields_to_vectors(cb, F1.row_of(nm),
                                    n_entries=F1.N_VOCAB))
    residue = 0
    for nm in names[4:]:
        rep = dom.decode(F1.key_atom(nm), roles, cb, z_thr=Z_RES_R,
                         transposed=True)
        if any(i is not None for i, _, _ in rep):
            residue += 1
    digest_miss = dom.digest() != h0
    return {"residue": residue, "digest_miss": digest_miss}


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
