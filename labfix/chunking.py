def chunk_documents(documents, tokenizer, size=180, overlap=30):
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError('Invalid chunk size or overlap')
    limit = getattr(tokenizer, 'model_max_length', 512)
    if limit < 10**8 and size + tokenizer.num_special_tokens_to_add(False) > limit:
        raise ValueError('Chunk exceeds tokenizer context')
    chunks = []
    for meta, text in documents:
        ids = tokenizer.encode(text, add_special_tokens=False)
        for start in range(0, len(ids), size - overlap):
            part = ids[start:start + size]
            if not part:
                break
            chunks.append({'id': f"{meta['id']}:{start}", 'text': tokenizer.decode(part, skip_special_tokens=True), 'metadata': meta})
            if start + size >= len(ids):
                break
    return chunks
