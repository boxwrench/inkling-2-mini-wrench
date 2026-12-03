# Model and harness bench plan (trimmed 2026-12-01)

Goal: pick the reasoning level, then see whether Paiton Inkling-2-Mini or the pi adapter is worth switching to, on speed (decode, prefill), tokens per task and task quality, using the owner's suite. This serves one decision per stage; nothing runs past a stage's decision. The owner wants the reasonably best runtime for the intended work, not diminishing gains.

## Where things run

Everything runs here on Nautilus. Nimo was the reference box only: its ERNIE results are the comparison, and nothing in this plan touches Nimo's services, GPU or port 8000. Read from Nimo only (read-only `ssh nimo` / `rsync`), and only for step 1 below.

- **Models:** Coder on Loom is `127.0.0.1:8094` (GPU 0, production). Paiton Inkling goes on GPU 1. DSH (`dsh` here) points straight at them.
- **Local setup (do first, one-off, gate for every stage):**
  1. `rsync -a nimo:ernie/bench/suite/ bench-suite/` (about 570 KB: scripts, task briefs, graders). Keep it unmodified in `bench-suite/`; put every change in `bench-suite-local.patch` (a diff against the copy) so the method stays the owner's. Hidden graders are in the tree: **never read `*/hidden/*` during a run**, and tell no agent to.
  2. Tools here: `dsh`, `blender` (snap, **5.3.0**; the suite was written for 5.2 LTS), `google-chrome`, `ffmpeg`, `solidcraft-cli`. Missing: `godot`, `openscad`, and the grader Python venv. Do not install Godot or OpenSCAD: skip `gd_*` and `cad_t*`. Create the venv: `python3 -m venv ~/.venvs/bench && ~/.venvs/bench/bin/pip install manifold3d==3.5.5 numpy==2.5.5 rtree==1.4.1 scipy==1.18.1 trimesh==5.2.2`.
  3. Make the runner work locally: `run_capability.sh` hardcodes `$HOME/ernie`, `~/bench-iso`, `ssh nautilus` for SolidCraft, and `ENV_NOTE` lists tools. Point paths at this project's `bench-runs/` and `~/bench-iso`, replace the ssh hop with local `solidcraft-cli`, and edit `ENV_NOTE` to the tools actually present. Record each change in the patch.
  4. **Grader sanity gate:** copy one finished ERNIE arm per grader type from Nimo (`~/ernie/data/run/capability/<run>/bl_t1`, `bl_fix`, `cad_sc_t1`) into `bench-runs/reference/` (these are outputs, not graders), run the local grader on each, and compare with that arm's `grade.log` on Nimo. Same score, or explain the difference (Blender 5.3 vs 5.2). If a grader cannot reproduce, drop that arm and say so.
- **Arms used (trimmed):** `lighthouse` (the representative task, cap 45 min), `bl_t1` (spec scene, 4 min reference) and `bl_fix` (repair, 13 min reference). Dropped: `cad_sc_t1` (SolidCraft needs MCP wiring that is not set up here), `voxel_novision` (56 min, judged by eye), Godot and OpenSCAD arms. One run per arm; repeat only an arm a conclusion depends on.

## The `lighthouse` arm (owner's prompt, verbatim)

> Create a single self-contained HTML file with a real-time 3D scene in three.js: a lighthouse on a rocky island surrounded by an animated ocean. Waves roll and break against the rocks, the lighthouse beam sweeps across the water, and the sky moves from sunset into night with stars. The camera slowly orbits the island, and the user can also drag to orbit and scroll to zoom. Make it beautiful and atmospheric, fill the window, and run smoothly.

Brief file `bench-suite/capability/lighthouse/tasks/lh_t1.md` holds that text exactly, after the suite's usual `ENV_NOTE` (edited to the tools present, plus one line: three.js r160 core module is at `./vendor/three.module.min.js`, copied into the work dir). No hidden grader. After the arm ends, `bench-suite-local/lighthouse/check_lighthouse.py` loads the produced HTML in headless Chrome (the same way `benchmarks/quality.py` renders previews) and records pass/fail on: one HTML file; no console errors; canvas fills the window; frames change over time (ocean and camera animate: pixel difference between captures 1 s apart); a captured frame at about 5 s and one after the sky should have darkened (the checker may advance time with a documented URL or `Date`/rAF hook only if the page exposes none; otherwise capture at 5 s, 60 s, 120 s and report what is visible); drag orbits (simulated mouse drag changes the frame); wheel zooms; average frame time over 10 s in headless Chrome (software rendering, so compare models only against each other). Screenshots are saved next to the result and **Claude reviews them by eye** for: lighthouse and island present, waves at the rocks, beam visible and moving, sunset to night with stars, atmosphere. The score is the checker's pass count plus Claude's 0-5 visual rating per item; report both, never merged.

## Rig: GPU 0 is the daily driver, GPU 1 is the bench

