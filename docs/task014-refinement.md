# LabFix AI interaction and design refinement

TASK-014 continues the React and FastAPI app on PR #2 from review commit `6ce7687`. It keeps the existing local runtime, SQLite schema, launcher, Streamlit fallback, pinned models, corpus, and single-turn evaluations.

## Reference review and visual system

The supplied image shows a bright amber upper field that falls through burnt orange into near-black. The conversation uses a dark reading area, warm user bubbles, and smaller versions of the luminous orb next to replies. The supplied conversation PDF shows the original LabFix design and records a greeting and informal verification request both receiving an evidence-withholding message.

The revised welcome screen uses the same lighting direction with a desktop layout that puts the heading and orb side by side. On the phone, the orb sits above a left-aligned, two-line headline. The orb uses a few static CSS gradients with an off-center highlight and shadow. Near-black chat surfaces, warm user bubbles, and softer panel dividers leave the conversation text prominent. The interface uses local system sans-serif fonts and one icon stroke weight.

The geometric LF mark, terminal corner, and negative-space frame were compared in monochrome at 16, 24, and 48 pixels. The LF mark keeps both initials legible at favicon size and uses the same geometry in the sidebar and compact header. LabFix keeps its own wordmark, text composer, and navigation. The reference’s device frames and voice controls are specific to that design. [Logo exploration](screenshots/task014/mark-concepts.svg)

## Conversation architecture

- Explicit greetings, acknowledgments, capability limits, and clear platform or failure statements take inexpensive routes. For ambiguous English, the resident MiniLM encoder compares the message with a small set of intent prototypes using NumPy cosine similarity. A low-confidence request falls back to the established grounded route.
- The resolver reads a bounded tail of 24 messages and selects a recent user topic. It can prefer a named earlier topic within that tail and keeps the user’s platform constraint with the relevant exchange. The actual tokenizer checks the prompt against the 2,048-token context. The engine drops older transcript excerpts first, then lower-ranked retrieved chunks. Previous replies appear in the prompt as context. The indexed documentation supplies evidence.
- Verification retrieves documentation again. Command-only requests can repeat a prior code line with its citation and evidence after running the option check again. A simpler answer can reuse that evidence and has a shorter generation cap. A report of failure with no error asks for the missing diagnostic detail.
- Clear Egyptian Arabic social turns have local responses. For a technical Arabic input, the same Qwen process can produce an English search query using a small JSON grammar. The service validates the result’s schema, length and characters. Translation failure asks for a tool or command name instead of sending a guessed English query.
- Existing option and citation checks remain in place. A scoped normalizer turns documented venv shell examples into copyable commands if the relevant Windows command appears in retrieved evidence. A reply containing a rejected block can retain separate paragraphs with their own valid citations and option checks. These checks do not prove every claim.
- The native Qwen stream still reports real progress. The UI receives technical text at once after the checks, so a provisional command never appears as a final recommendation. Social and safe transformation replies can arrive directly through an immediate final event. No simulated token animation is used.

## Launch and reproduce

From the repository root, use the prepared Python environment and the existing pinned model files. Install the web dependencies if the environment is new.

```powershell
.\.venv-labfix\Scripts\python.exe -m pip install -r requirements-web-api.txt
powershell.exe -NoProfile -File .\Launch-LabFix-Web.ps1 -Build
```

The launcher builds the frontend, starts the local app, and opens the browser once the HTTP server responds. Omit `-Build` for later starts unless rebuilding from source. Stop the launcher with Ctrl+C. Use an isolated database with `LABFIX_WEB_DB` and opt in to `LABFIX_EVAL_RAW=1` only for synthetic acceptance runs. The normal app does not store extra raw model outputs.

```powershell
.\.venv-labfix\Scripts\python.exe scripts\task014_acceptance.py .cache\task014-live.json --label task014 --boundary
node scripts\task014_browser.cjs .cache\task014-screens .cache\task014-browser.json
```

The browser script uses Playwright and Edge. Set `LABFIX_PLAYWRIGHT` to the installed Playwright module path when Playwright is unavailable on Node’s default module search path. Start testing with an empty dedicated chat database.

## Browser measurements

Headless Edge ran at 1440 × 900 and 390 × 844 on the same RTX 3050 laptop with one native inference process. Turn measurements use Enter to the first progress element or answer text committed in the browser. Painting can follow on the next frame. Frame measurements cover the three sampled transitions.

| Measure | TASK-014 observed |
| --- | ---: |
| Welcome heading after navigation | 330 ms |
| Cold model readiness in the API | 12.38 s |
| Cold pip request before readiness, first answer | 16.35 s |
| First progress feedback across measured turns | 2.6–5.6 ms |
| Median first text across four warm generated technical turns | 6.93 s |
| Virtual environment creation and activation, longest warm turn | 9.29 s |
| Prior-command-only response | 36 ms |
| Diagnostic question after a reported failure | 25 ms |
| Click to first committed frame on the evidence panel and sidebar | 11–14 ms |
| Largest sampled frame interval across those three transitions | 16.8 ms |

