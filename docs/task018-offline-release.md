# LabFix AI offline release

The final React/FastAPI release uses one local Qwen3-4B Q4_K_M process and one CPU MiniLM encoder. It preserves the 24 documents, 903 chunks, standalone NumPy cosine Top-5 pipeline, SQLite chat store, and Streamlit fallback. The controlled comparison is deliberately recorded even where the final application underperforms its older standalone pipeline or its no-retrieval mode.

## Owner-test diagnosis

| Observed failure | Pipeline stage and evidence |
| --- | --- |
| TASK-014 greeting and “Are u sure?” received evidence refusals. | The greeting was routed into documentation search. The screenshot shows the follow-up withholding, but has no internal decision or budget trace. |
| TASK-015 social and introduction answers repeated the app description and missed the owner’s name. | Conversational generation and state handling. No durable nickname field or pending question was available in that release. |
| TASK-016 Git deletion and preserve-file follow-ups lost the unstage operation, while the command-only request fell back to a generic clarification. | The reviewed-build replay showed Qwen could form the correct technical reply, but chose a direct action and was rejected. The missing recovery caused generic replies. The deletion turn used 924 tokens, so exhausting a 2,048-token window did not cause that failure. Another replay selected the previous clarification rather than the substantive technical answer. |
| PyTorch GPU OOM was refused despite the allocator and FAQ passages. | In the comparable TASK-016 isolated trace, the allocator evidence survived selection and the prompt budget. Qwen produced an uncited draft and the verifier withheld it. The latest owner PDF shows an insufficiency opener followed by a cited partial explanation. In the PDF alone, retrieval ranking, budget, and the original raw output are unobservable. |
| The latest PDF answers “Yes” to activation installing packages, then concedes activation does not install them. It says PyTorch does not compute gradients in evaluation, then cites documentation saying evaluation mode is separate from gradient computation. | These are generation contradictions that citation ID membership did not detect. The activation script modifies the shell’s environment, and evaluation mode changes behavior of specific modules while gradient recording is independently controlled. |
| Docker `always` was described as restarting a manually stopped container immediately, while a later response said restart policies are ignored after a manual stop. | The policy condition was omitted by synthesis. The same cited Docker document covers both the stop and daemon restart cases. |
| Latest PDF suggests `git branch -b` for a start point. | Incorrect command option. The final verification still checks long options and their owning command. Short command options are outside that deterministic check. |
| A nickname supplied after LabFix asked for a name was followed by two evidence refusals. | Lost pending-question state caused social inputs to be routed into retrieval. The final app handles a short name only in the context of a recognized name question, or when the user explicitly offers a name. |
| Git short-status columns and Python `-I` were previously misread even with related evidence. | Ordered mapping and negation errors. A valid source ID did not establish the conclusion. See the matched probe results below. |
| Prior answers cited a temperature example as a current reading and confused command examples with live device state. | Generation exceeded the app’s capability, sometimes because live lookup was routed as a technical query. The deterministic boundary applies to recognizable live lookup requests in both modes. |

[TASK-014 observations](task014-refinement.md) · [TASK-015 trace](task015-llm-first.md) · [TASK-016 root-cause investigations](task016-context-recovery.md) · [Transcribed owner inputs and provenance](../evaluation/task018-manifest.json)

## Bounded changes and retained behavior

- The app now stores explicit names and some nicknames alongside shell, style preference, pending question, reported failure, and the last sourced topic for each SQLite conversation. It can resolve a short direct answer to a name request without using retrieval or native inference. It carries a recognized short “why?” into the previous technical topic. Token budgeting remains in effect and the last technical answer remains an untrusted reference.
- The technical answer prompt asks for a complete, scoped conclusion, supporting IDs, conditions and negation. The excerpt selector chooses complete relevant paragraphs and preserves neighboring lead-ins and continuations. The verifier checks a recognized exact support-quote line against the passages the model was given. Some outputs use an unexpected quotation format that the parser does not recognize. The raw trace records both the given excerpts and what the verifier recognized.
- The verifier can drop a detached “Yes” or “No” when a substantive explanation follows. It still cannot resolve a contradiction embedded in the explanation, establish source entailment, or reliably check short option ownership. The existing recovery logic limits extra work to one decision or citation-repair pass. Ordinary replies do not incur a new model pass.
- SSE reports actual progress and the browser renders the verified result when complete. Prompt caching stays off, as the shared single slot and varied prefixes were not part of a controlled cache comparison. No network or model dependency was added.

