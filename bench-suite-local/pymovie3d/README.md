# pymovie3d — Python 3D animated pagoda movie with sound

A derived pi arm, parallel to `pymovie` (the Python 2D pagoda movie). The model must write
Python scripts and run them headless to produce a real 3D animated pagoda film with a generated
soundtrack, no generative models.

## How it works

- `prompt.txt` is the model brief: build a real 3D scene and project it through a camera
  (Blender `bpy` with EEVEE or Cycles on the CPU is the natural tool, or a self-written
  renderer), tell a story (arrival or awakening, transformation, climax, resolution) in at least
  five distinct camera shots with both wide and close shots, add a generated soundtrack (Python
  `wave` or ffmpeg), and deliver `pagoda_movie_3d.mp4` (video and audio streams, 20-90 s,
  at least 854x480; 720p is not required) plus scripts and a `README.md`.
- `check_pymovie3d.py` is the checker, modelled on `bench-suite-local/pymovie/check_pymovie.py`.
  It scores 9 checks: MP4 exists, video stream, audio stream, duration 20-90 s, resolution at
  least 854x480, audio not silent (mean volume above -50 dB), README present, at least one `.py`
  script present, and a contact sheet saved. It also reports a crude "is it really 3D" signal
  (scripts mention `bpy` or a camera/projection matrix) in the JSON and on stdout as
  informational only, not scored. It writes `pymovie3d_checks.json` and
  `pymovie3d_contact_sheet.png` in the arm dir and prints `pymovie3d-check: PASS n/9`.
- `bench-suite-local/run_pi.sh` wires the arm like `pymovie`: cap 7200 s, prompt from the file
  above with the shared `ENV_NOTE`, and a `run_scene_check` entry that runs the checker and greps
  `^pymovie3d-check:`. `pymovie` has no chrome-shot/blender AGENTS.md note, so `pymovie3d` gets
  none either. `pymovie` is not in the default `ALL` list, so `pymovie3d` is not added there either.

## How to run

Owner launcher in the Qwen repo (example label `S4r`):

```sh
scripts/run-qwen4-bench.sh <label> pymovie3d S4r high 7200
```

Directly with the pi harness (cap 7200 s, prompt is `ENV_NOTE` plus `prompt.txt`):

```sh
MODEL_ID=<id> LABEL=<label> ARMS="pymovie3d" THINKING=high bash bench-suite-local/run_pi.sh
```

To check a finished arm dir by hand:

```sh
python3 bench-suite-local/pymovie3d/check_pymovie3d.py <arm-dir>
```

## What is unverified

No model run has produced a `pymovie3d` film yet, so the full path (model scripts, Blender
headless CPU render, ffmpeg assembly, checker PASS) is unverified. CPU Blender render time,
frame/sample counts that fit the 7200 s cap, and the 20-90 s / 854x480 thresholds against a real
render are all untested. The "is it really 3D" signal is a cheap text search, not a geometric
proof, and the contact sheet still needs a human look. Syntax was verified with `bash -n` on
`run_pi.sh` and `python3 -m py_compile` on the checker only.
