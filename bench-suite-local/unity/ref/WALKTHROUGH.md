# Automatic walkthrough video for any Unity scene (U3)

Every Unity run gets a walkthrough video made AFTER the run by the
harness, not by the model, with no play mode needed. Files:

- `bench-suite-local/unity/WalkthroughTool.cs`: the Editor script.
  Copy it into `project/Assets/Editor/` and call
  `WalkthroughTool.Render(string outDir, int fps, int seconds, int
  width, int height)`. It is namespace-free like `ShotTool.cs`.
- `bench-suite-local/unity/tools/unity-walkthrough`: the wrapper.
  Run it as `unity-walkthrough <project-dir> <out-mp4> [seconds]
  [fps] [WxH]` (defaults 24, 24, 1280x720).

## How it works

`WalkthroughTool.Render` opens nothing itself; the scene must
already be open. The wrapper `unity-walkthrough`:

1. Starts the live bridge with `unity-live-start` when it is not
   running, and stops it only when it started it (trap on exit).
2. Copies `WalkthroughTool.cs` into `Assets/Editor/` when missing.
3. Recompiles: asks for an asset refresh when the group exists
   (best effort) and polls the console for compile errors.
4. Opens the main scene when no scene is open: the first `.unity`
   under `Assets/Scenes` that is not `SampleScene` when present,
   else the first `.unity` there. The call goes through
   `WalkthroughTool.EnsureScene`, which itself checks the active
   scene, so a wrong name here still leaves Render able to run.
5. Calls `WalkthroughTool.Render` with frames under
   `Captures/walkthrough-frames` (project-relative, resolved
   against the project root). It retries while the editor is
   still settling, like `unity-capture`, and looks for
   `WALKTHROUGH-DONE`.
6. Encodes the PNG frames with `ffmpeg` to `yuv420p`, `crf 20`,
   `faststart`, and writes a poster jpg beside the mp4 from the
   frame at 40 percent. It removes the frames folder after a
   successful encode unless `KEEP_FRAMES=1`, and prints the final
   file size and duration.

`Render` builds its path from the scene:

- Bounds of all visible Renderers (enabled, active in hierarchy).
  Outliers far from the median centre are ignored, so stray
  objects outside the ground do not stretch the orbit.
- Hero point: the point the MainCamera-tagged camera looks at
  (first physics hit along its forward ray), else the bounds
  centre. UNVERIFIED: the brief wording points at the MainCamera
  position itself; this build uses the looked-at point because a
  push-in toward the subject reads better. Mark verified status
  after a first live run (see limits).
- Five beats of equal length, smootherstep eased, look targets
  blended: wide slow orbit at 25 percent of the bounds radius
  height, push-in toward the hero point, low sweep at eye height
  1.7 metres along the longest axis, close dolly near the highest
  object, rise and pull-back to the opening frame.
- Never inside geometry: each desired camera spot is pulled back
  along the ray from the look target when that ray is blocked,
  and clamped above the ground.
- Post-processing: the temporary camera sets
  `UniversalAdditionalCameraData.renderPostProcessing` to true
  and copies the main camera settings where one exists (field of
  view, background, culling, HDR, shadows, antialiasing, volume
  mask). Frames go through `camera.Render`, `ReadPixels`,
  `EncodeToPNG` into a RenderTexture at the requested size, with
  no Game view dependence.
- Progress: one `frame N/M` line per frame, then
  `WALKTHROUGH-DONE <dir>`. The temporary camera and texture are
  destroyed in a finally block; the scene is left unmodified and
  not dirty.

Callable through the live bridge with the script eval style the
existing tools use, with a menu fallback (`Tools/Walkthrough/Render`)
and a batch entry (`RunFromBatch` with `-walkDir -walkFps
-walkSeconds -walkW -walkH -walkScene`) for the recompile path.
UNVERIFIED: the exact eval command name on this install. Check
with `unity commands --grep eval` and `unity commands --grep
script` before the first run, and say in the run log which
spelling was verified.

## Limits

- Edit-mode rendering. Nothing advances: `Animator` states,
  `MonoBehaviour.Update`, scripted motion, and particle
  simulation do not tick while frames are rendered. A still pose
  from the saved scene is what moves through the beats.
- Particles UNVERIFIED: expect existing particle systems to show
  in their saved pose but not to simulate or emit across frames.
  Mark as unverified until a live run renders a scene with active
  particles and the frames are inspected. If they come out frozen
  or empty, that is the expected limit; the walkthrough still
  shows the static scene.
- Physics colliders drive the pull-back; geometry without
  colliders cannot block the ray, so the camera can pass through
  mesh without a collider. Low ground clamp keeps it above the
  bounds minimum by half a metre.
- Bounds heuristic is simple median outlier rejection; a scene
  with two far-apart clusters can pick a centre between them.
- Sizes are even-only for `yuv420p`; odd widths or heights are
  rejected. The wrapper validates fps, seconds and sizes before
  the bridge starts.

## Add the call to the run finisher

In `bench-suite-local/run_pi.sh`, in the `unity_pagoda` finisher
after the model ends and before the live bridge is stopped, call
`tools/unity-walkthrough` for the project and save the mp4 and
jpg into the run results folder. Reference patch:

- `bench-suite-local/unity/ref/run_pi.walkthrough.patch`: makes
  the `unity_pagoda` finisher call `unity-walkthrough` for
  `$d/project` to `$d/Captures/walkthrough.mp4` (poster jpg
  beside it) and logs failures to the arm log without failing
  the arm. Apply only when no run is using `run_pi.sh`. The
  patch was built by copying `run_pi.sh` to
  `bench-suite-local/unity/ref/run_pi.copy4.sh`, editing the
  copy, `diff -u`, fixing the two path lines, and `bash -n` on
  the copy; `run_pi.sh` itself was not edited.

Manually, insert before the `unity-live-stop` line:

```sh
if [ "$a" = unity_pagoda ]; then
  if ! unity-walkthrough "$d/project" "$d/Captures/walkthrough.mp4" >> "$d/walkthrough.log" 2>&1; then
    log "unity_pagoda: walkthrough failed - see $d/walkthrough.log"
  fi
fi
```

Failures are logged to the arm log and never fail the arm.

## Relation to the model brief

The model brief for new Unity scenes also asks for a short camera
walk-through (Cinemachine or scripted walk camera). That is a
model-built feature inside the scene, so each run shows its own
camera idea. `unity-walkthrough` is the harness counter-part: it
gives every run a comparable walkthrough video made the same way
after the model ends, so runs can be compared on the same
footing. Neither replaces the other; keep the brief walk-through
and add the harness video.

## Verified / unverified in this task

- Checked in this task: `bash -n` on `tools/unity-walkthrough`
  and on the finisher copy; new files contain no home, temp, or
  absolute user paths (only `$HOME` style references and POSIX
  devices, matching the existing wrappers); patch path lines
  point at `bench-suite-local/run_pi.sh`.
- NOT checked in this task (nothing was launched): the Editor,
  the live bridge, `ffmpeg` encode, and any model call were not
  run, so `WalkthroughTool.cs` was not compiled by Unity and no
  mp4 or jpg was produced. First live run must prove: bridge
  READY, zero compile errors with the tool in place, frames
  `1/N` to `N/N` plus `WALKTHROUGH-DONE`, a `yuv420p` mp4 with
  faststart plus a poster jpg, and the hero and orbit choices
  above on a real pagoda scene.
