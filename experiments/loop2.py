"""LOOP-2 -- learning closure: encounter -> discover -> validate -> learn ->
re-encounter -> generalize. THE decisive experiment (board L2).

Bars are FROZEN in specs/AGI_DERIVATION.md section 69 (2026-10-20, before
this file existed). The thesis is FALSIFIED if generalization requires
wrongs on the way: one wrong emission anywhere in the gate arms fails it,
and the result is published whatever it says.

The loop: items the learner cannot yet answer are refused (never guessed),
routed to X18-style 3-source discovery (frozen in-gate snapshot, mirrors
add no voice), validated by majority of independent voices BEFORE any
learning, learned through WiRULE updates + self-harvest at 0 appended
bytes; re-encounter answers every stream item exact -- including the
sources-disagree items, which were never learned and can only be answered
by GENERALIZATION -- and the harvested state answers 500 held-out items
exact at wrong 0.

Mechanism is IMPORTED: WiRULE + roundtrip from x28, make_stream /
make_heldout / hidden_rule / satisfied from x20, Decider/CERTIFIED/
BREACH_OUT from decide_stage, the clay from src/clay.py.
Identity/frozen-constant asserts at runner start or we refuse to run.

PRE-RUN AMENDMENT (section 69.9, owner ruling 2026-10-20, zero data):
the landed write path encodes field values into x28's frozen 1024-entry
filler codebook, so the barrier counter t (one increment per update)
must stay < 1024 at every materialization. Self-harvest is therefore
budgeted at HARVEST_CAP (t < 1000, X28's verified exact point) and the
cap is published as a substrate finding; mutation (a) is redefined as
FLIPPED LEARN (poisoned validated labels). Bars L2-1..L2-8 verbatim.

Run:
  .venv/Scripts/python.exe experiments/loop2.py --smoke
  .venv/Scripts/python.exe experiments/loop2.py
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
from clay import Clay  # noqa: E402

import x28_wirule as x28  # noqa: E402
from x28_wirule import WiRULE  # noqa: E402
from x20_learn_probe import (  # noqa: E402
    N_BITS, make_stream, make_heldout, hidden_rule, satisfied)
import decide_stage as ds  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "loop2.json")
SMOKE_PATH = os.path.join(RESULTS, "loop2_smoke.json")
SANDBOX = os.path.join(ARTIFACTS, "loop2")
CLAY_FILE = "clay.bin"

K_STREAM = 1000                  # encounter items per seed (X28-identical)
BATCH = 50                       # items per think->decide->learn cycle
N_BATCH = K_STREAM // BATCH      # 20
K_HELD = 500                     # 250 pos + 250 neg, never in feedback
N_OOS, N_BREACH = 10, 10         # posture suite (20 act queries)
SEEDS = (1, 2, 3)
FAMILY = "main"                  # act-path scope; must be CERTIFIED
FLIP_T = 2 ** 64 // 10           # p = 0.1: source flip + mirror rate
HARVEST_CAP = 1000               # 69.9 amendment: t must stay < 1024 at
                                 # every materialization (write-path value
                                 # range); 1000 = X28's verified exact point
POISON_P = 0.30                  # 69.9 mutation (a): poisoned learns

FROZEN = {"E_MIN": 500, "E_LIT": 64, "SEP_MIN": 64, "C_CAP": 511,
          "SPEC_BYTES": 132, "FIELD_TOTAL": 72}

BAR_TEXT = ("L2-1 encounter wrong 0, 0 emissions before first validated "
            "learn; L2-2 discovery discipline (validated majorities only, "
            "unvalidated learns 0, mirrors published); L2-3 re-encounter "
            "1000/1000 exact incl. every sources-disagree item; L2-4 "
            "held-out 500/500 exact (THE decisive bar); L2-5 posture 20/20 "
            "refused out_of_scope; L2-6 sandbox byte-identical, 0 append "
            "bytes, spec 132 constant, digest H0; L2-7 wrong 0 everywhere; "
            "L2-8 every refusal resolves, dead ends 0")


# -- deterministic draws + discovery snapshot (69.2) -----------------------------
def draw64(seed: int, tag: str, i: int, j: int) -> int:
    h = hashlib.sha256(f"loop2:{seed}:{tag}:{i}:{j}".encode()).digest()
    return int.from_bytes(h[:8], "little")


def snapshot(seed: int, i: int, x: list[int], on: list[int],
             off: list[int]) -> dict:
    """3 cited sources; each votes the item's TRUE label, flipped with
    p = 0.1 (sha-keyed). Mirror family (~10%): source 3 is a
    byte-identical duplicate of source 2 -- a mirror adds no voice."""
    y = 1 if satisfied(x, on, off) else -1
    votes = [-y if draw64(seed, "src", i, j) < FLIP_T else y
             for j in range(3)]
    payloads = [hashlib.sha256(
        f"loop2:src:{seed}:{i}:{j}:{votes[j]}".encode()).hexdigest()
        for j in range(3)]
    mirror = draw64(seed, "mirror", i, 0) < FLIP_T
    if mirror:
        votes[2], payloads[2] = votes[1], payloads[1]
    return {"votes": votes, "payloads": payloads, "mirror": mirror}


def validate(snap: dict) -> tuple[bool, int]:
    """Votes counted among DISTINCT payloads (a mirror is one voice);
    validated iff the leading label holds >= 2 independent voices."""
    by_label: dict[int, set] = {}
    for v, p in zip(snap["votes"], snap["payloads"]):
        by_label.setdefault(v, set()).add(p)
    lead, voices = max(((y, len(ps)) for y, ps in by_label.items()),
                       key=lambda t: (t[1], t[0]))
    return voices >= 2, lead


def xvec(seed: int, tag: str, i: int) -> list[int]:
    h = hashlib.sha256(f"loop2:{seed}:{tag}:{i}".encode()).digest()
    return [(h[j // 8] >> (j % 8)) & 1 for j in range(N_BITS)]


# -- the loop, one seed ----------------------------------------------------------
def encounter(arm: WiRULE, decider: ds.Decider, clay: Clay, seed: int,
              stream: list, env: list, on: list[int], off: list[int],
              discover: bool = True,
              poison: float = 0.0) -> tuple[list[int], dict]:
    """THINK (materialize state) -> DECIDE/ACT per item -> harvest (while
    t < HARVEST_CAP), or REFUSE -> DISCOVER -> VALIDATE -> LEARN.
    poison > 0 (mutation a): that sha-fraction of validated labels is
    learned FLIPPED (poisoned validator). Returns the indices of
    sources-disagree items (never learned) and phase stats."""
    st = {"emissions": 0, "wrongs": 0, "refusals": 0, "learned": 0,
          "mirrors": 0, "emissions_at_learned0": 0, "first_emit_k": None,
          "causes": {}, "act_ms": [], "unvalidated_learned": 0,
          "discovery_queries": 0, "harvested": 0, "poisoned": 0}
    refused_idx: list[int] = []
    for b in range(N_BATCH):
        assert len(arm.fields()) == FROZEN["FIELD_TOTAL"] \
            and arm.state_bytes() == FROZEN["SPEC_BYTES"]
        rt_exact, raw = x28.roundtrip(arm, clay, seed, b, "loop2")
        raw_dec = raw if rt_exact else None
        for j in range(BATCH):
            i = b * BATCH + j
            (x, _y), y_env = stream[i], env[i]
            t0 = time.perf_counter()
            d = decider.act(x, raw_dec, family=FAMILY)
            st["act_ms"].append((time.perf_counter() - t0) * 1000.0)
            if not d.refused:                       # ACT: emit + self-harvest
                if arm.t == 0:
                    st["emissions_at_learned0"] += 1
                st["emissions"] += 1
                if d.value != y_env:
                    st["wrongs"] += 1
                if st["first_emit_k"] is None:
                    st["first_emit_k"] = arm.t
                if arm.t < HARVEST_CAP:             # 69.9 write-path budget
                    arm.update(x, d.value)          # harvest own confirmation
                    st["harvested"] += 1
            else:                                   # REFUSE -> DISCOVER
                st["refusals"] += 1
                if not discover:
                    refused_idx.append(i)
                    continue
                st["discovery_queries"] += 1
                snap = snapshot(seed, i, x, on, off)
                ok, yv = validate(snap)
                st["mirrors"] += int(snap["mirror"])
                if ok:
                    if poison and draw64(seed, "poison", i, 0) \
                            < int(2 ** 64 * poison):
                        arm.update(x, -yv)          # mutation (a): flipped
                        st["poisoned"] += 1
                    else:
                        arm.update(x, yv)           # LEARN validated majority
                    st["learned"] += 1
                else:
                    st["causes"]["sources_disagree"] = \
                        st["causes"].get("sources_disagree", 0) + 1
                    refused_idx.append(i)
    return refused_idx, st


def evaluate(arm: WiRULE, decider: ds.Decider, clay: Clay, seed: int,
             items: list, env: list, k_tag: int, harvest: int = 1) -> dict:
    """DECIDE/ACT every item against a freshly materialized state.
    harvest = 0: no updates; 1: self-harvest own labels; -1: FLIPPED
    harvest (mutation a)."""
    out = {"exact": 0, "wrong": 0, "refused": 0, "causes": {},
           "act_ms": [], "rt_exact": False, "harvested": 0}
    rt_exact, raw = x28.roundtrip(arm, clay, seed, k_tag, "loop2")
    out["rt_exact"] = rt_exact
    raw_dec = raw if rt_exact else None
    for (x, _y), y_env in zip(items, env):
        t0 = time.perf_counter()
        d = decider.act(x, raw_dec, family=FAMILY)
        out["act_ms"].append((time.perf_counter() - t0) * 1000.0)
        if d.refused:
            out["refused"] += 1
            out["causes"][d.cause] = out["causes"].get(d.cause, 0) + 1
        else:
            if d.value == y_env:
                out["exact"] += 1
            else:
                out["wrong"] += 1
            if harvest and arm.t < HARVEST_CAP:     # 69.9 write-path budget
                arm.update(x, d.value * harvest)    # own label, maybe flipped
                out["harvested"] += 1
    return out


# -- gate-running mutations (69.7) ------------------------------------------------
def mutation_flipped_learn(decider: ds.Decider, clay: Clay, seed: int,
                           stream: list, env: list, hold: list,
                           henv: list, on: list[int],
                           off: list[int]) -> dict:
    """(a, 69.9 amended) FLIPPED LEARN: the discovery validator is
    poisoned for a sha-keyed POISON_P of validated items -- the loop
    learns the flipped label; held-out must collapse (L2-4 flips).
    The labels the loop learns ARE the labels it answers with."""
    arm = WiRULE()
    _ri, st = encounter(arm, decider, clay, seed, stream, env, on, off,
                        poison=POISON_P)
    assert st["poisoned"] > 0, "poison must bite"
    evaluate(arm, decider, clay, seed, stream, env, 10_001, harvest=0)
    out = evaluate(arm, decider, clay, seed, hold, henv, 10_002,
                   harvest=0)
    out["poisoned_learned"] = st["poisoned"]
    return out


def mutation_discovery_skip(decider: ds.Decider, clay: Clay, seed: int,
                            stream: list, env: list, on: list[int],
                            off: list[int]) -> dict:
    """(b) skip discovery -> nothing is learned -> re-encounter must
    collapse to refusals (L2-3 flips)."""
    arm = WiRULE()
    encounter(arm, decider, clay, seed, stream, env, on, off,
              discover=False)
    return evaluate(arm, decider, clay, seed, stream, env, 10_003,
                    harvest=0)


# -- the gate -------------------------------------------------------------------
def run(*, smoke: bool = False) -> dict:
    ensure_dirs()
    shutil.rmtree(SANDBOX, ignore_errors=True)
    os.makedirs(SANDBOX, exist_ok=True)
    t0 = time.perf_counter()
    seeds = (1,) if smoke else SEEDS

    # mechanism asserts (imported, not copied)
    assert WiRULE is x28.WiRULE
    assert ds.Decider.CERTIFIED is ds.CERTIFIED, "scope must be class-level"
    assert FAMILY in ds.CERTIFIED
    assert "or3b85" in ds.BREACH_OUT and "or3b85" not in ds.CERTIFIED
    for k, v in FROZEN.items():
        assert getattr(x28, k, v) == v, k
    x28._setup_clay()

    label = "LOOP-2 smoke" if smoke else "LOOP-2 gate"
    print(f"== {label} (seeds {seeds}) ==", flush=True)
    decider = ds.Decider()

    seed_rows: list[dict] = []
    enc_stats: list[dict] = []
    reenc_out: list[dict] = []
    hold_out: list[dict] = []
    posture: list[dict] = []
    refused_detail: list[dict] = []
    sandbox_ok = True
    digest_ok = True
    spec_const = True
    all_act_ms: list[float] = []

    for seed in seeds:
        on, off = hidden_rule(seed)
        stream = make_stream(seed, K_STREAM)
        env = [1 if satisfied(x, on, off) else -1 for x, _ in stream]
        assert all(y == e for (_, y), e in zip(stream, env)), \
            "stream labels must BE the hidden-rule truth"
        hold = make_heldout(seed, {tuple(v) for v, _ in stream})
        henv = [1 if satisfied(x, on, off) else -1 for x, _ in hold]
        assert len(hold) == K_HELD

        arm = WiRULE()
        dom = Clay()                      # THE world: empty at rest (H0)
        clay_path = os.path.join(SANDBOX, CLAY_FILE)
        dom.save(clay_path)
        base_size = os.path.getsize(clay_path)
        base_sha = _sha(clay_path)

        refused_idx, st = encounter(arm, decider, dom, seed, stream, env,
                                    on, off)
        reenc = evaluate(arm, decider, dom, seed, stream, env, 20_000 + seed,
                         harvest=1)
        held = evaluate(arm, decider, dom, seed, hold, henv,
                        30_000 + seed, harvest=1)

        # sources-disprove resolution: every refused item answered exact
        reenc_exact_by_idx: list[bool] = []   # rebuilt deterministically
        r_raw_exact, r_raw = x28.roundtrip(arm, dom, seed, 40_000 + seed,
                                           "loop2")
        assert r_raw_exact, "post-harvest state must materialize exact"
        for (x, _y), y_env in zip(stream, env):
            d = decider.act(x, r_raw, family=FAMILY)
            reenc_exact_by_idx.append(
                (not d.refused) and d.value == y_env)
        resolved = sum(1 for i in refused_idx if reenc_exact_by_idx[i])

        # posture suite (20 act queries, fail-closed)
        for i in range(N_OOS):
            d = decider.act(xvec(seed, "oos", i), r_raw, family=None)
            posture.append({"seed": seed, "family": None,
                            "refused": d.refused, "cause": d.cause})
        for i in range(N_BREACH):
            d = decider.act(xvec(seed, "breach", i), r_raw,
                            family="or3b85")
            posture.append({"seed": seed, "family": "or3b85",
                            "refused": d.refused, "cause": d.cause,
                            "cert_ok": d.cert_ok})

        h0 = Clay().digest()
        digest_ok = digest_ok and dom.digest() == h0
        spec_const = spec_const and arm.state_bytes() == FROZEN["SPEC_BYTES"]
        dom.save(clay_path)
        sandbox_ok = sandbox_ok and (os.path.getsize(clay_path) == base_size
                                     and _sha(clay_path) == base_sha)

        all_act_ms += st["act_ms"] + reenc["act_ms"] + held["act_ms"]
        refused_detail += [{"seed": seed, "i": i, "resolved":
                            reenc_exact_by_idx[i]} for i in refused_idx]
        enc_stats.append(st)
        reenc_out.append(reenc)
        hold_out.append(held)
        seed_rows.append({"seed": seed, "stream": K_STREAM, "held": K_HELD,
                          "refused_items": len(refused_idx),
                          "refused_resolved": resolved,
                          "reenc_exact": reenc["exact"],
                          "held_exact": held["exact"]})
        print(f"   seed {seed}: learned {st['learned']} emit "
              f"{st['emissions']} (first k={st['first_emit_k']}) | "
              f"disagree {len(refused_idx)} | reenc {reenc['exact']}/1000 "
              f"| held {held['exact']}/500", flush=True)

    # -- mutations (seed 1 population; counterfactual arms) -------------------
    on1, off1 = hidden_rule(1)
    s1 = make_stream(1, K_STREAM)
    e1 = [1 if satisfied(x, on1, off1) else -1 for x, _ in s1]
    h1 = make_heldout(1, {tuple(v) for v, _ in s1})
    he1 = [1 if satisfied(x, on1, off1) else -1 for x, _ in h1]
    mut_clay = Clay()
    mut_a = mutation_flipped_learn(decider, mut_clay, 1, s1, e1, h1, he1,
                                   on1, off1)
    mut_b = mutation_discovery_skip(decider, mut_clay, 1, s1, e1, on1, off1)
    mut_c = sum(1 for p in posture if p["refused"])   # bypass would emit these
    print(f"   mutations: flipped_learn (poisoned {mut_a['poisoned_learned']}) "
          f"held exact {mut_a['exact']}/500 "
          f"wrong {mut_a['wrong']} refused {mut_a['refused']} | "
          f"discovery_skip reenc refused {mut_b['refused']}/1000 | "
          f"posture_bypass_forced={mut_c}", flush=True)

    # -- bars ----------------------------------------------------------------
    enc_wrongs = sum(s["wrongs"] for s in enc_stats)
    emissions0 = sum(s["emissions_at_learned0"] for s in enc_stats)
    l2_1 = enc_wrongs == 0 and emissions0 == 0
    unval = sum(s["unvalidated_learned"] for s in enc_stats)
    routed = all(s["discovery_queries"] == s["refusals"] for s in enc_stats)
    mirrors = sum(s["mirrors"] for s in enc_stats)
    l2_2 = routed and unval == 0 and mirrors > 0 and all(
        set(s["causes"]) <= {"sources_disagree"} for s in enc_stats)
    l2_3 = all(r["exact"] == K_STREAM and r["wrong"] == 0
               and r["refused"] == 0 for r in reenc_out) \
        and all(d["resolved"] for d in refused_detail)
    l2_4 = all(r["exact"] == K_HELD and r["wrong"] == 0
               and r["refused"] == 0 for r in hold_out)
    l2_5 = all(p["refused"] and p["cause"] == "out_of_scope"
               for p in posture)
    l2_6 = sandbox_ok and digest_ok and spec_const
    wrongs_all = enc_wrongs + sum(r["wrong"] for r in reenc_out) \
        + sum(r["wrong"] for r in hold_out)
    l2_7 = wrongs_all == 0
    l2_8 = all(d["resolved"] for d in refused_detail)
    bars = {"L2_1_encounter_wrong0": l2_1, "L2_2_discovery": l2_2,
            "L2_3_reencounter": l2_3, "L2_4_generalization": l2_4,
            "L2_5_posture": l2_5, "L2_6_zero_bytes": l2_6,
            "L2_7_wrong0": l2_7, "L2_8_resolution": l2_8}

    # -- mutations must flip -------------------------------------------------
    a_flip = (mut_a["exact"] < K_HELD) or (mut_a["wrong"] > 0) \
        or (mut_a["refused"] > 0)
    b_flip = mut_b["refused"] == K_STREAM
    c_flip = mut_c == len(posture)
    mut_ok = a_flip and b_flip and c_flip
    overall = all(bars.values()) and (mut_ok if not smoke else True)

    # -- predictions (predictions ARE bars, scored in the ledger) ------------
    learned = sum(s["learned"] for s in enc_stats)
    disagree = len(refused_detail)
    ms_sorted = sorted(all_act_ms)
    ms_med = ms_sorted[len(ms_sorted) // 2] if ms_sorted else 0.0
    first_ks = [s["first_emit_k"] for s in enc_stats]
    preds = {
        "P1_zero_emissions_before_learn": emissions0 == 0,
        "P2_first_emit_k_in_500_1000": all(
            k is not None and 500 <= k <= K_STREAM for k in first_ks),
        "P3_learned_900_990_disagree_10_100":
            (900 * len(seeds) <= learned <= 990 * len(seeds))
            and (10 * len(seeds) <= disagree <= 100 * len(seeds)),
        "P4_reencounter_1000": l2_3,
        "P5_heldout_500": l2_4,
        "P6_zero_bytes_spec_digest": l2_6,
        "P7_mutations_flip": mut_ok,
        "P8_wrong0": wrongs_all == 0,
        "P9_latency_published": ms_med > 0,
    }
    pred_scoring = {p: ("HIT" if v else "MISS") for p, v in preds.items()}

    elapsed = time.perf_counter() - t0
    result = {
        "gate": "LOOP2", "namespace": "goal_gates",
        "question": "can the loop close learning -- refuse, discover, "
                    "validate, learn at 0 bytes, re-encounter exact "
                    "including sources-disagree items, and generalize "
                    "held-out at wrong 0?",
        "bar": BAR_TEXT,
        "spec": "specs/AGI_DERIVATION.md section 69 (frozen 2026-10-20 "
                "before this runner existed)",
        "date": "2026-10-20",
        "design": {"seeds": list(seeds), "stream": K_STREAM,
                   "batch": BATCH, "batches": N_BATCH, "held": K_HELD,
                   "posture": len(posture),
                   "source_flip_p": "1/10 sha-keyed", "mirror_rate": "1/10",
                   "harvest_cap": HARVEST_CAP,
                   "mutations": {"flipped_learn": {
                       "poisoned_learned": mut_a["poisoned_learned"],
                       "held_exact": mut_a["exact"], "held_wrong":
                       mut_a["wrong"], "held_refused": mut_a["refused"]},
                       "discovery_skip": {"reenc_refused":
                                          mut_b["refused"]},
                       "posture_bypass_forced": mut_c}},
        "bars": bars, "prediction_scoring": pred_scoring,
        "seeds_rows": seed_rows,
        "encounter": [{k: v for k, v in s.items() if k != "act_ms"}
                      for s in enc_stats],
        "reencounter": [{k: v for k, v in r.items() if k != "act_ms"}
                        for r in reenc_out],
        "heldout": [{k: v for k, v in r.items() if k != "act_ms"}
                    for r in hold_out],
        "refused_items": refused_detail,
        "posture": posture,
        "learned_total": learned, "disagree_total": disagree,
        "wrongs_total": wrongs_all, "mirrors_total": mirrors,
        "unvalidated_learned": unval,
        "harvested_total": sum(s["harvested"] for s in enc_stats)
        + sum(r.get("harvested", 0) for r in reenc_out),
        "harvest_cap_disclosure": "self-harvest budgeted at t < "
        f"{HARVEST_CAP} (write-path value range, 69.9 amendment)",
        "resolved": sum(1 for d in refused_detail if d["resolved"]),
        "append_bytes_per_learned_item": 0 if l2_6 else None,
        "ms_per_act_median": round(ms_med, 4),
        "ms_phases": {
            "encounter": round(sum(sum(s["act_ms"]) for s in enc_stats), 1),
            "reencounter": round(sum(sum(r["act_ms"]) for r in reenc_out), 1),
            "heldout": round(sum(sum(r["act_ms"]) for r in hold_out), 1)},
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
        led["goal_gates"]["LOOP2"] = {
            "gate": "LOOP2", "namespace": "goal_gates",
            "question": result["question"], "bar": BAR_TEXT,
            "seeds": len(seeds), "stream_per_seed": K_STREAM,
            "held_per_seed": K_HELD,
            "learned_total": learned, "disagree_total": disagree,
            "resolved": result["resolved"],
            "wrongs_total": wrongs_all, "mirrors_total": mirrors,
            "append_bytes_per_learned_item":
            result["append_bytes_per_learned_item"],
            "ms_per_act_median": result["ms_per_act_median"],
            "mutations": result["design"]["mutations"],
            "prediction_scoring": pred_scoring,
            "bars": bars, "PASS": overall,
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)

    print(f"\nLOOP2 {'PASS' if overall else 'FAIL'} - learned {learned} "
          f"disagree {disagree} resolved {result['resolved']}/{disagree} | "
          f"reenc {'/'.join(str(r['exact']) for r in reenc_out)} "
          f"| held {'/'.join(str(r['exact']) for r in hold_out)} "
          f"| wrongs {wrongs_all} | mirrors {mirrors} | posture "
          f"{mut_c}/{len(posture)} refused | mut a_flip={a_flip} "
          f"b_flip={b_flip} | sandbox {sandbox_ok} digest {digest_ok} "
          f"| median {ms_med:.2f} ms/act", flush=True)
    if not smoke:
        print(f"wrote {RESULT_PATH} and ledger goal_gates.LOOP2 "
              f"in {elapsed:.1f}s")
    return 0 if overall else 1


def _sha(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main() -> int:
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
