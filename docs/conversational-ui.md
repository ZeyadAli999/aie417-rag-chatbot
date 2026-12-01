# LabFix AI 2.0

LabFix runs as a single localhost web application. React, TypeScript, Vite, Tailwind CSS, Motion, and Lucide provide the interface. FastAPI serves the built frontend and a Pydantic-validated API. A local SQLite database at `.cache/labfix-web.sqlite3` stores chats, including delivered answers and their evidence. The Streamlit launcher and archived TASK-007, TASK-011, and TASK-012 results are available from the same checkout.

## Runtime and conversation context

One Uvicorn worker loads the pinned CPU MiniLM model and the 903-passage NumPy index alongside one llama.cpp b12868 process. The reference Qwen3-4B Q4_K_M profile keeps Vulkan0 with 24 offloaded layers, the 2,048-token context, six threads, the original sampler, and 256 maximum output tokens. The backend exercises the native inference path before setting readiness to `ready`. The browser can open while initialization is in progress.

The router handles greetings, acknowledgments, and identifiable live-state requests without model inference or retrieval. A technical follow-up uses a recent user topic and the latest applicable user-supplied constraint. Assistant text is excluded from embedding queries. For follow-ups, the prompt carries up to four recent messages as untrusted context, with a per-message character cap. The actual Qwen tokenizer enforces the context window. The engine trims old context first, then the lowest-ranked evidence. New technical topics use the established standalone prompt. Conversation history is loaded by SQLite ID.

The model consumes the native llama.cpp event stream. The browser receives immediate status events for warmup, queueing, retrieval, generation and checking. It receives technical text after the completed answer passes the deterministic checks. The web path also checks indented code blocks for documented long options and withholds RAG output with missing or invalid citation IDs. A source ID match does not establish factual support. The optional baseline mode uses the same conversation context and local model with retrieved passages omitted. Prompt caching remains off because all conversations share one native slot and a varied prefix. The existing sampling and memory profile did not change.

The API is loopback-only by default. `GET /api/readiness` reports startup state. `/api/conversations` provides creation, history search and retrieval, rename, and deletion. `POST /api/conversations/{id}/messages` reports `accepted`, `status`, and exactly one terminal event on a connected stream. Terminal events are `final`, `error`, or `cancelled`. `POST /api/conversations/{id}/stop` cancels a queued or active reply. The user turn is retained on cancellation and a completed assistant reply is written transactionally. The library and evaluation routes read the original corpus and saved experiment files.

## Running locally

Use Windows PowerShell 5.1 from the repository root with the prepared TASK-012 environment and Node.js 22.12 or later.

```powershell
.\.venv-labfix\Scripts\python.exe -m pip install -r requirements-web-api.txt
powershell.exe -NoProfile -File .\Launch-LabFix-Web.ps1
```

Add `-NoBrowser` for automated checks, `-Build` to rebuild after frontend edits, or `-CheckOnly` for a setup and build check. Ctrl+C shuts down the web process and its llama.cpp child. The launcher uses `http://127.0.0.1:8502/` by default. The fallback remains available with `powershell.exe -NoProfile -File .\Launch-LabFix.ps1`.
