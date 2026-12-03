# NOTICE

This notice accompanies the public release. It is not legal advice. Where a licence is not
written in a local file it says **not stated locally**; nothing here is guessed. The upstream
provenance table with the evidence for each line is [`PROVENANCE.md`](../PROVENANCE.md).

## Names and credit

The workflow is **Wrench: a custom-build workflow for Inkling 2 Mini**. The owner's build is
**Inkling 2 Mini Wrenched**.

Unofficial build. Based on Inkling 2 Mini by Thinking Machines Lab, the CCORE Inkling 2 Mini 3D
Coder fine-tune and the harness-hub pi adapter. Not affiliated with or endorsed by Thinking
Machines Lab, AMD or CCORE.

Credit: **CCORE** (the Inkling 2 Mini 3D Coder is their independent fine-tune, not ours),
**harness-hub** (the pi adapter) and **intuit** (the DSpark drafter). "hrx-loom" and "Loom" are
used only descriptively for AMD's runtime, never inside our own names.

## Attribution we must keep

Apache-2.0 (with or without the LLVM exception) requires us to keep the copyright and licence
notices of the parts we redistribute or derive from.

| Part | Licence (local evidence) | What we must keep |
| --- | --- | --- |
| AMD Loom (`hrx-loom`), the runtime that serves `.loom` programs | Apache-2.0 WITH LLVM-exception (`experiments/assets/loom-base/venv/lib/python3.12/site-packages/hrx_loom-0.2.0.dist-info/METADATA`; `experiments/sources/loom-r9700/NOTICE`) | the hrx-loom / ROCm copyright and licence notice, and the LLVM exception text |
| `loom-fun/unsloth-Inkling-2-Mini-loom` (base Inkling Loom package) | Apache-2.0 (`experiments/sources/loom-r9700/NOTICE`) | its copyright and licence notice |
| `Yanuk-K/Inkling-2-Mini-Abliterated-UD-Q4_K_XL-loom` (24-layer vision + DSpark reference) | Apache-2.0 (`experiments/sources/loom-mainline-vision/README.md` frontmatter) | its copyright and licence notice |
| Inkling 2 Mini base model (`thinkingmachines/Inkling-2-Mini`) | Apache-2.0 (`experiments/assets/ccore-bf16/README.md`: "derived from the base under Apache 2.0") | the Inkling 2 Mini licence notice |
| CCORE 3D Coder (`ccore/Inkling-2-Mini-3D-Coder`), an independent fine-tune of Inkling 2 Mini | Apache-2.0 (`experiments/assets/ccore-bf16/README.md` frontmatter); the training datasets `ccore/ThreeJS-3D-Scenes` and `ccore/ThreeJS-3D-Scenes-v2` are stated as MIT in the same README | the CCORE licence notice and the dataset names |
| pi LoRA adapter (`harness-hub/Inkling-2-Mini-pi-adapted`, r=32, alpha=64) | **not stated locally** (`adapter_config.json` has no licence field) | the owner must obtain the licence before redistribution |
| DSpark drafter | **not stated locally**. The task names `intuit/Inkling-2-Mini-dspark`; the local files name only the file `dspark-Inkling-2-Mini-Q8_0.gguf` and give its origin as `unsloth/Inkling-2-Mini-GGUF` (`experiments/sources/loom-mainline-vision/README.md`) | the owner must confirm the repository and its licence |
| DeepSeek Harness (`dsh`) | **not stated locally** | the owner must obtain the licence |
| llama.cpp (`b12887`, used by the exporter) | MIT (`experiments/sources/llama.cpp-b12887/LICENSE`) | its copyright and licence notice |
| pi coding agent (`@earendil-works/pi-coding-agent@1.7.0`) | MIT (`tools/pi-1.7.0/node_modules/@earendil-works/pi-coding-agent/package.json`) | its copyright and licence notice |

## Modified files

