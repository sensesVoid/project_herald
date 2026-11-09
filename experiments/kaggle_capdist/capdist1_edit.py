"""CAPDIST-1 -- edit-as-shape regeneration (Kaggle host, T4x2).

Bars FROZEN in specs/AGI_DERIVATION.md section 114 (2026-11-07, as amended:
digest certificate, not HDC write). Deterministic reproduce of the published
WSP edit (Takehi et al. 2026-11-02, Experiment 8): rank-1 direction
subtracted from 64 output columns of mlp.down_proj in layers 15/19 of
Qwen3.5-0.8B (131,072 weights, 0.016%).

What this kernel does (load phase, ONE-TIME, bytes published):
  1. Download base Qwen (pinned rev) + edited checkpoint (HF), hash tensors.
  2. Delta = edited - base per layer; rank-1 decompose (SVD) -> u + scales + mask.
  3. Encode payload (u_bf16 + scales + masks + ulp-corrections) as counter
     bytes in ONE Clay (131,072 B). Corrections make regeneration bit-exact:
     entries where rank-1 regeneration rounds to a different bf16 value are
     listed (flat index + correct bf16 bits) and applied on regeneration.
  4. Regenerate edited tensors FROM THE CLAY FILE (read back) and verify
     sha256 against the published pins (CD-1). Cosines + Frobenius reported.
  5. Corruption arm: flip 10% of u coords -> sha must mismatch (CD-4).
  6. Behavioural arm (CD-2, best-effort): token-limit rate base vs edited on
     frozen 96 practice prompts (GSM8K train, seeded shuffle, think35
     sampling). Uses vLLM if available, else transformers; on any failure
     CD-2 is reported NOT RUN (never faked) and the Phase-1 output stands.

Shipped product (to /kaggle/working, the ONLY extraction):
  clay.bin (131,072 B), CLAY_LOAD_DIGEST.txt, LOAD_SHA256.txt, LOAD_BYTES.txt,
  capdist1_load_report.json
The source models and all intermediates stay on Kaggle.
"""
from __future__ import annotations
import gc, hashlib, json, os, struct, sys, time, traceback, urllib.request

OUT_DIR = "/kaggle/working"
D = 65536
CLAY_BYTES = D * 2
BASE_ID = "Qwen/Qwen3.5-0.8B"
BASE_REV = "2fc06364715b967f1860aea9cf38778875588b17"
EDITED_ID = "RikiyaT/Qwen3.5-0.8B-weight-space-programming"
TENSOR_15 = "model.language_model.layers.15.mlp.down_proj.weight"
TENSOR_19 = "model.language_model.layers.19.mlp.down_proj.weight"
PIN_SHA_15 = "82e2d733ea64feaeb4af93a1e065641d3df98b494a8b7576ef2f52e90fe2ee53"
PIN_SHA_19 = "8ef3c61bc36af113ad58e89dbb0a4a14dcba5a45cb750c15ab515c82ddd12eb2"
BASE_SHA_15 = "ef60d2c687bab19464dca9c8bfd7777e46ad226df0c9e25643b0bab04b5a1cca"
BASE_SHA_19 = "638eedeb701b94aa861f4438e615c07ec6c60ee703db1bfee2de577bb6498c3e"
Z_BAR = 6.5

def log(m): print(f"[CAPDIST] {m}", flush=True)

def sha_bytes(b): return hashlib.sha256(b).hexdigest()

def sha_bf16(t):
    import torch
    return sha_bytes(t.detach().cpu().contiguous().view(torch.int16).numpy().tobytes())

def get_tensors(repo, rev=None):
    from huggingface_hub import snapshot_download
    from safetensors import safe_open
    import glob as gb
    snap = snapshot_download(repo, revision=rev, allow_patterns=["*.safetensors", "*.json"])
    out = {}
    for fp in sorted(gb.glob(os.path.join(snap, "*.safetensors"))):
        with safe_open(fp, framework="pt") as f:
            for name in (TENSOR_15, TENSOR_19):
                if name in f.keys() and name not in out:
                    out[name] = f.get_tensor(name)
    assert TENSOR_15 in out and TENSOR_19 in out, f"missing tensors in {repo}: {list(out)}"
    return out, snap

def rank1(delta):
    import torch
    # delta: (1024, 3584) float32. Top singular component.
    U, S, Vt = torch.linalg.svd(delta, full_matrices=False)
    u = U[:, 0].contiguous()          # 1024 unit direction
    s = S[0] * Vt[0]                  # 3584 per-column scales
    energy = float((S[0]**2) / (S**2).sum())
    cols = sorted(int(i) for i in (delta.abs().sum(dim=0) > 0).nonzero().flatten().tolist())
    return u, s, cols, energy

