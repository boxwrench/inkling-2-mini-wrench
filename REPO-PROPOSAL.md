# Repo hygiene proposal (2026-12-02)

**Addendum 2026-12-02 (owner decision):** a local `git init` has been done and `.gitignore`
written, with no commit and no remote. The "do not `git init` in this working folder as-is" line
below is superseded; the tracked set and its size are reported in `docs/notes/T31-NOTES.md`.

**Proposal only.** No deletions, no moves. Sizes are `du -sh` from 2026-12-02;
the project total is **103 GB**, of which about **101 GB is model weights**.

## Recommendation

Yes, make a clean public repo, but track only the **own set (about 16 MB)**: docs, scripts,
Loom cards, the generated `.loom` program libraries, the sampler patch, the kit, tests and the
benchmark scripts. Keep every weight, venv, cache and run output out with `.gitignore`. Do not
`git init` in this working folder as-is; copy the own set into a fresh directory first, because
this folder also holds other people's weights and nested upstream git repositories.

## What a clean repo would contain

| Path | Size | Why |
| --- | ---: | --- |
| `*.md` (README, PROVENANCE, ROOFLINE, ORDERS, notes) | ~0.5 MB | the docs and the measured evidence |
| `kit/` | 148 KB | the reusable workflow |
| `patches/` | 16 KB | the sampler patch |
| `tests/` | 12 KB | smoke test |
| `benchmarks/*.py`, `*.mjs`, `quality/` | 0.9 MB | speed, vision and scene harnesses |
| `bench-suite-local/` | 836 KB | localized runners, collector, checkers, guidance |
| `bench-suite/` | 604 KB | the upstream bench suite (or reference it instead) |
| `experiments/*.py`, `*.sh`, `build/loom-coder/*.json` | 0.5 MB | converters, launcher, cards, mapping |
| `experiments/build/loom-coder/program-rdna4*/` | 11.6 MB | the two generated program libraries |
| `tools/` except `pi-1.7.0/node_modules` | ~0.2 MB | pi install scaffolding |

Total **about 16 MB**. The 11.6 MB of generated `.loom` libraries can instead be regenerated from
the upstream vision package with `port_rdna4.py` + `patch_sampler.py`; if you prefer a smaller
repo, track `patches/loom-sampler.patch` and the regeneration commands and drop the libraries.

## What to exclude (`.gitignore`)

```gitignore
# model weights and BF16 source
*.gguf
*.safetensors
*.gguf.header
experiments/assets/ccore-bf16/
mmproj-*.gguf
draft/

# venvs, runtimes, builds, node
runtime/
experiments/assets/loom-base/venv/
experiments/build/llama-cpu/
experiments/build/llama-rocm/
tools/pi-1.7.0/node_modules/

# caches
.cache/
__pycache__/
*.pyc

# run outputs and scratch
benchmarks/results/
bench-runs/
harness-workspace/
*.log
```

`experiments/assets/headers/` (49 MB of GGUF headers) is a cache of the layout reference; exclude
it or regenerate it. `experiments/sources/` (490 MB) is vendored upstream: either reference it
(README + pinned revisions, which `PROVENANCE.md` already has) or add it as submodules; do not
vendor it as plain files in a first publish.

## Sizes

| Class | Size | Paths |
| --- | ---: | --- |
| Model weights | ~101 GB | `experiments/assets/ccore-bf16` 50 GB; `experiments/build/loom-coder/parameter` 33 GB (two GGUFs); `gguf` 17 GB; `mmproj-*.gguf` 613 MB; `draft` 481 MB |
| Runtimes, venvs, builds | ~2.0 GB | `runtime` 1.5 GB; `experiments/assets/loom-base` 111 MB; `experiments/build/llama-rocm` 266 MB; `pi-adapter` 52 MB; `headers` 49 MB; `llama-cpu` 50 MB |
| Vendored upstream sources | 490 MB | `experiments/sources/*` (llama.cpp 247 MB, loom-mainline-vision 18 MB, loom-r9700 7.3 MB, plus LoopCD leftovers 219 MB) |
| Run outputs | ~219 MB | `benchmarks/results` 102 MB; `bench-runs` 116 MB; `harness-workspace` 592 KB |
| Own set to track | ~16 MB | as above |

## What needs the owner's decision

1. **Licences.** `PROVENANCE.md` marks the pi adapter, DSH, the vision projector and the tokenizer
   as "not stated locally". Decide whether to publish, and under what licence, each part you did
   not write. The Coder flavour and the base model are Apache-2.0; hrx-loom is Apache-2.0 WITH
   LLVM-exception; llama.cpp and pi are MIT.
2. **The BF16 shards (`experiments/assets/ccore-bf16`, 50 GB).** Rebuildable from
   `ccore/Inkling-2-Mini-3D-Coder`. Publish a download script and a SHA-256 manifest (partly in
   `experiments/assets/checksums.json`) rather than the shards themselves.
3. **The exported GGUFs (33 GB).** The production and pi GGUFs are build artefacts. Publish the
   export recipe and the 744-tensor verification instead of the files, or host them separately
   under their own licence.
4. **Vendored sources.** Reference them by pinned revision (already in `PROVENANCE.md`) or add
   submodules. Remove the LoopCD leftovers (`omlx-v0.8.4`, `llama-modchip-v3.2.2`,
   `experiments/patches/inkling-loopcd.patch`) if they are not wanted in public.
5. **Measured run outputs (`benchmarks/results`, `bench-runs`, 219 MB).** Decide whether the raw
   runs are part of the public record or a separate artifact store. The notes and the ledger are
   the human-readable summary.
6. **Nested git repositories.** `experiments/sources/llama.cpp-b12887` and
   `experiments/sources/loom-r9700` have their own `.git`. A clean repo must either remove them,
   submodule them, or de-git and vendor; `git init` here would not capture them correctly.