These are the files this project changed or wrote, and what they derive from:

| File | Derives from | Change |
| --- | --- | --- |
| `experiments/build/loom-coder/program-rdna4/llm.loom` | `experiments/sources/loom-mainline-vision/program/llm.loom` (Apache-2.0) | RDNA4 (gfx12) attention kernels and per-target dispatch, made by `experiments/sources/loom-r9700/tools/port_rdna4.py` |
| `experiments/build/loom-coder/program-rdna4-sampler/llm.loom` | the file above | `g_head_select` top-k chunk pre-selection, made by `experiments/sources/loom-r9700/tools/patch_sampler.py`; the complete diff is `patches/loom-sampler.patch` |
| `experiments/build/loom-coder/model-rdna4-markers*.json` | our cards | bind the program, GGUF, drafter, projector and tokenizer; R9700-specific |
| `experiments/convert-loom-bf16.py`, `experiments/convert-loom-bf16-pi.py` | ours | export merged BF16 to the Loom NVFP4 GGUF; the `-pi` variant merges the adapter |
| `kit/`, `benchmarks/compare.py`, `benchmarks/quality.py`, `bench-suite-local/`, `tests/smoke.sh` | ours | workflow, bench and tests |
| `kit/scripts/*` | verbatim copies of the project scripts | header comment naming the original; no logic change |

The 0.3.0 base package under `runtime/loom-r9700` is a fetched reference (MIT card). It is not
modified and is not part of the served workflow; it is only evidence for the gfx1151 target.

## Model card notices to carry

The CCORE 3D Coder card (`experiments/assets/ccore-bf16/README.md`) gives the system prompt the
model was trained with. Keep it with any distribution of the model or the cards:

```text
Use only the Three.js core ES module from https://cdnjs.cloudflare.com/ajax/libs/three.js/0.160.0/three.module.min.js. Do not import addons or legacy examples/js paths; implement any camera controls directly inside the HTML.
```

The card also says: "Save the generated HTML as `index.html` and open it in a browser." The card
names its training datasets (`ccore/ThreeJS-3D-Scenes`, `ccore/ThreeJS-3D-Scenes-v2`) and states
the weights are derived from the base under Apache 2.0.

## Not read locally

- The Inkling 2 Mini card links a Thinking Machines acceptable-use policy. **It has not been read
  locally** and may restrict how the model or its outputs are used. The owner should read it before
  any publication or public hosting.
- The licences marked **not stated locally** above (the pi adapter, DSH, the drafter repository)
  must be confirmed by the owner before redistribution.

## Suggested notice text (draft)

```
This package builds on AMD Loom (hrx-loom, Apache-2.0 WITH LLVM exception) and the Inkling 2 Mini
family. The Loom programs derive from loom-fun/unsloth-Inkling-2-Mini-loom (Apache-2.0) and the
Yanuk-K Inkling 2 Mini vision port (Apache-2.0). The served model is ccore/Inkling-2-Mini-3D-Coder
(Apache-2.0), an independent fine-tune of thinkingmachines/Inkling-2-Mini (Apache-2.0), with the
pi adapter harness-hub/Inkling-2-Mini-pi-adapted and the DSpark drafter. llama.cpp (MIT) and the pi
coding agent (MIT) are used by the tooling. See PROVENANCE.md for the evidence and NOTICE-draft.md
for the parts whose licence is not stated locally.
```


## Licence of this repository

Code and scripts: Apache-2.0 (`LICENSE`). Documentation, notes, ledgers and measured results:
CC BY 4.0 (`LICENSE-docs`). This repository does not contain model weights, GGUF files, the pi
adapter, the drafter or compiled Loom programs; obtain those from their own authors under their own
licences. Third-party licences stated above apply to those parts. Where a licence is marked "not
stated locally", it was not confirmed here: check before redistributing that part.
Model outputs shown in the results page are subject to the base model's acceptable-use policy.
