# Plan: run Qwen4-35B-A3B on the Unity pagoda brief through pi

One run, high effort, same budget clock as our other runs. Brief is the same text as `ember/ref/nimo-unity/prompt_unity_pagoda.txt`. This plan covers what to prepare once, how Unity is driven, how output is viewed and graded, the cap, risks, and the exact harness addition. Harness files are not visible from this folder (`SETUP.md` says the harness lives in the Inkling repo checkout found through `INKLING_REPO`, default `$HOME/models/inkling-2-mini-3d-coder`, and `scripts/run-qwen4-bench.sh` checks `$HARNESS/bench-suite-local/run_pi.sh`). Anything about harness internals beyond what `SETUP.md` and `scripts/run-qwen4-bench.sh` show is marked unverified. Do not edit the harness in this task; this file only specifies it.

## 1. Run settings (fixed)

1. Model: Qwen4-35B-A3B Q4_K_M through llama.cpp Vulkan. Local provider shape is in `configs/pi-models.json`: id `qwen4-35b-a3b`, context window 131072, maxTokens 32768, input `["text", "image"]`, temperature 1.0, top_p 0.95, top_k 20. Effort `high` (owner made high the default for Qwen on 2026-12-04 per `scripts/run-qwen4-bench.sh` header).
2. Harness: pi 1.7.0 at `$HARNESS/tools/pi-1.7.0/node_modules/.bin/pi` with keep-last-images extension `$HARNESS/bench-suite-local/pi/ext/keep-last-images.ts` (per `scripts/run-qwen4-bench.sh` env line and `SETUP.md`). Vision on.
3. Budget clock: same as other Qwen runs. `PLAN.md` section 3 and `scripts/run-qwen4-bench.sh` case `S4r` give `BUDGET_CLOCK=1 BUDGET_MODE=floor2 BUDGET_TEXT=v1 BUDGET_PHASES=30,70,90 BUDGET_FLOOR=40 BUDGET_SECONDS=<cap>`, variant `S4r` (floor2 plus v1 text, like-for-like with Inkling T47-T49). Use `S4r`, not `S4v2`. Evidence format is `budget.log` with `{"time","percent_used","phase"}` lines (see `results/evidence/q4-gd-t3-S4r-high/budget.log`).
4. One run only. No repeats to chase a better score. If it hits the cap, record the cap and stop (per `PLAN.md` rules for every task).
5. Label: `q4-unity-pagoda-S4r-high`. Work dirs follow `scripts/run-qwen4-bench.sh`: agent home `results/agents/<label>`, isolated dir `results/pi-iso-<label>`, out dir `results/runs/<label>`, log `results/logs/<label>.log`. The Unity project itself lives inside the isolated work dir as `project/`.

## 2. Unity version here vs ERNIE's

1. ERNIE's version is 6000.3.30f1. Sources: `ember/ref/nimo-unity/run-1612/progress.log` (`version 6000.3.30f1`), `ember/ref/nimo-unity/run-1612/film/project/ProjectSettings/ProjectVersion.txt` (`m_EditorVersion: 6000.3.30f1`), `ember/ref/nimo-unity/run-1612/film/tests/run.sh` header.
2. Version installed here is unverified. `ls` in this folder shows no `Unity/` folder and an empty `unity/` folder, and this task allowed only `unity --help` and `unity <subcommand> --help` plus `ls`. The exact commands to check once, before any run:
   - `unity editors --installed`
   - `unity license status`
   - `unity projects info <project-path>` (for editor version in the template)
   Do not use absolute paths; run these from the repo root with a relative project path.
3. If the installed version is not 6000.3.30f1, record the exact version string in the run log and do not upgrade the project or install another editor without owner approval. State in the run README whether it matches or differs from ERNIE's. Do not assume the `unity` CLI on PATH is licensed until `unity license status` shows an active licence.

## 3. Prepare once (before the model run)