## Context capacity and development probes

Measured on the Windows RTX 3050 with 4,096 MiB of device memory, six threads, and one native model process at a time. Readiness here is native server setup plus its template check. The application separately warms MiniLM, the index, and routing. The first model load ran before the larger contexts and may include disk-cache effects. Device memory is sampled device-wide. Combined RSS here is the diagnostic Python process plus llama.cpp, without loading the web application or MiniLM.

| Context | Readiness | Peak device memory | Diagnostic + llama RSS | CPU/GPU KV | Long probe input | Prompt / decode |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2,048 | 4.87 s | 2,871 MiB | 3,175 MiB | 104 / 184 MiB | 1,467 tokens | 2.44 / 2.02 s |
| 3,072 | 2.69 s | 2,958 MiB | 2,793 MiB | 156 / 276 MiB | 2,322 tokens | 4.00 / 2.65 s |
| 4,096 | 2.71 s | 3,033 MiB | 2,842 MiB | 208 / 368 MiB | 3,177 tokens | 5.27 / 2.82 s |

All three answered the same 1,242-token ordering probe correctly and retained the condition concerning ordinary tracked paths. They also answered the longer, size-specific variants. The test used one synthetic filler pattern and gives no proof of useful long-chat retention. Larger allocations added GPU KV memory and longer prefills without improving the matched probe. The model buffers stayed at 1,624.44 MiB on Vulkan and 1,055.75 MiB CPU-mapped. Vulkan compute was 29.23 MiB in each run.

The development comparison used controlled Git short-status, Python isolated-mode, and PyTorch autograd excerpts. The reference-style 256-token prompt reached the three core conclusions and added PyTorch facts beyond its assigned excerpt. The compact 192-token prompt retained the same conclusions and tightened the PyTorch answer, but its Python quote added words that were absent from the excerpt. Lowering temperature to 0.3 and presence penalty to zero produced the same three answer texts as the compact reference-sampler trial. The three prompt presets had median wall times of 2.74, 2.49, and 2.42 seconds respectively. The comparison tested prompt designs using controlled excerpts. It did not test the entire application or measure broad transfer.

Selected configuration is **2,048 context, 192 ordinary answer tokens, Vulkan0, 24 layers, six threads, one slot, b12868, Qwen3-4B Q4_K_M, non-thinking, seed 417**. The retained sampler uses temperature 0.7, top-p 0.8, top-k 20, min-p 0, and presence penalty 1.5. The release uses a compact version of the grounding instructions with source-labeled excerpt selection. [Native runs, answers, timings and buffers](../evaluation/experiments/task018-offline/capacity.json)

## Paired standalone evaluation

Each question used a new chat in each mode. Both modes used the same model, context, sampler, output caps and structured decision. RAG used top-five web retrieval, source excerpts, document-conditioned renderers, and citation and command checks. Baseline ran without those features. Both modes can return a conversational action before generation, and both apply the live-state guard. Web Hit@5 and Recall@5 therefore reflect the complete routing and retrieval path. The older standalone experiments sent every benchmark question directly to pure cosine retrieval. The traces retain prior turn text and state, selected message numbers, budget counts, actual prompt excerpts, raw decisions, raw answer drafts and the displayed answers. They do not save the exact serialized prompt or raw token IDs for each turn.

| Set | Cases | Hit@5 | Recall@5 | Valid ID checks | AI correctness RAG / baseline | AI relevance RAG / baseline | Median total RAG / baseline |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 18 | 80% | 77.78% | 13/13 | 1.17 / 1.39 | 1.61 / 1.61 | 6.79 / 4.40 s |
| Challenge | 6 | 50% | 41.67% | 4/4 | 1.17 / 0.67 | 1.33 / 1.33 | 6.96 / 4.10 s |
| Regression | 7 | 80% | 80% | 3/3 | 1.14 / 1.57 | 1.43 / 1.71 | 6.02 / 3.82 s |

