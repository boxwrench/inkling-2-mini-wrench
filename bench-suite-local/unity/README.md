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