1. Create the project template once, outside the model run, so the run does not pay first-import cost inside the cap. Based on `tests/run.sh`:
   - `unity projects create project --output-dir <tmp> --editor-version 6000.3.30f1 --template 3d --no-cloud`
   - The template to use for the pagoda run is the URP blank template `com.unity.template.urp-blank` 17.0.14 from `progress.log`, not generic 3d. If the CLI template name differs, record the exact template name and version used and use that one consistently. Unverified which CLI flag value maps to URP blank.
   - Copy the kit into `Assets/`: `Kit.cs`, `Example.cs`, `WalkCamera.cs` (same three files that exist in `film/project/Assets/Kit/`). The kit test does `cp -r "$KIT/template/Kit" "$P/Assets/"`. For this plan, the source is the three files copied from `ember/ref/nimo-unity/run-1612/film/project/Assets/Kit/`, placed at `Assets/Kit/Editor/` and `Assets/Kit/Runtime/`. Keep the files byte-identical for the first run.
   - Install Pipeline and Cinemachine before the model starts: `unity pipeline install --project-path <project>` (pulls `com.unity.pipeline` 1.0.1) and ensure `com.unity.cinemachine` 3.1.8 is present (from `progress.log` and `manifest.json`). Use `unity pipeline editors` to verify pipeline status. Do not link cloud; keep `NO_CLOUD` skips as ERNIE did.
   - Open the editor once and let it import: `unity open --until-ready --timeout 300 <project>` (or the batch equivalent decided in section 7). Wait for `unity command script recompile_status` to report `completed`/`idle` and `failed: false`, then `unity command script eval -- --code 'return "ready";'` to prove the main thread answers (exactly as `tests/run.sh` waits). This warm-up is not part of the model run.
2. Keep the warm project dir as the template. Each pi run copies it into its isolated work dir as `project/` (so `project/Assets/Scenes/`, `project/Captures/` etc. match the brief paths). Unverified: the harness currently assembles `project/` per arm; the copy mechanism must be added as specified in section 7.
3. Do not pre-create `Assets/Scenes/PagodaGarden.unity` or any `Captures/*.png`. The model must build and save them. Do not ship `FlyThrough.cs` or `Recordings/` frames; they were added after ERNIE's run and are not deliverables.

## 4. What to give the model (tools note for AGENTS.md)

The model drives Unity through the `unity` CLI commands on the connected editor. Do not give it batch-mode build commands for the pagoda build. ERNIE used MCP tools (`script_eval`, `script recompile`, `capture game_view`, `console get`, `editor status`) against an open editor. For pi, the equivalent CLI shape from `unity command --help`, `unity open --help`, `unity status --help`, `unity recompile --help`, and `tests/run.sh` is:

- `unity open --until-ready <project>` — open editor, wait until ready.
- `unity status --project-path <project> --until-ready --timeout 300` — live editor state.
- `unity command --project-path <project> script eval -- --code "return ...;"` — run C# in editor (maps to MCP `script_eval`).
- `unity command --project-path <project> script recompile_status` — wait for compile (maps to waiting after MCP `recompile`).
- `unity recompile --project-path <project>` — recompile scripts (maps to MCP `script recompile`).
- `unity command --project-path <project> capture game_view -- --output-path Captures/shot_torii.png` (also `scene_view`) — game/scene view screenshot (maps to MCP `capture`).
- `unity command --project-path <project> console get -- --level error --tail 5` — console errors (maps to MCP `console get`).
- `unity command --project-path <project> editor playmode start` — enter Play mode (maps to `editor_playmode`). Only needed if the model wants walk-mode check; not required for delivery.
- `unity projects create|open|info`, `unity pipeline install`, `unity license status` — project lifecycle only. The model does not need `unity build`, `unity test`, `unity mcp configure`, or `unity editors install` for this brief.

Short tools note to put in the arm `AGENTS.md` (plain wording, based on `unity --help` and `film/AGENTS.md`):

