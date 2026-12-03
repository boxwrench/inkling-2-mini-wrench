# kit snapshot of experiments/compare-gguf-layout.py (2026-12-02). Do not edit the copy; edit the original.
import argparse
import json
import sys
from collections import Counter
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent / "sources/llama.cpp-b12887/gguf-py"))
from gguf import GGMLQuantizationType, GGUFReader


class HeaderReader(GGUFReader):
    def _build_tensors(self, start_offs, fields):
        self.layout = {}
        for field in fields:
            _, name, _, dimensions, quantization, _ = field.parts
            self.layout[name.tobytes().decode()] = {
                "shape": dimensions.tolist(),
                "type": GGMLQuantizationType(int(quantization[0])).name,
            }


def describe(reader):
    arch = reader.get_field("general.architecture").contents()
    layer_key = reader.get_field(f"{arch}.block_count")
    return {
        "architecture": arch,
        "block_count": layer_key.contents() if layer_key else None,
        "tensors": len(reader.layout),
        "types": dict(Counter(tensor["type"] for tensor in reader.layout.values())),
    }


def main():
    parser = argparse.ArgumentParser(description="Compare GGUF headers without reading the weight payloads")
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--tensor-types-out", type=Path)
    parser.add_argument("--unit-scales-out", type=Path, help="Allow missing NVFP4 outer scales and write their required sizes")
    parser.add_argument("--require-identical", action="store_true", help="Fail unless names, shapes, and types match")
    args = parser.parse_args()

    reference = HeaderReader(args.reference)
    candidate = HeaderReader(args.candidate)
    shared = sorted(reference.layout.keys() & candidate.layout.keys())
    reference_summary = describe(reference)
    candidate_summary = describe(candidate)
    shape_mismatches = {
        name: [reference.layout[name]["shape"], candidate.layout[name]["shape"]]
        for name in shared if reference.layout[name]["shape"] != candidate.layout[name]["shape"]
    }
    missing = sorted(reference.layout.keys() - candidate.layout.keys())
    extra = sorted(candidate.layout.keys() - reference.layout.keys())
    types = Counter((reference.layout[name]["type"], candidate.layout[name]["type"]) for name in shared)
    report = {
        "reference": reference_summary,
        "candidate": candidate_summary,
        "shared_tensors": len(shared),
        "missing_in_candidate": missing,
        "extra_in_candidate": extra,
        "shape_mismatches": shape_mismatches,
        "reference_to_candidate_types": {f"{old} -> {new}": count for (old, new), count in sorted(types.items())},
    }
    print(json.dumps(report, indent=2))

    arch_matches = reference_summary["architecture"] == candidate_summary["architecture"]
    if args.require_identical and (not arch_matches or reference.layout != candidate.layout):
        raise SystemExit("GGUF tensor layouts differ")

    if args.tensor_types_out or args.unit_scales_out:
        unit_scales = {}
        if args.unit_scales_out:
            for name in missing:
                scale = reference.layout[name]
                weight_name = name.removesuffix(".scale") + ".weight"
                weight = reference.layout.get(weight_name)
                if (name.endswith((".ffn_down_exps.scale", ".ffn_gate_up_exps.scale"))
                        and weight_name in candidate.layout and weight and weight["type"] == "NVFP4"
                        and len(weight["shape"]) == 3 and scale == {"shape": weight["shape"][-1:], "type": "F32"}):
                    unit_scales[name] = scale["shape"][0]
        if not arch_matches or set(missing) - unit_scales.keys() or extra or shape_mismatches:
            raise SystemExit("Refusing to produce a quantization map for mismatched tensor layouts")
        if args.unit_scales_out:
            args.unit_scales_out.write_text(json.dumps(unit_scales, indent=2) + "\n")
        if args.tensor_types_out:
            overrides = {name: reference.layout[name]["type"] for name in shared}
            args.tensor_types_out.write_text(json.dumps(overrides, indent=2) + "\n")


if __name__ == "__main__":
    main()
