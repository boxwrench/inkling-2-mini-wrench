# Unity pagoda arm (`unity_pagoda`) — harness prep (U3)

Files in this folder: [ShotTool.cs](ShotTool.cs) (batch-mode screenshot script),
[tools/unity-shot](tools/unity-shot) (render one frame of a scene),
[tools/unity-batch](tools/unity-batch) (batch-mode editor run, menu-less),
[agents-note-unity.md](agents-note-unity.md) (appended to the work dir AGENTS.md),
[check_unity_pagoda.py](check_unity_pagoda.py) (finish check),
[prompt_unity_pagoda.txt](prompt_unity_pagoda.txt) (the brief, verbatim),
[setup-template.sh](setup-template.sh) (one-time warm template, do not run in the cap).
The plan is [ref/PLAN-from-qwen4.md](ref/PLAN-from-qwen4.md); ERNIE notes are in
[ref/NOTES-ernie.md](ref/NOTES-ernie.md).

## How Unity is driven here (U3)

The `unity` pipeline CLI (`unity projects/pipeline/command/...`) does not work on
this machine: it tries to install `com.unity.pipeline` from Unity's package server
and fails with "You are not signed in", even though the licence is active. The arm
does not use it. The Editor is started directly in batch mode:

```sh
$HOME/Unity/Hub/Editor/6000.0.85f2/Editor/Unity -batchmode -quit \
  -projectPath <project> -logFile <file>
```

Verified by the owner's assistant: this imports a project and exits 0. Do not pass
`-nographics` when a render is needed (batch mode creates an OpenGL 4.6 device).
The wrappers default `UNITY_EDITOR` to that binary; override if the Hub path moves.

## Tools

- `unity-shot <project_folder> <scene_path_inside_project> <out.png> [WxH] [--pos x,y,z --look x,y,z]`
  runs [`-executeMethod ShotTool.Shot`](ShotTool.cs) (600 s timeout, `-logFile
  unity-shot.log` next to `<out.png>`), prints `unity-shot: wrote <png>` on
  success, and on failure prints the last 15 lines of the log plus any `error CS`
  lines. It copies `ShotTool.cs` into `<project>/Assets/Editor/` if missing.
  `ShotTool` opens the scene, uses `Camera.main`/first camera or creates one,
  renders twice (URP warm-up), writes the PNG, and logs `SHOT OK <path>`.
- `unity-batch <project_folder> [extra editor args...]` is the generic batch run
  (`-batchmode -quit`, `-logFile unity-batch.log`, prints `error CS` on failure).
  The model writes static methods under `project/Assets/Editor/` and runs them with
  `-executeMethod Class.Method`.
- `run_pi.sh` puts `bench-suite-local/unity/tools` on PATH for the `unity_pagoda`
  arm only and copies `ShotTool.cs` into `./project/Assets/Editor/` at setup.
  The `GUIDE=1` block appends `agents-note-unity.md` to the work dir `AGENTS.md`
  (rewritten for batch mode: no pipeline commands, build the scene from an Editor
  script, save early). The finish check is unchanged.

Owner: run `chmod +x bench-suite-local/unity/tools/unity-shot bench-suite-local/unity/tools/unity-batch`.

## Run once

1. One-time template (outside the model cap): the warm template already exists at
   `$HOME/models/unity-templates/pagoda-urp` (URP blank, imported). The arm copies
   it to `./project` (excluding `Library/Logs/Temp`). Note: `setup-template.sh`
   still calls `unity projects create`, which does not work here (see above) — it
   is kept for reference only and was not run in this task; re-creating the
   template must use the direct editor binary instead.
2. Qwen launcher from the Qwen repo (keeps `BUDGET_TEXT` floor2 / `S4r`
   budget-clock text; the Unity tools note is appended from
   `agents-note-unity.md` under `GUIDE=1`):

   ```sh
   bash scripts/run-qwen4-bench.sh q4-unity-pagoda-S4r-high unity_pagoda S4r high 5400
   ```

   The finish check runs as the arm grader (`grade.log`) and as the scene-check
   score line (`unity_checker.log`).

## Verified / not checked in this task

- Checked: `bash -n` passes on `tools/unity-shot`, `tools/unity-batch`,
  `setup-template.sh`, and `bench-suite-local/run_pi.sh`; the `run_pi.sh` diff
  touches only the `unity_pagoda` case lines (PATH + ShotTool copy) and the
  `unity_pagoda` note block is unchanged.
