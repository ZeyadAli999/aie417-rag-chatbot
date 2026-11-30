import hashlib
import json
from pathlib import Path
import numpy as np
from .config import EMBEDDING_MODEL

def fingerprint(documents, revision, size, overlap):
    payload = {'documents': [(m['id'], m['sha256']) for m, _ in documents], 'model': EMBEDDING_MODEL, 'revision': revision, 'size': size, 'overlap': overlap}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()

class Embeddings:
    def __init__(self, device='cpu', revision=None, local_files_only=True):
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(EMBEDDING_MODEL, device=device, revision=revision, local_files_only=local_files_only)
        except Exception as exc:
            raise RuntimeError('Embedding model unavailable; download it after MTP training completes.') from exc
        self.tokenizer = self.model.tokenizer
        self.revision = revision or getattr(self.tokenizer, 'init_kwargs', {}).get('_commit_hash')
        if not self.revision:
            raise RuntimeError('Cannot resolve model revision; supply an immutable revision.')
        self.dimensions = self.model.get_sentence_embedding_dimension()
    def encode(self, texts):
        return np.asarray(self.model.encode(texts, show_progress_bar=False), dtype=np.float32)

def cached_vectors(embedder, documents, chunks, size, overlap, cache_dir):
    key = fingerprint(documents, embedder.revision, size, overlap)
    path = Path(cache_dir) / f'{key}.npz'
    if path.exists():
        with np.load(path, allow_pickle=False) as saved:
            vectors = saved['vectors']
        if vectors.shape == (len(chunks), embedder.dimensions) and np.isfinite(vectors).all():
            return vectors
    vectors = embedder.encode([c['text'] for c in chunks])
    if vectors.shape != (len(chunks), embedder.dimensions) or not np.isfinite(vectors).all():
        raise ValueError('Invalid embeddings')
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, vectors=vectors)
    return vectors
