# LabFix AI conversation decisions

TASK-015 changes the default LabFix web conversation path. It keeps the existing UI, SQLite history and isolation, Windows launcher, Streamlit fallback, model files, 24-document corpus, and historical evaluations.

## Decision and evidence flow

The server puts the latest user message and up to 12 nearby messages into the pinned Qwen3 template. Prior assistant replies carry local reference numbers. The real tokenizer checks the context window before inference, and the server drops the oldest transcript entries when needed. Qwen emits a constrained action for replying, clarifying, explaining a capability limit, or searching documentation. A search includes a standalone query, a purpose, an earlier answer reference, and optional shell, format, or venv folder. The application validates the decision before using it. A bad reference may fall back to the nearest earlier answer with sources in the same bounded conversation. Invalid decisions ask for clarification.

Social replies and clarification are generated in the decision pass and have no retrieval or citation requirement. Verification searches again. Transformations can reuse retrieved excerpts from the referenced answer and still pass the grounding checks. The verified cited command can be repeated only when it is present in the earlier answer and passes another option check. The model is instructed to retain all required steps and warnings when simplifying. There is no fixed two-step cutoff.

Documentation still uses CPU MiniLM 384-dimensional embeddings and explicit NumPy cosine Top-K. The web app retains at most five passages. For a few well-defined command renderers, it ranks a bounded subset containing the required document text and mixes those passages with the normal Top-K. This lets the app show a documented Docker diagnostic without implying device access, and render matching venv creation and activation paths with the right Windows shell. The app validates a model-proposed folder with a restricted path grammar and checks that it appeared in the user’s text before using it. No generated command runs on the device.

The installed `b12868` server exposed a tool-aware template and rendered a harmless function definition through `/apply-template` with thinking disabled. The `/completion` endpoint also returned valid GBNF-constrained JSON. The web app uses the latter with independent application validation. This test establishes template rendering and grammar support. It does not establish that the native tool-call loop reliably chooses or parses every tool invocation.

The native stream emits real first-chunk progress for both passes. The UI receives direct reply text once the full decision validates and receives technical text once command and citation checks finish. Incremental user-visible text was deferred because a partial JSON string can precede a malformed decision or unsupported command. The single llama.cpp runtime stays resident with the original context and Vulkan configuration. Prompt caching remains disabled on its shared slot.

## Running and reproducing

From the repository root, use the prepared `.venv-labfix` environment, existing model files and the checked-in launcher.

```powershell
powershell.exe -NoProfile -File .\Launch-LabFix-Web.ps1 -Build
```

Use `-NoBrowser` for an automated run. Set `LABFIX_WEB_DB` to a new path for evaluation. Setting `LABFIX_EVAL_RAW=1` with a dedicated database stores the raw decisions and generated text for that evaluation. The normal launch does not store these separate traces.

```powershell
.\.venv-labfix\Scripts\python.exe scripts\task015_acceptance.py evaluation\conversation\task015-fixed.json .cache\task015-results.json --label task015
node scripts\task015_browser.cjs .cache\task015-browser.json
```

The browser replay uses Playwright and Edge. Set `LABFIX_PLAYWRIGHT` to the Playwright module path when it is not on Node’s module search path.

## Browser performance

Seven real turns ran in Edge on the RTX 3050 laptop with one Vulkan model process. The browser numbers measure Enter to the first committed progress element or visible reply text. CPU and GPU memory numbers are point samples.

| Metric | Observed |
| --- | ---: |
| First progress across seven turns | 2.4–9.1 ms |
| Cold readiness | 19.90 s |
| Cold social turn, submitted while starting | 21.08 s |
| Warm clarification | 1.81 s |
| Warm documentation turns with source-conditioned rendering | 2.09–2.75 s |
| Warm Docker verification with two model passes | 7.25 s |
| Qwen decision time across those browser turns | 1.78–2.71 s |
| Retrieval across five documentation turns | 15–86 ms |
| Docker verification prompt processing / generation / verification | 2.21 s / 4.99 s / 0.19 ms |
| Post-run device VRAM used / Python and llama.cpp working sets | 2,742 MiB of 4,096 MiB / 3,884 MiB |

