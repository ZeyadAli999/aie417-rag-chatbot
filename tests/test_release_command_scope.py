from labfix.conversation_context import ContextState
from labfix.decision import Decision
from labfix.decision_recovery import resolve_action
from labfix.staging import QUERIES, operation, requested_path, staging_example
from labfix.web_engine import checked_answer


def test_inspection_beats_a_model_query_that_would_change_the_index():
    question = 'Where can I see both staged and unstaged updates?'
    decision, _ = resolve_action(Decision('search', QUERIES['unstage'], 'new'), None,
                                 question, ContextState(), [])
    assert decision.text == QUERIES['status']
    answer, check, _ = checked_answer(question, 'Try `git restore --staged data.csv`.', None, staging='status')
    assert check['reason'] == 'unsafe_staging_command' and 'git restore' not in answer


def test_format_only_uses_the_latest_failed_task_query_instead_of_prior_verified_command():
    state = ContextState(topic='git add updates', command='git add data.csv', answer_number=2)
    window = [
        {'role': 'assistant', 'number': 2, 'content': 'Use git add data.csv.',
         'metadata': {'query': state.topic}},
        {'role': 'assistant', 'number': 4, 'content': 'Evidence insufficient.',
         'metadata': {'query': QUERIES['staged_diff'], 'check': {'action': 'withheld'}}},
    ]
    decision, _ = resolve_action(Decision('reply', 'Sure.'), None, 'Just the command please.', state, window)
    assert decision.reference == 0 and decision.format == 'command'
    assert decision.text == QUERIES['staged_diff']
    decision, _ = resolve_action(Decision('search', 'list local git branches', 'new', format='command'),
                                 None, 'Just the command to list local Git branches, please.', state, window)
    assert decision.text == 'list local git branches'
    question = 'Which path should I use?'
    window.append({'role': 'assistant', 'content': question, 'metadata': {'route': 'clarify'}})
    decision, _ = resolve_action(None, None, 'Just the command.', ContextState(topic=state.topic, pending=question), window)
    assert decision.action == 'clarify' and decision.text == question


def test_quoted_relative_path_survives_command_construction():
    question = 'I staged the file "notes/today draft.txt". How can I undo that?'
    op, path = operation(question), requested_path(question)
    assert op == 'unstage' and path == 'notes/today draft.txt'
    evidence = [{'id': 'git-commit:1', 'metadata': {'id': 'git-commit'},
                 'text': 'Use `git restore --staged <file>`.'}]
    answer = staging_example(op, path, True, evidence)
    assert 'git restore --staged "notes/today draft.txt"' in answer
    display, check, _ = checked_answer(question, '`git restore --staged`', evidence, staging=op)
    assert check['reason'] == 'unsafe_staging_command' and 'git restore' not in display
    assert requested_path('Unstage `-option.txt`.') == ''


def test_reference_failure_does_not_discard_an_independent_query():
    decision = Decision('search', 'GradScaler unscale gradients before clipping', 'follow')
    answer, reason = resolve_action(decision, 'invalid_reference',
                                    'When should I clip gradients while using GradScaler?', ContextState(), [])
    assert answer.kind == 'new' and answer.reference == 0 and answer.text == decision.text
    assert reason == 'standalone_with_false_reference'
    answer, reason = resolve_action(decision, 'invalid_reference', 'And what about that?', ContextState(), [])
    assert answer.action == 'clarify' and reason == 'missing_reference'
