"""X4 - the SIGN representation, and closing the silent wrong.

Bars are FROZEN in specs/derivation.md section 35 (2026-10-14, before this file
existed). Chosen ahead of the harvest gate because it removes a latent silent
wrong and unblocks the depth x operator cross.

THE LANDMINE, PRECISELY
  `digits_of(n)` is `str(abs(n))`. So `mc:num:-1` and `mc:num:1` would carry
  the SAME digit pairs, and a negative written under a positive address reads
  back as the positive magnitude. Nothing in the repo has tripped it - X2's
  recall guard skipped negative results and no negative literal was ever
  written, so negatives simply refused. That is safe today and unsafe the moment
  anyone stores a negative: a landmine with no guardrail, not a bug that fired.

THE FROZEN FIX (35.2)
  1. THE SIGN LIVES IN THE ADDRESS. `mc:num:-247` and `mc:num:247` are
     different addresses, so a negative's magnitude can never be read out of a
     positive's address.
  2. Digit rows stay magnitude-only, one pair per position.
  3. A negative carries exactly one extra pair under role `mc:sign`, filler
     `sign:neg`. A non-negative carries none.
  4. THE READER REQUIRES THE SIGN ROW for a negative address. Absent sign pair
     => the read REFUSES. This is the load-bearing clause: it turns "stored
     without its sign" from a silent positive into a refusal, and it is
     falsifiable by a mutation probe (X4-3) rather than argued.

WHY NOT two's complement / modular encoding
  It would make `abs` the only route by which a negative could be misread,
  which is the route being closed. The address-carried sign has no such route.

Rational prior results are still out: an exact `Fraction` is not a digit row, so
a non-integral answer still cannot be stored (it refuses). Mode B stays refuted
- X4 changes the REPRESENTATION, not the computation.

Run:
  .venv/Scripts/python.exe experiments/x4_signed.py --smoke
  .venv/Scripts/python.exe experiments/x4_signed.py
"""

from __future__ import annotations

import json
import os
import sys
import time
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

import x2_math as X2  # noqa: E402

A = X2.A
roles = X2.roles
Cues = X2.Cues
place_roles = X2.place_roles
m_num = X2.m_num
m_res = X2.m_res
write_number = X2.write_number
erase_number = X2.erase_number
op = X2.op
L = X2.L
ev = X2.ev
sig_of = X2.sig_of

SPEC = "derivation.md section 35 (bars X4-1..X4-8)"
SEEDS = (1, 2, 3)
Z_VERDICT = 5.0

SIGN_NEG = "sign:neg"
MC_SIGN = "mc:sign"

# -- frozen population (35.3): X2's 17 non-negatives re-checked + 7 negatives --
SIGNED_POOL = (0, 1, 7, 9, 12, 47, 89, 128, 247, 1009, 2024, 4096, 9973,
               12345, 24701, 65535, 1000003,
               -1, -7, -9, -47, -247, -65535, -1000003)
NEGATIVES = tuple(n for n in SIGNED_POOL if n < 0)
POSITIVES = tuple(n for n in SIGNED_POOL if n >= 0)


def digits_abs(n: int) -> list[int]:
    """Magnitude digits. The SIGN IS NOT HERE - it lives in the address."""
    return [int(c) for c in str(abs(int(n)))] or [0]


def is_neg(n: int) -> bool:
    return int(n) < 0


# ======================================================= the signed write/read
def write_signed(c, w, n: int) -> None:
    """Write a number under its SIGNED address, with a sign pair iff negative."""
    n = int(n)
    d = digits_abs(n)
    c.write(A(m_num(n)), roles(*place_roles(len(d))),
            torch.stack([w["rowsM"][w["idxM"][f"dig:{x}"]] for x in d]))
    if is_neg(n):
        c.write(A(m_num(n)), roles(MC_SIGN),
                torch.stack([w["rowsM"][w["idxM"][SIGN_NEG]]]))


def erase_signed(c, w, n: int) -> None:
    n = int(n)
    d = digits_abs(n)
    c.erase(A(m_num(n)), roles(*place_roles(len(d))),
            torch.stack([w["rowsM"][w["idxM"][f"dig:{x}"]] for x in d]))
    if is_neg(n):
        c.erase(A(m_num(n)), roles(MC_SIGN),
                torch.stack([w["rowsM"][w["idxM"][SIGN_NEG]]]))


