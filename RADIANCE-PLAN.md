Historical (superseded by README.md, LOOM-LEDGER.md and ROOFLINE.md as of 2026-12-01).
# Radiance conversion plan for Inkling 2 Mini 3D Coder

Radiance looks viable for CCORE’s merged BF16 checkpoint. CCORE uses the `inkling2_loop` architecture, and its embedding and routed-expert tensor names match Radiance’s loader. The sampled gate/up and down tensors are BF16 with the expected shapes. Radiance already serves the base Inkling 2 Mini with vision on one R9700. The first milestone is reproducing that run on the spare card. [CCORE checkpoint](https://huggingface.co/ccore/Inkling-2-Mini-3D-Coder/tree/4f0da7ac82069f402dc4efe401c40374c288350a) · [Radiance Inkling loader](https://codeberg.org/StillDeadcode/radiance/src/branch/main/arch/inkling2/inkling2.cpp) · [Radiance base model](https://huggingface.co/StillDeadcode/inkling-2-mini-iq4r-v4)

## Effort and hardware

Budget **1–2 hours** for the Radiance build and spare-card text and vision check. A tuned CCORE build is **an afternoon or longer**, assuming the BF16 importer accepts the full checkpoint. Calibration and quantization have the widest timing uncertainty. Plan for a roughly 53 GB checkpoint download and a window with both cards available for BF16 validation and calibration.

CMake 3.28, Ninja, and ROCm 7.2 are already available on this machine. The older local Radiance checkout produced CPU compilation errors involving BMI2 and Clang’s backend. Build a current revision in an isolated directory and retain the build log for troubleshooting. [Radiance build prerequisites](https://codeberg.org/StillDeadcode/radiance#build-from-source) · [Older local build log](/ai/github/radiance-m2xfp/src/build-r4d-clang.log)

## Local baseline

The vision-enabled llama.cpp ROCm service uses CCORE `Q4_K_M`, the BF16 projector, two-token DSpark, one R9700, and a 64K context. It serves on `127.0.0.1:8093` via `run-rocm.sh` and `inkling-3d-coder.service`. The benchmarks below used a 32K context.

| Configuration | Decode | Time to first token |
|---|---:|---:|
| CCORE ROCm with DSpark | 71.1 tok/s | 1.17 s |
| CCORE ROCm without a drafter | 48.8 tok/s | 1.19 s |
| Paiton W3 without a drafter | 85.2 tok/s | 0.35 s |
| Paiton W3 with DFlash2 | 159.5 tok/s | 0.35 s |

These are single-request medians from three runs with 1,930 prompt tokens and 256 generated tokens. CCORE also reached 2,123 tok/s in the standalone 2K prefill benchmark. Both runtimes passed the color-image check. Paiton serves the base model in W3 and its fast profile uses relaxed draft acceptance. [Benchmark script](benchmarks/compare.py) · [Coder result](benchmarks/coder-rocm-dspark-depth2.json) · [Microbatch results](benchmarks/coder-rocm-microbatch.json) · [Paiton result](benchmarks/paiton-w3-v1.3.0.json)

## Radiance build and conversion

1. Build Radiance 2.3.0 or later for `gfx1201` and record the exact revision. Run the published 14.4 GiB IQ4R-V4 base model on the spare R9700 with one serving slot, 32K context, and a separate localhost port. Verify text and image responses and capture timings. Resolve any build or runtime issues with this model before downloading CCORE’s BF16 checkpoint. [Radiance build instructions](https://codeberg.org/StillDeadcode/radiance#build-from-source) · [Base model serving settings](https://huggingface.co/StillDeadcode/inkling-2-mini-iq4r-v4#serve)
2. Stage the pinned CCORE merged BF16 Safetensors, tokenizer, and model configuration. Convert them with `rad-convert` and `inkling2-mini-bf16.recipe`. Use a window when both R9700s can be freed for the roughly 53 GB BF16 container and its calibration workload. Check the converted tensor inventory and run a short deterministic text request before collecting calibration data. [Radiance BF16 recipe](https://codeberg.org/StillDeadcode/radiance/src/branch/main/data/recipes/inkling2-mini-bf16.recipe)
3. Collect calibration data from CCORE with a corpus that includes code and representative Three.js prompts. Run the `inkling2-mini-iq4r-v4.recipe` using those statistics. Add the BF16 vision tower from the same checkpoint with `rad-convert --add-vision`. Bring up the quantized model on one R9700 and measure it without a drafter, then test DFlash2 as a separate run. [Radiance IQ4R-V4 recipe](https://codeberg.org/StillDeadcode/radiance/src/branch/main/data/recipes/inkling2-mini-iq4r-v4.recipe)
4. Repeat the local timing benchmark and score a small set of complete Three.js scenes, including one prompted by a screenshot. Record prefill, decode, time to first token, peak VRAM, and whether the generated HTML renders and follows the prompt. Use the 71.1 tok/s ROCm run and its vision behavior as the CCORE comparison. The published Radiance speed figures use the base checkpoint on two R9700s. [Published Radiance benchmark](https://huggingface.co/StillDeadcode/inkling-2-mini-iq4r-v4#speed)

## Loom and LoopCD decision

Coder on Loom with DSpark is the fast option at `127.0.0.1:8094`. The short 32K comparison measured 109.3 tok/s against 71.1 tok/s on the existing Coder service. Loom also passed a 40K prompt with vision and a real DSH tool call. The original endpoint at `127.0.0.1:8093` is the fallback. Fixed LoopCD on llama.cpp remains an opt-in experiment. Defer adaptive tuning and combining LoopCD with Loom until a representative task shows a quality gap that warrants the work. [Experiment results](experiments/README.md#first-r9700-runs)

## Benchmark workflow

1. State the decision and the pass criteria first. Select the current configuration and one candidate.
2. Run one matched speed benchmark with the same prompt, settings, and output cap. Report decode and time to first token. Use three short repeats only when timing varies enough to affect the decision.
3. Run one representative task end to end. Score whether its output works and record wall time. For Three.js, open the generated scene and verify it renders. Use a short vision or tool probe only when the change could affect that capability.
4. Stop once the results support a decision. Add a test, preset, or port only when it answers a concrete question that can change the choice.

## Paiton option

A Paiton port needs a W3X export of CCORE’s routed experts and a launcher that loads CCORE’s merged attention weights. The native vision tower can be reused. [Paiton W3X format](https://huggingface.co/EliovpAI/Inkling-2-Mini-W3-INT3-Paiton-RDNA4) · [CCORE adapter](https://huggingface.co/ccore/Inkling-2-Mini-3D-Coder/tree/main/adapter)
