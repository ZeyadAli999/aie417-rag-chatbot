import asyncio
from types import SimpleNamespace

import numpy as np
import pytest

from labfix.conversation_context import ContextState, context_rows, prior_state
from labfix.decision import Decision, DecisionError, parse_decision
from labfix.decision_recovery import resolve_action
from labfix.routing import Route
from labfix.web_engine import WebEngine, build_prompt
from labfix.web_retrieval import ConversationSearch, terms
from labfix.web_docs import search_query


def message(number, role, content, **metadata):
    return {'number': number, 'role': role, 'content': content, 'metadata': metadata}


def test_clarification_does_not_replace_the_verified_answer_anchor():
    state = vars(ContextState(topic='git branch list', answer_number=2))
    history = [message(1, 'user', 'Show my branches.'), message(2, 'assistant', 'Use `git branch --list`.')]
    history += [message(n, 'assistant', 'Which task?', conversation_state=state) for n in range(3, 15)]
    context = prior_state(history)
    assert context.answer_number == 2
    assert context_rows(history, context)[1]['content'] == 'Use `git branch --list`.'


@pytest.mark.parametrize(('raw', 'reason'), [
    ('[', 'malformed_output'),
    ('["reply","Use `git branch`."]', 'technical_content_in_direct_reply'),
    ('["search","verify",1,"git branch","any","normal",""]', 'invalid_reference'),
])
def test_structured_failures_have_distinct_reasons(raw, reason):
    with pytest.raises(DecisionError) as error:
        parse_decision(raw, [message(1, 'user', 'Show branches')], strict=True)
    assert error.value.reason == reason


def test_repairs_context_without_accepting_rejected_command_text():
    state = ContextState(topic='git branch list', goal='See old branches', answer_number=2)
    window = [message(2, 'assistant', 'Use `git branch --list`.', query='git branch list')]
    result, reason = resolve_action(None, 'technical_content_in_direct_reply', 'Would that change the branches?', state, window)
    assert reason == 'recover_context' and result.reference == 1
    assert result.kind == 'verify'
    result, reason = resolve_action(Decision('reply', 'Sure.'), None, 'Just the line I should paste', state, window)
    assert result.format == 'command' and reason == 'command_format'
    assert resolve_action(None, 'malformed_output', 'Could Python do this?', ContextState(), [])[0] is None


def test_ambiguous_memory_and_referenced_failure_ask_different_questions():
    answer, _ = resolve_action(None, None, 'What about 512 MB?', ContextState(), [])
    assert answer.action == 'clarify' and 'VRAM' in answer.text
    state = ContextState(topic='docker restart policy')
    answer, _ = resolve_action(None, 'malformed_output', "It didn't work", state, [])
    assert answer.action == 'clarify' and 'exact error' in answer.text


def test_context_compaction_preserves_command_outside_head_and_tail(monkeypatch):
    engine = WebEngine()
    command = 'git branch --list old'
    async def clip(text, limit):
        return 'first words […] last words'
    monkeypatch.setattr(engine, 'clip', clip)
    answer = asyncio.run(engine.compact_row(message(2, 'assistant', 'Long response `' + command + '`')))
    assert command in answer['content']


def test_reranking_keeps_exact_option_case_and_prefers_the_complementary_text():
    assert {'-I', '-i'} <= terms('Python -I vs -i')
    class Tokenizer:
        def encode(self, text, **kwargs):
            return text.split()
    chunks = [
        {'id': 'system:0', 'text': 'Many Python examples use -i at startup', 'metadata': {'id': 'system', 'title': 'Examples'}},
        {'id': 'manual:0', 'text': 'With -I isolated mode excludes the current directory', 'metadata': {'id': 'manual', 'title': 'Manual'}},
        {'id': 'unrelated:0', 'text': 'Git commits', 'metadata': {'id': 'unrelated', 'title': 'Git'}},
    ]
    embed = SimpleNamespace(tokenizer=Tokenizer(), max_length=40,
                            encode=lambda texts: np.asarray([[1, 0] if i == 0 else [.8, .6] for i in range(len(texts))]))
    index = SimpleNamespace(embed=embed, chunks=chunks, vectors=np.asarray([[1, 0], [.81, .59], [0, 1]]))
    evidence, trace = ConversationSearch(index).search('Python -I', 'Does -I exclude the current directory?')
    assert trace['dense_primary_top5'][0]['id'] == 'system:0'
    assert evidence[0]['id'] == 'manual:0'


def test_answer_prompt_preserves_source_order_and_negation_generally():
    messages = build_prompt('Explain what this option means.', Route('verify'), [], [])
    assert 'negation' in messages[0]['content'] and 'order of columns' in messages[0]['content']
    assert 'documented effect' in messages[0]['content'] and 'explain the reason' in messages[0]['content']


def test_git_status_inquiry_keeps_the_requested_command():
    decision = Decision('search', 'git status --short explanation staged changes', 'new')
    assert search_query(decision) == decision.text


def test_initial_concrete_task_recovers_model_query_after_bad_reference():
    with pytest.raises(DecisionError) as error:
        parse_decision('["search","follow",4,"git unstage file","any","normal",""]', [], strict=True)
    decision, reason = resolve_action(error.value.candidate, error.value.reason,
                                      'How do I undo staging this file?', ContextState(), [])
    assert decision.kind == 'new' and reason == 'standalone_with_false_reference'
