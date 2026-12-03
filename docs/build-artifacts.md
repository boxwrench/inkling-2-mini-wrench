# Build artifacts and checker audit

## Generated files under `experiments/build/`

Decision: added `experiments/build/` to `.gitignore` (the tracked files stay tracked until the
owner runs the `git rm --cached` command below; nothing was deleted or untracked here).
Findings from grepping for the two named paths across scripts and cards outside `experiments/build/`:
`loom-coder/tokenizer.json` has zero hits anywhere (the cards reference sibling
`tokenizer-loom-markers.json`, not `tokenizer.json`; `experiments/build/loom-coder/tokenizer.json`
exists as a tracked file and per `PROVENANCE.md` is the `experiments/sources/loom-mainline-vision/tokenizer.json`
symlink), and `program-rdna4` appears only in `kit/cards/*.json` (3 sampler cards, the templates
copied into the build directory), `kit/scripts/smoke.sh` and `tests/smoke.sh` (static checks that
open the card and `experiments/build/loom-coder/program-rdna4-sampler/llm.loom`) — no bench or run
script (`run-t37-godot.sh`, `run-t38-kit.sh`, `run-t40-godot-fixed.sh`, `run-t41-budget.sh`,
`bench-suite-local/run_pi.sh`, `bench-suite-local/capability/run_capability.sh`) names either path.
One transitive read to know before untracking: `experiments/run-loom-coder.sh` loads
`$root/build/loom-coder/model-rdna4-markers-*.json` and `loom-serve` then reads the program
libraries, `parameter/*.gguf`, projector and tokenizers named by the card at server startup, so a
fresh clone must regenerate first; the llama builds set the precedent (`experiments/run-rocm-experiment.sh`
reads `experiments/build/llama-rocm/bin/llama-server` while both llama dirs were already ignored).

How to regenerate: `program-rdna4/llm.loom` is made by `python3 -I experiments/sources/loom-r9700/tools/port_rdna4.py experiments/sources/loom-mainline-vision/program/llm.loom experiments/build/loom-coder/program-rdna4/llm.loom`, then `cp -a program-rdna4 program-rdna4-sampler` and `python3 -I experiments/sources/loom-r9700/tools/patch_sampler.py program-rdna4-sampler/llm.loom` (the exact diff is `patches/loom-sampler.patch`); the model cards are copies of `kit/cards/*.json` placed in `experiments/build/loom-coder/` because they reference sibling `program/`, `parameter/` and `tokenizer*.json` paths, the GGUFs in `parameter/` come from `experiments/convert-loom-bf16.py` / `experiments/convert-loom-bf16-pi.py` run on `experiments/assets/ccore-bf16`, and the llama trees rebuild from `experiments/sources/llama.cpp-b12887`.

Suggested git command (not run): `git rm -r --cached experiments/build` to untrack the currently
tracked files while keeping them in the working tree, then `git add .gitignore` and commit. Without
the `rm --cached`, the new ignore line alone has no effect on tracked files.

## `check_lighthouse.py`: kit snapshot vs bench copy

`diff kit/scripts/check_lighthouse.py bench-suite-local/lighthouse/check_lighthouse.py` shows two
differences only (both files are 681 lines, no other content differs): `kit/scripts/check_lighthouse.py`
has an extra line 2 (`# kit snapshot of bench-suite-local/lighthouse/check_lighthouse.py
(2026-12-02). Do not edit the copy; edit the original.`), and its `IGNORED_HTML_DIRS` is
`{"tmp", "node_modules", "sessions", "toolkit", "vendor"}` while the bench copy adds `"pass1"`
for the `REVISE` two-pass snapshot left beside the final page. Every bench script calls the bench
copy: `bench-suite-local/run_pi.sh` (lighthouse and generic scene checks), 
`bench-suite-local/capability/run_capability.sh` (same two checks), and even
`kit/scripts/run_pi.sh` calls `$ROOT/bench-suite-local/lighthouse/check_lighthouse.py` — nothing
invokes `kit/scripts/check_lighthouse.py`, matching the kit header rule. `kit/scripts/README.md`
lists the bench file as the canonical source with sha256
`1e81d08d125c7545f5a61bb1327053e9499beddfc5c8333dff742b1392cea8fb`.

Recommendation: keep `bench-suite-local/lighthouse/check_lighthouse.py` as the single canonical
checker and re-sync `kit/scripts/check_lighthouse.py` from it (including the `"pass1"` fix and the
snapshot header) at the next kit packaging, then update the sha in `kit/scripts/README.md`; until
then, do not edit the kit copy and do not route scripts to it.
