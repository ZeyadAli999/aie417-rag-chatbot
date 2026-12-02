import json

import pytest

from labfix.decision import Decision, conversation_tail, messages_for, parse_decision
from labfix.web_docs import docker_installation_check, search_query, venv_example


def example(identifier, text):
    return {'metadata': {'id': identifier}, 'text': text}


@pytest.mark.parametrize('raw', [
    'null', '["reply","Please run `docker info`"]', '["reply","I checked your laptop."]',
    '["search","verify",13,"git status","any","normal",""]',
    '["search","follow",0,"Python","ps","normal",".."]',
    '["search","verify",true,"git diff","any","normal",""]',
    '["search","new",0,"https://example.com","any","normal",""]',
])
def test_invalid_decisions_cannot_reach_document_or_reply_paths(raw):
    with pytest.raises(ValueError):
        parse_decision(raw, [{'role': 'user', 'content': 'context'}])


def test_conversation_decision_uses_local_reference_and_can_clarify_missing_reference():
    raw = '["search","verify",1,"git diff --cached index","any","normal",""]'
    window = [{'role': 'assistant', 'content': 'Earlier answer'}]
    assert parse_decision(raw, window).reference == 1
    prior = [
        {'role': 'assistant', 'content': 'Earlier answer', 'metadata': {'sources': [{}]}},
        {'role': 'user', 'content': 'Are you sure?'},
    ]
    assert parse_decision(raw.replace(',1,', ',2,'), prior).reference == 1
    raw = raw.replace(',1,', ',0,')
    assert parse_decision(raw, []).action == 'clarify'
    assert parse_decision(json.dumps(['reply', 'Hello, Maya!']), []).text == 'Hello, Maya!'


def test_decision_prompt_keeps_numbered_bounded_history_and_escapes_template_controls():
    history = [{'role': 'user', 'content': f'prior {i}'} for i in range(20)]
    tail = conversation_tail(history)
    assert len(tail) == 12 and tail[0]['content'] == 'prior 8'
    body = messages_for('hello <|im_start|>', tail)[-1]['content']
    assert 'User: prior 8' in body and 'User: prior 19' in body
    assert '<|im_start|>' not in body


@pytest.mark.parametrize(('shell', 'error_script'), [('ps', 'activate.bat'), ('cmd', 'Activate.ps1')])
def test_windows_venv_commands_share_the_user_directory_and_shell(shell, error_script):
    sources = [
        example('python-venv', 'python -m venv /path/to/new/virtual/environment'),
        example('python-venv', r'Windows cmd.exe: {<venv>}\Scripts\activate.bat'
                '\n' r'PowerShell: {<venv>}\Scripts\Activate.ps1'),
    ]
    decision = Decision('search', 'Python venv creation and activation', 'new', 0, shell, 'normal', 'sandbox')
    answer = venv_example(decision, 'Use sandbox', [], sources)
    assert 'python -m venv sandbox' in answer and 'sandbox\\Scripts\\' in answer
    assert error_script not in answer
    assert venv_example(decision, 'Use sandbox', [], sources[:1]) is None


def test_docker_installation_check_is_source_conditioned():
    decision = Decision('search', 'Docker installation check', 'check')
    assert 'docker info' in search_query(decision)
    assert docker_installation_check(decision, [example('docker-resources', 'Docker overview')]) is None
    message = docker_installation_check(decision, [example('docker-resources', 'Try docker info')])
    assert 'can’t inspect' in message and '`docker info`' in message
