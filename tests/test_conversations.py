import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
from threading import Event

from fastapi.testclient import TestClient
import pytest

from labfix.llamacpp import CONTEXT
from labfix.decision import Decision
from labfix.routing import route_request
from labfix.web_api import create_app
from labfix.web_engine import OUTPUT_TOKENS, WebEngine, build_prompt, checked_answer


def user(content):
    return {'role': 'user', 'content': content}


@pytest.mark.parametrize(('anchor', 'message', 'kind', 'needle'), [
    ('How can I install pip if it is missing?', 'Are you sure?', 'verify', 'install pip'),
    ('How do I create a Python virtual environment?', 'What about Windows?', 'follow-up', 'Windows'),
    ('Explain Docker port mapping.', 'Explain it more simply.', 'clarify', 'Docker port mapping'),
    ('How do I list Git branches?', 'Can you show the previous code?', 'follow-up', 'Git branches'),
    ('How do I list Git branches?', 'What does git status show?', 'technical', 'git status'),
    ('Explain Docker port mapping.', 'How do I install PyTorch?', 'technical', 'install PyTorch'),
    ('How can I verify my GPU setup?', 'What is my current GPU temperature?', 'unsupported', ''),
    ('How can I use pip?', 'Can you search the web for newer documentation?', 'unsupported', ''),
    ('How can I use pip?', 'Read my local file and tell me what failed.', 'unsupported', ''),
    ('How can I use pip?', 'How do I read a file in Python?', 'technical', 'read a file'),
    ('How can I install pip?', 'Hello.', 'casual', ''),
    ('How can I install pip?', 'Thanks!', 'casual', ''),
])
def test_route_resolves_user_topic_only(anchor, message, kind, needle):
    route = route_request(message, [user(anchor), {'role': 'assistant', 'content': 'fabricated-citation'}])
    assert route.kind == kind
    assert needle in route.query
    assert 'fabricated-citation' not in route.query
    if kind == 'technical':
        assert route.query == message
    if kind in {'casual', 'unsupported'}:
        assert not route.query


def test_followup_without_prior_topic_and_prompt_keeps_selected_context():
    assert route_request('Are you sure?', [user('Hello.')]).kind == 'clarification-needed'
    question = 'What about Windows?'
    route = route_request(question, [user('How do I create a Python virtual environment?')])
    history = [user('discard-old')] * 5 + [user('X' * 2000)]
    prompt = build_prompt(question, route, history, [])
    assert prompt[1]['content'].count('discard-old') == 5
    assert 'X' * 2000 in prompt[1]['content']
    assert 'Only numbered excerpts are evidence' in prompt[0]['content']
    assert 'Only numbered excerpts are evidence' not in build_prompt(question, route, history, None)[0]['content']
    previous = route_request('Show the previous command.', [
        user('How do I create a Python virtual environment?'), user('What about Windows?'),
    ])
    assert previous.query.endswith('Windows')


def test_buffer_withholds_citation_failures():
    evidence = [{'id': 'pip:0', 'metadata': {'id': 'pip'}, 'text': 'Install with pip.'}]
    _, check, _ = checked_answer('Install a package', 'A technical claim with no citation.', evidence)
    assert check['reason'] == 'missing_or_invalid_citations'


@pytest.mark.parametrize('block', ['    {}\n', '```shell\n    {}\n```', '~~~shell\n{}\n~~~'])
def test_buffer_checks_options_in_markdown_code_blocks(block):
    evidence = [{'id': 'pip:0', 'metadata': {'id': 'pip'}, 'text': 'Install with pip.'}]
    response = f'Run this:\n\n{block.format("pip install --made-up")}\n\n[source:pip]'
    answer, check, _ = checked_answer('Install a package', response, evidence)
    assert check['reason'] == 'unmatched_command_option'
    assert '--made-up' not in answer


def test_context_budget_sheds_old_history_and_then_low_rank_evidence(monkeypatch):
    async def run():
        engine = WebEngine()
        engine.loading = asyncio.create_task(asyncio.sleep(0))
        engine.ready['status'] = 'ready'
        class IndexStub:
            def retrieve(self, query, count):
                return [{'text': word, 'metadata': {'id': word}} for word in ('FIRST_EVIDENCE', 'LOW_RANK_EVIDENCE')]
        engine.index = IndexStub()
        attempts = []

        async def tokenize(messages):
            body = messages[1]['content']
            attempts.append(body)
            overflow = 'OLD_EXCHANGE' in body or 'LOW_RANK_EVIDENCE' in body
            return [0] * (CONTEXT - OUTPUT_TOKENS + int(overflow))

        async def complete(ids, budget, emit):
            assert len(ids) + budget == CONTEXT
            return 'Insufficient evidence to tell.', {}

        async def emit(event, payload):
            pass

        async def decide(question, history, emit):
            return Decision('search', 'Python virtual environments', 'verify', 2), history, None, {}, None

        async def compact(row):
            return {**row, 'content': 'COMPACTED_EXCHANGE'}

        monkeypatch.setattr(engine, 'decide', decide)
        monkeypatch.setattr(engine, 'compact_row', compact)
        monkeypatch.setattr(engine, 'tokens', tokenize)
        monkeypatch.setattr(engine, 'complete', complete)
        _, metadata = await engine.reply('Are you sure?', [
            user('Explain Python virtual environments.'), {'role': 'assistant', 'content': 'OLD_EXCHANGE'},
        ], 'rag', emit)
        assert 'OLD_EXCHANGE' in attempts[0] and 'OLD_EXCHANGE' not in attempts[-1]
        assert 'FIRST_EVIDENCE' in attempts[-1] and 'LOW_RANK_EVIDENCE' not in attempts[-1]
        assert 'COMPACTED_EXCHANGE' in attempts[-1]
        assert [item['text'] for item in metadata['sources']] == ['FIRST_EVIDENCE']

    asyncio.run(run())


