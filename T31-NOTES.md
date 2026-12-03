# T31 — Prep the workflow for Strix Halo and RX 7900 (CPU only)

Done 2026-12-02. CPU only: no GPU use, no model loads, no service started or stopped. The only
request to a service was the read-only quick check against production (`inkling-loom-coder.service`,
GPU 0, port 8094) in "Verified". GPU 1 was not touched. No file T29 is writing was edited
(`ORDERS.md`, `EXPERIMENTS.md`, `LOOM-LEDGER.md`, other `T*-NOTES.md`, `bench-runs/` were read
only). Scratch is under `benchmarks/results/loom-rt/T31/`.

## Refusal carried over from the earlier T31 session

The earlier session stopped at 09:52 after a **refused read of `/opt/rocm/.info`** (outside the
project). This session did not retry it and did not read outside the project. On the target
machine the runbook's own pre-flight reads the ROCm version with `rocm-smi --version` (a command,
not a file read). No other refusal occurred.

## Names (addendum 2)

Applied **Wrench: a custom-build workflow for Inkling 2 Mini** and **Inkling 2 Mini Wrenched** in:

| File | Change |
| --- | --- |
| `README.md` | new title, build name, unofficial-build line, non-affiliation line |
| `kit/README.md` | new title, build name, unofficial-build line, non-affiliation line |
| `kit/TARGETS.md` | build name, unofficial-build line, phase-order note |
| `kit/DISPATCH.md` | new file; build name and unofficial-build line in the header |
| `kit/NOTICE-draft.md` | new "Names and credit" section |
| `kit/scripts/README.md` | build name and unofficial-build line |
| `PROVENANCE.md` | new "Names" section; git-repository paragraph updated |

Every place that names the build carries the line "Unofficial build. Based on Inkling 2 Mini by
Thinking Machines Lab, the CCORE Inkling 2 Mini 3D Coder fine-tune and the harness-hub pi adapter."
`README.md` and `kit/README.md` also carry "Not affiliated with or endorsed by Thinking Machines
Lab, AMD or CCORE." "hrx-loom" and "Loom" are used only descriptively. CCORE, harness-hub and
intuit are credited in `kit/NOTICE-draft.md` and `PROVENANCE.md`.

**No model-card draft exists.** Checked: no file in the project is a model card for the build; the
only "cards" are the Loom config JSONs (`kit/cards/`, `experiments/build/loom-coder/*.json`), which
name the model flavour and were left byte-identical so the kit copies and their SHA-256 table stay
valid. The README therefore carries the naming. A published model card for "Inkling 2 Mini
Wrenched" would be a new file and an owner decision.

## git init and .gitignore (addendum 2)

- `git init` at the project root. `.gitignore` written per `REPO-PROPOSAL.md`, plus
  `experiments/sources/` (four nested upstream git repositories), 
  `experiments/assets/loom-base/model/` (fetched base package) and `tmp/`.
- `git add -A` (staged only; **no commit, no remote, no push**). Would-be tracked set:
  **325 files, 15 MB** (`git ls-files | wc -l` = 325;
  `git ls-files -z | xargs -0 du -ch` = 15M). No gitlinks (nested repositories excluded). Largest
  tracked files: `experiments/build/loom-coder/program-rdna4-sampler/llm.loom` and
  `.../program-rdna4/llm.loom`, 5.8 MB each.
- `benchmarks/results/` is excluded except the small artifacts `README.md` links:
  `loom-coder-dspark-final-quality/{cargo-pad,save-scene}{,.preview}.{html,png}`,
  `loom-coder-dspark-markers.json`, `loom-coder-vision-16k/gantry-reference{,-preview}.{html,png}`,
  `loom-rt/S1-depth1-confirm.json`, `loom-rt/T6/speed-30gib.json`.
- `REPO-PROPOSAL.md` has a 2026-12-02 addendum noting that the owner's decision supersedes its
  "do not `git init` in this working folder as-is" line.
- The index is left staged so the owner can inspect `git status`; there is no commit.

## kit/DISPATCH.md

