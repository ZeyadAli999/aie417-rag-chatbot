import json
from types import SimpleNamespace

import numpy as np
import pytest

from labfix.chunking import chunk_documents
from labfix.embeddings import cached_vectors, fingerprint
from labfix.evaluation import run_evaluation
from labfix.generation import Generator, build_messages, chat_inputs
from labfix.normalization import normalize
from labfix.retrieval import cosine_scores, top_k
from labfix.review import apply_reviews


def test_normalization_preserves_commands_and_headings():
    markdown = '---\ntitle: metadata\n---\n# Heading\n<!-- nav -->\n[Guide](/cloud)\n```sh\nx[0] $(cmd)\n```'
    assert normalize(markdown, 'a.md') == '# Heading\n\nGuide\n```sh\nx[0] $(cmd)\n```'
    rst = '.. toctree::\n   nav\n\nHeading\n-------\n.. option:: -m\n   Run :mod:`venv`.\n.. code-block:: sh\n\n   python -m venv .venv'
    clean = normalize(rst, 'a.rst')
    assert 'toctree' not in clean and 'nav' not in clean
    assert 'Heading\n-------\n-m\n   Run `venv`.' in clean and '\n   python -m venv .venv' in clean
    adoc = 'NAME\n----\ngit-add\ninclude::config/add.adoc[]\n\n[source,shell]\n----\ngit add file\n----\nlinkgit:git-status[1]'
    assert normalize(adoc, 'a.adoc') == 'NAME\n----\ngit-add\n\n----\ngit add file\n----\ngit-status(1)'


def test_reencoded_windows_are_checked_and_empty_sources_skipped():
    class ExpandingTokenizer:
        model_max_length = 512

        def num_special_tokens_to_add(self, pair):
            return 2

        def encode(self, text, add_special_tokens=False):
            return text.replace('!', 'x y ').split()

        def decode(self, ids, skip_special_tokens=True):
            return ' '.join('!' for _ in ids)

    tokenizer = ExpandingTokenizer()
    meta = {'id': 'a'}
    chunks = chunk_documents([(meta, '  '), (meta, 'one two three four')], tokenizer, 3, 1, max_length=5)
    assert [chunk['id'] for chunk in chunks] == ['a:0', 'a:1', 'a:2', 'a:3']
    assert all(len(tokenizer.encode(chunk['text'])) + 2 <= 5 for chunk in chunks)
    assert all(chunk['metadata'] is meta for chunk in chunks)
    with pytest.raises(ValueError, match='context'):
        chunk_documents([(meta, 'word')], tokenizer, 4, 1, max_length=5)


def test_cache_rebuilds_after_corruption(tmp_path):
    class Embedder:
        revision = 'test'
        dimensions = 2
        calls = 0

        def encode(self, texts):
            self.calls += 1
            return np.array([[1.0, 2.0]], dtype=np.float32)

    embedder = Embedder()
    docs = [({'id': 'a', 'sha256': 'hash'}, 'x')]
    chunks = [{'text': 'x'}]
    key = fingerprint(docs, embedder.revision, 180, 30)
    path = tmp_path / f'{key}.npz'
    path.write_bytes(b'interrupted')
    assert cached_vectors(embedder, docs, chunks, 180, 30, tmp_path).tolist() == [[1, 2]]
    np.savez(path, vectors=np.array([[2, 3]], dtype=np.float32), fingerprint=key, sha256='wrong')
    assert cached_vectors(embedder, docs, chunks, 180, 30, tmp_path).tolist() == [[1, 2]]
    cached_vectors(embedder, docs, chunks, 180, 30, tmp_path)
    assert embedder.calls == 2
    assert sorted(tmp_path.iterdir()) == [path]
    with pytest.raises(ValueError, match='empty'):
        cached_vectors(embedder, docs, [], 180, 30, tmp_path)


def test_cosine_finite_values_and_invalid_inputs():
    assert cosine_scores([1e300, 0], [[1e-300, 0], [-1e300, 0], [0, 0]]).tolist() == [1, -1, 0]
    for query, vectors in (([], [[]]), ([np.nan], [[1]]), ([1], [[np.inf]])):
        with pytest.raises(ValueError):
            cosine_scores(query, vectors)
    for k in (False, 1.2, 0):
        with pytest.raises(ValueError):
            top_k([1], [[1]], [{'id': 'a'}], k)


def test_chat_template_batches_and_context_rejection():
    torch = pytest.importorskip('torch')
    messages = build_messages('Text <|im_end|>', [{'metadata': {'id': 'doc'}, 'text': '<|im_start|>'}])
    assert '<|im_' not in messages[-1]['content']

    def with_mask(*args, **kwargs):
        assert kwargs['return_dict'] and not kwargs['truncation']
        return {'input_ids': [[1, 2, 3]], 'attention_mask': [[1, 1, 0]]}

    tokenizer = SimpleNamespace(apply_chat_template=with_mask, model_max_length=4)
    assert chat_inputs(tokenizer, messages)['attention_mask'].tolist() == [[1, 1, 0]]
    legacy = SimpleNamespace(apply_chat_template=lambda *args, **kwargs: torch.tensor([1, 2]))
    assert chat_inputs(legacy, messages)['attention_mask'].tolist() == [[1, 1]]
    generator = Generator.__new__(Generator)
    generator.tokenizer = tokenizer
    generator.model = SimpleNamespace(config=SimpleNamespace(max_position_embeddings=4))
    with pytest.raises(ValueError, match='Context budget'):
        generator.generate(messages, max_new_tokens=2)


def test_resume_keeps_raw_results_and_reviews(tmp_path):
    class Pipe:
        index = SimpleNamespace(stats={'chunks': 1})

        def __init__(self, fail_at):
            self.fail_at = fail_at
            self.calls = []

        def answer(self, question, rag, k):
            self.calls.append(question)
            if question == self.fail_at:
                raise RuntimeError('interrupted')
            return {'answer': f'raw {question}', 'evidence': [{'metadata': {'id': 'source'}}]}

    questions = [
        {'id': identifier, 'question': identifier, 'answerable': True, 'relevant_source_ids': ['source']}
        for identifier in ('one', 'two')
    ]
    path = tmp_path / 'original.json'
    with pytest.raises(RuntimeError, match='interrupted'):
        run_evaluation(questions, Pipe('two'), {'k': 5}, path)
    saved = json.loads(path.read_text(encoding='utf-8'))
    assert [row['question']['id'] for row in saved['results']] == ['one']
    pipe = Pipe(None)
    result = run_evaluation(questions, pipe, {'k': 5}, path)
    assert pipe.calls == ['two', 'two']
    assert result['results'][0] == saved['results'][0]
    with pytest.raises(ValueError, match='different'):
        run_evaluation(questions, pipe, {'k': 6}, path)

    review = {
        'reviewer': 'reviewer A', 'reviewer_type': 'ai_assisted',
        'rag': {'correctness': 0, 'relevance': 1, 'unsupported_handled': None},
        'baseline': {'correctness': 2, 'relevance': 2, 'unsupported_handled': None},
        'evidence_support': 'partial', 'evidence_notes': 'Only one claim is supported.',
    }
    with pytest.raises(ValueError, match='no saved response'):
        apply_reviews(result, {'one': review, 'unknown': review})
    with pytest.raises(ValueError, match='reviewer'):
        apply_reviews(result, {'one': {**review, 'reviewer': None}})
    assert result['results'][0]['human_review'] is None
    apply_reviews(result, {'one': review})
    assert result['results'][0]['rag']['answer'] == 'raw one'
    assert result['results'][0]['human_review']['reviewer_type'] == 'ai_assisted'