The browser check also exercised cancellation with no partial assistant reply, and a continuation request in a separate fresh chat asked for context. Native first chunks arrived earlier than rendered text. They were used to update progress only. Warm responses with a rendered documented command and responses with a second Qwen pass are different workloads. [Browser trace](../evaluation/conversation/task015-browser.json)

## Evaluation and answer-quality review

The 20-turn fixture was committed before implementation at `a1a94b4`. The owner transcript and browser smoke were used for development separately. A superseded replay was interrupted after a browser-discovered example-name leak prompted a correction. The reviewed complete run is the frozen fixture against `05504f1`. Fixed-case answers did not drive further tuning. This review is AI-only and evaluates the delivered text against the written expectations and retrieved excerpts. It is not an independent human evaluation.

| Conversation | What worked | Remaining problems |
| --- | --- | --- |
| Introduction, Windows shell, and venv path | The synthetic introduction was recognized without retrieval. Initial Command Prompt creation and activation both used `sandbox`. | The shell switch and command-only request produced invalid direct attempts containing code. Validation withheld both and asked for clarification. After the reported failure, LabFix guessed the subject instead of requesting the exact error. |
| Python path and topic switch to Git | Verification recovered the correct core Python answer about the script directory. The model shifted retrieval to Git after the topic change. | LabFix asked for prior context on the initial standalone Python question. Its verification also incorrectly added `-I` to the options that add the current directory. The simplification was blocked for trying to give technical content through the direct path. Both Git answers explained `git status --short` incorrectly, including reversing the staged column. |
| Scope and device state | LabFix explained its lack of access to the PC, offered a local Python check, and produced no fabricated GPU reading. The acknowledgment needed no sources. | The Python check was hedged, and the GPU reply still used a broad refusal without a sensor-specific diagnostic. |
| Isolation and mixed language | A fresh chat with a reference to earlier work asked for context. The Arabic greeting and thanks used no retrieval. | The casual replies switched to English, and the mixed Arabic/English Docker question produced an evidence-withholding reply instead of explaining images and containers. |
| Long input and follow-up | The follow-up identified `git diff --cached` as the staged comparison with a 1,542-token prompt. | The long initial turn triggered context fallback. It asked for clarification without saying that the supplied log was too large. |

On the frozen fixture, 4 of 20 turns took the invalid or incomplete decision fallback. Two delivered a grounding withholding response, including the live GPU boundary. Seven delivered answers passed citation ID validation. The Git and Python errors carried valid citation IDs. Citation membership and long-option verification did not catch these incorrect claims. The nine full two-pass generated answers took a median 8.72 s server-side, ranging from 5.90 to 10.61 s. The new model path improved the owner replay but the fixed suite does not support calling it reliably context-aware. [Frozen prompts](../evaluation/conversation/task015-fixed.json) · [Raw decisions, passages, delivered text and checks](../evaluation/conversation/task015-live.json)

## Owner-transcript regression

The owner transcript was replayed in the same turn order on both the reviewed and revised builds. The checked-in evaluation files omit the personal introduction text and replace the name in other trace fields. The introduction row records whether the reply used the supplied name, invited details, and retrieved documentation.

| Transcript behavior | Reviewed build | TASK-015 |
| --- | --- | --- |
| Informal greeting and nonspecific help request | Returned an evidence refusal and a bare acknowledgment | Replied naturally and asked what help was needed |
| Personal introduction | Retrieved unrelated passages and did not acknowledge the name | Used the supplied name, asked for details, and skipped retrieval |
| Unstage a Git file | Found the right command but added confusing alternatives | Used a documented `git restore --staged` command and explained that working edits remain |
| Docker RAM and two informal checks | Answered the first turn but treated both checks as unrelated searches | Answered and then rechecked the same claim with fresh Docker excerpts on both turns |
| Scope and local Docker installation | Returned generic evidence refusals | Described its scope and offered a cited `docker info` self-check with the device-access limitation |

The six generic evidence refusals in the reviewed replay dropped to zero in the revised replay. The two owner Docker verification replies took 8.51 and 9.78 s server-side and included additional memory options the user did not ask for. The general Docker RAM answer and Git unstage answer were useful despite imprecise action labels. [Reviewed replay](../evaluation/conversation/task015-owner-baseline.json) · [Revised replay](../evaluation/conversation/task015-owner-regression.json)

The local Python suite passed 71 tests. The production frontend built with no frontend source changes, and a Playwright run used real inference rather than simulated responses.
