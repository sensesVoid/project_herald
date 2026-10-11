"""Diagnostic: are word_ids enough to cue the clay, or does a shape need its
own shape_id?

Asked by the user 2026-10-11: "we already have word_ids which give distinction
to each word, so I don't see any reason why we need the shape_ids -- can the
clay react on its own using query words?"

NOT A GATE: no pre-registered bar, no PASS/FAIL. clay.md section 10 lists
experiments/diag_*.py as the home for investigations whose answers may become
law; if one becomes law it lands in the specs BEFORE any gate uses it.

What the clay actually sees is atom(<address string>), and atom() is SHA-256
of that string -- so the STRING is arbitrary as far as the counters are
concerned. Decode quality therefore cannot depend on whether the address is
called SH-0A0B0C, W000123 or EN[W000123 W000456]. What the address string does
change is COLLISION STRUCTURE: how many distinct shapes one cue can name, and
whether a cue can be formed at all for a shape nobody wrote.

Arms -- identical payloads, identical load (50 shapes per clay), only the
address string differs:

  A  shape_id   key:SH-xxxxxx           allocated at harvest (encoding.md 11,
                                        clay.md D1)
  B  word_id    key:Wxxxxxx             one shape per headword
  C  frame      key:EN[Wxxxxxx ...]     the payload frame, BUILT FROM word_ids
                                        -- no separate id space at all
  D  shared     8 shapes under ONE word the many-shapes-per-word case a real
                                        sentence corpus has
  E  unwritten  cues for shapes nobody wrote -- exact-or-refuse must hold

Reported at z = 5.0 (layer-2 verdict bar), 6.5 (layer-1 headline) and 4.5
(G-R8 hop-z), every number read off ONE collection at z_thr = -1e9 (T3's
collect-once / evaluate-offline pattern). wrong = 0 is checked everywhere
(clay.md rule 2).

Run:  .venv/Scripts/python.exe experiments/diag_cue_address.py
"""

from __future__ import annotations

import hashlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from clay import (  # noqa: E402
    N_FILLERS,
    N_ROLES,
    Clay,
    atom,
    classify,
    codebook,
    content,
    fields_to_vectors,
    roles_vector,
)

B36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
N_SHAPES = 50
N_NEG = 20
N_COLLIDE = 8
SEEDS = (1, 2, 3)
ZS = (5.0, 6.5, 4.5)
TAG = "diag-cue"
ARMS = ("A", "B", "C")

roles = roles_vector("role:", N_ROLES)
cb = codebook("f:", N_FILLERS, transposed=True)


# --------------------------------------------------------------- address strings


def _h(s: str) -> int:
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], "little")


def _b36(n: int, width: int) -> str:
    out = ""
    for _ in range(width):
        out = B36[n % 36] + out
        n //= 36
    return out


def word_id(seed: int, i: int) -> str:
    return _b36(_h(f"diag-cue|wid|{seed}|{i}") % (36 ** 6), 6)


def shape_id(seed: int, i: int) -> str:
    return "SH-" + _b36(_h(f"diag-cue|sid|{seed}|{i}") % (36 ** 6), 6)


def frame_str(seed: int, i: int) -> str:
    """The payload frame: one word unique to this shape + one shared topic word.

    The topic word (index 50 + i//4) is shared by ~4 shapes, so frames collide
    on vocabulary while staying unique as addresses -- the case a sentence
    corpus actually presents.
    """
    return f"EN[{word_id(seed, i)} {word_id(seed, 50 + i // 4)}]"


def addr(arm: str, seed: int, i: int) -> str:
    if arm == "A":
        return "key:" + shape_id(seed, i)
    if arm == "B":
        return "key:" + word_id(seed, i)
    if arm == "C":
        return "key:" + frame_str(seed, i)
    raise ValueError(f"unknown arm {arm!r}")


# ------------------------------------------------------------------ build/score


def fields_of(i: int) -> list[int]:
    return content(i, N_ROLES, N_FILLERS, tag=TAG)


def build(arm: str, seed: int, n: int) -> tuple[Clay, list]:
    clay = Clay()
    keys = []
    for i in range(n):
        k = atom(addr(arm, seed, i))
        clay.write(k, roles, fields_to_vectors(cb, fields_of(i), n_entries=N_FILLERS))
        keys.append(k)
    return clay, keys


def score_pos(clay: Clay, keys, truths):
    """collect once, then exact/refused/wrong at each Z."""
    rep = clay.decode_many(keys, roles, cb, z_thr=-1e9)
    flat = [x for row in rep for x in row]
    stats = (
        sum(z for _, _, z in flat) / len(flat),
        sum(abs(s) for _, s, _ in flat) / len(flat),
    )
    out = {}
    for Z in ZS:
        e = r = w = 0
        for row, truth in zip(rep, truths):
            filt = [(i if zz >= Z else None, s, zz) for i, s, zz in row]
            v = classify(filt, truth)
            if v == "exact":
                e += 1
            elif v == "refused":
                r += 1
            else:
                w += 1
        out[Z] = (e, r, w)
    return out, stats


def score_neg(clay: Clay, keys) -> dict:
    """cues nobody wrote: count cues where EVERY field cleared Z (a false accept)."""
    rep = clay.decode_many(keys, roles, cb, z_thr=-1e9)
    return {Z: sum(1 for row in rep if all(zz >= Z for _, _, zz in row)) for Z in ZS}