New self-contained runbook for a LongCat agent on the target machine. Phase A Strix Halo
(gfx1151) first and alone; Phase B RX 7900 XT 20 GB (gfx1100) second; never both at once. Per
phase: read-only pre-flight (`rocm-smi`, memory, disk, versions, what else is running,
`amdf-info` target/device), install Loom 0.2.0 into `experiments/assets/loom-base/venv`,
owner-supplied model files with checksum verification against `experiments/assets/checksums.json`,
a context ladder 8K/32K/64K/131K with `check-install.sh --device-note ...` quick at each step
(stop at the first failure, keep at least 1 GiB free), `--full` lighthouse at the best context
(pi 1.7.0, `high`, 32K output, cap 1.5x the target reference or 2700 s), a
`TARGET-RESULT-<target>.md` with the copy-paste row and raw logs, then stop the server. Safety
rules, stop conditions and the exact report format are in the file.

Two notes on the ladder: the kit has no 8K or 64K sampler card, so the runbook creates them from
the 32K sampler card by changing only `context_capacity` and calls `loom-serve` directly (the
launcher has no `8k`/`64k-sampler` cases). The launcher's `64k` case uses the **unpatched**
`program-rdna4` library, so it is deliberately not used for the ladder.

## TARGETS.md

The three-target table, kernel/package support, fit and speed estimates and per-target checklist
already existed from the earlier session (09:48). This session added the Wrench naming and the
phase-order note, and verified the citations it uses: `gfx1100`/`gfx1151` -> `gfx11-generic` and
`gfx1201` -> `gfx12-generic` in the Loom target catalog
(`experiments/assets/loom-base/venv/.../amdgpu/target_catalog.py:143-155`); 230 GB/s (gfx1151) and
620 GB/s (gfx1201) in `runtime/loom-r9700/README.md:92,122`; the five R9700 package changes in
`experiments/sources/loom-r9700/README.md:43-51`; `bin/inkling-r9700:39` hard-codes `gfx1201`.
`kit/bench/check-install.sh` already accepts `--device-note` (added 09:50).

## NOTICE-draft.md

Added a "Names and credit" section (Wrench / Inkling 2 Mini Wrenched, the unofficial-build line,
the non-affiliation line, CCORE/harness-hub/intuit credit, and the descriptive-only hrx-loom/Loom
rule). The existing attribution table, the modified-files table, the model-card notices and the
"not read locally" flags are unchanged.

## Verified (commands and outputs)

- **`check-install.sh` quick mode against production (read-only, port 8094).** `passed 4, failed
  0`: `/v1/models` context 131072; 96+ token reply; one tool call; decode **109.78 tok/s**, TTFT
  **0.424 s**, vision `red, blue`. Log:
  `benchmarks/results/loom-rt/T31/check-quick.log`; raw output under
  `benchmarks/results/loom-rt/T31/check-quick/`.
- **Runbook card-creation snippet.** Run into scratch: wrote
  `benchmarks/results/loom-rt/T31/cardtest/model-rdna4-markers-sampler-{8k,64k}.json` with
  `context_capacity` 8192 and 65536. The snippet is the one in `DISPATCH.md`.
- **Runbook device-id snippet.** `amdf-info --format=json | python3 -c ...` for `gfx1201` printed
  `amdgpu://id/000000e20000008053af3edec80b7cca` (exit 0).
- **Checksum snippet logic.** Hashed one real in-project shard
  (`ccore-bf16/model-00025-of-00025.safetensors`): size and SHA-256 both matched
  `experiments/assets/checksums.json`. The full loop was not run here: three
  `loom-base/model/parameter/*.gguf` entries are symlinks to `/ai/huggingface` (outside the
  project), so following them would read outside the project. On the target they are real files
  and the loop in `DISPATCH.md` applies.
- **gitignore behaviour.** `git check-ignore` confirms a raw T29 run path is ignored and
  `benchmarks/results/loom-coder-dspark-markers.json` is not; 324 files staged, no gitlinks.

## Assumed / open

- The runbook assumes the owner supplies the model files and the target has the kit prerequisites.
  It does not run the export or the conversion on the target.
- The 8K/64K sampler cards and the direct `loom-serve` calls are new; they are validated as
  snippets here, not by a boot (no GPU use in this task).
- The `--full` reference time for Strix Halo and the RX 7900 XT is unknown; the runbook says to use
  2700 s and record that the first run becomes the reference.
- No ledger entry: T31 is CPU-only preparation, as ordered.
