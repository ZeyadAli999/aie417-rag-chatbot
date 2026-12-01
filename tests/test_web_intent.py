import numpy as np
import pytest

from labfix.intent import EXAMPLES, ConversationalRouter, current_topic, explicit_kind, normalized
from labfix.routing import Route
from labfix.web_engine import build_prompt, checked_answer, earlier_command, simpler_candidate, usable_code


def user(content):
    return {'role': 'user', 'content': content}


def assistant(route, content, **metadata):
    return {'role': 'assistant', 'content': content, 'metadata': {
        'route': route, 'route_method': 'semantic', **metadata,
    }}


@pytest.mark.parametrize(('question', 'expected'), [
    ('Does that command really work in PowerShell?', 'verify'),
    ('The earlier step still fails', 'failure'),
    ('How do I read a file in Python?', 'technical'),
    ('Can you inspect my local folder?', 'unsupported'),
    ('Do those flags also show remote branches?', 'follow-up'),
    ('مرحبا عامل إيه؟', 'casual'),
    ('تمام شكرا', 'ack'),
    ('إزاي أعمل بيئة افتراضية في بايثون؟', 'arabic-technical'),
])
def test_unambiguous_routes(question, expected):
    assert explicit_kind(question, normalized(question), [user('What is pip?')]) == expected


class PrototypeFixture:
    def encode(self, texts):
        labels = {label: i for i, label in enumerate(EXAMPLES)}
        examples = {text: labels[label] for label, group in EXAMPLES.items() for text in group}
        examples.update({'would you check what you said again': labels['verify']})
        return np.eye(len(labels), dtype=np.float32)[[examples[text] for text in texts]]


def test_semantic_resolution_keeps_topic_and_user_platform():
    router = ConversationalRouter(PrototypeFixture())
    topic = 'How can I create a Python virtual environment?'
    history = [
        user(topic), assistant('technical', 'A bad old claim.'),
        user('Windows here'), assistant('follow-up', 'An unrelated suggestion.'),
    ]
    route = router.resolve('Would you check what you said again?', history)
    assert route.kind == 'verify' and route.method == 'semantic'
    assert route.platform == 'Windows'
    assert 'Activate.ps1' in route.query and 'old claim' not in route.query
    assert router.resolve('Would you check what you said again?', []).kind == 'clarification-needed'


def test_memory_is_bounded_and_can_return_to_named_earlier_topic():
    old = [user('Git branches?'), assistant('technical', 'old git'),
           user('Docker resources?'), assistant('technical', 'old docker')]
    guess = lambda *_: ('technical', 'fast', None)
    topic, _, thread = current_topic(old, guess, 'git')
    assert topic == 'Git branches?'
    assert all('docker' not in item['content'].lower() for item in thread)
    new = [user('Docker resources?'), assistant('technical', 'new docker')] * 12
    assert current_topic(old + new, guess, 'git')[0] == 'Docker resources?'


def test_command_transform_only_extracts_a_single_past_command():
    assert earlier_command({'content': 'Run `PS> python -m venv .venv` and keep it.'}) == 'python -m venv .venv'
    assert earlier_command({'content': '`python -m ensurepip; docker system prune`'}) is None
    assert earlier_command({'content': '`python -m ensurepip > log.txt`'}) is None


def test_supported_paragraph_survives_unrelated_unsupported_option():
    evidence = [{'id': 'pip:0', 'metadata': {'id': 'pip'}, 'text': 'Use pip install.'}]
    raw = 'Pip manages Python packages. [source:pip]\n\nTry `pip install --guessed` [source:pip]'
    answer, check, citations = checked_answer('How does pip work?', raw, evidence)
    assert check['action'] == 'partial'
    assert citations['valid']
    assert 'Pip manages Python packages' in answer and '--guessed' not in answer


def test_read_only_venv_example_normalization_requires_the_retrieved_shell():
    evidence = [{'metadata': {'id': 'python-venv'}, 'text': 'python -m venv example. PowerShell: Activate.ps1'}]
    command = r'`PS C:\\> {<venv>}\\Scripts\\Activate.ps1`'
    assert usable_code(command, []) == command
    assert usable_code(command, evidence) == r'`.\.venv\Scripts\Activate.ps1`'
    assert usable_code(r'`C:\\> {<venv>}\\Scripts\\activate.bat`', evidence) == r'`C:\\> {<venv>}\\Scripts\\activate.bat`'
    assert usable_code(r'`python -m venv C:\path\to\new\virtual\environment`', evidence) == '`python -m venv .venv`'


def test_long_followup_is_present_once_in_the_model_prompt():
    question = 'How about the same flags? ' + 'log 01 ' * 140
    prompt = build_prompt(question, Route('follow-up', anchor='Git branches'), [], [])
    assert prompt[1]['content'].count(question) == 1


def test_simple_format_can_omit_independently_cited_optional_steps():
    evidence = [{'metadata': {'id': 'doc'}}]
    answer = '1. First [source:doc]\n2. Second [source:doc]\n3. Optional [source:doc]'
    assert simpler_candidate(answer, evidence) == 'First [source:doc]\n\nSecond [source:doc]'
    assert simpler_candidate(answer.replace('Second [source:doc]', 'Uncited'), evidence).endswith('Optional [source:doc]')
