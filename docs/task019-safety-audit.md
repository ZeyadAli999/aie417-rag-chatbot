# TASK-019 final command safety and submission audit

This pass addresses the command and routing failures observed at `ba87bf48f8ff7e505ce364d89f32b550df4a795b`. The paired experiment uses the same local Qwen3-4B Q4_K_M, CPU MiniLM, 24-document corpus, 903-chunk index, llama.cpp b12868, context and sampling settings as TASK-018. The old output files remain unchanged.

## What changed

- **Inspection and mutation use different operations.** The Git staging classifier distinguishes an inspection of staged or unstaged changes from a request to remove something from the index. A recognized read-only request follows that intent even if the model proposes an unstage query. Both answer modes withhold a staging inspection draft containing a standard mutating Git invocation. In RAG, narrow command rendering requires the literal invocation in the matching retrieved Git documentation.
- **Command-only replies follow the active task.** A pure formatting request uses the latest technical query even if the last answer was withheld. An unresolved clarification remains unresolved. Explicit formatting plus a new task is routed using that task. The web engine no longer copies an old assistant command into the final answer or feeds old replies into the command-only prompt. Legacy saved command strings are cleared when loading persisted state.
- **Unstage arguments are scoped.** The app retains one clearly supplied relative path for the current unstage operation. It quotes spaces, honors an explicit replacement, and clears the staging scope on an unrelated operation. Read-only follow-ups do not inherit an unstage command. The explicit renderer adds the required operand and the verifier rejects a bare `git restore --staged` in an unstage answer. With no representable path, it supplies a documented illustrative placeholder. This is a narrow check for known Git operations and path syntax.
- **A damaged pointer can be dropped.** An independently meaningful existing query can proceed as a new search when the pointer is invalid or missing. Technical feature names can establish independence even if “Git” or “PyTorch” is absent. For recovered standalone searches the app uses the original question with pure NumPy cosine Top-5. Other searches keep the existing reranker. A reference-dependent question can still ask for its missing referent.

## Retrieval diagnosis

The CPU diagnostic reran pure NumPy cosine over the identical corpus and MiniLM index on the exact frozen inputs. It compared the resulting source IDs with the saved TASK-018 web selections before prompt budgeting.

| Set | TASK-018 Hit@5 / Recall@5 | Pure cosine Hit@5 / Recall@5 |
| --- | ---: | ---: |
| Original | 80% / 77.78% | 100% / 91.11% |
| Challenge | 50% / 41.67% | 100% / 87.50% |

The rejected-push question, moved-venv question, and AMP clipping question went to clarification in TASK-018, so there were no web passages to rerank. Raw cosine recovered the corresponding Git push, Python venv, and PyTorch AMP sources. In the original staging inspection failure, the route reached retrieval with the wrong unstage operation. The other misses include interpreter-specific Python and multi-source Git commit questions, where even a relevant result did not guarantee complete source coverage. These results justify the fallback for specific routing failures. They do not show that raw cosine should replace all conversational rewrites and ranking.

[Retrieval diagnostic and per-case scores](../evaluation/experiments/task019-safety/retrieval-diagnostic.json) · [TASK-018 report](task018-offline-release.md)

## Targeted real inference

The 13 turns ran across three isolated chats. The original and the stale-command sequence use the same inputs as the cited TASK-018 failures. The explicit filename and replacement path were added to test argument binding.

| Check | TASK-018 observation | TASK-019 observation |
| --- | --- | --- |
| “How do I see staged and unstaged changes?” | Suggested `git restore --staged path/to/file`, which changes the index. | Suggested `git status` and explained that it displays index and working-tree state. |
| Inspect the staged patch, then “Just the command please.” | Withheld the diff answer and returned the earlier `git add` command. | Answered with `git diff --cached` and then fenced just that command with its source. |
| Unstage, verify the effect, then request the command | The longer TASK-016 owner replay under TASK-018 returned bare `git restore --staged`. | The explicit-name variant retained `"notes/today draft.txt"` in the command after both follow-ups, then switched to `config/build.toml` only when requested. Changing the operation to staged-patch inspection produced `git diff --cached`. |
| New chat after an unstage chat | Saved commands were conversation-local, but current goal could drift within a chat. | The separate inspection chat returned `git status` in both its initial and command-only turns. |

The separate disposable Git smoke repository confirmed that `git status` and `git diff --cached` preserved the staged entry. The diff showed the staged edit without the later working edit. Unstaging the filename with a space changed the index and left the working file’s SHA-256 intact.