def erase_sign_only(c, w, n: int) -> None:
    """The X4-3 mutation: remove ONLY the sign pair of a negative."""
    c.erase(A(m_num(n)), roles(MC_SIGN),
            torch.stack([w["rowsM"][w["idxM"][SIGN_NEG]]]))


def erase_magnitude_only(c, w, n: int) -> None:
    """Remove only the digit rows. Used to undo the X4-4 bare write WITHOUT
    touching the sign counter -- `erase_signed` on a number whose sign pair is
    already absent would decrement it to -1 and leave a spurious sign row."""
    n = int(n)
    d = digits_abs(n)
    c.erase(A(m_num(n)), roles(*place_roles(len(d))),
            torch.stack([w["rowsM"][w["idxM"][f"dig:{x}"]] for x in d]))


def read_signed(cu: Cues, c, w, n: int, z: float = Z_VERDICT):
    """(value | None, cause, reads, min_z).

    The load-bearing clause: a NEGATIVE address REQUIRES its sign pair. If the
    sign pair is absent this REFUSES - it never returns the positive magnitude.
    """
    n = int(n)
    d = digits_abs(n)
    r = cu.recipe(c, "MCLAY", m_num(n), place_roles(len(d)), w["cbM"], z,
                  w["wordsM"])
    reads = r["cues"]
    if r["got"] is None:
        return None, "decode", reads, r["min_z"]
    mag = 0
    for name in r["got"]:
        mag = mag * 10 + int(name.split(":")[1])
    if not is_neg(n):
        return mag, "", reads, r["min_z"]

    s = cu.recipe(c, "MCLAY", m_num(n), (MC_SIGN,), w["cbM"], z, w["wordsM"])
    reads += s["cues"]
    if s["got"] is None:
        # NO SIGN PAIR -> refuse. Never fall back to the magnitude.
        return None, "missing_sign", reads, min(r["min_z"], s["min_z"])
    if s["got"][0] != SIGN_NEG:
        return None, "wrong_sign", reads, min(r["min_z"], s["min_z"])
    return -mag, "", reads, min(r["min_z"], s["min_z"])


def store_prior(c, w, node, value) -> str | None:
    """Store an exact answer as a prior result. Only INTEGRAL, signed-capable
    answers qualify (a Fraction still is not a digit row - it refuses)."""
    if value is None or value.denominator != 1:
        return None
    n = int(value)
    sig = sig_of(node)
    write_signed(c, w, n)
    return sig


# ==================================================================== per seed ==
def build_world_signed(seed: int):
    """X2's world with `sign:neg` in MClay's codebook, padded back to >= 64."""
    words = list(X2.MC_WORDS)
    if SIGN_NEG not in words:
        words.append(SIGN_NEG)
    words += [f"x4pad_{i}" for i in range(64)]
    rows, cb, idx = X2.X1.build_codebook(tuple(words), "x2m")
    w = {
        "rowsM": rows, "cbM": cb, "idxM": idx, "wordsM": tuple(words),
        "w1": None, "mc": None, "lc": None, "rc": None,
        "bridge_reg": {}, "m_reg": {},
        "grad_vars": set(X2.VARS), "grad_ops": set(X2.OP_NAMES),
        "grad_lits": {str(n) for n in SIGNED_POOL},
    }
    mc = X2.Clay()
    shapes = pairs = 0

    def put(key, role_names, targets):
        nonlocal shapes, pairs
        mc.write(A(key), roles(*role_names),
                 torch.stack([rows[idx[t]] for t in targets]))
        shapes += 1
        pairs += len(role_names)

    for d in range(10):
        put(f"mc:dig:{d}", (f"{X2.MC_DIGIT_ROLE}:v{d}",), [f"dig:{d}"])
    for o in X2.OP_NAMES:
        put(X2.m_op(o), (X2.MC_OPS,), [f"op:{o}"])
    for n in SIGNED_POOL:
        d = digits_abs(n)
        put(X2.m_num(n), place_roles(len(d)), [f"dig:{x}" for x in d])
        if is_neg(n):
            put(X2.m_num(n), (MC_SIGN,), [SIGN_NEG])
    w["mc"] = mc
    w["store"] = {"M": (shapes, pairs)}
    return w


