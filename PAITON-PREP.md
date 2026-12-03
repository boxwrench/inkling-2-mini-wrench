# Paiton Inkling-2-Mini: benchmark prep (GPU 1, 127.0.0.1:8195)

Nothing was started. No container was run, no GPU was touched, no service was stopped.

## 1. Local image

- Inkling server: `ghcr.io/eliovp/paiton-vllm-plugin@sha256:bdb8359fe105438c04b594774cf1e42c922f4caa9ba1290cbf1103049d696e6f`, short ID `bdb8359fe105`, 66.8 GB disk. Shown untagged as `paiton-vllm-plugin:<none>` by `docker images`.
- Labels (`docker inspect bdb8359fe105`): `org.opencontainers.image.version=inkling-2-mini-w3-rdna4-v1.3.0`, title "Paiton Inkling 2 Mini R9700, 3-bit experts", `dev.paiton.model.revision=7a67ae2314b44ef05c87fd1d4d311c58aaeb18f6`, `dev.paiton.gpu.arch=gfx1201`. Env `PAITON_INK2_IMAGE=w3`. Entrypoint `python3 /opt/paiton/inkling2/server.py`.
- This is the **W3 v1.3.0** build. It matches neither pinned digest: the vendor's W3 v1.2.0 is `sha256:7f1eaad7...`, and the default v1.2.0 is `sha256:bc6b7b6d...` (both in `serve-docker.sh`). The default v1.2.0 image is not present locally.
- Other Inkling images: none. `ltx-2.5`, `minimax-h3` and `agention-llama` are not Inkling.

## 2. Weights and cache

Cache location: `/ai/cache/paiton-inkling-2-mini` (29 GB total). The vendor default `~/.cache/paiton-inkling-2-mini` does not exist, so the launcher sets `PAITON_CACHE` to the `/ai` path. Layout is `huggingface/hub/`, which matches the container's `HF_HOME=/models/cache/huggingface`.

- Default weights `thinkingmachines/Inkling-2-Mini` at `7a67ae23`: **present**, 19 GiB (README says 20.2 GB).
- Default drafter `incoai/Inkling-2-Mini-DFlash2` at `4f9088ea`: **present**, 945 MiB.
- 3-bit experts `EliovpAI/Inkling-2-Mini-W3-INT3-Paiton-RDNA4` at `0b824fcf`: **present**, 8.9 GiB, 24 `layer_NN.safetensors` plus other files. Not downloaded at first start. The README's 9.6 GB is the decimal figure. `verified/0b824fc...json` is there.
- Not used: `/ai/huggingface/hub` holds only unsloth/loom GGUF repos. `/ai/github/results/` has no Inkling results.

## 3. GPU 1 isolation

- `rocm-smi`: GPU[0] = PCI 0000:03:00.0 = `card1` / `renderD128` (production). GPU[1] = PCI 0000:06:00.0 = `card2` / `renderD129`. GPU[2] = PCI 0000:7e:00.0 = `card3` / `renderD130` (2 GiB).
- The vendor passes `--device /dev/dri`, which exposes all three GPUs. Env-only selection (`HIP_VISIBLE_DEVICES`, `ROCR_VISIBLE_DEVICES`) would leave GPU 0's device nodes inside the container, so it is not used.
- Chosen: `--device /dev/kfd --device /dev/dri/card2 --device /dev/dri/renderD129`. The launcher checks that `renderD129` sits on GPU 1's PCI bus and refuses GPU 0's bus.
- Unverified: that HSA inside the container enumerates only GPU 1 with these nodes (not tested, no container run). Also unverified: the server then sees it as device 0.
- Current state: GPU 1 has 29.8 GB VRAM used (other benchmark), so the launcher will refuse to start until it is free or `PAITON_FORCE=1` is set.

## 4. Start, stop, health

```bash
cd /home/boxwrench/models/inkling-2-mini-3d-coder
experiments/run-paiton-inkling.sh --print            # show the command only
PAITON_MODE=w3 experiments/run-paiton-inkling.sh      # start, foreground (--rm)
docker stop paiton-bench                              # stop (container removed by --rm)
curl http://127.0.0.1:8195/v1/models                  # health
```

Modes: `w3` (default, local image), `fast` (pinned v1.2.0 image plus `--fast`), `default` (pinned v1.2.0). `fast` and `default` need that image pulled first (`docker pull ghcr.io/eliovp/paiton-vllm-plugin@sha256:bc6b7b6d...`). The launcher never pulls and refuses if the image is missing.

## 5. Reasoning effort

- The README (`models/Inkling-2-Mini/README.md`, "Reasoning effort") passes it as `chat_template_kwargs: {"reasoning_effort": "<level>"}`. Levels: `none`, `minimal`, `low`, `medium`, `high` (default), `xhigh`, `max`, or a number 0.0 to 0.99.
- Top-level `reasoning_effort` in the Inkling README or docs: **not mentioned**. Other models' READMEs use it, but for Inkling it is **unverified**. Tools in `tools/inkling2/serve_check.py` also use `chat_template_kwargs`.
