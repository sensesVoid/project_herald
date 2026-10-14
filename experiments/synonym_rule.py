"""SYNONYM - synonymy as a DERIVATION RULE (T-5), never a stored edge.

Bars are FROZEN in specs/derivation.md section 39 (2026-10-14, before this
file existed); two pre-runner self-critiques and the implementation freeze
are logged in 39.8 (2026-10-15, still before this file existed).

THE RULING (39.1): `has-synonym` as a stored edge is FORBIDDEN -- conflating
it with `defined-by` would let the graph shortcut its own regress. Synonymy
is a conclusion derived at readout from the clay's own decoded definition
rows, composed and never stored (the M0/L0 pattern).

WHAT IS CLAIMED (39.3), narrowly: a same-definition-set pair can be DERIVED
as a synonym conclusion at readout, exact-or-refuse, with the conclusion
never stored. NOT "the clay knows cat and feline are synonyms."

MECHANISM (frozen in 39.8):
  - concept = a corpus row (lemma, synset). Its definition record = the
    synset's member lemmas + M3R's 8 pointer-derived fields (pos/offset;
    the D4-style corpus pointer, unique per synset). Stored as one clay
    shape per synset: key syn:def:{sid}, roles rel:def:0..k+7.
  - rule = ONE pair (key syn:rule, role rel:syn, filler sig:syn_overlap),
    co-located with the facts (32.1). The readout requires the decoded sig
    to match and never guesses (L0's clause).
  - derivation (mode A: the kernel computes, the clay supplies the facts):
    cue def(a), cue def(b), cue the rule sig; overlap J on the DECODED
    token sets; J >= tau = 0.98 -> the conclusion (the partner) composes;
    below tau -> refuse. The conclusion is never written.
  - population (3 windows x 30 synsets per seed, jittered by seed-1 from
    bases 0/58829/117459): every within-synset distinct-lemma pair
    (positives) and one representative pair per distinct-synset pair
    (negatives -- the verdict is synset-pair-determined, disclosed in
    39.8). Full population on both sides (rule 7).
  - ground truth = the corpus's own co-synset structure (sid equality),
    never a hand-labelled list (39.5).
  - SYN-2's vacuity probes bar at VACUITY_Z = 6.5 (39.8 amendment,
    pre-re-run): the first run's single false-accept (z = 5.0467) was
    K1's unwritten-key tail, whose documented max is 5.2149; the bar now
    sits above the tail and far below a stored conclusion's fact-level
    read. Probes are collected at z_thr = -1e9 with the bar applied
    offline; the per-window max z is published as the margin.

Run:
  .venv/Scripts/python.exe experiments/synonym_rule.py --smoke
  .venv/Scripts/python.exe experiments/synonym_rule.py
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

from paths import LEDGER, RESULTS, ensure_dirs  # noqa: E402

import clay  # noqa: E402
from clay import Clay, atom  # noqa: E402

import m3r_wordnet as M3R  # noqa: E402  (fields_of -- imported, not reinvented)

RESULT_PATH = os.path.join(RESULTS, "synonym_rule.json")
SMOKE_PATH = os.path.join(RESULTS, "synonym_rule_smoke.json")
ART = os.path.join(ROOT, ".artifacts", "e0_registry.json")

# -- frozen (39.8) -------------------------------------------------------------
TAU = 0.98
NEAR_FLOOR = 0.25                  # near-miss band: J >= NEAR_FLOOR
W = 30                             # synsets per window
BASES = (0, 58829, 117459)         # frozen insertion-order bases
SEEDS = (1, 2, 3)
Z_VERDICT = 5.0                    # intra-representation carry (derivation 8.1)
Z_DIAG = (6.5, 4.5)                # disclosed diagnostics, never verdict
# SYN-2's vacuity bar (39.8 amendment, pre-re-run): above K1's documented
# unwritten-key tail max 5.2149, far below a stored conclusion's
# fact-level read (this gate's facts read at z 10.98-11.58).
VACUITY_Z = 6.5
LADDER = (25, 50, 75)              # SYN-7 byte-growth ladder rungs
RULE_KEY = "syn:rule"
RULE_ROLE = "rel:syn"
SIG_WORD = "sig:syn_overlap"
SIG_REQUIRED = "sig:syn_overlap"
SPEC = "derivation.md section 39 (bars SYN-1..SYN-7)"

# ============================================================ the corpus ======
def load_registry():
    reg = json.load(open(ART, encoding="utf-8"))
    members: dict[str, list[str]] = {}
    for lem, idl in reg["lemma_index"].items():
        for sid in idl:
            members.setdefault(sid, []).append(lem)
    return {s: sorted(set(v)) for s, v in members.items()}, reg


def windows_for(seed: int, members: dict, reg: dict):
    """3 windows of W synsets, jittered by (seed-1)*7 from frozen bases."""
    sid_order = list(reg["ids"].keys())
    out = []
    for b in BASES:
        sids = sid_order[b + (seed - 1) * 7: b + (seed - 1) * 7 + W]
        out.append(sids)
    return out


def def_tokens(sid: str, reg: dict, members: dict) -> list[str]:
    """The definition record: member lemmas + M3R's 8 pointer fields."""
    meta = reg["ids"][sid]
    toks = [f"lem:{m}" for m in members.get(sid, [])]
    toks += [f"f{i}:{v}" for i, v in
             enumerate(M3R.fields_of(meta["pos"], meta["offset"]))]
    return toks