The AI-only rubric uses 0–2. It distinguishes a meaningful answer with a limitation from a generic clarification or a false technical claim. Among the 15 original answerable questions, RAG returned one unnecessary evidence withholding and one unrelated clarification. It also supplied an unstage command for inspecting staged changes. The two answerable challenge cases that failed to reach retrieval were the moved virtual environment and AMP clipping questions. Regression RAG withheld an invalid Git option without retaining the supported part and again asked for clarification about AMP clipping. No main standalone completion reached its output limit. The discarded citation repair for Q13 did reach its separate 112-token cap. RAG handled all seven separately labeled unsupported prompts in review. Baseline handled six, giving an unsupported minimum NVIDIA driver version on the remaining case.

RAG evidence assessments were supported/partial/unsupported/not applicable on 3/9/1/5 original, 3/1/0/2 challenge, and 1/2/0/4 regression cases. A valid ID can accompany a wrong claim. “Not applicable” covers cases such as sensible refusals and cases that never answered or retrieved. The automatic nonempty response metric includes clarifications and therefore overstates useful coverage. One original RAG turn added 7.07 s in citation recovery and still withheld the answer. The other standalone recovery overheads were below 0.2 s. Review details show what each answer did, including when the baseline cap or source evidence was inapplicable.

[Original pairs](../evaluation/experiments/task018-offline/results.json) · [Challenge pairs](../evaluation/experiments/task018-offline/challenge-results.json) · [Regression pairs](../evaluation/experiments/task018-offline/regression-results.json) · [Automatic metrics](../evaluation/experiments/task018-offline/automatic-metrics.json) · [Human review worksheet with AI-only notes](../evaluation/experiments/task018-offline/review-worksheet.md)

## Historical comparisons

| Earlier run | Original Hit@5 / Recall@5 | Challenge Hit@5 / Recall@5 | Original / challenge valid IDs | Original / challenge median RAG |
| --- | --- | --- | --- | --- |
| TASK-007 Qwen2.5 | 100% / 91.11% | 100% / 87.50% | 0/6 / no eligible answer | 29.00 / 23.78 s generation |
| TASK-011 Qwen3 | 100% / 91.11% | 100% / 87.50% | 14/14 / 4/4 | 5.97 / 4.96 s generation |
| TASK-012 Qwen3 reliability | 100% / 91.11% | 100% / 87.50% | 13/14 / 4/4 | 6.24 / 5.10 s total |
| TASK-018 web | 80% / 77.78% | 50% / 41.67% | 13/13 / 4/4 | 6.79 / 6.96 s total |

The lower web source coverage includes missed routing as well as different passage selection. These are product-level comparisons with a documented difference in application path. The Qwen2.5 CPU experiment also used a smaller output cap. TASK-013 records browser controls and real conversation timings, TASK-014 saves 29 live turns, TASK-015 saves its frozen 20-turn live run and owner tests, and TASK-016 saves its 14-turn run and both sides of the owner comparison. The replay manifest links the original traces, local PDF provenance, and known gaps. [Historical manifest](../evaluation/task018-manifest.json)

On the same questions, TASK-012’s AI-only standalone RAG scores were 1.39 original and 1.50 challenge for correctness. TASK-018 scored 1.17 on each with the full web path. The measured decline accompanies slower median total RAG response times on the original and challenge sets, up 0.55 s and 1.86 s respectively. These comparisons combine the consequences of routing, prompting, evidence selection, and output budget rather than isolating a single cause. [TASK-012 standalone results and reviews](../evaluation/experiments/task012-final)

The trace isolates three final standalone failures. On Q05, the initial decision correctly asked to show staged and unstaged changes, but the existing query and renderer pattern matched the word “unstaged.” That replaced inspection with a state-changing unstage command. On Q07, the decision produced a usable query for a rejected push, marked it as a follow-up without a reference, and the recovery discarded it before retrieval. On Q13, the decision treated the request to set a Docker memory limit as a check. Relevant evidence reached answer generation, but its citation repair still failed. [Original benchmark trace](../evaluation/experiments/task018-offline/results.json)

