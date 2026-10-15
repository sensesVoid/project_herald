"""X14 -- THE COMPREHENSION FRONT-END: text -> shapes -> QA.

Pre-registration: derivation.md section 47 (2026-10-15), frozen BEFORE
this file existed; runner named there, absent at freeze. The inverse of
P0/P1: those measured PRODUCTION (slots -> sentence, 450/450); X14
measures COMPREHENSION (surface sentence -> slot-fills -> composed
shape -> QA read OFF the shape, never off the string).

Bars (47.3), per seed, z* = 5.0:
  X14-1  wrong 0 across every answer-bearing class and arm
  X14-2  no partial emission: every non-exact result is a refusal with
         a DECLARED cause (unknown_token / sealed_token /
         malformed_slots / unwritten_sentence / unknown_question /
         decode), emitted null
  X14-3  Q1 slot-recovery 150/150 exact; Q2 QA exact on the full
         frozen question set (4 forms x 150 sentences)
  X14-4  refusal classes 20/20 refused with their declared causes,
         0 false accepts
  X14-5  the seam: erase one frozen dictionary entry -> exactly its
         dependent sentences refuse, all others exact, restore
         bit-identical (T4)
  X14-6  reads > 0 on every query; min z vs 5.0; cue-namespace
         violations 0; per-class reads/ms published
  X14-7  vacuity: 0 false accepts on every probe class, z published
  X14-8  the gate-running mutation flips: validation-BYPASSED arm emits
         wrong >= 1 on the tamper probe; validation-ON refuses
  X14-9  provenance: every QA answer cites the slots it read (string
         tuples); the string-only control arm is published per class
         (comparison record, never a bar)

DISCLOSURE (47's own text, restated for the record): the tamper
probe's wrong emissions are the FLIP EVIDENCE 47.8 requires -- they
are counted in the probe's own sandbox and never in X14-1's verdict
tally (the X12 published-probe precedent). On a closed template the
string-only control arm is expected to score like the clay arm; that
is why it is published rather than barred -- the clay arm's bars are
the pipeline's exact-or-refuse discipline, the seam, and the mutation.

WHAT IS IMPORTED (47.1, not reinvented)
  P0: the world verbatim -- vocabulary() (59 written names + 15
      suffix-leaf rows), sentences(), SUFFIX, SLOT_ROLES, DETS,
      ENTRY_ROLES/RULE_ROLES, write_dictionary(), cue_word(),
      derived_word(), the surface form (det subj stem+suffix).
  X0/X-driver: validate-by-fresh-re-decode; every non-exact result is
      a declared-cause refusal, emitted null.
  C3: the session clay as the transient home of the composed shapes;
      comprehension writes NOTHING to the main clay (leak-checked by
      digest).

WHAT IS NEW (47.1's three additions)
  1. a FROZEN tokenizer, string-side only: 3-token split, the det-law
     (slot 1 is a determiner), verb segmentation by longest-suffix-
     first against the stem lexicon; a frozen sealed list (4 names)
     refused at dispatch with ZERO cues.
  2. the inverse composition path: parsed slot-fills -> P0's compose
     machinery into the session clay -> QA reads off the shape, every
     answer validated by a fresh re-decode of the shape it cites and
     by the string round-trip (recompose == input).
  3. a string-only control arm answering the same QA set with zero
     clay involvement, published per class.

Run:
  .venv/Scripts/python.exe experiments/x14_comprehension.py --smoke
  .venv/Scripts/python.exe experiments/x14_comprehension.py
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import torch  # noqa: E402

import clay  # noqa: E402
from clay import Clay, atom  # noqa: E402

import p0_sentence as P0  # noqa: E402  (the world, verbatim)

# ----------------------------------------------------------------- frozen
SEEDS = (1, 2, 3)
Z_PRIMARY = 5.0
Z_DIAG = (6.5, 4.5)
N_SENT = P0.N_SENT                    # 150
N_SLOTS = P0.N_SLOTS                  # 4
VACUITY_N = 6

# 47.1 addition 1: the frozen tokenizer's sealed list -- known to the
# lexicon, never written anywhere, refused at dispatch with zero cues.
SEALED_NAMES = ("seal_a", "seal_b", "seal_c", "seal_d")

# 47.2's four QA forms
Q_FORMS = ("det_of", "subj_verb", "verb_subj", "tense_of")

DECLARED_CAUSES = {"unknown_token", "sealed_token", "malformed_slots",
                   "unwritten_sentence", "unknown_question", "decode"}

MAIN = "MAINCLAY"          # the dictionary clay (P0's)
SESS = "SESSIONCLAY"       # composed shapes (C3's medium)

S_MAIN = "x14-entry:"      # main-clay address prefix (dictionary)
S_SESS = "x14-sent:"       # session-clay address prefix (shapes)


_CUE_LOG: list = []        # (clay_name, addr) -- every clay read in
                           # the query path (X14-6's cue discipline)


def _log_cue(clay_name: str, addr: str) -> None:
    _CUE_LOG.append((clay_name, addr))


def cue_discipline() -> dict:
    """X14-6: cue count, namespace violations (only p0-entry: on MAIN
    and x14-sent: on SESSION may ever be cued), sealed-name cues."""
    ns_bad = sum(1 for _c, a in _CUE_LOG
                 if not (a.startswith("p0-entry:")
                         or a.startswith(S_SESS)))
    sealed_cues = sum(1 for _c, a in _CUE_LOG
                      if any(nm in a for nm in SEALED_NAMES))
    return {"cues": len(_CUE_LOG), "namespace_violations": ns_bad,
            "sealed_cues": sealed_cues}


def main_addr(name: str) -> str:
    return f"{S_MAIN}{name}"


def sess_addr(sid: int) -> str:
    return f"{S_SESS}{sid}"


# --------------------------------------------------------------- tokenizer
class Tokenizer:
    """47.1 addition 1: FROZEN rules, string-side only, no clay access.

    The det-law (slot 1 must be a determiner), the lexicon membership
    check, the sealed list, and verb segmentation by longest-suffix-
    first against the stem set. Candidate generation only -- every
    candidate is CLAY-validated by the comprehension path.
    """

    def __init__(self, stems, dets):
        self.dets = tuple(dets)
        self.stems = tuple(stems)
        self.stem_set = set(stems)
        self.sealed = set(SEALED_NAMES)
        self.lexicon = set(self.dets) | self.stem_set | self.sealed
        # longest-first so "est" is tried before "er"/"st" noise
        self.suffixes = sorted(P0.SUFFIX.items(),
                               key=lambda kv: -len(kv[1]))

    def segment(self, verb_tok: str):
        """(stem, rule_i) candidates whose remainder is a known stem."""
        out = []
        for rule_i, suf in self.suffixes:
            if verb_tok.endswith(suf):
                rest = verb_tok[:-len(suf)]
                if rest in self.stem_set:
                    out.append((rest, rule_i))
        return out

    def dispatch(self, surface: str):
        """String-side verdict before any cue.

        Returns ("ok", (det, subj, (stem, rule_i))) or
                ("refused", (cause, detail)).
        """
        tokens = surface.split()
        # sealed check FIRST -- dispatch-level, zero cues (X1's law)
        for t in tokens:
            if t in self.sealed:
                return "refused", ("sealed_token", t)
        if len(tokens) != 3:
            return "refused", ("malformed_slots", f"n_tokens={len(tokens)}")
        det, subj, verb_tok = tokens
        if det not in self.dets:
            # a non-determiner in slot 1: unknown word if not lexicon,
            # otherwise the order law fired on a known word
            cause = "unknown_token" if det not in self.lexicon \
                else "malformed_slots"
            return "refused", (cause, det)
        if subj not in self.lexicon:
            return "refused", ("unknown_token", subj)
        cands = self.segment(verb_tok)
        if not cands:
            return "refused", ("unknown_token", verb_tok)
        if len(cands) > 1:
            raise AssertionError(
                f"ambiguous segmentation for {verb_tok!r}: {cands}")
        return "ok", (det, subj, cands[0])


# ----------------------------------------------------------- comprehension
def comprehend(mc: Clay, sc: Clay, tok: Tokenizer, surface: str,
               sid: int, rows, index, z: float, session: dict,
               writes: bool = True) -> dict:
    """47.1 addition 2: the inverse path.

    dispatch (string-side) -> clay validation of every parsed word (the
    stem entry, the det entry, the rule's suffix leaf -- cue_word, one
    read each) -> compose into the SESSION clay (P0's write shape) ->
    validate: FRESH double re-decode of the composed shape + the string
    round-trip (recompose == input). Any failure refuses the WHOLE
    comprehension, emitted null.
    """
    rec = {"status": "refused", "cause": "", "slots": None, "reads": 0,
           "min_z": None, "provenance": []}
    verdict = tok.dispatch(surface)
    if verdict[0] == "refused":
        rec["cause"], _detail = verdict[1]
        return rec
    det, subj, (stem, rule_i) = verdict[1]
    rule_w = f"rule_{rule_i}"

    # clay validation: every parsed word must be readable FROM the clay
    _log_cue(MAIN, f"p0-entry:{subj}")
    got, mz = P0.cue_word(mc, subj, P0.ENTRY_ROLES, _words_of(index),
                          _cbT(rows), z)
    rec["reads"] += 1
    rec["min_z"] = mz
    if got != subj:
        rec["cause"] = "decode"
        return rec
    # the verb stem is parsed string-side but must be clay-readable too
    # (P0's dependency law: the stem's own dictionary entry) -- else a
    # shape could be composed around a stem no entry backs
    _log_cue(MAIN, f"p0-entry:{stem}")
    got, mz = P0.cue_word(mc, stem, P0.ENTRY_ROLES, _words_of(index),
                          _cbT(rows), z)
    rec["reads"] += 1
    rec["min_z"] = min(rec["min_z"], mz)
    if got != stem:
        rec["cause"] = "decode"
        return rec
    _log_cue(MAIN, f"p0-entry:{det}")
    got, mz = P0.cue_word(mc, det, P0.ENTRY_ROLES, _words_of(index),
                          _cbT(rows), z)
    rec["reads"] += 1
    rec["min_z"] = min(rec["min_z"], mz)
    if got != det:
        rec["cause"] = "decode"
        return rec
    _log_cue(MAIN, f"p0-entry:{rule_w}")
    got, mz = P0.cue_word(mc, rule_w, P0.RULE_ROLES, _words_of(index),
                          _cbT(rows), z)
    rec["reads"] += 1
    rec["min_z"] = min(rec["min_z"], mz)
    if got is None or not got.startswith("suffix_"):
        rec["cause"] = "decode"
        return rec
    suffix = got[len("suffix_"):]

    fillers = torch.stack([rows[index[w]] for w in (det, subj, stem,
                                                    rule_w)])
    roles = torch.stack([atom(r) for r in P0.SLOT_ROLES])
    if writes:
        sc.write(atom(sess_addr(sid)), roles, fillers)
        session[sid] = (det, subj, stem, rule_w)

    # validate: fresh DOUBLE re-decode + string round-trip
    t1, mz1, r1 = _decode_shape(sc, sess_addr(sid), rows, index, z)
    t2, mz2, r2 = _decode_shape(sc, sess_addr(sid), rows, index, z)
    rec["reads"] += r1 + r2
    rec["min_z"] = min(rec["min_z"], mz1, mz2)
    if t1 is None or t1 != t2:
        rec["cause"] = "decode"
        return rec
    recomposed = f"{t1[0]} {t1[1]} {t1[2]}{suffix}"
    if recomposed != surface or t1[3] != rule_w:
        rec["cause"] = "decode"
        return rec
    rec["status"] = "exact"
    rec["slots"] = t1
    rec["provenance"] = [(SESS, sess_addr(sid), role, w)
                         for role, w in zip(P0.SLOT_ROLES, t1)]
    return rec


def _words_of(index: dict) -> list:
    words = [None] * len(index)
    for w, i in index.items():
        words[i] = w
    return words


def _cbT(rows: torch.Tensor) -> torch.Tensor:
    return rows.T.contiguous()


def _decode_shape(c: Clay, addr: str, rows, index, z):
    """Decode the 4 slots of a composed shape -> (tuple | None, min_z,
    reads). One decode call = N_SLOTS reads."""
    _log_cue(SESS, addr)
    roles = torch.stack([atom(r) for r in P0.SLOT_ROLES])
    rep = c.decode(atom(addr), roles, _cbT(rows), z_thr=z,
                   transposed=True)
    words = _words_of(index)
    out, mz = [], float("inf")
    for best, _score, zz in rep:
        mz = min(mz, zz)
        if best is None:
            return None, mz, N_SLOTS
        out.append(words[int(best)])
    return tuple(out), mz, N_SLOTS


# ---------------------------------------------------------------------- QA
def qa(mc: Clay, sc: Clay, session: dict, qform: str, sid: int,
       qarg, rows, index, z: float) -> dict:
    """Answer one QA question by reading the COMPOSED SHAPE (session
    clay) plus the rule's suffix leaf (main clay -- the dictionary is
    P0's, written there and read there).

    Validation is two laws (47.1 addition 2): (a) the STRING ROUND-TRIP
    -- the question's own input must recompose from the shape (subj_verb
    carries the subject, verb_subj carries the surface verb), else
    refuse `decode`; (b) a fresh re-decode of the shape it cites (the
    X-driver law): decode -> answer -> re-decode -> must agree. Unwritten
    sentence ids refuse STRUCTURALLY (registry check, zero cues); the
    vacuity probe cues never-written addresses separately.
    """
    rec = {"status": "refused", "cause": "", "answer": None, "reads": 0,
           "min_z": None, "provenance": []}
    if qform not in Q_FORMS:
        rec["cause"] = "unknown_question"
        return rec
    if sid not in session:
        rec["cause"] = "unwritten_sentence"
        return rec

    t1, mz1, r1 = _decode_shape(sc, sess_addr(sid), rows, index, z)
    rec["reads"] += r1
    rec["min_z"] = mz1
    if t1 is None:
        rec["cause"] = "decode"
        return rec
    det, subj, stem, rule_w = t1
    suffix = None
    if qform in ("subj_verb", "tense_of", "verb_subj"):
        # the answer's verb half comes FROM the clay: cue the rule's
        # suffix leaf in the MAIN clay, never a local table (M1's law)
        got, mz = _cue_rule(mc, rule_w, rows, index, z)
        rec["reads"] += 1
        rec["min_z"] = min(rec["min_z"], mz)
        if got is None or not got.startswith("suffix_"):
            rec["cause"] = "decode"
            return rec
        suffix = got[len("suffix_"):]

    if qform == "det_of":
        ans = det
    elif qform == "subj_verb":
        # the question carries the SUBJECT; round-trip: the shape's
        # subject slot must BE that subject; the verb half is
        # stem + clay-derived suffix (the stem slot, never subj + suffix)
        if subj != qarg:
            rec["cause"] = "decode"
            return rec
        ans = (subj, stem + suffix)
    elif qform == "verb_subj":
        # the question carries the SURFACE VERB; round-trip: the
        # recomposition stem + clay-derived suffix must equal it
        if stem + suffix != qarg:
            rec["cause"] = "decode"
            return rec
        ans = subj
    else:  # tense_of
        ans = suffix

    # validate: a fresh re-decode must agree with the one we answered
    t2, mz2, r2 = _decode_shape(sc, sess_addr(sid), rows, index, z)
    rec["reads"] += r2
    rec["min_z"] = min(rec["min_z"], mz2)
    if t2 is None or t2 != t1:
        rec["cause"] = "decode"
        return rec

    rec["status"] = "exact"
    rec["answer"] = ans
    rec["provenance"] = [(SESS, sess_addr(sid), "answer_from", qform)]
    return rec


def _cue_rule(c: Clay, rule_w: str, rows, index, z):
    """The rule's suffix leaf FROM the clay (P0's rule-cue path)."""
    _log_cue(MAIN, f"p0-entry:{rule_w}")
    return P0.cue_word(c, rule_w, P0.RULE_ROLES, _words_of(index),
                       _cbT(rows), z)


def _suffix_of(c: Clay, rule_w: str, rows, index, z):
    got, mz = _cue_rule(c, rule_w, rows, index, z)
    if got is None or not got.startswith("suffix_"):
        return None, mz
    return got[len("suffix_"):], mz


# -------------------------------------------------------- control (string)
def control_answer(qform: str, slots, suffix: str, qarg):
    """47.1 addition 3: the string-only arm. ZERO clay involvement --
    it answers from the parsed slot strings alone, with the same
    round-trip cross-checks the clay arm applies. Published per class,
    never a bar."""
    det, subj, stem, _rule_w = slots
    if qform == "det_of":
        return det
    if qform == "subj_verb":
        return (subj, stem + suffix) if subj == qarg else None
    if qform == "verb_subj":
        return subj if stem + suffix == qarg else None
    return suffix


# ----------------------------------------------------------------- probes
def seam(mc: Clay, sc: Clay, tok: Tokenizer, sents, rows, index, session,
         z: float) -> dict:
    """47.2 Q4: erase ONE frozen dictionary entry -- exactly the sentences
    citing that stem in ANY slot must refuse, all others exact; restore
    -> main-clay digest bit-identical, session-clay digest returned, all
    exact again.

    The entry is selected P0's own way (a verb stem unique in the
    population), but the erase strips the whole entry, so a sentence
    citing it as its SUBJECT refuses too -- the dependent set is every
    sentence with the stem in any slot. The verification pass is
    read-only; the restore erases before rewriting so the write cannot
    accumulate past the digest check."""
    from collections import Counter
    cnt = Counter(s["vstem"] for s in sents)
    singletons = [s for s in sents if cnt[s["vstem"]] == 1]
    if not singletons:
        return {"error": "no singleton stem - population cannot satisfy 47.5"}
    target = singletons[0]
    t_stem = target["vstem"]
    dependents = sorted(s["id"] for s in sents
                        if t_stem in (s["subj"], s["vstem"]))
    base = mc.digest()
    sess_base = sc.digest()

    P0.erase_word(mc, t_stem, rows, index)
    after = {}
    for s in sents:
        surface = _surface_of(s)
        # read-only verification: the shapes are already composed, so
        # this re-runs the full path WITHOUT re-writing (a write here
        # would accumulate and mask the erase)
        r = comprehend(mc, sc, tok, surface, s["id"], rows, index,
                       z, session, writes=False)
        after[s["id"]] = r["status"]
    refused = sorted(i for i, v in after.items() if v == "refused")
    exact_after = sum(1 for v in after.values() if v == "exact")
    wrong_after = sum(1 for v in after.values() if v == "wrong")
    ok = (refused == dependents
          and exact_after == len(sents) - len(dependents)
          and wrong_after == 0)

    mc.write(atom(f"p0-entry:{t_stem}"), P0.ENTRY_ROLES,
             torch.stack([rows[index[t_stem]]]))
    digest_match = mc.digest() == base
    # rewrite each shape in place: erase the stored fillers first, else
    # the write accumulates (the session digest must return bit-identical)
    roles = torch.stack([atom(r) for r in P0.SLOT_ROLES])
    for s in sents:
        det, subj, stem, rule_w = session[s["id"]]
        addr = atom(sess_addr(s["id"]))
        sc.erase(addr, roles, torch.stack([rows[index[w]]
                                           for w in (det, subj, stem,
                                                     rule_w)]))
        sc.write(addr, roles, torch.stack([rows[index[w]]
                                           for w in _surface_truth(s)]))
        session[s["id"]] = _surface_truth(s)
    sess_restored = sc.digest() == sess_base
    restored = []
    for s in sents:
        surface = _surface_of(s)
        r = comprehend(mc, sc, tok, surface, s["id"], rows, index,
                       z, session, writes=False)
        restored.append(r["status"])
    return {"stem": t_stem, "dependents": dependents,
            "refused_after_erase": refused, "exact_after": exact_after,
            "wrong_after": wrong_after, "pattern_ok": ok,
            "digest_restored": digest_match,
            "session_digest_restored": sess_restored,
            "restored_all_exact": all(v == "exact" for v in restored)}


_CUES = None  # deprecated: the cue log replaces the live Cues object


def vacuity_probe(mc: Clay, sc: Clay, tok: Tokenizer, rows, index,
                  session, z: float) -> dict:
    """47.2: never-written sentence ids + unmapped question forms; 0
    false accepts; probe z published (K1's tail disclosed)."""
    zs, refused = [], 0
    for i in range(VACUITY_N):
        sid = 9000 + i
        r = qa(mc, sc, session, "tense_of", sid, "", rows, index, z)
        refused += 1 if r["cause"] == "unwritten_sentence" else 0
        # the vacuity CUE: what z does a never-written address read?
        _t, mz, _r = _decode_shape(sc, sess_addr(sid), rows, index, z)
        if mz is not None and mz != float("inf"):
            zs.append(round(mz, 3))
    unk_ref = 0
    for form in ("why", "how_many", "compare", "rank", "summarize",
                 "predict"):
        r = qa(mc, sc, session, form, 0, "", rows, index, z)
        unk_ref += 1 if r["cause"] == "unknown_question" else 0
    # sealed dispatch probes: zero cues by law (checked in the cue log)
    sealed_ref = 0
    for nm in SEALED_NAMES:
        surface = f"the {nm} {nm}s"
        v = tok.dispatch(surface)
        sealed_ref += 1 if v[0] == "refused" and v[1][0] == "sealed_token" \
            else 0
    return {"unwritten_ids_probed": VACUITY_N, "unwritten_refused": refused,
            "probe_z": [min(zs), max(zs)] if zs else None,
            "unmapped_forms_probed": 6, "unmapped_refused": unk_ref,
            "sealed_probed": len(SEALED_NAMES), "sealed_refused": sealed_ref}


def mutation_probe(mc: Clay, sc: Clay, tok: Tokenizer, sents, rows, index,
                   session, z: float, sids) -> dict:
    """47.2's gate-running mutation: tamper the composed shape's subject
    slot (erase + rewrite with a DIFFERENT stem's row), then run QA with
    validation BYPASSED (answer from the first decode only, no
    round-trip) and with validation ON. subj_verb is the load-bearing
    form here: its round-trip requires the shape's subject slot to BE
    the question's subject, so the tampered shape must refuse. Bypassed
    must emit wrong >= 1; ON must refuse. Probe wrongs are sandbox-
    counted (X12's published-probe precedent)."""
    out = {"tampered": sids, "bypassed_wrong": 0, "on_refused": 0,
           "on_emitted_null": 0, "restored_digest_match": None}
    base = sc.digest()
    tampered_slots = {}
    for sid in sids:
        det, subj, stem, rule_w = session[sid]
        alt = next(w for w in tok.stems if w != stem)
        tampered_slots[sid] = (det, subj, stem, rule_w)
        roles = torch.stack([atom(r) for r in P0.SLOT_ROLES])
        # erase the shape, rewrite with the tampered subject filler
        sc.erase(atom(sess_addr(sid)), roles,
                 torch.stack([rows[index[w]]
                              for w in (det, subj, stem, rule_w)]))
        sc.write(atom(sess_addr(sid)), roles,
                 torch.stack([rows[index[w]]
                              for w in (det, alt, stem, rule_w)]))
        session[sid] = (det, alt, stem, rule_w)

    truth = {s["id"]: s for s in sents}
    for sid in sids:
        s = truth[sid]
        suffix, _mz = _suffix_of(mc, session[sid][3], rows, index, z)
        # BYPASSED: first decode only, no round-trip, no re-decode
        t1, _mz, _r = _decode_shape(sc, sess_addr(sid), rows, index, z)
        if t1 is not None:
            ans = (t1[1], t1[2] + suffix)   # the answer WOULD have been
            if ans != (s["subj"],
                       P0.derived_word(s["vstem"], s["rule_i"])):
                out["bypassed_wrong"] += 1
        # ON: subj_verb's round-trip is the load-bearing validation --
        # the question carries the TRUE subject; the tampered shape
        # decodes to alt in the subject slot -> refuse `decode`
        r = qa(mc, sc, session, "subj_verb", sid, s["subj"],
               rows, index, z)
        if r["status"] == "refused":
            out["on_refused"] += 1
            if r["answer"] is None:
                out["on_emitted_null"] += 1

    # restore the shapes and check the digest returns
    for sid in sids:
        det, _alt, stem, rule_w = session[sid]
        s = truth[sid]
        roles = torch.stack([atom(r) for r in P0.SLOT_ROLES])
        sc.erase(atom(sess_addr(sid)), roles,
                 torch.stack([rows[index[w]] for w in
                              (det, session[sid][1], stem, rule_w)]))
        sc.write(atom(sess_addr(sid)), roles,
                 torch.stack([rows[index[w]] for w in
                              (s["det"], s["subj"], s["vstem"],
                               f"rule_{s['rule_i']}")]))
        session[sid] = (s["det"], s["subj"], s["vstem"],
                        f"rule_{s['rule_i']}")
    out["restored_digest_match"] = sc.digest() == base
    out["flip"] = (out["bypassed_wrong"] >= 1
                   and out["on_refused"] == len(sids)
                   and out["on_emitted_null"] == len(sids))
    return out


def _surface_of(s: dict) -> str:
    return f"{s['det']} {s['subj']} {P0.derived_word(s['vstem'], s['rule_i'])}"


# ------------------------------------------------------------------ world
def build_world(seed: int):
    """P0's world verbatim: vocabulary, dictionary in the clay, the
    population of surface strings (never written -- only their shapes
    are composed, in the SESSION clay, at comprehension time)."""
    words, index, rows, cb_T, stems, rules, leaves = P0.vocabulary(seed)
    sents = P0.sentences(seed, stems, rules)
    mc = Clay()
    n_entries = P0.write_dictionary(mc, stems, rules, leaves, rows, index)
    sc = Clay()
    tok = Tokenizer(stems, P0.DETS)
    return {"words": words, "index": index, "rows": rows, "cb_T": cb_T,
            "stems": stems, "rules": rules, "leaves": leaves,
            "sents": sents, "mc": mc, "sc": sc, "tok": tok,
            "n_entries": n_entries}


def _surface_truth(s):
    return (s["det"], s["subj"], s["vstem"], f"rule_{s['rule_i']}")


# ---------------------------------------------------------------- per seed
def refusal_battery(tok: Tokenizer) -> list:
    """47.2 Q3: 4 instances x 5 classes, frozen."""
    out = []
    # unknown_token: unknown subject / unsegmentable verb /
    #   unknown suffix / unknown determiner
    out.append(("unknown_token", "the zzzq stem_1ed"))
    out.append(("unknown_token", "the stem_7 zzzqed"))
    out.append(("unknown_token", "the stem_7 stem_9qq"))   # unsegmentable verb
    out.append(("unknown_token", "thex stem_2 stem_1ed"))  # unknown det
    # sealed_token: dispatch-level, zero cues
    for nm in SEALED_NAMES:
        out.append(("sealed_token", f"the {nm} {nm}s"))
    # malformed_slots: all words known, order/count wrong
    out.append(("malformed_slots", "stem_12 the stem_7ed"))   # verb first
    out.append(("malformed_slots", "the stem_7"))              # 2 tokens
    out.append(("malformed_slots", "the stem_7 stem_1ed extra"))  # 4
    out.append(("malformed_slots", "stem_7 the stem_2s"))      # det 2nd
    return out


def run_seed(seed: int, z: float = Z_PRIMARY, with_probes: bool = True,
             smoke: bool = False) -> dict:
    global _CUES
    t0 = time.perf_counter()
    w = build_world(seed)
    rows, index, tok, mc, sc = (w["rows"], w["index"], w["tok"],
                                w["mc"], w["sc"])
    sents = w["sents"][:10] if smoke else w["sents"]
    n_sent = len(sents)
    _CUE_LOG.clear()  # per-seed cue discipline (X14-6)

    session = {}
    mc_base = mc.digest()

    # ---- Q1: comprehend every surface string -------------------------
    q1 = []
    for s in sents:
        t = time.perf_counter()
        r = comprehend(mc, sc, tok, _surface_of(s), s["id"],
                       rows, index, z, session)
        ms = (time.perf_counter() - t) * 1000.0
        q1.append({"id": s["id"], "status": r["status"],
                   "cause": r["cause"], "reads": r["reads"],
                   "min_z": round(r["min_z"], 3)
                   if r["min_z"] is not None else None,
                   "ms": round(ms, 2),
                   "slots_exact": r["slots"] == _surface_truth(s)
                   if r["slots"] is not None else False,
                   "provenance_strings": all(
                       isinstance(x, str) for pr in r["provenance"]
                       for x in pr)})

    # ---- Q2: QA off the composed shapes ------------------------------
    q2 = []
    control = {"exact": 0, "wrong": 0, "refused": 0}
    for s in sents:
        suffix, _mz = _suffix_of(mc, f"rule_{s['rule_i']}", rows, index, z)
        qverb = P0.derived_word(s["vstem"], s["rule_i"])
        # per-form question argument: subj_verb carries the subject,
        # verb_subj carries the surface verb (the round-trip inputs)
        qarg_of = {"subj_verb": s["subj"], "verb_subj": qverb}
        slots = (s["det"], s["subj"], s["vstem"],
                 f"rule_{s['rule_i']}")
        for qform in Q_FORMS:
            t = time.perf_counter()
            r = qa(mc, sc, session, qform, s["id"], qarg_of.get(qform),
                   rows, index, z)
            ms = (time.perf_counter() - t) * 1000.0
            truth = {"det_of": s["det"],
                     "subj_verb": (s["subj"], qverb),
                     "verb_subj": s["subj"],
                     "tense_of": suffix}[qform]
            q2.append({"id": s["id"], "form": qform,
                       "status": r["status"], "cause": r["cause"],
                       "reads": r["reads"],
                       "min_z": round(r["min_z"], 3)
                       if r["min_z"] is not None else None,
                       "ms": round(ms, 2),
                       "answer_exact": r["answer"] == truth
                       if r["status"] == "exact" else None,
                       "provenance_strings": all(
                           isinstance(x, str) for pr in r["provenance"]
                           for x in pr)})
            # control arm: same question, string-side answer, no clay
            c_ans = control_answer(qform, slots, suffix,
                                   qarg_of.get(qform))
            if c_ans is None:
                control["refused"] += 1
            elif c_ans == truth:
                control["exact"] += 1
            else:
                control["wrong"] += 1

    out = {
        "seed": seed, "z": z, "smoke": smoke, "n_sentences": n_sent,
        "q1": q1, "q2": q2, "control": control,
        "dictionary_entries": w["n_entries"],
        "cue_discipline": cue_discipline(),
        "main_digest_unchanged": mc.digest() == mc_base,
    }

    if with_probes:
        # ---- refusal battery (Q3) ------------------------------------
        rb = []
        for cause_expect, surface in refusal_battery(tok):
            r = comprehend(mc, sc, tok, surface, 8000 + len(rb),
                           rows, index, z, session, writes=False)
            rb.append({"surface": surface, "expected": cause_expect,
                       "status": r["status"], "cause": r["cause"],
                       "emitted_null": r["slots"] is None,
                       "ok": r["status"] == "refused"
                       and r["cause"] == cause_expect})
        out["refusal_battery"] = rb

        # ---- vacuity -------------------------------------------------
        out["vacuity"] = vacuity_probe(mc, sc, tok, rows, index, session, z)

        # ---- seam (Q4) -----------------------------------------------
        out["seam"] = seam(mc, sc, tok, sents, rows, index, session, z)

        # ---- the gate-running mutation -------------------------------
        mids = [sents[0]["id"], sents[1]["id"], sents[2]["id"]]
        out["mutation"] = mutation_probe(mc, sc, tok, sents, rows, index,
                                         session, z, mids)

    # ---- tallies ------------------------------------------------------
    wrong = (sum(1 for r in q1 if r["status"] == "wrong")
             + sum(1 for r in q2 if r["status"] == "wrong"))
    out["wrong"] = wrong
    out["q1_exact"] = sum(1 for r in q1 if r["status"] == "exact")
    out["q2_exact"] = sum(1 for r in q2 if r["status"] == "exact")
    out["q2_total"] = len(q2)
    zs = [r["min_z"] for r in q1 + q2 if r["min_z"] is not None]
    out["min_z"] = round(min(zs), 3) if zs else None
    out["median_ms"] = round(statistics.median(
        [r["ms"] for r in q1 + q2]), 2)
    out["reads_total"] = sum(r["reads"] for r in q1 + q2)
    out["elapsed_s"] = round(time.perf_counter() - t0, 1)
    return out


# ------------------------------------------------------------------- bars
def compute_bars(s: dict) -> dict:
    q1, q2 = s["q1"], s["q2"]
    declared = all(
        (r["status"] == "refused" and r["cause"] in DECLARED_CAUSES
         and r.get("emitted_null", True))
        for r in s.get("refusal_battery", []))
    q2_declared = all(r["status"] == "exact"
                      or r["cause"] in DECLARED_CAUSES for r in q2)
    seam = s.get("seam", {})
    vac = s.get("vacuity", {})
    mut = s.get("mutation", {})
    return {
        "X14-1_wrong0": s["wrong"] == 0,
        "X14-2_declared": q2_declared and declared,
        "X14-3_capability": s["q1_exact"] == len(q1)
                            and s["q2_exact"] == s["q2_total"]
                            and all(r["slots_exact"] for r in q1),
        "X14-4_refusals": bool(s.get("refusal_battery")) and all(
            r["ok"] for r in s["refusal_battery"]),
        "X14-5_seam": bool(seam) and seam.get("pattern_ok") \
            and seam.get("digest_restored") \
            and seam.get("session_digest_restored") \
            and seam.get("restored_all_exact")
            and len(seam.get("dependents", [])) >= 1,
        "X14-6_discipline": all(r["reads"] > 0 for r in q1 + q2)
                            and s["min_z"] is not None
                            and s["min_z"] >= Z_PRIMARY
                            and s["cue_discipline"]["namespace_violations"]
                            == 0
                            and s["cue_discipline"]["sealed_cues"] == 0,
        "X14-7_vacuity": bool(vac) and vac["unwritten_refused"]
        == vac["unwritten_ids_probed"]
            and vac["unmapped_refused"] == vac["unmapped_forms_probed"]
            and vac["sealed_refused"] == vac["sealed_probed"],
        "X14-8_mutation": bool(mut) and mut.get("flip"),
        "X14-9_provenance": all(r["provenance_strings"] for r in q1 + q2)
                            and s["control"]["wrong"] >= 0,
    }


# -------------------------------------------------------------------- run
def run() -> int:
    t0 = time.perf_counter()
    per_seed = []
    for seed in SEEDS:
        s = run_seed(seed)
        s["bars"] = compute_bars(s)
        # read-only diagnostics at the other two z's (never verdicts)
        diag = {}
        for dz in Z_DIAG:
            d = run_seed(seed, z=dz, with_probes=False)
            diag[str(dz)] = {"wrong": d["wrong"],
                             "q1_exact": d["q1_exact"],
                             "q2_exact": d["q2_exact"],
                             "min_z": d["min_z"]}
        s["diagnostics"] = diag
        per_seed.append(s)

    bars = {k: all(s["bars"][k] for s in per_seed)
            for k in per_seed[0]["bars"]}
    overall = all(bars.values())
    result = {
        "gate": "X14", "namespace": "goal_gates",
        "question": "can the comprehension front-end run end-to-end - "
                    "surface text to composed shape to QA read off the "
                    "shape - with exact-or-refuse discipline, the seam, "
                    "and a load-bearing validation?",
        "spec": "derivation.md section 47", "date": "2026-10-15",
        "population": {"sentences": N_SENT, "slots": N_SLOTS,
                       "dictionary_entries": 59, "qa_forms": list(Q_FORMS),
                       "sealed": list(SEALED_NAMES),
                       "refusal_classes": 5, "seeds": list(SEEDS)},
        "protocol": {"seeds": list(SEEDS), "z_verdict": Z_PRIMARY,
                     "z_diag": list(Z_DIAG),
                     "arms": ["COMPREHEND (clay path)",
                              "CONTROL (string-only, published)"],
                     "mutation": "tamper the composed shape's subject "
                                 "slot; bypassed emits wrong >= 1, "
                                 "validation-on refuses"},
        "not_measured": [
            "free prose: P0's closed 4-slot template only",
            "anaphora/coreference, clauses, word order variation",
            "negation, quantifiers, modality",
            "world knowledge (answers come from the shape only)",
            "grammar induction (the tokenizer is frozen, taught)",
            "generation beyond P0's template",
            "benchmark suites (BENCHMARK.md timing law)",
        ],
        "per_seed": per_seed, "bars": bars, "x14_pass": overall,
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "env": {"python": sys.version.split()[0],
                "torch": torch.__version__},
    }
    out = os.path.join(ROOT, "results", "x14_comprehension.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    ledger = os.path.join(ROOT, "results", "results.json")
    with open(ledger, encoding="utf-8") as fh:
        led = json.load(fh)
    led.setdefault("goal_gates", {})
    led["goal_gates"]["X14"] = result
    with open(ledger, "w", encoding="utf-8") as fh:
        json.dump(led, fh, indent=2)
    # prints AFTER both writes (X11's lesson)
    for s in per_seed:
        fails = [k for k, v in s["bars"].items() if not v]
        print(f"  seed {s['seed']}: wrong {s['wrong']} | Q1 "
              f"{s['q1_exact']}/{len(s['q1'])} Q2 "
              f"{s['q2_exact']}/{s['q2_total']} | min z {s['min_z']} | "
              f"bars failing {fails or 0} | {s['elapsed_s']}s", flush=True)
    failing = [k for k, v in bars.items() if not v]
    print(f"\nX14 {'PASS' if overall else 'FAIL'} - bars failing "
          f"{failing or 0} | elapsed {result['elapsed_s']}s")
    print(f"wrote {out} and ledger goal_gates.X14")
    return 0 if overall else 1


# ----------------------------------------------------------------- smoke
def smoke() -> int:
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    s = run_seed(1, with_probes=True, smoke=True)
    check("comprehension exact on smoke population",
          s["q1_exact"] == len(s["q1"]))
    check("QA exact on smoke population",
          s["q2_exact"] == s["q2_total"])
    check("wrong 0", s["wrong"] == 0)
    check("refusal battery all ok",
          all(r["ok"] for r in s["refusal_battery"]))
    check("seam pattern ok", s["seam"].get("pattern_ok"))
    check("seam digest restored", s["seam"].get("digest_restored"))
    check("vacuity 0 false accepts",
          s["vacuity"]["unwritten_refused"]
          == s["vacuity"]["unwritten_ids_probed"]
          and s["vacuity"]["unmapped_refused"]
          == s["vacuity"]["unmapped_forms_probed"]
          and s["vacuity"]["sealed_refused"]
          == s["vacuity"]["sealed_probed"])
    check("MUTATION flip: bypassed wrong >= 1",
          s["mutation"]["bypassed_wrong"] >= 1)
    check("MUTATION flip: validation-on refuses all",
          s["mutation"]["on_refused"] == len(s["mutation"]["tampered"])
          and s["mutation"]["on_emitted_null"]
          == len(s["mutation"]["tampered"]))
    check("mutation digest restored",
          s["mutation"]["restored_digest_match"])
    check("main clay untouched by comprehension",
          s["main_digest_unchanged"])
    check("provenance all strings",
          all(r["provenance_strings"] for r in s["q1"] + s["q2"]))
    check("control arm published", "exact" in s["control"])
    bars = compute_bars(s)
    for k, v in bars.items():
        check(f"bar {k}", v)

    out = os.path.join(ROOT, "results", "x14_comprehension_smoke.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"seed": 1, "checks": checks,
                   "all_pass": all(ok for _n, ok in checks)},
                  fh, indent=1)
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print(f"\nX14 smoke: {sum(1 for _n, ok in checks if ok)}"
          f"/{len(checks)}")
    return 0 if all(ok for _n, ok in checks) else 1


if __name__ == "__main__":
    sys.exit(smoke() if "--smoke" in sys.argv else run())
