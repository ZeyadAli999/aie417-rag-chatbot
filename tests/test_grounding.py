from labfix.generation import reliability_messages
from labfix.grounding import live_lookup, verify_answer


def chunk(source, text):
    return {'id': f'{source}:0', 'metadata': {'id': source}, 'text': text}


def test_live_value_is_withheld_but_how_to_check_is_not():
    raw = 'Your GPU is 40 C [source:docker-gpu].'
    for rag in (True, False):
        answer, audit = verify_answer('Tell me the current temperature of my GPU.', raw, [], rag)
        assert 'cannot inspect' in answer and '40' not in answer and '[source:' not in answer
        assert audit['reason'] == 'live_or_account_lookup'
    assert live_lookup('What is my current GitHub access token?')
    assert not live_lookup('How can I check my GPU temperature?')


def test_wrong_subcommand_option_is_not_supported_by_another_git_manual():
    evidence = [chunk('git-status', 'git status shows the working tree.'),
                chunk('git-diff', 'git diff --staged compares staged changes.')]
    answer, audit = verify_answer('How do I see staged changes?', 'Run `git status --staged`.', evidence, True)
    assert audit['reason'] == 'unmatched_command_option' and 'git status --staged' not in answer
    valid = 'Run `git diff --staged`. `git status --staged` is invalid.'
    assert verify_answer('Which commands can I use?', valid, evidence, True)[0] == valid
    assert verify_answer('Which commands can I use?', valid, [], False)[0] == valid


def test_reliability_prompt_asks_for_required_steps_and_supports_partial_answer():
    rag = reliability_messages('How do I proceed?', [])
    base = reliability_messages('How do I proceed?')
    assert 'essential executable command' in rag[0]['content']
    assert 'answer those first' in rag[0]['content']
    assert 'sample output' in rag[0]['content'] and 'sample output' in base[0]['content']
