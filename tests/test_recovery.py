from threading import Lock

import pytest

from labfix.evaluation import result_path
from labfix.generation import numbered_messages, validate_citations
from labfix.llamacpp import LlamaGenerator, NO_THINK, SAMPLING


def test_numbered_prompt_and_citation_checks_are_separate():
    evidence = [{'metadata': {'id': 'git-add'}, 'text': 'Stage the file again.'}]
    messages = numbered_messages('What next?', evidence)
    assert 'Excerpt 1 [source:git-add]' in messages[1]['content']
    assert 'End excerpt 1' in messages[1]['content']
    assert 'Excerpt' not in numbered_messages('What next?')[1]['content']
    check = validate_citations('One [source:git-add]. Two [source: missing].', evidence)
    assert not check['syntax_valid'] and check['ids_in_context'] and not check['valid']
    check = validate_citations('One [source:git-other].', evidence)
    assert check['syntax_valid'] and not check['ids_in_context'] and not check['valid']


def test_native_completion_uses_inspected_tokens_and_preserves_output():
    generator = LlamaGenerator.__new__(LlamaGenerator)
    generator.lock = Lock()
    generator.runtime = {'context': 2048}
    generator.thinking_token_ids = {901, 902}
    generator.inspect_inputs = lambda messages: {'input_ids': [1, 2, 3]}

    def complete(route, request):
        assert route == '/completion' and request['prompt'] == [1, 2, 3]
        assert request['seed'] == SAMPLING['seed']
        assert not request['cache_prompt'] and request['n_predict'] == 24
        return {'content': 'Raw output.', 'tokens': [6, 7], 'stop_type': 'limit',
                'timings': {'predicted_n': 2, 'predicted_ms': 100, 'prompt_ms': 50, 'predicted_per_second': 20}}

    generator._request = complete
    result = generator.generate_result([], 24)
    assert result['answer'] == 'Raw output.' and result['truncated']
    assert result['prompt_processing_seconds'] == 0.05 and not result['reasoning_tags_generated']
    assert NO_THINK.search('<|im_start|>assistant\n<think>\n\n</think>\n\n')
    assert not NO_THINK.search('<|im_start|>assistant\n<think>\n')


def test_experiment_output_cannot_escape_its_directory():
    assert result_path('original', 'task011-test').parent.name == 'task011-test'
    with pytest.raises(ValueError):
        result_path('original', '../results')
