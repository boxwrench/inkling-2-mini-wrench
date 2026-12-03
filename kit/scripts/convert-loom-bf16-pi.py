# kit snapshot of experiments/convert-loom-bf16-pi.py (2026-12-02). Do not edit the copy; edit the original.
import argparse
import ctypes
import json
import re
import sys
from functools import partial
from pathlib import Path

import numpy as np
import torch
from safetensors import safe_open


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "sources/llama.cpp-b12887"
sys.path.insert(0, str(SOURCE))
sys.path.insert(0, str(SOURCE / "gguf-py"))
from conversion.inkling2 import Inkling2LoopModel, LazyTorchTensor
from convert_hf_to_gguf import main as convert
from gguf import GGMLQuantizationType, LazyChunkedTensor, quant_shape_to_byte_shape


DEFAULT_OUTPUT = ROOT / "build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-pi-NVFP4.gguf"
DEFAULT_ADAPTER = ROOT / "assets/pi-adapter"

PROJ_TO_GGUF = {
    "q_proj": "attn_q",
    "k_proj": "attn_k",
    "v_proj": "attn_v",
    "o_proj": "attn_output",
}

ADAPTER_KEY = re.compile(
    r"base_model\.model\.model\.language_model\.layers\.(\d+)\.self_attn\."
    r"(q_proj|k_proj|v_proj|o_proj)\.linear\.lora_([AB])\.weight"
)


def load_deltas(adapter_dir):
    config = json.loads((adapter_dir / "adapter_config.json").read_text())
    rank = config["r"]
    scale = config["lora_alpha"] / rank
    path = adapter_dir / "adapter_model.safetensors"
    grouped = {}
    with safe_open(str(path), "pt") as f:
        for name in f.keys():
            m = ADAPTER_KEY.fullmatch(name)
            if m is None:
                raise ValueError(f"Unexpected adapter tensor name: {name}")
            grouped.setdefault((int(m[1]), m[2]), {})[m[3]] = f.get_tensor(name).float()
    deltas = {}
    for (layer, proj), sides in grouped.items():
        if set(sides) != {"A", "B"}:
            raise ValueError(f"Incomplete adapter pair for layer {layer} {proj}: {sorted(sides)}")
        deltas[f"blk.{layer}.{PROJ_TO_GGUF[proj]}.weight"] = scale * (sides["B"] @ sides["A"])
    return deltas, scale, rank


def install_delta_patch(deltas, ratios):
    original = Inkling2LoopModel.modify_tensors

    def modify_tensors(self, data_torch, name, bid):
        for new_name, tensor in original(self, data_torch, name, bid):
            delta = deltas.get(new_name)
            if delta is not None:
                weight = LazyTorchTensor.to_eager(tensor).float()
                projection = new_name.split(".")[2]
                ratios.setdefault(projection, []).append(
                    float(torch.linalg.vector_norm(delta) / torch.linalg.vector_norm(weight))
                )
                tensor = weight + delta
            yield new_name, tensor

    Inkling2LoopModel.modify_tensors = modify_tensors


def quantize_expert(encode, load, expert, gate_up):
    weights = LazyTorchTensor.to_eager(load()[expert]).float().numpy()
    if gate_up:
        weights = np.concatenate((weights[0::2], weights[1::2]), axis=0)
    weights = np.ascontiguousarray(weights, dtype=np.float32)
    packed = np.empty(quant_shape_to_byte_shape(weights.shape, GGMLQuantizationType.NVFP4), dtype=np.uint8)
    encode(weights.ctypes.data, packed.ctypes.data, weights.size)
    return packed


def prepare_native_experts(model, profile, scales, encode):
    written = set()
    for name, load in model.model_tensors.items():
        if not name.endswith((".w13_weight", ".w2_weight")):
            continue
        gate_up = name.endswith(".w13_weight")
        source = name.replace(".w13_weight", ".gate_up_proj").replace(".w2_weight", ".down_proj")
        output = model.map_tensor_name(source, try_suffixes=())
        if profile.get(output + ".weight") != GGMLQuantizationType.NVFP4:
            continue
        width = scales[output + ".scale"]
        shape = tuple(load().shape)
        if len(shape) != 3 or shape[0] != width:
            raise ValueError(f"Unexpected expert tensor layout for {name}: {shape}")
        byte_shape = quant_shape_to_byte_shape(shape, GGMLQuantizationType.NVFP4)
        chunks = [partial(quantize_expert, encode, load, expert, gate_up) for expert in range(width)]
        # The C quantizer encodes raw BF16 values, so an outer multiplier of one preserves the represented values.
        model._native_experts[name] = (LazyChunkedTensor(chunks, byte_shape, np.uint8), np.ones(width, dtype=np.float32))
        written.add(output + ".scale")
    if written != scales.keys():
        raise ValueError(f"Missing or unexpected expert scales: {sorted(written ^ scales.keys())}")
    model._is_nvfp4 = True


def main():
    parser = argparse.ArgumentParser(description="Export Coder with the pi LoRA merged into the language-model attention weights")
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path, nargs="?", default=DEFAULT_OUTPUT)
    parser.add_argument("tensor_types", type=Path)
    parser.add_argument("scales", type=Path)
    parser.add_argument("--adapter", type=Path, default=DEFAULT_ADAPTER)
    parser.add_argument("--ratios-out", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    profile = {name: GGMLQuantizationType[kind] for name, kind in json.loads(args.tensor_types.read_text()).items()}
    scales = json.loads(args.scales.read_text())
    if len(profile) != 704 or len(scales) != 40 or set(scales.values()) != {128}:
        raise ValueError("Expected the Inkling Loom layout with 704 weights and 40 outer scales of width 128")

    deltas, lora_scale, lora_rank = load_deltas(args.adapter)
    ratios = {}
    install_delta_patch(deltas, ratios)

    ggml = ctypes.CDLL(str(ROOT / "build/llama-cpu/bin/libggml-base.so"))
    encode = ggml.quantize_row_nvfp4_ref
    encode.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64]
    encode.restype = None
    dequant_model = Inkling2LoopModel.dequant_model

    def prepare_with_native_experts(model):
        dequant_model(model)
        prepare_native_experts(model, profile, scales, encode)

    def force_profile_type(_model, _source_name, output_name, _block, _dimensions):
        return profile[output_name]

    Inkling2LoopModel.dequant_model = prepare_with_native_experts
    Inkling2LoopModel.tensor_force_quant = force_profile_type
    sys.argv = [str(SOURCE / "convert_hf_to_gguf.py"), str(args.checkpoint), "--outtype", "bf16", "--outfile", str(args.output)]
    if args.dry_run:
        sys.argv.append("--dry-run")
    convert()

    summary = {
        "adapter": str(args.adapter),
        "lora_rank": lora_rank,
        "lora_scale": lora_scale,
        "merged_tensors": len(deltas),
        "mean_delta_over_weight_norm": {
            projection: float(np.mean(values)) for projection, values in sorted(ratios.items())
        },
        "layers_per_projection": {projection: len(values) for projection, values in sorted(ratios.items())},
    }
    print(json.dumps(summary, indent=2))
    if args.ratios_out:
        args.ratios_out.write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
