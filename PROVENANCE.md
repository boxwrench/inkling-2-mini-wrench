# Provenance

This folder is **not a fork**. It is a working directory that assembles several upstream packages,
one model flavour, one LoRA adapter and a set of local scripts and notes. A local git repository
was initialised on 2026-12-02 for tracking only; there are **no commits and no remote**. The only
nested git repositories are the vendored upstream sources under `experiments/sources/` (each
retains its own history and licence); they are excluded from the local tracking set.

Everything below is what the local files state. Where a licence is not written down locally it
says **not stated locally**; no licence is guessed.

## Names

The workflow is **Wrench: a custom-build workflow for Inkling 2 Mini**; the owner's build is
**Inkling 2 Mini Wrenched**.

Unofficial build. Based on Inkling 2 Mini by Thinking Machines Lab, the CCORE Inkling 2 Mini 3D
Coder fine-tune and the harness-hub pi adapter. Not affiliated with or endorsed by Thinking
Machines Lab, AMD or CCORE.

"hrx-loom" and "Loom" appear only as descriptive references to AMD's runtime, never inside our
own names. Credit: CCORE (the 3D Coder fine-tune), harness-hub (the pi adapter) and intuit (the
DSpark drafter).

## Upstream inputs

| Component | Version / revision | Where it came from | Licence (local evidence) |
| --- | --- | --- | --- |
| AMD Loom (`hrx-loom`), the runtime that serves `.loom` programs | **0.2.0** in `experiments/assets/loom-base/venv` (`hrx_loom-0.2.0.dist-info`); 0.3.0 also present in `runtime/loom-venv` | PyPI, project `ROCm/hrx-system` (`https://github.com/ROCm/hrx-system`) | Apache-2.0 WITH LLVM-exception (`experiments/sources/loom-r9700/NOTICE`) |
| Tuned R9700 Loom package (RDNA4 kernels, int8 KV, sampler rewrite, image input) | `AddisonJGambhir/loom-inkling2-mini-r9700` @ `72294fb07ed5d9efc818e08b132b69c8e74a8e77` | `experiments/sources/loom-r9700` (has `.git`) | Apache-2.0 (`LICENSE`); `NOTICE` lists upstream `loom-fun/unsloth-Inkling-2-Mini-loom` and the `Yanuk-K` vision port, both Apache-2.0 |
| Inkling 2 Mini Loom vision package (24-layer `inkling2_loop`, DFlash, vision) | `Yanuk-K/Inkling-2-Mini-Abliterated-UD-Q4_K_XL-loom` @ `c889a377bb9927a6ed43581308922fb6d5fd3d6c` | `experiments/sources/loom-mainline-vision` | Apache-2.0 (`README.md` frontmatter, `info.json`) |
| Upstream base Inkling Loom package, fetched reference | `unsloth/Inkling-2-Mini-GGUF` package, card `license: mit` | `runtime/loom-r9700` (loom-fetch output) | MIT (`runtime/loom-r9700/README.md` frontmatter) |
| llama.cpp (GGUF reader / NVFP4 CPU encoder used by the exporter) | `b12887`, revision `e89795bf78b5642f851d208c18e80de01eabbc3a` | `experiments/sources/llama.cpp-b12887` (has `.git`) | MIT (`LICENSE`) |
| pi coding agent | `@earendil-works/pi-coding-agent@1.7.0` | `tools/pi-1.7.0` (`npm install --prefix`) | MIT (`tools/pi-1.7.0/node_modules/@earendil-works/pi-coding-agent/package.json`) |
| DeepSeek Harness (`dsh`) | not pinned locally | installed globally, outside this folder | **not stated locally** |
| pi LoRA adapter | `harness-hub/Inkling-2-Mini-pi-adapted`, r=32, alpha=64 | `experiments/assets/pi-adapter` | **not stated locally** (`adapter_config.json` has no licence field) |
| Base model | `thinkingmachines/Inkling-2-Mini` | referenced by the Coder card | Apache-2.0 (`experiments/assets/ccore-bf16/README.md`: "derived from the base under Apache 2.0") |
| Model flavour actually served | `ccore/Inkling-2-Mini-3D-Coder` (merged BF16, 25 shards) | `experiments/assets/ccore-bf16` | Apache-2.0 (`README.md` frontmatter `license: apache-2.0`) |
| Unsloth Inkling GGUF (base package weights + DSpark drafter) | `unsloth/Inkling-2-Mini-GGUF` @ `ea0c79b2ecd73669e774c8519b79bfabfddbc027` | `experiments/assets/loom-base/model` | Apache-2.0 (`experiments/sources/loom-r9700/NOTICE`) |
| Vision projector | `mmproj-Inkling-2-Mini-BF16.gguf` (613 MB) | `ggml-org/Inkling-2-Mini-GGUF` per the Coder card; also `AtomicChat/Inkling-2-Mini-Uncensored-GGUF` per the vision package | **not stated locally** |
| Tokenizer | from the base GGUF | `experiments/sources/loom-mainline-vision/tokenizer.json`, symlinked into the card | **not stated locally** |

