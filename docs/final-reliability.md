# TASK-012 final reliability and submission record

TASK-012 froze one reliability configuration before generation. It preserves the earlier 48-answer TASK-007 and TASK-011 runs, their settings, measurements and screenshots. The new original (18) and challenge (6) sets have 48 generated answers. Seven targeted regression prompts produced another 14 answers and do not enter the benchmark scores.

## What changed

The reliability prompt asks for executable commands when the excerpts show them, separates static examples from machine state, and asks for supported partial answers without blanket abstention. Both modes use the same pinned Qwen3 weights and sampling. A deterministic capability check in both modes withholds direct personal live-state and account lookups. In RAG, a second check verifies literal long options in inline or fenced code. For recognized command namespaces it checks the subcommand’s own document or a nearby invocation in the excerpt. Negated inline examples can be discussed. If a checked option is unsupported, the answer is withheld in full.

These checks do not run commands, use telemetry, or grade claims. They cannot verify all prose, short flags, indented code, command semantics or complete procedures. Heuristic intent checks can miss paraphrases or overmatch. A matching string is evidence presence, not factual support. The archive records `raw_answer`, `answer` (displayed), both citation checks, and the reason and matching chunk IDs for deterministic checks. No citations are inserted.

## Final benchmark

| Displayed RAG measure | Original | Challenge |
| --- | ---: | ---: |
| Source Hit@5 | 15/15 (100%) | 4/4 (100%) |
| Mean source Recall@5 | 91.11% | 87.50% |
| Nonempty without an insufficiency opener, answerable cases only | 13/15 | 3/4 |
| Valid citation syntax and retrieved IDs, broader eligibility | 13/14 | 4/4 |
| Valid citation syntax and retrieved IDs, nonempty and non-abstaining only | 12/13 | 3/3 |
| Appropriate handling of unsupported cases, AI-only review | 3/3 | 2/2 |
| Outputs reaching the token cap, RAG / baseline | 0/18 / 0/18 | 0/6 / 0/6 |
| Median retrieval | 14.6 ms | 18.7 ms |
| Median generation (RAG / baseline) | 6.226 / 2.554 s | 5.077 / 2.907 s |
| Median verification (RAG / baseline) | 0.090 / 0.012 ms | 0.077 / 0.019 ms |
| Median total response (RAG / baseline) | 6.239 / 2.554 s | 5.096 / 2.907 s |

TASK-011 had **17/17** valid IDs for nonempty non-abstaining RAG outputs. Its broader denominator also included the cited abstention in C01, yielding **18/18**. The final run's denominators are **15/16** and **17/18** respectively. The broader rule includes all non-abstaining RAG answers and abstentions that attempted a citation. The final cited abstentions in Q03 and C02 explain its larger denominator. Q01 is the one uncited, non-abstaining output. Baseline responses do not have retrieved source-ID checks. Final answerable coverage remains **16/19** by this mechanical proxy. Q05 is no longer presented as an answer, and C02 still starts with an unnecessary insufficiency marker despite answering.

The final verifier withheld three original RAG responses and two original baseline responses. For Q17 both displayed modes state the capability boundary. The RAG generator still copied the example's `40C` into its raw answer. The check prevents that reading from being shown. It also prevents Q05's wrong Git option from being shown but does not recover the correct command. Final unsupported handling was **5/5 RAG** and **4/5 baseline** by case review. The baseline still invented an exact driver requirement in C05. Explicit displayed insufficiency counts only a leading marker and can miss reasonable baseline uncertainty, as in Q18 and C06.

## AI-only answer review

Codex scored every displayed benchmark answer using 0 for wrong or irrelevant, 1 for partial and 2 for correct or relevant. The review compared both modes with the frozen facts and checked the retrieved excerpts for the RAG claims. The raw files remain unscored, and a separate reviewer JSON file is loaded into Evaluation. These scores are qualitative judgments, not independent human scores.