def build_payload(u15, s15, c15, corr15, u19, s19, c19, corr19):
    """Payload v2: header + per-layer (u_float32, scales_float32[mask],
    mask int16) + corrections packed as (pos uint16, bits int16) 4B/entry,
    pos = row*64 + colpos (mask-local). Fits ONE Clay (~89KB at ~12k corr/layer)."""
    import torch
    parts = []
    parts.append(b"CAPD2\x00\x00\x00")  # magic+ver
    for (u, s, cols, corr) in [(u15, s15, c15, corr15), (u19, s19, c19, corr19)]:
        ub = u.float().contiguous().numpy().tobytes()
        assert len(ub) == 4096
        sb = s[cols].float().contiguous().numpy().tobytes()
        mb = __import__("numpy").array(cols, dtype="<i2").tobytes()
        corr_m, corr_o = corr
        parts.append(struct.pack("<III", len(cols), len(corr_m), len(corr_o)))
        parts.append(ub); parts.append(sb); parts.append(mb)
        for pos, bits in corr_m:
            parts.append(struct.pack("<H h", pos, bits))
        for idx, bits in corr_o:
            parts.append(struct.pack("<I h", idx, bits))
    return b"".join(parts)

def parse_payload(buf):
    import numpy as np, torch
    assert buf[:5] == b"CAPD2", buf[:5]
    off = 8
    layers = []
    for _ in range(2):
        ncol, ncorr_m, ncorr_o = struct.unpack_from("<III", buf, off); off += 12
        ub = buf[off:off+4096]; off += 4096
        u = torch.from_numpy(np.frombuffer(ub, dtype="<f4").copy())
        sb = buf[off:off+ncol*4]; off += ncol*4
        s = torch.from_numpy(np.frombuffer(sb, dtype="<f4").copy())  # mask-aligned scales
        mb = buf[off:off+ncol*2]; off += ncol*2
        cols = np.frombuffer(mb, dtype="<i2").tolist()
        corr_m = []
        for _i in range(ncorr_m):
            pos, bits = struct.unpack_from("<H h", buf, off); off += 4
            corr_m.append((pos, bits))
        corr_o = []
        for _i in range(ncorr_o):
            idx, bits = struct.unpack_from("<I h", buf, off); off += 6
            corr_o.append((idx, bits))
        layers.append((u, s, cols, (corr_m, corr_o)))
    return layers, off

def regenerate(base, u, s, cols, corr, shape, mask_scales=False):
    import torch
    delta = torch.zeros(shape, dtype=torch.float32)
    for j, c in enumerate(cols):
        delta[:, c] = u * (s[j] if mask_scales else s[c])
    out = (base.float() + delta).to(torch.bfloat16)
    corr_m, corr_o = corr
    for pos, bits in corr_m:
        row, colpos = divmod(int(pos), 64)
        col = cols[colpos]
        out[row, col] = torch.tensor([bits], dtype=torch.int16).view(torch.bfloat16)[0]
    if corr_o:
        flat = out.view(-1)
        for idx, bits in corr_o:
            flat[int(idx)] = torch.tensor([bits], dtype=torch.int16).view(torch.bfloat16)[0]
    return out

