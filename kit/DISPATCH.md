# Dispatch runbook: Wrench on Strix Halo and RX 7900 XT

Part of **Wrench: a custom-build workflow for Inkling 2 Mini**. The owner's build is **Inkling 2
Mini Wrenched**.

Unofficial build. Based on Inkling 2 Mini by Thinking Machines Lab, the CCORE Inkling 2 Mini 3D
Coder fine-tune and the harness-hub pi adapter. Not affiliated with or endorsed by Thinking
Machines Lab, AMD or CCORE.

This file is self-contained. It is written for a LongCat agent on the **target machine**, not for
the machine where the workflow was developed. It runs nothing on its own; a person dispatches it.
Everything below is a command to run or a fact to record.

The workflow itself (what each step produces, and the commands being wrapped here) is
[`README.md`](README.md). The target table and the per-target checklists are
[`TARGETS.md`](TARGETS.md). Read those two first.

## Phases and order

- **Phase A: Strix Halo (gfx1151, unified memory).** Run this first, alone.
- **Phase B: RX 7900 XT 20 GB (gfx1100).** A separate second phase on the same box if the card is
  installed there. The owner will say how it is attached.

**Never run both phases at once.** Finish A (including stopping its server and writing its result
file) before starting B.

Pick the phase label and target string:

| Phase | Target label for `--device-note` | `amdf-info` target | Result file |
| --- | --- | --- | --- |
| A | `Strix Halo (gfx1151)` | `gfx1151` | `TARGET-RESULT-strix-halo.md` |
| B | `RX 7900 XT 20 GB (gfx1100)` | `gfx1100` | `TARGET-RESULT-rx-7900-xt.md` |

## Safety rules (apply to both phases)

1. **Project-local files only.** Work from the project root (the folder containing `kit/` and
   `experiments/`). Put every scratch file under `benchmarks/results/wrench-<phase>/`. **Never
   read or write `/tmp`.** If a tool needs a short temp path (Chrome's singleton socket limit is
   about 108 characters), use `export TMPDIR="$PWD/benchmarks/results/wrench-<phase>/tmp"` and
   `mkdir -p "$TMPDIR"` before the run.
2. **No `sudo`, no system changes.** Install into a new venv in a new folder. Do not edit system
   configs, do not change the boot GPU, do not mount or unmount anything.
3. **Do not touch what is already running.** Do not stop, restart, reconfigure or inspect another
   user's services, GPUs or ports. If the GPU is busy, or more than 2 GiB of its memory is used
   before you start, **stop and report**. The only commands in this runbook that look at the rest
   of the machine are the read-only pre-flight ones in step 1.
4. **Never print credentials.** Do not read or print `~/.pi/agent/auth.json`, API keys, tokens or
   passwords. If a command's output contains one, do not copy it into the result file.
5. **A refused call can end the whole agent session, so never make one.** With OpenCode, a call
   outside the project folder (any `/proc`, `/tmp`, `~` or `../` path, or a `cd` out of the
   project) is auto-rejected and the session dies, so "skip and continue" is not possible. Use
   only project-relative paths from the project root. Never `cd` out of it, never inspect other
   processes, and never run `ps` on someone else's PIDs. Write the result file as you go, so a
   dead session still leaves a record. If a refusal does happen and the session survives, record
   the exact refusal and stop the phase. Never retry a refused path or route around it.
6. **Stop conditions.** Stop the phase and report if any of these happen: the GPU is busy; the
   target has no Loom support; a supplied model file fails its checksum; the server will not boot
   at any context; free GPU memory is below 1 GiB at a step; a permission refusal you cannot work
   around; or the full bench fails twice. Quote the exact error.

## 1. Pre-flight (read-only)

Run these and record the output in the result file. Do not change anything.

```bash
cd <project root>
mkdir -p benchmarks/results/wrench-<phase>
rocm-smi
rocm-smi --showmeminfo vram
df -h .
python3 --version
node --version; npm --version
google-chrome --version 2>/dev/null || true
pi --version 2>/dev/null || true
dsh --version 2>/dev/null || true
rocm-smi --version 2>/dev/null || true
ps aux | grep -Ei 'loom|dsh|paiton|python|node' | grep -v grep
systemctl --user list-units --type=service --state=running
```

