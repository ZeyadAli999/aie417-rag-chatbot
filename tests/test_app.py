import pytest


def test_three_views_without_models(monkeypatch, tmp_path):
    app_test = pytest.importorskip('streamlit.testing.v1').AppTest
    from labfix import dashboard, pipeline
    from labfix.config import ROOT

    def missing_model(self, question, rag=True, k=5):
        raise RuntimeError('Pinned model unavailable')

    monkeypatch.setattr(pipeline.Pipeline, 'answer', missing_model)
    monkeypatch.setattr(dashboard, 'completed_experiments', lambda: [])
    monkeypatch.setattr(dashboard, 'result_path', lambda name: tmp_path / f'{name}.json')
    app = app_test.from_file(str(ROOT / 'app.py')).run()
    assert not app.exception
    app.chat_input[0].set_value('Why did my push fail?').run()
    assert 'Pinned model unavailable' in app.error[0].value
    app.sidebar.radio[0].set_value('Knowledge Library').run()
    assert not app.exception
    assert app.metric[0].value == '24'
    app.selectbox[0].set_value('docker').run()
    assert len(app.get('link_button')) == 6
    app.sidebar.radio[0].set_value('Evaluation').run()
    assert not app.exception
    assert 'original benchmark' in app.info[0].value
    app.sidebar.radio[0].set_value('Assistant').run()
    assert any(item.value == 'Why did my push fail?' for item in app.text)


def test_dashboard_reads_partial_checkpoint(monkeypatch, tmp_path):
    app_test = pytest.importorskip('streamlit.testing.v1').AppTest
    from labfix import dashboard
    from labfix.config import ROOT
    from labfix.storage import write_json

    evidence = [{
        'rank': 1, 'similarity': 0.5, 'text': 'git status reports staged files.',
        'metadata': {'url': 'https://git-scm.com/docs/git-status', 'title': 'Git status', 'id': 'git-status'},
    }]
    write_json(tmp_path / 'original.json', {
        'total_cases': 18, 'settings': {'k': 5, 'max_new_tokens': 128},
        'results': [{
            'question': {'id': 'Q05', 'question': 'What is staged?', 'answerable': True, 'required_facts': 'Use git status.'},
            'rag': {'answer': 'Run git status.', 'evidence': evidence, 'citations': {'valid': True},
                    'generation_seconds': 2, 'retrieval_seconds': 0.01, 'generated_tokens': 128},
            'baseline': {'answer': 'Check the index.', 'generation_seconds': 3, 'retrieval_seconds': 0},
            'retrieval_metrics': {'hit': 1, 'recall': 1}, 'human_review': None,
        }],
    })
    monkeypatch.setattr(dashboard, 'result_path', lambda name: tmp_path / f'{name}.json')
    monkeypatch.setattr(dashboard, 'completed_experiments', lambda: [])
    app = app_test.from_file(str(ROOT / 'app.py')).run()
    app.sidebar.radio[0].set_value('Evaluation').run()
    assert not app.exception
    assert [metric.value for metric in app.metric] == ['100.0%', '100.0%', '1/1']
    assert any('Output reached the 128-token limit' in message.value for message in app.caption)
    assert any('pending review' in message.value for message in app.info)
    app.button_group[0].set_value('Challenge').run()
    assert 'challenge benchmark' in app.info[0].value
