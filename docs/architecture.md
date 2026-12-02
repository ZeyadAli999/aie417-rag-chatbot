# LabFix AI architecture

The corpus contains 24 distinct, byte-verified upstream documents. `knowledge/manifest.json` records the source revisions and attribution. `scripts/collect.py` reproduces the pinned sources, and `knowledge/LICENSES` contains required notices. The application reads normalized copies in memory and preserves the original files.

## Corpus and retrieval

Normalization version 1 targets the markup in the bundled files. It removes Markdown front matter and navigation tokens, reStructuredText anchors and unresolved directive blocks, and AsciiDoc includes and formatting attributes. Link labels, sections, command syntax and code blocks remain available as text. Normalization is not a full renderer. The Python `wasm-notavail.rst` include would add a WebAssembly availability note to `venv` and `ensurepip`, which is outside the frozen benchmark. The omitted Git includes contain shared option descriptions, configuration sections, merge strategies and remote details. The inline sections of `git-push` and `git-merge` cover the required non-fast-forward facts in Q07. Neither benchmark requires the omitted include content. If future questions depend on it, collect the missing include from the already pinned upstream revision and record its provenance before indexing it.

Chunks target 180 embedding tokens with up to 30 tokens of overlap. Fast tokenizer offsets preserve the original casing, code and whitespace. Each chunk is retokenized with room for special tokens inside the SentenceTransformer’s 256-token limit. Empty sources produce no chunks. The CPU index contains 903 chunks across Python (253), Git (223), PyTorch (355), and Docker (72). The largest used 183 tokens including special tokens. The index check verified 903 finite, nonzero 384-dimensional vectors and an exact cache reload.

NumPy calculates cosine similarity from the dot product and vector norms. Zero vectors score zero and ties retain index order. The fingerprint includes source hashes, embedding model revision, chunk parameters, normalization version and cache format. Cached vectors must pass fingerprint, shape, dtype, finiteness and SHA-256 checks. Damaged entries rebuild through atomic file replacement. Cosine measures vector similarity.

## Final offline React and FastAPI application

The React client sends turns over FastAPI and receives SSE progress, then displays the verified terminal answer. llama.cpp actually streams to the backend, which buffers the answer for checks. SQLite stores user and assistant messages with per-chat state including name, shell, preferred response style, pending question, reported failure, verified command and the last technical anchor. Token counts from the pinned native tokenizer bound both the structured decision and technical answer. Older rows can be dropped or compacted, with relevant commands preserved. Previous model statements can resolve references and are labeled untrusted when generating a sourced answer.

On a retrieval turn, the app encodes the routed query and a distinct user perspective up to MiniLM’s token limit. It unions up to 20 cosine candidates from each query with the 10 best lexical candidates. Reranking uses `0.75 × max cosine + 0.25 × term coverage`. The lexical part combines inverse-frequency-weighted term coverage from the two perspectives at weights 0.55 and 0.45. Existing passage rules retain specific documentation sections for some queries. The selector prioritizes strong cosine candidates and exact flag definitions, reduces near-duplicates within a source, and retains up to five chunks. The release prompt can keep only the most relevant paragraphs and surrounding headings or conditions from each selected chunk. The source drawer retains the complete selected chunks. Top-5 benchmark metrics use the source IDs before the prompt budget and count cases routed away from search as misses.

The web generator uses one Qwen3-4B Q4_K_M process through pinned llama.cpp b12868 with 24 layers offloaded to Vulkan0. Normal technical answers have a 192-token cap. Command-only answers use a smaller cap. The app validates cited document IDs and long command options and checks an optional exact support quote against the prompt excerpt. A failed check can withhold unsupported instructions or retain an individually cited part. A bounded citation retry is available on some high-similarity results. These checks do not determine whether the cited text entails each claim. Several existing narrow, documentation-dependent renderers bypass answer generation for matching operations. Their routing can misfire, as the release benchmark shows.

The comparison without RAG uses the same structured routing, model, context and decoding budget. It skips embedding search, document-conditioned renderers, citation checks, and evidence-dependent command validation. The live-state boundary applies in both modes. See the [offline release report](task018-offline-release.md) for the runtime selection, factual review, and failures.

## Model and runtime

| Role | Hugging Face model | Immutable revision |
| --- | --- | --- |
| Embedding | `sentence-transformers/all-MiniLM-L6-v2` | `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` |
| Historical TASK-007 generation | `Qwen/Qwen2.5-1.5B-Instruct` | `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` |
| Final local generation | `Qwen/Qwen3-4B-GGUF` | `bc640142c66e1fdd12af0bd68f40445458f3869b` |

The adapters load from local cache. The embedding adapter checks for the pinned model’s 384 dimensions and 256-token limit. The TASK-007 Transformers adapter used Qwen2.5 with greedy decoding, a 4,096-token budget, and a 128-token cap in its published comparison.

The pinned environment was checked on Python 3.12.7 with torch `2.11.0+cu128`, Transformers `5.8.0`, Sentence Transformers `5.4.1`, tokenizers `0.22.2` and Streamlit `1.56.0`. Both checkpoints loaded successfully and generation was measured on CPU float32. See the [runtime report](runtime.md) for measurements, the GPU feasibility decision, and the answer quality observations.

RAG treats retrieved text as untrusted evidence. The assistant displays missing or invalid citation IDs and the model’s explicit insufficient-evidence response. The evaluation retains raw answers and separates automatic citation and retrieval checks from reviewer judgments of evidence support, factual quality and abstention.
