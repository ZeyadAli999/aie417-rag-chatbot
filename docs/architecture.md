# LabFix AI architecture

The corpus contains 24 distinct, byte-verified upstream documents. `knowledge/manifest.json` records the source revisions and attribution. `scripts/collect.py` reproduces the pinned sources, and `knowledge/LICENSES` contains required notices. The application reads normalized copies in memory and preserves the original files.

## Corpus and retrieval

Normalization version 1 targets the markup in the bundled files. It removes Markdown front matter and navigation tokens, reStructuredText anchors and unresolved directive blocks, and AsciiDoc includes and formatting attributes. Link labels, sections, command syntax and code blocks remain available as text. Normalization is not a full renderer. The Python `wasm-notavail.rst` include would add a WebAssembly availability note to `venv` and `ensurepip`, which is outside the frozen benchmark. The omitted Git includes contain shared option descriptions, configuration sections, merge strategies and remote details. The inline sections of `git-push` and `git-merge` cover the required non-fast-forward facts in Q07. Neither benchmark requires the omitted include content. If future questions depend on it, collect the missing include from the already pinned upstream revision and record its provenance before indexing it.

Chunks target 180 embedding tokens with up to 30 tokens of overlap. Fast tokenizer offsets preserve the original casing, code and whitespace. Each chunk is retokenized with room for special tokens inside the SentenceTransformer’s 256-token limit. Empty sources produce no chunks. A tokenizer-only check of the pinned corpus produced 903 chunks across Python (253), Git (223), PyTorch (355), and Docker (72). The largest used 183 tokens including special tokens. These counts check preprocessing. The real index command verifies embeddings and reports its own statistics.

NumPy calculates cosine similarity from the dot product and vector norms. Zero vectors score zero and ties retain index order. The fingerprint includes source hashes, embedding model revision, chunk parameters, normalization version and cache format. Cached vectors must pass fingerprint, shape, dtype, finiteness and SHA-256 checks. Damaged entries rebuild through atomic file replacement. Cosine measures vector similarity.

## Model and runtime

| Role | Hugging Face model | Immutable revision |
| --- | --- | --- |
| Embedding | `sentence-transformers/all-MiniLM-L6-v2` | `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` |
| Generation candidate | `Qwen/Qwen2.5-1.5B-Instruct` | `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` |

Both adapters load from the local cache. The embedding adapter checks for the pinned model’s published 384 dimensions and 256-token limit. The generation adapter uses Qwen’s chat template and passes input IDs and attention masks to Transformers. It uses greedy decoding and reserves 256 generation tokens within a 4,096-token application budget. GPU and CPU runtime settings are configurable independently for embeddings and generation.

The pinned environment was checked on Python 3.12.7 with torch `2.11.0+cu128`, Transformers `5.8.0`, Sentence Transformers `5.4.1`, tokenizers `0.22.2` and Streamlit `1.56.0`. The real Qwen tokenizer was exercised in both prompt modes, and the model adapters’ library imports succeeded. Weight loading, memory, inference performance and answer quality require post-MTP verification. Qwen remains the candidate until those checks are complete.

RAG treats retrieved text as untrusted evidence. The assistant displays missing or invalid citation IDs and the model’s explicit insufficient-evidence response. The evaluation retains raw answers and separates automatic citation and retrieval checks from reviewer judgments of evidence support, factual quality and abstention.