Not part of the workflow (LoopCD leftovers, kept only as reference):
`experiments/sources/omlx-v0.8.4` (Apache-2.0, `LICENSE`), `experiments/sources/llama-modchip-v3.2.2`
(licence in its `LICENSE`), `experiments/patches/inkling-loopcd.patch`.

## Ours

Written in this folder, not derived from an upstream repo:

| Path | What it is |
| --- | --- |
| `experiments/run-loom-coder.sh` | launcher: picks a card by `INKLING_LOOM_CONTEXT`, pins the device, memory, port |
| `experiments/build/loom-coder/model-rdna4-markers*.json` | Loom cards (32K / 64K / 128K / sampler / sampler-pi) |
| `experiments/build/loom-coder/program-rdna4/llm.loom` | RDNA4 (gfx12) attention port of the vision package's `llm.loom`, made by `experiments/sources/loom-r9700/tools/port_rdna4.py` |
| `experiments/build/loom-coder/program-rdna4-sampler/llm.loom` | the same library plus `patches/loom-sampler.patch` |
| `experiments/convert-loom-bf16.py` | exports merged BF16 to the 24-layer Loom NVFP4 GGUF (llama.cpp CPU NVFP4 encoder for the 40 routed-expert tensors) |
| `experiments/convert-loom-bf16-pi.py` | same exporter plus the pi LoRA merge (`scale * (B @ A)` on the 96 language-model attention tensors) |
| `experiments/export-coder.sh`, `experiments/check-assets.py`, `experiments/compare-gguf-layout.py` | export driver, asset/size+SHA check, 744-tensor layout verification |
| `patches/loom-sampler.patch` | the sampler change (see `patches/README.md`) |
| `bench-suite-local/` | localized bench runners, `collect.py`, `reasoning_proxy.py`, lighthouse/voxel checkers, guidance |
| `benchmarks/compare.py`, `benchmarks/quality.py`, `benchmarks/check-scene.mjs` | speed+vision harness, scene cases, Chrome render check |
| `tests/smoke.sh` | static + production smoke test |
| `kit/`, `PROVENANCE.md`, `REPO-PROPOSAL.md`, `README.md`, `ROOFLINE.md`, `T*-NOTES.md`, `LOOM-LEDGER.md`, `ORDERS.md` | workflow package, docs, measured results, task notes |

## The sampler patch

`patches/loom-sampler.patch` is the complete diff between the stock RDNA4 program library
(`program-rdna4/llm.loom`) and the served library (`program-rdna4-sampler/llm.loom`). One file
changes: `g_head_select`'s top-k. See `patches/README.md` for the one-line reason, the SHA-256
pair and a verified round-trip.

## Assumptions a user must check

- The workflow is validated on **one** Radeon AI PRO R9700 (gfx1201, RDNA4) with ROCm and
  hrx-loom 0.2.0. The RDNA4 attention port and the sampler patch are gfx12-specific; on another
  GPU the upstream package's own kernels are the starting point.
- The adapter was trained on `thinkingmachines/Inkling-2-Mini`, **not** on the 3D Coder flavour.
  The merge is shape-exact (96/96 tensors, `docs/notes/T13-NOTES.md`) but its usefulness on a fine-tune is
  an empirical question.
- Licences marked **not stated locally** must be checked by the user before redistribution.