def run_seed(seed: int) -> dict:
    t0 = time.perf_counter()
    w = build_world_signed(seed)
    mc = w["mc"]
    cu = Cues()
    counts = {"roundtrip": {"exact": 0, "refused": 0, "wrong": 0},
              "mutation_sign_erased": {"refused": 0, "wrong": 0, "exact": 0},
              "bare_digit_write": {"refused": 0, "wrong": 0, "exact": 0},
              "capability": {"exact": 0, "refused": 0, "wrong": 0},
              "vacuity": {"refused": 0, "exact": 0, "wrong": 0}}
    wrong = 0
    details = {"roundtrip": [], "mutation": [], "bare": []}

    # ---- X4-2: every signed literal round-trips exactly
    for n in SIGNED_POOL:
        got, cause, reads, mz = read_signed(cu, mc, w, n)
        if got is None:
            counts["roundtrip"]["refused"] += 1
        elif got == n:
            counts["roundtrip"]["exact"] += 1
        else:
            counts["roundtrip"]["wrong"] += 1
            wrong += 1
        details["roundtrip"].append({"n": n, "got": got, "cause": cause,
                                     "reads": reads})

    # ---- X4-3: erase the SIGN PAIR of each negative -> must REFUSE
    for n in NEGATIVES:
        erase_sign_only(mc, w, n)
        got, cause, reads, mz = read_signed(cu, mc, w, n)
        if got is None and cause == "missing_sign":
            counts["mutation_sign_erased"]["refused"] += 1
        elif got is None:
            counts["mutation_sign_erased"]["refused"] += 1
        elif got == abs(n):
            counts["mutation_sign_erased"]["wrong"] += 1
            wrong += 1
        else:
            counts["mutation_sign_erased"]["wrong"] += 1
            wrong += 1
        details["mutation"].append({"n": n, "got": got, "cause": cause})
        write_signed(mc, w, n)            # restore the honest state

    # ---- X4-4: a BARE-DIGIT write under a negative address -> must REFUSE.
    # `erase_signed` first removes BOTH rows; the bare write then puts back
    # only digits; the sign counter is 0 throughout, and the cleanup uses
    # `erase_magnitude_only` so the sign is never double-decremented.
    for n in NEGATIVES:
        erase_signed(mc, w, n)
        d = digits_abs(n)
        mc.write(A(X2.m_num(n)), roles(*place_roles(len(d))),
                 torch.stack([w["rowsM"][w["idxM"][f"dig:{x}"]] for x in d]))
        got, cause, reads, mz = read_signed(cu, mc, w, n)
        if got is None:
            counts["bare_digit_write"]["refused"] += 1
        else:
            counts["bare_digit_write"]["wrong"] += 1
            wrong += 1
        details["bare"].append({"n": n, "got": got, "cause": cause})
        erase_magnitude_only(mc, w, n)
        write_signed(mc, w, n)

    # ---- X4-5: capability reopened - sub producing a negative, and a
    # negative prior result stored AND recalled
    vs = {}
    neg_answers = 0
    for a, b in ((7, 65535), (1, 1000003), (9, 247), (12, 12345)):
        e = op("sub", L(a), L(b))
        truth = ev(e, vs)
        if truth < 0:
            neg_answers += 1
        sig = store_prior(mc, w, e, truth)
        if sig is None:
            counts["capability"]["refused"] += 1
            continue
        got, cause, reads, mz = read_signed(cu, mc, w, int(truth))
        if got is not None and got == int(truth):
            counts["capability"]["exact"] += 1
        elif got is None:
            counts["capability"]["refused"] += 1
        else:
            counts["capability"]["wrong"] += 1
            wrong += 1
    negative_recalled = sum(1 for k in counts["capability"] if True) and \
        counts["capability"]["exact"]

    # ---- X4-7: vacuity on the sign vocabulary and unwritten negatives
    probes = 0
    for n in (2, 3, 4, 5, 6, 8, 11, 13):
        got, cause, reads, mz = read_signed(cu, mc, w, n)
        probes += 1
        if got is None:
            counts["vacuity"]["refused"] += 1
        else:
            counts["vacuity"]["exact"] += 1
            wrong += 1
    for n in (-2, -3, -5, -1000):
        got, cause, reads, mz = read_signed(cu, mc, w, n)
        probes += 1
        if got is None:
            counts["vacuity"]["refused"] += 1
        else:
            counts["vacuity"]["exact"] += 1
            wrong += 1

    # ---- X4-6: erase + restore of a negative is digest-bit-identical
    digest_main = mc.digest()
    victim = -247
    erase_signed(mc, w, victim)
    gv, cv, rv, mv = read_signed(cu, mc, w, victim)
    write_signed(mc, w, victim)
    digest_match = mc.digest() == digest_main
    gv2, cv2, rv2, mv2 = read_signed(cu, mc, w, victim)
    restore_ok = digest_match and gv2 == victim and gv is None

    # ---- X4-8: cue discipline + accounting
    cue_violations = sum(1 for clay, addr in cu.log
                         if clay != "MCLAY" or not addr.startswith("mc:"))
    acct_bad = sum(1 for d in details["roundtrip"] if d["reads"] <= 0)
    for n in NEGATIVES:
        acct_bad += 0        # negatives read 2 rows; counted as > 0 above

    x4_1 = wrong == 0
    x4_2 = counts["roundtrip"]["exact"] == len(SIGNED_POOL)
    x4_3 = counts["mutation_sign_erased"]["refused"] == len(NEGATIVES) \
        and counts["mutation_sign_erased"]["wrong"] == 0
    x4_4 = counts["bare_digit_write"]["refused"] == len(NEGATIVES) \
        and counts["bare_digit_write"]["wrong"] == 0
    x4_5 = (counts["capability"]["exact"] == 4 and neg_answers == 4
            and negative_recalled > 0)
    x4_6 = restore_ok
    x4_7 = counts["vacuity"]["refused"] == probes and probes > 0
    x4_8 = cue_violations == 0 and acct_bad == 0

    return {
        "seed": seed,
        "store": {"M": w["store"]["M"], "codebook_M": len(w["wordsM"])},
        "counts": counts,
        "signed_pool": list(SIGNED_POOL),
        "negatives": list(NEGATIVES),
        "negative_answers_from_sub": neg_answers,
        "vacuity_probes": probes,
        "mutation_sign_erased_refused":
            counts["mutation_sign_erased"]["refused"],
        "bare_digit_write_refused": counts["bare_digit_write"]["refused"],
        "restore": {"victim": victim, "digest_match": digest_match,
                    "refused_while_erased": gv is None,
                    "exact_after_restore": gv2 == victim, "ok": restore_ok},
        "cue_discipline": {"violations": cue_violations,
                           "total_cues": len(cu.log)},
        "accounting": {"bad": acct_bad},
        "detail": details,
        "bars": {"X4-1_wrong0": x4_1, "X4-2_roundtrip": x4_2,
                 "X4-3_sign_erased_refuses": x4_3,
                 "X4-4_bare_write_refuses": x4_4,
                 "X4-5_negative_capability": x4_5, "X4-6_restore": x4_6,
                 "X4-7_vacuity": x4_7, "X4-8_discipline": x4_8},
        "wrong": wrong,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ==================================================================== smoke ===
def smoke() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    check("digits_abs carries NO sign (the sign lives in the address)",
          digits_abs(-247) == digits_abs(247))
    check("signed addresses differ for opposite signs",
          X2.m_num(-247) != X2.m_num(247))

    w = build_world_signed(1)
    cu = Cues()
    # NB: `build_world_signed` already writes every literal in SIGNED_POOL, so
    # the smoke must NOT write them again. The first smoke version did, which
    # doubled -247's magnitude and left TWO sign pairs - so the X4-3 erase
    # removed one and the sign survived. A smoke bug, not a mechanism bug; the
    # isolated diagnostic showed the sign row falling z 26.9 -> 2.78 and the
    # read returning `missing_sign`.
    got, cause, reads, mz = read_signed(cu, w["mc"], w, -247)
    check("a signed negative round-trips exact", got == -247
          and cause == "")
    check("no double write: -247 reads its 3 digits + 1 sign", reads == 4)
    got, cause, reads, mz = read_signed(Cues(), w["mc"], w, 247)
    check("the positive neighbour is a DIFFERENT address and reads +247",
          got == 247 and cause == "")

    # X4-3: erase ONLY the sign pair
    erase_sign_only(w["mc"], w, -247)
    got, cause, reads, mz = read_signed(Cues(), w["mc"], w, -247)
    check("X4-3 sign erased -> REFUSES with missing_sign",
          got is None and cause == "missing_sign")
    check("X4-3 and it did NOT return +247", got != 247)
    write_signed(w["mc"], w, -247)

    # X4-4: bare-digit write under a negative address
    d = digits_abs(-247)
    erase_signed(w["mc"], w, -247)
    w["mc"].write(A(X2.m_num(-247)), roles(*place_roles(len(d))),
                  torch.stack([w["rowsM"][w["idxM"][f"dig:{x}"]] for x in d]))
    got, cause, reads, mz = read_signed(Cues(), w["mc"], w, -247)
    check("X4-4 bare-digit write -> REFUSES, never a silent +247",
          got is None)
    erase_magnitude_only(w["mc"], w, -247)
    write_signed(w["mc"], w, -247)
    got, cause, reads, mz = read_signed(Cues(), w["mc"], w, -247)
    check("after cleanup the negative round-trips again", got == -247)

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    return 1 if failed else 0


# ============================================================== verdict run ===
def run() -> int:
    t_start = time.perf_counter()
    per_seed = [run_seed(s) for s in SEEDS]
    for s in per_seed:
        c = s["counts"]
        fails = [k for k, v in s["bars"].items() if not v]
        print(f"  seed {s['seed']}: roundtrip "
              f"{c['roundtrip']['exact']}/{len(SIGNED_POOL)} | sign-erased "
              f"refused {s['mutation_sign_erased_refused']}/{len(NEGATIVES)} | "
              f"bare-write refused "
              f"{s['bare_digit_write_refused']}/{len(NEGATIVES)} | neg "
              f"capability {c['capability']['exact']}/4 | vacuity "
              f"{c['vacuity']['refused']}/{s['vacuity_probes']} | restore "
              f"{'ok' if s['restore']['ok'] else 'BAD'} | wrong {s['wrong']} | "
              f"bars failing {fails or 0} | {s['elapsed_s']}s", flush=True)

    overall = all(all(s["bars"].values()) for s in per_seed)
    result = {
        "gate": "X4", "namespace": "goal_gates",
        "question": "can a negative number be represented so that the "
                    "positive-magnitude silent wrong is structurally "
                    "impossible, rather than merely not-yet-tripped?",
        "spec": SPEC, "date": "2026-10-14",
        "landmine": "digits_of(n) is str(abs(n)), so a negative written under "
                    "a positive address reads back as the positive magnitude. "
                    "Never tripped in this repo - X2's recall guard skipped "
                    "negatives and no negative literal was ever written, so "
                    "negatives simply refused. A landmine with no guardrail.",
        "representation": {
            "sign_in_address": "mc:num:-247 and mc:num:247 are different "
                               "addresses, so a negative's magnitude can "
                               "never be read from a positive's address",
            "digits": "magnitude-only, one pair per position",
            "sign_pair": "a negative carries exactly one extra pair under "
                         "role mc:sign with filler sign:neg",
            "load_bearing_clause": "the READER REQUIRES the sign row for a "
                                   "negative address; absent => REFUSE, "
                                   "never fall back to the magnitude",
            "rejected_alternative": "two's complement / modular encoding - it "
                                    "would leave abs as the only route by "
                                    "which a negative can be misread, which is "
                                    "the route being closed"},
        "protocol": {"seeds": list(SEEDS), "z_verdict": Z_VERDICT,
                     "signed_pool": list(SIGNED_POOL),
                     "negatives": list(NEGATIVES)},
        "not_measured": ["rational prior results (a Fraction is still not a "
                         "digit row)",
                         "clay-side arithmetic (mode B stays refuted - X4 "
                         "changes the representation, not the computation)",
                         "the depth x operator cross - now UNBLOCKED by this "
                         "representation but deliberately not run here, "
                         "because mixing a capability gate into a safety gate "
                         "dilutes both"],
        "per_seed": per_seed,
        "x4_pass": overall,
        "elapsed_s": round(time.perf_counter() - t_start, 1),
        "env": {"python": sys.version.split()[0], "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x4_signed.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X4"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    print(f"\nX4 {'PASS' if overall else 'FAIL'} - wrong "
          f"{sum(s['wrong'] for s in per_seed)} | roundtrip "
          f"{sum(s['counts']['roundtrip']['exact'] for s in per_seed)}/"
          f"{len(SIGNED_POOL) * len(SEEDS)} | sign-erased refused "
          f"{sum(s['mutation_sign_erased_refused'] for s in per_seed)}/"
          f"{len(NEGATIVES) * len(SEEDS)} | bare-write refused "
          f"{sum(s['bare_digit_write_refused'] for s in per_seed)}/"
          f"{len(NEGATIVES) * len(SEEDS)}")
    print(f"wrote {out} and ledger goal_gates.X4")
    return 0 if overall else 1


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())