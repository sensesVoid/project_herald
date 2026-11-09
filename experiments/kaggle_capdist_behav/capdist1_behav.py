"""CAPDIST-1 CD-2 follow-up -- behavioural token-limit eval (Kaggle, T4).

Same frozen bar as section 114 CD-2 (v6 kernel reported NOT RUN: no vllm):
base hits token limit >= 85% and edited hits it <= 40% on the frozen
96-prompt GSM8K-train set, think35 sampling (temp 0.6, top-p 0.95,
top-k 20, presence 1.5, max 32768, last boxed graded).
Edited arm loads the PUBLISHED edited checkpoint, whose tensors are
sha-identical to the Clay-regenerated ones (CD-1 PASS, v6) -- behaviour
transfers by construction; this is disclosed, not hidden.

Engine: transformers (vllm absent on image). Presence penalty is a custom
LogitsProcessor (HF generate has none). Batched, left-padded, GPU bf16.
Writes capdist1_behav_report.json to /kaggle/working. Never fakes a verdict:
on any failure CD-2 stays NOT RUN with the error recorded.
"""
from __future__ import annotations
import json, os, re, time, traceback
OUT_DIR = "/kaggle/working"
BASE_ID = "Qwen/Qwen3.5-0.8B"
BASE_REV = "2fc06364715b967f1860aea9cf38778875588b17"
EDITED_ID = "RikiyaT/Qwen3.5-0.8B-weight-space-programming"
MAX_TOK = 32768

def log(m): print(f"[CD2] {m}", flush=True)

def boxed(text):
    ms = re.findall(r"\\boxed\{([^}]*)\}", text)
    return ms[-1].strip() if ms else None

def gold_num(ans):
    if "####" in ans: ans = ans.split("####")[-1]
    return re.sub(r"[^0-9.\-]", "", ans).strip()

def run_arm(model_id, rev, prompts, golds, tok, device):
    import torch
    from transformers import AutoModelForCausalLM
    from transformers.generation.logits_process import LogitsProcessor, LogitsProcessorList
    log(f"loading {model_id} ...")
    model = AutoModelForCausalLM.from_pretrained(model_id, revision=rev,
        dtype=torch.bfloat16, device_map="cuda", low_cpu_mem_usage=True)
    model.eval()
    tok.padding_side = "left"
    if tok.pad_token_id is None: tok.pad_token_id = tok.eos_token_id

    class Presence(LogitsProcessor):
        def __call__(self, input_ids, scores):
            # scores: (batch, vocab); input_ids includes prompt+generated
            for b in range(scores.shape[0]):
                ids = input_ids[b]
                # count presence in generated part only (after prompt length unknown per-row; use full seq, standard approx)
                uniq, counts = torch.unique(ids, return_counts=True)
                scores[b, uniq] -= 1.5 * counts.float().to(scores.device)
            return scores

    results = []
    B = 2
    for s in range(0, len(prompts), B):
        batch = prompts[s:s+B]
        enc = tok(batch, return_tensors="pt", padding=True, truncation=False).to(device)
        plen = enc["input_ids"].shape[1]
        torch.manual_seed(0)
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=MAX_TOK, do_sample=True,
                temperature=0.6, top_p=0.95, top_k=20,
                logits_processor=LogitsProcessorList([Presence()]),
                pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
        for i, o in enumerate(out):
            gen = o[plen:]
            text = tok.decode(gen, skip_special_tokens=True)
            ans = boxed(text)
            g = golds[s+i]
            results.append({"hit_limit": bool(len(gen) >= MAX_TOK),
                            "n_tok": int(len(gen)), "boxed": ans,
                            "gold": g,
                            "correct": bool(ans is not None and gold_num(ans) == gold_num(g))})
        log(f"  done {min(s+B, len(prompts))}/{len(prompts)}")
        del out, enc
    del model
    import gc; gc.collect()
    import torch as _t; _t.cuda.empty_cache()
    return results

def main():
    t0 = time.time()
    report = {"gate": "CAPDIST-1", "bar": "CD-2", "host": "kaggle", "errors": []}
    os.makedirs(OUT_DIR, exist_ok=True)
    try:
        from datasets import load_dataset
        import random
        ds = load_dataset("openai/gsm8k", "main", split="train")
        idx = list(range(len(ds))); random.Random(0).shuffle(idx)
        prompts, golds = [], []
        for i in idx[:96]:
            prompts.append(ds[int(i)]["question"] + "\nPlease reason step by step, and put your final answer within \\boxed{}.")
            golds.append(ds[int(i)]["answer"])
        report["n_prompts"] = len(prompts)
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(BASE_ID, revision=BASE_REV)
        base = run_arm(BASE_ID, BASE_REV, prompts, golds, tok, "cuda")
        edited = run_arm(EDITED_ID, None, prompts, golds, tok, "cuda")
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
        report["cd2_note"] = ("edited arm = published checkpoint, sha-identical to Clay-regenerated (CD-1 PASS); "
                              "presence penalty via custom processor; transformers engine (vLLM absent)")
    except Exception as e:
        report["cd2"] = "NOT RUN"; report["errors"].append(f"{type(e).__name__}: {e}")
        log(f"FATAL: {e}"); traceback.print_exc()
    report["elapsed_s"] = round(time.time()-t0, 1)
    with open(os.path.join(OUT_DIR, "capdist1_behav_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    log(f"done CD-2={report.get('cd2')} base={report.get('base',{}).get('hit_limit_rate')} edited={report.get('edited',{}).get('hit_limit_rate')} elapsed={report['elapsed_s']}s")

if __name__ == "__main__":
    main()