If a Loom venv already exists, also run:

```bash
experiments/assets/loom-base/venv/bin/amdf-info --format=json
```

Otherwise run it right after step 2 and record it there. Record: the GPU target string, the device
id, the memory pool size and free memory, disk free, ROCm/Python/Node/pi/DSH/Chrome versions, and
what else is using the GPU or the box.

**Strix Halo note.** The GPU is unified with system RAM. `amdf-info --format=json` reports a
`system` memory pool; the display and every other process share it. Record `MemAvailable` and
leave room for the display and anything else running.

**RX 7900 XT note.** 20 GB is the card. The 17.6 GB model leaves about 2.4 GB for KV, activations
and Loom's pool, so 131K will not fit. Expect to stop the ladder at 32K or lower; see
[`TARGETS.md`](TARGETS.md#fit-estimates-labelled-estimates-not-measurements).

## 2. Install Loom (new venv, new folder)

```bash
python3 -m venv experiments/assets/loom-base/venv
experiments/assets/loom-base/venv/bin/pip install 'hrx-loom[hf]==0.2.0'
experiments/assets/loom-base/venv/bin/pip show hrx-loom | sed -n '1,2p'
experiments/assets/loom-base/venv/bin/amdf-info --format=json
```

`experiments/assets/loom-base/venv` is the path the project launcher expects. This is a new venv
in a new folder; it changes nothing system-wide.

Get the device id for the phase target and export it for the rest of the phase:

```bash
DEV=$(experiments/assets/loom-base/venv/bin/amdf-info --format=json | python3 -c '
import json, sys
target = sys.argv[1]
gpus = [e for e in json.load(sys.stdin).get("endpoints", []) if e.get("gpu", {}).get("target") == target]
if not gpus: sys.exit(1)
if len(gpus) > 1: print("note: several matching GPUs; using the first", file=sys.stderr)
print("amdgpu://id/" + gpus[0]["id"])' <target>)
echo "$DEV"
```

Use `<target>` = `gfx1151` for phase A and `gfx1100` for phase B. If no matching GPU is listed,
**stop and report**; quote the `amdf-info` output. That is the "no Loom support" case.

If `loom-serve` is missing or refuses to run, **stop and report** with the exact error.

## 3. Get the model files and verify checksums

The owner supplies the source path or a copy command. **This runbook never downloads weights
without the owner's command.** A working set is:

- the exported Coder GGUF, `Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf` (or the stacked
  `...-pi-NVFP4.gguf`), placed in `experiments/build/loom-coder/parameter/`;
- the base Inkling Loom package (for the DSpark drafter and the BF16 projector), placed in
  `experiments/assets/loom-base/model/`;
- the CCORE merged BF16 source, `experiments/assets/ccore-bf16/`, if the owner wants the export
  recipe rerun rather than the exported GGUF;
- the pi adapter, `experiments/assets/pi-adapter/`, if the stacked build is wanted.

Copy them with the owner's command, for example:

```bash
cp -a <owner-source>/ccore-bf16 experiments/assets/ccore-bf16
cp -a <owner-source>/loom-base/model experiments/assets/loom-base/model
cp -a <owner-source>/pi-adapter experiments/assets/pi-adapter
```

Then verify everything `experiments/assets/checksums.json` lists (paths are relative to
`experiments/assets/`):

```bash
python3 - <<'PY'
import hashlib, json, os
root = 'experiments/assets'
man = json.load(open(os.path.join(root, 'checksums.json')))
bad = 0
for rel, meta in man.items():
    p = os.path.join(root, rel)
    if not os.path.exists(p):
        print('MISSING', rel); bad += 1; continue
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    ok = h.hexdigest() == meta['sha256'] and os.path.getsize(p) == meta['bytes']
    print(('OK  ' if ok else 'BAD '), rel)
    bad += 0 if ok else 1
print('bad:', bad)
PY
```

Any `MISSING` or `BAD` line: **stop and report**. The exported Coder GGUF and the pi GGUF are not
in `checksums.json`; record their `sha256` and size in the result file instead.

Link the drafter and projector into the card's parameter directory under the names the card
expects:

```bash
mkdir -p experiments/build/loom-coder/parameter
ln -sf "$PWD/experiments/assets/loom-base/model/parameter/dspark-Inkling-2-Mini-Q8_0.gguf" \
  experiments/build/loom-coder/parameter/
ln -sf "$PWD/experiments/assets/loom-base/model/parameter/mmproj-BF16.gguf" \
  experiments/build/loom-coder/parameter/mmproj-Inkling-2-Mini-BF16.gguf
ls -l experiments/build/loom-coder/parameter/
```

## 4. Launch with a context ladder

The ladder is **8K, 32K, 64K, 131K**. The kit ships the 32K and 131K sampler cards; make the two
missing sampler cards from the 32K one by changing only `context_capacity`:

```bash
python3 - <<'PY'
import json
src = 'experiments/build/loom-coder/model-rdna4-markers-sampler-32k.json'
for ctx, name in [(8192, '8k'), (65536, '64k')]:
    d = json.load(open(src))
    for p in d['presets'].values():
        p['execution']['context_capacity'] = ctx
    out = f'experiments/build/loom-coder/model-rdna4-markers-sampler-{name}.json'
    json.dump(d, open(out, 'w'), indent=2)
    print('wrote', out)
PY
```

Set the memory budget. Start conservative and leave at least 1 GiB free:

- **Phase A (unified memory):** `MEM=$(( $(awk '/MemAvailable/{printf "%d", $2/1048576}' /proc/meminfo) - 8 ))gib`
- **Phase B (20 GB card):** `MEM=17gib`

If a boot fails with a memory error, lower `MEM` by 2 GiB and retry that step once. Record the
value you used.

For each context in `8k 32k 64k 128k`, start the server, wait for it, run the quick check, record
memory, then stop it before the next step:

```bash
CTX=8k
CARD="experiments/build/loom-coder/model-rdna4-markers-sampler-${CTX}.json"
UNIT="wrench-<phase>-${CTX}"
systemctl --user reset-failed "$UNIT" 2>/dev/null || true
systemd-run --user --unit="$UNIT" --working-directory="$PWD" \
  "$PWD/experiments/assets/loom-base/venv/bin/loom-serve" \
  --model="$CARD" --preset=chat \
  "--device=$DEV?completion_spin_ns=4294967295" \
  --state_slab_bytes=4mib --weight_slab_bytes=64mib --memory_bytes="$MEM" \
  --listen=127.0.0.1:18495

# wait up to 10 minutes for the endpoint
for i in $(seq 1 120); do
  curl -sf -m 2 http://127.0.0.1:18495/v1/models && break
  sleep 5
done

rocm-smi --showmeminfo vram
OUT="benchmarks/results/wrench-<phase>/ladder-${CTX}"
mkdir -p "$OUT"
INKLING_URL=http://127.0.0.1:18495 MIN_TOK_S=1 \
  bash kit/bench/check-install.sh --device-note "<target label>" > "$OUT/check.log" 2>&1
cat "$OUT/check.log"

systemctl --user stop "$UNIT"
sleep 10
rocm-smi --showmeminfo vram
```

`MIN_TOK_S=1` turns the speed floor off so the check records the number instead of failing a slower
card; the vision probe still has to pass. The first start compiles about 2,000 GPU kernels and
takes a few minutes; later starts take seconds.

Record per step: context, whether it booted, the exact error if not, decode tok/s, TTFT, memory
used and free after the quick check, and the checker pass/fail.

**Stop climbing at the first failure** (no boot, check fails, or free memory below 1 GiB) and
record the exact error. The best passing context is the highest one that passed. If 8K itself
fails, stop the phase and report that the workflow does not fit on this card with this quant; do
not build a different quant.

## 5. Full bench at the best context

At the best passing context, start the server again (same command as step 4) and run the
lighthouse arm through pi 1.7.0 with the kit settings (`high`, 32K output per turn):

```bash
CAP=2700   # or 1.5x the target's measured lighthouse wall time from kit/TARGETS.md if it has one
export TMPDIR="$PWD/benchmarks/results/wrench-<phase>/tmp"; mkdir -p "$TMPDIR"
OUT="benchmarks/results/wrench-<phase>/full"
mkdir -p "$OUT"
THINKING=high \
PI_BIN="$PWD/tools/pi-1.7.0/node_modules/.bin/pi" \
PI_AGENT_DIR="$PWD/benchmarks/results/wrench-<phase>/pi-agent" \
INKLING_URL=http://127.0.0.1:18495 MIN_TOK_S=1 CAP="$CAP" \
  bash kit/bench/check-install.sh --device-note "<target label>" --full > "$OUT/full.log" 2>&1
cat "$OUT/full.log"
```

If `kit/TARGETS.md` has a measured lighthouse wall time for this target, set `CAP` to 1.5x it.
Otherwise use 2700 and record that the reference is unknown (this first run becomes the
reference). If the run is cut short by the cap (exit 124), run it a second time with the same
`CAP` and record both runs. Do not rerun for any other reason.

`check-install.sh --full` prints a copy-paste table row; save that block. It also runs the
8-check scene checker. Record wall time, steps, output tokens, checker result and exit code.

## 6. Write the result file and clean up

Write `TARGET-RESULT-<target>.md` at the project root (`TARGET-RESULT-strix-halo.md` or
`TARGET-RESULT-rx-7900-xt.md`) with exactly these sections:

```markdown
# TARGET-RESULT-<target>

- Phase: A (Strix Halo) | B (RX 7900 XT)
- Date:
- Device id:
- GPU target string:
- ROCm / Python / Node / pi / DSH / Chrome versions:
- Pre-flight: memory pool, free memory, disk free, what else was running:

## Context ladder

| context | booted | decode tok/s | TTFT s | memory used | free after | checker | error |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 8K | | | | | | | |
| 32K | | | | | | | |
| 64K | | | | | | | |
| 131K | | | | | | | |

Best passing context:

## Full bench (lighthouse, pi 1.7.0, high, 32K output)

- Wall time:
- Steps:
- Output tokens:
- Checker:
- Exit code:
- Second run (if the cap cut the first):

## Copy-paste row for kit/TARGETS.md

<paste the block printed by check-install.sh here>

## Raw files

- Ladder logs:
- Full log:
- Frames / HTML:
- Checker logs:

## Surprises

<anything unexpected: errors, refusals, behaviour that differs from the R9700. If a tool call
was refused, quote the exact refusal here.>
```

Then stop the server and confirm the GPU is free:

```bash
systemctl --user stop "wrench-<phase>-<best-ctx>"
sleep 10
rocm-smi --showmeminfo vram
systemctl --user list-units --type=service --state=running
```

**No GPU left running.** If a server you started will not stop, report it; do not kill anything
else.

## What this runbook assumes

- The target is one of the two phases above, alone, with the owner's model files supplied.
- The kit's prerequisites hold: a supported AMD GPU and ROCm, x86_64 Linux, glibc >= 2.39,
  Python >= 3.12, Node 22.19+, Google Chrome, systemd user sessions, about 20 GB of disk for the
  venv plus about 18 GB per exported GGUF.
- The RDNA4 attention port and the sampler patch are gfx12-specific. On gfx1100/gfx1151 the
  program uses its portable rdna3 (gfx11-generic) kernel variants; they are expected to compile
  but are **untuned** there. See [`TARGETS.md`](TARGETS.md).
- The cards, memory budget and context were tuned on the R9700. Treat every number on a new target
  as new measurements, not as a promise.
- The RX 7900 XT 20 GB will probably not fit 131K; the largest justified context is 32K, and 64K
  is borderline. Do not choose or build a different quant to make it fit.
