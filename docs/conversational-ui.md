# LabFix AI 2.0

LabFix runs as a single localhost web application. React, TypeScript, Vite, Tailwind CSS, Motion, and Lucide provide the interface. FastAPI serves the built frontend and a Pydantic-validated API. A local SQLite database at `.cache/labfix-web.sqlite3` stores chats, including delivered answers and their evidence. The Streamlit launcher and archived TASK-007, TASK-011, and TASK-012 results are available from the same checkout.

## Runtime and conversation context

One Uvicorn worker loads the pinned CPU MiniLM model and the 903-passage NumPy index alongside one llama.cpp b12868 process. The reference Qwen3-4B Q4_K_M profile keeps Vulkan0 with 24 offloaded layers, the 2,048-token context, six threads, the original sampler, and 256 maximum output tokens. The backend exercises the native inference path before setting readiness to `ready`. The browser can open while initialization is in progress.

The router handles greetings, acknowledgments, and identifiable requests for live state, web searches, or local file access without model inference or retrieval. A technical follow-up uses a recent user topic and the latest applicable user-supplied constraint. Assistant text is excluded from embedding queries. For follow-ups, the prompt carries up to four recent messages as untrusted context, with a per-message character cap. The actual Qwen tokenizer enforces the context window. The engine trims old context first, then the lowest-ranked evidence. New technical topics use the established standalone prompt. Conversation history is loaded by SQLite ID.

The model consumes the native llama.cpp event stream. The browser receives immediate status events for warmup, queueing, retrieval, generation and checking. It receives technical text after the completed answer passes the deterministic checks. The web path also checks indented code blocks for documented long options and withholds RAG output with missing or invalid citation IDs. A source ID match does not establish factual support. The optional baseline mode uses the same conversation context and local model with retrieved passages omitted. Prompt caching remains off because all conversations share one native slot and a varied prefix. The existing sampling and memory profile did not change.

The API is loopback-only by default. `GET /api/readiness` reports startup state. `/api/conversations` provides creation, history search and retrieval, rename, and deletion. `POST /api/conversations/{id}/messages` reports `accepted`, `status`, and exactly one terminal event on a connected stream. Terminal events are `final`, `error`, or `cancelled`. `POST /api/conversations/{id}/stop` cancels a queued or active reply. The user turn is retained on cancellation and a completed assistant reply is written transactionally. The library and evaluation routes read the original corpus and saved experiment files.

## Running locally

Use Windows PowerShell 5.1 from the repository root with the prepared TASK-012 environment and Node.js 22.12 or later.

```powershell
.\.venv-labfix\Scripts\python.exe -m pip install -r requirements-web-api.txt
powershell.exe -NoProfile -File .\Launch-LabFix-Web.ps1
```

Add `-NoBrowser` for automated checks, `-Build` to rebuild after frontend edits, or `-CheckOnly` for a setup and build check. Ctrl+C shuts down the web process and its llama.cpp child. The launcher uses `http://127.0.0.1:8502/` by default. The fallback remains available with `powershell.exe -NoProfile -File .\Launch-LabFix.ps1`.

## Browser and runtime measurements

Measured with Playwright in Edge on the Windows laptop with the RTX 3050 4 GiB, using real inference. Browser timings start at navigation or Enter and end when the corresponding element is visible. Only one native model process was loaded at a time.

| Check | TASK-012 Streamlit baseline | LabFix AI 2.0 |
| --- | ---: | ---: |
| Initial screen after navigation | 6.13 s | 0.31 s |
| First progress, cold pip question | 671 ms | 21 ms |
| Cold pip answer, submitted before model readiness | 60.21 s | 16.91 s |
| Warm answer | 6.10 s, standalone Git question | 5.64 s, standalone pip question after restart |
| Warm technical median (six conversational turns) | — | 6.22 s |
| Greeting after a new conversation | — | 97 ms |

The measured browser opened the 2.0 welcome screen 5.31 s after the concurrent launch probe started, including PowerShell, setup validation, and API import. Uvicorn accepted browser requests while the models were still loading. The app reported ready after 12.00 s of in-process prewarming. MiniLM initialization took 10.21 s, index loading 0.96 s, Qwen startup 3.05 s in parallel, and priming 0.57 s. A separate process restart reached readiness in 11.34 s. The Streamlit baseline grouped startup with first-request overhead. It reported 59.35 s server-side for the cold question, including 0.22 s retrieval and 5.67 s generation.

