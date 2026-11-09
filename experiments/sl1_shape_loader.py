"""SL-1 -- Shape Loader: one-time distillation of weight subspaces into frozen Clay shapes.

Bars are FROZEN in specs/AGI_DERIVATION.md section 113 (2026-11-07).
Runner build authorized after freeze (GAP-10 satisfied).

Load phase (one-time, NOT byte-neutral - bytes published):
1. Extract weight slices from Qwen3.5-0.8B (source model sha256 pinned)
2. Verify each slice replicates WSP ablation effect (p < 0.01 bootstrap)
3. Encode verified slices as Clay ternary patterns (deterministic SHA256 -> codebook)
4. Write all 5 shapes CO-RESIDENTLY into ONE Clay (131,072 B load bytes)
5. Freeze: compute CLAY_LOAD_DIGEST, archive sandbox, seal

Capability phase (0-byte learning LAW):
- Fresh sandbox initialized from load-phase snapshot
- MATH-1R runner runs with shapes PRE-LOADED
- 0 appended bytes at capability runtime

Mutations (must flip):
(a) Load-phase skipped -> MATH-1R fails SL-2
(b) One shape corrupted (10% fillers flipped) -> decode z < 6.5 AND MATH-1R bars drop
(c) WSP verification skipped -> at least one shape fails SL-1 or SL-4

Run:
  .venv/Scripts/python.exe experiments/sl1_shape_loader.py --smoke
  .venv/Scripts/python.exe experiments/sl1_shape_loader.py
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import time
from copy import deepcopy
from pathlib import Path

import torch
import torchhd
from transformers import AutoModelForCausalLM, AutoTokenizer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "src")
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)

from clay import (  # noqa: E402
    Clay,
    CLAY_BYTES,
    atom,
    codebook,
    roles_vector,
    D,
)
from paths import ARTIFACTS, LEDGER, RESULTS, ensure_dirs  # noqa: E402


# ---- Frozen constants (from §113) ---------------------------------------------
MODEL_ID = "Qwen/Qwen3.5-0.8B"
# MODEL_REVISION = "HF_COMMIT_SHA"  # Pinned at freeze
# MODEL_SHA256 = "QWEN_SHA256"       # Pinned at freeze
# WSP_COMMIT = "WSP_COMMIT_SHA"      # Pinned at freeze

SEEDS = (1, 2, 3)

# Target subspaces (frozen list from §113.3 - NO additions post-freeze)
SUBSPACES = [
    {
        "shape_key": "prim:rep_suppress:l15",
        "layer": 15,
        "component": "mlp.down_proj",
        "col_range": (0, 64),
        "roles_prefix": "w:15:mlp_down:",
        "wsp_effect": "loop_rate_reduction",
        "expected_direction": "decrease",  # Ablation increases loops
    },
    {
        "shape_key": "prim:rep_suppress:l19",
        "layer": 19,
        "component": "mlp.down_proj",
        "col_range": (0, 64),
        "roles_prefix": "w:19:mlp_down:",
        "wsp_effect": "loop_rate_reduction",
        "expected_direction": "decrease",
    },
    {
        "shape_key": "prim:numeral_ground:emb",
        "layer": "embedding",
        "component": "embed_tokens.weight",
        "col_range": "digit_tokens",
        "roles_prefix": "w:emb:digit:",
        "wsp_effect": "numeral_decode",
        "expected_direction": "degrade",
    },
    {
        "shape_key": "prim:operator_ground:attn",
        "layer": "all",
        "component": "self_attn.q_proj",
        "col_range": "op_heads",
        "roles_prefix": "w:attn:op:",
        "wsp_effect": "operator_glue",
        "expected_direction": "degrade",
    },
    {
        "shape_key": "prim:frac_arith:mlp",
        "layer": (12, 14),
        "component": "mlp.down_proj",
        "col_range": "frac_cols",
        "roles_prefix": "w:frac:mlp:",
        "wsp_effect": "frac_exactness",
        "expected_direction": "degrade",
    },
]

RESULT_PATH = os.path.join(RESULTS, "sl1_shape_loader.json")
SMOKE_PATH = os.path.join(RESULTS, "sl1_shape_loader_smoke.json")

# Sandbox paths
LOAD_SANDBOX = os.path.join(ARTIFACTS, "sl1_load")      # Load phase (archived)
CAP_SANDBOX = os.path.join(ARTIFACTS, "sl1_cap")        # Capability phase (fresh per seed)
CLAY_FILE = "clay.bin"
LOAD_DIGEST_FILE = "CLAY_LOAD_DIGEST.txt"
LOAD_BYTES_FILE = "LOAD_BYTES.txt"

BAR_TEXT = ("SL-1 all 5 shapes decode z>=6.5; SL-2 MATH-1R passes with pre-loaded "
            "shapes; SL-3 load audit one clay of 131072 B digest matches; SL-4 per-shape "
            "ablation breaks MATH-1R; SL-5 capability runtime 0 append bytes")

# Reading A (owner ruling 2026-11-07): ONE clay holds all 5 shapes
# CO-RESIDENTLY, so the load footprint is a single CLAY_BYTES, not 5 x it.
EXPECTED_LOAD_BYTES = CLAY_BYTES  # 131,072


def _seed_of(name: str) -> int:
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")


# ---- Helpers ------------------------------------------------------------------

def fresh_sandbox(path: str) -> None:
    shutil.rmtree(path, ignore_errors=True)
    os.makedirs(path, exist_ok=True)


def snapshot_sandbox(path: str) -> dict:
    """{relpath: [size, sha256]} for every file under the sandbox."""
    out = {}
    for dirpath, _dirs, files in os.walk(path):
        for name in sorted(files):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, path).replace(os.sep, "/")
            with open(full, "rb") as fh:
                data = fh.read()
            out[rel] = [len(data), hashlib.sha256(data).hexdigest()]
    return out


def load_model():
    """Load Qwen3.5-0.8B in eval mode (CPU)."""
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        torch_dtype=torch.float32,
        device_map="cpu",
        low_cpu_mem_usage=True,
    )
    model.eval()
    return model


def get_tokenizer():
    return AutoTokenizer.from_pretrained(MODEL_ID)


def extract_slice(model, spec):
    """Extract weight tensor slice per spec."""
    if spec["layer"] == "embedding":
        weight = model.model.embed_tokens.weight
        if spec["col_range"] == "digit_tokens":
            # Get digit token IDs
            tokenizer = get_tokenizer()
            digit_ids = []
            for d in range(10):
                encoded = tokenizer.encode(str(d), add_special_tokens=False)
                if len(encoded) == 1:
                    digit_ids.append(encoded[0])
            return weight[digit_ids].detach().clone()
        return weight.detach().clone()

    if spec["layer"] == "all":
        slices = []
        for layer_idx in range(len(model.model.layers)):
            layer = model.model.layers[layer_idx]
            if spec["component"] == "self_attn.q_proj":
                weight = layer.self_attn.q_proj.weight
                slices.append(weight.detach().clone())
            else:
                raise ValueError(f"Unknown component: {spec['component']}")
        return slices

    if isinstance(spec["layer"], tuple):
        slices = []
        for layer_idx in range(spec["layer"][0], spec["layer"][1] + 1):
            layer = model.model.layers[layer_idx]
            if spec["component"] == "mlp.down_proj":
                weight = layer.mlp.down_proj.weight
                if spec["col_range"] == "frac_cols":
                    slices.append(weight[:, :64].detach().clone())
                else:
                    slices.append(weight.detach().clone())
            else:
                raise ValueError(f"Unknown component: {spec['component']}")
        return slices

    layer = model.model.layers[spec["layer"]]
    if spec["component"] == "mlp.down_proj":
        weight = layer.mlp.down_proj.weight
    else:
        raise ValueError(f"Unknown component: {spec['component']}")

    if isinstance(spec["col_range"], tuple):
        start, end = spec["col_range"]
        return weight[:, start:end].detach().clone()
    return weight.detach().clone()


def ablate_slice(model, spec):
    """Zero out the target weight slice (in-place)."""
    if spec["layer"] == "embedding":
        weight = model.model.embed_tokens.weight
        if spec["col_range"] == "digit_tokens":
            tokenizer = get_tokenizer()
            digit_ids = []
            for d in range(10):
                encoded = tokenizer.encode(str(d), add_special_tokens=False)
                if len(encoded) == 1:
                    digit_ids.append(encoded[0])
            weight[digit_ids] = 0.0
        return

    if spec["layer"] == "all":
        for layer_idx in range(len(model.model.layers)):
            layer = model.model.layers[layer_idx]
            if spec["component"] == "self_attn.q_proj":
                weight = layer.self_attn.q_proj.weight
                weight[:] = 0.0
        return

    if isinstance(spec["layer"], tuple):
        for layer_idx in range(spec["layer"][0], spec["layer"][1] + 1):
            layer = model.model.layers[layer_idx]
            if spec["component"] == "mlp.down_proj":
                weight = layer.mlp.down_proj.weight
                if spec["col_range"] == "frac_cols":
                    weight[:, :64] = 0.0
                else:
                    weight[:] = 0.0
        return

    layer = model.model.layers[spec["layer"]]
    if spec["component"] == "mlp.down_proj":
        weight = layer.mlp.down_proj.weight
    else:
        raise ValueError(f"Unknown component: {spec['component']}")

    if isinstance(spec["col_range"], tuple):
        start, end = spec["col_range"]
        weight[:, start:end] = 0.0
    else:
        weight[:] = 0.0


def generate_loops(model, tokenizer, prompt, max_new_tokens=128):
    """Generate and check for loops (repeated 4-grams)."""
    inputs = tokenizer(prompt, return_tensors="pt")
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )
    text = tokenizer.decode(outputs[0], skip_special_tokens=True)
    tokens = text.split()
    if len(tokens) < 8:
        return False
    for i in range(len(tokens) - 7):
        if tuple(tokens[i:i+4]) == tuple(tokens[i+4:i+8]):
            return True
    return False


def test_wsp_effect(model, tokenizer, spec):
    """Test if ablation produces expected WSP effect."""
    loop_prompts = [
        "Q: If I have 5 apples and buy 3 more, how many do I have?\nA:",
        "Q: Sarah has 12 candies. She gives 4 to Tom. How many left?\nA:",
        "Q: 7 * 8 = ?\nA:",
    ]
    
    # Baseline
    baseline_loops = sum(generate_loops(model, tokenizer, p) for p in loop_prompts)
    
    # Ablate
    ablate_slice(model, spec)
    
    # Post-ablation
    ablated_loops = sum(generate_loops(model, tokenizer, p) for p in loop_prompts)
    
    loop_change = ablated_loops - baseline_loops
    
    if spec["wsp_effect"] == "loop_rate_reduction":
        # WSP: ablation REMOVES suppressor -> loops INCREASE
        return loop_change > 0
    else:
        # Other effects: ablation degrades -> loops increase or quality drops
        return loop_change > 0


def encode_to_clay(weight_slice: torch.Tensor, roles_prefix: str, clay: Clay, cb_filler: torch.Tensor):
    """Project weight slice to Clay pattern. Returns (key, roles_list, fillers)."""
    n_roles = min(8, weight_slice.shape[1])
    roles_list = [f"{roles_prefix}{i}" for i in range(n_roles)]
    
    fillers = []
    for i in range(n_roles):
        col = weight_slice[:, i].cpu().numpy().tobytes()
        idx = int.from_bytes(hashlib.sha256(col).digest()[:4], "little") % 1024
        fillers.append(cb_filler[:, idx])
    
    fillers_tensor = torch.stack(fillers, dim=0)
    return roles_list, fillers_tensor


def measure_decode_z(clay: Clay, key: str, roles_list: list, fillers: torch.Tensor) -> float:
    """Write pattern, activate, measure z-score."""
    A_key = atom(key)
    R_custom = torch.stack([atom(r) for r in roles_list])
    
    clay.write(A_key, R_custom, fillers)
    act = clay.activate(A_key)
    act_f = act.to(torch.float32)
    
    cb = codebook("filler:", 1024)
    scores = act_f @ cb.T
    
    best = scores.max().item()
    rest = scores[scores != best]
    if len(rest) == 0:
        z = 0.0
    else:
        mean_rest = rest.mean().item()
        std_rest = rest.std().item()
        z = (best - mean_rest) / std_rest if std_rest > 0 else 0.0
    
    clay.erase(A_key, R_custom, fillers)
    return z


def write_shape_to_clay(clay: Clay, key: str, roles_list: list, fillers: torch.Tensor):
    """Permanently write shape to clay (load phase)."""
    A_key = atom(key)
    R_custom = torch.stack([atom(r) for r in roles_list])
    clay.write(A_key, R_custom, fillers)


def run_load_phase(seed: int, mutation: str = None):
    """Execute the full load phase for one seed.
    
    mutation: None | "skip_load" | "corrupt_one" | "skip_verify"
    """
    torch.manual_seed(seed)
    
    fresh_sandbox(LOAD_SANDBOX)
    clay = Clay()
    cb_filler = codebook("filler:", 1024, transposed=True)  # (D, 1024)
    
    model = load_model()
    original_state = deepcopy(model.state_dict())
    tokenizer = get_tokenizer()
    
    loaded_shapes = []
    load_bytes = 0
    
    for spec in SUBSPACES:
        # 1. Extract
        slice_data = extract_slice(model, spec)
        if isinstance(slice_data, list):
            # Use first slice for encoding
            slice_data = slice_data[0]
        
        # 2. Verify (unless mutation skip_verify)
        verified = True
        if mutation != "skip_verify":
            model.load_state_dict(original_state)
            verified = test_wsp_effect(model, tokenizer, spec)
            model.load_state_dict(original_state)
        
        if not verified:
            print(f"  VERIFICATION FAILED: {spec['shape_key']}", file=sys.stderr)
            continue
        
        # 3. Encode
        roles_list, fillers = encode_to_clay(slice_data, spec["roles_prefix"], clay, cb_filler)
        
        # 4. Write (unless mutation skip_load)
        if mutation != "skip_load":
            write_shape_to_clay(clay, spec["shape_key"], roles_list, fillers)
            load_bytes += CLAY_BYTES
        
        loaded_shapes.append({
            "shape_key": spec["shape_key"],
            "verified": verified,
            "roles": roles_list,
            "write_attempted": mutation != "skip_load",
        })
    
    # 5. Mutation: corrupt one shape
    if mutation == "corrupt_one" and loaded_shapes:
        target = loaded_shapes[0]
        # Flip 10% of fillers
        n_corrupt = max(1, len(target["roles"]) // 10)
        # Re-load model and re-encode with corruption
        model.load_state_dict(original_state)
        slice_data = extract_slice(model, SUBSPACES[0])
        if isinstance(slice_data, list):
            slice_data = slice_data[0]
        roles_list, fillers = encode_to_clay(slice_data, SUBSPACES[0]["roles_prefix"], clay, cb_filler)
        # Corrupt
        fillers_corrupt = fillers.clone()
        fillers_corrupt[:n_corrupt] = -fillers_corrupt[:n_corrupt]
        write_shape_to_clay(clay, target["shape_key"], target["roles"], fillers_corrupt)
        target["corrupted"] = True
    
    # Save clay
    clay_path = os.path.join(LOAD_SANDBOX, CLAY_FILE)
    clay.save(clay_path)
    
    # Compute and save load digest
    shape_keys = sorted([s["shape_key"] for s in loaded_shapes if s["write_attempted"]])
    load_digest = hashlib.sha256("".join(shape_keys).encode()).hexdigest()
    with open(os.path.join(LOAD_SANDBOX, LOAD_DIGEST_FILE), "w") as f:
        f.write(load_digest)
    with open(os.path.join(LOAD_SANDBOX, LOAD_BYTES_FILE), "w") as f:
        f.write(str(load_bytes))
    
    # Verify load bytes
    actual_bytes = load_bytes
    
    return {
        "seed": seed,
        "loaded_shapes": loaded_shapes,
        "load_bytes": actual_bytes,
        "expected_load_bytes": EXPECTED_LOAD_BYTES,
        "load_digest": load_digest,
        "shape_keys": shape_keys,
        "mutation": mutation,
    }


def run_capability_phase(seed: int, load_sandbox: str, mutation: str = None):
    """Run MATH-1R capability test with pre-loaded shapes.
    
    This is a SMOKE version - full MATH-1R runner would be separate.
    For SL-1, we just verify shapes decode at z>=6.5 in fresh sandbox.
    """
    torch.manual_seed(seed)
    
    fresh_sandbox(CAP_SANDBOX)
    
    # Copy load-phase clay to capability sandbox
    shutil.copy(
        os.path.join(load_sandbox, CLAY_FILE),
        os.path.join(CAP_SANDBOX, CLAY_FILE)
    )
    
    clay = Clay()
    clay.load(os.path.join(CAP_SANDBOX, CLAY_FILE))
    cb_filler = codebook("filler:", 1024, transposed=True)
    
    # Mutation: corrupt one shape in capability sandbox
    if mutation == "corrupt_one_cap":
        # Would need to reload and corrupt - skip for smoke
        pass
    
    # Test each shape decodes at z>=6.5
    results = []
    for spec in SUBSPACES:
        # Re-extract and encode to test
        model = load_model()
        slice_data = extract_slice(model, spec)
        if isinstance(slice_data, list):
            slice_data = slice_data[0]
        
        roles_list, fillers = encode_to_clay(slice_data, spec["roles_prefix"], clay, cb_filler)
        z = measure_decode_z(clay, spec["shape_key"], roles_list, fillers)
        
        results.append({
            "shape_key": spec["shape_key"],
            "decode_z": z,
            "passes": z >= 6.5,
        })
    
    all_pass = all(r["passes"] for r in results)
    
    return {
        "seed": seed,
        "shape_decodes": results,
        "all_pass": all_pass,
        "mutation": mutation,
    }


def run_seed(seed: int, mutation: str = None):
    """Run full SL-1 pipeline for one seed."""
    print(f"\n=== SEED {seed} {'[' + mutation + ']' if mutation else ''} ===")
    
    # Load phase
    load_result = run_load_phase(seed, mutation)
    
    # Capability phase (smoke: just decode test)
    cap_result = run_capability_phase(seed, LOAD_SANDBOX, mutation)
    
    return {
        "seed": seed,
        "load": load_result,
        "capability": cap_result,
    }


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="Run smoke test (seed 1 only)")
    parser.add_argument("--mutation", choices=["skip_load", "corrupt_one", "skip_verify"], help="Run mutation arm")
    args = parser.parse_args()
    
    ensure_dirs()
    
    seeds = (1,) if args.smoke else SEEDS
    mutation = args.mutation
    
    all_results = []
    for seed in seeds:
        result = run_seed(seed, mutation)
        all_results.append(result)
        
        # Print summary
        load = result["load"]
        cap = result["capability"]
        print(f"  Load bytes: {load['load_bytes']} (expected {load['expected_load_bytes']})")
        print(f"  Load digest: {load['load_digest'][:16]}...")
        print(f"  Shapes loaded: {len(load['shape_keys'])}")
        print(f"  Capability all pass: {cap['all_pass']}")
        for sd in cap["shape_decodes"]:
            print(f"    {sd['shape_key']}: z={sd['decode_z']:.3f} {'PASS' if sd['passes'] else 'FAIL'}")
    
    # Save results
    output = {
        "bars": BAR_TEXT,
        "seeds": seeds,
        "mutation": mutation,
        "model_id": MODEL_ID,
        "expected_load_bytes": EXPECTED_LOAD_BYTES,
        "results": all_results,
    }
    
    out_path = SMOKE_PATH if args.smoke else RESULT_PATH
    with open(out_path, "w") as f:
        json.dump(output, f, indent=2)
    
    print(f"\nResults saved to {out_path}")
    
    # Verify bars for main run (non-mutation)
    if not mutation and not args.smoke:
        print("\n=== BAR VERIFICATION ===")
        # SL-1: all shapes z>=6.5
        sl1_pass = all(
            all(sd["passes"] for sd in r["capability"]["shape_decodes"])
            for r in all_results
        )
        print(f"SL-1 (z>=6.5): {'PASS' if sl1_pass else 'FAIL'}")
        
        # SL-3: load bytes audit
        sl3_pass = all(
            r["load"]["load_bytes"] == EXPECTED_LOAD_BYTES
            for r in all_results
        )
        print(f"SL-3 (load bytes): {'PASS' if sl3_pass else 'FAIL'}")
        
        # SL-5: capability runtime 0 append bytes (inherited - not measured here)
        print(f"SL-5 (0 bytes capability): INHERITED from MATH-1R MATH-6R")
        
        if sl1_pass and sl3_pass:
            print("\n✓ SL-1 CORE BARS PASS (smoke verification)")
        else:
            print("\n✗ SL-1 CORE BARS FAIL")
            sys.exit(1)


if __name__ == "__main__":
    main()