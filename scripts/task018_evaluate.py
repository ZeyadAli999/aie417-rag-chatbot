"""Checkpoint real local web inference by standalone response or complete conversation."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

import httpx

from labfix.evaluation import BENCHMARK_FILES, result_path, retrieval_metrics
from labfix.generation import reported_insufficient_evidence
from labfix.storage import write_json
from labfix.web_engine import OUTPUT_TOKENS
from task015_acceptance import readiness, run_turn


ROOT = Path('evaluation')
EXPERIMENT = 'task018-offline'
MODES = ('rag', 'baseline')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def ask(client, endpoint, item, mode='rag'):
    result = run_turn(client, endpoint, item, mode)
    if 'error' in result:
        raise RuntimeError(str(result['error']))
    return result


def start_chat(client):
    chat = client.post('/api/conversations').raise_for_status().json()['id']
    return f'/api/conversations/{chat}/messages'


def benchmark_answer(turn):
    metadata = turn['metadata']
    timings = metadata['timings']
    answer = turn['answer']
    check = metadata.get('check', {})
    seconds = timings.get('generation', 0)
    tokens = timings.get('generated_tokens') or 0
    return {
        'answer': answer, 'raw_answer': metadata.get('evaluation_raw', ''),
        'insufficient': reported_insufficient_evidence(answer) or check.get('action') == 'withheld',
        'raw_insufficient': reported_insufficient_evidence(metadata.get('evaluation_raw', '')),
        'retrieval_seconds': timings.get('retrieval', 0), 'generation_seconds': seconds,
        'prompt_processing_seconds': timings.get('prompt_processing') or 0, 'generated_tokens': tokens,
        'tokens_per_second': tokens / timings['decode'] if timings.get('decode') else 0,
        'truncated': timings.get('truncated', False), 'total_seconds': timings['total'],
        'verification_seconds': timings.get('verification', 0), 'verification': check,
        'citations': metadata.get('citations'), 'evidence': metadata.get('sources', []), 'trace': turn,
    }


def run_benchmark(client, ready, set_name, experiment):
    fixture = ROOT / BENCHMARK_FILES[set_name]
    path = result_path(set_name, experiment)
    questions = read(fixture)
    settings = {'experiment': experiment, 'set': set_name, 'k': 5, 'max_new_tokens': OUTPUT_TOKENS,
                'benchmark_sha256': sha256(fixture.read_bytes()).hexdigest(),
                'context_budget': ready['runtime']['context'], 'runtime': ready['runtime'],
                'interface': 'FastAPI SSE, isolated chats, same model and routing in both modes'}
    result = read(path) if path.exists() else {
        'settings': settings, 'total_cases': len(questions), 'results': [],
    }
    if result['settings'] != settings:
        raise ValueError(f'Runtime or fixture changed since starting {set_name}.')
    completed = {row['question']['id'] for row in result['results']}
    partial_path = path.with_name(f'.{path.stem}-partial.json')
    for question in questions:
        key = question['id']
        if key in completed:
            continue
        partial = read(partial_path) if partial_path.exists() else {}
        row = partial.get('row', {}) if partial.get('settings') == settings and partial.get('id') == key else {}
        for mode in MODES:
            if mode not in row:
                turn = ask(client, start_chat(client), {'text': question['question']}, mode)
                row[mode] = benchmark_answer(turn)
                write_json(partial_path, {'settings': settings, 'id': key, 'row': row})
                print(set_name, key, mode, round(row[mode]['total_seconds'], 2), flush=True)
        retrieved = row['rag']['trace']['metadata'].get('evaluation_before_budget', [])
        result['results'].append({
            'question': question, **row, 'human_review': None,
            'retrieval_metrics': retrieval_metrics([c['metadata']['id'] for c in retrieved],
                                                   question['relevant_source_ids'] if question['answerable'] else []),
        })
        write_json(path, result)
        partial_path.unlink(missing_ok=True)


def trace_to_cases(data):
    if isinstance(data, dict):
        data = data.get('cases', [])
    results = []
    for case in data:
        if not isinstance(case, dict) or not case.get('turns'):
            continue
        turns = [item if isinstance(item, dict) else {'text': item} for item in case['turns']]
        if any('text' not in item or item['text'].startswith('[personal introduction') for item in turns):
            continue
        results.append({'id': case['id'], 'turns': turns})
    return results


def run_conversations(client, ready, set_name, paths, output):
    inputs = [(str(path.as_posix()), trace_to_cases(read(path))) for path in paths]
    digest = sha256(json.dumps(inputs, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    path = output / f'{set_name}-conversations.json'
    result = read(path) if path.exists() else {
        'set': set_name, 'fixture_sha256': digest, 'readiness': ready, 'cases': [],
    }
    if result['fixture_sha256'] != digest or result['readiness']['runtime'] != ready['runtime']:
        raise ValueError(f'Runtime or fixtures changed since starting {set_name}.')
    done = {tuple(case['input']) for case in result['cases']}
    for source, cases in inputs:
        for case in cases:
            key = tuple(item['text'] + item.get('repeat', '') * item.get('count', 0) for item in case['turns'])
            if key in done:
                continue
            endpoint = start_chat(client)
            outputs = []
            for item in case['turns']:
                outputs.append(ask(client, endpoint, item))
                print(set_name, case['id'], len(outputs), outputs[-1]['metadata'].get('route'), flush=True)
            result['cases'].append({'id': case['id'], 'fixture': source, 'input': key, 'turns': outputs})
            done.add(key)
            write_json(path, result)
    return result


def summarize_conversations(report):
    turns = [turn for chat in report['cases'] for turn in chat['turns']]
    technical = [t for t in turns if t['metadata'].get('query')]
    return {'conversations': len(report['cases']), 'turns': len(turns), 'technical_turns': len(technical),
            'valid_citation_turns': sum(bool((t['metadata'].get('citations') or {}).get('valid')) for t in technical),
            'withheld_turns': sum(t['metadata'].get('check', {}).get('action') == 'withheld' for t in turns),
            'median_seconds': median(t['metadata']['timings']['total'] for t in turns),
            'technical_median_seconds': median(t['metadata']['timings']['total'] for t in technical) if technical else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sets', nargs='+', choices=[*BENCHMARK_FILES, 'fresh', 'historical', 'targeted'])
    parser.add_argument('--port', type=int, default=8502)
    parser.add_argument('--experiment', default=EXPERIMENT)
    parser.add_argument('--fixture', type=Path, help='Required user-turn fixture for the targeted set.')
    args = parser.parse_args()
    if 'targeted' in args.sets and not args.fixture:
        parser.error('targeted requires --fixture')
    output = result_path('original', args.experiment).parent
    with httpx.Client(base_url=f'http://127.0.0.1:{args.port}', timeout=150, trust_env=False) as client:
        ready = readiness(client)
        for name in args.sets:
            if name in BENCHMARK_FILES:
                run_benchmark(client, ready, name, args.experiment)
                continue
            if name == 'targeted':
                paths = [args.fixture]
            elif name == 'fresh':
                paths = [ROOT / 'conversation' / 'task018-fresh.json']
            else:
                paths = [Path(entry) for entry in read(ROOT / 'task018-manifest.json')['historical_replay']]
            report = run_conversations(client, ready, name, paths, output)
            write_json(output / f'{name}-summary.json', summarize_conversations(report))


if __name__ == '__main__':
    main()