> Unity is open on `project/` with the Pipeline package installed. Drive it with the `unity` CLI above. Run builds with `script eval` and `return ...;`, capture with `capture game_view`, check with `console get --level error`, save with `Kit.Save()`. After a recompile the editor reloads ~10–30 s; wait for `recompile_status` `completed`/`idle` before next eval. Build code goes in `project/Assets/Editor/` as a static class, then `recompile`, then eval `return MyBuild.Build();`. Start from `project/Assets/Kit/Editor/Example.cs` and helpers in `project/Assets/Kit/Editor/Kit.cs` (1 unit = 1 m, Y up). `Kit.Turntable("Pagoda")` writes `project/Captures/turntable.png`; read its printed size every time. Keep tool-call arguments short; write long C# as files. Keep the editor open.

Keep the existing budget-clock paragraph, visual-work paragraph, and "deliver early" guidance that other arms use (see `results/runs/q4-gd-t3-S4r-high/gd_t3/AGENTS.md` for the shared text pattern). Do not invent new Unity-specific strategy beyond the tools note and the deliverables. Unverified: the exact merged AGENTS.md text the harness writes; it must be generated from the shared budget-clock template plus this tools note.

## 5. How to look at output

1. Screenshots are `project/Captures/*.png` written by `capture game_view`. ERNIE used 1280x720 game-view shots and a 2000x400 turntable sheet. For Qwen, instruct the model to capture at 1280x720 for the three shots and use `Kit.Turntable("Pagoda")` for the overview. Use the same file names the brief asks for: `Captures/turntable.png`, `Captures/shot_torii.png`, `Captures/shot_pond.png`, `Captures/shot_steps.png`.
2. Qwen4-35B-A3B declares image input (`configs/pi-models.json` `input: ["text", "image"]`) and pi runs with vision on plus keep-last-images (see step 1.2). The model reads screenshots with the pi read tool (`read_image`), as the Godot/Blender runs did (see `results/runs/q4-gd-t3-S4r-high/gd_t3/AGENTS.md` "Looking at renders"). It views each capture once in the step after capture, writes down what it saw, then fixes one defect per iteration.
3. ERNIE 5.5 had no image input and could not use `read_image` (`IMAGE_UNSUPPORTED_MODEL` in `events.jsonl`), so it used `mcp__vision__look_at_image` plus PIL pixel sampling via `bash`. Qwen does not need the vision bridge and must not rely on it. Qwen may still use PIL pixel sampling for sky/water colour checks, as ERNIE did, but the primary look is the PNG read.
4. During the run, keep captures modest until delivery. The shared AGENTS.md pattern says render low-res to look, then render final once at the asked size. For Unity that means quick low-res `game_view` checks during iteration and final 1280x720 captures at delivery. Unverified: whether `unity command capture game_view` accepts width/height args the same way MCP did (`{"width":1280,"height":720}`); the arm `AGENTS.md` must state the exact CLI flag form after one manual capture test, and the harness diff must record which form was used.

## 6. How to grade

Two scores, never merged (per `PLAN.md` section 5). Keep the checker separate from the by-eye note.

1. By eye: owner or named reviewer looks at real screenshots, not placeholders: `turntable.png`, `shot_torii.png`, `shot_pond.png`, `shot_steps.png`, plus the scene opened in the editor if time allows. Record per image what it shows, what is missing, and whether the subject is present (pagoda tiers, eaves, lanterns, torii, pond, path, dusk sky). Record how many images were viewed. Compare against the brief's named elements and the known gaps policy in `film/README.md` (expect blocky primitives, faked pond reflections; pagoda size judged by `Kit.Size` text, not auto-fit views).
2. Automatic (simple, must pass before by-eye):
   - `project/Assets/Scenes/PagodaGarden.unity` exists and is non-empty.
   - `project/Captures/turntable.png`, `project/Captures/shot_torii.png`, `project/Captures/shot_pond.png`, `project/Captures/shot_steps.png` exist and are non-empty.
   - `README.md` in the work folder exists (root `README.md` beside `project/`).
   - `unity command console get -- --level error` returns zero console errors (as ERNIE reported).
   - `Kit.Check()` text (via `script eval -- --code 'return Kit.Check();'`) reports materials ok and nothing below ground. The exact renderer/camera/light counts will differ from ERNIE's 395/1/29; do not require those numbers. The check is pass/fail on presence and errors, not a quality score.
   Suggested finish-check script (new file, run after the model stops): a small `python3` script that stats the five paths above, prints PASS/FAIL per path, and exits nonzero if any is missing. Unverified: no existing checker covers Unity; this is the new check to add.
