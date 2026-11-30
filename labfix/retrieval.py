import numpy as np

def cosine_scores(query, vectors):
    q = np.asarray(query, dtype=np.float64)
    v = np.asarray(vectors, dtype=np.float64)
    if q.ndim != 1 or v.ndim != 2 or v.shape[1] != q.shape[0]:
        raise ValueError('Invalid vector dimensions')
    if not np.isfinite(q).all() or not np.isfinite(v).all():
        raise ValueError('Vectors must be finite')
    denominator = np.linalg.norm(v, axis=1) * np.linalg.norm(q)
    return np.divide(v @ q, denominator, out=np.zeros(v.shape[0]), where=denominator != 0)

def top_k(query, vectors, chunks, k):
    if k < 1:
        raise ValueError('k must be positive')
    if not chunks:
        raise ValueError('Index is empty')
    if len(vectors) != len(chunks):
        raise ValueError('Index length mismatch')
    scores = cosine_scores(query, vectors)
    order = np.argsort(-scores, kind='stable')[:k]
    return [{**chunks[int(i)], 'rank': rank, 'similarity': float(scores[i])} for rank, i in enumerate(order, 1)]