- GPU 0 runs production (`inkling-loom-coder.service`, 8094) for interactive DSH. DSH Web now points at it (`dsh-inkling.yml`; Q4 fallback kept as `dsh-inkling-q4-fallback.yml`). Benchmarks never use it.
- GPU 1 (device `amdgpu://id/000000e200000081013dbf7dd7035513`) hosts a bench instance of the same Coder build: transient unit `inkling-loom-bench`, `INKLING_LOOM_CONTEXT=128k-sampler`, `INKLING_LOOM_MEMORY=30gib`, preset `chat`, port **18495**. Check GPU 1 is under 2 GiB used before starting; if another workload holds it, log "not run" and stop (the H3 service comes and goes). Point the level patches `bench-suite/models/inkling-coder-{low,high}.cordis.yml` at `http://127.0.0.1:18495/v1`.

## Stage 0 — Reasoning level (Coder, GPU 1 bench instance)

Question: which reasoning effort gives the best quality per wall minute? The owner expects `low` (the suite's own measured default).
- Run `low` on `bl_t1`, `bl_fix` and `lighthouse`. **The `high` run is deferred (2026-12-01, owner agreed to bring Stage 1 forward):** stop after lighthouse at `low`, run Stage 1, and only run `high` afterwards on the winning model's lighthouse if its `low` result is poor or the runaway-step behaviour (below) needs a comparison. `medium` is skipped; `none` is not valid in DSH.
- Record per arm: grader score or checker pass count (plus Claude's lighthouse visual ratings), wall time, output tokens, tool calls, continues, decode tok/s from the bench instance's `/metrics`.
- Watch for runaway steps: `bl_fix` at `low` showed a single step that kept decoding (about 60 tok/s at 45K context) for more than 25 minutes with no output logged. After it ends, read the text it produced, and check on the bench Loom whether an aborted client request keeps decoding (`CLOSE-WAIT` connection plus `active_requests` above 1 in `/metrics`).
- **Decision:** `low` unless it fails an arm that `high` passes, or `high` produces a clearly better lighthouse for less than about 2x the time. If so, repeat that one arm at both levels before deciding. Then set the chosen level as the DSH default (already `low` in `dsh-inkling.yml`).

## Stage 1 — Paiton Inkling-2-Mini against the Coder (GPU 1), brought forward

The production question: the Coder (3D-code fine-tune) may be weaker at agentic repair loops than the base model, and Paiton serves the base model faster. Only Paiton needs new runs: the Coder's numbers are Stage 0's `low` runs.
- Stop the bench Loom instance (`systemctl --user stop inkling-loom-bench`), then start Paiton on GPU 1 with `experiments/run-paiton-inkling.sh` (prepared in `PAITON-PREP.md`; `PAITON_MODE=w3`, the 3-bit fast profile, port 8195). Pin image digest and flags in the ledger. Paiton runs the base model, not the Coder; the w3 profile uses 3-bit experts and a relaxed draft check, so it is not the publisher's exact weights. Run `fast` or `default` only if `w3` fails quality but speed is otherwise attractive.
- **Reasoning level must be proven to reach Paiton:** DSH sends `reasoning_effort` at the top level; Paiton's README documents `chat_template_kwargs.reasoning_effort`. Before any arm, send the same prompt at `low` and `high` through the DSH patch (as T9 did with a stub server) and compare reasoning lengths; if they are equal, find the setting that makes DSH's level reach the server (an `extraBody`-style patch option, or a proxy) and note it. Paiton's default is `high`, so an unsent level would silently measure the wrong thing.
- Speed: `benchmarks/compare.py` on both endpoints (1,930 prompt, 256 output, median of 3; Loom bench numbers are in Stage 0 or E013 for the matching build), and one cold 8K and one cold 32K prompt for time to first token.
- Arms: `lighthouse`, `bl_t1`, `bl_fix` at `low`, one run each. Report the same fields as Stage 0 plus any runaway step.
- **Decision:** switch only if Paiton matches the Coder on the arms and is clearly faster per task. If the Coder wins lighthouse but Paiton wins the agentic arm, report that split and let the owner choose by workload.

## Stage 2 — pi adapter (only if the owner asks after Stage 1)

Same trimmed arms. `run_pi.sh` and its dry run exist (`docs/notes/T12-NOTES.md`). The pi-adapted model is base Inkling plus a LoRA; it needs the Q4 base GGUF plus the F16 LoRA on llama.cpp (card warns about low-bit drift) or the stacked-adapter Coder GGUF exported in T13 (never loaded on a GPU). Controls: Coder under pi without the adapter, adapter under pi at `high` and `low`. Decision: tokens per solved arm and wall time at equal score, and pi against DSH for the Coder.

## Parked (do not start without new evidence)

Long-context attention and KV tuning (revisit only if real DSH session logs show typical context above about 32K and a measured attention-kernel gap), fp8 KV, lower-bit attention weights, drafter work, Q8, further Loom schedule work, git and docs polish until the end.

## Reporting

One table per stage in `LOOM-LEDGER.md`, raw runs under `bench-runs/`, lessons in `BENCH-LESSONS.md`.
