# HANDOFF — Wrench (Inkling 2 Mini Wrenched) for a fresh Claude Code session

## 1. What this project is

Wrench: a custom-build workflow for Inkling 2 Mini. The owner's build is **Inkling 2 Mini Wrenched**.
Unofficial build. Based on Inkling 2 Mini by Thinking Machines Lab, the CCORE Inkling 2 Mini 3D Coder
fine-tune and the harness-hub pi adapter. Not affiliated with or endorsed by Thinking Machines Lab,
AMD or CCORE.

- Model: `ccore/Inkling-2-Mini-3D-Coder` (Apache-2.0) as BF16 (`experiments/assets/ccore-bf16`, 25 shards, 50 GB),
  converted to 24-layer Loom NVFP4 GGUF (`experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf`,
  17.6 GB, attention Q8_0) via `experiments/convert-loom-bf16.py`.
- Adapter: `harness-hub/Inkling-2-Mini-pi-adapted` (r=32, alpha=64, scale 2.0) merged in float32 to the 96
  attention tensors via `experiments/convert-loom-bf16-pi.py` → `Inkling-2-Mini-3D-Coder-pi-NVFP4.gguf`.
  Trained on the base model, not on the Coder fine-tune; benefit is measured, not assumed (`docs/notes/T13-NOTES.md`).
- Runtime: AMD hrx-loom 0.2.0 on one Radeon AI PRO R9700 (gfx1201 / RDNA4), ROCm, preset `chat`, DSpark depth 1.
  Card `128k-sampler-pi` (`experiments/build/loom-coder/model-rdna4-markers-128k-sampler-pi.json`), context 131,072,
  `INKLING_LOOM_MEMORY=30gib`, sampler patch (`patches/loom-sampler.patch`).
- Harness: pi 1.7.0 (`tools/pi-1.7.0/node_modules/.bin/pi`), `maxTokens` 32768, `contextWindow` 131072, temperature 1.0.
- Goal: the reasonably best runtime for Three.js, Blender, CAD and Godot generation. One `low` guided
  run per arm; the owner picks follow-ups. No over-benching (owner, `ORDERS.md` scope cut).
- Repo state: local git, one commit `847e831` "Wrench: local workflow for Inkling 2 Mini on AMD Loom with the pi adapter".
  Working tree at handoff has uncommitted edits (see `git status`). This file is the handoff commit.
  GitHub repo `boxwrench/inkling-2-mini-wrench`: made PUBLIC on 2026-12-03 at the owner's instruction (code Apache-2.0, docs/results CC BY 4.0, results site on GitHub Pages from `docs/`). Weights are never in the repo. Godot guard/godot-shot copies for a fresh checkout are in `bench-suite-local/tools/` (README there); the 140 MB engine itself is untracked.

Read first: `README.md`, `ORDERS.md` (newest sections, especially T32–T36, T36 trim, owner method decision),
`LOOM-LEDGER.md`, `EXPERIMENTS.md`, `docs/notes/T28-NOTES.md` … `T36-NOTES.md`, `kit/README.md`, `kit/DISPATCH.md`.
There is no `RUNNING.md` in this tree.

## 2. Rig and how to run

| GPU | systemd user unit | Port | Device id | Card |
| --- | --- | --- | --- | --- |
| GPU 1 (bench) | `inkling-loom-bench` | 18495 | `amdgpu://id/000000e200000081013dbf7dd7035513` | `128k-sampler-pi` |
| GPU 0 (bench2) | `inkling-loom-bench2` | 18496 | `amdgpu://id/000000e20000008053af3edec80b7cca` | `128k-sampler-pi` |
| GPU 0 production | `inkling-loom-coder.service` | 8094 | same as GPU 0 | `128k-sampler` |
| GPU 2 | display card, 2 GB | — | — | — |

Production `inkling-loom-coder.service` on 8094 was stopped by the owner and is enabled at login.
**Ask before restoring/disabling it.** Never use GPU 0 or port 8094 for benches.

