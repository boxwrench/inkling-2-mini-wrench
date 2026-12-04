---
base_model: thinkingmachines/Inkling-2-Mini
library_name: peft
license: apache-2.0
datasets:
- harness-hub/UltraTerminal
tags:
- trl
- grpo
- async-grpo
- lora
- agents
- harbor
- pi
- harness-adapter
pipeline_tag: image-text-to-text
---

![](banner.png)
<!-- TODO: make banner.png. -->

A LoRA adapter for [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini), trained
with reinforcement learning in TRL to work as the model behind the [pi](https://github.com/earendil-works/pi) coding
agent, at the default reasoning effort (`high`).

> [!Tip]
> **Same accuracy, with much less work.** With a generous time budget, this adapter solves as many Terminal-Bench 2.1
> tasks as the base model, with 22–33% fewer tool calls and about 40% fewer output tokens on the tasks both solve.
> Under a 1-hour limit per task, that efficiency turns into +13 points on Terminal-Bench 2.1 (44.2% → 56.9%).
> It does not make the model more capable when time is unlimited.

- **Terminal-Bench 2.1, 1 h per task:** 44.2% → 56.9% avg@3 (+12.7 ± 6.4 points); pass@3 56.2% → 70.8%.
- **Terminal-Bench 2.1, 4 h per task:** 58.1% → 61.0% avg@3 (+3.0 ± 4.7, not significant).
- **Less work per solved task:** 22% (Terminal-Bench 2.1) and 33% (SWE-bench Pro) fewer tool calls, 38% and 40% fewer
  output tokens.
- **Faster to a solution:** on the Terminal-Bench 2.1 tasks both solve, time to solve goes from 17 to 10 minutes on
  average (1 h budget); with a generous budget, the median drops from 12 to 8 minutes.

> [!Note]
> All results are under the pi harness, reasoning effort `high`, temperature 1.0, a 131k-token context, up to 32k
> output tokens per turn and a 100-step limit, in HF Sandboxes. Base model and adapter run under the same settings and
> are paired per task. Our base scores are lower than the ones on the
> [Inkling-2-Mini card](https://huggingface.co/thinkingmachines/Inkling-2-Mini) (71.6% on Terminal-Bench 2.1 under pi
> v0.83.0): we use pi 1.7.0, HF Sandboxes and a vLLM nightly. Compare base and adapter only within this card.

This adapter is for reasoning effort `high`. For effort `none`, see the earlier
[harness-hub/Inkling-2-Mini-pi-adapted-preview](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted-preview).

**Pick your setup**

[![Results](https://img.shields.io/badge/results-avg%403_%2B_efficiency-555?style=flat)](#results)
[![vLLM](https://img.shields.io/badge/serve-vLLM-30A2FF?style=flat)](#use-with-pi)
[![Speculative decoding](https://img.shields.io/badge/serve-2.1%C3%97_faster_with_a_drafter-30A2FF?style=flat)](#speculative-decoding)
[![transformers](https://img.shields.io/badge/serve-transformers-ffd21e?style=flat)](#use-with-transformers)
[![llama.cpp](https://img.shields.io/badge/run-llama.cpp-1f1f1f?style=flat)](#use-with-llama-cpp)
[![GGUF](https://img.shields.io/badge/download-GGUF-ff9d0b?style=flat)](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted-GGUF)
[![Merge](https://img.shields.io/badge/merge-PEFT-ffd21e?style=flat)](#merge)
[![Training](https://img.shields.io/badge/training-recipe-4b44c4?style=flat)](#training)
[![Trajectories](https://img.shields.io/badge/trajectories-bucket-ff9d0b?style=flat)](#trajectories)

One Terminal-Bench 4.1 task under pi, `embedding-drift-monitor`, which both models solve. The base model takes 45 tool
calls, 78.7k output tokens and 35 minutes; this adapter takes 16 tool calls, 18.4k tokens and 19 minutes.

![](trajectory.gif)

<details>
<summary>Still version, and the task</summary>

![](trajectory.png)

This is an illustration, not a typical case. Across 6 attempts, this adapter solves this task 3 times and the base
model 5 times. Each line is one tool call as the trajectory recorded it, cut to fit.

</details>

<a id="results"></a>

## Results

![](race_tight.gif)

Tasks solved over time, base model and adapter: Terminal-Bench 2.1 (pass@3, 1 h per task) and SWE-bench Pro hard 51
(2 h per task). With the 1 h budget, the adapter reaches the base model's final Terminal-Bench 2.1 pass@3 after 25
minutes; the base model gets there at the 60-minute timeout.

| Benchmark | Budget | Inkling-2-Mini | **Inkling-2-Mini-pi-adapted** | Difference (points) |
|---|---|---|---|---|
| Terminal-Bench 2.1, avg@3 | 1 h | 44.2% | **56.9%** | +12.7 ± 6.4 |
| Terminal-Bench 2.1, pass@3 | 1 h | 56.2% | **70.8%** | +14.6 ± 8.0 |
| Terminal-Bench 2.1, avg@3 | 4 h | 58.1% | 61.0% | +3.0 ± 4.7 |
| Terminal-Bench 2.1, pass@3 | 4 h | 69.7% | 73.0% | +3.4 ± 7.3 |
| Terminal-Bench 2.1, avg@3 | 256k, 4 h | 57.3% | 56.2% | −1.1 ± 5.5 |
| Terminal-Bench 2.1, pass@3 | 256k, 4 h | 70.8% | 68.5% | −2.2 ± 7.0 |
| SWE-bench Pro (hard 51), 1 attempt | 2 h | 66.7% | 70.6% | +3.9 ± 14.5 |
| Terminal-Bench 4.1 (10-task subset), avg@3 | 2 h | 10.0% | 10.0% | 0 |
| Terminal-Bench 4.1 (10-task subset), avg@3 | 256k, 6 h | 10.0% | 6.7% | −3.3 |

± is the 95% interval of the paired difference. Only the 1 h Terminal-Bench 2.1 gains are significant.

<details open>
<summary><b>Where the 1 h gain comes from</b></summary>

- **Medium tasks.** The gain is on the 55 medium tasks (+14.5 ± 8.3 points). On hard tasks it is +6.7 ± 9.6, within
  noise.
- **Fewer timeouts.** Agent timeouts drop from 124 to 67 of 267 attempts.
- **New tasks.** By pass@3, 14 tasks are solved only by the adapter and 1 only by the base model.

</details>

<details open>
<summary><b>With a generous budget, accuracy is about equal</b></summary>

![](race_generous.gif)

- **4 h per task.** The attempts that timed out at 1 h were rerun with a 4 h limit. The base model then catches up:
  58.1% → 61.0% avg@3 (+3.0 ± 4.7, not significant), pass@3 69.7% → 73.0% (+3.4 ± 7.3).
- **256k context, 64k output per turn, 4 h.** Both models run from scratch on one server. Accuracy is about equal
  (avg@3 56.2% for the adapter vs 57.3% for the base model, −1.1 ± 5.5; pass@3 68.5% vs 70.8%, −2.2 ± 7.0). Median
  time to solve drops from 12 to 8 minutes (−36%).

</details>

<details open>
<summary><b>Work per solved task</b></summary>

![](efficiency.gif)

Means per task over the tasks both models solve: same tasks, same outcome, so the numbers measure only how much work
each needed. Intervals are 95% bootstrap intervals over tasks.

| | Tasks | Tool calls | Output tokens |
|---|---|---|---|
| Terminal-Bench 2.1 (solved in all 3 attempts by both, 4 h evals) | 33 | 26 → 21 (−22%, [−28, −15]) | 15.8k → 9.8k (−38%, [−46, −28]) |
| SWE-bench Pro (hard 51) | 13 | 72 → 48 (−33%, [−44, −24]) | 39.2k → 23.6k (−40%, [−50, −27]) |

- **Time to solve.** Terminal-Bench 2.1 with the 1 h budget: −40% on average (17 → 10 minutes). SWE-bench Pro: median 74 → 40
  minutes.
- **SWE-bench Pro coverage.** Token and tool counts are available for 13 of the tasks both models solve.

<details>
<summary>Still version</summary>

![](efficiency.png)

</details>

</details>

<details>
<summary><b>Evaluation setup</b></summary>

- **Harness.** pi 1.7.0, reasoning effort `high`, temperature 1.0, 131k-token context, up to 32k output tokens per
  turn, 100 agent steps per attempt (unless stated).
- **Serving.** vLLM nightly `b976fff86af82c559b19aa676f52ea193eb0c188`, the adapter loaded as a runtime LoRA.
- **Sandboxes.** HF Sandboxes, for the base model and the adapter alike.
- **Benchmarks.**
  - [Terminal-Bench 2.1](https://huggingface.co/datasets/harborframework/terminal-bench-2.1): all 89 tasks, 3 attempts
    each. avg@3 is the mean pass rate over the 3 attempts; pass@3 counts a task as solved if any attempt solves it.
  - [SWE-bench Pro (hard 51)](https://huggingface.co/datasets/harness-hub/swebench-pro-v2-hard51-harbor): the 51
    hardest tasks of SWE-bench Pro, 1 attempt each, 2 h per task.
  - Terminal-Bench 4.1: a 10-task subset, 3 attempts each, 2 h per task.
    <!-- TODO: link the TB 4.1 subset if it is public. -->

</details>

<details>
<summary><b>Contamination check</b></summary>

We compared every training task with Terminal-Bench 2.1, SWE-bench Pro hard 51 and the Terminal-Bench 4.1 subset. No
training task shares a task, repository, image or test file with them. The highest instruction overlap between a
training and an evaluation task is a word 5-gram Jaccard of 0.0045. The training set was not built with an explicit
step that excludes evaluation tasks: we checked it was clean after the fact.

</details>

<a id="use-with-pi"></a>

## Use with pi

<details open>
<summary><b>Serve the adapter with vLLM and point pi at it</b></summary>

### 1. Serve the adapter with vLLM

Inkling 2 Mini needs a vLLM nightly; we used commit `b976fff86af82c559b19aa676f52ea193eb0c188`. The adapter under
vLLM's module names is in `vllm/`:

```sh
hf download harness-hub/Inkling-2-Mini-pi-adapted --include "vllm/*" --local-dir inkling-pi

vllm serve thinkingmachines/Inkling-2-Mini \
    --enable-lora --max-lora-rank 32 --lora-modules inkling-pi=./inkling-pi/vllm \
    --enable-auto-tool-choice --tool-call-parser inkling --reasoning-parser inkling \
    --max-model-len 131072
```

This is the configuration of the evaluations. The chat template's default reasoning effort is `high`, which is what
this adapter was trained and evaluated with, so no template argument is needed. Do not set `reasoning_effort` to
`none`: for that, use the [preview adapter](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted-preview).

### 2. Point pi at it

Install pi (Node.js 22.19 or newer):

```sh
npm install -g --ignore-scripts @earendil-works/pi-coding-agent
```

Add the server to `~/.pi/agent/models.json`:

```json
{
  "providers": {
    "local": {
      "baseUrl": "http://localhost:8000/v1",
      "api": "openai-completions",
      "apiKey": "dummy",
      "models": [{ "id": "inkling-pi" }]
    }
  }
}
```

`"api": "openai-completions"` matters: without it pi uses the Responses API, which this adapter was not trained or
evaluated with.

```sh
pi --provider local --model inkling-pi --print "Find out why the tests in tests/test_parser.py fail and fix the bug."
```

The evaluations allowed up to 32k output tokens per turn. Give pi at least that much room if you change its limits.

</details>

<a id="speculative-decoding"></a>

## Faster serving with speculative decoding

<details open>
<summary><b>The Inkling-2-Mini drafter works with this adapter, unchanged</b></summary>

The adapter works with the existing [DSpark drafter](https://huggingface.co/intuit/Inkling-2-Mini-dspark) for
Inkling-2-Mini, which was trained on the base model only. No retraining is needed: the adapter keeps 97% of the base
model's acceptance length, and generation is 2.1× faster for a single request. Add the drafter to the vLLM command above:

```sh
vllm serve thinkingmachines/Inkling-2-Mini \
    --enable-lora --max-lora-rank 32 --lora-modules inkling-pi=./inkling-pi/vllm \
    --enable-auto-tool-choice --tool-call-parser inkling --reasoning-parser inkling \
    --max-model-len 131072 \
    --speculative-config '{"method": "dspark", "model": "intuit/Inkling-2-Mini-dspark", "num_speculative_tokens": 7, "draft_sample_method": "probabilistic"}'
```

With `"draft_sample_method": "probabilistic"`, vLLM checks the drafts with rejection sampling, so outputs follow the
same distribution as without the drafter. Only the speed changes.

![](drafter_speedup.gif)

Output tokens per second per request, adapter, one B300, 32 Terminal-Bench 2.1 instructions as single-turn prompts,
temperature 1.0, up to 2,048 output tokens:

| Concurrent requests | Without drafter | With drafter | Speedup per request | Speedup in total throughput |
|---|---|---|---|---|
| 1 | 167 | 348 | 2.1× | 2.1× |
| 4 | 144 | 258 | 1.8× | 1.7× |
| 16 | 110 | 174 | 1.6× | 1.9× |
| 64 | 96 | 114 | 1.2× | 1.45× |

The gain is largest at low concurrency, the usual setup for a local coding agent. In agent runs, the tool calls' run time
doesn't change; only generation gets faster.

![](drafter_acceptance.png)

Acceptance length (1 + accepted draft tokens per draft step, out of 7 draft tokens), averaged over two runs:

| Prompts | Inkling-2-Mini | This adapter | Kept |
|---|---|---|---|
| [SPEED-Bench](https://huggingface.co/datasets/nvidia/SPEED-Bench) qualitative, 11 categories × 80, temperature 1.0 | 2.90 | 2.82 | 97% (91–103% per category) |
| SPEED-Bench qualitative, temperature 0 | 3.03 | 3.07 | 101% (95–106%) |
| SPEED-Bench throughput, 1k / 16k / 100k-token inputs | 2.67 / 2.53 / 2.39 | 2.57 / 2.53 / 2.33 | 96% / 100% / 97% |
| Terminal-Bench 2.1 instructions (89) | 2.68 | 2.62 | 98% |

Notes:

- Tested with the vLLM nightly above (`b976fff`) and 7 draft tokens only.
- Serving the adapter as a LoRA costs about 20% speed compared with the base model, with or without the drafter. A
  [merged checkpoint](#merge) avoids that cost; we haven't measured the drafter on it.
- With greedy decoding, outputs with and without the drafter aren't always identical, because of floating-point
  differences between batches. Two runs without the drafter differ from each other just as often.

</details>

<a id="use-with-transformers"></a>

## Use with pi (transformers serve)

<details open>
<summary><b>Serve with transformers and point pi at it</b></summary>

<!-- TODO: this section is untested. Check that transformers supports Inkling-2-Mini, parses its tool calls, and how `transformers serve` sets the reasoning effort (default `high`). Remove the section if not supported. -->

[`transformers serve`](https://huggingface.co/docs/transformers/en/serve-cli/serving) is a lightweight
OpenAI-compatible server, for local use and experimentation (vLLM is faster under load). Serve the merged checkpoint
from [Merge the adapter into the base model](#merge):

```sh
pip install "transformers[serving]"
transformers serve ./Inkling-2-Mini-pi-merged --dtype bfloat16 --continuous-batching
```

The server listens on `http://localhost:8000`, so the pi configuration from [the vLLM section](#use-with-pi) works as
is, with the model `id` set to the name the server serves, here `./Inkling-2-Mini-pi-merged`:

```sh
pi --provider local --model ./Inkling-2-Mini-pi-merged --print "Find out why the tests in tests/test_parser.py fail and fix the bug."
```

</details>

<a id="use-with-llama-cpp"></a>

## Use with pi (llama.cpp)

<details open>
<summary><b>Serve the GGUF with llama.cpp and point pi at it</b></summary>

The GGUF version of Inkling-2-Mini-pi-adapted is in
[harness-hub/Inkling-2-Mini-pi-adapted-GGUF](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted-GGUF): the
adapter merged into the base model as one `Q8_0` file, and the adapter alone as an F16 LoRA.

The merged model, in one command:

```sh
llama serve -hf harness-hub/Inkling-2-Mini-pi-adapted-GGUF:Q8_0 -c 131072 --alias inkling-pi
```

Or the adapter on top of a GGUF of the base model:

```sh
hf download ggml-org/Inkling-2-Mini-GGUF Inkling-2-Mini-Q8_0.gguf --local-dir .
hf download harness-hub/Inkling-2-Mini-pi-adapted-GGUF Inkling-2-Mini-pi-adapted-lora-F16.gguf --local-dir .

llama serve -m Inkling-2-Mini-Q8_0.gguf --lora Inkling-2-Mini-pi-adapted-lora-F16.gguf \
    -c 131072 --alias inkling-pi
```

Then point pi at it:

```sh
pi install git:github.com/huggingface/pi-llama
pi --model llama-cpp/inkling-pi
```

The adapter was trained on the base model's own weights: the closer the base GGUF is to them, the closer you get to the
trained behavior. `Q8_0` is a good default; lower-bit quants drift further. The GGUF version has not been re-evaluated.

</details>

<a id="merge"></a>

## Merge the adapter into the base model

<details open>
<summary><b>Get a standalone model, with no LoRA at serving time</b></summary>

The adapter can be merged into the base weights with PEFT. The result is a regular Inkling-2-Mini checkpoint that any
engine serves without LoRA support. Merge on CPU if the GPU is needed for serving afterwards:

<!-- TODO: check the Auto class for Inkling-2-Mini and the merged checkpoint size in BF16. -->

```python
import torch
from peft import PeftModel
from transformers import AutoModelForImageTextToText, AutoTokenizer

base = AutoModelForImageTextToText.from_pretrained("thinkingmachines/Inkling-2-Mini", dtype=torch.bfloat16, device_map="cpu")
model = PeftModel.from_pretrained(base, "harness-hub/Inkling-2-Mini-pi-adapted").merge_and_unload()
model.save_pretrained("Inkling-2-Mini-pi-merged")
AutoTokenizer.from_pretrained("harness-hub/Inkling-2-Mini-pi-adapted").save_pretrained("Inkling-2-Mini-pi-merged")
```

The adapter at the repository root uses PEFT's module names; the copy in `vllm/` is for vLLM. Then serve the merged
model like the base model, without the LoRA flags:

```sh
vllm serve Inkling-2-Mini-pi-merged --served-model-name inkling-pi \
    --enable-auto-tool-choice --tool-call-parser inkling --reasoning-parser inkling \
    --max-model-len 131072
```

</details>

<a id="training"></a>

## Training

<details open>
<summary><b>Method, data, hyperparameters and hardware</b></summary>

| | |
|---|---|
| Method | [AsyncGRPO](https://huggingface.co/docs/trl/main/en/async_grpo_trainer) (TRL), LoRA |
| Environment | [Harbor](https://github.com/laude-institute/harbor) tasks, rollouts in HF Sandboxes |
| Harness | pi, reasoning effort `high` (the template default) |
| Tasks | From [UltraTerminal](https://huggingface.co/datasets/harness-hub/UltraTerminal): 531 agentic coding tasks (SWE-smith Python 363, SWE-smith Go 159, Tasksmith 9) and 900 cybersecurity tasks (Cedar and OpenFGA authorization), interleaved; listed in the recipe's [pi_adapted_tasks.txt](https://huggingface.co/spaces/trl-lib/trl-recipes/blob/main/recipes/harness-adapters/Inkling-2-Mini/pi_adapted_tasks.txt). UltraTerminal has since moved the coding tasks to prebuilt images (same problems and tests) |
| Reward | The task's verifier result (0 or 1). Solved rollouts also get a tool-efficiency bonus, 0.1 × clip(1 − tool calls / 30, 0, 1), and a length penalty, 0.2 × min(1, generated tokens / 65,536) |
| Steps | 100 (this checkpoint) |
| Learning rate | 2e-5 |
| LoRA | r = 32, alpha = 64, dropout 0, on the language model's attention projections (q, k, v, o) |
| Rollouts | 8 per task, temperature 1.0 |
| Batch | gradient accumulation 16, rollouts up to 16 policy versions stale |
| Hardware | 4× NVIDIA B300: vLLM on 2, the trainer on 2; about 30 minutes per step late in training |

This checkpoint is step 100 of a run trained on coding and cyber tasks.

The training scripts are in the [TRL recipe](https://trl-lib-trl-recipes.static.hf.space/recipes/harness-adapters/Inkling-2-Mini/index.html) ([files](https://huggingface.co/spaces/trl-lib/trl-recipes/tree/main/recipes/harness-adapters/Inkling-2-Mini)): `PRESET=pi-adapted bash train_hf_jobs.sh` reruns this training on HF Jobs.

The model learns to do less during training. On solved rollouts, from the first 10 steps to the 10 steps before step
100, tool calls drop from 10.1 to 7.2 (−28%) and output tokens from 9.8k to 5.9k (−40%):

![](train_efficiency.gif)

**Speculative decoding during training.** This checkpoint was trained without a drafter. In a follow-up run with the same
recipe on a filtered task mix, we served the rollouts through vLLM with the DSpark drafter, kept frozen, to check whether
the drafter would need to be co-trained with the policy. It didn't:

- The drafter's acceptance length stayed flat at 3.21 ± 0.04 for 110 steps: the policy never drifted away from it.
- Rollouts were 38% shorter than in the same run without the drafter. KL to the base model (0.002–0.004 nats per token),
  the trainer–vLLM log-prob gap and the reward curve didn't change.
- Steps weren't faster, because that run was limited by the trainer. The drafter helps when generation is the bottleneck.

![](mtp_training.png)

</details>

<a id="trajectories"></a>

## Evaluation trajectories

Every evaluation attempt behind this card, solved or not, is in the
[harness-hub/harness-adapters-trajectories](https://huggingface.co/buckets/harness-hub/harness-adapters-trajectories)
bucket, under `inkling-2-mini/`: base model and adapter, on Terminal-Bench 2.1 (1 h, 4 h and 256k budgets), SWE-bench
Pro and the Terminal-Bench 4.1 subset, with each attempt's grade, trajectory, harness log and verifier output, scrubbed
of secrets. The files carry canary strings: keep them out of training data.

## Links

- Base model: [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) (Thinking
  Machines Lab, Apache 2.0)
- Effort `none` adapter: [harness-hub/Inkling-2-Mini-pi-adapted-preview](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted-preview)
- Trainer: [TRL AsyncGRPO](https://huggingface.co/docs/trl/main/en/async_grpo_trainer)
- Harness: [pi](https://github.com/earendil-works/pi)
- Write-up: https://huggingface.co/blog/harness-adapters-at-scale