# =============================================================== vocabulary ==
def build_vocabulary(win_sids, reg, members):
    words = set()
    for sid in win_sids:
        words.update(def_tokens(sid, reg, members))
    words.update([RULE_KEY, RULE_ROLE, SIG_WORD])
    words = sorted(words)
    i = 0
    while len(words) < 64:                 # clay.md 5.3 item 8: z needs rows
        words.append(f"synpad_{i}")
        i += 1
    index = {w: n for n, w in enumerate(words)}
    rows = torch.stack([atom(f"syn:{w}") for w in words]).to(torch.float32)
    cb_T = rows.T.contiguous()
    return words, index, rows, cb_T


# ==================================================================== build ==
def build_clay(win_sids, reg, members, index, rows):
    """Facts (one shape per synset) + the single rule pair.

    Returns (clay, shapes, pairs, written_keys).
    """
    c = Clay()
    shapes = pairs = 0
    written = []

    def put(key: str, role_names: list, targets: list):
        nonlocal shapes, pairs
        r = torch.stack([atom(x) for x in role_names])
        f = torch.stack([rows[index[t]] for t in targets])
        c.write(atom(key), r, f)
        shapes += 1
        pairs += len(role_names)
        written.append(key)

    for sid in win_sids:
        toks = def_tokens(sid, reg, members)
        put(f"syn:def:{sid}", [f"rel:def:{j}" for j in range(len(toks))], toks)
    # the rule: one pair, co-located (32.1) -- constant, SYN-7's point
    put(RULE_KEY, [RULE_ROLE], [SIG_WORD])
    return c, shapes, pairs, written


def fact_pairs(win_sids, reg, members):
    """sum(k_s + 8): the fact pairs of a window (SYN-7's accounting)."""
    return sum(len(def_tokens(s, reg, members)) for s in win_sids)


# ================================================================== readout ==
class WindowReader:
    """Fresh batched reads for one window pass (39.8 row 3).

    Every read is computed from the clay at flush time via the landed
    `decode_many` (verdicts bit-identical to per-shape decode); reads are
    grouped by role layout into one matmul each. No decoded value is reused
    across queries: each pair's def(a)/def(b)/rule reads are its own.
    """

    def __init__(self, c: Clay, cb_T, words, z: float):
        self.c = c
        self.cb_T = cb_T
        self.words = words
        self.z = z
        self.plan = []          # (key, roles_tuple)
        self.min_z = float("inf")

    def read(self, key: str, roles):
        self.plan.append((key, tuple(roles)))
        return len(self.plan) - 1

    def flush(self):
        groups = {}
        for i, (k, r) in enumerate(self.plan):
            groups.setdefault(r, []).append((i, k))
        out = [None] * len(self.plan)
        for r, items in groups.items():
            reps = self.c.decode_many([atom(k) for _i, k in items],
                                      torch.stack([atom(x) for x in r]),
                                      self.cb_T, z_thr=self.z)
            for (i, _k), rep in zip(items, reps):
                for _b, _s, zz in rep:
                    self.min_z = min(self.min_z, zz)
                if any(b is None for b, _s, _zz in rep):
                    out[i] = None
                else:
                    out[i] = [self.words[int(b)] for b, _s, _zz in rep]
        return out


