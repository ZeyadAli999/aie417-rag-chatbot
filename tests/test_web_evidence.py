from labfix.conversation_context import ContextState, continuation, offered_name, prior_state
from labfix.web_engine import checked_answer
from labfix.web_evidence import focused_passages, remove_evidence_line


def excerpt(text):
    return {'id': 'manual:1', 'text': text, 'metadata': {'id': 'manual'}}


def test_exact_quote_is_checked_against_the_prompt_passage_not_the_document_id_alone():
    evidence = [excerpt('In this mode the output does not include hidden paths.')]
    clean, selections = remove_evidence_line(
        'Hidden paths are excluded. [source:manual]\nEvidence: [source:manual] does not include hidden paths', evidence,
    )
    assert clean == 'Hidden paths are excluded. [source:manual]'
    assert selections[0]['matching_chunks'] == ['manual:1']
    _, selections = remove_evidence_line('Evidence: [source:manual] does include hidden paths', evidence)
    assert not selections[0]['matching_chunks']


def test_focused_excerpt_retains_the_condition_and_original_order():
    original = excerpt(
        'Text to remove.\n\nUnrelated guide.\n\nColumn definitions\n------------------\n\n'
        'For tracked files, X represents the index and Y the working tree.\n\n'
        '    In a merge conflict, X and Y have special meanings.\n\nGeneral introduction.'
    )
    [compact] = focused_passages([original], 'X and Y column definitions for tracked files')
    assert compact['id'] == original['id']
    assert 'Text to remove' not in compact['text']
    assert 'Column definitions' in compact['text']
    assert 'index and Y the working tree' in compact['text']
    assert 'merge conflict' in compact['text']
    assert 'General introduction' in original['text']


def test_detached_polarity_never_overrides_the_scoped_explanation():
    evidence = [excerpt('Isolated mode does not add the user’s site packages to sys.path.')]
    answer, check, citations = checked_answer(
        'Does isolated mode add my packages?',
        'Yes. Isolated mode does not add user site packages to sys.path. [source:manual]', evidence,
    )
    assert answer.startswith('Isolated mode does not')
    assert check['detached_polarity_removed'] and citations['valid']


def test_name_replies_depend_on_the_saved_pending_question_and_remain_chat_local():
    assistant = {'role': 'assistant', 'content': 'What should I call you?',
                 'metadata': {'conversation_state': {'pending': 'What should I call you?', 'topic': 'git branch'}}}
    state = prior_state([assistant])
    assert offered_name('Kai', state.pending) == 'Kai'
    assert not offered_name('Kai', prior_state([]).pending)
    assert not offered_name('yes', state.pending)
    assert not offered_name('git branch', state.pending)
    assert offered_name('Call me Sam. Please keep answers short.') == 'Sam'
    assert offered_name('ممكن تناديني علي') == 'علي'
    assert continuation('why?', ContextState(topic='git branch'))
