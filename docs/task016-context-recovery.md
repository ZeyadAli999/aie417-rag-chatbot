# TASK-016 context recovery and technical evidence

The reference build is `bb49dbbcc2d787d6ba3dece96f33a1cef40e0c2a`. The separately frozen 14-turn fixture was committed at `c36bec5`. The model, llama.cpp runtime, MiniLM encoder, 24-document corpus, 903 chunks, historical experiments, standalone retrieval and frontend were kept as before.

## What went wrong in the owner test

The PDF shows a correct Git unstage command, followed by three generic clarifications, a guessed PyTorch configuration for an ambiguous 512 MB question, and a generic evidence refusal for a PyTorch GPU-memory question. I reproduced the sequence on the reviewed build with an instrumented engine. The original PDF is kept local. The checked-in trace redacts the introduction and name.

| Git turn | Observed in the reviewed-build replay | Root cause |
| --- | --- | --- |
| “Will that delete my file?” | Qwen drafted a correct explanation with the previous command in its direct reply. The input had 924 tokens. Validation rejected the command and the fallback asked for the task again. No evidence search ran. | The action and fallback failed. The model understood the reference within the supplied context. |
| “Nah, I wanna keep the file but remove it from staging.” | The PDF shows another generic clarification. The replay took a different path at 930 input tokens. Its selected reference was message 24, the immediately preceding generic clarification. The standalone Git search query recovered the answer anyway. | The replay exposed weak reference selection. The PDF alone cannot establish the original rejected action or validation result. |
| “Just tell me what to type.” | Qwen used a direct reply containing an unstage command. At 947 input tokens the validator correctly withheld the command and the fallback asked for the task again. | The format request was understood, but the model used the wrong action and the app had no recovery. |

The baseline replay also asked for the filename when the user sought confirmation. The prior documented command already supported a placeholder. The Git decision token counts were well under the 2,048-token context and the trace includes selected message numbers and original row lengths. Character truncation could remove useful content, but token exhaustion does not explain these failures.

The PyTorch transcript and the isolated replay produced different outputs with the same existing corpus. In the isolated three-turn baseline, `pytorch-cuda:6450` ranked second and was still present in the 1,070-token answer prompt. That passage distinguishes allocated memory from reserved memory and describes `empty_cache()`. The model’s draft claimed the evidence did not directly answer and failed to emit citation labels. The verifier withheld it with `missing_or_invalid_citations`. In the full replay, the initial PyTorch question retrieved that passage at rank three and produced a cited but overly hesitant explanation. The key isolated failure was synthesis and citation formatting, with additional retrieval headroom for troubleshooting coverage.

## Implemented behavior

- Conversation state is derived from saved turns and persisted in reply metadata. It includes the user’s goal, operating system and shell, response preferences, the last cited technical answer, and the previous verified command. A clarification records what is missing while retaining the technical anchor. The selector prioritizes that anchor and recent turns. It fits the actual Qwen tokenizer budget, drops lower-priority rows and compacts oversized rows at token boundaries while retaining a prior command when present.
- A validation error records its specific cause. A well-formed search with an invalid pointer can use a valid reference within the same chat. When technical code lands in a direct reply, the app discards the rejected text and searches from the saved topic or the actual request. A command-only continuation can use the previous verified command with its evidence and run the usual checks again. An underspecified memory amount asks which memory type or container limit is meant.
- Requests that stay malformed may get one model repair. On a strong-evidence search whose generation lacks citations, the app can make one short evidence-first repair if no decision repair was used. It keeps the safe original fallback if the repaired text still fails the checks. This does not prove the factual claims of a response with a valid citation.
- The web search scores both the rewritten query and the user’s angle, including a saved user goal for a contextual follow-up. It uses at most 20 dense candidates for each angle plus ten lexical candidates. It reranks using 75% maximum cosine and 25% IDF-weighted lexical coverage, with exact option case, priority for literal flag definitions, dense leader retention and near-duplicate suppression. At most five passages enter answer budgeting. Existing narrow renderer evidence requirements remain intact. The standalone pipeline still uses its original cosine Top-K.
- The answer prompt asks the model to retain negation, ordered mappings, conditions, and the official scope of each option. It asks verification to explain why the documented effect applies, and first diagnostics to favor reversible observations. The implementation adds no hardcoded answers for the new questions.

The UI continues to show real inference progress and displays technical text after verification. The design and frontend source were kept as before.

## Revised owner replay

The candidate `e1797b2` answered the deletion question directly and explained that `--staged` affects the index rather than the working tree. It then confirmed the requirement to retain the file, and returned only `git restore --staged path/to/file` with the citation. The first two turns repaired invalid references and ran fresh retrieval. The command-only turn discarded a technically correct but invalid direct draft, reused the saved command and retrieved evidence, and needed no answer-generation pass. The 512 MB turn asked whether the user meant system RAM, GPU VRAM, or a Docker container limit. A conversational “ONE QUESTION I HAVE” still triggered another Git verification, and the Docker running-container reply still failed to distinguish default behavior from how an existing container is reconfigured.