Launcher (`experiments/run-loom-coder.sh`): `INKLING_LOOM_DEVICE` required; `INKLING_LOOM_CONTEXT` is
`128k-sampler` or `128k-sampler-pi` (default `128k-sampler`); `INKLING_LOOM_MEMORY` default 28gib, production and benches use 30gib.

T38 (owner starter kit + `guidance_v4`, vision v3 + 480p note, metrics captured). Usage is in the header:
```
bash experiments/run-t38-kit.sh <gpu 0|1> <arm> <kit blender|godot|cad> <level> <cap_s> <wait-for-file>
bash experiments/run-t38-kit.sh 1 bl_t3 blender low 5400
bash experiments/run-t38-kit.sh 0 gd_t3 godot low 7200
```
Writes `bench-runs/capability/t38-<arm>-kit-<level>-vision/` (via `OUT`), logs to
`benchmarks/results/loom-rt/T38/logs/<label>.log` + `.done`, agent dir to
`benchmarks/results/loom-rt/T38/agents/<label>/`, ISO to `benchmarks/results/loom-rt/T38/pi-iso-<label>/`.

T40 (Godot fixed baseline, `guidance_v3`):
```
bash experiments/run-t40-godot-fixed.sh <gpu 0|1> <level> <vision 0|1> <cap_s> [wait-for-file]
bash experiments/run-t40-godot-fixed.sh 1 low 1 7200
```
Label `t40-gd-t3-<level>-vision-fixed` (vision) or `t40-gd-t3-<level>-fixed` (no vision). Same output layout
under `benchmarks/results/loom-rt/T40/logs/` and `benchmarks/results/loom-rt/T40/agents/<label>/`.

Metrics capture: `bench-suite-local/run_pi.sh` `pi_call()` saves `metrics_before.prom` (once) and
`metrics_after.prom` (every call) in each arm work dir from `${MODEL_URL%/v1}/metrics`. `collect.py`
uses the pair for decode tok/s and waste. Always save the pair before concluding a run.

Pi agent dirs: template `benchmarks/results/loom-rt/T28/pi-agent/`. T36 used `benchmarks/results/loom-rt/T36/pi-agent/`
(GPU 0 run: `pi-agent-gpu0`). T38/T40 copy the template and set `baseUrl` per port, `input` `["text","image"]`
for vision else `["text"]`, plus `settings.json` `{"compaction":{"reserveTokens":32768}}`. Never use `~/.pi`
directly; never read `auth.json`.

Images extension `bench-suite-local/pi/ext/keep-last-images.ts` is v3 "show once": an image is kept only in
the first call that has not seen it; later calls replace it with `[image shown once and omitted afterwards]`.
At most 4 fresh images per call. v1 `keep-last-images.v1.ts` (keep last 3) and v2 `keep-last-images.v2-batched.ts`
(batched) are retained for reference. Two measured server facts (`T36-NOTES.md`, `keep-last-images.ts:1-9`):
Loom max 4 images per request (400 `INVALID_ARGUMENT`), and any image in a request kills prefix-cache reuse
(cached 2,048 only; `bl_t3` 5,846,089 prefill for 54,658 decode). Vision therefore inflates wall time; do not
quote vision walls as vision cost without the cache caveat.

Results page: `bench-suite-local/t27_report.py` rebuilds `bench-runs/capability/t27-report.html` in a loop and
is served from `bench-runs/capability/` on port 8098. Rebuild once with `python3 bench-suite-local/t27_report.py --once`.
The v2 page `bench-suite-local/t27_report_v2.py` → `t27-report-v2.html` is awaiting owner/Ember review.

## 3. Key results so far (all one run, one machine; see `README.md` “what we measured”)

