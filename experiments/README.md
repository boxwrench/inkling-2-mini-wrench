Historical (superseded by README.md, LOOM-LEDGER.md and ROOFLINE.md as of 2026-12-01).
# Coder on Loom and LoopCD experiment setup

Start inference after the DSH job completes and a card is free. Use a separate loopback endpoint and start at 32K context. The current Coder server has already established the one-R9700 Q4_K_M and DSpark baseline.

## Pinned inputs

| Input | Local path | Revision or version |
|---|---|---|
| Tuned single-R9700 Loom package | `sources/loom-r9700` | `72294fb07ed5d9efc818e08b132b69c8e74a8e77` |
| Loom runtime, base GGUF, DSpark, and BF16 projector | `assets/loom-base` | `hrx-loom 0.2.0`, Unsloth `ea0c79b2ecd73669e774c8519b79bfabfddbc027` |
| 24-layer Loom vision and DSpark reference, source only | `sources/loom-mainline-vision` | `c889a377bb9927a6ed43581308922fb6d5fd3d6c` |
| CCORE merged BF16, tokenizer, and model configuration | `assets/ccore-bf16` | `4f0da7ac82069f402dc4efe401c40374c288350a` |
| Source matching the current Coder release | `sources/llama.cpp-b12887` | `e89795bf78b5642f851d208c18e80de01eabbc3a` |
| oMLX LoopCD reference | `sources/omlx-v0.8.4` | `bc55984ab090682c2ea90876f5e64afe5cfd67a4` |
| C++ LoopCD reference | `sources/llama-modchip-v3.2.2` | `d310be5d18a9d2002934b0cdd1e5ffaa01c17a3d` |
| Current Coder GGUF, projector, and DSpark | `../gguf`, `../mmproj-Inkling-2-Mini-BF16.gguf`, `../draft/Mainline_Support` | Existing local Coder assets |

The 25 CCORE shards total 52.78 GB. The three Loom GGUFs total 18.67 GB. Their published sizes and SHA-256 values are in `assets/checksums.json`. The `inkling-experiment-assets.service` user unit waits for the current transfers, retries missing downloads if needed, and checks all 28 hashes. The `inkling-coder-loom-export.service` unit waits for that check before attempting the CPU conversion.

From the Coder model directory, check progress with:

```bash
python3 experiments/check-assets.py
journalctl --user -u inkling-experiment-assets.service -n 30 --no-pager
```

Detailed download and compiler logs are under `logs/`. The existing converter environment is `/ai/environments/comfyui-rocm10/bin/python`. The isolated llama.cpp server build uses `/opt/rocm` (7.2.1) for `gfx1201`. Run LoopCD off and on with that same binary and runtime to measure the decoding change. The existing deployed ROCm 10 binary remains the reference for today's service performance.

## Coder export for Loom

The tuned R9700 baseline uses the 48-visit `inkling2` GGUF layout. Use the separate 24-layer `inkling2_loop` vision and DSpark package for Coder. The mainline GGUF header matches all 704 Coder tensor names and shapes and requires 40 additional F32 outer-scale vectors, each with 128 entries. The vision package's GGUF header matches the mainline reference for all 744 tensor names, shapes, and types. The header comparisons, type map, and scale manifest are under `build/loom-mapping/`. [24-layer vision and DSpark reference](https://huggingface.co/Yanuk-K/Inkling-2-Mini-Abliterated-UD-Q4_K_XL-loom)

The exporter uses llama.cpp's CPU NVFP4 encoder for the 40 routed-expert weights and writes unit outer scales. It reorders the fused gate and up rows as the stock converter does. A sample of real Coder BF16 expert rows round-tripped through GGUF with 5.7–8.2% relative RMS weight error across eight sampled tensors. This verifies the packing on CPU. Full-model conversion, Loom compatibility on the R9700, and scene quality still need testing.

The Coder model card for the R9700 is `build/loom-coder/model-rdna4-markers.json`. It has one seat, 32K context, presets for DSpark off and on, and the local Coder BF16 projector. It uses the reference tokenizer, whose vocabulary, merges, and token IDs match CCORE. The five chat markers need to reach Loom's parser, so the reference tokenizer leaves them visible. The first test with CCORE's flags concatenated reasoning and answers and returned tool JSON as plain text. After the flag fix, the image prompt returned `Red, blue` and the tool prompt returned a structured `record_value` call. The DSpark binding uses the pinned drafter validated by the upstream Loom package. [Control-marker test](../benchmarks/results/loom-coder-control-markers.json)

The 24-layer reference needs the RDNA4 attention rewrite from `sources/loom-r9700/tools/port_rdna4.py`. The generated library is at `build/loom-coder/program-rdna4/llm.loom`. Run it with Loom 0.2.0 from `assets/loom-base/venv`; the original attention code failed RDNA4 compilation and the rewritten program registered and served on the R9700.

