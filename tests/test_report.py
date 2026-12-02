from hashlib import sha256
import json

import pytest

from labfix.report import summarize, worksheet
from labfix.verify import safetensor_files


def test_safetensor_selection():
    shards = ['model-00002-of-00002.safetensors', 'model-00001-of-00002.safetensors']
    assert safetensor_files(['model.safetensors', 'pytorch_model.bin']) == ['model.safetensors']
    assert safetensor_files([*shards, 'model.safetensors.index.json']) == ['model.safetensors.index.json', *sorted(shards)]
    with pytest.raises(ValueError, match='shard metadata'):
        safetensor_files(shards)


def test_report_denominators_and_raw_worksheet():
    answer = {'answer': '```\ngit status\n```', 'insufficient': False, 'generated_tokens': 8,
              'retrieval_seconds': 2, 'generation_seconds': 6}
    abstention = {**answer, 'answer': 'Insufficient evidence', 'insufficient': True, 'generation_seconds': 2}
    question = {'id': 'Q1', 'question': 'What changed?', 'answerable': True, 'required_facts': 'Show staged changes.',
                'relevant_source_ids': ['git'], 'scoring_criteria': 'Identify the command.'}
    evidence = [{'metadata': {'title': 'Git status', 'url': 'https://git-scm.com/docs/git-status', 'id': 'git'},
                 'rank': 1, 'similarity': 0.5, 'text': 'Evidence snippet'}]
    result = {'settings': {'k': 5, 'max_new_tokens': 8}, 'results': [
        {'question': question, 'retrieval_metrics': {'hit': 1, 'recall': 0.5}, 'baseline': answer,
         'rag': {**answer, 'evidence': evidence, 'citations': {'cited': ['git'], 'valid': True, 'invalid': []}}},
        {'question': {**question, 'id': 'Q2', 'answerable': False}, 'retrieval_metrics': {'hit': None, 'recall': None},
         'baseline': answer, 'rag': {**abstention, 'evidence': evidence,
                                     'citations': {'cited': [], 'valid': False, 'invalid': []}}},
    ]}
    overview = summarize(result)
    assert overview['responses'] == 4 and overview['answerable_cases'] == 1
    assert overview['recall_at_k'] == 0.5 and overview['rag_citation_eligible_cases'] == 1
    assert overview['modes']['rag']['unsupported_insufficient_marker_count'] == 1
    assert overview['modes']['rag']['median_generation_seconds'] == 4
    assert overview['modes']['rag']['output_token_limit_count'] == 2
    rendered = worksheet({'original': result})
    assert f"````text\n{answer['answer']}\n````" in rendered
    assert 'Evidence snippet' in rendered and 'Show staged changes.' in rendered


def test_completed_benchmark_allows_git_checkout_line_endings(tmp_path, monkeypatch):
    from labfix import report

    monkeypatch.setattr(report, 'ROOT', tmp_path)
    folder = tmp_path / 'evaluation'
    folder.mkdir()
    frozen = b'[\n  {"id": "Q1"}\n]\n'
    (folder / 'questions.json').write_bytes(frozen)
    path = folder / 'results.json'
    hash_windows = sha256(frozen.replace(b'\n', b'\r\n')).hexdigest()
    saved = {'settings': {'set': 'original', 'benchmark_sha256': hash_windows},
             'results': [{'question': {'id': 'Q1'}}]}
    path.write_text(json.dumps(saved), encoding='utf-8')
    assert report.load_completed('original', path) == saved
    saved['results'][0]['question']['id'] = 'Q2'
    path.write_text(json.dumps(saved), encoding='utf-8')
    with pytest.raises(ValueError, match='frozen benchmark'):
        report.load_completed('original', path)