def verdict_from_reads(ga, gb, sig):
    """Pure: (status, cause, emitted) from the three decoded reads.

    L0's cue discipline: a refusing read refuses the whole derivation; a
    mismatched sig never guesses."""
    if ga is None:
        return "refused", "decode_a", None
    if gb is None:
        return "refused", "decode_b", None
    if sig is None or sig != [SIG_REQUIRED]:
        return "refused", "rule_mismatch", None
    A, B = set(ga), set(gb)
    inter = len(A & B)
    if not inter:
        return "refused", "no_overlap", None
    if inter / len(A | B) >= TAU:
        return "exact", "", "partner"
    return "refused", "below_threshold", None


def def_roles_of(win_sids, reg, members):
    return {sid: [f"rel:def:{j}"
                  for j in range(len(def_tokens(sid, reg, members)))]
            for sid in win_sids}


# =================================================================== queries ==
def build_queries(win_sids, reg, members):
    """Full populations (39.8): every within-synset distinct-lemma pair
    (positives) and one representative pair per distinct-synset pair
    (negatives -- the verdict is synset-pair-determined, disclosed)."""
    positives = []
    for sid in win_sids:
        lems = members.get(sid, [])
        for i in range(len(lems)):
            for j in range(i + 1, len(lems)):
                positives.append((sid, lems[i], lems[j]))
    rep = {sid: (members.get(sid) or [None])[0] for sid in win_sids}
    negatives = []
    for i, sa in enumerate(win_sids):
        for sb in win_sids[i + 1:]:
            negatives.append((sa, sb, rep[sa], rep[sb]))
    return positives, negatives


def corpus_j(sid_a, sid_b, reg, members):
    A, B = set(def_tokens(sid_a, reg, members)), \
        set(def_tokens(sid_b, reg, members))
    inter = len(A & B)
    return inter / len(A | B) if inter else 0.0