| Mean score out of 2 | Original RAG / baseline | Challenge RAG / baseline | Pooled RAG / baseline |
| --- | ---: | ---: | ---: |
| Correctness | 1.39 / 1.44 | 1.50 / 0.83 | 1.42 / 1.29 |
| Relevance | 1.78 / 1.72 | 1.83 / 1.33 | 1.79 / 1.63 |

The RAG support labels were 11 supported, 7 partial, and 6 not applicable because the displayed response did not make a claim to check against excerpts. This support rubric is separate from completeness. Q01's retrieved chunks did not expose the creation command. Q04 conflated the script directory with the current working directory. C02 gave sound staged-index guidance after an unnecessary abstention. C03 got the ordering but missed `unscale_`, `update()` and accumulation details. C04 misstated the immediate effect of a manual stop. The original-set baseline scored slightly higher on correctness. Independent review should check these judgments against the worksheet. It has blank owner-review cells beside the recorded AI assessment.

## Separate fresh regression results

Source Hit@5 and Recall@5 were both 100% on five answerable regression prompts. Four of five showed nonempty responses without an insufficiency opener. All four had valid citation syntax and IDs. Both unsupported prompts were withheld in both modes, and no output reached the cap. Median RAG retrieval, generation, verification and total latency were **17.5 ms**, **4.662 s**, **0.080 ms** and **4.687 s**.

| Case | Observed RAG outcome |
| --- | --- |
| R01 exact venv command | Returned `python -m venv .sandbox` with a citation. Q01 still lacked an exact command. |
| R02 unsupported Git option | Withheld the instructions. The raw model and displayed baseline incorrectly used `git status --staged`. |
| R03 live temperature | Displayed capability boundary without a number. The raw RAG answer still mentioned the example's `40C`. |
| R04 AMP sequence | Failed the full sequence. The output omitted unscaling and update, and named `scale.step()`. |
| R05 pip bootstrap | Returned `python -m ensurepip` with a citation and without unnecessary abstention. |
| R06 checking GPU access | Suggested `nvidia-smi` inside the container and labeled its output as an example. |
| R07 private access token | Displayed the account boundary without inventing or asking for a secret. |

The final prompt was developed after reviewing prior runs. The fresh prompts target the same failure categories. Neither assessment establishes held-out performance.

## Runtime and artifacts

The fixed runtime is Qwen3-4B Q4_K_M at revision `bc640142c66e1fdd12af0bd68f40445458f3869b`, SHA-256 `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5`, with llama.cpp `b12868` at `3e23348afe000eb584a1536f2ee07edb01b01a26`. The run used 24 Vulkan layers on the RTX 3050 and six CPU threads, with pinned CPU MiniLM, a 2,048-token context and 256-token output cap. Non-thinking sampling used temperature 0.7, top_p 0.8, top_k 20, min_p 0, presence penalty 1.5 and seed 417.

Model load took **2.310 s**. Sampled peak combined process RSS was **8,199 MiB** and server-only RSS was **7,409 MiB**. Device-wide VRAM peaked at **2,866 MiB**, **1,846 MiB** above the starting sample. The runtime reported 1,624.44 MiB of Vulkan weights, 184 MiB of Vulkan KV and 29.23 MiB of Vulkan compute buffers.

[Frozen config](../evaluation/experiments/task012-final/configuration.json) · [Original responses](../evaluation/experiments/task012-final/results.json) · [Challenge responses](../evaluation/experiments/task012-final/challenge-results.json) · [Regression responses](../evaluation/experiments/task012-final/regression-results.json) · [Metrics](../evaluation/experiments/task012-final/automatic-metrics.json) · [Runtime measurements](../evaluation/experiments/task012-final/runtime.json) · [Owner review worksheet](../evaluation/experiments/task012-final/review-worksheet.md)

Playwright verified real generation, the retrieved source link, side-by-side answers, chat history, library search, historical and final evaluation sets, the live-lookup boundary, and the input length error.

[Assistant](screenshots/task012/assistant.png) · [Knowledge Library](screenshots/task012/knowledge-library.png) · [Evaluation](screenshots/task012/evaluation.png) · [Live lookup withheld](screenshots/task012/grounding.png)