class ContractEngine:
    def __init__(self):
        self.started = Event()

    def start(self):
        pass

    async def close(self):
        pass

    def status(self):
        return {'status': 'ready', 'stage': 'ready', 'timings': {}}

    async def reply(self, text, history, mode, emit):
        if text == 'raise an error':
            raise RuntimeError('Test runtime error')
        if text == 'wait indefinitely':
            self.started.set()
            await asyncio.Future()
        route = route_request(text, history)
        await emit('status', {'stage': 'retrieving'})
        return route.response or 'Fixture answer', {
            'route': route.kind, 'query': route.query, 'mode': mode,
            'sources': [{'id': 'fixture-chunk', 'metadata': {'id': 'fixture-doc'}}] if mode == 'rag' else [],
        }


def endpoint(chat_id):
    return f'/api/conversations/{chat_id}'


def events(response):
    assert response.headers['content-type'].startswith('text/event-stream')
    return [(event.removeprefix('event: '), json.loads(data.removeprefix('data: ')))
            for event, data in (frame.splitlines() for frame in response.text.strip().split('\n\n'))]


def test_chat_api_evidence_history_regeneration_and_persistence(tmp_path):
    database = tmp_path / 'history.sqlite3'
    with TestClient(create_app(database, ContractEngine, False)) as client:
        assert client.get('/api/readiness').json()['status'] == 'ready'
        created = client.post('/api/conversations')
        assert created.status_code == 201
        first = endpoint(created.json()['id'])
        second = endpoint(client.post('/api/conversations').json()['id'])
        assert client.post(first + '/messages', json={'text': ' '}).status_code == 422
        assert client.post(first + '/messages', json={'text': 'X' * 2001}).status_code == 422
        assert client.post(first + '/messages', json={'regenerate': True}).status_code == 422
        sent = events(client.post(first + '/messages', json={'text': 'How do I create a Python virtual environment?'}))
        assert [event for event, _ in sent] == ['accepted', 'status', 'final']
        assert sent[-1][1]['message']['metadata']['sources'][0]['metadata']['id'] == 'fixture-doc'
        follow = events(client.post(first + '/messages', json={'text': 'What about Windows?'}))
        assert 'virtual environment' in follow[-1][1]['message']['metadata']['query']
        isolated = events(client.post(second + '/messages', json={'text': 'Are you sure?'}))
        assert isolated[-1][1]['message']['metadata']['route'] == 'clarification-needed'
        replay = events(client.post(first + '/messages', json={'regenerate': True, 'mode': 'baseline'}))
        assert replay[0][1]['user']['id'] == follow[0][1]['user']['id']
        assert replay[-1][1]['message']['metadata']['sources'] == []
        assert replay[-1][1]['message']['metadata']['query'] == follow[-1][1]['message']['metadata']['query']
        assert client.patch(first, json={'title': 'Python on Windows'}).status_code == 200
        assert len(client.get('/api/conversations', params={'search': 'Windows'}).json()) == 1
        assert client.post('/api/conversations', headers={'origin': 'https://elsewhere.example'}).status_code == 403
    with TestClient(create_app(database, ContractEngine, False)) as client:
        saved = client.get(first).json()
        assert saved['title'] == 'Python on Windows'
        assert [message['role'] for message in saved['messages']] == ['user', 'assistant', 'user', 'assistant']
        assert client.delete(second).status_code == 200
        assert client.get(second).status_code == 404


def test_cancellation_queue_conflict_and_error_propagation(tmp_path):
    engine = ContractEngine()
    with TestClient(create_app(tmp_path / 'chat.sqlite3', lambda: engine, False)) as client:
        chat = endpoint(client.post('/api/conversations').json()['id'])
        with ThreadPoolExecutor() as pool:
            reply = pool.submit(client.post, chat + '/messages', json={'text': 'wait indefinitely'})
            try:
                assert engine.started.wait(timeout=5)
                assert client.post(chat + '/messages', json={'text': 'competing request'}).status_code == 409
                assert client.delete(chat).status_code == 409
            finally:
                assert client.post(chat + '/stop').json() == {'cancelled': True}
            assert events(reply.result(timeout=5))[-1][0] == 'cancelled'
        failure = events(client.post(chat + '/messages', json={'text': 'raise an error'}))
        assert failure[-1] == ('error', {'message': 'Test runtime error'})
        assert all(message['role'] == 'user' for message in client.get(chat).json()['messages'])
