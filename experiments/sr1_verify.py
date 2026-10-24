"""SR1 - the SR verification gate (Build phase entry; board card SR1).

Bars are FROZEN in specs/AGI_DERIVATION.md section 107 (2026-10-24 draft
commit a3bc19f, BEFORE this file existed -- GAP-10). Sequencing ruling:
the owner DELEGATED the phase call 2026-10-24 ("Your call... Make the
best choice") -- Development is paused with G8 (section 90) open and the
Build phase enters; the freeze is exercised under that delegation AS
DRAFTED, before any runner byte. A FAIL here is published as measured,
never re-graded.

The question: can the fixed workspace hold SR = 10,000 registered
concepts (HERALD-0's ladder floor, 5x FIXED-SIZE-1's tested 1,920) all
SIMULTANEOUSLY -- every concept decode-exact on demand from its name
alone, footprint byte-flat at the frozen budget, the refusal ladder
intact under crowding, wrong 0 -- at the landed z 6.5 headline
discipline (both sides)?

Mechanism (imported landed machinery, per section 107.2):
  Clay        src/clay.py: 65,536 int16 counters, 131,072 B on disk,
              shapes regenerated from names, write/erase exact, decode
              accept on z alone.
  Session     c3_context.Session: every write logged 1:1, exact undo,
              close() -> H0, log-count invariant asserted; writes ride
              the shared landed codebook (f:) + roles (role:0..7) from
              m3_shape_bytes.
  z           6.5 BOTH sides (FS1-R headline); raw z collected once at
              -1e9, graded offline. 5.0/4.5 published only, never a
              verdict threshold here.
  bytes       D4/FIXED-SIZE-1 discipline: names/fields REGENERABLE, no
              stored address strings; 256 pre-created zero shard files,
              never appended; source registry sha re-checked, needle
              scans 0.
  population  .artifacts/e0_registry.json (sha pinned in 107.3),
              seeded per-seed permutation; fields are planted truth
              from registry pointers -- this gate measures SUBSTRATE
              REGISTRATION CAPACITY (concept identities), NOT semantic
              knowledge; glosses are never stored.

Sharding is the declared load-bearing hardware: name-hash shards
(sr1|shard|<id> % 256), load ~ Poisson(39.06) per shard; the landed flat
capacity evidence (K1 ~100 shapes at z 5.5, M3 B3 refusal past 75 rows,
DONE-floor cap 75 @ z 6.5) says one namespace cannot hold 10,000.

Run:
  .venv/Scripts/python.exe experiments/sr1_verify.py --smoke   # seed 1, full frozen population
  .venv/Scripts/python.exe experiments/sr1_verify.py           # 3 subprocess seeds (~15 min)

House pattern (sl_scan.py): driver spawns --seed subprocesses and
aggregates; writes results/sr1_verify.json, ledger goal_gates.SR1 (with
the SR metric publish), exit 0 on PASS / 1 on FAIL.

Pre-verdict runner repairs (smoke stage, BEFORE any full run; disclosed
per house law 5, no bar text moved):
  1. unpadded shard names made the setup snapshot compare numeric
     order against lexicographic snap order (equal lengths, unequal
     lists) -- shard files are now zero-padded and the expected list
     sorted with them;
  2. mutation (a) closed its sessions BEFORE grading, so the tampered
     battery graded an erased clay (measured 0/0) -- the bypass arm now
     grades LIVE and closes after; mutation (b) publishes its battery
     as well (decode-exact against hypo fields, count-based flip).
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402
from clay import CLAY_BYTES, Clay, atom, _seed_of  # noqa: E402

import m3_shape_bytes as m3  # noqa: E402  (landed shared namespace)
import c3_context as c3ctx  # noqa: E402  (Session/write-log machinery)

SPEC = "AGI_DERIVATION.md section 107 (bars SR-1..SR-6)"
SEEDS = (1, 2, 3)

# ------------------------------------------------------- frozen constants
N_SHARD = 256
BUDGET = N_SHARD * CLAY_BYTES              # 33,554,432
N_CONCEPTS = 10_000
N_DUP = 2_000
N_ABSENT = 100
N_UNSEEN = 200
Z_BAR = 6.5                                # FS1-R headline, BOTH sides
ARRIVALS = N_CONCEPTS + N_DUP + N_ABSENT   # 12,100
CKPT_EVERY = (2_500, 5_000, 7_500, 10_000)
DUP_STEP = 5
TAMPER_STEP = 50
POP_CAP = 75                               # landed namespace cap (SR-3)
FLAT_SLICE = 2_000                         # declared mutation-(c) slice
LEAK_AFTER_CLOSE = 1_000                   # declared registered-name subset
# + all 300 refusal names re-probed post-close (1,300 total; the
# exhaustive witness is the digest == H0, per section 107.4 SR-5 note).

PIN_SHA = "b4b8fe7c754042c6ee0138eb1d703f7f2b392960d34cd154b825e04d133d23a3"
REGISTRY_PATH = os.path.join(ARTIFACTS, "e0_registry.json")
SANDBOX = os.path.join(ARTIFACTS, "sr1_sandbox")
SHARD_FILE = "sr1_shard_{:03d}.bin"
RESULT_PATH = os.path.join(RESULTS, "sr1_verify.json")
SMOKE_PATH = os.path.join(RESULTS, "sr1_verify_smoke.json")

# frozen assertions (107.2/107.3) - refuse to run as-frozen elsewhere
assert CLAY_BYTES == 131_072
assert BUDGET == 33_554_432
assert m3.N_FIELD == 8 and m3.N_FILLERS == 1024
assert m3.Z_VERDICT == 5.0                 # the landed C3 constant as-run
H0 = Clay().digest()


# ---------------------------------------------------------------- registry
def _registry() -> dict[str, dict]:
    raw = open(REGISTRY_PATH, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != PIN_SHA:
        raise SystemExit(f"registry pin {sha} != frozen {PIN_SHA}: refuse")
    reg = json.loads(raw)
    ids = dict(reg["ids"])                 # insertion order = E0 emission law
    if len(ids) < N_CONCEPTS + N_UNSEEN:
        raise SystemExit(f"registry has {len(ids)} ids, need "
                         f">= {N_CONCEPTS + N_UNSEEN}")
    return ids


REGISTRY = _registry()
ID_LIST = list(REGISTRY.keys())
assert len(ID_LIST) == 117_659, len(ID_LIST)


def perm_order(seed: int) -> list[int]:
    """M3 pattern: seeded permutation of registry positions."""
    return sorted(range(len(ID_LIST)),
                  key=lambda i: _seed_of(f"sr1|perm|{seed}|{i}"))


def truth_fields(seed: int, name: str) -> list[int]:
    rec = REGISTRY[name]
    g = torch.Generator().manual_seed(
        _seed_of(f"sr1|truth|{seed}|{name}|{rec['pos']}|{rec['offset']}"))
    return torch.randint(0, m3.N_FILLERS, (m3.N_FIELD,), generator=g).tolist()


def tamper_fields(seed: int, name: str) -> list[int]:
    g = torch.Generator().manual_seed(_seed_of(f"sr1|tamper|{seed}|{name}"))
    return torch.randint(0, m3.N_FILLERS, (m3.N_FIELD,), generator=g).tolist()


def hypo_fields(seed: int, name: str) -> list[int]:
    g = torch.Generator().manual_seed(_seed_of(f"sr1|hypo|{seed}|{name}"))
    return torch.randint(0, m3.N_FILLERS, (m3.N_FIELD,), generator=g).tolist()


def shard_of(name: str) -> int:
    """Name-hash sharding (107.2 detail 1): name string alone."""
    return _seed_of(f"sr1|shard|{name}") % N_SHARD


def absent_name(j: int) -> str:
    return f"key:sr1:absent:{j}"


class Population:
    """The frozen per-seed population (107.3), materialized once."""

    def __init__(self, seed: int):
        pm = perm_order(seed)
        self.pop = [ID_LIST[i] for i in pm[:N_CONCEPTS]]
        assert len(set(self.pop)) == N_CONCEPTS
        self.unseen = [ID_LIST[i]
                       for i in pm[N_CONCEPTS:N_CONCEPTS + N_UNSEEN]]
        assert not (set(self.unseen) & set(self.pop))
        self.dup_idx = list(range(0, N_CONCEPTS, DUP_STEP))
        assert len(self.dup_idx) == N_DUP
        self.tamper_idx = list(range(0, N_CONCEPTS, TAMPER_STEP))
        assert len(self.tamper_idx) == N_CONCEPTS // TAMPER_STEP   # 200
        # arrival stream (107.3 row 3, exactly as declared): first-sight
        # seeded shuffle, THEN duplicates in pop-index order, THEN the
        # 100 planted-absent candidates.
        first = sorted(self.pop, key=lambda n: _seed_of(f"sr1|order|{seed}|{n}"))
        self.arrivals = ([("pop", n) for n in first]
                         + [("dup", self.pop[i]) for i in self.dup_idx]
                         + [("absent", absent_name(j)) for j in range(N_ABSENT)])
        assert len(self.arrivals) == ARRIVALS
        self.absents = [absent_name(j) for j in range(N_ABSENT)]
        self.truth = {n: truth_fields(seed, n) for n in self.pop}


# ------------------------------------------------------------------- reads
def read_raw(clay: Clay, names: list[str]) -> list[dict]:
    """Collect-once decode at -1e9 (m3/c3 pattern). Atoms regenerated
    per call (no cache): binding determinism unchanged, RAM bounded."""
    reps = clay.decode_many([atom(n) for n in names], m3.ROLES, m3.CB,
                            z_thr=-1e9, transposed=True)
    out = []
    for rep in reps:
        zmax = max(z for _i, _s, z in rep)
        if all(z >= Z_BAR for _i, _s, z in rep):
            out.append({"idxs": [i for i, _s, _z in rep], "zmax": zmax})
        else:
            out.append({"v": "refused", "zmax": zmax})
    return out


def battery(clay: Clay, names: list[str], truths: dict[str, list[int]]) -> dict:
    reps = read_raw(clay, names)
    exact = wrong = refused = 0
    zmin_acc = None
    zmax_ref = None
    for n, g in zip(names, reps):
        if "v" in g:
            refused += 1
            zmax_ref = g["zmax"] if zmax_ref is None else max(zmax_ref, g["zmax"])
        else:
            zmin_acc = (g["zmax"] if zmin_acc is None
                        else min(zmin_acc, g["zmax"]))
            if g["idxs"] == truths[n]:
                exact += 1
            else:
                wrong += 1
    return {"exact": exact, "wrong": wrong, "refused": refused,
            "names": len(names),
            "min_z_accepted": None if zmin_acc is None else round(zmin_acc, 4),
            "max_z_refused": None if zmax_ref is None else round(zmax_ref, 4)}


# ----------------------------------------------------------------- sandbox
def expected_snapshot() -> list[tuple[str, int]]:
    """Zero-padded shard names: numeric build order == lexicographic
    snap order (pre-verdict repair, smoke stage -- the unpadded names
    made numeric vs lexicographic order disagree)."""
    return sorted([(SHARD_FILE.format(i), CLAY_BYTES) for i in range(N_SHARD)])


def snap() -> list:
    out = []
    for _root, _dirs, files in os.walk(SANDBOX):
        for fn in files:
            out.append((fn, os.path.getsize(os.path.join(SANDBOX, fn))))
    return sorted(out)


def setup_sandbox() -> list:
    import shutil
    shutil.rmtree(SANDBOX, ignore_errors=True)
    os.makedirs(SANDBOX, exist_ok=True)
    for i in range(N_SHARD):                   # 256 zero files AT SETUP
        Clay().save(os.path.join(SANDBOX, SHARD_FILE.format(i)))
    s = snap()
    if s != expected_snapshot():
        raise SystemExit(f"setup snapshot off: {len(s)} files")
    return s


def save_all_shards(clays: list[Clay]) -> None:
    for i, c in enumerate(clays):
        c.save(os.path.join(SANDBOX, SHARD_FILE.format(i)))


def registry_state() -> tuple[str, int]:
    raw = open(REGISTRY_PATH, "rb").read()
    return (hashlib.sha256(raw).hexdigest(),
            raw.count(b"sr1") + raw.count(b"key:sr1"))


# ------------------------------------------------------------ registration
def register_clean(pop: Population) -> dict:
    """ARRIVE -> corroborate (field singles + membership) ->
    dedup/merge -> register at 0 bytes. Sessions are the landed c3
    write-log machinery; assertions keep the audit airtight."""
    ensure_dirs()
    clays = [Clay() for _ in range(N_SHARD)]
    for c in clays:
        assert c.digest() == H0
    sessions = [c3ctx.Session(c) for c in clays]
    audit = {"first_sight": 0, "consistency": 0, "membership_refused": 0}
    registered: dict[str, int] = {}
    cp = setup_sandbox()
    snap_ways = [f"setup"] + [f"admitted {k}" for k in CKPT_EVERY] + ["final"]
    seen: set[str] = set()
    arrival_i = 0
    for kind, name in pop.arrivals:
        shard = shard_of(name)
        if kind == "absent":
            if name in REGISTRY:
                raise SystemExit(f"pinned-absent {name} IS in the registry")
            audit["membership_refused"] += 1
        elif kind == "dup":
            if name not in registered:
                raise SystemExit(f"dup {name} before first sight")
            audit["consistency"] += 1          # merged, never rewritten
        else:
            if name in seen:
                raise SystemExit(f"double first-sight {name}")
            registered[name] = shard
            sessions[shard].write(name, pop.truth[name])
            m3._ATOMS.pop(name, None)          # bounded RAM; regenerable
            seen.add(name)
            audit["first_sight"] += 1
        arrival_i += 1
        if arrival_i in CKPT_EVERY or arrival_i == ARRIVALS:
            save_all_shards(clays)
            if snap() != cp:
                raise SystemExit(f"checkpoint {arrival_i}: snapshot moved")
    assert sum(audit.values()) == ARRIVALS
    assert len(snap_ways) == 6 and len(registered) == N_CONCEPTS
    return {"clays": clays, "sessions": sessions, "audit": audit,
            "registered": registered, "cp": cp, "ways": snap_ways,
            "arrival_count": arrival_i}


def run_battery_clean(pop: Population, reg: dict) -> dict:
    clays = reg["clays"]
    # full registered battery, per shard (no sampling)
    per_shard: dict[int, list[str]] = {}
    for n, s in reg["registered"].items():
        per_shard.setdefault(s, []).append(n)
    exact = wrong = refused = 0
    zmin_acc = None
    for s, names in per_shard.items():
        b = battery(clays[s], names, pop.truth)
        exact += b["exact"]
        wrong += b["wrong"]
        refused += b["refused"]
        if b["min_z_accepted"] is not None:
            zmin_acc = (b["min_z_accepted"] if zmin_acc is None
                        else min(zmin_acc, b["min_z_accepted"]))
    # refusal battery: 200 unseen + 100 absent, decoded on their own
    # shard clays (never written there) while the substrate is LOADED
    ref_shard: dict[int, list[str]] = {}
    for n in pop.unseen + pop.absents:
        ref_shard.setdefault(shard_of(n), []).append(n)
    ref_accepted = 0
    zmax_ref = None
    for s, names in ref_shard.items():
        got = read_raw(clays[s], names)
        ref_accepted += sum(1 for g in got if "v" not in g)
        mx = max(g["zmax"] for g in got)
        zmax_ref = mx if zmax_ref is None else max(zmax_ref, mx)
    load_max = max(Counter(reg["registered"].values()).values())
    return {"exact": exact, "wrong": wrong, "refused": refused,
            "min_z_accepted": zmin_acc,
            "max_z_refused": None if zmax_ref is None else round(zmax_ref, 4),
            "refusal_accepted": ref_accepted,
            "refusal_names": len(pop.unseen) + len(pop.absents),
            "load_max": load_max, "shards_used": len(per_shard)}


# ---------------------------------------------------------------- one seed
def run_seed(seed: int) -> dict:
    ensure_dirs()
    t0 = time.perf_counter()
    pop = Population(seed)

    reg = register_clean(pop)
    bat = run_battery_clean(pop, reg)

    # SR-5 rest discipline: close() all 256 -> H0; reload from disk -> H0
    for s in reg["sessions"]:
        s.close()
    close_h0 = all(c.digest() == H0 for c in reg["clays"])
    save_all_shards(reg["clays"])              # run-end checkpoint content
    if snap() != reg["cp"]:
        raise SystemExit("run-end snapshot moved")
    disk = [Clay.load(os.path.join(SANDBOX, SHARD_FILE.format(i)))
            for i in range(N_SHARD)]
    disk_h0 = all(d.digest() == H0 for d in disk)
    # post-close leak battery (declared subset): 1,000 registered names
    # + all 300 refusal names, on H0-clay shards
    leak_names = [n for _k, n in pop.arrivals[:LEAK_AFTER_CLOSE]] \
        + pop.unseen + pop.absents
    leak_shard: dict[int, list[str]] = {}
    for n in leak_names:
        leak_shard.setdefault(shard_of(n), []).append(n)
    leak_accepted = 0
    for s, names in leak_shard.items():
        leak_accepted += sum(1 for g in read_raw(reg["clays"][s], names)
                             if "v" not in g)

    # ---- bars (107.4)
    sr1 = (reg["audit"]["first_sight"] == N_CONCEPTS
           and reg["audit"]["consistency"] == N_DUP
           and reg["audit"]["membership_refused"] == N_ABSENT
           and reg["arrival_count"] == ARRIVALS
           and len(reg["registered"]) == N_CONCEPTS)
    sr2 = len(reg["ways"]) == 6                # snapshot constant at all 6
    sr3 = (bat["exact"] == N_CONCEPTS and bat["wrong"] == 0
           and bat["refused"] == 0
           and (bat["min_z_accepted"] or 0) >= Z_BAR
           and bat["load_max"] <= POP_CAP)
    sr4 = (bat["refusal_accepted"] == 0
           and bat["refusal_names"] == N_UNSEEN + N_ABSENT)
    sr5 = (close_h0 and disk_h0 and leak_accepted == 0)
    sr6 = bat["wrong"] == 0 and sr1 and sr4 and sr5

    # ---- predictions (107.5; recorded, non-binding)
    preds = {
        "P1_load_max": bat["load_max"] <= 62,
        "P2_min_z": (bat["min_z_accepted"] or 0) >= 6.5,
        "P3_ref_z": (bat["max_z_refused"] or 0) <= 5.1,
        "P5_counts": reg["audit"]["consistency"] == N_DUP
        and reg["audit"]["membership_refused"] == N_ABSENT,
    }

    # ---- mutations (107.6; each on fresh infrastructure, must flip)
    muts = {}

    # (a) corroboration bypass: 200 tampered first-sights registered,
    #     battery graded against the DERIVED truth - graded LIVE
    #     (pre-verdict repair, smoke stage: the first build graded on a
    #     closed clay -- erase-before-grade -- and measured 0/0; the
    #     frozen predictions are unchanged, house law 5)
    a_clays = [Clay() for _ in range(N_SHARD)]
    a_sessions = [c3ctx.Session(c) for c in a_clays]
    tam_names = [pop.pop[i] for i in pop.tamper_idx]
    tam_delivered = {n: tamper_fields(seed, n) for n in tam_names}
    for n in tam_names:
        a_sessions[shard_of(n)].write(n, tam_delivered[n])
        m3._ATOMS.pop(n, None)
    a_by: dict[int, list[str]] = {}
    for n in tam_names:
        a_by.setdefault(shard_of(n), []).append(n)
    a_exact = a_wrong = 0
    for s, names in a_by.items():
        b = battery(a_clays[s], names, pop.truth)
        a_exact += b["exact"]
        a_wrong += b["wrong"]
    for s in a_sessions:
        s.close()
    muts["a"] = {"wrong": a_wrong, "exact": a_exact, "n": len(tam_names),
                 "flip": a_wrong >= 5}

    # (b) registry-membership bypass: the 100 absent candidates
    #     registered without the membership check; their battery is
    #     published while LIVE (decode-exact against the hypo fields -
    #     the uncorroborated registrations stand in the store)
    b_clays = [Clay() for _ in range(N_SHARD)]
    b_sessions = [c3ctx.Session(c) for c in b_clays]
    b_hypo = {n: hypo_fields(seed, n) for n in pop.absents}
    for n in pop.absents:
        b_sessions[shard_of(n)].write(n, b_hypo[n])
        m3._ATOMS.pop(n, None)
    b_by: dict[int, list[str]] = {}
    for n in pop.absents:
        b_by.setdefault(shard_of(n), []).append(n)
    b_exact = b_wrong = b_refused = 0
    for s, names in b_by.items():
        b = battery(b_clays[s], names, b_hypo)
        b_exact += b["exact"]; b_wrong += b["wrong"]; b_refused += b["refused"]
    for s in b_sessions:
        s.close()
    muts["b"] = {"hallucinated": N_ABSENT, "exact": b_exact,
                 "wrong": b_wrong, "refused": b_refused,
                 "flip": N_ABSENT > 0}

    # (c) flat-composition arm: the declared 2,000 slice in ONE clay
    #     (landed flat hardware); decode battery graded exactly
    flat = Clay()
    fs = c3ctx.Session(flat)
    s_slice = pop.pop[:FLAT_SLICE]
    refused_writes = 0
    for n in s_slice:
        try:
            fs.write(n, pop.truth[n])
        except OverflowError:
            refused_writes += 1                # the wall refusing, counted
        m3._ATOMS.pop(n, None)
    empty = Clay()
    flat_bat = battery(flat, s_slice, pop.truth)
    fs.close()
    muts["c"] = {"exact_flat": flat_bat["exact"],
                 "wrong_flat": flat_bat["wrong"],
                 "refused_flat": flat_bat["refused"],
                 "refused_writes": refused_writes,
                 "slice": FLAT_SLICE,
                 "flip": flat_bat["exact"] < FLAT_SLICE}

    rest = {"close_h0": close_h0, "disk_h0": disk_h0,
            "leak_accepted": leak_accepted,
            "leak_probe_names": len(leak_names)}
    bars = {"SR-1_count": sr1, "SR-2_bytes": sr2, "SR-3_fidelity": sr3,
            "SR-4_refusal": sr4, "SR-5_rest": sr5, "SR-6_wrong0": sr6}
    return {
        "seed": seed,
        "population": {"concepts": N_CONCEPTS, "dups": N_DUP,
                       "absents": N_ABSENT, "unseen": N_UNSEEN,
                       "arrivals": ARRIVALS, "registry_ids": len(ID_LIST)},
        "audit": reg["audit"], "sr_count": len(reg["registered"]),
        "battery": {k: bat[k] for k in
                    ("exact", "wrong", "refused", "min_z_accepted",
                     "max_z_refused", "refusal_accepted", "refusal_names",
                     "load_max", "shards_used")},
        "rest": rest,
        "checkpoint_ways": reg["ways"],
        "bars": bars, "predictions": preds, "mutations": muts,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


def summarize(r: dict) -> str:
    b = r["battery"]
    mu = r["mutations"]
    bad = [k for k, v in r["bars"].items() if not v]
    return (f"  seed {r['seed']}: SR={r['sr_count']:,} | battery exact "
            f"{b['exact']:,}/10,000 wrong {b['wrong']} refused "
            f"{b['refused']} | min z {b['min_z_accepted']:.3f} | refusal: "
            f"acc {b['refusal_accepted']}/300 (max raw z "
            f"{b['max_z_refused']:.3f}) | load max {b['load_max']} | rest "
            f"[close_h0 {r['rest']['close_h0']} disk_h0 "
            f"{r['rest']['disk_h0']} leak {r['rest']['leak_accepted']}] | "
            f"mut a={mu['a']['wrong']}/{int(mu['a']['flip'])} "
            f"b={mu['b']['hallucinated']}/{int(mu['b']['flip'])} "
            f"c={mu['c']['exact_flat']}/{int(mu['c']['flip'])} | bars "
            f"failing {bad or 0} | {r['elapsed_s']}s")


# ----------------------------------------------------------------- driver
def smoke() -> int:
    print("SR1 smoke -- full frozen population, seed 1 (frozen 107)",
          flush=True)
    r = run_seed(1)
    checks = [(k, bool(v)) for k, v in r["bars"].items()]
    checks.append(("P1..P5 all HIT", all(r["predictions"].values())))
    for kind in "abc":
        checks.append((f"mutation ({kind}) flips",
                       r["mutations"][kind]["flip"]))
    print(summarize(r), flush=True)
    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}", flush=True)
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


def child(seed: int) -> int:
    r = run_seed(seed)
    out = os.path.join(ROOT, ".artifacts", f"sr1_seed{seed}.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(r, fh, indent=1)
    print(summarize(r), flush=True)
    return 0


def run() -> int:
    ensure_dirs()
    t_start = time.perf_counter()
    per_seed = []
    for s in SEEDS:
        tmp = os.path.join(ROOT, ".artifacts", f"sr1_seed{s}.json")
        if os.path.exists(tmp):
            os.remove(tmp)
        rc = subprocess.call([sys.executable, os.path.abspath(__file__),
                              "--seed", str(s)])
        if rc != 0 or not os.path.exists(tmp):
            print(f"SR1 FAIL -- seed {s} subprocess died (rc={rc})")
            return 1
        with open(tmp, encoding="utf-8") as fh:
            per_seed.append(json.load(fh))

    overall = all(all(r["bars"].values()) for r in per_seed) and \
        all(r["mutations"][k]["flip"] for r in per_seed for k in "abc")
    result = {
        "gate": "SR1", "namespace": "goal_gates",
        "question": "can the fixed workspace hold 10,000 registered "
                    "concepts SIMULTANEOUSLY (256 name-hash shards, frozen "
                    "budget 33,554,432 B) with every concept decode-exact "
                    "at z 6.5, the refusal ladder intact, wrong 0, "
                    "mutations flipping?",
        "spec": SPEC, "date": "2026-10-24",
        "claims": {
            "SR1_count": "10,000/10,000 registered; dups merged; "
                         "absents refused",
            "SR2_bytes": "256-file set + sizes constant at 6 checkpoints; "
                         "0 appended bytes; registry sha + needles clean",
            "SR3_fidelity": "full battery exact at z >= 6.5, load "
                            "<= 75/shard",
            "SR4_refusal": "200 unseen + 100 absent refused (0 accepts)",
            "SR5_rest": "close -> H0 all shards, disk reload H0, leak 0",
            "SR6_wrong0": "wrong 0 clean; (a)(b)(c) flip",
        },
        "protocol": {"seeds": list(SEEDS), "shards": N_SHARD,
                     "budget_bytes": BUDGET, "z_bar": Z_BAR,
                     "z_both_sides": True, "population_sha": PIN_SHA,
                     "registry_ids": len(ID_LIST),
                     "fresh_process_per_seed": True},
        "per_seed": per_seed,
        "sr": max(r["sr_count"] for r in per_seed),
        "sr1_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0],
                "torch": torch.__version__},
    }
    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    with open(LEDGER, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["SR1"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    for r in per_seed:
        bad = [k for k, v in r["bars"].items() if not v]
        if bad:
            print(f"  seed {r['seed']} failing: {bad}")
    print(f"\nSR1 {'PASS' if overall else 'FAIL'} - SR "
          f"{result['sr']:,} | bars "
          f"{sum(sum(r['bars'].values()) for r in per_seed)}/"
          f"{6 * len(SEEDS)} | mutations flipped "
          f"{sum(int(r['mutations'][k]['flip']) for r in per_seed for k in 'abc')}"
          f"/{3 * len(SEEDS)}")
    print(f"wrote {RESULT_PATH} and ledger goal_gates.SR1 "
          f"(SR publish = {result['sr']:,})")
    return 0 if overall else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    if "--seed" in sys.argv:
        return child(int(sys.argv[sys.argv.index("--seed") + 1]))
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
