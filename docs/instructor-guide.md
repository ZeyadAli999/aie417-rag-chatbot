# LabFix AI instructor discussion guide

## Demonstration

Launch the prepared environment with `powershell.exe -NoProfile -File .\Launch-LabFix-Web.ps1`. Ask how to list local Git branches, inspect Sources, and switch the next turn to the mode without retrieval in Settings. Ask for a current machine sensor reading to show the capability boundary. In Evaluation, compare the initial Qwen2.5 run, Qwen3 recovery, TASK-012 reliability, and the final offline release. The conversation replay counts and timings are shown separately.

## Explain the complete pipeline

1. The corpus contains 24 pinned official Python, Git, PyTorch, and Docker documents. The manifest preserves source URLs, revisions, checksums, and licenses. The normalizer keeps line and document structure useful for retrieval.
2. MiniLM tokenizer offsets produce overlapping chunks targeting 180 tokens with up to 30 tokens of overlap. The indexed corpus contains 903 chunks. MiniLM embeds them into 384 dimensions. The content, model revision, and chunk settings identify the validated cache. Retrieval embeds each question with the same MiniLM revision.
3. NumPy computes cosine similarity as `dot(q, d) / (norm(q) * norm(d))`. The original baseline keeps stable Top-5 ordering. The final web app takes dense candidates from a routed query and, where useful, from the user’s wording. It combines them with weighted term matches, reranks, removes near-duplicates, and supplies selected excerpts from up to five chunks.
4. Qwen3-4B Q4_K_M runs locally through the pinned llama.cpp build. The RTX 3050 profile offloads 24 layers, keeps MiniLM on CPU, and uses the embedded chat template in non-thinking mode. Both modes use the same model, sampler, seed, and output budget. The RAG mode also uses its evidence-dependent renderers and checks.
5. The final prompt asks for essential commands when the excerpts show them and for partial answers when evidence is incomplete. A deterministic check withholds direct personal live-state lookups and unmatched long options in code spans. Syntax and source-ID membership are automatic. Whether a source supports a claim still requires review. The final data keep the raw generated response and displayed answer together.

## Discuss selection, evaluation and failures

The initial small model retrieved relevant documents but often abstained or omitted source IDs. TASK-011 isolated the prompt and budget changes, evaluated a larger quantized model on CPU and partial Vulkan, then selected Vulkan for warm latency and available memory. TASK-012 keeps the same model, index, and sampler. The official runtime fits the available machine with partial offload. File size alone does not describe model, KV, compute and driver memory.

Hit@5 asks whether the retrieved chunks contain any labeled relevant document. Recall@5 asks what fraction of all labeled relevant documents those chunks cover. Neither metric scores the answer or confirms that the labeled excerpt contains the exact command. Treat automatic coverage, citation validity, unsupported handling, and 0–2 correctness/relevance as separate measures.

A documented example temperature was originally mistaken for a current measurement. Another answer attached a real source ID to an invalid Git option. The final verifier can prevent those outputs from being shown, at the cost of withholding parts of answers that could be useful. AMP and virtual-environment answers can still be incomplete. The final and historical records expose these tradeoffs. The review labels identify AI-only judgments. The owner should independently check the worksheet, especially invalid commands, missing steps, mixed abstentions and real-world claims.

The original and challenge sets contain 18 and six cases. Development used previously inspected cases. The seven separate regression prompts were written before the final run, but are a targeted check of known failure categories. Neither exercise demonstrates held-out generalization. See [final results](final-reliability.md) and [AI assistance disclosure](ai-assistance.md).

## Assignment requirement audit

| Original assignment requirement | Submission evidence |
| --- | --- |
| Original, useful chatbot idea | Development troubleshooting for students described in the README and demonstrated in React and Streamlit |
| At least 20 relevant documents | 24 original technical documents, manifest, official links, licenses and attributions in `knowledge/` |
| Document chunking | `labfix/chunking.py` with tokenizer offsets and overlap checks |
| Embeddings | Pinned MiniLM adapter and validated 903-vector, 384-dimensional index |
| Explicit NumPy cosine and Top-K | `labfix/retrieval.py`, tests for zeros and ties, and default Top-5 evidence |
| Pretrained LLM integration | Pinned Qwen3 GGUF with verified official llama.cpp build and local inference |
| Functional chatbot interface | React/FastAPI Chat, Knowledge Library, Evaluation, saved SQLite history, and Playwright runs. Streamlit is also available. |
| At least 10 distinct evaluation questions | 18 original plus 6 challenge, with 7 regression prompts reported separately |
| Comparison with and without RAG | 48 paired web benchmark responses across the original and challenge sets, with 14 separate regression responses, timings and AI-only review |
| Source, corpus, and concise README | Source archive with setup instructions, launcher, tests, evidence and reproducible settings |