The earlier TASK-013 browser run reported a 6.22 s warm technical median on a different set of prompts. The new welcome was visible while initialization continued. MiniLM loaded in 10.63 s, the index loaded in 0.88 s, the intent prototypes took 0.10 s, and Qwen loaded alongside them in 2.62 s. Playwright confirmed that cancelling while reading earlier replies kept the manual scroll position. It also checked reduced motion and horizontal fit at 390 px.

Device-wide GPU usage was 954 MiB before the browser run and 2,736 MiB after it, leaving 1,360 MiB of device capacity at the latter sample. The two model-serving processes had 4,464 MiB of combined working set after the run. These are point measurements. [Browser trace](../evaluation/conversation/task014-browser.json)

## Live conversational acceptance

The 27-turn synthetic fixture was defined before the revised live runs. Both versions used the pinned runtime and independent SQLite chats on the same laptop. The reviewed version matched 8 of 27 expected routes. The revised version matched all 27 on the same fixture. The fixture informed tuning, so the counts describe these examples rather than performance on unseen prompts. Two additional turns exercise the context boundary. [Case fixture](../evaluation/conversation/task014-cases.json) · [Reviewed-version run](../evaluation/conversation/task014-baseline-live.json) · [Revised run with raw outputs and decisions](../evaluation/conversation/task014-live.json)

| Case | Observed behavior |
| --- | --- |
| Greetings, informal thanks, and fresh conversation | Replied without retrieval. A verification request in an empty chat asked which step to check. |
| Pip → informal verification → command only | Retrieved the pip documentation again for verification. The command-only turn reused existing evidence and returned one code line and its citation. |
| Reported failure → “why” | Asked for the error and did not invent a cause. |
| Windows and PowerShell | Kept the venv topic. The simpler reply retained the two cited setup steps. A later verification distinguished Command Prompt from PowerShell and showed the PowerShell example with a relative path. |
| Topic change to Git and later verification | Retrieved Git documentation and kept that topic separate from Python. |
| Simple Egyptian Arabic | Greeting and thanks stayed in Arabic. Translated technical queries found the relevant source. The small model can still mix scripts or switch languages in technical prose. |
| Live GPU readings and file access | Explained the capability limit without fabricating a reading or accessing a file. |
| Two long turns | The standalone question used 1,705 prompt tokens. The follow-up used 1,738 after fitting the context and correctly distinguished `git branch -a` from the local-only listing. Both sizes leave the configured output budget within the model window. |

Across 11 ambiguous English turns the MiniLM routing median was 9.6 ms, with a range of 8.4–12.6 ms. The Arabic query translation took 0.93 s in its one technical case. Generated replies had a median generation time of 5.20 s, and the recorded retrieval median on that group was about 14 ms. On the four matched standalone English questions, median server time was 5.24 s on the reviewed app and 5.59 s on the revised app. Several baseline turns gave narrower or incorrect answers quickly, so the matched standalone timing is more useful than treating the old and new mix of generated replies as equivalent.

Generated verification replies can still be verbose. A valid citation confirms source membership, and the option check covers a defined class of flags. Neither establishes that every step is correct or that language output is consistently fluent. The reviewed prompt fixture does not measure broad multilingual coverage.

The full local Python suite passed 59 tests and the production frontend build passed. The acceptance trace and browser capture are separate from the historical single-turn experiment records.

## Screenshot comparison

| Experience | Reviewed TASK-013 | TASK-014 desktop | TASK-014 phone |
| --- | --- | --- | --- |
| Welcome | [Desktop](screenshots/task013/welcome-1440.png) · [Phone](screenshots/task013/welcome-390.png) | [1440 px](screenshots/task014/welcome-desktop.png) | [390 px](screenshots/task014/welcome-mobile.png) |
| Conversation | [Desktop](screenshots/task013/conversation-1440.png) · [Phone](screenshots/task013/conversation-390.png) | [Conversation](screenshots/task014/conversation-desktop.png) | [Conversation](screenshots/task014/conversation-mobile.png) |
| Sidebar | [Desktop](screenshots/task013/sidebar-1440.png) | [Sidebar](screenshots/task014/sidebar-desktop.png) | [Sidebar](screenshots/task014/sidebar-mobile.png) |
| Sources | [Desktop](screenshots/task013/evidence-1440.png) | [Source drawer](screenshots/task014/sources-desktop.png) | [Source drawer](screenshots/task014/sources-mobile.png) |
| Composer | [Desktop](screenshots/task013/conversation-1440.png) | [Composer](screenshots/task014/composer-desktop.png) | [Composer](screenshots/task014/composer-mobile.png) |
| Generation | [Desktop](screenshots/task013/progress-1440.png) | [Generation](screenshots/task014/generating-desktop.png) | [Generation](screenshots/task014/generating-mobile.png) |
| Settings | — | [Settings](screenshots/task014/settings-desktop.png) | [Settings](screenshots/task014/settings-mobile.png) |
| Knowledge Library | [Desktop](screenshots/task013/library-1440.png) | [Library](screenshots/task014/library-desktop.png) | [Library](screenshots/task014/library-mobile.png) |
| Evaluation | [Desktop](screenshots/task013/evaluation-1440.png) | [Evaluation](screenshots/task014/evaluation-desktop.png) | [Evaluation](screenshots/task014/evaluation-mobile.png) |
