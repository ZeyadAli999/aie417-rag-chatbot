import hashlib
import json
import numpy as np
import pytest
from labfix.chunking import chunk_documents
from labfix.documents import load_documents
from labfix.embeddings import fingerprint, cached_vectors
from labfix.evaluation import retrieval_metrics
from labfix.generation import build_messages, validate_citations, Generator
from labfix.retrieval import cosine_scores, top_k

class Tokenizer:
    model_max_length = 100
    def num_special_tokens_to_add(self, pair): return 2
    def encode(self, text, add_special_tokens=False): return text.split()
    def decode(self, ids, skip_special_tokens=True): return ' '.join(ids)

def test_parse_and_chunks(tmp_path):
    data = b'one two three four five'
    (tmp_path / 'knowledge').mkdir()
    (tmp_path / 'source.txt').write_bytes(data)
    meta = {'id': 'a', 'path': 'source.txt', 'sha256': hashlib.sha256(data).hexdigest(), 'url': 'https://example.com'}
    (tmp_path / 'knowledge/manifest.json').write_text(json.dumps([meta]))
    docs = load_documents(tmp_path)
    chunks = chunk_documents(docs, Tokenizer(), 3, 1)
    assert [c['text'] for c in chunks] == ['one two three', 'three four five']
    assert chunks == chunk_documents(docs, Tokenizer(), 3, 1)
    assert chunks[0]['metadata']['url'] == meta['url']
    (tmp_path / 'source.txt').write_text('altered')
    with pytest.raises(ValueError, match='Hash mismatch'): load_documents(tmp_path)

def test_cosine_and_ranking():
    vectors = np.array([[1, 0], [0, 1], [0, 0], [1, 0]])
    assert np.allclose(cosine_scores([1, 1], vectors), [2**-.5, 2**-.5, 0, 2**-.5])
    assert np.allclose(cosine_scores([0, 0], vectors), 0)
    chunks = [{'id': str(i)} for i in range(4)]
    result = top_k([1, 0], vectors, chunks, 10)
    assert [c['id'] for c in result] == ['0', '3', '1', '2']
    assert result[0]['similarity'] == 1
    with pytest.raises(ValueError): top_k([1], [], [], 1)
    with pytest.raises(ValueError): cosine_scores([1], vectors)
    with pytest.raises(ValueError): top_k([1, 0], vectors, chunks, 0)

def test_cache_invalidation(tmp_path):
    docs = [({'id': 'a', 'sha256': '1'}, 'x')]
    assert fingerprint(docs, 'rev1', 180, 30) != fingerprint(docs, 'rev2', 180, 30)
    assert fingerprint(docs, 'rev1', 180, 30) != fingerprint(docs, 'rev1', 181, 30)
    assert fingerprint(docs, 'rev1', 180, 30) != fingerprint([({'id': 'a', 'sha256': '2'}, 'y')], 'rev1', 180, 30)
    class Embed:
        revision = 'rev1'
        dimensions = 2
        calls = 0
        def encode(self, texts):
            self.calls += 1
            return np.ones((len(texts), 2))
    e = Embed(); chunks = [{'text': 'x'}]
    cached_vectors(e, docs, chunks, 180, 30, tmp_path)
    cached_vectors(e, docs, chunks, 180, 30, tmp_path)
    assert e.calls == 1
    cached_vectors(e, docs, chunks, 181, 30, tmp_path)
    assert e.calls == 2

def test_prompts_and_citations():
    evidence = [{'metadata': {'id': 'doc'}, 'text': 'Evidence'}]
    assert 'untrusted' in build_messages('Q', evidence)[0]['content']
    assert build_messages('Q')[1]['content'] == 'Q'
    assert validate_citations('Yes [source:doc]', evidence)['valid']
    assert not validate_citations('Yes [source:other]', evidence)['valid']
    assert not validate_citations('No citations', evidence)['valid']

def test_missing_model(monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules, 'transformers', None)
    with pytest.raises(RuntimeError, match='unavailable'): Generator()

def test_metrics():
    assert retrieval_metrics(['a', 'a'], ['a', 'b']) == {'hit': 1.0, 'recall': .5}
    assert retrieval_metrics(['c'], ['a']) == {'hit': 0.0, 'recall': 0.0}
    assert retrieval_metrics([], []) == {'hit': None, 'recall': None}

def test_real_corpus_and_benchmark():
    from labfix.config import ROOT
    docs = load_documents()
    ids = {m['id'] for m, _ in docs}
    questions = json.loads((ROOT / 'evaluation/questions.json').read_text(encoding='utf-8'))
    assert len(docs) >= 24 and len(ids) == len(docs)
    assert len(questions) >= 15
    assert all(set(q['relevant_source_ids']) <= ids for q in questions)
    assert sum(not q['answerable'] for q in questions) >= 3
