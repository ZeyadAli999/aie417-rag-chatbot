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