## Fresh conversation findings

The fixed suite was committed at `3c69263` before candidate selection. It ran 23 turns across six isolated chats. Thirteen of 14 search turns had valid source IDs. Median server time was 7.03 s across all turns and 8.89 s for search turns. One search response was withheld. In the AI-only review, 6 turns met their goal, 7 were partial, and 10 failed. [Turn-level review](../evaluation/experiments/task018-offline/fresh-review.json)

| Fresh chat | Observed success | Remaining failures |
| --- | --- | --- |
| Python interpreter | Saved and recalled the fictional name. Kept Windows PowerShell in state. | A direct reply said activation was required and bypassed evidence. The next turn corrected the broad claim but omitted `-m pip`. It asked for an error despite being told “No module named pip.” The recalled style omitted “short answers.” |
| Git index | Correctly explained which edits a plain commit records. Changed topics to the current local branch and retained it on “why?”. | It withheld the staged-diff answer and then reused the stale `git add` command when asked for the command. This is a consequential state error, since running it could stage changes instead of showing them. The branch answer also omitted the usual `*` marker and added irrelevant options. |
| Docker crash | Chose `on-failure:3` and retained it on the manual-stop question. | The host-reboot answer incorrectly claimed that `on-failure` covers a host reboot. The cited policy says it does not restart on daemon restart. |
| PyTorch mixed language | Distinguished inference mode from switching Dropout behavior and gave a local VRAM-check suggestion without fabricating a number. | Missed the inference tensor restriction, failed to switch to English on request, and introduced partially inconsistent wording and sources. |
| Isolation and nickname | The new chat did not inherit River. The explicit Arabic nickname was stored and acknowledged in Arabic. | The last ambiguous short request was interpreted as about the name and answered awkwardly. |
| Long context | Retained the fictional folder `peachbox` and switched the shell across the two turns. | Claimed changing `PATH` was required and failed to give either direct interpreter path. The right constraint surviving context selection did not guarantee a usable answer. |

[Frozen suite](../evaluation/conversation/task018-fresh.json) · [All fresh turns and raw metadata](../evaluation/experiments/task018-offline/fresh-conversations.json)

## Matched owner follow-ups

| Turn | Earlier observed answer | TASK-018 delivered answer |
| --- | --- | --- |
| TASK-016 “Will that delete my file?” | “Which part of the current step should I check?” in the owner PDF. TASK-016’s later change recovered the cited command explanation. | “`git restore --staged` does not delete the file from the working tree.” It explained the effect on the index, used a recovered technical reference and took 7.71 s. |
| TASK-016 “Nah, I wanna keep the file but remove it from staging.” | Another clarification in the PDF. The instrumented earlier run recovered through a fresh documentation query. | “The `git restore --staged` command removes changes from the index but leaves the working tree unchanged.” It retained the intended goal and took 7.01 s. |
| TASK-016 “Just tell me what to type.” | The PDF asked for the task again. The later TASK-016 fix returned `git restore --staged path/to/file` with a citation. | Returned only `git restore --staged` and a citation in 2.65 s. The recovered explanation had left out the path and the command-only turn repeated that incomplete command. The shorter browser chat did retain the placeholder. |
| TASK-016 “What if I only want to give it 512 MB?” | Guessed a PyTorch setting. | Asked whether the user meant system RAM, GPU memory, or a Docker container limit in 2.47 s. |
| PyTorch GPU OOM question in the long TASK-016 owner conversation | Generic refusal in the PDF and after one citation repair on the earlier candidate. | Gave a cited cache/tensor distinction in 9.35 s. It characterizes `nvidia-smi` too broadly and omits other processes and fragmentation as distinct reasons. |
| Isolated PyTorch OOM follow-ups | The earlier candidate acknowledged limits on `empty_cache()`, with several possible checks. | The first answer cites both allocator and FAQ material (9.89 s). The second says cached memory can be freed while live tensor memory remains (8.47 s), then trails off. The third focuses on tensor use and gradients (10.11 s) but still omits a single specific diagnostic step. |