3. Report both scores in `results/runs/<label>/` plus by-eye note file. Do not merge into one number.

## 7. Cap

Use 5,400 seconds. Reasoning from files:

- ERNIE cap was 5,400 s, wall 1,870 s (~35%) with exit 0 (`progress.log`). That is the like-for-like cap for the same brief.
- Qwen high-effort caps for engine tasks were 5,400 s (Blender, wall 4,811 s) and 7,200 s (Godot, wall 4,270 s) per `README.md` section "Blender and Godot". Qwen high walls are 1.0–2.4× low walls (`results/runs-high.md`).
- 5,400 s gives headroom for Qwen at high to do ERNIE's ~31-minute build plus first-import, recompile reloads (~10–30 s each over ~8 recompiles), and iterative captures, without extending past ERNIE's cap. Do not use 3,600 s (showpiece cap) for Unity: ERNIE's wall alone is 1,870 s and Unity adds editor bring-up and import that the shader tasks do not pay.
- Launch as `bash scripts/run-qwen4-bench.sh q4-unity-pagoda-S4r-high unity_pagoda S4r high 5400` (form matches `SETUP.md` and `scripts/run-qwen4-bench.sh` usage line). One run. Record actual wall and stopped-at percent from `budget.log`.

## 8. Risks

1. Licence activation. `tests/run.sh` says the kit test needs `unity-cli` signed in with an active licence. `unity license --help` shows `status|activate|return` subcommands. If `unity license status` is not active, `unity open` will block or fail and the run cannot start. Mitigation: check `unity license status` in section 2 before the run; do not let the model spend the cap on auth dialogs. Unverified whether a licence is active on this machine.
2. First-import time. A cold project import (shader compile, URP, Pipeline) can take minutes and is inside `unity open --until-ready` (default timeout 300 s in `unity status --help`). Mitigation: warm the template once in section 3, copy the imported project per run, and keep the cap at 5,400 s. Do not run the model against a cold import and do not set the command `--timeout` below ERNIE's observed reload waits (10–30 s).
3. GPU/Vulkan. ERNIE's kit test forces the editor onto the eGPU (`unity-egpu` wrapper, checks `RX 7900 XT`, rejects `GFX1151`). This machine's GPU setup for Unity is unverified from this folder. `unity open` without a working GPU will render nothing or fall back to software. Mitigation: verify `Logs/Editor.log` after warm-up shows the expected physical device, and verify one `capture game_view` PNG is non-blank before handing off to the model. Do not reuse the `unity-egpu` wrapper unless it exists and is known to work here; unverified.
4. Editor state hangs. `unity open --help` lists `--batchmode`, `--until-ready`, `--accept-upgrades`. An upgrade dialog or a blocking editor dialog will stall the run (`unity status` waiting). Mitigation: use `--until-ready` with `--timeout 300`, keep `--accept-upgrades` off unless the project version requires it, and record any dialog in the run log.
5. Arms mismatch. If `run_pi.sh` does not know `unity_pagoda`, the run fails before the model starts. Mitigation: add the arm exactly as in section 9 and do a dry run (`DRY_RUN=1`) first. Unverified exact `run_pi.sh` case syntax; confirm from the harness file when implementing.
6. Vision-path mismatch. If the harness does not attach image reads correctly for `project/Captures/*.png`, the model cannot iterate by eye. Mitigation: test one capture-read loop manually before the full run; confirm pi keep-last-images picks up the PNG. Unverified whether `unity command capture game_view` writes under the work dir cwd the same way MCP did.

