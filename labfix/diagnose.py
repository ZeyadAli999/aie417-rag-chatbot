"""Run bounded generation experiments without changing the frozen benchmarks."""
import argparse
import json
from pathlib import Path
from time import perf_counter

from .config import ROOT
from .generation import Generator, build_messages, chat_inputs, numbered_messages, reported_insufficient_evidence, validate_citations
from .pipeline import Index
from .runtime_measure import MemorySampling
from .storage import write_json

DEVELOPMENT = [
    ('D01', 'If I bypass activation, which interpreter should I invoke to run my script in a Windows virtual environment?',
     'Invoke the environment Scripts\\python.exe directly.'),
    ('D02', 'Does docker restart automatically start a manually stopped container after the daemon restarts when the policy is unless-stopped?',
     'No. The manually stopped container stays stopped on daemon restart under unless-stopped.'),
    ('D03', 'What exact SHA-256 does the private lab Docker image currently have?',
     'The corpus cannot identify the current digest of an unspecified private image.'),
]


def inputs_for(generator, messages):
    if hasattr(generator, 'inspect_inputs'):
        return generator.inspect_inputs(messages)
    tokenizer = generator.tokenizer
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    batch = chat_inputs(tokenizer, messages)
    return {'serialized_prompt': text, 'input_ids': batch['input_ids'][0].tolist(),
            'attention_mask': batch['attention_mask'][0].tolist()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--backend', choices=('qwen25', 'qwen3'), default='qwen25')
    parser.add_argument('--profile', choices=('full', 'smoke'), default='full')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError('Use a new output path for each diagnostic attempt.')
    with MemorySampling() as memory:
        result, log = run(args)
    result['memory'] = memory.stats(log)
    write_json(args.output, result)


def run(args):
    index = Index('cpu')
    start = perf_counter()
    if args.backend == 'qwen3':
        from .llamacpp import LlamaGenerator
        generator = LlamaGenerator()
    else:
        generator = Generator('cpu', 'float32')
    result = {'backend': args.backend, 'initialization_seconds': perf_counter() - start,
              'server_model_load_seconds': getattr(generator, 'load_seconds', None),
              'runtime': getattr(generator, 'runtime', None), 'attempts': []}
    cases = {}
    for file in ('questions.json', 'challenge.json'):
        for row in json.loads((ROOT / 'evaluation' / file).read_bytes()):
            if row['id'] in {'Q02', 'C02', 'C03'}:
                cases[row['id']] = (row['question'], row['required_facts'], 'observed benchmark failure')
    cases.update({case_id: (question, reference, 'separate development question') for case_id, question, reference in DEVELOPMENT})
    trials = [('numbered-v1', 256, case_id) for case_id in cases]
    if args.profile == 'smoke':
        trials = [trial for trial in trials if trial[2] in {'Q02', 'D03'}]
    if args.backend == 'qwen25':
        trials = [('historical', 256, 'Q02'), ('numbered-v1', 128, 'Q02'), *trials]
    for prompt, budget, case_id in trials:
        question, reference, category = cases[case_id]
        evidence = index.retrieve(question, 5)
        messages = (build_messages if prompt == 'historical' else numbered_messages)(question, evidence)
        inputs = inputs_for(generator, messages)
        start = perf_counter()
        response = generator.generate_result(messages, budget)
        elapsed = perf_counter() - start
        answer = response['answer']
        result['attempts'].append({
            'case': case_id, 'category': category, 'question': question, 'reference': reference,
            'prompt': prompt, 'output_budget': budget, 'messages': messages, **inputs,
            'evidence_ids': [chunk['metadata']['id'] for chunk in evidence], **response,
            'elapsed_seconds': elapsed, 'insufficient': reported_insufficient_evidence(answer),
            'citations': validate_citations(answer, evidence),
        })
        write_json(args.output, result)
        print(f'{args.backend} {case_id} {prompt}/{budget} {response["generated_tokens"]} tokens in {elapsed:.2f}s', flush=True)
    return result, generator.log() if hasattr(generator, 'log') else ''


if __name__ == '__main__':
    main()