[Exact targeted inputs](../evaluation/conversation/task019-command-safety.json) · [Final SSE output, raw decisions and evidence](../evaluation/experiments/task019-safety/targeted-conversations.json) · [TASK-018 stale command trace](../evaluation/experiments/task018-offline/fresh-conversations.json) · [Disposable repository check](../evaluation/experiments/task019-safety/git-smoke.json)

## Final paired results

The real web application ran all 18 original and six challenge questions in both RAG and baseline mode, with separate chats. The same deterministic staging guard applies in both modes. Only RAG uses the retrieved evidence and source-conditioned examples. Task-specific review uses the same 0–2 rubric as TASK-018 and AI-only judgments. The worksheet remains available for independent review.

| Set | TASK-018 → TASK-019 Hit@5 | Recall@5 | Valid RAG ID checks | TASK-019 correctness RAG / baseline | TASK-019 relevance RAG / baseline | Median total RAG / baseline |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original, 18 pairs | 80% → 93.33% | 77.78% → 87.78% | 13/13 → 14/14 | 1.33 / 1.39 | 1.78 / 1.61 | 6.97 / 4.57 s |
| Challenge, 6 pairs | 50% → 100% | 41.67% → 87.50% | 4/4 → 6/6 | 1.67 / 0.83 | 2.00 / 1.83 | 8.03 / 4.98 s |

The original RAG correctness mean rose from 1.17 to 1.33, and the challenge mean rose from 1.17 to 1.67. Compared with TASK-018, median RAG response time rose by 0.18 s original and 1.07 s challenge. All six challenge turns had a missing or unsuitable prior reference and used the raw-question fallback. Three earlier clarification failures now retrieve documentation. The rejected-push answer identified remote advancement but did not explain how to integrate the remote work. The moved-venv answer explained recreation and dependency restoration but added unsupported advice to delete the old environment. The AMP answer now gives unscale → clip → step, but omits `scaler.update()` and the accumulation condition. The paired baseline still puts unscale after clipping.

One answerable original RAG case was withheld because the Docker memory-limit answer still lacked usable source labels. Its discarded citation repair hit the 112-token cap, and no main standalone completion hit its cap. The stricter baseline staging guard withheld a mixed inspection draft containing `git commit -v` and lost its usable read-only portion. The original RAG run still misses a relevant interpreter source on one question. Seven TASK-012 regression cases and prior conversation suites remain published in TASK-018 and were outside this rerun. Citation validity still checks source IDs and cannot establish technical correctness.

[Original pairs](../evaluation/experiments/task019-safety/results.json) · [Challenge pairs](../evaluation/experiments/task019-safety/challenge-results.json) · [Automatic metrics](../evaluation/experiments/task019-safety/automatic-metrics.json) · [Review worksheet](../evaluation/experiments/task019-safety/review-worksheet.md)

## Offline and submission verification

The Windows launcher preflight, 90 Python tests, and production frontend build passed. The controlled host denied an external DNS request and reached readiness in 21.58 s. Real Edge allowed only the loopback application origin, denied its external probe, and displayed the three read-only Git answers in 2.37–2.96 s. It opened the local Git status excerpt and loaded TASK-019 in Evaluation. Uvicorn then shut down cleanly, released its port, and stopped the native process.

The release archive uses the existing 24 licensed documents, document chunking, the pinned MiniLM and NumPy cosine Top-K pipeline, the pretrained local generator, the React/FastAPI app and Streamlit fallback, paired evaluations, and source-level setup instructions. The prior experiments and submission checklist remain available.

[Browser measurements](../evaluation/experiments/task019-safety/browser.json) · [Offline shutdown record](../evaluation/experiments/task019-safety/offline-runtime.json) · [Original assignment checklist](instructor-guide.md#assignment-requirement-audit)

## Reproduce the final checks

Prepare the Windows dependencies and pinned local assets from the [README](../README.md). Start the application normally with `powershell.exe -NoProfile -File .\Launch-LabFix-Web.ps1`. For a controlled offline run, use an isolated DB and one model process.

```powershell
$env:PYTHONPATH='.'
.\.venv-labfix\Scripts\python.exe scripts\task018_offline.py --db .cache\task019-audit.sqlite3
```

In a separate PowerShell window, run the evaluator with a new experiment name to preserve the published results. The Edge check expects the built frontend, a Playwright module available to Node, and the published TASK-019 experiment. Set `LABFIX_PLAYWRIGHT` to the installed module path if necessary.

```powershell
$env:PYTHONPATH='.'
.\.venv-labfix\Scripts\python.exe scripts\task018_evaluate.py targeted original challenge --experiment task019-reproduction --fixture evaluation/conversation/task019-command-safety.json
node scripts/task019_browser.cjs
```
