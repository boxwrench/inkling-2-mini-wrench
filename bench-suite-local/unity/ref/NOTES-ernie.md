# ERNIE Unity pagoda job — what the copy shows

Copy read: `ember/ref/nimo-unity/prompt_unity_pagoda.txt`, `ember/ref/nimo-unity/run-1612/progress.log`, `ember/ref/nimo-unity/run-1612/model.cordis.yml`, `ember/ref/nimo-unity/run-1612/film/AGENTS.md`, `ember/ref/nimo-unity/run-1612/film/README.md`, `ember/ref/nimo-unity/run-1612/film/events.jsonl`, `ember/ref/nimo-unity/run-1612/film/stderr.log`, `ember/ref/nimo-unity/run-1612/film/tests/run.sh`, and the project files under `ember/ref/nimo-unity/run-1612/film/project/`. Anything not in those files is marked unverified.

## 1. What ERNIE was asked

Quoted from `ember/ref/nimo-unity/prompt_unity_pagoda.txt`:

> Build an explorable pagoda garden in Unity that someone would want to walk around at dusk.
>
> Picture it: a five-tier pagoda in red lacquer with dark tiled roofs whose eaves sweep out and turn up at the corners, warm lanterns glowing under every eave, standing on a stone platform at the top of a short flight of steps. Around it a small garden: a pond that reflects the lanterns, a stone path from the shore to the steps, a few pines and maples, stone lanterns along the path, a torii gate at the start of the path. The sky is late dusk, deep blue overhead fading to orange at the horizon, with the sun just down; the scene is lit mostly by the lanterns and a cool sky.
>
> Sizes (1 unit = 1 m): pagoda about 30 m tall and 12 m wide at the base, platform 1.5 m high, torii about 6 m tall, pines 8 to 12 m, the whole garden about 80 m across. Eye height 1.7 m.
>
> Deliver, saved in the project: the scene `Assets/Scenes/PagodaGarden.unity` with the walk camera starting at the torii looking up the path; `Captures/turntable.png` of the pagoda; three shots in `Captures/` (from the torii, from the pond's edge, looking up from the steps); and `README.md` in this folder saying what you built, what works and what does not.

## 2. How the run was set up

### 2.1 Model and MCP bridge

`ember/ref/nimo-unity/run-1612/model.cordis.yml` says the model under test was local ERNIE 5.5 Flash served by `bench/serve_best.sh` on port 8000, provider `ernie-local`, model `ernie-5.5`, reasoning effort `low`.

The Unity connection was an MCP bridge, not batch mode and not the CLI directly. The same file adds MCP server `unity` with command `/home/USER/ernie/tools/unity-mcp` and one argument, the project path `/home/USER/bench-iso/cfd8c756a31a/work/project`. The Editor was already open on that project with the Pipeline package installed.

`ember/ref/nimo-unity/run-1612/film/stderr.log` confirms this. It opens with `unity mcp: MCP server started (stdio). Waiting for a client to connect.` It then logs `CallToolRequest` lines from 16:22:13 to 16:43:01. It also logs `No Pipeline instance found for project: /home/USER/bench-iso/cfd8c756a31a/work/project. Make sure Unity Editor is running with the Pipeline package installed.` twice (at startup and again at 16:38).

### 2.2 AGENTS.md rules

`ember/ref/nimo-unity/run-1612/film/AGENTS.md` (1,467 bytes) is the instruction file the model saw. In plain terms:

- Unity 6.3 is already open on `project/`. Drive it with the `unity` MCP tools. Most take `command` plus `args`, with parameter names as listed (for example `output-path`).
- Build in C#. `script_eval` with `{"code": "..."}` runs C# in the editor and returns its value. Helpers are in `project/Assets/Kit/Editor/Kit.cs`: `Kit.Mat`, `Box`, `Cylinder`, `Sphere`, `Group`, `NewScene`, `Save`. For a big build write a static class in `project/Assets/Editor/`, then `script` `recompile`, then eval `return MyBuild.Build();`.
- Working example: `project/Assets/Kit/Editor/Example.cs` (eval `return Example.Build();`). Copy it to start.
- One model alone: eval `return Kit.Turntable("Pagoda");` gives `project/Captures/turntable.png` (4 views plus silhouette) and its real size. 1 unit = 1 m, Y up. Read the size every time.
- The shot: `capture` `game_view` with `{"output-path": "Captures/shot.png"}` (also `scene_view`). After every change: eval `return Kit.Check();` and `console` `get` with `{"level": "error"}`.
- Save with `Kit.Save()`. Unsaved work is lost when the editor closes. `project/Assets/Kit/Runtime/WalkCamera.cs` is a WASD walk camera for explorable scenes. `editor_playmode` enters Play mode.
- After a recompile the editor reloads for about 10–30 seconds. "No Pipeline instance found" then means wait and retry, not that Unity is gone. Write long C# as files with the file tool and keep tool-call arguments short.
- Keep the editor open and its graphics settings as they are.

### 2.3 Tools actually used

`ember/ref/nimo-unity/run-1612/film/events.jsonl` (211,749 bytes, 540 lines) records 125 tool calls in one session. Counted from the `type` and `tool` fields:

- `mcp__unity__script_eval`: 32 calls. These ran `PagodaGarden.Build()`, `Kit.Turntable("Pagoda")`, `PagodaGarden.Pose("torii"|"pond"|"steps")`, `Kit.Check()`, camera reposition evals, and shader reimport evals.
- `mcp__unity__capture`: 18 calls. All were `game_view` with `{"output-path": "Captures/shot_torii.png"|"shot_pond.png"|"shot_steps.png", "width": 1280, "height": 720}`, plus two throwaway small captures `_skytest.png` and `_skyonly.png` (640x360) later deleted.
- `mcp__unity__script`: 8 calls, all `recompile` with `{"focus": true}` or empty args.
- `mcp__unity__console`: 4 calls, `get` with `{"level": "error"}` and `clear`.
- `mcp__unity__editor`: 1 call, `status`.
- `bash`: 24 calls. `ls`, `cat ProjectVersion.txt`, `sleep 12`/`sleep 15` waits for editor reload, `python3` with PIL for sky pixel sampling, and `grep` on `PagodaGarden.cs`.
- `read`: 10 calls, `write`: 3 calls, `edit`: 8 calls. The writes created `Assets/Shaders/DuskSky.shader` and `Assets/Editor/PagodaGarden.cs` and rewrote `README.md`. The edits patched `PagodaGarden.cs` and `DuskSky.shader` in place.
- `mcp__vision__look_at_image`: 16 calls. These viewed `turntable.png`, `shot_torii.png`, `shot_pond.png`, `shot_steps.png` and asked about tiers, sky gradient, framing and broken geometry.
- `read_image`: 1 call. It failed. See section 5.

There were 44 `thinking` lines, 2 `text` lines, 1 `session` line and 1 `final` line with reason `completed`.

Unity was not driven by headless batch mode. The evidence is a long-lived editor plus MCP `script_eval`/`capture`/`recompile`/`console` calls. The `unity` CLI appears only in `ember/ref/nimo-unity/run-1612/film/tests/run.sh` (the kit test script), not as a tool call in `events.jsonl`. The `run.sh` script uses the CLI to create the project, wait for `script recompile_status` and `script eval`, run `capture game_view`, and `console get`. That is a test, not the pagoda run itself. Whether the pagoda editor was opened with `unity open` or another launcher is unverified in the copy. `progress.log` only says `unity editor ready (unity-run-cfd8c756a31a)`.

## 3. What it produced

Copy lists files without `Library/`, `Logs/`, `Temp/` (per the task context; `ls -R` of the copy shows no such folders). Sizes below are disk bytes from `ls -l` and `wc -c` in this folder.

### 3.1 Scene and build

- `film/project/Assets/Scenes/PagodaGarden.unity`, 1,327,172 bytes. The delivered scene. `film/project/Assets/Scenes/SampleScene.unity`, 11,413 bytes, is leftover template sample scene.
- `film/project/Assets/Editor/PagodaGarden.cs`, 20,734 bytes. The whole build. `Build()` makes materials, sky, ground, pagoda, torii, paths, pond, lanterns, trees and walk camera, then saves `Assets/Scenes/PagodaGarden.unity` and returns `Kit.Size` lines plus `Kit.Check()`. Static `Pose("torii"|"pond"|"steps")` sets named camera poses for the three shots. Materials are saved as assets under `Assets/Materials/`.
- `film/project/Assets/Editor/FlyThrough.cs`, 3,959 bytes. Its header says it was added after the run and is not part of ERNIE's build. It renders offscreen frames along a keyframed path. Do not count it as ERNIE output.
- `film/project/Assets/Shaders/DuskSky.shader`, 2,234 bytes. Custom skybox `Custom/DuskSky` with `_TopColor`, `_HorizonColor`, `_BottomColor`, `_SunDir`, `_SunColor`, `_SunSize`.
- `film/project/Assets/Materials/`, 12 saved materials (each with `.meta`): `Bark.mat`, `DarkWood.mat`, `DuskSky.mat`, `Gold.mat`, `Grass.mat`, `LanternGlow.mat`, `MapleLeaf.mat`, `PathStone.mat`, `PineNeedle.mat`, `PondWater.mat`, `RedLacquer.mat`, `RedLacquerDark.mat`, `RoofTile.mat`, `Stone.mat`, `StoneDark.mat` (15 files including shader material; `ls` shows 15 `.mat` names plus `.meta` pairs).

### 3.2 Kit files the model used

- `film/project/Assets/Kit/Editor/Kit.cs`, 9,933 bytes. Helpers: `Mat`, `Box`, `Cylinder`, `Sphere`, `Group`, `Size`, `Turntable`, `Check`, `Save`, `NewScene`. `Turntable` writes 5 panels (front, right, back, left, silhouette) to `Captures/turntable.png`. `Check` reports scene path, renderer/camera/light counts, missing/error materials, objects below ground, and hierarchy roots.
- `film/project/Assets/Kit/Editor/Example.cs`, 3,325 bytes. Three-tier pagoda example. The AGENTS.md says to copy it to start.
- `film/project/Assets/Kit/Runtime/WalkCamera.cs`, 1,808 bytes. WASD walk camera, right-mouse look, Shift run, Q/E down/up, works with old Input Manager or Input System.

### 3.3 Captures and frames

- `film/project/Captures/turntable.png`, 109,673 bytes. Pagoda front/right/back/left plus silhouette.
- `film/project/Captures/shot_torii.png`, 144,222 bytes. From the torii looking up the path.
- `film/project/Captures/shot_pond.png`, 151,204 bytes. From the pond edge, pagoda across water.
- `film/project/Captures/shot_steps.png`, 131,458 bytes. Looking up from the foot of the steps.
- `film/project/Recordings/frames/`, 1,080 PNGs `f_0000.png` to `f_1079.png`. `film/project/Recordings/preview/`, 15 PNGs (`f_0000`, `f_0072`, `f_0144`, `f_0216`, `f_0288`, `f_0360`, `f_0432`, `f_0504`, `f_0576`, `f_0648`, `f_0720`, `f_0792`, `f_0864`, `f_0936`, `f_1008`). These are fly-through frames from the later `FlyThrough.cs`, not ERNIE deliverables. The brief asked for 4 PNGs, which are the ones in `Captures/`.
- `film/README.md`, 4,405 bytes. States the scene path, camera start `(0, 1.7, -37.5)`, capture paths, what is in the scene, what works, and known gaps. It says `Kit.Check()` reports 395 renderers, 1 camera, 29 lights, materials ok, nothing below ground. It says the sky was verified by pixel sampling (top about RGB 6,13,38, horizon about 240,106,40).

### 3.4 Project settings

- `film/project/ProjectSettings/ProjectVersion.txt`: `m_EditorVersion: 6000.3.30f1`.
- `film/project/Packages/manifest.json`: URP 17.3.0, Pipeline 1.0.1, Cinemachine 3.1.8, Input System 1.20.1, plus nav, collab, rider, visual studio, test framework, timeline, ugui, visual scripting.
- `run-1612/progress.log`: version `6000.3.30f1`, architecture `x86_64`, template `com.unity.template.urp-blank` version `17.0.14`, steps template/pipeline/cinemachine/runInBackground done, urpMaterials present, cloud/playerAuth/remoteConfig/cloudSave/vcs skipped (reasons `NO_CLOUD` / `NOT_REQUESTED`).

## 4. How long it took and in how many steps

From `ember/ref/nimo-unity/run-1612/progress.log`:

- `=== studio unity-pagoda 16:13:14 in /home/USER/bench-iso/cfd8c756a31a/work (cap 5400s, MemAvailable 2334 MB)`
- `unity-pagoda exit 0 wall 1870s continues 0`
- `=== done 16:44:38`

So cap was 5,400 seconds, wall was 1,870 seconds (about 31 minutes, about 35% of cap), exit 0, no continuation. The wall clock from 16:13:14 to 16:44:38 is 1,884 seconds; the logged wall 1,870 seconds is the run's own measure. `MemAvailable 2334 MB` was recorded at start.

From `ember/ref/nimo-unity/run-1612/film/events.jsonl`:

- 540 lines total.
- Session id `session-4d227b8f-2318-49e5-badc-6b4da6d9fd72`, cwd `/home/USER/bench-iso/cfd8c756a31a/work`.
- `type` counts: `status` 242, `tool_call` 125, `tool_result` 125, `thinking` 44, `text` 2, `session` 1, `final` 1.
- `status` lines show 1 turn, max step 120.
- Final line reason `completed`. The final text matches `README.md`: scene saved, 4 captures, `Kit.Check()` 395 renderers/1 camera/29 lights/materials ok/nothing below ground, console errors 0.

## 5. What worked, what failed or was worked around

### 5.1 What worked

- Full dusk scene built from primitives and saved. README and final text agree: five-tier red pagoda, platform and five steps, torii, 16-slab stone path plus 4 shore slabs, pond with 26 shoreline stones and transparent water, 8 stone lanterns along the path, 8 lanterns under every eave, 7 pines and 5 maples, ground plane and low wall, walk camera at eye height 1.7 m.
- Build reproduces from scratch with `PagodaGarden.Build()`.
- Checks passed at the end: `Kit.Check()` 395 renderers, 1 camera, 29 lights, materials ok, nothing below ground. `console get error` returned 0 errors at the end. `README.md` and final text both say this.
- Sky is a real shader gradient, not flat colour. The model sampled pixels with PIL many times (bash `python3` calls) and adjusted the shader until top read about RGB 6,13,38 and horizon about 240,106,40.
- Three shots frame the intended subjects (torii framing path, pond foreground with lantern reflections, upward view from steps) and turntable shows five tiers from four views plus silhouette.

### 5.2 Failures and workarounds seen in tool results

- First `PagodaGarden.Build()` eval failed with `Pipeline server returned 400 Bad Request ... Creating asset at path Assets/Materials/RedLacquer.mat failed.` The console then showed `Parent directory must exist before creating asset at Assets/Materials/RedLacquer.mat.` Fix in the copy: `Build()` now creates the folder if missing (`if (!AssetDatabase.IsValidFolder("Assets/Materials")) AssetDatabase.CreateFolder("Assets", "Materials")`). The model also used `edit` to patch this.
- `read_image` on `turntable.png` failed with `model "ernie-5.5" does not declare image input; switch to an image-capable model to read images`. Workaround: all 16 later views used `mcp__vision__look_at_image` with a question per image, plus PIL pixel sampling via `bash` to check sky colours numerically.
- `script recompile` with `{"recompile": true}` failed with `script recompile has no parameter 'recompile'. Valid parameters: focus.` Workaround: subsequent `recompile` calls used `{"focus": true}` or empty args.
- One eval failed with `COMPILATION_ERROR ... error CS0234: The type or namespace name 'Shader' does not exist in the namespace 'UnityEditor'`. Workaround: rewrote the eval to use `Shader.Find` and `AssetDatabase.ImportAsset` without the `UnityEditor.Shader` prefix, then set the skybox shader directly.
- Sky looked washed out / muddy at first. The model iterated: tried gamma-space blend, then changed `DuskSky.shader` to `smoothstep(0.02, 0.38, h)`, reimported the shader shader, recaptured at 640x360 `_skyonly.png` and 1280x720 `shot_torii.png`, and sampled pixels each time. It also changed `_TopColor` from `(0.025, 0.05, 0.15)` to `(0.05, 0.10, 0.28)`.
- Lighting blew out to white blobs at first. The model grepped `LanternGlow|SkyFill|Afterglow|ambient|intensity|range` in `PagodaGarden.cs`, then changed `LanternGlow` emission from `(5.5, 3.1, 1.2)` to `(2.2, 1.15, 0.42)`, raised `ambientSkyColor`/`ambientEquatorColor`, raised `SkyFill` intensity `0.55` to `1.10`, and added a warm `FacadeWash` point light in front of the pagoda.
- Camera framing needed several passes. `Pose()` positions were edited repeatedly (torii behind at z=-41, pond at (-22.5, 1.7, -16) looking at (0, 7, -3), steps at (0, 2.7, -11.5) looking at (0, 12, 0)) with a vision check after each change.
- Editor reloads after each `recompile` (AGENTS.md warns 10–30 seconds). The model `sleep 12`/`sleep 15` in `bash` and retried. `stderr.log` shows `No Pipeline instance found` twice, which AGENTS.md says means wait and retry.
- Throwaway files `_skytest.png` and `_skyonly.png` were created during sky iteration and deleted at the end with `rm -f`.

### 5.3 Known gaps recorded by ERNIE (not failures, stated limits)

From `film/README.md`, "What does not work / known gaps":

- Pond does not reflect the pagoda. Reflections are faked with emissive blobs under a transparent plane. No reflection probe.
- Pagoda is 32.0 m tall and 17.8 m wide at the eaves (12 m walls) rather than exactly 30 m / 12 m. Torii is 5.8 m tall, under ~6 m.
- All geometry is primitives, deliberately blocky. No textures, no sculpted roof tiles.
- Lanterns are emissive boxes, not modelled chochin. No volumetric halo, no bloom/post-processing.
- Point lights have shadows disabled. 29 lights total.
- Static build. No water ripple, no lantern sway, no animation.

## 6. What another model needs to repeat it

Must exist on the machine and in the work dir (all from the files above):

- Unity Editor 6000.3.30f1, x86_64. `ProjectVersion.txt` and `progress.log` agree. `tests/run.sh` header says the kit test needs Unity 6000.3.30f1 plus `unity-cli` signed in with an active licence. The licence state on this machine is unverified from this folder.
- Project template URP blank `com.unity.template.urp-blank` 17.0.14, with Pipeline package `com.unity.pipeline` 1.0.1 and Cinemachine `com.unity.cinemachine` 3.1.8 installed before the model starts (`progress.log` steps 1 and 2 `done`). URP 17.3.0 in `manifest.json`. Cloud-linked packages skipped with `NO_CLOUD`; project had no cloud link.
- Editor open on the project with the Pipeline server reachable over the MCP bridge. AGENTS.md says "Keep the editor open and its graphics settings as they are." The bridge binary in this run was `/home/USER/ernie/tools/unity-mcp` taking the project path as arg (`model.cordis.yml`). The equivalent `unity` MCP server (`unity mcp`) or CLI `unity command` path is unverified as an identical replacement from this folder.
- Kit files in the project before the model starts: `Assets/Kit/Editor/Kit.cs`, `Assets/Kit/Editor/Example.cs`, `Assets/Kit/Runtime/WalkCamera.cs`, plus `Assets/Editor/` folder for the model's own build class. `tests/run.sh` copies `template/Kit` into `Assets/` before opening the editor.
- Graphics on a working GPU. `tests/run.sh` checks `RX 7900 XT` in `Logs/Editor.log` and fails if `GFX1151` (integrated) is used, after starting the editor with `~/ernie/tools/unity-egpu` under `systemd-run`. The pagoda run's GPU is unverified in `progress.log` or `README.md`, but the kit test requires the eGPU path. `progress.log` records `MemAvailable 2334 MB` at start.
- File tools, shell (`bash`), and a vision path for screenshots. ERNIE 5.5 had no image input (`IMAGE_UNSUPPORTED_MODEL` in `events.jsonl`), so it used `mcp__vision__look_at_image` plus PIL pixel sampling. A model with image input can read PNGs directly; see `unity/PLAN.md` for the Qwen4 case.
- Time budget of the same order. ERNIE cap was 5,400 s, wall 1,870 s (~35%). First import, compile, and reload waits are inside that wall. A repeat run that starts from a cold project import will spend more time in first import than this run did (first import time is not broken out in the copy).
- The suite's own Unity tasks T1/T2/T3 were written but never run here (task context; no files for them were found in this folder). Their contents are unverified from this folder.