| Result | Number | Source |
| --- | --- | --- |
| Matched decode, 1,930 in / 256 out | 110.1 tok/s, TTFT 0.414 s (E013); 109.36 tok/s 30 GiB (E017) | `LOOM-LEDGER.md` |
| Sampler patch (E026) | +12.6–15.7% sampled decode, greedy/sampled identical | `docs/notes/T14-NOTES.md` |
| DSH vs pi, lighthouse `low` | DSH 830 s vs pi 147 s, both 8/8 | `docs/notes/T27-NOTES.md` |
| pi 1.7.0 adapter vs plain Coder, lighthouse `high` 32K out | adapter 8/8 in 776 s (66 steps); plain 8/8 at 2700 s cap (151 steps) | `docs/notes/T28-NOTES.md` |
| Voxel pagoda, pi+adapter | `high` 7/7 in 1,424 s; `low` 6/7 in 58 s | `docs/notes/T29-NOTES.md` |
| Blender `low` (pi+adapter) | `bl_t3` 766 s delivered; `bl_t2` 19/27 in 417 s | `docs/notes/T32-NOTES.md` |
| Blender `high` | `bl_t3` timed out at 5400 s (no MP4); `bl_t2` 26/27 in 3140 s | `docs/notes/T35-NOTES.md` |
| Python movie (derived) | `low` 6/6 in 134 s (22 s); `high` 6/6 in 988 s (60 s) | `docs/notes/T32-NOTES.md`, `docs/notes/T34-NOTES.md` |
| CAD `low`, pagoda | OpenSCAD `cad_t3` 18/24 in 211 s; SolidCraft `cad_sc_t3` 18/24 in 770 s | `docs/notes/T33-NOTES.md` |
| Vision wiring + speed | merged card 108.15 tok/s median = baseline; scores mixed, walls inflated | `T36-NOTES.md`, `benchmarks/results/loom-rt/T36/speed-merged-pi-card.json` |
| Godot T37 (unfixed env) | `t37-gd-t3-low` exit 124 at 7200 s, grade 6/7; vision grade 3/5; both blank/broken (see §4) | `bench-runs/capability/t37-gd-t3-low/gd_t3/grade.log`, `.../t37-gd-t3-low-vision/gd_t3/grade.log` |

No T38/T40 ledger rows exist yet at handoff; do not invent scores. Check `bench-runs/capability/t38-*`,
`t40-*` and `LOOM-LEDGER.md` after the in-flight runs finish.

## 4. Lessons that cost time — do not repeat

- LongCat/OpenCode sessions die on a refused call. A call outside the project (any `/tmp`, `/proc`, `~` or `../`
  path, or a `cd` out of the project) is auto-rejected and the session ends; “skip and continue” is impossible.
  Use only project-relative paths from the project root. If refused, record it and stop. See `ORDERS.md` T29c/T33a3 and `kit/DISPATCH.md` safety rules 1/5.
- Stop runners by PID or by unit name, never by `pkill -f <pattern>` which kills the session itself. Same reasoning for `docker stop` handling in `PAITON-PREP.md`.
- Godot harness (T37 was an unfixed environment): games never exit by themselves (always `--quit-after N`), errors were hidden by `| tail`, and 3D was blank until errors were fixed. T37 grades above are from broken games, not a model ceiling.
  Fixed by the guard at `tools/godot/Godot_v4.7.2-stable_linux.x86_64` with the engine in `tools/godot/engine/`,
  the viewer `tools/bin/godot-shot`, and a "Godot: running and looking" note in `bench-suite-local/run_pi.sh` (`gd_*` arms).
  Use `godot-shot` to look; never build a raw `--write-movie` command; read the trailing `SCRIPT ERRORS FOUND` block; `--headless` renders nothing.
- T38 `bl_t3` hit a client `write EPIPE` at 848 s (exit 1) while the server was healthy (92 requests, 0 cancelled).
  It was set aside as `bench-runs/capability/t38-bl-t3-kit-low-vision-failed-epipe-0912/` and rerun; treat a single EPIPE as transient, check `/metrics` and `pi.err`, then rerun once.
- Vision inflates wall time: any image kills prefix cache (see §2). Early T36 walls (voxel 187 s, lighthouse 767 s, `bl_t3` 3,344 s) are inflated; the owner “true” estimates (~2.4 / 7.5 / 30 min) have no file and must not be quoted as vision cost (`T36-NOTES.md` inflation caveat).
- BF16 weights are required for the build: the exporter reads BF16 safetensors only; quantised-only or GGUF-only flavours cannot be converted.
  Check with `kit/scripts/check-flavour.py <owner/repo>`; see `kit/README.md` §1. The pi delta is ~0.0015 relative, so quant → add adapter → requant would drown.