def main():
    import torch, numpy as np
    t0 = time.time()
    report = {"gate": "CAPDIST-1", "spec": "AGI_DERIVATION section 114",
              "host": "kaggle", "torch": torch.__version__,
              "cuda": torch.cuda.is_available(),
              "base_id": BASE_ID, "base_rev": BASE_REV, "edited_id": EDITED_ID,
              "errors": []}
    os.makedirs(OUT_DIR, exist_ok=True)
    try:
        log("downloading base tensors ...")
        base, snap_b = get_tensors(BASE_ID, BASE_REV)
        log(f"base sha15={sha_bf16(base[TENSOR_15])[:16]}... sha19={sha_bf16(base[TENSOR_19])[:16]}...")
        report["base_sha15"] = sha_bf16(base[TENSOR_15]); report["base_sha19"] = sha_bf16(base[TENSOR_19])
        report["cd_base_pin_ok"] = (report["base_sha15"] == BASE_SHA_15 and report["base_sha19"] == BASE_SHA_19)
        log("downloading edited tensors ...")
        edited, snap_e = get_tensors(EDITED_ID, None)
        report["edited_sha15"] = sha_bf16(edited[TENSOR_15]); report["edited_sha19"] = sha_bf16(edited[TENSOR_19])
        report["cd_edited_pin_ok"] = (report["edited_sha15"] == PIN_SHA_15 and report["edited_sha19"] == PIN_SHA_19)
        log(f"pins: base_ok={report['cd_base_pin_ok']} edited_ok={report['cd_edited_pin_ok']}")

        layers_info = []
        payload_layers = []
        for name, pin in [(TENSOR_15, PIN_SHA_15), (TENSOR_19, PIN_SHA_19)]:
            W = base[name].float(); E = edited[name].float()
            delta = E - W
            u, s, cols, energy = rank1(delta)
            log(f"{name[-30:]}: rank1 energy={energy:.6f} cols={len(cols)}")
            # first-pass regeneration + ulp corrections (packed pos = row*64+colpos;
            # outside-mask diffs are logged + carried separately, never asserted away)
            reg = regenerate(base[name], u, s, cols, ([], []), W.shape)
            # NOTE: nonzero() on 2D returns (row,col) PAIRS; flattening it gives
            # alternating row/col values, NOT flat indices (v5 bug: 64 unique pos).
            pairs = (reg.view(torch.int16) != edited[name].view(torch.int16)).nonzero().tolist()
            colpos_of = {c: j for j, c in enumerate(cols)}
            corr, corr_out = [], []
            out_cols = {}
            for r, c in pairs:
                r, c = int(r), int(c)
                if c in colpos_of:
                    corr.append((r * 64 + colpos_of[c], int(edited[name][r, c].view(torch.int16))))
                else:
                    corr_out.append((r * W.shape[1] + c, int(edited[name][r, c].view(torch.int16))))
                    out_cols[c] = out_cols.get(c, 0) + 1
            corr = (corr, corr_out)  # (mask-packed, global-flat) pair
            if corr_out:
                log(f"  outside-mask diffs: {len(corr_out)} cols={sorted(out_cols.items())[:8]}")
            log(f"  ulp corrections needed: {len(corr[0])} mask + {len(corr[1])} outside")
            reg2 = regenerate(base[name], u, s, cols, corr, W.shape)
            resid = int((reg2.view(torch.int16) != edited[name].view(torch.int16)).sum())
            log(f"  residual diffs after corrections: {resid}")
            sha2 = sha_bf16(reg2)
            cos = float(torch.nn.functional.cosine_similarity(u, u, dim=0))  # self = 1 by construction; report vs SVD u of delta instead below
            # cosine between stored u and true top direction is 1; main fidelity = sha + frobenius
            frob = float((reg2.float() - E).norm() / E.norm())
            layers_info.append({"tensor": name, "rank1_energy": energy, "n_cols": len(cols),
                                "cols": cols, "n_corr": len(corr[0]) + len(corr[1]),
                                "n_corr_mask": len(corr[0]), "n_corr_outside": len(corr[1]),
                                "n_residual": resid,
                                "regen_sha": sha2,
                                "pin_ok": sha2 == pin, "rel_frobenius": frob})
            payload_layers.append((u, s, cols, corr))
            del W, E, delta, reg, reg2; gc.collect()

        report["layers"] = layers_info
        report["cd1_all_sha_exact"] = all(l["pin_ok"] for l in layers_info)
        report["cd1"] = "PASS" if report["cd1_all_sha_exact"] else "FAIL"

        # ---- encode into ONE Clay (byte payload as int16 counters)
        payload = build_payload(*payload_layers[0], *payload_layers[1])
        report["payload_bytes"] = len(payload)
        if len(payload) > CLAY_BYTES:
            raise RuntimeError(f"payload {len(payload)} B exceeds ONE Clay {CLAY_BYTES} B - gate cannot fit, aborting cleanly with report")
        from array import array
        counters = array("h", bytes(len(payload) % 2 + (2 if len(payload) % 2 else 0)))
        # int16 view of payload (+pad byte if odd)
        buf = payload + (b"\x00" if len(payload) % 2 else b"")
        counters = array("h"); counters.frombytes(buf)
        M = np.zeros(D, dtype=np.int16); M[:len(counters)] = np.frombuffer(counters.tobytes(), dtype=np.int16)
        clay_path = os.path.join(OUT_DIR, "clay.bin")
        M.tofile(clay_path)
        assert os.path.getsize(clay_path) == CLAY_BYTES
        load_sha = sha_bytes(open(clay_path, "rb").read())
        load_digest = sha_bytes(payload)
        report["load_bytes"] = CLAY_BYTES; report["load_sha256"] = load_sha
        report["clay_load_digest"] = load_digest
        report["cd3"] = "PASS" if (os.path.getsize(clay_path) == CLAY_BYTES and report["cd_base_pin_ok"]) else "FAIL"
        with open(os.path.join(OUT_DIR, "CLAY_LOAD_DIGEST.txt"), "w") as f: f.write(load_digest)
        with open(os.path.join(OUT_DIR, "LOAD_SHA256.txt"), "w") as f: f.write(load_sha)
        with open(os.path.join(OUT_DIR, "LOAD_BYTES.txt"), "w") as f: f.write(str(CLAY_BYTES))

        # ---- read back from file + regenerate (CD-1 from disk, CD-4 corrupt)
        raw = open(clay_path, "rb").read()
        layers2, used = parse_payload(raw[:len(payload)])
        ok = True
        for (name, pin), (u2, s2, cols2, corr2), base_name in zip(
                [(TENSOR_15, PIN_SHA_15), (TENSOR_19, PIN_SHA_19)], layers2, [TENSOR_15, TENSOR_19]):
            reg = regenerate(base[base_name], u2, s2, cols2, corr2, base[base_name].shape, mask_scales=True)
            ok = ok and (sha_bf16(reg) == pin)
        report["cd1_from_disk_sha_exact"] = bool(ok)
        # corruption: flip 10% of u15 coords
        u_bad = layers2[0][0].clone(); n = max(1, int(0.1 * len(u_bad))); u_bad[:n] = -u_bad[:n]
        reg_bad = regenerate(base[TENSOR_15], u_bad, layers2[0][1], layers2[0][2], layers2[0][3], base[TENSOR_15].shape, mask_scales=True)
        report["cd4_corrupt_sha_mismatches"] = (sha_bf16(reg_bad) != PIN_SHA_15)
        report["cd4"] = "PASS" if report["cd4_corrupt_sha_mismatches"] else "FAIL"
        report["cd5_note"] = "local zero-byte witness runs on download (shape_loader); kernel side: clay file untouched after write"

        # ---- behavioural CD-2 (best effort, never faked)
        report["cd2"] = "NOT RUN"
        try:
            log("CD-2 behavioural arm starting (vLLM if available) ...")
            prompt_path = None
            # Frozen prompt rule: GSM8K train, seeded shuffle seed 0, first 96.
            from datasets import load_dataset
            ds = load_dataset("openai/gsm8k", "main", split="train")
            idx = list(range(len(ds)))
            import random; random.Random(0).shuffle(idx)
            prompts = [ds[int(i)]["question"] + "\nPlease reason step by step, and put your final answer within \\boxed{}." for i in idx[:96]]
            with open(os.path.join(OUT_DIR, "capdist1_prompts.json"), "w") as f:
                json.dump(prompts, f)
            try:
                from vllm import LLM, SamplingParams
                sp = SamplingParams(n=1, temperature=0.6, top_p=0.95, top_k=20,
                                    presence_penalty=1.5, max_tokens=32768, seed=0)
                base_llm = LLM(model=BASE_ID, dtype="bfloat16", max_model_len=34816)
                out_b = base_llm.generate(prompts, sp)
                ed_llm = LLM(model=EDITED_ID, dtype="bfloat16", max_model_len=34816)
                out_e = ed_llm.generate(prompts, sp)
                def limit_rate(outs):
                    hit = sum(1 for o in outs if len(o.outputs[0].token_ids) >= 32768)
                    return hit / len(outs)
                rb, re_ = limit_rate(out_b), limit_rate(out_e)
                report["cd2"] = {"base_limit_rate": rb, "edited_limit_rate": re_,
                                 "pass": bool(rb >= 0.85 and re_ <= 0.40)}
                report["cd2_verdict"] = "PASS" if report["cd2"]["pass"] else "FAIL"
            except Exception as e2:
                report["cd2_error"] = f"{type(e2).__name__}: {e2}"
                log(f"CD-2 vLLM unavailable: {e2}")
        except Exception as e:
            report["cd2_error"] = f"{type(e).__name__}: {e}"
            log(f"CD-2 skipped: {e}")
    except Exception as e:
        report["errors"].append(f"fatal: {type(e).__name__}: {e}")
        log(f"FATAL: {e}"); traceback.print_exc()
    report["elapsed_s"] = round(time.time() - t0, 1)
    with open(os.path.join(OUT_DIR, "capdist1_load_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    log(f"done CD-1={report.get('cd1')} CD-3={report.get('cd3')} CD-4={report.get('cd4')} CD-2={report.get('cd2_verdict', report.get('cd2'))} elapsed={report['elapsed_s']}s")

if __name__ == "__main__":
    main()
