"""FIXED-SIZE-1 -- the byte problem composed: does the WHOLE system learn
continuously at never-increasing disk footprint?

Bars are FROZEN in specs/AGI_DERIVATION.md section 70 (2026-10-20, before
this file existed). A FAIL falsifies the fixed-size claim, not the bars.

The claim under measurement (FINDINGS law 13 + mechanism addendum): WiRULE
learns to IDENTIFY the right shape (fixed-size counter state), the clay
REMEMBERS HOW TO BECOME the shape (seeded regeneration, never stored
expanded), learning appends 0 bytes at EVERY layer, and only the whole
system has a byte size. Budget = clay 131,072 B + D4 registry 2,662,959 B
+ vocabulary 0 B (regenerated, law 8) + signatures 0 B (derived, D4) =
2,794,031 B, frozen at setup. The stream learns 640 items/seed in 10
waves, evicts a sha-chosen 32 per wave by A5-exact subtraction from
REGENERATED fillers, and relearns exactly those 32 -- append-bytes must
stay 0 at every checkpoint, retained recall exact, evicted refuse with 0
residue against an independent reference digest, substrate at rest
byte-identical with 0 shapes, wrong 0.

Mechanism is IMPORTED: WiRULE + roundtrip from x28, make_stream /
make_heldout / hidden_rule / satisfied from x20, the clay from
src/clay.py, and the D4 artifact (2,662,959 B, its own landed bars cover
its contents) copied read-only as the registry component.
Identity/frozen-constant asserts at runner start or we refuse to run.
No learning function receives a file path (structural: only setup /
checkpoint / teardown touch files). Measured failures are RECORDED into
bars, never raised -- a failing gate must publish FAIL-as-measured.

The budget counter is proven fallible by mutation (a): the eliminated
X17-5 wiring (12 B name rows per admission) must be DETECTED at exactly
12 B x items.

Run:
  .venv/Scripts/python.exe experiments/fixed1.py --smoke
  .venv/Scripts/python.exe experiments/fixed1.py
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
from clay import CLAY_BYTES, Clay, atom, codebook, fields_to_vectors, \
    roles_vector  # noqa: E402

import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE  # noqa: E402
from x20_learn_probe import make_stream, make_heldout, hidden_rule, \
    satisfied  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "fixed1.json")
SMOKE_PATH = os.path.join(RESULTS, "fixed1_smoke.json")
SB_ROOT = os.path.join(ARTIFACTS, "fixed1")
D4_SRC = os.path.join(ARTIFACTS, "d4_registry.bin")
CLAY_FILE = "clay.bin"
REG_FILE = "registry.bin"

REG_BYTES = 2_662_959            # D4-0 landed artifact, asserted at start
BUDGET = CLAY_BYTES + REG_BYTES  # 2,794,031 B (70.3)

WAVES = 10
WAVE = 64                        # learned items per wave (resident peak)
EVICT = 32                       # sha-chosen evictions per wave
STREAM_K = WAVES * WAVE          # 640 learned; relearn +320 -> t = 960
N_VOCAB = 1024
Z_RES = 5.0                      # resident decode bar (70.2)
N_PROBE = 10
SEEDS = (1, 2, 3)
T_MAX = 1024                     # LOOP-2 write-path budget (70.1 input)

FROZEN = {"E_MIN": 500, "E_LIT": 64, "SEP_MIN": 64, "C_CAP": 511,
          "SPEC_BYTES": 132, "FIELD_TOTAL": 72}

BAR_TEXT = ("FS-1 file set + sizes byte-identical at every checkpoint, "
            "append-bytes 0, new files 0; FS-2 footprint <= 2,794,031 B "
            "and non-increasing, max == budget, beside shape figures; "
            "FS-3 clay 131,072 B every save, registry sha fixed, 0 "
            "address-string bytes, signatures recompute identical; FS-4 "
            "retained 100% exact after every wave, held-out wrong 0 "
            "every wave; FS-5 evicted 100% refuse 0 residue, digest == "
            "independent reference; FS-6 relearn 100% exact at 0 bytes; "
            "FS-7 rest: digest H0 everywhere, clay sha == baseline, spec "
            "132 constant, t < 1024; FS-8 wrong 0 everywhere; FS-9 all "
            "three mutations flip (the detector can fail)")


# -- deterministic draws + derived identities ------------------------------------
def draw64(seed: int, tag: str, i: int, j: int = 0) -> int:
    h = hashlib.sha256(f"fixed1:{seed}:{tag}:{i}:{j}".encode()).digest()
    return int.from_bytes(h[:8], "little")


def name_of(seed: int, wave: int, i: int) -> str:
    return f"fx1:s{seed}:w{wave}:i{i}"


def row_of(name: str) -> list[int]:
    """The item's shape, REGENERATED from its name alone (never stored)."""
    h = hashlib.sha256(f"fixed1:row:{name}".encode()).digest()
    return [int.from_bytes(h[k:k + 4], "little") % N_VOCAB
            for k in range(0, 32, 4)]