- NOT checked in this task: no Unity, pi, Blender, Chrome, or bench was launched;
  `ShotTool.cs` was not compiled by the editor, and `unity-shot`/`unity-batch`
  were not run against a real project (no import, no PNG, no wall time). The
  editor must still prove it opens `project/`, compiles `ShotTool.cs` with zero
  `error CS`, and produces a non-blank 1280x720 frame before a model run.
  `check_unity_pagoda.py` was not run.

## Live-bridge flow (U4)

U4 keeps the U3 files and adds a live-Editor arm so the model sees the real
Game view instead of working blind in batch mode. New files:

- [VisualKit.cs](VisualKit.cs): editor helper, copied into
  `./project/Assets/Editor/` by the harness (the model calls it from its own
  Editor scripts and copies nothing itself). `ApplyLook("dusk")` makes a
  global Volume with a saved profile under `Assets/Looks` (bloom, vignette,
  tonemapping, colour adjustments, optional film grain / Bokeh depth of
  field) and enables post-processing on the main camera; `EmissiveMaterial`,
  `AddLantern`, `WaterMaterial`, `AddReflectionProbe`, `SetSky` (writes
  `Assets/Looks/GradientSky.shader` on first call), `SetFog`, `Scatter`,
  `Describe`.
- [tools/unity-capture](tools/unity-capture): `unity command capture
  game_view --project-path <p>` decoded to a PNG (90 s timeout).
- [tools/unity-live-start](tools/unity-live-start) /
  [tools/unity-live-stop](tools/unity-live-stop): start/stop the headless
  Editor with `unity projects open <project> --batchmode` (--args `-logFile`
  next to the project), READY/poll up to 150 s; stop tries a discovered
  pipeline quit command, then `unity projects close`, then a verified-PID
  kill (never a broad pkill).
- [agents-note-unity-live.md](agents-note-unity-live.md): the model-facing
  tools note for the live arm (19 lines).
- [run_pi.unity-bridge.patch](run_pi.unity-bridge.patch): touches only the
  `unity_pagoda` arm -- copies `VisualKit.cs` next to `ShotTool.cs` in
  `arm_setup`, starts the Editor after `arm_setup` (aborts the arm with a
  clear log line if not READY), uses `agents-note-unity-live.md`, stops the
  Editor after pi ends and before the finish check. Cap stays 5400. Tools
  PATH coverage (`$ROOT/bench-suite-local/unity/tools`) is already in the
  arm's setup, so the patch does not change the global PATH. Built by
  copying `run_pi.sh` to [ref/run_pi.copy2.sh](ref/run_pi.copy2.sh), editing
  the copy, and `diff -u` against the original; `run_pi.sh` itself was not
  edited (sha256 unchanged across the build).

Apply the patch only when no run is using `run_pi.sh` (a Radiance-backed pi
batch runs through it; touching the file mid-run can corrupt the run):

```sh
git apply --check bench-suite-local/unity/run_pi.unity-bridge.patch  # dry check first
git apply bench-suite-local/unity/run_pi.unity-bridge.patch
```

Owner: run `chmod +x bench-suite-local/unity/tools/unity-capture bench-suite-local/unity/tools/unity-live-start bench-suite-local/unity/tools/unity-live-stop`.

## U4 verified / unverified

- Checked in this task: `bash -n` passes on the three new tools and on
  `bench-suite-local/unity/ref/run_pi.copy2.sh`; `git apply --check` passes
  for the bridge patch against the current `run_pi.sh`; the patch hashes
  show `run_pi.sh` byte-identical before and after; `agents-note-unity-live.md`
  is 19 lines (< 60); new files contain no temp, system, home, or absolute
  user paths (only `$HOME` style references and POSIX devices, matching the
  existing wrappers).
- NOT checked in this task (nothing was launched): `VisualKit.cs` was not
  compiled by Unity -- only its URP 17 API surface is certain (Volume /
  VolumeProfile.Add\<T\> / Bloom / Vignette / Tonemapping / ColorAdjustments /
  FilmGrain / DepthOfField overrides, UniversalAdditionalCameraData); the
  headless live start/READY wait, the pipeline quit command name, the
  `console get --level error --tail 5` flag spelling, and the `script
  eval`/`execute-csharp` command name are all unverified (flagged as such in
  `agents-note-unity-live.md`); `unity-capture`'s base64 decode, the
  `unity projects open --args` spelling, and the Editor PID file path are
  best-effort fallbacks, not proven here. First live run must prove: Editor
  READY, zero `error CS` with `VisualKit.cs` in place, and a non-blank 1280x720
  PNG from `unity-capture` before any model run.