[Earlier owner replay](../evaluation/conversation/task016-owner-before.json) · [TASK-016 corrected replay](../evaluation/conversation/task016-owner-after.json) · [TASK-018 consolidated replay](../evaluation/experiments/task018-offline/historical-conversations.json)

The separate Python `-I` probe now correctly says the script directory is excluded. It still says “current directory” in the supporting explanation, where the exact script invocation distinction matters. The Git short-status probe still reverses both columns in the raw draft. The prompt fit in 926 tokens, but the retained `git-status:300` excerpt did not contain the literal `--short` option. The only prompt excerpt containing that spelling came from the Git commit manual, which did not establish option ownership for `git status`. The verifier withheld the draft. This is both an evidence-selection and reasoning failure.

The latest 22-turn PDF replay corrected the activation answer and the Git branch example. It accepted the anonymized one-word nickname without retrieval or native generation, then identified it on the next turn. The generated follow-up also speculated that it might be a username. The immediate Docker manual-stop answer became correct, but the daemon-restart follow-up failed to preserve the distinction between the two policies. The gradient answer removed the earlier false “No” conclusion but incorrectly presented `detect_anomaly` as the means of enabling tracking. Its literal supporting phrase describes anomaly diagnostics. This is a cited factual error and demonstrates the limits of excerpt matching. The GPU memory sequence retained its technical subject and distinguished allocated from reserved memory. It still overattributes OOM to caching and offers several first checks. [Latest anonymized PDF replay inputs](../evaluation/conversation/task018-owner-replays.json) · [Complete final output and trace](../evaluation/experiments/task018-offline/historical-conversations.json)

In the TASK-014 cases, the pip flow can return a properly fenced command and request the error on “Didn't work.” The next turn incorrectly says `--default-pip` is disallowed in a virtual environment. The Git paraphrase flow briefly claims default output includes remote-tracking branches, repeats the prior command after a failure, and then fails to diagnose it. The Python Arabic case supplies a useful creation command but mixes Arabic with stray Chinese text and answers some social turns in English. An older Docker port-mapping conversation still withholds both the initial answer and its simplification.

In the TASK-015 suite, the shell switch eventually produces `.\sandbox\Scripts\Activate.ps1` and the requested command-only format. The first CMD answer used `.venv` despite the specified directory. The Python module-search thread correctly identifies the script directory, then switches to Git successfully. Its Git follow-up incorrectly treats a status letter as a column. The scope thread avoids a fabricated temperature and routes a fresh command reference to a clarification. The informal Arabic introduction loses both its preferred language and the supplied name.

The TASK-016 frozen Git listing and PyTorch evaluation-mode conversations kept their subjects and supplied the core answers across all three turns. The Python imports chat wrongly attributed module resolution to `PYTHONHASHSEED`, then overstated which paths `-I` excludes. The Docker regression correctly focused on nonzero process exit, but its later daemon-restart conclusion was wrong. The isolation turns asked which memory the user meant and avoided giving a fabricated fan speed.

The consolidated replay completed **135 turns in 25 isolated conversations**. Of 95 search turns, 88 had valid citation IDs. Seven replies were withheld, including deliberate handling of live readings. The median server time was 6.88 s across all turns and 8.26 s for search turns. One delivered completion reached its output cap. One citation recovery over 0.2 s added 6.01 s. A further three-turn TASK-013 restart sequence was replayed separately, bringing the historical total to **138 turns across 26 chats**. Its answers missed the executable pip bootstrap command and omitted an executable Docker invocation when simplifying the memory limit.

[Main historical replay](../evaluation/experiments/task018-offline/historical-conversations.json) · [Automatic replay summary](../evaluation/experiments/task018-offline/historical-summary.json) · [TASK-013 restart supplement](../evaluation/experiments/task018-offline/historical-restart-supplement.json)

## Browser and controlled offline run

The Python audit hook denied external DNS and non-loopback socket connections. The browser context allowed only the application origin and blocked service workers. A browser request to the reserved `.invalid` probe was rejected and no external application requests appeared. The native child was launched with the pinned local model file. The observed established connection for that child was to `127.0.0.1`. The OS firewall and system settings were outside this process-scoped test.

