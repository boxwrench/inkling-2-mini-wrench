# T30 — Package the project as a reusable "custom Inkling on Loom" workflow

CPU only. No GPU use, no model loads, no service or GPU touched. `inkling-loom-coder.service`,
GPU 0, GPU 1 and port 8094 were only sent the small read-only requests listed under
"Verified" (the orders allow `tests/smoke.sh` quick mode and a read-only install check against
production). No `git init`, no downloads, no commits, and no project file was deleted; the only
removals were two scratch artifacts I created myself (a `kit/scripts/__pycache__` and a
mis-pathed scratch file in the project root). Scratch is under `benchmarks/results/loom-rt/T30/`.

## What was written

| File | What |
| --- | --- |
| `patches/loom-sampler.patch` | diff `program-rdna4/llm.loom` → `program-rdna4-sampler/llm.loom` (76 lines, one file) |
| `patches/README.md` | the patch's one-line reason, SHA-256 pair, apply/round-trip instructions |
| `PROVENANCE.md` | upstream vs ours, with licences as stated locally (unknown ones marked "not stated locally") |
| `kit/README.md` | the workflow as numbered steps 0-6 with the exact commands and what each produces |
| `kit/scripts/` | 10 verbatim script copies, each with a header naming the original; `kit/scripts/README.md` lists original SHA-256s |
| `kit/cards/` | the two 128K sampler cards and the 32K sampler card (byte-identical copies) |
| `kit/config/` | `dsh-loom.yml` overlay and the pi 1.7.0 `models.json` template |
| `kit/bench/check-install.sh` | quick install check; `--full` adds the lighthouse arm and the 8-check checker |
| `README.md` | revised: workflow framing at the top, "what we measured" table, "tested on" box, known limits (126 lines) |
| `REPO-PROPOSAL.md` | what a clean public repo would track (~16 MB) vs exclude, `.gitignore`, sizes, owner decisions |
| `T30-NOTES.md` | this file |

`kit/scripts/run_pi.sh` and `kit/scripts/check_lighthouse.py` are snapshots (2026-12-02 09:23)
of files T28/T29 may still be editing; their source SHA-256s are recorded in
`kit/scripts/README.md`. No file T28/T29 write was edited.

## Verified (commands and outputs)

- **Patch round-trip.** `cp -a program-rdna4 …/program-rdna4-sampler-test && patch -p1 <
  patches/loom-sampler.patch` reproduces `program-rdna4-sampler/llm.loom` byte for byte
  (`diff -q` clean, `PATCH_ROUNDTRIP_OK`). Scratch: `benchmarks/results/loom-rt/T30/patchtest/`.
- **Kit copies parse.** `bash -n` on all four shell copies; `python3 -m py_compile` on all Python
  copies; `json.load` on all four card/config JSON files. All pass.
- **DSH overlay copy validates.** `dsh --profile headless --patch kit/config/dsh-loom.yml
  --dump-config` exits 0 (`DSH_PATCH_OK`); `diff` against the original shows only the header line.
  The `--full` DSH patch substitution was also run and validated (`DSH_FULL_PATCH_OK`).
- **`check-install.sh` quick mode against production (read-only).** Output:
  ```
  PASS  server answers /v1/models (model inkling-2-mini-3d-coder-loom, context 131072)
  PASS  96+ token reply has visible content ({"chars": 367, "completion_tokens": 156})
  PASS  one tool call ({"calls": 1, "name": "get_fixture"})
  decode 108.89 tok/s (floor 100)   TTFT 0.435 s   vision: 'red, blue' (expected 'red, blue')
  PASS  decode >= 100 tok/s and vision red/blue
  REF   this R9700 production build: 109 tok/s, 0.414 s TTFT, 2K shape (E013)
  passed 4, failed 0
  ```
  Log: `benchmarks/results/loom-rt/T30/check-quick.log`; raw compare output in
  `benchmarks/results/loom-rt/T30/check-quick/`.
- **`tests/smoke.sh` quick mode against production (allowed, read-only).** `passed 22, failed 0,
  skipped 1` (the skip is the `--full` block). Log: `benchmarks/results/loom-rt/T30/smoke-quick.log`.
- **`--full` was not run.** The orders allow only quick mode against production; the `--full` arm
  (lighthouse through pi or DSH) is written and its patch/argument path is checked, but it has not
  been executed end to end.

## Assumed

- The kit is a guide plus copies, not a standalone tarball: the cards reference sibling
  `program/`, `parameter/` and `tokenizer*.json` paths, so they must be used from
  `experiments/build/loom-coder/`. `kit/README.md` says so.
- The workflow is the one measured here: hrx-loom 0.2.0, one R9700 (gfx1201), the 3D Coder flavour,
  single runs. `PROVENANCE.md` and the README "tested on" box state this.
- The adapter was trained on the base model, not the fine-tune; the merge is shape-exact but its
  benefit is measured, not assumed.
- `check-install.sh` reuses `benchmarks/compare.py` and `bench-suite-local/lighthouse/check_lighthouse.py`
  and calls `bench-suite-local/run_pi.sh` / `run_capability.sh` for `--full`; it adds no renderer or
  speed harness of its own. The reply and tool-call checks mirror `tests/smoke.sh`'s request bodies.

## Open questions for the owner

1. **Publish or not.** `REPO-PROPOSAL.md` recommends tracking ~16 MB and excluding ~101 GB of
   weights, but the licence of the pi adapter, DSH, the projector and the tokenizer is not stated
   locally. Decide before publishing.
2. **BF16 shards and GGUFs.** Keep `ccore-bf16` (50 GB) and the two exported GGUFs (33 GB) out of a
   public repo, or host them separately? `experiments/assets/checksums.json` has part of a manifest.
3. **Vendored sources.** Reference `experiments/sources/*` by pinned revision (done in
   `PROVENANCE.md`) or submodule them; the LoopCD leftovers (`omlx-v0.8.4`, `llama-modchip-v3.2.2`,
   `experiments/patches/inkling-loopcd.patch`) are not part of this workflow.
4. **Run outputs.** `benchmarks/results` (102 MB) and `bench-runs` (116 MB) are the raw record;
   publish them or keep them private?
5. **T28/T29 placeholders.** The README "what we measured" table and `check-install.sh --full`
   have a marked placeholder for the T28/T29 numbers; fill them in when those notes exist.
