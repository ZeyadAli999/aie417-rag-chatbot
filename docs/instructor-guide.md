# LabFix AI instructor discussion guide

## Demonstration

Launch the prepared environment with `pwsh -NoProfile -File ./Launch-LabFix.ps1`. Ask a supported Python packaging question, open its retrieved evidence, then enable the comparison without retrieved documentation. Ask for a current machine sensor reading to show the capability boundary. In Evaluation, compare TASK-007, TASK-011 and TASK-012, then show the separate regression set and the reviewer labels.

## Explain the complete pipeline

1. The corpus contains 24 pinned official Python, Git, PyTorch, and Docker documents. The manifest preserves source URLs, revisions, checksums, and licenses. The normalizer keeps line and document structure useful for retrieval.
2. MiniLM tokenizer offsets produce overlapping chunks targeting 180 tokens with up to 30 tokens of overlap. The indexed corpus contains 903 chunks. MiniLM embeds them into 384 dimensions. The content, model revision, and chunk settings identify the validated cache. Retrieval embeds each question with the same MiniLM revision.
3. NumPy computes cosine similarity as `dot(q, d) / (norm(q) * norm(d))`. Zero vectors score zero. Stable descending order resolves ties. The first five chunks and their document IDs go into the default RAG prompt. Scores measure vector similarity.
4. Qwen3-4B Q4_K_M runs locally through the pinned llama.cpp build. The selected RTX 3050 profile offloads 24 layers, keeps MiniLM on CPU, and uses the embedded chat template in non-thinking mode. RAG and baseline use the same model, sampler, seed, and output budget. The baseline has no retrieved documentation.
5. The final prompt asks for essential commands when the excerpts show them and for partial answers when evidence is incomplete. A deterministic check withholds direct personal live-state lookups and unmatched long options in code spans. Syntax and source-ID membership are automatic. Whether a source supports a claim still requires review. The final data keep the raw generated response and displayed answer together.

## Discuss selection, evaluation and failures

The initial small model retrieved relevant documents but often abstained or omitted source IDs. TASK-011 isolated the prompt and budget changes, evaluated a larger quantized model on CPU and partial Vulkan, then selected Vulkan for warm latency and available memory. TASK-012 keeps the same model, index, and sampler. The official runtime fits the available machine with partial offload. File size alone does not describe model, KV, compute and driver memory.

Hit@5 asks whether the retrieved chunks contain any labeled relevant document. Recall@5 asks what fraction of all labeled relevant documents those chunks cover. Neither metric scores the answer or confirms that the labeled excerpt contains the exact command. Treat automatic coverage, citation validity, unsupported handling, and 0–2 correctness/relevance as separate measures.

A documented example temperature was originally mistaken for a current measurement. Another answer attached a real source ID to an invalid Git option. The final verifier can prevent those outputs from being shown, at the cost of withholding parts of answers that could be useful. AMP and virtual-environment answers can still be incomplete. The final and historical records expose these tradeoffs. The review labels identify AI-only judgments. The owner should independently check the worksheet, especially invalid commands, missing steps, mixed abstentions and real-world claims.

The original and challenge sets contain 18 and six cases. Development used previously inspected cases. The seven separate regression prompts were written before the final run, but are a targeted check of known failure categories. Neither exercise demonstrates held-out generalization. See [final results](final-reliability.md) and [AI assistance disclosure](ai-assistance.md).

## Assignment requirement audit

| Original assignment requirement | Submission evidence |
| --- | --- |
| Original, useful chatbot idea | Development troubleshooting for students described in the README and demonstrated in Streamlit |
| At least 20 relevant documents | 24 original technical documents, manifest, official links, licenses and attributions in `knowledge/` |
| Document chunking | `labfix/chunking.py` with tokenizer offsets and overlap checks |
| Embeddings | Pinned MiniLM adapter and validated 903-vector, 384-dimensional index |
| Explicit NumPy cosine and Top-K | `labfix/retrieval.py`, tests for zeros and ties, and default Top-5 evidence |
| Pretrained LLM integration | Pinned Qwen3 GGUF with verified official llama.cpp build and local inference |
| Functional chatbot interface | Streamlit Assistant, Knowledge Library, Evaluation and real desktop captures |
| At least 10 distinct evaluation questions | 18 original plus 6 challenge, with 7 regression prompts reported separately |
| Comparison with and without RAG | Paired raw and displayed answers under matching runtime settings, with timing and review records |
| Source, corpus, and concise README | Source archive with setup instructions, launcher, tests, evidence and reproducible settings |