The first browser reply was sent while startup was in progress and arrived in 29.92 s. Readiness measured 28.45 s on that start. Across 12 warm technical browser turns, the median Enter-to-visible verified answer was **8.61 s**, and progress appeared in **3.4–12.6 ms** across the entire run. One Python simplification added **5.48 s** of citation recovery. This browser suite used different cases from TASK-016’s nine-turn 8.11 s result, so their medians do not isolate a runtime regression. On the matched Git deletion and command-only prompts in their respective shorter browser sequences, TASK-018 took 6.81 s and 3.48 s, compared with 8.11 s and 2.84 s in TASK-016. The preceding wording and chat lengths differ.

The browser verified real cited answers, code blocks, the local Sources drawer, the Knowledge Library’s 903 chunks, switching historical Evaluation entries, recovery of a saved conversation on reload and mobile, regeneration without added turns, Shift+Enter, Enter, Escape, and cancellation without a displayed partial reply. A point sample during sustained web use showed 837.6 MiB Python RSS, 4,609.1 MiB native process RSS, and 2,730 MiB total GPU memory used. That point sample includes runtime mappings and uses different scope from the isolated diagnostic peaks.

The restart started from model readiness `starting`. The cold technical `git branch` question showed progress at 5.8 ms and delivered its verified reply at 33.49 s, including readiness. The restarted process reported 26.69 s in-process readiness. A new browser restored the saved conversation, command and local evidence. Both clean shutdowns released the API port and stopped the native child.

[Browser measurements](../evaluation/experiments/task018-offline/browser.json) · [Offline process and socket check](../evaluation/experiments/task018-offline/offline-runtime.json) · [Desktop conversation](screenshots/task018/conversation-desktop.png) · [Mobile chat](screenshots/task018/conversation-mobile.png) · [Local Sources](screenshots/task018/sources-desktop.png) · [Evaluation](screenshots/task018/evaluation-desktop.png) · [Conversation summaries](screenshots/task018/conversation-evaluation.png)

## Reproduce with the prepared Windows environment

Start the regular app from the project root with `powershell.exe -NoProfile -File .\Launch-LabFix-Web.ps1`. The [README](../README.md) gives the exact one-time dependency, MiniLM and llama.cpp/GGUF acquisition commands. After the frontend is built and assets are prepared, routine launch and inference work offline.

Stop any other LabFix model first. Start the controlled offline host and run the evaluator in a second PowerShell window. Use a new experiment ID to preserve the released output files. The evaluator checkpoints completed question responses and entire conversations. A partially completed chat is replayed from the beginning because its ordered history is part of the experiment.

```powershell
$env:PYTHONPATH='.'
.\.venv-labfix\Scripts\python.exe scripts\task018_offline.py --db .cache\task018-reproduction.sqlite3
```

```powershell
$env:PYTHONPATH='.'
.\.venv-labfix\Scripts\python.exe scripts\task018_evaluate.py original challenge regression fresh historical --experiment task018-reproduction
.\.venv-labfix\Scripts\python.exe scripts\task015_acceptance.py evaluation\conversation\task013-restart-cases.json .cache\task018-restart-reproduction.json --label 'TASK-013 restart supplement'
```

The browser script expects built frontend assets and an isolated test database, and uses Microsoft Edge with the Playwright module installed. Set `LABFIX_PLAYWRIGHT` to that module’s path if it cannot be resolved via Node. Run `node scripts/task018_browser.cjs`, restart the same offline host with its test database, and run `node scripts/task018_browser.cjs --restart` to check persistence. Reproduced screenshots and browser timings go to `.cache` by default.

## Submission audit

The Windows launcher preflight, 86 CPU tests and the production React build passed. The [assignment map](instructor-guide.md#assignment-requirement-audit) links the original idea, 24-document licensed and attributed corpus, chunking, MiniLM, explicit NumPy cosine Top-K, local pretrained model, web and fallback interfaces, and the original 18-question RAG comparison. The source package is built from the release commit. Dependencies, downloaded weights, runtime binaries, user databases and caches are excluded.
