import numpy as np
from numbers import Integral

def cosine_scores(query, vectors):
    q = np.asarray(query, dtype=np.float64)
    v = np.asarray(vectors, dtype=np.float64)
    if q.ndim != 1 or not q.size or v.ndim != 2 or v.shape[1] != q.shape[0]:
        raise ValueError('Invalid vector dimensions')
    if not np.isfinite(q).all() or not np.isfinite(v).all():
        raise ValueError('Vectors must be finite')
    # Rescale first to avoid overflow or underflow for large or tiny finite inputs.
    query_scale = np.max(np.abs(q))
    row_scales = np.max(np.abs(v), axis=1, keepdims=True)
    q = q / query_scale if query_scale else q
    v = np.divide(v, row_scales, out=np.zeros_like(v), where=row_scales != 0)
    denominator = np.linalg.norm(v, axis=1) * np.linalg.norm(q)
    return np.clip(np.divide(v @ q, denominator, out=np.zeros(v.shape[0]), where=denominator != 0), -1, 1)

def top_k(query, vectors, chunks, k):
    if not isinstance(k, Integral) or isinstance(k, bool) or k < 1:
        raise ValueError('k must be a positive integer')
    if not chunks:
        raise ValueError('Index is empty')
    scores = cosine_scores(query, vectors)
    if len(scores) != len(chunks):
        raise ValueError('Index length mismatch')
    order = np.argsort(-scores, kind='stable')[:k]
    return [{**chunks[int(i)], 'rank': rank, 'similarity': float(scores[i])} for rank, i in enumerate(order, 1)]