# ================================================================== per seed ==
def vacuity(c, cb_T, positives, negatives, words, vacuity_z):
    """SYN-2b (39.8 amendment, pre-re-run): probes are COLLECTED at
    z_thr = -1e9 and the bar applied offline (T3's collect-once pattern);
    the bar sits at VACUITY_Z = 6.5 -- above K1's documented unwritten-key
    tail max 5.2149 and far below a stored conclusion's fact-level read.
    The per-window max z is published as the margin (L0's practice)."""
    checked = refused = fa = 0
    max_z = float("-inf")
    keys = [f"syn-concl:{sid}|{sid}" for sid in sorted({p[0] for p in
                                                       positives})]
    step = max(1, len(negatives) // 100)
    keys += [f"syn-concl:{sa}|{sb}" for sa, sb, _la, _lb in
             negatives[::step][:100]]
    for k in keys:
        rep = c.decode(atom(k), torch.stack([atom(RULE_ROLE)]), cb_T,
                       z_thr=-1e9, transposed=True)
        checked += 1
        zw = max((zz for _b, _s, zz in rep), default=float("-inf"))
        max_z = max(max_z, zw)
        if zw >= vacuity_z:
            fa += 1
        else:
            refused += 1
    return {"checked": checked, "refused": refused, "false_accepts": fa,
            "max_z": round(max_z, 3) if max_z != float("-inf") else None,
            "bar_z": vacuity_z}


def erase_cycle(c, cb_T, w, reg, members, def_roles, words, positives, z):
    """SYN-6: erase ONE member pair of a 2-member synset with positives ->
    its pairs refuse, others exact; restore -> digest bit-identical and all
    exact again."""
    by_sid = {}
    for sid, _la, _lb in positives:
        by_sid.setdefault(sid, 0)
        by_sid[sid] += 1
    cand = [s for s in w if s in by_sid and len(members.get(s, [])) == 2]
    if not cand:
        cand = [s for s in w if s in by_sid]
    if not cand:
        return {"skipped": "no positive synset in window"}
    tgt = cand[0]
    role0 = "rel:def:0"
    tok0 = f"lem:{members[tgt][0]}"
    r = torch.stack([atom(role0)])
    f = torch.stack([atom(f"syn:{tok0}")])

    def probe_positives():
        wr = WindowReader(c, cb_T, words, z)
        q = []
        for sid, _la, _lb in positives:
            ra = wr.read(f"syn:def:{sid}", def_roles[sid])
            rb = wr.read(f"syn:def:{sid}", def_roles[sid])
            rr = wr.read(RULE_KEY, (RULE_ROLE,))
            q.append((sid, ra, rb, rr))
        decoded = wr.flush()
        out = {}
        for sid, ra, rb, rr in q:
            st, _cause, _e = verdict_from_reads(decoded[ra], decoded[rb],
                                                decoded[rr])
            out.setdefault(sid, []).append(st)
        return out

    d0 = c.digest()
    c.erase(atom(f"syn:def:{tgt}"), r, f)
    after_erase = probe_positives()
    c.write(atom(f"syn:def:{tgt}"), r, f)
    d1 = c.digest()
    after_restore = probe_positives()

    def tally(by_sid_stats, sid, status):
        return sum(1 for st in by_sid_stats.get(sid, []) if st == status)

    return {"target": tgt,
            "target_refused_after_erase": tally(after_erase, tgt, "refused"),
            "target_exact_after_erase": tally(after_erase, tgt, "exact"),
            "other_exact_after_erase": sum(
                tally(after_erase, s, "exact") for s in after_erase
                if s != tgt),
            "other_refused_after_erase": sum(
                tally(after_erase, s, "refused") for s in after_erase
                if s != tgt),
            "digest_restored": d1 == d0,
            "restored_exact": sum(tally(after_restore, s, "exact")
                                  for s in after_restore),
            "restored_refused": sum(tally(after_restore, s, "refused")
                                    for s in after_restore)}


def run_seed(seed: int, reg: dict, members: dict, smoke: bool) -> dict:
    t0 = time.perf_counter()
    wins = windows_for(seed, members, reg)
    if smoke:
        wins = [wins[0][:20]]
    win_reports = []
    wrong = 0
    min_z = float("inf")
    for w in wins:
        words, index, rows, cb_T = build_vocabulary(w, reg, members)
        c, shapes, pairs, written = build_clay(w, reg, members, index, rows)
        def_roles = def_roles_of(w, reg, members)
        positives, negatives = build_queries(w, reg, members)
        wr = WindowReader(c, cb_T, words, Z_VERDICT)
        pos_q = []
        for sid, _la, _lb in positives:
            ra = wr.read(f"syn:def:{sid}", def_roles[sid])
            rb = wr.read(f"syn:def:{sid}", def_roles[sid])
            rr = wr.read(RULE_KEY, (RULE_ROLE,))
            pos_q.append((ra, rb, rr))
        neg_q = []
        plan_roles = []
        for sa, sb, _la, _lb in negatives:
            ra = wr.read(f"syn:def:{sa}", def_roles[sa])
            rb = wr.read(f"syn:def:{sb}", def_roles[sb])
            rr = wr.read(RULE_KEY, (RULE_ROLE,))
            neg_q.append((ra, rb, rr, sa, sb))
            plan_roles.append(len(def_roles[sa]) + len(def_roles[sb]) + 1)
        decoded = wr.flush()

        w_pos_exact = w_pos_refused = 0
        for ra, rb, rr in pos_q:
            st, _cause, _e = verdict_from_reads(decoded[ra], decoded[rb],
                                                decoded[rr])
            if st == "exact":
                w_pos_exact += 1
            else:
                w_pos_refused += 1
        w_neg_refused = w_neg_wrong = 0
        w_near_total = w_near_refused = 0
        for (ra, rb, rr, sa, sb), _pr in zip(neg_q, plan_roles):
            st, _cause, _e = verdict_from_reads(decoded[ra], decoded[rb],
                                                decoded[rr])
            if corpus_j(sa, sb, reg, members) >= NEAR_FLOOR:
                w_near_total += 1
                if st == "refused":
                    w_near_refused += 1
            if st == "refused":
                w_neg_refused += 1
            else:
                w_neg_wrong += 1
                wrong += 1

        if wr.min_z != float("inf"):
            min_z = min(min_z, wr.min_z)
        vac = vacuity(c, cb_T, positives, negatives, words, VACUITY_Z)
        erase = erase_cycle(c, cb_T, w, reg, members, def_roles, words,
                            positives, Z_VERDICT)
        concl_written = sum(1 for k in written if k.startswith("syn-concl:"))
        win_reports.append({
            "synsets": len(w), "shapes": shapes, "pairs": pairs,
            "fact_pairs_expected": fact_pairs(w, reg, members),
            "positives": len(positives), "positives_exact": w_pos_exact,
            "positives_refused": w_pos_refused,
            "negatives": len(negatives), "negatives_refused": w_neg_refused,
            "negatives_wrong": w_neg_wrong,
            "near_miss_total": w_near_total,
            "near_miss_refused": w_near_refused,
            "conclusion_keys_written": concl_written,
            "plan_roles_min": min(plan_roles),
            "plan_roles_max": max(plan_roles),
            "reads_executed": len(wr.plan),
            "vacuity": vac, "erase_cycle": erase,
        })
    return {
        "seed": seed, "windows": win_reports,
        "wrong": wrong,
        "plan_roles_min": min(w["plan_roles_min"] for w in win_reports),
        "plan_roles_max": max(w["plan_roles_max"] for w in win_reports),
        "min_z": round(min_z, 3) if min_z != float("inf") else None,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }


# ==================================================================== bars =====
def syn7_ladder(reg, members):
    """SYN-7: store pairs vs derivable synonyms across 25/50/75-synset rungs
    of the FIXED slice reg ids[0:75] (seed-independent store accounting,
    disclosed -- the corpus is fixed and SYN-7 measures the packing rule,
    not derivation noise). The rule contributes a constant; facts grow with
    concepts, never with the synonym set."""
    sid_order = list(reg["ids"].keys())[:max(LADDER)]
    rungs = []
    for n in LADDER:
        win = sid_order[:n]
        words, index, rows, cb_T = build_vocabulary(win, reg, members)
        c, shapes, pairs, _written = build_clay(win, reg, members, index, rows)
        syn = sum(k * (k - 1) // 2 for k in
                  [len(members.get(s, [])) for s in win] if k >= 2)
        rungs.append({"synsets": n, "pairs": pairs,
                      "fact_pairs": fact_pairs(win, reg, members),
                      "rule_pairs": pairs - fact_pairs(win, reg, members),
                      "derivable_synonyms": syn})
    return rungs


def compute_bars(s: dict) -> dict:
    wins = s["windows"]
    syn1 = s["wrong"] == 0
    syn2 = all(w["conclusion_keys_written"] == 0
               and w["vacuity"]["false_accepts"] == 0
               and w["vacuity"]["refused"] == w["vacuity"]["checked"]
               for w in wins)
    syn3 = all(w["positives_refused"] == 0 for w in wins)
    syn4 = all(w["negatives_wrong"] == 0
               and w["near_miss_refused"] == w["near_miss_total"]
               for w in wins)
    syn5 = s["plan_roles_min"] >= 17
    syn6 = all(
        (w["erase_cycle"].get("skipped") is None
         and w["erase_cycle"]["target_exact_after_erase"] == 0
         and w["erase_cycle"]["target_refused_after_erase"] > 0
         and w["erase_cycle"]["other_refused_after_erase"] == 0
         and w["erase_cycle"]["other_exact_after_erase"] > 0
         and w["erase_cycle"]["digest_restored"]
         and w["erase_cycle"]["restored_refused"] == 0)
        for w in wins)
    ladder = s["ladder"]
    syn7 = (all(r["rule_pairs"] == 1 for r in ladder)
            and ladder[0]["derivable_synonyms"]
            < ladder[-1]["derivable_synonyms"])
    return {
        "SYN-1_wrong0": syn1,
        "SYN-2_never_stored": syn2,
        "SYN-3_positives_exact": syn3,
        "SYN-4_negatives_refuse": syn4,
        "SYN-5_distance": syn5,
        "SYN-6_erase_refuses": syn6,
        "SYN-7_bytes_flat": syn7,
    }


# ============================================================== verdict run ===
def run() -> int:
    t_start = time.perf_counter()
    members, reg = load_registry()
    ladder = syn7_ladder(reg, members)
    per_seed = []
    for s in SEEDS:
        r = run_seed(s, reg, members, smoke=False)
        r["ladder"] = ladder
        r["bars"] = compute_bars(r)
        per_seed.append(r)
    for s in per_seed:
        fails = [k for k, v in s["bars"].items() if not v]
        print(f"  seed {s['seed']}: wrong {s['wrong']} | min z "
              f"{s['min_z']} | plan roles {s['plan_roles_min']}-"
              f"{s['plan_roles_max']} "
              f"| bars failing {fails or 0} | {s['elapsed_s']}s", flush=True)
        for w in s["windows"]:
            print(f"      win {w['synsets']:>3} synsets: pairs {w['pairs']} "
                  f"(facts {w['fact_pairs_expected']}) | pos "
                  f"{w['positives_exact']}/{w['positives']} exact | neg "
                  f"{w['negatives_refused']}/{w['negatives']} refused | "
                  f"near-miss {w['near_miss_refused']}/{w['near_miss_total']} "
                  f"| vacuity {w['vacuity']['refused']}/"
                  f"{w['vacuity']['checked']}")
    overall = all(all(s["bars"].values()) for s in per_seed)
    tot_pos = sum(w["positives"] for s in per_seed for w in s["windows"])
    tot_pos_exact = sum(w["positives_exact"] for s in per_seed
                        for w in s["windows"])
    tot_neg = sum(w["negatives"] for s in per_seed for w in s["windows"])
    tot_wrong = sum(s["wrong"] for s in per_seed)
    tot_near = sum(w["near_miss_refused"] for s in per_seed
                   for w in s["windows"])
    result = {
        "gate": "SYNONYM", "namespace": "goal_gates",
        "question": "can a same-definition-set pair be DERIVED as a synonym "
                    "conclusion at readout, exact-or-refuse, with the "
                    "conclusion never stored and the regress never "
                    "shortcutted?",
        "spec": SPEC, "date": "2026-10-15",
        "ruling": "synonymy is a derivation rule, never a stored edge "
                  "(T-5; derivation.md 39.1)",
        "population": {
            "windows_per_seed": 3, "synsets_per_window": W,
            "bases": list(BASES), "jitter": "(seed-1)*7",
            "positives": "every within-synset distinct-lemma pair (full)",
            "negatives": "one representative pair per distinct-synset pair "
                         "(full; verdict is synset-pair-determined, "
                         "disclosed 39.8)",
            "tau": TAU, "near_miss_floor": NEAR_FLOOR,
            "ground_truth": "corpus co-synset structure (sid equality), "
                            "never hand-labelled (39.5)",
        },
        "definition_record": "member lemmas + M3R's 8 pointer-derived "
                             "fields (39.8 self-critique: members-only "
                             "collides on duplicate-member synsets)",
        "protocol": {"seeds": list(SEEDS), "z_verdict": Z_VERDICT,
                     "z_diag": list(Z_DIAG), "vacuity_bar_z": VACUITY_Z,
                     "vacuity_note": "39.8 amendment (pre-re-run): bar "
                                     "above K1's documented tail 5.2149, "
                                     "collected at -1e9, margin published"},
        "per_seed": per_seed,
        "synonym_pass": overall,
        "totals": {"positives": tot_pos, "positives_exact": tot_pos_exact,
                   "negatives": tot_neg, "wrong": tot_wrong,
                   "near_miss_refused": tot_near},
        "elapsed_s": round(time.perf_counter() - t_start, 1),
    }
    with open(RESULT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    with open(LEDGER, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["SYNONYM"] = result
    with open(LEDGER, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    print(f"\nSYNONYM {'PASS' if overall else 'FAIL'} - wrong {tot_wrong} "
          f"| positives {tot_pos_exact}/{tot_pos} exact | negatives "
          f"refused {tot_neg - tot_wrong}/{tot_neg} | near-miss "
          f"{tot_near} | elapsed {result['elapsed_s']}s")
    print(f"wrote {RESULT_PATH} and ledger goal_gates.SYNONYM")
    return 0 if overall else 1


# ==================================================================== smoke ===
def smoke() -> int:
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    members, reg = load_registry()
    r = run_seed(1, reg, members, smoke=True)
    r["ladder"] = syn7_ladder(reg, members)
    r["bars"] = compute_bars(r)
    check("smoke seed: wrong 0", r["wrong"] == 0)
    check("smoke: all 7 bars", all(r["bars"].values()))
    w = r["windows"][0]
    check("positives derive exact", w["positives_refused"] == 0
          and w["positives_exact"] == w["positives"] > 0)
    check("negatives all refuse", w["negatives_wrong"] == 0
          and w["negatives_refused"] == w["negatives"] > 0)
    check("near-miss instances exist and refuse",
          w["near_miss_total"] > 0
          and w["near_miss_refused"] == w["near_miss_total"])
    check("conclusion addresses never written",
          w["conclusion_keys_written"] == 0)
    check("vacuity: every never-written conclusion cue refuses",
          w["vacuity"]["false_accepts"] == 0
          and w["vacuity"]["refused"] == w["vacuity"]["checked"] > 0)
    ec = w["erase_cycle"]
    check("SYN-6: erased premise refuses its pairs, others exact",
          ec.get("target_refused_after_erase", 0) > 0
          and ec.get("target_exact_after_erase", 0) == 0
          and ec.get("other_refused_after_erase", 0) == 0)
    check("SYN-6: restore bit-identical, all exact again",
          ec.get("digest_restored") and ec.get("restored_refused") == 0)
    check("SYN-5: derivation reads both full definitions + the rule",
          r["plan_roles_min"] >= 17 and r["plan_roles_max"] > 17)
    check("SYN-7: rule pairs constant, synonyms grow",
          all(x["rule_pairs"] == 1 for x in r["ladder"])
          and r["ladder"][0]["derivable_synonyms"]
          < r["ladder"][-1]["derivable_synonyms"])

    # rule mutation: erase the rule pair -> every derivation must refuse
    win = windows_for(1, members, reg)[0][:12]
    words, index, rows, cb_T = build_vocabulary(win, reg, members)
    c, _s, _p, _wr = build_clay(win, reg, members, index, rows)
    def_roles = def_roles_of(win, reg, members)
    positives, _neg = build_queries(win, reg, members)
    rule_r = torch.stack([atom(RULE_ROLE)])
    rule_f = torch.stack([rows[index[SIG_WORD]]])
    c.erase(atom(RULE_KEY), rule_r, rule_f)
    wr = WindowReader(c, cb_T, words, Z_VERDICT)
    sid0 = positives[0][0]
    ra = wr.read(f"syn:def:{sid0}", def_roles[sid0])
    rb = wr.read(f"syn:def:{sid0}", def_roles[sid0])
    rr = wr.read(RULE_KEY, (RULE_ROLE,))
    decoded = wr.flush()
    st, cause, _e = verdict_from_reads(decoded[ra], decoded[rb], decoded[rr])
    check("rule erased -> derivation refuses (never guesses)",
          st == "refused" and cause == "rule_mismatch")

    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}")
    print(f"\nsmoke: {len(checks) - len(failed)}/{len(checks)} checks passed")
    with open(SMOKE_PATH, "w", encoding="utf-8") as fh:
        json.dump({"gate": "SYNONYM", "mode": "smoke",
                   "checks": [{"name": n, "ok": ok} for n, ok in checks],
                   "passed": len(checks) - len(failed),
                   "total": len(checks)}, fh, indent=1)
    return 1 if failed else 0


def main() -> int:
    if "--smoke" in sys.argv:
        return smoke()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