## 5. In flight at handoff time (state at 2026-12-02T23:03:05-08:00; verify with `ps` and the logs)

The runs below were still active when this handoff was written. Verify at session start with
project-scoped checks (do not use `ps` on other PIDs, do not kill/restart, read-only on the run folders):
```
ls benchmarks/results/loom-rt/T38/logs/ benchmarks/results/loom-rt/T40/logs/
cat bench-runs/capability/t38-bl-t3-kit-low-vision/progress.log
cat bench-runs/capability/t38-gd-t3-kit-low-vision/progress.log
cat bench-runs/capability/t37-gd-t3-low/progress.log bench-runs/capability/t37-gd-t3-low-vision/progress.log
```
- **T38 `bl_t3` kit rerun (GPU 1, port 18495).** `OUT=bench-runs/capability/t38-bl-t3-kit-low-vision/`,
  work dir under `benchmarks/results/loom-rt/T38/pi-iso-t38-bl-t3-kit-low-vision/*/work`, logs
  `benchmarks/results/loom-rt/T38/logs/t38-bl-t3-kit-low-vision.log` + `.done` when finished.
  Check model-side vs tool-wait split via the `metrics_before/after.prom` pair and `collect.py`
  (`benchmarks/results/loom-rt/T38/logs/systemd-run-t38-bl-t3-kit-low-vision.txt` shows the boot). Screenshots must be real PNGs in `bl_t3/` (poster/frames), not placeholders.
- **T38 `gd_t3` kit run (GPU 0, port 18496).** `bench-runs/capability/t38-gd-t3-kit-low-vision/`,
  logs `benchmarks/results/loom-rt/T38/logs/t38-gd-t3-kit-low-vision.log`. Same checks, plus Godot:
  read the trailing `SCRIPT ERRORS FOUND` block in the run logs, and verify screenshots with `tools/bin/godot-shot`
  (2×2 sheet at 854×480); `--headless` shots do not count.
- **T40 `gd_t3` fixed baseline, queued on GPU 1 behind the Blender run.** Expected
  `bench-runs/capability/t40-gd-t3-low-vision-fixed/` (or `t40-gd-t3-low-fixed` if vision 0), logs under
  `benchmarks/results/loom-rt/T40/logs/`. It starts only after the T38 Blender run stops `inkling-loom-bench`
  (see `experiments/run-t40-godot-fixed.sh` wait-for-file); do not start it manually.
- **Report loop.** `python3 bench-suite-local/t27_report.py` (loop → `t27-report.html`) serves `bench-runs/capability/`
  on port 8098. If the page is stale, rebuild with `--once`.
- **Ember page-v2 job.** `bench-suite-local/t27_report_v2.py` → `t27-report-v2.html`, awaiting review.
  Do not replace the live loop output until the owner approves.

## 6. Open decisions for the owner (do not decide alone)

- DSFlash conversion: `Jackrong/Inkling-2-Mini-DSFlash` is already quantised (no BF16). Conversion waits on the
  author’s BF16 checkpoint or a LoRA + base revision (`kit/README.md` §1).
- Gufo DFlash2 drafter: `gufo-org/Inkling-2-Mini-DFlash2` GGUF 0.5B, Apache-2.0, benchmarked only on Strix Halo
  gfx1151; llama.cpp cannot run it; unknown if Loom could use it. Unverified lead; no file in this tree proves it.
- Strix Halo (gfx1151) and RX 7900 XT 20 GB (gfx1100) dispatch (`kit/DISPATCH.md`, `kit/TARGETS.md`) waits for the owner.
  RX 7900 XT 131K will probably not fit (17.6 GB model + ~2.4 GB left); the runbook expects the ladder to stop at 32K or lower.
- Thinking Machines acceptable-use policy: the owner read it (2026-12-02) and raised no concern; still settle licences/weights release before any public publishing.
  (`kit/NOTICE-draft.md`, `PROVENANCE.md`, `docs/notes/T30-NOTES.md` open questions). The adapter/pi/DSH/projector/tokenizer licences are not all stated locally.