In the measured 2.0 cold pip turn, retrieval took 73 ms, prompt processing 1.85 s, first native chunk 1.86 s after starting the completion, total generation 5.55 s, and checking below 1 ms. Across the six warm technical turns, browser status appeared in 13–28 ms and answers took 5.40–7.52 s. The browser completed an isolated follow-up needing clarification in 45 ms and a live GPU-temperature refusal in 43 ms. A prototype run before parallel prewarming took 68.81 s for the cold browser answer, with 57.96 s inside MiniLM initialization. A separate diagnostic sampled 2.39 s importing PyTorch, 10.50 s importing Sentence Transformers, and 0.16 s initializing the cached weights. Cold starts may vary with host and cache state.

Sampled device-wide GPU usage was 523 MiB before startup, 2,379 MiB after the first answer, and 2,383 MiB after the browser workload. At the last sample, 1,713 MiB of the 4,096 MiB capacity remained. The llama.cpp and Python working sets summed to 3,487 MiB after the first answer and 4,534 MiB after the browser workload. These are point samples, so they do not establish peak consumption.

## Conversational checks

| Live case | Observed result |
| --- | --- |
| `Hello.` | Replied without retrieval or generation. |
| Missing pip → `Are you sure?` | Rechecked the command and cited the Python `ensurepip` documentation. |
| Virtual environment → `What about Windows?` | Kept the Python topic and identified the Windows `Scripts` directory. The command used a generic path placeholder. |
| `Can you show me the previous command?` | Reproduced the prior `venv` command with a source. The model also mislabeled `/` as a backslash in prose, which the deterministic checks did not detect. |
| Docker port mapping → `Explain it more simply.` | Stayed on the Docker topic. Both outputs were withheld because the first suggested an unsupported option and the follow-up supplied no valid citation. |
| Docker memory limit → `Explain it more simply.` | Delivered a cited simplification on the same topic. |
| Switch from Python to Docker and open a fresh conversation | The new standalone query searched Docker. An isolated `Are you sure?` asked for context. |
| Actual GPU temperature | Stated the runtime could not inspect live readings. |
| Browser stop, delete, rename, and server restart | Stopping retained the user turn without a partial assistant reply. Delete removed the stopped chat. The renamed chat, prior replies, and sources survived a full API restart. |

For a controlled real comparison, the Windows follow-up was regenerated in baseline mode from the exact same prior messages, user prompt and model settings. The RAG path reported 7.20 s generation with the `python-venv` citation. The baseline path reported 3.05 s with no retrieved source. That single pair provides a timing and behavior check. It does not provide a correctness score. The separate Evaluation page continues to display the original saved single-turn metrics.

The local tests cover routing, unsupported requests, conversation isolation, token budgeting, citation and command withholding, API contracts, regeneration, cancellation, and SQLite persistence. Playwright exercised live chat and progress, browser reload, renaming, filtering, source selection, regeneration, deleting, the saved experiments, and restart persistence. The Windows launcher passed `-CheckOnly` and was used for both browser-tested server runs. The checked-in corpus, historical evaluation artifacts, and Streamlit fallback files are unchanged.

## Browser captures

| Experience | Screenshot |
| --- | --- |
| Welcome | [Desktop 1440](screenshots/task013/welcome-1440.png) · [Desktop 1280](screenshots/task013/welcome-1280.png) · [Tablet 768](screenshots/task013/welcome-768.png) · [Phone 390](screenshots/task013/welcome-390.png) |
| Active conversation | [Desktop](screenshots/task013/conversation-1440.png) · [Phone](screenshots/task013/conversation-390.png) |
| Generating | [Live progress](screenshots/task013/progress-1440.png) |
| Sources | [Citation drawer](screenshots/task013/evidence-1440.png) |
| Conversation controls | [Desktop search](screenshots/task013/sidebar-1440.png) · [Phone drawer](screenshots/task013/sidebar-390.png) |
| Documentation and results | [Knowledge Library](screenshots/task013/library-1440.png) · [Evaluation](screenshots/task013/evaluation-1440.png) |

The reference image was unavailable. The visual implementation follows the written direction, and the screenshots were inspected for typography, spacing, contrast, and overflow. Image-to-image comparison remains pending. The local corpus constrains coverage, and automated citation and command checks cannot establish factual accuracy. Deterministic routing can miss ambiguous references or older user constraints.
