# kit/scripts

Part of **Wrench: a custom-build workflow for Inkling 2 Mini** (the owner's build is **Inkling 2
Mini Wrenched**). Unofficial build. Based on Inkling 2 Mini by Thinking Machines Lab, the CCORE
Inkling 2 Mini 3D Coder fine-tune and the harness-hub pi adapter.

Verbatim copies of the project scripts, each with a one-line header naming the original and the
snapshot date (2026-12-02). The header is the only difference, so the copy hashes differ from
the originals. The canonical versions are the originals; do not edit the copies.

| Copy | Original | Original SHA-256 |
| --- | --- | --- |
| `run-loom-coder.sh` | `experiments/run-loom-coder.sh` | `e07d578975b9da7d8c88222a9c81012e369e6e9130e96f8fa5c898fb07d60cb9` |
| `convert-loom-bf16.py` | `experiments/convert-loom-bf16.py` | `6b8dbd291fd24bb1d95f9a1f3a964b385aced324e9e91e6d1ba6c58035991d8b` |
| `convert-loom-bf16-pi.py` | `experiments/convert-loom-bf16-pi.py` | `636e8f128b30ff997ea574c65fba207ba5687f04c295cc9f3bed009c6e215025` |
| `compare-gguf-layout.py` | `experiments/compare-gguf-layout.py` | `0f8a70ee537342e69821c1e5292b1c2acee27a50f55cec11e2689853e3ea820e` |
| `check-assets.py` | `experiments/check-assets.py` | `e27c9f7e7aeaa9e60c4ca3efab0063870c45da9de0dab69c7713ca32c93dc5e7` |
| `export-coder.sh` | `experiments/export-coder.sh` | `4723f5aa5ac397e34d5b4c5db8e8723dc705a87f3288337542186b98c9f8907e` |
| `run_pi.sh` | `bench-suite-local/run_pi.sh` | `a7bdd80128949d548f59d4db3de26e95f9f2209b6f79ea03466f347a2a51a01c` |
| `check_lighthouse.py` | `bench-suite-local/lighthouse/check_lighthouse.py` | `1e81d08d125c7545f5a61bb1327053e9499beddfc5c8333dff742b1392cea8fb` |
| `compare.py` | `benchmarks/compare.py` | `9d3cfe864166aead4feb76a6be83369244819252dc41aa292483c8418ad31d6e` |
| `smoke.sh` | `tests/smoke.sh` | `c35de6a9674b8a35fc81526751588bc22710a1c0c4bdc32cb2cb2bc48737c592` |

`run_pi.sh` and `check_lighthouse.py` resolve their helper paths from their own location, so run
them from the project's `bench-suite-local/` tree (or adapt the `CAP_DIR`/`SUITE`/`ROOT` lines).
`collect.py` and `t27_report.py` are not copied; use `bench-suite-local/collect.py` directly.

# kit/cards

Copies of the Loom cards, byte-identical to the originals:

| Copy | Original | SHA-256 |
| --- | --- | --- |
| `model-rdna4-markers-128k-sampler.json` | `experiments/build/loom-coder/model-rdna4-markers-128k-sampler.json` | `30d008e596fa94d8d2f4a832db4eed5f981b99ce34110f374e4dd3d25225db7b` |
| `model-rdna4-markers-128k-sampler-pi.json` | `experiments/build/loom-coder/model-rdna4-markers-128k-sampler-pi.json` | `8c92b2753a48626b10a336a32b4f52ed87f62f43ea4571753abbc02b613d4810` |
| `model-rdna4-markers-sampler-32k.json` | `experiments/build/loom-coder/model-rdna4-markers-sampler-32k.json` | `0b45a3d33a0d3ad4a6a519b34f8a707a39eebb6d5ba8f9d4f90e8f92de40c47a` |

# kit/config

| Copy | Original | Notes |
| --- | --- | --- |
| `dsh-loom.yml` | `experiments/dsh-loom.yml` | DSH `--patch` overlay for the Loom endpoint (header comment added). |
| `pi-models.json` | `bench-suite-local/pi/models.json` | pi 1.7.0 `~/.pi/agent/models.json` template: `api: openai-completions`, `compat.supportsDeveloperRole: false`, `contextWindow: 131072`, `maxTokens: 32768`, `samplingParams.temperature: 1.0`. |