- `experiments/assets/ccore-bf16` (25 shards, 50 GB) keep/delete; also `Inkling-2-Mini-3D-Coder-*-NVFP4.gguf` (33 GB) hosting.
- `medium` Blender runs only after vision results are judged; render-and-look extension only if vision helps.
  Owner method is one `low` guided run per arm until then (`ORDERS.md`).

## 7. Worker agents

LongCat is used up. Use the Muse worker (owner approved approvals off with the sandbox on):

```
muse exec --model muse-ember-1.0 --reasoning-effort xhigh --trust-workspace --disable-approval --prompt-file F
```

Without `--trust-workspace --disable-approval` headless `muse exec` exits silently. Keep the hard rules from
`ORDERS.md`: project-relative paths only, never `cd` out, never read `/proc`, `/tmp` or `~`, never inspect other
processes, never read `*/hidden/*`, never read/print `auth.json`, record every run in `LOOM-LEDGER.md` and
`EXPERIMENTS.md`, stop at the task check-in.

## 8. Next steps in order, and do-not list

Next (after verifying §5):
1. Confirm T38/T40 in-flight status via §5 commands; if a run is still going, wait without touching it.
2. Collect finished arms with `bench-suite-local/collect.py`, save notes `T38-NOTES.md` / `T40-NOTES.md`,
   ledger rows (next free E numbers), and `EXPERIMENTS.md` rows.
3. Rebuild the results page (`python3 bench-suite-local/t27_report.py --once`) and add the T38/T40 groups.
4. Owner review of T38/T40 deliverables (frames/poster/MP4, `SCRIPT ERRORS` block, `godot-shot` sheets) before any `medium`/`high` follow-ups.

Do not:
- Start new benches without the owner’s say (one `low` per arm is the method).
- Publish model weights, the pi adapter or the drafter: the repo is public but contains none of them, and their licences are marked "not stated locally" in NOTICE.md.
- Do any Toho-character or Kaiju work: none was done here and it is out of scope.
- Restore/disable `inkling-loom-coder.service` (8094) without asking; never use GPU 0/8094 for benches.
- Re-run a capped arm on your own; record the cap and let the owner decide.

## Report (5 lines, at handoff)

- In-flight status is file-state only; no `ps`/`systemctl` check was run under the write rules, so liveness of the §5 units is unconfirmed.
- T37 grades were read from `grade.log` files under `bench-runs/capability/`; no T37 ledger rows exist yet.
- T38/T40 final scores were not found in `LOOM-LEDGER.md` at handoff; only progress logs and `run.json` exist.
- Owner “true” vision times (~2.4/7.5/30 min) have no file and are flagged as estimates, not measurements.
- Production unit state (8094 stopped, enabled at login) is taken from the task statement, not from a `systemctl` read.

## Status 2026-12-03

Runs finished (all exit 124 at cap, GPU benches idle; n=1 per arm). Results:

| Run | Setup | Grade | Out tok / cache / dec | Model → tool |
|---|---|---|---|---|
| T37 `t37-gd-t3-low` (E052) | `gd_t3`, `low`, no vision, unfixed env | 6/7 unfixed env | 101,525 / 97.5% / 67.8 tok/s | 1.7 m → 118.3 m |
| T37 `t37-gd-t3-low-vision` (E053) | `gd_t3`, `low`, vision, unfixed env | 3/5 unfixed env | 50,882 / 88.3% / 65.8 tok/s | 0.0 m → 120.0 m |
| T38 `t38-gd-t3-kit-low-vision/gd_t3` (E054) | `gd_t3`, kit, `guidance_v4`, vision, `low` | 7/7, 0 script errors | 206,548 / 79.8% / 42.2 tok/s | 3.6 m → 115.7 m |
| T38 `t38-bl-t3-kit-low-vision/bl_t3` (E055) | `bl_t3`, kit, `guidance_v4`, vision, `low` | no auto grade; eye: five-tier night render | 164,139 / 56.5% / 34.3 tok/s | 1.3 m → 88.6 m |
| T40 `t40-gd-t3-low-vision-fixed/gd_t3` (E056) | `gd_t3`, NO kit, fixed tools, `guidance_v3`, vision, `low` | 1/1 NOT a pass (`run/main_scene=""`) | 238,652 / 80.5% / 47.4 tok/s | 3.3 m → 116.7 m |

