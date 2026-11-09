"""CAPDIST-1 CD-2R -- corrected behavioural eval (Kaggle, T4).

Same frozen bar as section 114 CD-2 (behav v2 FAIL was harness-invalid:
raw prompts, no chat template/thinking; padded batch counts; boxed regex
matched colorbox). This kernel corrects the harness, NOT the bar:
  - chat template via apply_chat_template(enable_thinking=True),
    template verified locally 2026-11-08 (renders <|im_start|>assistant <think>)
  - single-sequence generation (batch=1): token counts are exact, no padding
  - anchored boxed extraction: (?<![A-Za-z])\\boxed\\{...\\}  (no colorbox)
  - presence penalty counts GENERATED tokens only (prompt-sliced processor)
  - IN-KERNEL SMOKE GATE first: 4 prompts @ max 2048 tok; proceeds to the
    full 96 @ 32768 only if smoke yields non-empty thinking output.
Edited arm = published checkpoint, sha-identical to Clay-regenerated (CD-1 PASS).
Writes capdist1_behav_report.json to /kaggle/working. NOT RUN on smoke failure.
"""
from __future__ import annotations
import json, os, re, time, traceback
OUT_DIR = "/kaggle/working"
BASE_ID = "Qwen/Qwen3.5-0.8B"
BASE_REV = "2fc06364715b967f1860aea9cf38778875588b17"
EDITED_ID = "RikiyaT/Qwen3.5-0.8B-weight-space-programming"
MAX_TOK = 32768

def log(m): print(f"[CD2R] {m}", flush=True)

BOXED_RE = re.compile(r"(?<![A-Za-z])\\boxed\{([^}]*)\}")
def boxed(text):
    ms = BOXED_RE.findall(text)
    return ms[-1].strip() if ms else None

def gold_num(ans):
    if "####" in ans: ans = ans.split("####")[-1]
    return re.sub(r"[^0-9.\-]", "", ans).strip()

def render(tok, question):
    msgs = [{"role": "user", "content": question + "\nPlease reason step by step, and put your final answer within \\boxed{}."}]
    return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=True)

def run_arm(model_id, rev, prompts, golds, tok, max_tok, label):
    import torch
    from transformers import AutoModelForCausalLM
    from transformers.generation.logits_process import LogitsProcessor, LogitsProcessorList
    log(f"loading {label} {model_id} ...")
    model = AutoModelForCausalLM.from_pretrained(model_id, revision=rev,
        dtype=torch.bfloat16, device_map="cuda", low_cpu_mem_usage=True)
    model.eval()
    if tok.pad_token_id is None: tok.pad_token_id = tok.eos_token_id
    plen_ref = {"plen": 0}
    class Presence(LogitsProcessor):
        def __call__(self, input_ids, scores):
            gen = input_ids[:, plen_ref["plen"]:]
            for b in range(scores.shape[0]):
                uniq, counts = torch.unique(gen[b], return_counts=True)
                scores[b, uniq] -= 1.5 * counts.float().to(scores.device)
            return scores
    results = []
    for i, p in enumerate(prompts):
        text = render(tok, p)
        enc = tok(text, return_tensors="pt").to("cuda")
        plen = enc["input_ids"].shape[1]; plen_ref["plen"] = plen
        torch.manual_seed(0)
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=max_tok, do_sample=True,
                temperature=0.6, top_p=0.95, top_k=20,
                logits_processor=LogitsProcessorList([Presence()]),
                pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
        gen = out[0][plen:]
        txt = tok.decode(gen, skip_special_tokens=True)
        ans = boxed(txt)
        results.append({"hit_limit": bool(len(gen) >= max_tok and (len(gen) == 0 or int(gen[-1]) != tok.eos_token_id)),
                        "n_tok": int(len(gen)), "boxed": ans, "gold": golds[i],
                        "correct": bool(ans is not None and gold_num(ans) == gold_num(golds[i])),
                        "has_think": "<think>" in txt or "thinking" in txt.lower()[:200]})
        if (i+1) % 8 == 0: log(f"  {label} {i+1}/{len(prompts)}")
        del out, enc
    del model
    import gc; gc.collect()
    torch.cuda.empty_cache()
    return results

def main():
    t0 = time.time()
    report = {"gate": "CAPDIST-1", "bar": "CD-2R", "host": "kaggle", "errors": []}
    os.makedirs(OUT_DIR, exist_ok=True)
    try:
        from datasets import load_dataset
        import random
        ds = load_dataset("openai/gsm8k", "main", split="train")
        idx = list(range(len(ds))); random.Random(0).shuffle(idx)
        questions = [ds[int(i)]["question"] for i in idx[:96]]
        golds = [ds[int(i)]["answer"] for i in idx[:96]]
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(BASE_ID, revision=BASE_REV)
        # ---- smoke gate (4 prompts, 2048 tok, edited arm only: cheapest proof)
        log("SMOKE gate: 4 prompts ...")
        smoke = run_arm(EDITED_ID, None, questions[:4], golds[:4], tok, 2048, "smoke-edited")
        report["smoke"] = smoke
        smoke_ok = all(r["n_tok"] > 0 for r in smoke) and any(r["boxed"] is not None or r["has_think"] for r in smoke)
        log(f"smoke_ok={smoke_ok} boxed={[r['boxed'] for r in smoke]}")
        if not smoke_ok:
            report["cd2"] = "NOT RUN"; report["smoke_failed"] = True
            raise RuntimeError("smoke gate failed: no thinking/boxed output in 4 prompts")
        log("smoke PASSED; full run (96 prompts @ 32768) ...")
        base = run_arm(BASE_ID, BASE_REV, questions, golds, tok, MAX_TOK, "base")
        edited = run_arm(EDITED_ID, None, questions, golds, tok, MAX_TOK, "edited")
        def stats(rs):
            n = len(rs)
            return {"hit_limit_rate": sum(r["hit_limit"] for r in rs)/n,
                    "acc": sum(r["correct"] for r in rs)/n,
                    "wrong_boxed": sum(1 for r in rs if r["boxed"] is not None and not r["correct"]),
                    "mean_tok": sum(r["n_tok"] for r in rs)/n}
        report["base"] = stats(base); report["edited"] = stats(edited)
        report["base_results"] = base; report["edited_results"] = edited
        ok = report["base"]["hit_limit_rate"] >= 0.85 and report["edited"]["hit_limit_rate"] <= 0.40
        report["cd2"] = "PASS" if ok else "FAIL"
    except Exception as e:
        if report.get("cd2") is None: report["cd2"] = "NOT RUN"
        report["errors"].append(f"{type(e).__name__}: {e}")
        log(f"FATAL: {e}"); traceback.print_exc()
    report["elapsed_s"] = round(time.time()-t0, 1)
    with open(os.path.join(OUT_DIR, "capdist1_behav_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    log(f"done CD-2={report.get('cd2')} elapsed={report['elapsed_s']}s")

if __name__ == "__main__":
    main()