## 9. Exact harness addition (specify only; do not edit here)

Implement in the harness repo (`$HARNESS`, i.e. `$INKLING_REPO`), not in this repo. Paths below follow the `SETUP.md` layout (`$HARNESS/bench-suite-local/run_pi.sh`, `$HARNESS/bench-suite-local/pi/ext/keep-last-images.ts`, `$HARNESS/tools/pi-1.7.0/...`). Exact arm file locations inside `bench-suite-local/` are unverified from this folder; where a sibling arm shows a different convention, follow the sibling convention and record the actual path in the run log.

New arm name: `unity_pagoda`.

### 9.1 Prompt file

- File: `$HARNESS/bench-suite-local/arms/unity_pagoda/prompt.txt` (or the sibling-equivalent arm prompt path if arms store prompts elsewhere; unverified).
- Content: byte-identical to `ember/ref/nimo-unity/prompt_unity_pagoda.txt` as quoted in `unity/NOTES-ernie.md` section 1. No extra guidance sentences. The harness also prepends the shared budget-clock and visual-work text from the active variant (`S4r` v1 text) and the Unity tools note from section 4. If the harness uses `GUIDE=1 GUIDE_DIR=...` (see `scripts/run-qwen4-bench.sh` `GUIDE_DIR=$gd`), set `GUIDE_DIR` to the Unity arm guidance dir; unverified which value that is.

### 9.2 Work-dir setup (before pi starts)

New script: `$HARNESS/bench-suite-local/arms/unity_pagoda/setup.sh` (name unverified; may live as a function in `run_pi.sh`). It must:

1. Create isolated dirs exactly as `scripts/run-qwen4-bench.sh` sets them: `ISO_BASE="$ISO"` / `OUT="$OUT"` env vars passed to `run_pi.sh`. The script creates `$ISO/<run-id>/work/` as cwd. From `ember/ref/nimo-unity/run-1612/progress.log` the layout was `.../work/project/` plus work-folder `AGENTS.md`, `README.md`, `events.jsonl`, `stderr.log`. Replicate that layout: `work/project/` holds the Unity project; `work/README.md` is the deliverable; `work/AGENTS.md` is the model instructions.
2. Populate `work/project/`:
   - `rsync -a --exclude Library --exclude Logs --exclude Temp <template-project>/ work/project/` (template project is the warmed URP blank + Kit from section 3).
   - Ensure `work/project/Assets/Kit/Editor/Kit.cs`, `work/project/Assets/Kit/Editor/Example.cs`, `work/project/Assets/Kit/Runtime/WalkCamera.cs` exist after copy. Fail loudly if missing.
   - Ensure `unity` is on PATH for the work dir (`command -v unity`). Unverified PATH setup; record `which unity` in the run log.
3. Open the editor before pi starts:
   - `UNITY_NO_BANNER=1 UNITY_NON_INTERACTIVE=1 unity open --until-ready --timeout 300 work/project`
   - `UNITY_PROJECT_PATH=work/project unity status --project-path work/project --until-ready --timeout 300`
   - `UNITY_PROJECT_PATH=work/project unity command script recompile_status` until `completed|idle` and `failed: false`
   - `UNITY_PROJECT_PATH=work/project unity command script eval -- --code 'return "ready";'` must return `ready`.
   If any step fails, abort the run before starting pi and record the failing command output. Use `python3` for any file checks (same interpreter `tests/run.sh` uses).
4. Write `work/AGENTS.md` from the shared template plus the section 4 tools note. Unverified exact template file; it is the same template Godot/Blender arms use (see `results/runs/q4-gd-t3-S4r-high/gd_t3/AGENTS.md` shared sections).

