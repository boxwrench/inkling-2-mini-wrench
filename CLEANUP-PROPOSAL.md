# Cleanup proposal (2026-12-01)

**Nothing was deleted, moved or modified.** This survey was read-only. The only file created is this one. Project total measured: about 102 GB (`du -sh .`).

Sizes are from `du -sh`, rounded. Classes come from the owner's facts: KEEP, REBUILDABLE, LOOPCD (no longer needed), NEEDS DECISION, UNKNOWN.

## Inventory, sorted by size

| Path | Size | Class | Why | What would be lost / how to restore |
|---|---|---|---|---|
| experiments/assets/ccore-bf16 | 50 GB | REBUILDABLE | BF16 source for the NVFP4 exporter (25 safetensors shards) | Needed only if the NVFP4 export is redone. Re-download from huggingface `ccore/Inkling-2-Mini-3D-Coder`. |
| experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-pi-NVFP4.gguf | 17.6 GB | KEEP (candidate, untested) | Pi NVFP4 candidate | Not proposed for removal. |
| experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf | 17.6 GB | KEEP (production) | Production model | Not proposed for removal. |
| gguf/Inkling-2-Mini-3D-Coder-Q4_K_M.gguf | 17.5 GB | KEEP | DSH fallback | Not proposed for removal. |
| runtime/llama-b12887-rocm | 1.4 GB | KEEP | Fallback server | Not proposed for removal. |
| mmproj-Inkling-2-Mini-BF16.gguf | 613 MB | KEEP | Vision projector (also symlinked from loom-coder/parameter) | Deleting it breaks that symlink. |
| draft/Mainline_Support/ (dspark-Inkling-2-Mini-Q8_0.gguf_file) | 481 MB | KEEP | Draft model | Not proposed for removal. |
| experiments/build/llama-rocm | 266 MB | NEEDS DECISION | Isolated llama.cpp build. Name matches the owner's LoopCD rule, but the owner's facts do not confirm it is a LoopCD build. Its mtime (Dec 1 06:27) matches `inkling-loopcd.patch`. | Rebuildable from the kept `experiments/sources/llama.cpp-b12887`. Confirm before removing. |
| experiments/sources/llama.cpp-b12887 | 247 MB | KEEP | Still needed by `convert-loom-bf16.py` | Not proposed for removal. Note: its `.git/worktrees/loopcd` and `loopcd-fast-graph` worktrees are LoopCD leftovers. Remove only via `git worktree remove` if the owner wants. |
| experiments/sources/omlx-v0.8.4 | 208 MB | LOOPCD | Dropped LoopCD dependency | Not needed. Re-clonable if ever wanted. |
| experiments/assets/loom-base | 111 MB | KEEP | Loom runtime venv and base files | Not proposed for removal. |
| experiments/assets/pi-adapter | 52 MB | KEEP | Pi adapter | Not proposed for removal. |
| experiments/build/llama-cpu | 50 MB | NEEDS DECISION | Isolated llama.cpp build, same name-rule question as llama-rocm | Rebuildable from the kept source. Confirm before removing. |
| runtime/loom-venv | 54 MB | UNKNOWN | Not in the owner's facts (the KEEP venv is under assets/loom-base) | Do not act without owner input. |
| experiments/assets/headers | 49 MB | UNKNOWN | Not in the owner's facts | Do not act without owner input. |
| experiments/sources/loom-mainline-vision | 18 MB | UNKNOWN | Not in the owner's facts | Do not act without owner input. |
| experiments/sources/llama-modchip-v3.2.2 | 11 MB | LOOPCD | Dropped LoopCD (modchip) dependency | Not needed. |
| runtime/loom-r9700 | 14 MB | UNKNOWN | Not in the owner's facts | Do not act without owner input. |
| experiments/sources/loom-r9700 | 7.3 MB | UNKNOWN | Not in the owner's facts | Do not act without owner input. |
| benchmarks/ | 30 MB | KEEP | Benchmark results and scripts. Contains LoopCD result files (see owner list). | Not proposed for removal. |
| bench-runs/ | 20 MB | KEEP | Bench-run folders | Not proposed for removal. |
| experiments/logs/ (loopcd-*.log, 76 KB of 412 KB) | 76 KB | LOOPCD | LoopCD logs | Not needed. Non-LoopCD logs (about 336 KB) are UNKNOWN. |
| experiments/patches/inkling-loopcd.patch | 8 KB | LOOPCD | LoopCD patch | Not needed. |
| RADIANCE-PLAN.md | 6 KB | LOOPCD (superseded) | Superseded plan | Must keep its `## Benchmark workflow` section, since AGENTS.md links to it. Any cut would have to leave that section. |
| experiments/build/loom-mapping | 68 KB | UNKNOWN | Not in the owner's facts | Do not act without owner input. |
| bench-suite-local/ 720 KB, bench-suite/ 592 KB | 1.3 MB | KEEP | bench-* folders | Not proposed for removal. |
| .cache/ 56 KB, draft/.cache/ 28 KB | 84 KB | UNKNOWN | Hugging Face cache dirs | Do not act without owner input. |