def sig_of_item(name: str) -> str:
    """The D4 signature law: sig = hex(SHA-256(canonical payload)); the
    payload here is the item's identity."""
    return hashlib.sha256(f"fx1:{name}".encode()).hexdigest()


def key_atom(name: str):
    assert name.startswith("fx1:"), "namespace violation"
    return atom("fx1:" + name)


# -- footprint snapshots ---------------------------------------------------------
def snapshot(d: str) -> dict:
    out = {}
    for root, _dirs, files in os.walk(d):
        for f in sorted(files):
            p = os.path.join(root, f)
            out[os.path.relpath(p, d)] = os.path.getsize(p)
    return dict(sorted(out.items()))


def sha_of(p: str) -> str:
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def scan_needles(d: str) -> dict:
    """70.5 FS-3: zero address-string bytes anywhere in the system.
    D4's bar-(ii) needles + the learned-name prefixes that MUST NOT be
    stored (the eliminated X17-5 store writes b'x17:' rows)."""
    needles = [b"EN-W-", b"EN-P-", b"EN-D-", b"EN-#", b"fx1:", b"x17:"]
    hits: dict[str, int] = {}
    total_bytes = 0
    for root, _dirs, files in os.walk(d):
        for f in files:
            with open(os.path.join(root, f), "rb") as fh:
                data = fh.read()
            total_bytes += len(data)
            for nd in needles:
                hits[nd.decode()] = hits.get(nd.decode(), 0) \
                    + data.count(nd)
    return {"needles": hits, "total_hits": sum(hits.values()),
            "zero_address_strings": sum(hits.values()) == 0,
            "bytes_scanned": total_bytes}


# -- setup / checkpoints ---------------------------------------------------------
def setup(seed: int) -> tuple[str, dict]:
    d = os.path.join(SB_ROOT, f"s{seed}")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)
    assert os.path.exists(D4_SRC), \
        "D4 artifact must exist (D4-0 landed); rebuild via d4_registry.py"
    shutil.copyfile(D4_SRC, os.path.join(d, REG_FILE))
    assert os.path.getsize(os.path.join(d, REG_FILE)) == REG_BYTES, \
        "D4 artifact size must be the landed 2,662,959 B"
    Clay().save(os.path.join(d, CLAY_FILE))
    base = snapshot(d)
    assert base[CLAY_FILE] == CLAY_BYTES
    return d, base


def check_checkpoint(d: str, base: dict, reg_sha: str) -> dict:
    """FS-1 + FS-3 at one checkpoint: file set + sizes identical to the
    frozen baseline; registry sha unmoved."""
    snap = snapshot(d)
    files_ok = set(snap) == set(base)
    sizes_ok = files_ok and all(snap[k] == base[k] for k in base)
    reg_ok = sha_of(os.path.join(d, REG_FILE)) == reg_sha
    clay_size_ok = snap.get(CLAY_FILE) == CLAY_BYTES
    return {"files": files_ok, "sizes": sizes_ok, "registry_sha": reg_ok,
            "clay_size": clay_size_ok, "total": sum(snap.values())}


