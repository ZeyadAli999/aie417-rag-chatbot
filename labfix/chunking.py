def chunk_documents(documents, tokenizer, size=180, overlap=30, *, max_length=None):
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError('Invalid chunk size or overlap')
    limit = min(max_length or 512, getattr(tokenizer, 'model_max_length', 512))
    special_tokens = tokenizer.num_special_tokens_to_add(False)
    if size + special_tokens > limit:
        raise ValueError('Chunk exceeds tokenizer context')
    chunks = []
    for meta, text in documents:
        if not text.strip():
            continue
        offsets = None
        if getattr(tokenizer, 'is_fast', False):
            tokens = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True, verbose=False)
            ids, offsets = tokens['input_ids'], tokens['offset_mapping']
        else:
            ids = tokenizer.encode(text, add_special_tokens=False)
        start = 0
        while start < len(ids):
            end = min(start + size, len(ids))
            while end > start:
                if offsets is not None:
                    first, last = offsets[start][0], offsets[end - 1][1]
                    chunk = text[first:last]
                    # Keep indentation when the window opens on the first token of a line.
                    line_start = text.rfind('\n', 0, first) + 1
                    if not text[line_start:first].strip():
                        chunk = text[line_start:last]
                else:
                    chunk = tokenizer.decode(ids[start:end], skip_special_tokens=True)
                if len(tokenizer.encode(chunk.strip(), add_special_tokens=False)) + special_tokens <= limit:
                    if chunk.strip():
                        chunks.append({'id': f"{meta['id']}:{start}", 'text': chunk, 'metadata': meta})
                    break
                end -= 1
            if end == start:
                raise ValueError(f"Cannot fit a token from {meta['id']} into the embedding context")
            if end == len(ids):
                break
            start = max(start + 1, end - overlap)
    return chunks
