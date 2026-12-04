| model                          |       size |     params | backend    | ngl |  fa | dev          |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --: | ------------ | --------------: | -------------------: |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | Vulkan0      |          pp2048 |      2335.87 ± 54.75 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | Vulkan0      |           tg128 |         78.88 ± 0.77 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | Vulkan0      |  pp2048 @ d8192 |       2149.49 ± 8.29 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | Vulkan0      |   tg128 @ d8192 |         76.57 ± 0.52 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | Vulkan0      | pp2048 @ d32768 |      1852.19 ± 61.25 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | Vulkan0      |  tg128 @ d32768 |         76.44 ± 1.10 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | Vulkan0      | pp2048 @ d65536 |      1572.16 ± 15.66 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | Vulkan0      |  tg128 @ d65536 |         72.07 ± 0.65 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | Vulkan0      | pp2048 @ d131072 |      1313.41 ± 36.20 |
| qwen4exp 35B.A3B Q4_K - Medium |  33.52 GiB |    55.52 B | Vulkan     |  99 |   1 | Vulkan0      | tg128 @ d131072 |         65.95 ± 1.80 |

build: 59b71652 (2595)