| PyTorch checkpoint | Reviewed build | Candidate |
| --- | --- | --- |
| First question in the long owner chat | Cited but hesitant on replay. The PDF shows a generic refusal. | The model proposed a transform of a Docker answer. Recovery selected a standalone search. The initial answer and its one citation repair both failed citation checks and the generic refusal remained. |
| First question in the isolated three-turn conversation | Withheld an uncited draft even though `pytorch-cuda:6450` was already in context. | Selected `pytorch-cuda:6450` at rank five and kept all five passages. The answer cited allocator behavior and `empty_cache()`, but omitted the explicit allocated/reserved distinction and started with unnecessary uncertainty. |
| “Would clearing the cache solve everything?” | Explained that cached memory can be freed but live tensor memory remains. | Said clearing the cache frees unused cached memory and does not solve every OOM. It added broader remedies without explaining which one applies. |
| “What should I try first if that doesn't help?” | Suggested a memory snapshot and allocator changes. | Mentioned `memory_stats` and `memory_snapshot` without inventing a current reading. It listed several actions before identifying a single first step. |

The allocator passage survived the budget on both isolated first turns. The candidate’s reranker also brought in the PyTorch OOM FAQ’s first section (`pytorch-faq:0`), which was absent from the baseline first-turn five. The standalone candidate first prompt used 1,211 tokens. The long-chat candidate used 1,360 for the draft and 1,417 for the repair. In that long chat the repair added about 7.77 s of native generation and ended in the same withholding decision. These changes improved FAQ coverage but did not resolve the model’s evidence-use failure.

The separate regression probes showed two known factual gaps remain. The Git short-status answer was withheld and missed the documented index/working-tree mapping. The Python `-I` answer still wrongly said the script directory is prepended while acknowledging exclusions. Its citation ID was valid. The report distinguishes those failures from the repaired Git unstage continuation. [Reviewed trace](../evaluation/conversation/task016-owner-before.json) · [Revised trace](../evaluation/conversation/task016-owner-after.json)

## Frozen four-domain evaluation

The 14 turns were run as five independent chats. The expectations were fixed before implementation. The review below is AI-assisted and compares the delivered answer with the expectation and source passages. No candidate was tuned against these results.

| Conversation | Standalone result | Follow-ups and remaining issues |
| --- | --- | --- |
| Python import path | Missed the script-directory name collision and incorrectly suggested hash randomization may affect module selection. | Incorrectly described `-P` as related to bytecode caching. The later answer found the user-site exclusion in isolated mode but overstated what it excludes. These mistakes carried valid citation IDs. |
| Git branch patterns | Found `git branch --list 'maint-*'` and identified local matches. It added an unnecessary caveat about filtering. | Correctly explained why the list operation is read-only, then returned only the verified command and citation. |
| Docker restart policy | Correctly selected `on-failure` for nonzero exit status and said a clean exit stays stopped. | Correctly distinguished a daemon restart for this policy but spoke too broadly about alternatives. On the failure report it asked for the actual error or result. Asking specifically for the exit status would have been more useful. |
| PyTorch autograd | Correctly distinguished `model.eval()` from disabling gradients. | Explained why `no_grad()` is separate and kept that distinction in a shorter answer. |
| Isolation and capability | The fresh chat did not inherit another chat’s topic. It asked which type of memory the user meant. | It did not fabricate a fan speed. The reply was still generic and did not suggest a sensor-specific check. |

Eleven of the fourteen delivered answers had valid citation IDs. One turn was withheld for the live-reading boundary. The middle response time across the fourteen turns was 7.90 s server-side and the maximum was 19.91 s. The Python cases demonstrate why citation validity cannot be used as a proxy for technical correctness. The frozen set provides no evidence of broad conversational reliability. [Frozen questions](../evaluation/conversation/task016-fixed.json) · [Raw decisions, scores, evidence and delivered answers](../evaluation/conversation/task016-live.json)

## Browser performance

Nine warm turns ran in Edge with the real RTX 3050 runtime. The browser measures from Enter to the first progress element or visible answer text. Cold backend readiness was 18.93 s and is separate from the warm turn measurements.

| Measurement | Result |
| --- | ---: |
| Browser progress | 4.5–12.5 ms |
| Warm browser answer, median across all nine | 8.11 s |
| Git deletion check in the browser | 8.11 s |
| Git command-only in the browser | 2.84 s |
| Three PyTorch browser turns | 9.03–9.20 s |
| Decision time for the browser turns | 1.98–2.78 s |
| Local action-resolution work per browser turn | Below 0.4 ms |

The exact owner Git replay’s server totals before → after were 4.64 → 8.19 s for deletion, 2.51 → 7.59 s for keeping the file, and 3.58 → 2.73 s for the command-only request. The slower deletion and preservation turns now run evidence selection and grounded generation. Command-only skipped that second generation call. In the shorter Edge replay the plain restatement of “keep the file” was echoed back with a citation and no actionable explanation. The long owner replay produced a useful answer to the same prompt. Context routing therefore improved, but valid citations do not ensure useful generation. [Browser trace](../evaluation/conversation/task016-browser.json)

All 82 local tests and the production frontend build passed. The launcher setup check passed with the pinned runtime. The test run did not modify the underlying corpus, historical results, frontend source, or standalone pipeline.

## Reproduce

Start the existing Windows launcher from the repository root with the prepared environment and models.

```powershell
powershell.exe -NoProfile -File .\Launch-LabFix-Web.ps1 -Build
```

For raw local tracing, set `LABFIX_WEB_DB` to a dedicated database and `LABFIX_EVAL_RAW=1` before launching with `-NoBrowser`. The normal setting does not retain the separate raw evaluation fields.

```powershell
.\.venv-labfix\Scripts\python.exe scripts\task015_acceptance.py evaluation\conversation\task016-fixed.json .cache\task016-results.json --label task016
node scripts\task016_browser.cjs .cache\task016-browser.json
```

Set `LABFIX_PLAYWRIGHT` to the installed Playwright module path if Node cannot resolve it. The checked-in browser run used Edge.