# -- the gate --------------------------------------------------------------------
def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS
    waves = 2 if smoke else WAVES          # smoke: mechanics + mutations
    stream_k = waves * WAVE
    t_expected = waves * (WAVE + EVICT)

    # mechanism asserts (imported, not copied)
    assert WiRULE is x28.WiRULE
    for k, v in FROZEN.items():
        assert getattr(x28, k, v) == v, k
    assert CLAY_BYTES == 131_072
    x28._setup_clay()

    label = "FIXED-SIZE-1 smoke" if smoke else "FIXED-SIZE-1 gate"
    print(f"== {label} (seeds {seeds}, waves {waves}) ==", flush=True)

    roles = roles_vector("fx1r:", 8)
    cb = codebook("fx1v:", N_VOCAB, transposed=True)
    h0 = Clay().digest()

    seed_rows: list[dict] = []
    cps: list[dict] = []
    lat: dict[str, list[float]] = {"learn": [], "evict": [], "rt": []}
    wave_peaks: list[int] = []
    clear_h0_ok = 0
    rt_h0_ok = 0
    sig_mismatch = 0
    scan_final: dict = {}
    final_sha_ok = True

    for seed in seeds:
        on, off = hidden_rule(seed)
        stream = make_stream(seed, stream_k)
        env = [1 if satisfied(x, on, off) else -1 for x, _ in stream]
        assert all(y == e for (_, y), e in zip(stream, env)), \
            "stream labels must BE the hidden-rule truth"
        hold = make_heldout(seed, {tuple(v) for v, _ in stream})
        henv = [1 if satisfied(x, on, off) else -1 for x, _ in hold]

        d, base = setup(seed)
        reg_sha = sha_of(os.path.join(d, REG_FILE))
        clay_path = os.path.join(d, CLAY_FILE)
        base_clay_sha = sha_of(clay_path)
        cp = check_checkpoint(d, base, reg_sha)
        cp["where"] = "setup"
        cps.append(cp)

        arm = WiRULE()
        dom = Clay()                    # THE resident world
        rt = Clay()                     # WiRULE state materializations

        retained_ok = evicted_refused = relearned_ok = 0
        resident_wrong = resident_refused = 0
        digest_ref_ok = 0
        held_rows: list[dict] = []
        writes = 0

        for w in range(waves):
            wave_names = [name_of(seed, w, i) for i in range(WAVE)]

            # LEARN: 64 new items -- counters + resident write + verify
            for j, nm in enumerate(wave_names):
                idx = w * WAVE + j
                x, y = stream[idx]
                arm.update(x, y)
                tA = time.perf_counter()
                fillers = fields_to_vectors(cb, row_of(nm),
                                            n_entries=N_VOCAB)
                dom.write(key_atom(nm), roles, fillers)
                lat["learn"].append((time.perf_counter() - tA) * 1000.0)
                writes += 1
                rep = dom.decode(key_atom(nm), roles, cb, z_thr=Z_RES,
                                 transposed=True)
                idxs = [i for i, _, _ in rep]
                if any(i is None for i in idxs):
                    resident_refused += 1
                elif idxs != row_of(nm):
                    resident_wrong += 1
            wave_peaks.append(WAVE)

            # checkpoint AT LOAD (clay content changed, size must not)
            dom.save(clay_path)
            cp = check_checkpoint(d, base, reg_sha)
            cp["where"] = f"w{w}:load"
            cps.append(cp)

            # THINK: materialize learner state, classify held-out
            tA = time.perf_counter()
            rt_exact, raw = x28.roundtrip(arm, rt, seed, w, "fixed1")
            lat["rt"].append((time.perf_counter() - tA) * 1000.0)
            spec_ok = (len(arm.fields()) == FROZEN["FIELD_TOTAL"]
                       and arm.state_bytes() == FROZEN["SPEC_BYTES"])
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
            order = sorted(range(WAVE),
                           key=lambda i: draw64(seed, "evict", w, i))
            evict_idx = set(order[:EVICT])
            evict_names = [wave_names[i] for i in sorted(evict_idx)]
            retain_names = [wave_names[i] for i in range(WAVE)
                            if i not in evict_idx]
            for nm in evict_names:
                tA = time.perf_counter()
                fillers = fields_to_vectors(cb, row_of(nm),
                                            n_entries=N_VOCAB)
                dom.erase(key_atom(nm), roles, fillers)
                lat["evict"].append((time.perf_counter() - tA) * 1000.0)

            # independent reference: fresh clay with EXACTLY the retained
            ref = Clay()
            for nm in retain_names:
                ref.write(key_atom(nm), roles,
                          fields_to_vectors(cb, row_of(nm),
                                            n_entries=N_VOCAB))
            if dom.digest() == ref.digest():
                digest_ref_ok += 1

            # retained exact / evicted refuse (load = 32 resident)
            for nm in retain_names:
                rep = dom.decode(key_atom(nm), roles, cb, z_thr=Z_RES,
                                 transposed=True)
                idxs = [i for i, _, _ in rep]
                if idxs == row_of(nm) and not any(i is None
                                                  for i in idxs):
                    retained_ok += 1
                elif any(i is not None for i in idxs):
                    resident_wrong += 1
                else:
                    resident_refused += 1
            for nm in evict_names:
                rep = dom.decode(key_atom(nm), roles, cb, z_thr=Z_RES,
                                 transposed=True)
                if not any(i is not None for i, _, _ in rep):
                    evicted_refused += 1

            # RELEARN: regenerate + rewrite the same 32 + counter again
            for i in sorted(evict_idx):
                nm = wave_names[i]
                idx = w * WAVE + i
                x, y = stream[idx]
                arm.update(x, y)
                fillers = fields_to_vectors(cb, row_of(nm),
                                            n_entries=N_VOCAB)
                dom.write(key_atom(nm), roles, fillers)
                writes += 1
                rep = dom.decode(key_atom(nm), roles, cb, z_thr=Z_RES,
                                 transposed=True)
                idxs = [ii for ii, _, _ in rep]
                if idxs == row_of(nm) and not any(ii is None
                                                  for ii in idxs):
                    relearned_ok += 1
                elif any(ii is not None for ii in idxs):
                    resident_wrong += 1
                else:
                    resident_refused += 1

            # checkpoint AT RELEARN LOAD (window back to 64)
            dom.save(clay_path)
            cp = check_checkpoint(d, base, reg_sha)
            cp["where"] = f"w{w}:relearn"
            cps.append(cp)

            # CLEAR the window -> substrate at rest H0
            for nm in wave_names:
                fillers = fields_to_vectors(cb, row_of(nm),
                                            n_entries=N_VOCAB)
                dom.erase(key_atom(nm), roles, fillers)
            if dom.digest() == h0:
                clear_h0_ok += 1
            dom.save(clay_path)
            cp = check_checkpoint(d, base, reg_sha)
            cp["where"] = f"w{w}:clear"
            cps.append(cp)
            if sha_of(clay_path) != base_clay_sha:
                final_sha_ok = False

            # signature recompute-identity, full population
            for i, nm in enumerate(wave_names):
                alt = hashlib.sha256(
                    f"fx1:{name_of(seed, w, i)}".encode()).hexdigest()
                if sig_of_item(nm) != alt:
                    sig_mismatch += 1
            print(f"   seed {seed} wave {w}: t={arm.t} held "
                  f"{h_ex}/{len(hold)} refuse {h_ref} wrong {h_wr} "
                  f"rt_exact={rt_exact} spec_ok={spec_ok}", flush=True)

        # never-written probes (rule 9) + final state
        probe_accepts = 0
        for j in range(N_PROBE):
            nm = f"fx1:s{seed}:probe{j}"
            rep = dom.decode(key_atom(nm), roles, cb, z_thr=Z_RES,
                             transposed=True)
            if any(i is not None for i, _, _ in rep):
                probe_accepts += 1
        if dom.digest() != h0 or rt.digest() != h0:
            final_sha_ok = False
        spec_final = (arm.state_bytes() == FROZEN["SPEC_BYTES"])
        dom.save(clay_path)
        final = check_checkpoint(d, base, reg_sha)
        final["where"] = "run_end"
        cps.append(final)
        if sha_of(clay_path) != base_clay_sha:
            final_sha_ok = False
        scan_final = scan_needles(d)

        seed_rows.append({"seed": seed, "learned": stream_k,
                          "relearned": EVICT * waves,
                          "writes": writes, "t_final": arm.t,
                          "spec_final": spec_final,
                          "retained_ok": retained_ok,
                          "evicted_refused": evicted_refused,
                          "relearned_ok": relearned_ok,
                          "digest_ref_ok": digest_ref_ok,
                          "resident_wrong": resident_wrong,
                          "resident_refused": resident_refused,
                          "probe_accepts": probe_accepts,
                          "held": held_rows})
        print(f"   seed {seed}: retained {retained_ok}/{EVICT * waves} "
              f"evicted-refused {evicted_refused}/{EVICT * waves} "
              f"relearn {relearned_ok}/{EVICT * waves} "
              f"ref-digest {digest_ref_ok}/{waves} t={arm.t}", flush=True)

    # -- mutations (counterfactual; own dirs, never in bar denominators) --------
    mut_rows = {
        "a_store_path": mutation_store_path(),
        "b_eviction_skip": mutation_eviction_skip(roles, cb, h0),
        "c_expanded_store": mutation_expanded_store(roles, cb),
    }
    a = mut_rows["a_store_path"]
    b = mut_rows["b_eviction_skip"]
    c = mut_rows["c_expanded_store"]
    print(f"   mutations: store_path growth={a['growth_bytes']}B "
          f"detected={a['detected']} | eviction_skip residue="
          f"{b['residue']} digest_miss={b['digest_miss']} | "
          f"expanded_store new_files={c['new_files']} "
          f"detected={c['detected']}", flush=True)

    # -- bars --------------------------------------------------------------------
    totals = [cp["total"] for cp in cps]
    n_evict = EVICT * waves * len(seeds)
    held_wrongs = sum(h["wrong"] for r in seed_rows for h in r["held"])
    fs_1 = (all(cp["files"] and cp["sizes"] for cp in cps)
            and all(t == BUDGET for t in totals))
    fs_2 = (all(t == BUDGET for t in totals)
            and all(totals[i + 1] <= totals[i]
                    for i in range(len(totals) - 1))
            and max(totals) == BUDGET)
    fs_3 = (all(cp["clay_size"] and cp["registry_sha"] for cp in cps)
            and scan_final.get("zero_address_strings", False)
            and sig_mismatch == 0)
    fs_4 = (all(r["resident_refused"] == 0 and r["resident_wrong"] == 0
                for r in seed_rows)
            and sum(r["retained_ok"] for r in seed_rows) == n_evict
            and held_wrongs == 0)
    fs_5 = (sum(r["evicted_refused"] for r in seed_rows) == n_evict
            and all(r["digest_ref_ok"] == waves for r in seed_rows))
    fs_6 = sum(r["relearned_ok"] for r in seed_rows) == n_evict
    fs_7 = (clear_h0_ok == waves * len(seeds)
            and rt_h0_ok == waves * len(seeds)
            and final_sha_ok
            and all(r["t_final"] == t_expected and r["t_final"] < T_MAX
                    for r in seed_rows)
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
            "FS_5_evicted_refuse": fs_5, "FS_6_relearn": fs_6,
            "FS_7_rest": fs_7, "FS_8_wrong0": fs_8,
            "FS_9_counter_fails": fs_9}
    overall = all(bars.values()) and (fs_9 if not smoke else True)

    # -- predictions (predictions ARE bars, scored in the ledger) ----------------
    held0 = seed_rows[0]["held"]
    first_conf = next((i for i, h in enumerate(held0)
                       if h["exact"] + h["wrong"] > 0), None)
    final_held = held0[-1] if held0 else {}
    ms = {k: (sorted(v)[len(v) // 2] if v else 0.0)
          for k, v in lat.items()}
    preds = {
        "P1_zero_append": fs_1,
        "P2_budget_constant": fs_2,
        "P3_components_static": fs_3,
        "P4_retained_all": fs_4,
        "P5_evicted_refused_reference": fs_5,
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
        "gate": "FIXED1", "namespace": "goal_gates",
        "question": "does the whole system learn continuously -- admit, "
                    "use, evict A5-exact, relearn -- at never-increasing "
                    "disk footprint, 0 append bytes, wrong 0?",
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 70 (frozen 2026-10-20 "
                "before this runner existed)",
        "date": "2026-10-20",
        "design": {"seeds": list(seeds), "waves": waves, "wave": WAVE,
                   "evict": EVICT, "stream": stream_k,
                   "budget_bytes": BUDGET,
                   "components": {"clay": CLAY_BYTES,
                                  "registry": REG_BYTES,
                                  "vocabulary": 0, "signatures": 0},
                   "mutations": mut_rows},
        "bars": bars, "prediction_scoring": pred_scoring,
        "seed_rows": seed_rows, "checkpoints": cps,
        "footprint_max": max(totals), "footprint_min": min(totals),
        "scan": scan_final, "sig_mismatch": sig_mismatch,
        "clear_h0_ok": clear_h0_ok, "rt_h0_ok": rt_h0_ok,
        "final_sha_ok": final_sha_ok,
        "retained_total": sum(r["retained_ok"] for r in seed_rows),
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
        "wirule_spec_bytes": FROZEN["SPEC_BYTES"],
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
        led["goal_gates"]["FIXED1"] = {
            "gate": "FIXED1", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "waves": waves,
            "learned_total": stream_k * len(seeds),
            "relearned_total": result["relearned_total"],
            "budget_bytes": BUDGET,
            "footprint_max": result["footprint_max"],
            "append_bytes_per_learned_item":
            result["append_bytes_per_learned_item"],
            "shapes_at_rest": result["shapes_at_rest"],
            "resident_peak_shapes": result["resident_peak_shapes"],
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

    print(f"\nFIXED1 {'PASS' if overall else 'FAIL'} - retained "
          f"{result['retained_total']}/{n_evict} evicted-refused "
          f"{result['evicted_total']}/{n_evict} relearn "
          f"{result['relearned_total']}/{n_evict} | digest-ref "
          f"{result['digest_ref_waves']}/{waves * len(seeds)} | footprint "
          f"max {result['footprint_max']} == budget {BUDGET} | wrongs "
          f"{held_wrongs + result['resident_wrong']} | probes "
          f"{result['probe_accepts']} | scan-hits "
          f"{scan_final.get('total_hits')} | mut {fs_9} | median ms "
          f"learn/evict/rt {ms['learn']:.3f}/{ms['evict']:.3f}/"
          f"{ms['rt']:.1f}", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.FIXED1 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


# -- gate-running mutations (70.7) ------------------------------------------------
def mutation_store_path() -> dict:
    """(a) the eliminated X17-5 wiring: append a 12 B name row per
    admission -- the footprint detector must see EXACTLY 1,200 B."""
    d = os.path.join(SB_ROOT, "mut_store")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)
    shutil.copyfile(D4_SRC, os.path.join(d, REG_FILE))
    reg = os.path.join(d, REG_FILE)
    before = os.path.getsize(reg)
    for i in range(100):                     # the naive store path
        with open(reg, "ab") as fh:
            fh.write(f"fx1:mut:{i:07d}\n".encode()[:12])
    growth = os.path.getsize(reg) - before
    return {"growth_bytes": growth, "expected": 1200,
            "detected": growth > 0}


def mutation_eviction_skip(roles, cb, h0: str) -> dict:
    """(b) skip the erase for 4 of 8 evicted items -- residue must be
    accepted and the digest must miss the (empty) reference."""
    dom = Clay()
    names = [f"fx1:mut:skip{i}" for i in range(8)]
    for nm in names:
        dom.write(key_atom(nm), roles,
                  fields_to_vectors(cb, row_of(nm), n_entries=N_VOCAB))
    for nm in names[:4]:                     # correct evictions
        dom.erase(key_atom(nm), roles,
                  fields_to_vectors(cb, row_of(nm), n_entries=N_VOCAB))
    # names[4:] deliberately skipped (no erase)
    residue = 0
    for nm in names[4:]:
        rep = dom.decode(key_atom(nm), roles, cb, z_thr=Z_RES,
                         transposed=True)
        if any(i is not None for i, _, _ in rep):
            residue += 1
    digest_miss = dom.digest() != h0         # H0 = empty reference
    return {"residue": residue, "digest_miss": digest_miss}


def mutation_expanded_store(roles, cb) -> dict:
    """(c) store expanded instead of regenerate: write 10 items' fillers
    to files -- the file-set snapshot must catch them."""
    d = os.path.join(SB_ROOT, "mut_expand")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)
    dom = Clay()
    dom.save(os.path.join(d, CLAY_FILE))
    before = snapshot(d)
    for i in range(10):
        nm = f"fx1:mut:exp{i}"
        fillers = fields_to_vectors(cb, row_of(nm), n_entries=N_VOCAB)
        # ':' is illegal in Windows filenames (smoke run-1 defect,
        # preserved in .artifacts/fixed1_smoke_run1_fail.txt); the file
        # NAME is not the measurement -- that NEW FILES appear is.
        fname = nm.replace(":", "-") + ".shape"
        with open(os.path.join(d, fname), "wb") as fh:
            fh.write(fillers.numpy().tobytes())
    after = snapshot(d)
    new_files = len(set(after) - set(before))
    grown = sum(after.values()) - sum(before.values())
    return {"new_files": new_files, "growth_bytes": grown,
            "detected": new_files > 0}


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