### 9.3 Tools on PATH

- `unity` CLI (version recorded from `unity license status` and editor version above).
- `python3` with `PIL` (ERNIE used `from PIL import Image` for sky sampling; `tests/run.sh` uses `python3` + PIL for turntable check). If PIL is missing, the model's pixel-check loop fails; install once before the run, not during.
- `git` (if the harness git-stamps runs, as other arms do; unverified).
- Do not put a Unity batch-mode wrapper on PATH that the model could mistake for the editor path. The model must use `unity command` against the open editor, not `unity build`.

### 9.4 Finish check (after pi stops, before grading)

New script: `$HARNESS/bench-suite-local/arms/unity_pagoda/check.sh` (name unverified; may be inline in `run_pi.sh`). It must, from the work dir:

1. `test -s work/project/Assets/Scenes/PagodaGarden.unity`
2. `test -s work/project/Captures/turntable.png`
3. `test -s work/project/Captures/shot_torii.png`
4. `test -s work/project/Captures/shot_pond.png`
5. `test -s work/project/Captures/shot_steps.png`
6. `test -s work/README.md`
7. `UNITY_PROJECT_PATH=work/project unity command --project-path work/project console get -- --level error --tail 5` and require zero errors (exact tail flag unverified; `tests/run.sh` uses `--level error --tail 5`).
8. `UNITY_PROJECT_PATH=work/project unity command --project-path work/project script eval -- --code 'return Kit.Check();'` and require the output to contain `materials: ok` and `nothing below the ground` (phrases from `film/project/Assets/Kit/Editor/Kit.cs` `Check()`).
9. Write results to `work/unity_check.log` (one PASS/FAIL per line) and copy to `results/evidence/<label>/` alongside `budget.log` and `run.json`. Exit nonzero if any of 1–8 fail. Close the editor with `unity projects close work/project` (from `unity projects --help` `close` subcommand) and record exit status.

### 9.5 Run_pi.sh case

Add a `case`-style arm entry named `unity_pagoda` that matches the existing arms (`lighthouse`, `shader_cottage`, `shader_space`, `voxel_vision`, `pagoda_showpiece`, `bl_*`, `gd_*`). The exact case syntax is unverified from this folder. The entry must:

- Set `prompt` to `bench-suite-local/arms/unity_pagoda/prompt.txt` (section 9.1).
- Call `setup.sh` (section 9.2) before starting pi, with `ISO_BASE` and `OUT` set.
- Pass effort through the existing `THINKING` env (`high` for this run) and budget env (`BUDGET_CLOCK=1 BUDGET_MODE=floor2 BUDGET_TEXT=v1 BUDGET_PHASES=30,70,90 BUDGET_FLOOR=40 BUDGET_SECONDS=5400`) exactly as `scripts/run-qwen4-bench.sh` does for `S4r`.
- Keep `PI_BIN="$HARNESS/tools/pi-1.7.0/node_modules/.bin/pi"`, `PI_AGENT_DIR`, and `PI_EXT="$HARNESS/bench-suite-local/pi/ext/keep-last-images.ts"` identical to other arms.
- After pi exits, call `check.sh` (section 9.4) and close the editor. Do not extend the cap or restart pi. One run per cell.

Test the arm with `DRY_RUN=1 bash scripts/run-qwen4-bench.sh q4-unity-pagoda-S4r-high unity_pagoda S4r high 5400` before the real run.

## 10. Stop rules

1. Stop and report if Unity will not open, license is inactive, or `script eval` never returns `ready` after the warm-up in section 3. Do not start the model.
2. One model run to the 5,400 s cap. If the model delivers early and finishes cleanly, stop; do not polish past the brief. If it hits the cap with no deliverable, record the cap and stop. Do not re-run on your own (per `PLAN.md`).
3. Grade with the two scores in section 6. Keep the Unity-specific automatic check (presence + zero console errors + `Kit.Check` pass) separate from the by-eye note, as with other tasks.
