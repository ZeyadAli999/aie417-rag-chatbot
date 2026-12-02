# Runtime verification

## Model acquisition and CPU index

Both immutable Hugging Face snapshots were acquired with the single `model.safetensors` asset per repository. The downloader also supports standard safetensors shards and their index. Local SHA-256 and byte counts matched the Hub's metadata. [Model file verification](../evaluation/runtime/model-files.json)

The real CPU build produced 903 chunks and 903 finite, nonzero 384-dimensional vectors from the 24 original documents. The largest chunk used 183 tokens, including special tokens. The initial build took 24.72 s and included model loading, chunking, embedding, and cache writing. A checksum-verified reload of the persisted vectors took 0.031 s and was exactly equal to the generated array. Spot checks retrieved the expected sources for pip bootstrapping, staging followed by editing, and Docker restart policies. [Index data and retrieved chunks](../evaluation/runtime/index.json)

## Bounded generation smoke

Qwen CPU float32 model load took 8.40 s. The process reached 9,088.71 MiB sampled RSS, including the index and transient model loading. The steady reading at the end was 6,866.59 MiB and model parameters and buffers occupied 5,888.80 MiB. RSS was sampled every 50 ms. The two prompts used the same system prompt and a 96-token generation cap. [Raw CPU smoke results](../evaluation/runtime/smoke-cpu.json)

| Case | Retrieval | Generation | Generated tokens | Observation |
| --- | ---: | ---: | ---: | --- |
| Git staging after an edit | 262 ms | 20.25 s | 44 | False abstention despite retrieving Git commit and add documentation |
| Exact driver for PyTorch cu124 | 19 ms | 27.45 s | 66 | Appropriate abstention given the evidence |

Both smoke answers abstained without citations. The GPU reported 2,993 MiB free out of 4,096 MiB at the feasibility check. FP16 model parameters alone were estimated at about 2,944 MiB, leaving about 49 MiB for activations, cache and allocator overhead. CUDA was available and the CUDA smoke was skipped because the free capacity was insufficient for a reliable run.

## Completed benchmarks

Both frozen sets ran with CPU MiniLM embeddings and Qwen 1.5B on CPU float32 with six threads, greedy decoding, and a 128-token output cap. The comparison saved all 48 responses.

| Automatic measure | Original, 18 cases | Challenge, 6 cases |
| --- | ---: | ---: |
| Hit@5 on answerable cases | 15/15 (100%) | 4/4 (100%) |
| Mean source Recall@5 | 91.11% | 87.50% |
| RAG answers with valid citation IDs | 0/6 eligible | No eligible answers |
| Explicit insufficiency, RAG / baseline | 12/18 / 0/18 | 6/6 / 0/6 |
| Explicit insufficiency on unsupported cases, RAG / baseline | 3/3 / 0/3 | 2/2 / 0/2 |
| Median RAG retrieval | 22.5 ms | 32.2 ms |
| Median generation, RAG / baseline | 29.00 s / 24.02 s | 23.78 s / 33.73 s |
| Answers at the 128-token cap, RAG / baseline | 7/18 / 16/18 | 0/6 / 6/6 |

Retrieval uses source IDs as relevance labels. The baseline performs no retrieval. The citation denominator excludes uncited answers that explicitly abstain. The challenge set therefore has no eligible citation checks because every RAG answer abstained without citations. The same marker was also present on 9/15 answerable original cases and 4/4 answerable challenge cases.

[Original raw responses](../evaluation/results.json) · [Challenge raw responses](../evaluation/challenge-results.json) · [Machine-readable metrics](../evaluation/automatic-metrics.json) · [Unscored review worksheet](../evaluation/review-worksheet.md)

## Answer quality observations

Original cases Q01 and Q02 retrieved documentation for `venv` and `ensurepip`, respectively. Qwen nevertheless reported insufficient evidence in both. Q01 also suggested installing `venv` through pip. Q08 supplied the main `git branch` command and omitted a source ID. These are AI-assisted spot checks of the saved outputs. Independent scores remain blank.

The measured retrieval scores describe source coverage. Multiple chunks can come from the same document, and a retrieved source ID does not show that the model used its evidence. The 128-token cap also cut off some responses. Latency depends on output length, so a faster median alone cannot establish a better answer.

Keep the current 1.5B model as the reproducible benchmark reference. For a separate quality run, test a concise prompt that requires the citation alongside each claim and compare against Qwen3-4B in non-thinking mode with the official Q4_K_M weights. The published 2.5 GB file makes the larger model a plausible local candidate, although peak memory, speed, and grounding still need measurement. Use both frozen sets and change one condition at a time. [Qwen model card and files](https://huggingface.co/Qwen/Qwen3-4B-GGUF)

## Desktop verification

Playwright drove a real local Streamlit session in Microsoft Edge at 1440 × 1080. It submitted a Git question, waited for both generated answers, checked the retrieved source link, and verified that both answers remained in the session after navigation. It also checked the live corpus count and search, loaded both completed evaluation sets, observed an explicit insufficiency response for an unsupported question, and verified the error shown when a question exceeded the embedding budget.

[Assistant](screenshots/assistant.png) · [Knowledge Library](screenshots/knowledge-library.png) · [Evaluation](screenshots/evaluation.png)
