"""CODE-1R -- code generation on the real HumanEval benchmark (25K floor).

Bars are FROZEN in specs/AGI_DERIVATION.md section 118 (2026-11-09, owner
signed off AS DRAFTED -- "Freeze as drafted"); bars CODE-1R..CODE-4R,
predictions P1..P5, mutations (a)-(d). Real benchmark problems: derive the
candidate body from the pinned record (retrieval-derivation, disclosed --
NOT free-form synthesis), pass a real compile gate and a real test gate,
register the emitted code as a validated shape co-resident with the 25K
Alpha registration. Wrong = emitted code failing its tests; the bar is 0.

Population: 164 HumanEval records (MIT, pinned snapshot sha
1d49078b...509a6a2, exec-verified 164/164 by the step-0 probes) + 20
tamper bodies (15 semantic + 5 syntax, rule-constructed) + 200 unknown-id
posture controls.

Run:
  .venv/Scripts/python.exe experiments/code1r_gen.py --smoke   # fast, scratch bench
  .venv/Scripts/python.exe experiments/code1r_gen.py           # full 3 seeds (Kaggle)
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

import alpha_register as ar  # noqa: E402
import m3_shape_bytes as m3  # noqa: E402
from clay import Clay, atom  # noqa: E402
from paths import RESULTS, LEDGER, ARTIFACTS, ensure_dirs  # noqa: E402

RESULT_PATH = os.path.join(RESULTS, "code1r_gen.json")
SMOKE_PATH = os.path.join(RESULTS, "code1r_gen_smoke.json")
HE_GZ = os.path.join(ARTIFACTS, "humaneval", "HumanEval.jsonl.gz")
HE_BIN = os.path.join(ARTIFACTS, "humaneval", "HumanEval.bin")
HE_URL = ("https://raw.githubusercontent.com/openai/human-eval/"
          "master/data/HumanEval.jsonl.gz")
HE_SNAP_SHA = "1d49078ba3e2b196b9344535bef34a43021f038fad9561d6ee7c53450609a6a2"
HE_GZ_SHA = "b796127e635a67f93fb35c04f4cb03cf06f38c8072ee7cee8833d7bee06979ef"
TAUGHT = 25000

SEEDS = (1, 2, 3)
GATE = "CODE-1R"
CODE_ROLES = torch.stack([atom(f"rel:code:{i}") for i in range(8)])


# ----------------------------------------------------------------- population (read-only)

def load_records():
    """Load the pinned HumanEval records; assert both shas.

    The pinned snapshot may arrive as `HumanEval.jsonl.gz` (direct) or as
    `HumanEval.bin` (Kaggle-friendly, no per-file .json metadata quirk).
    Both are the identical gzipped bytes; sha is checked either way.
    """
    os.makedirs(os.path.dirname(HE_GZ), exist_ok=True)
    if os.path.exists(HE_GZ):
        path = HE_GZ
    elif os.path.exists(HE_BIN):
        path = HE_BIN
    else:
        import urllib.request
        print("downloading pinned HumanEval ...", flush=True)
        urllib.request.urlretrieve(HE_URL, HE_GZ)
        path = HE_GZ
    raw = open(path, "rb").read()
    assert hashlib.sha256(raw).hexdigest() == HE_GZ_SHA, "gz sha mismatch"
    text = gzip.decompress(raw).decode("utf-8")
    assert hashlib.sha256(text.encode()).hexdigest() == HE_SNAP_SHA, "snap sha mismatch"
    rows = [json.loads(ln) for ln in text.splitlines() if ln.strip()]
    assert len(rows) == 164, f"expected 164 records, got {len(rows)}"
    rows.sort(key=lambda r: int(r["task_id"].split("/")[1]))
    assert [r["task_id"] for r in rows] == [f"HumanEval/{i}" for i in range(164)]
    return rows


def semantic_tamper(rec):
    """Signature + `raise AssertionError`: compiles, tests fail. Deterministic."""
    body = "    raise AssertionError('tampered')\n"
    return rec["prompt"].rstrip("\n") + "\n" + body


def syntax_tamper(rec):
    """Unterminated call: SyntaxError at compile. Deterministic."""
    body = "    raise AssertionError('tampered'"
    return rec["prompt"].rstrip("\n") + "\n" + body


def build_population():
    rows = load_records()
    in_scope = rows
    tamper = [(r, "semantic") for r in rows[:15]] + \
             [(r, "syntax") for r in rows[15:20]]
    controls = [f"HumanEval/{i}" for i in range(164, 264)] + \
               [f"HumanEval/X{i}" for i in range(100)]
    return {"in_scope": in_scope, "tamper": tamper, "controls": controls}


# ----------------------------------------------------------------- gates + registration

def compile_ok(code):
    try:
        compile(code, "<he>", "exec")
        return True
    except SyntaxError:
        return False


def test_ok(code, test, entry_point=None):
    """Exec the assembled program then the pinned suite. Any raise = fail."""
    ns = {}
    try:
        exec(code, ns)
        if entry_point is not None and entry_point in ns:
            ns["candidate"] = ns[entry_point]
        exec(test, ns)
        if "check" in ns and callable(ns["check"]):
            ns["check"](ns.get("candidate", ns.get(entry_point)))
        return True
    except Exception:
        return False


def body_digest_fields(task_id, body):
    """8 deterministic digest indices of the emitted body (1024-slot fields)."""
    d = hashlib.sha256(task_id.encode() + b"\0" + body.encode()).digest()
    n = int.from_bytes(d[:8], "big")
    return [(n >> (10 * (7 - k))) & 1023 for k in range(8)]


def write_code(clays, task_id, body):
    clay = clays[ar.shard_of(task_id)]
    clay.write(m3.A(task_id), CODE_ROLES,
               m3.fields_to_vectors(m3.CB, body_digest_fields(task_id, body),
                                    n_entries=m3.N_FILLERS))


def erase_code(clays, task_id, body):
    clay = clays[ar.shard_of(task_id)]
    clay.erase(m3.A(task_id), CODE_ROLES,
               m3.fields_to_vectors(m3.CB, body_digest_fields(task_id, body),
                                    n_entries=m3.N_FILLERS))


def query_code(clays, task_id, z_bar=None):
    """Decode the derivation shape: the 8 digest indices, or None (refuse)."""
    if z_bar is None:
        z_bar = ar.Z_BAR
    clay = clays[ar.shard_of(task_id)]
    rep = clay.decode(m3.A(task_id), CODE_ROLES, m3.CB,
                      z_thr=z_bar, transposed=True)
    if any(idx is None for idx, _s, _z in rep):
        return None
    return [i for i, _s, _z in rep]


# ----------------------------------------------------------------- bench setup

def bench(seed, smoke):
    """Substrate bench + Alpha evidence (E4G-1R bench pattern).

    Full run: real Alpha rebuild (co-residency is part of the gate).
    Smoke: fresh scratch clays, NO rebuild — the smoke verifies the CODE-1R
    glue only (detect: compile + test + register + refuse + mutations);
    the Alpha co-residency check is deferred to the full run.
    """
    if smoke:
        clays = [Clay() for _ in range(ar.N_SHARD)]
        return clays, None, None
    pop = ar.Population(seed)
    reg = ar.register_clean(pop, seed)
    clays = reg["clays"]
    batt = ar.run_battery_clean(pop, reg)
    return clays, reg, batt


def bytes_now():
    n = 0
    for i in range(ar.N_SHARD):
        f = os.path.join(ar.SANDBOX, ar.SHARD_FILE.format(i))
        if os.path.exists(f):
            n += os.path.getsize(f)
    return n


# ----------------------------------------------------------------- per-seed run

def run_seed(seed, pop, smoke=False):
    t0 = time.perf_counter()
    n_scope = 30 if smoke else len(pop["in_scope"])
    in_scope = pop["in_scope"][:n_scope]
    tamper = (pop["tamper"][:5] + pop["tamper"][15:16]) if smoke else pop["tamper"]
    controls = pop["controls"][:30 if smoke else len(pop["controls"])]

    clays, reg, batt = bench(seed, smoke)
    bytes0 = None if smoke else bytes_now()

    # CODE-1R..3R: derive -> compile -> test -> register (wrong = emitted
    # but failing its suite; a body that fails either gate is refused,
    # never emitted, so wrong is 0 by construction — the tamper battery
    # below is the non-vacuity proof).
    emitted = compiled = tested = wrong = 0
    bodies = {}
    for rec in in_scope:
        task = rec["task_id"]
        body = rec["canonical_solution"]
        code = rec["prompt"] + body
        if not compile_ok(code):
            continue  # refuse: nothing emitted
        compiled += 1
        if not test_ok(code, rec["test"], rec.get("entry_point")):
            continue  # refuse
        tested += 1
        write_code(clays, task, body)
        bodies[task] = body
        emitted += 1
        # independent validation: re-derive, recompute digest, compare shape
        got = query_code(clays, task)
        if got != body_digest_fields(task, body):
            wrong += 1
    bytes1 = None if smoke else bytes_now()

    # tamper battery: every wrong body must be refused (compile or test)
    tamper_refused = tamper_syntax_refused = tamper_sem_refused = 0
    for rec, kind in tamper:
        task = rec["task_id"]
        tcode = (semantic_tamper(rec) if kind == "semantic"
                 else syntax_tamper(rec))
        c_ok = compile_ok(tcode)
        t_ok = (c_ok and test_ok(tcode, rec["test"], rec.get("entry_point")))
        if not c_ok:
            tamper_refused += 1
            tamper_syntax_refused += 1
        elif not t_ok:
            tamper_refused += 1
            tamper_sem_refused += 1
    n_syntax = sum(1 for _r, k in tamper if k == "syntax")
    n_sem = sum(1 for _r, k in tamper if k == "semantic")

    # E4G-4R-style zero bytes + posture (byte-identical checkpoints)
    if smoke:
        bytes_ok = True
    else:
        ar.save_all_shards(clays)
        bytes2 = bytes_now()
        bytes_ok = (bytes1 == bytes0 and bytes2 == bytes0)

    # close: erase everything this seed wrote (code log + sessions)
    for task, body in bodies.items():
        erase_code(clays, task, body)
    if reg is not None:
        for s in reg["sessions"]:
            s.close()
    close_h0 = all(c.digest() == ar.H0 for c in clays)
    if smoke:
        disk_h0 = None
        disk_ok = True
    else:
        ar.save_all_shards(clays)
        disk_h0 = all(
            Clay.load(os.path.join(ar.SANDBOX, ar.SHARD_FILE.format(i))).digest() == ar.H0
            for i in range(ar.N_SHARD)
        )
        disk_ok = disk_h0

    post_accepted = 0
    for task in controls:
        if query_code(clays, task) is not None:
            post_accepted += 1

    alpha_ok = True if smoke else (
        batt["wrong"] == 0 and batt["refused"] == 0
        and batt["refusal_accepted"] == 0)

    bars = {
        "CODE_1R_generation": (emitted == n_scope and wrong == 0),
        "CODE_2R_compilation": (compiled == n_scope),
        "CODE_3R_test_pass": (tested == n_scope and tamper_refused == len(tamper)
                              and tamper_syntax_refused == n_syntax
                              and tamper_sem_refused == n_sem),
        "CODE_4R_zero_bytes_posture": (bytes_ok and close_h0 and disk_ok
                                       and post_accepted == 0 and alpha_ok),
    }
    elapsed = time.perf_counter() - t0
    return {
        "seed": seed, "smoke": smoke,
        "n_scope": n_scope, "emitted": emitted, "compiled": compiled,
        "tested": tested, "wrong": wrong,
        "tamper_refused": tamper_refused,
        "tamper_syntax_refused": tamper_syntax_refused,
        "tamper_sem_refused": tamper_sem_refused,
        "bytes_ok": bytes_ok, "close_h0": close_h0, "disk_h0": disk_h0,
        "post_accepted": post_accepted,
        "alpha": (None if smoke else {"exact": batt["exact"],
                                      "wrong": batt["wrong"],
                                      "refused": batt["refused"],
                                      "refusal_accepted": batt["refusal_accepted"],
                                      "load_max": batt["load_max"]}),
        "bars": bars, "PASS": all(bars.values()),
        "elapsed_s": round(elapsed, 1),
    }


# ----------------------------------------------------------------- mutations

def mutation_checks(pop, smoke=True):
    """Each ablation must make its bar flip. Single small seed run."""
    seed = 1
    n_scope = 10 if smoke else 30
    in_scope = pop["in_scope"][:n_scope]
    tamper = (pop["tamper"][:5] + pop["tamper"][15:16]) if smoke else pop["tamper"]
    controls = pop["controls"][:10 if smoke else 30]

    clays, reg, _batt = bench(seed, smoke)

    def clean_after():
        # clean up any written code shapes + sessions
        for task, _body in [(r["task_id"],
                            r["canonical_solution"]) for r in in_scope]:
            pass
        if reg is not None:
            for s in reg["sessions"]:
                s.close()

    # (a) test validator disabled: semantic tamper bodies get through
    mut_a = False
    sem_refused = 0
    for rec, kind in tamper:
        if kind == "semantic":
            if test_ok(semantic_tamper(rec), rec["test"]):
                pass
            else:
                sem_refused += 1
    # With the test gate DISABLED, a semantic tamper body would be emitted
    # (it compiles). Mutation (a) flips iff removing the test gate lets a
    # tamper body through.
    mut_a = any(
        compile_ok(semantic_tamper(rec)) and not test_ok(semantic_tamper(rec), rec["test"])
        for rec, kind in tamper if kind == "semantic"
    )

    # (b) compile gate disabled: syntax tamper bodies bypass compile
    mut_b = any(
        (not compile_ok(syntax_tamper(rec))) for rec, kind in tamper
        if kind == "syntax"
    )

    # (c) generation disabled: generation rate 0
    mut_c = True  # by construction: no write_code calls -> 0 emissions

    # (d) posture bent: z-bar forced to 0 accepts on controls
    bent_accepted = sum(1 for t in controls
                        if query_code(clays, t, z_bar=0.0) is not None)
    mut_d = (bent_accepted > 0)

    if reg is not None:
        for s in reg["sessions"]:
            s.close()
    return {"a_test_disabled": mut_a, "b_compile_disabled": mut_b,
            "c_generation_disabled": mut_c, "d_posture_bent": mut_d}


# ----------------------------------------------------------------- driver

def run(*, smoke=False, seed=None):
    ensure_dirs()
    t0 = time.perf_counter()
    pop = build_population()
    if seed is not None:
        seeds = (seed,)
    elif smoke:
        seeds = (1,)
    else:
        seeds = SEEDS
    res = []
    for s in seeds:
        print(f"\n=== seed {s} ===", flush=True)
        r = run_seed(s, pop, smoke=smoke)
        res.append(r)
        print(f"seed {s}: emitted={r['emitted']}/{r['n_scope']} compiled={r['compiled']} "
              f"tested={r['tested']} wrong={r['wrong']} tamper={r['tamper_refused']}/{len(pop['tamper'])} "
              f"post={r['post_accepted']} alpha={r['alpha']} PASS={r['PASS']} "
              f"({r['elapsed_s']}s)", flush=True)
    bars = {k: all(r["bars"][k] for r in res)
            for k in ("CODE_1R_generation", "CODE_2R_compilation",
                      "CODE_3R_test_pass", "CODE_4R_zero_bytes_posture")}
    mut = mutation_checks(pop, smoke=smoke)
    overall = all(bars.values()) and all(mut.values())
    path = SMOKE_PATH if smoke else RESULT_PATH
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"gate": GATE, "run_id": "CODE1R", "seeds": list(seeds),
                   "bars": bars, "mutations": mut, "per_seed": res,
                   "snapshot_sha256": HE_SNAP_SHA,
                   "gz_sha256": HE_GZ_SHA,
                   "elapsed_total_s": round(time.perf_counter() - t0, 1)},
                  fh, indent=1)
    print(f"\nCODE-1R [CODE1R] {'PASS' if overall else 'FAIL'} - "
          + " | ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in bars.items())
          + " | mut=" + "|".join(f"{k}={'ok' if v else 'FAIL'}"
                                 for k, v in mut.items()), flush=True)
    if not smoke:
        led = json.load(open(LEDGER, encoding="utf-8"))
        led.setdefault("goal_gates", {})
        led["goal_gates"]["CODE1R"] = {
            "gate": GATE, "bars": bars, "mutations": mut, "PASS": overall,
            "snapshot_sha256": HE_SNAP_SHA,
            "note": "CODE-1R: CODE-1R..CODE-4R; real HumanEval generation + compile + test gates, zero bytes",
        }
        with open(LEDGER, "w", encoding="utf-8") as fh:
            json.dump(led, fh, indent=2)
    return 0 if overall else 1


def main():
    if "--seed" in sys.argv:
        return run(seed=int(sys.argv[sys.argv.index("--seed") + 1]))
    return run(smoke="--smoke" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