Notes:
- `experiments/workers` does not exist. Nothing to reclaim there.
- No `*.incomplete` or `*.part` files were found in the project. Nothing to reclaim there.
- Symlinks in `experiments/build/loom-coder/parameter/` point to `assets/loom-base/model/parameter/dspark-*.gguf` and the top-level `mmproj` file. Do not delete those targets.

## Safe first (LoopCD-related, or stale partials)

Reclaimable: about **0.22 GB** (omlx 208 MB + modchip 11 MB + LoopCD logs 76 KB + patch 8 KB + RADIANCE-PLAN.md 6 KB). Stale partial downloads: **0 GB** (none found).

- experiments/sources/omlx-v0.8.4
- experiments/sources/llama-modchip-v3.2.2
- experiments/patches/inkling-loopcd.patch
- experiments/logs/loopcd-*.log
- RADIANCE-PLAN.md (remove everything except `## Benchmark workflow`, or keep it as-is if the owner prefers)

## Needs owner decision

Reclaimable if all approved: about **50.3 GB** (ccore-bf16 50 GB, llama-rocm 266 MB, llama-cpu 50 MB, LoopCD result files in benchmarks/results about 1.3 MB).

- experiments/assets/ccore-bf16 (50 GB, REBUILDABLE): only if the owner accepts a re-download if the NVFP4 export is ever redone.
- experiments/build/llama-rocm (266 MB) and experiments/build/llama-cpu (50 MB): confirm whether these are LoopCD builds.
- benchmarks/results/loopcd*, llama-rocm-loopcd-*.json, benchmarks/paiton-*.json, benchmarks/loopcd_compare.py: LoopCD results inside a KEEP folder. Archive or remove if the owner wants.
- UNKNOWN items (about 0.15 GB total, not counted above): runtime/loom-venv, runtime/loom-r9700, experiments/sources/loom-r9700, experiments/sources/loom-mainline-vision, experiments/assets/headers, experiments/build/loom-mapping, caches, non-LoopCD logs.

## Never delete

- gguf/Inkling-2-Mini-3D-Coder-Q4_K_M.gguf (DSH fallback)
- mmproj-Inkling-2-Mini-BF16.gguf
- draft/Mainline_Support/dspark-*.gguf
- experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf (production)
- experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-pi-NVFP4.gguf (candidate, untested)
- experiments/build/loom-coder/program-rdna4/, program-rdna4-sampler/, and model-rdna4-markers*.json
- experiments/assets/loom-base (Loom runtime venv and base files)
- experiments/assets/pi-adapter
- runtime/llama-b12887-rocm (fallback server)
- experiments/sources/llama.cpp-b12887 (still needed by convert-loom-bf16.py)
- benchmarks/ (except the LoopCD result files listed above) and bench-* folders
- RADIANCE-PLAN.md's `## Benchmark workflow` section
- ORDERS.md, LOOM-LEDGER.md, BENCH-PLAN.md, opencode.json (not touched by this survey)
