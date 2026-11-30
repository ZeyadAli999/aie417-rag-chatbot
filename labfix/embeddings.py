import hashlib
import json
from pathlib import Path
from zipfile import BadZipFile
from zlib import error as CompressionError
import numpy as np
from .config import EMBEDDING_DIMENSIONS, EMBEDDING_LIMIT, EMBEDDING_MODEL, EMBEDDING_REVISION
from .normalization import NORMALIZATION_VERSION
from .storage import atomic_write

CACHE_VERSION = 2

def fingerprint(documents, revision, size, overlap):
    payload = {
        'documents': [(meta['id'], meta['sha256']) for meta, _ in documents],
        'model': EMBEDDING_MODEL, 'revision': revision, 'size': size, 'overlap': overlap,
        'normalization': NORMALIZATION_VERSION, 'cache_version': CACHE_VERSION,
        'context_limit': EMBEDDING_LIMIT,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()

class Embeddings:
    def __init__(self, device='cpu'):
        self.revision = EMBEDDING_REVISION
        self.device = device
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(
                EMBEDDING_MODEL, device=device, revision=self.revision, local_files_only=True,
                model_kwargs={'use_safetensors': True},
            )
        except Exception as exc:
            raise RuntimeError(
                f"Embedding model unavailable on {device}. Check the pinned environment and run "
                f"'python -m labfix.verify download' after MTP completes. {type(exc).__name__}: {exc}"
            ) from exc
        self.tokenizer = self.model.tokenizer
        self.dimensions = self.model.get_sentence_embedding_dimension()
        self.max_length = self.model.max_seq_length
        if (self.dimensions, self.max_length) != (EMBEDDING_DIMENSIONS, EMBEDDING_LIMIT):
            raise RuntimeError('Unexpected pinned embedding model dimensions or context limit.')

    def encode(self, texts):
        return np.asarray(self.model.encode(texts, show_progress_bar=False), dtype=np.float32)

def _digest(vectors):
    return hashlib.sha256(vectors.tobytes()).hexdigest()


def _valid(vectors, shape):
    return vectors.shape == shape and vectors.dtype == np.float32 and np.isfinite(vectors).all()


def read_cached_vectors(path, key, shape):
    try:
        with np.load(path, allow_pickle=False) as saved:
            vectors = saved['vectors']
            if _valid(vectors, shape) and saved['fingerprint'].item() == key and saved['sha256'].item() == _digest(vectors):
                return vectors
    except (OSError, BadZipFile, CompressionError, ValueError, KeyError, TypeError, EOFError, AttributeError):
        return None
    return None


def cached_vectors(embedder, documents, chunks, size, overlap, cache_dir):
    if not chunks:
        raise ValueError('Index is empty')
    key = fingerprint(documents, embedder.revision, size, overlap)
    path = Path(cache_dir) / f'{key}.npz'
    shape = (len(chunks), embedder.dimensions)
    cached = read_cached_vectors(path, key, shape)
    if cached is not None:
        return cached
    vectors = np.asarray(embedder.encode([chunk['text'] for chunk in chunks]), dtype=np.float32)
    if not _valid(vectors, shape):
        raise ValueError('Invalid embeddings')
    atomic_write(path, lambda output: np.savez_compressed(output, vectors=vectors, fingerprint=key, sha256=_digest(vectors)))
    return vectors
