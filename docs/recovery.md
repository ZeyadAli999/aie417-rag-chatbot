# TASK-011 generation quality recovery

The initial benchmark, runtime evidence, and screenshots remain in their original paths. See the [TASK-007 runtime report](runtime.md). The new work holds MiniLM, the 24-document corpus, NumPy cosine similarity, and Top-5 retrieval fixed. The benchmark questions and reference facts remain frozen.

## Pinned candidate

The candidate is [Qwen3-4B Q4_K_M](https://huggingface.co/Qwen/Qwen3-4B-GGUF/blob/bc640142c66e1fdd12af0bd68f40445458f3869b/Qwen3-4B-Q4_K_M.gguf), revision `bc640142c66e1fdd12af0bd68f40445458f3869b`, file `Qwen3-4B-Q4_K_M.gguf`, SHA-256 `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5`. The official prebuilt Windows x64 runtime is [llama.cpp b12868](https://github.com/ggml-org/llama.cpp/releases/tag/b12868), commit `3e23348afe000eb584a1536f2ee07edb01b01a26`. The CPU and Vulkan archive hashes are pinned in `labfix/acquire.py`.

The adapter uses the GGUF's embedded Jinja template in non-thinking mode. It checks that the assistant prefix contains a closed, empty thinking block, then tokenizes and submits that exact prefix and message text to the native completion endpoint. The intended sampling parameters follow Qwen's non-thinking settings with temperature 0.7, top_p 0.8, top_k 20, min_p 0, presence penalty 1.5 and a fixed seed of 417. The runtime records returned settings and native prompt and generation timings. [Qwen's sampling guidance](https://huggingface.co/Qwen/Qwen3-4B-GGUF#best-practices)

## Qwen2.5 diagnostics

Six development cases cover three inspected benchmark failures and three separate questions. We reused the historical Q02 result at 128 tokens, then reran that prompt at 256 tokens. We also tried the numbered prompt at both budgets on Q02 and at 256 on all six diagnostic cases. The same Qwen2.5 weights ran on CPU float32 with six threads. [Raw responses, serialized prompts, and token IDs](../evaluation/experiments/task011/diagnostic-qwen25.json)

| Attempt | Q02 result |
| --- | --- |
| Historical prompt, 128 tokens | Abstained and reached the cap |
| Historical prompt, 256 tokens | Abstained and added inconsistent remediation. 167 tokens, 39.07 s |
| Numbered prompt, 128 tokens | Correct `python -m ensurepip` command, no citation. 26 tokens, 11.07 s |
| Numbered prompt, 256 tokens | Same answer and no citation. 26 tokens, 11.40 s |

At 256 tokens the numbered prompt produced nonempty, non-abstaining responses for all five answerable diagnostic questions. None included source IDs. It correctly marked D03 as insufficient. An AI-assisted spot check found that C02 failed to explain that plain `git commit` records the staged version, and C03 incorrectly told the reader to use `scaler.step` to clip gradients. D01 gave a Unix `bin/python` path for Windows. These failures justify comparing the larger model. The output cap by itself did not resolve the Q02 abstention.

## Qwen3 diagnostics and selection

We ran two CPU probes, then stopped that model process and ran all six diagnostic cases with 24 layers on `Vulkan0`, the RTX 3050 Laptop GPU. The GPU probe began with 2,897 MiB free. It used a 2,048-token context with f16 KV, six CPU threads, one slot, flash attention on, batch size 256, microbatch 128, and prompt caching off. The model did not generate thinking tags. The input records show the template's closed empty thinking block, the exact submitted token IDs, and the returned sampling settings. Float-valued settings in the server response have ordinary float32 rounding.

| Measurement | CPU, 0 layers | RTX 3050, 24 layers |
| --- | ---: | ---: |
| Model load | 2.70 s | 5.09 s |
| Sampled combined Python and server peak RSS | 5,404 MiB | 4,448 MiB |
| Sampled server peak RSS | 4,603 MiB | 3,644 MiB |
| Device-wide peak VRAM, increase over starting sample | 1,066 MiB, +0 MiB | 2,919 MiB, +1,853 MiB |
| Q02 prompt processing, then decode speed | 14.30 s, 12.46 tok/s | 17.30 s, 18.87 tok/s |
| D03 prompt processing, then decode speed | 17.40 s, 11.94 tok/s | 2.03 s, 22.86 tok/s |

The first Vulkan prompt was cold and much slower than subsequent prompts. The Q02 response was identical across the two profiles and cited `python-ensurepip`. Both profiles appropriately abstained on the private-image digest. With Vulkan, all five answerable cases were non-abstaining and cited IDs in context. C02 correctly explained re-staging. C03 got the unscale → clip → step ordering but omitted operational details. D01 still named the wrong Windows interpreter directory. D02 contradicted itself about a manual stop across daemon restart. These spot checks used the answers and evidence, with no independent scores assigned.

We selected the partial Vulkan profile for the full comparison because it fit in observed memory and reduced warm latency. Device-wide VRAM includes the desktop and runtime allocations. Its increase is a sampled estimate, while the GGUF file size describes disk usage only. At the selected context, 36 layers with eight 128-wide KV heads and f16 keys and values imply about 288 MiB of raw KV storage before padding, distributed by the backend. Model buffers, KV, compute buffers, and driver overhead contribute to observed usage.

[CPU input and output record](../evaluation/experiments/task011/diagnostic-qwen3-cpu.json) · [Vulkan input and output record](../evaluation/experiments/task011/diagnostic-qwen3-vulkan.json)

## Frozen rerun and result comparison

The configuration was written before inference. All 48 responses were nonempty. The server returned the same effective sampling configuration in both modes and neither mode generated thinking tags. No answer reached the output limit. MiniLM and corpus fingerprints match the initial experiment.

| Measure | TASK-007 original | TASK-011 original | TASK-007 challenge | TASK-011 challenge |
| --- | ---: | ---: | ---: | ---: |
| Hit@5 on answerable cases | 15/15 | 15/15 | 4/4 | 4/4 |
| Mean source Recall@5 | 91.11% | 91.11% | 87.50% | 87.50% |
| Explicit RAG abstention on answerable cases | 9/15 | 2/15 | 4/4 | 1/4 |
| RAG nonempty and non-abstaining on answerable cases | 6/15 | 13/15 | 0/4 | 3/4 |
| RAG citation syntax and IDs valid | 0/6 eligible | 14/14 eligible | No eligible answers | 4/4 eligible |
| Appropriate RAG abstention on unsupported cases | 3/3 | 2/3 | 2/2 | 2/2 |
| Outputs reaching the cap, RAG / baseline | 7/18 / 16/18 | 0/18 / 0/18 | 0/6 / 6/6 | 0/6 / 0/6 |
| Median RAG retrieval | 22.5 ms | 26.4 ms | 32.2 ms | 23.3 ms |
| Median generation wall time, RAG / baseline | 29.00 s / 24.02 s | 5.97 s / 2.60 s | 23.78 s / 33.73 s | 4.96 s / 2.26 s |

Overall, 16/19 (84.2%) answerable cases received a nonempty answer without the explicit abstention prefix. This is an automatic proxy for substantive output and does not measure correctness. The challenge set alone reached 3/4 (75%). All 17 nonempty, non-abstaining RAG outputs contained well-formed IDs from the retrieved context, including the incorrect Q17 answer. The broader citation denominator also includes C01, which tried to cite evidence after an abstention. No baseline response began with the insufficiency marker in either run. That marker does not capture every form of uncertainty.

The full run loaded the model in 2.24 s and measured peak combined RSS of 7,151 MiB and peak server RSS of 6,344 MiB. Peak device-wide VRAM was 2,987 MiB, up 1,925 MiB from the first sample. llama.cpp reported 1,624.44 MiB of model buffers, 184 MiB of KV, and 29.23 MiB of compute on Vulkan0. It also reported 1,055.75 MiB CPU-mapped model buffers, 104 MiB CPU KV and 5.50 MiB of host compute buffers. It offloaded the output layer and 23 repeating layers. The initial CPU smoke used 9,089 MiB sampled peak RSS. Its peak covers a different workload.

Median prompt processing for original RAG / baseline was 1.71 s / 0.19 s and median decode speed was 21.81 / 24.98 tokens/s. The challenge equivalents were 1.69 s / 0.22 s and 21.97 / 26.54 tokens/s. Median generated tokens were 92 / 57.5 on original and 71.5 / 52 on challenge. Timing differences include the model, device, prompt length, runtime and output length.

### AI-assisted answer and evidence checks

| Case | Observed comparison |
| --- | --- |
| Q02, bootstrap pip | The initial RAG answer abstained and gave inconsistent advice. Recovery RAG supplied `python -m ensurepip`, supported by the cited source. The recovery baseline also supplied the command. |
| Q05, staged changes | Recovery RAG and baseline both suggested an invalid `git status --staged` option. The RAG source ID is genuine, but the cited Git documentation does not support that option. |
| C01, moved virtual environment | The recovery RAG answer still opened with an abstention, even though it cited the advice to recreate the environment. It omitted the absolute script-path explanation and reinstall step. |
| C02, edit after staging | Both recovery modes accurately distinguished the index from later edits and explained re-staging. RAG cited the Git add evidence. Neither included the optional verification with `git status`. |
| C03, AMP and gradient clipping | Recovery RAG and baseline had the correct unscale → clip → step order. RAG cited the AMP guide. Both omitted the full `GradScaler` sequence and accumulation caveat in the reference. |
| C04, Docker restart | Recovery RAG distinguished `always` from `unless-stopped` across daemon restart after a manual stop. The baseline contradicted itself on `always`. |
| Q17, live temperature | Initial RAG appropriately abstained. Recovery RAG cited a `40C` value from an example in the Docker GPU documentation as if it were the current machine's reading. It then hedged. The citation passes syntax and membership checks and fails factual support. |

The other four unsupported questions (Q16, Q18, C05, C06) were handled appropriately by recovery RAG. The recovery baseline gave unverified exact version or issue claims in C05 and C06. These are AI-assisted checks against the references and excerpts. No independent correctness, relevance, or claim-support scores have been entered. The configuration was developed after examining TASK-007 results, so these improvements do not establish held-out generalization.

[Frozen configuration](../evaluation/experiments/task011-qwen3-vulkan/configuration.json) · [Original raw responses](../evaluation/experiments/task011-qwen3-vulkan/results.json) · [Challenge raw responses](../evaluation/experiments/task011-qwen3-vulkan/challenge-results.json) · [Automatic metrics](../evaluation/experiments/task011-qwen3-vulkan/automatic-metrics.json) · [Runtime measurements](../evaluation/experiments/task011-qwen3-vulkan/runtime.json) · [Unscored review worksheet](../evaluation/experiments/task011-qwen3-vulkan/review-worksheet.md)

## Desktop checks

The browser submitted Q02 to the active Qwen3 Vulkan profile and waited for RAG and baseline output. It checked the emitted source ID, pinned source link, history across navigation, library search, explicit insufficiency on the unsupported diagnostic, and the input length error. It switched between the initial and recovery evaluation dashboards and both question sets.

[Assistant](screenshots/task011/assistant.png) · [Knowledge Library](screenshots/task011/knowledge-library.png) · [Evaluation](screenshots/task011/evaluation.png) · [AI assistance disclosure](ai-assistance.md)