Use `run-loom-coder.sh` with `INKLING_LOOM_DEVICE` set to an explicit free GPU identifier from `assets/loom-base/venv/bin/amdf-info --format=json`. The default endpoint is `http://127.0.0.1:8094/v1` and the model ID is `inkling-2-mini-3d-coder-loom`. The launcher defaults to the validated 64K card. Set `INKLING_LOOM_CONTEXT=32k` for the throughput settings below. The `chat-no-draft` preset disables drafting for comparisons. For normal sampling on Loom use temperature 1.0, top-p 0.95, and top-k 20. [Tuned package sampling](https://github.com/AddisonJGambhir/loom-inkling2-mini-r9700/blob/72294fb07ed5d9efc818e08b132b69c8e74a8e77/bin/proxy.py)

The 64K service returned `LANTERN-37, red, blue` from a 40,307-token mixed text and image prompt in 13.88 seconds. `dsh-loom.yml` points DSH to the Loom endpoint with a 65,536-token context and 16,384-token reply budget. A headless DSH smoke test called its file-reading tool and returned the exact fixture content. For DSH Web, apply the Loom overlay after the existing `../dsh-inkling.yml` so the original compaction settings are available. [64K vision test](../benchmarks/results/loom-coder-64k-vision.json) · [DSH tool run](../benchmarks/results/loom-dsh-smoke.jsonl)

The export job runs a dry run first, writes to a temporary GGUF, then verifies all 744 tensor names, shapes, and types. It moves the GGUF into the model card's expected location only after that check passes. For a manual dry run:

```bash
python=/ai/environments/comfyui-rocm10/bin/python
"$python" experiments/convert-loom-bf16.py experiments/assets/ccore-bf16 \
  experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf \
  experiments/build/loom-mapping/mainline-types.json \
  experiments/build/loom-mapping/mainline-unit-scales.json --dry-run
```

## Comparisons

Use the existing 64K Coder Loom service as the reference for new changes. Run one matched throughput comparison and one end-to-end scene with `--case`. Add a short vision or tool check when the change can affect that capability. Stop once the data answers the decision in the [benchmark workflow](../RADIANCE-PLAN.md#benchmark-workflow).

For the quality run, provide an already running experiment endpoint. The runner defaults to temperature zero and reasoning effort `none`, sends the same three cases, saves the full responses and HTML, and checks the structure of the `save_scene` tool call without executing it. The output folder contains the pinned local Three.js r160 module for rendering.

```bash
python3 benchmarks/quality.py http://127.0.0.1:8094/v1 benchmarks/results/loom-cargo-pad --case cargo-pad
```

Use `benchmarks/check-scene.mjs` for a Chrome render check and `benchmarks/loopcd_compare.py` for greedy parity across separately captured server modes.

## First R9700 runs

The throughput runs used one request at a time, 32K context, 1,930 prompt tokens, and 256 generated tokens. Each figure is the median of three trials. Both models passed the red/blue vision check.

| Configuration | Decode | Time to first token |
|---|---:|---:|
| Base Inkling on Loom 0.2.0, DSpark depth 3 | 122.29 tok/s | 0.425 s |
| Coder Q4_K_M on packaged llama.cpp ROCm 10, DSpark depth 2 | 71.07 tok/s | 1.174 s |
| Coder Q4_K_M on the isolated llama.cpp ROCm 7.2 build, drafting off | 48.65 tok/s | 1.910 s |
| Coder NVFP4 on the isolated llama.cpp ROCm 7.2 build, drafting off | 52.27 tok/s | 1.868 s |
| Coder NVFP4 on Loom, drafting off | 90.57 tok/s | 0.416 s |
| Coder NVFP4 on Loom with the fixed chat markers, DSpark depth 1 | 109.28 tok/s | 0.414 s |
| Coder Q4_K_M with adaptive LoopCD, drafting off | 19.87 tok/s | 2.054 s |
| Coder Q4_K_M with adaptive LoopCD and DSpark depth 2 | 33.21 tok/s | 2.707 s |
| Coder Q4_K_M with fixed LoopCD, drafting off | 45.63 tok/s | 2.033 s |
| Coder Q4_K_M with fixed LoopCD and DSpark depth 2 | 52.93 tok/s | 2.800 s |

In the full quality suite, base Inkling on Loom and Coder on the running ROCm service each emitted complete HTML for the cargo pad and a valid `save_scene` tool call. Both failed to emit a full HTML document for the image-to-scene case at the 8,192-token output cap. Visual scoring is separate from the HTML and tool format checks. [Loom throughput](../benchmarks/results/loom-baseline-throughput.json) · [Loom scene cases](../benchmarks/results/loom-baseline-no-thinking/report.json) · [Coder scene cases](../benchmarks/results/coder-current-no-thinking/report.json)

The short greedy code response matched across LoopCD off, LoopCD on with drafting off, and LoopCD on with DSpark. The red/blue image probe passed. Fixed strength ran close to the drafting-off reference speed. The initial adaptive implementation incurred a much larger decode penalty. The adaptive optimization and combined Loom port are deferred. [Adaptive parity](../benchmarks/results/loopcd/parity.json) · [Fixed parity](../benchmarks/results/loopcd/fixed-parity.json) · [LoopCD source patch](patches/inkling-loopcd.patch)

Under the sampled scene settings, Loom completed the cargo pad in 57.4 s and the tool-generated beacon in 40.4 s. Its image-to-scene case completed in 90.8 s with the 16K reply budget. Fixed LoopCD with DSpark completed the same three cases in 87.5 s, 41.7 s, and 89.3 s respectively, each with an 8K reply budget. The generated HTML rendered in headless Chrome and both image-to-scene captures show the requested gantry, crate, and red/white/cyan markers. [Loom scenes](../benchmarks/results/loom-coder-dspark-final-quality/report.json) · [Loom image scene](../benchmarks/results/loom-coder-vision-16k/gantry-reference-preview.png) · [Fixed LoopCD scenes](../benchmarks/results/loopcd-fixed-dspark-sampled-quality/report.json)