def collision(seed: int):
    """N_COLLIDE shapes all written under ONE shared word_id, then cued by it."""
    clay = Clay()
    k = atom(f"key:{word_id(seed, 0)}")
    truths = []
    for i in range(N_COLLIDE):
        f = fields_of(i)
        clay.write(k, roles, fields_to_vectors(cb, f, n_entries=N_FILLERS))
        truths.append(f)
    rep = clay.decode(k, roles, cb, z_thr=-1e9, transposed=True)
    x = clay.activate(k)
    return truths, rep, float(x.abs().max()), float(clay.M.abs().max())


# ------------------------------------------------------------------------- main


def main() -> int:
    print("=" * 78)
    print("cue-address diagnostic  --  NOT A GATE, measurements only")
    print("=" * 78)
    print(f"load {N_SHAPES} shapes/clay, {N_ROLES} roles, {N_FILLERS} fillers, "
          f"seeds {list(SEEDS)}, z collected once at -1e9 then read at {list(ZS)}")
    print()
    print("arm  cue string")
    print("  A  key:SH-xxxxxx          allocated shape_id (encoding.md 11, D1)")
    print("  B  key:Wxxxxxx            the word_id itself, one shape per headword")
    print("  C  key:EN[Wxxxxxx ...]    payload frame built from word_ids")
    print()

    rows: dict = {}
    for seed in SEEDS:
        truths = [fields_of(i) for i in range(N_SHAPES)]
        for arm in ARMS:
            written = {addr(arm, seed, i) for i in range(N_SHAPES)}
            probes = {addr(arm, seed, 1000 + k) for k in range(N_NEG)}
            assert len(written) == N_SHAPES, f"{arm}/seed{seed}: address collision"
            assert not (written & probes), f"{arm}/seed{seed}: negative cue is written"

            t0 = time.perf_counter()
            clay, keys = build(arm, seed, N_SHAPES)
            out, (mean_z, mean_sc) = score_pos(clay, keys, truths)
            neg_keys = [atom(addr(arm, seed, 1000 + k)) for k in range(N_NEG)]
            neg = score_neg(clay, neg_keys)
            dt = time.perf_counter() - t0
            rows[(seed, arm)] = (out, mean_z, mean_sc, neg, dt)

            for Z in ZS:
                e, r, w = out[Z]
                print(f"{arm}    {seed}   z={Z:<4}  exact {e:>3}  refused {r:>3}  "
                      f"wrong {w:>3}   mean_z {mean_z:>7.3f}  mean|sc| {mean_sc:>6.4f}")
            print()

    print("-" * 78)
    print("E  unwritten cues (20 per arm per seed): cues where every field cleared z")
    print("-" * 78)
    for Z in ZS:
        for arm in ARMS:
            tot = sum(rows[(s, arm)][3][Z] for s in SEEDS)
            print(f"  z={Z:<4} arm {arm}: {tot:>2}/{N_NEG * len(SEEDS)} false accepts")
        print()

    print("-" * 78)
    print(f"D  {N_COLLIDE} shapes under ONE shared word_id, cued by that word")
    print("-" * 78)
    d_any = True
    for seed in SEEDS:
        truths, rep, xmax, mmax = collision(seed)
        for Z in ZS:
            acc = [i if zz >= Z else None for i, _, zz in rep]
            if any(a is None for a in acc):
                label = "refused"
            elif any(list(acc) == t for t in truths):
                label = "matches one of the 8"
            else:
                label = "WRONG (no written shape matches)"
                d_any = False
            print(f"  seed {seed} z={Z:<4} {label}")
        print(f"  seed {seed} activation |max| = {xmax:.1f} "
              f"(single-shape write would be {N_ROLES}), clay |M|max = {mmax:.1f}")
    print()

    # ------------------------------------------------------------------ verdict
    same = all(
        rows[(s, "A")][0][Z] == rows[(s, "B")][0][Z] == rows[(s, "C")][0][Z]
        for s in SEEDS for Z in ZS
    )
    wrongs = sum(rows[(s, a)][0][Z][2] for s in SEEDS for a in ARMS for Z in ZS)
    fp = sum(rows[(s, a)][3][Z] for s in SEEDS for a in ARMS for Z in ZS)

    print("=" * 78)
    print("what this says")
    print("=" * 78)
    print(f"  1. A vs B vs C identical counts at every (seed, z)?  {same}")
    print("     -> the key atom is SHA-256 of its string, so the counters cannot")
    print("        tell an allocated shape_id from a word_id from a frame built")
    print("        out of word_ids. Decode quality needs no shape_id.")
    print(f"  2. wrong over all positive arms x seeds x z:  {wrongs}")
    print(f"  3. false accepts over all unwritten cues:    {fp}")
    print(f"  4. D (one word, {N_COLLIDE} shapes) ends wrong-free?  {d_any}")
    print("     -> a single word is a many-to-one address; a frame built from")
    print("        word_ids is a one-to-one address that needs no id space.")
    print()
    print("  NOTE not measured here: encoding.md 11.1 invertibility (erase needs")
    print("  id -> fields). A frame key makes that the identity when the payload")
    print("  IS the frame; a seed-derived payload still needs its seed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
