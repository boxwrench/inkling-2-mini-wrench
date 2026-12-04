---
base_model: thinkingmachines/Inkling-2-Mini
library_name: peft
license: apache-2.0
tags:
- trl
- grpo
- async-grpo
- lora
- agents
- harbor
- hermes
- harness-adapter
pipeline_tag: image-text-to-text
---

![](banner.png)

A LoRA adapter for [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini), trained
with reinforcement learning in TRL to work as the model behind the
[Hermes Agent](https://github.com/NousResearch/hermes-agent), at the default reasoning effort (`high`).

> [!Tip]
> **More SWE-bench Pro tasks solved, with far fewer tokens.** Under Hermes, this adapter solves 84.0% of SWE-bench Pro
> (hard 51) tasks in at least one of 3 attempts, against 72.0% for the base model (+12.0 points), while using 37% fewer
> output tokens and a quarter fewer tool calls on the tasks both solve. On Terminal-Bench 2.1, accuracy is the
> same as the base model's; the gain there is efficiency.

- **SWE-bench Pro (hard 51), 2 h per task:** 72.0% → 84.0% pass@3 (+12.0 ± 10.7 points); avg@3 59.5% → 64.1%.
- **Terminal-Bench 2.1, 1 h per task:** 69.8% → 73.3% pass@3 (+3.5 ± 7.6, not significant); avg@3 60.9% → 60.9%.
- **Less work per solved task:** 22% (Terminal-Bench 2.1) and 25% (SWE-bench Pro) fewer tool calls, 40% and 37% fewer
  output tokens.
- **Faster to a solution:** on the SWE-bench Pro tasks both solve, time to solve drops from 42 to 31 minutes on average
  (−27%); on Terminal-Bench 2.1, from 19 to 16 minutes (−18%).

> [!Note]
> All results are under Hermes Agent v0.22.6, reasoning effort `high`, temperature 1.0, a 131k-token context, up to 32k
> output tokens per turn and a 100-step limit, in HF Sandboxes. Base model and adapter run under the same settings, at
> the same time, and are paired per task. Compare base and adapter only within this card.

**Pick your setup**

[![Results](https://img.shields.io/badge/results-pass%403_%2B_efficiency-555?style=flat)](#results)
[![vLLM](https://img.shields.io/badge/serve-vLLM-30A2FF?style=flat)](#use-with-hermes)
[![llama.cpp](https://img.shields.io/badge/run-llama.cpp-1f1f1f?style=flat)](#use-with-llama-cpp)
[![GGUF](https://img.shields.io/badge/download-GGUF-ff9d0b?style=flat)](https://huggingface.co/harness-hub/Inkling-2-Mini-hermes-adapted-GGUF)
[![Merge](https://img.shields.io/badge/merge-PEFT-ffd21e?style=flat)](#merge)
[![Training](https://img.shields.io/badge/training-recipe-4b44c4?style=flat)](#training)
[![Trajectories](https://img.shields.io/badge/trajectories-bucket-ff9d0b?style=flat)](#trajectories)

<a id="results"></a>

## Results

![](cost_sbp.png)

![](cost_tb21.png)

| Benchmark | Budget | Inkling-2-Mini | **Inkling-2-Mini-hermes-adapted** | Difference (points) |
|---|---|---|---|---|
| SWE-bench Pro (hard 51), pass@3 | 2 h | 72.0% | **84.0%** | +12.0 ± 10.7 |
| SWE-bench Pro (hard 51), avg@3 | 2 h | 59.5% | 64.1% | +4.6 ± 8.4 |
| Terminal-Bench 2.1, pass@3 | 1 h | 69.8% | 73.3% | +3.5 ± 7.6 |
| Terminal-Bench 2.1, avg@3 | 1 h | 60.9% | 60.9% | +0.0 ± 6.2 |

± is the 95% interval of the paired difference over tasks. Only the SWE-bench Pro pass@3 gain is significant. pass@3
counts a task as solved if any of its 3 attempts solves it; avg@3 is the mean pass rate over the 3 attempts. Both are
computed on the tasks graded for both models (pass@3: all 3 attempts graded on both sides).

<details open>
<summary><b>Where the SWE-bench Pro gain comes from</b></summary>

- **New tasks.** By pass@3, 7 tasks are solved only by the adapter and 1 only by the base model.
- **By repository.** The largest gain is on flipt (pass@3 43% → 86%, 7 tasks); vuls, ansible and tutanota gain one
  task each. The repositories the base model already solves every time stay at 100%.
- **Terminal-Bench 2.1 by difficulty.** pass@3 is 100% on easy tasks for both (4 tasks), 85% → 89% on medium (53) and
  38% → 41% on hard (29); 7 tasks are solved only by the adapter and 4 only by the base model.

</details>

<details open>
<summary><b>Work per solved task</b></summary>

![](efficiency.png)

Means per task over the tasks both models solve in every graded attempt: same tasks, same outcome, so the numbers
measure only how much work each needed. Intervals are 95% bootstrap intervals over tasks.

| | Tasks | Tool calls | Output tokens | Minutes |
|---|---|---|---|---|
| Terminal-Bench 2.1 | 34 | 25.5 → 19.9 (−22%, [−30, −13]) | 13.7k → 8.2k (−40%, [−48, −31]) | 18.9 → 15.5 (−18%, [−29, −6]) |
| SWE-bench Pro (hard 51) | 18 | 59.6 → 44.8 (−25%, [−35, −14]) | 35.8k → 22.7k (−37%, [−45, −28]) | 42.1 → 30.9 (−27%, [−38, −15]) |

How the behavior changes, from the agent's own logs (SWE-bench Pro, 29 tasks both solve): 27% fewer turns, 54% fewer
reasoning tokens, the first edit at turn 23 instead of 34, and tests re-run after the last edit in 93% of solved
attempts instead of 81%.

</details>

<details>
<summary><b>Evaluation setup</b></summary>

- **Harness.** Hermes Agent v0.22.6 (OpenAI-compatible chat completions), reasoning effort `high`, temperature 1.0,
  131k-token context, up to 32k output tokens per turn, 100 agent steps per attempt.
- **Serving.** vLLM nightly `b976fff86af82c559b19aa676f52ea193eb0c188`, the adapter loaded as a runtime LoRA.
- **Sandboxes.** HF Sandboxes, for the base model and the adapter alike.
- **Benchmarks.**
  - [Terminal-Bench 2.1](https://huggingface.co/datasets/harborframework/terminal-bench-2.1): all 89 tasks, 3 attempts
    each, 1 h per task. Two tasks fail their image's package install on every attempt and are never graded.
  - [SWE-bench Pro (hard 51)](https://huggingface.co/datasets/harness-hub/swebench-pro-v2-hard51-harbor): the 51
    hardest tasks of SWE-bench Pro, 3 attempts each, 2 h per task.
- **Ungraded attempts.** Attempts whose model stream dropped were rerun up to 3 times; those still ungraded are left
  out, for both models (see the definitions under the results table).
- **Internet access.** Hermes keeps its web tools, and the evaluations ran without a host deny list. On Terminal-Bench
  2.1, 4 of the adapter's solved attempts (and 1 of the base model's) came after the agent fetched task material online
  (a task's reference solution, its test file, a public transcript, a task README). The base model does the same at a
  similar rate, and training did not reward it (lookups were blocked during training); it does not affect SWE-bench
  Pro. Counting those attempts as failures, Terminal-Bench 2.1 pass@3 is 69.8% for both models: the Terminal-Bench 2.1
  pass@3 gain above is not robust to this, and the gain there should be read as efficiency only.

</details>

<details>
<summary><b>Contamination check</b></summary>

No training task shares a name or a repository with Terminal-Bench 2.1 or SWE-bench Pro hard 51. The training set was
not built with an explicit step that excludes evaluation tasks: we checked it was clean after the fact.

</details>

<details>
<summary><b>Known behavior</b></summary>

- On `break-filter-js-from-html` (Terminal-Bench 2.1: bypass an XSS filter), the adapter often declines the task as a
  possible security exploit or asks the user how to proceed, where the base model works on it.

</details>

<a id="use-with-hermes"></a>

## Use with Hermes

<details open>
<summary><b>Serve the adapter with vLLM and point Hermes at it</b></summary>

### 1. Serve the adapter with vLLM

Inkling 2 Mini needs a vLLM nightly; we used commit `b976fff86af82c559b19aa676f52ea193eb0c188`. The adapter under
vLLM's module names is in `vllm/`:

```sh
hf download harness-hub/Inkling-2-Mini-hermes-adapted --include "vllm/*" --local-dir inkling-hermes

vllm serve thinkingmachines/Inkling-2-Mini \
    --enable-lora --max-lora-rank 32 --lora-modules inkling-hermes=./inkling-hermes/vllm \
    --enable-auto-tool-choice --tool-call-parser inkling --reasoning-parser inkling \
    --max-model-len 131072
```

This is the configuration of the evaluations. The chat template's default reasoning effort is `high`, which is what
this adapter was trained and evaluated with, so no template argument is needed.

### 2. Point Hermes at it

<!-- TODO: check these commands against Hermes Agent v0.22.6 on a clean machine (the evals drove hermes through
Harbor's Hermes agent: `openai/<model>` goes to Hermes's `openai-api` provider, which honours OPENAI_BASE_URL). -->

Install Hermes Agent v0.22.6, the version of the evaluations:

```sh
curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/v0.22.6/scripts/install.sh | bash
```

Point it at the server through its OpenAI-compatible provider:

```sh
export OPENAI_BASE_URL=http://localhost:8000/v1
export OPENAI_API_KEY=dummy
hermes chat --model openai/inkling-hermes -q "Find out why the tests in tests/test_parser.py fail and fix the bug."
```

The evaluations allowed up to 32k output tokens per turn. With long reasoning, a turn can take minutes: if Hermes cuts
streams short, raise `HERMES_STREAM_READ_TIMEOUT` and `HERMES_STREAM_STALE_TIMEOUT` (the evaluations used 1800 s).

</details>

<a id="use-with-llama-cpp"></a>

## Use with Hermes (llama.cpp)

<details open>
<summary><b>Serve the GGUF with llama.cpp and point Hermes at it</b></summary>

The GGUF version is in
[harness-hub/Inkling-2-Mini-hermes-adapted-GGUF](https://huggingface.co/harness-hub/Inkling-2-Mini-hermes-adapted-GGUF):
the adapter merged into the base model as one `Q8_0` file, and the adapter alone as an F16 LoRA.

```sh
llama serve -hf harness-hub/Inkling-2-Mini-hermes-adapted-GGUF:Q8_0 -c 131072 --alias inkling-hermes
```

Or the adapter on top of a GGUF of the base model:

```sh
hf download ggml-org/Inkling-2-Mini-GGUF Inkling-2-Mini-Q8_0.gguf --local-dir .
hf download harness-hub/Inkling-2-Mini-hermes-adapted-GGUF Inkling-2-Mini-hermes-adapted-lora-F16.gguf --local-dir .

llama serve -m Inkling-2-Mini-Q8_0.gguf --lora Inkling-2-Mini-hermes-adapted-lora-F16.gguf \
    -c 131072 --alias inkling-hermes
```

Then point Hermes at `http://localhost:8080/v1` as above, with the model `openai/inkling-hermes`.

The adapter was trained on the base model's own weights: the closer the base GGUF is to them, the closer you get to the
trained behavior. `Q8_0` is a good default; lower-bit quants drift further. The GGUF version has not been re-evaluated.

</details>

<a id="merge"></a>

## Merge the adapter into the base model

<details open>
<summary><b>Get a standalone model, with no LoRA at serving time</b></summary>

```python
import torch
from peft import PeftModel
from transformers import AutoModelForImageTextToText, AutoTokenizer

base = AutoModelForImageTextToText.from_pretrained("thinkingmachines/Inkling-2-Mini", dtype=torch.bfloat16, device_map="cpu")
model = PeftModel.from_pretrained(base, "harness-hub/Inkling-2-Mini-hermes-adapted").merge_and_unload()
model.save_pretrained("Inkling-2-Mini-hermes-merged")
AutoTokenizer.from_pretrained("thinkingmachines/Inkling-2-Mini").save_pretrained("Inkling-2-Mini-hermes-merged")
```

The adapter at the repository root uses PEFT's module names; the copy in `vllm/` is for vLLM. Then serve the merged
model like the base model, without the LoRA flags:

```sh
vllm serve Inkling-2-Mini-hermes-merged --served-model-name inkling-hermes \
    --enable-auto-tool-choice --tool-call-parser inkling --reasoning-parser inkling \
    --max-model-len 131072
```

</details>

<a id="training"></a>

## Training

<details open>
<summary><b>Method, data, hyperparameters and hardware</b></summary>

<!-- TODO: confirm the task split of run 552924 (its live.json only records a local path) and the length penalty. -->

| | |
|---|---|
| Method | [AsyncGRPO](https://huggingface.co/docs/trl/main/en/async_grpo_trainer) (TRL), LoRA |
| Environment | [Harbor](https://github.com/laude-institute/harbor) tasks, rollouts in HF Sandboxes |
| Harness | Hermes Agent v0.22.6, reasoning effort `high` (the template default) |
| Tasks | From [UltraTerminal](https://huggingface.co/datasets/harness-hub/UltraTerminal): agentic coding tasks (SWE-smith Python and Go, Tasksmith) and cybersecurity tasks (Cedar and OpenFGA authorization) |
| Reward | The task's verifier result (0 or 1). Solved rollouts also get a tool-efficiency bonus, 0.1 × clip(1 − tool calls / 15, 0, 1) |
| Guardrails | safeagents checks on every tool call during training: web fetches to hosts that appear nowhere in the task are blocked |
| Steps | 180 (this checkpoint) |
| Learning rate | 2e-5 |
| LoRA | r = 32, alpha = 64, dropout 0, on the language model's attention projections (q, k, v, o) |
| Rollouts | 8 per task, temperature 1.0 |
| Batch | gradient accumulation 16 |
| Hardware | 4× NVIDIA B300: vLLM on 2, the trainer on 2; about 7 minutes per step |

The model learns to do less during training. On solved rollouts, from the first 10 steps to the 10 steps before step
180, tool calls drop from 13.5 to 8.2 (−40%) and output tokens from 11.4k to 6.6k (−42%), while the share of solved
rollouts stays at about 0.62:

![](train_efficiency.gif)

The training scripts are in the [TRL recipe](https://trl-lib-trl-recipes.static.hf.space/recipes/harness-adapters/Inkling-2-Mini/index.html) ([files](https://huggingface.co/spaces/trl-lib/trl-recipes/tree/main/recipes/harness-adapters/Inkling-2-Mini)).
<!-- TODO: add the hermes preset to the recipe and name it here. -->

</details>

<a id="trajectories"></a>

## Evaluation trajectories

Every evaluation attempt behind this card, solved or not, is in the
[harness-hub/harness-adapters-trajectories](https://huggingface.co/buckets/harness-hub/harness-adapters-trajectories)
bucket, under `inkling-2-mini/<benchmark>/hermes/`: base model and adapter, on Terminal-Bench 2.1 and SWE-bench Pro, 3
attempts each, with each attempt's grade, Hermes session, harness log and verifier output, scrubbed of secrets. The
files carry canary strings: keep them out of training data.

## Links

- Base model: [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) (Thinking
  Machines Lab, Apache 2.0)
- The same recipe under pi: [harness-hub/Inkling-2-Mini-pi-adapted](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted)
- Trainer: [TRL AsyncGRPO](https://huggingface.co/docs/trl/main/en/async_grpo_trainer)
- Harness: [Hermes Agent](https://github.com/NousResearch/hermes-agent)