Ledger rows added: E052–E056 in `LOOM-LEDGER.md` and `EXPERIMENTS.md`; notes in `T37-T40-NOTES.md`; `T36-NOTES.md` single sentence softened.
Report page v2 rebuilt once to `bench-runs/capability/t27-report-v2.html` (131 links, 0 missing); live `t27_report.py` untouched.
Open items unchanged: T38 bl eye-only (no auto grade), T38 bl EPIPE cause not confirmed, T40 main-scene failure, kit-vs-no-kit confounded, no `medium`/`high` follow-ups without owner.
- **T46-T48 (2026-12-03):** showpiece high vs low, stop wording fix (floor2/v2), shader cottage and an Ember reference run are on the hosted page and in ledger E060-E062. Ratio sweep (30/70/90 phases, floor) still untested.
- **Production insights** are kept in `PRODUCTION-INSIGHTS.md` (what to adopt, caveats, to-do, open questions, dated log). Add to it as results land.

## Status 2026-12-03/04 – Qwen4

- `qwen4/` folder: `FACTS.md` (model card facts), `PLAN.md` / `README.md` / `RESULTS-TEMPLATE.md` (plan and template), `NOTES.md` (dated entries), `configs/` (`pi-models.json`, `qwen4-low.cordis.yml`), `scripts/` (`start-qwen4.sh`, `smoke.py`, `depth-curve.py`, `run-qwen4-*.sh`), `results/` (`setup-log.md`, `speed.md`, `runs-low.md`, `byeye.md`, `RESULTS.md`, smoke and depth-curve jsonl, `logs/`, pi-iso work dirs, `systemd-run-*.txt`), plus `ember/` prompts and outputs.
- Servers: started by the owner's assistant as transient units `qwen4-bench` on port 18497 and `qwen4-bench2` on 18498, stopped by `systemctl --user stop` (as stated in setup-log and bench logs; no bench was run in this docs task).
- Ledger rows added: E064 (setup and same-method depth curve) and E065 (five low-effort pi runs with S4r) in `LOOM-LEDGER.md` and `EXPERIMENTS.md`; insights in `PRODUCTION-INSIGHTS.md`; notes in `qwen4/NOTES.md`. Evidence files are named in each row.
- High-effort runs in progress when `qwen4/results/runs-low.md` was written: Qwen showpiece at high (GPU 0), and shader space, lighthouse, voxel pagoda, shader cottage at high with more generous caps (GPU 1). Logs `qwen4/results/logs/q4-shader-space-S4r-high.log` and `q4-showpiece-S4r-high.log` have no `.done` file at last check. Results not recorded; do not invent them.
- Open decisions for the owner: separate repo for Qwen or keep on the existing page; a Loom port for Qwen4; a HIP/ROCm build; a DSH leg (config composes, no DSH task run yet).
- **W4 (2026-12-04): Qwen moved to its own repo.** Qwen work now lives at https://github.com/boxwrench/qwen4-35b-a3b-wrench and https://boxwrench.github.io/qwen4-35b-a3b-wrench/ (local checkout `/home/boxwrench/models/qwen4-35b-a3b`). The old `qwen4/` folder here is to be removed once the in-flight high-effort runs finish. The Qwen repo's scripts need `INKLING_REPO` pointing at this repo for the harness.
- **Qwen4 handoff (2026-12-04):** see https://github.com/boxwrench/qwen4-35b-a3b-wrench/blob/main/HANDOFF.md for running tasks, the queue and open questions. In this repo: the `pymovie3d` arm (`bench-suite-local/pymovie3d/`, arm in `bench-suite-local/run_pi.sh`) is committed once the running Qwen film run ends; do not edit `run_pi.sh` while it runs.
