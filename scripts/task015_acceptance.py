"""Replay a frozen or development suite on an isolated LabFix instance."""

import argparse
import json
from pathlib import Path
import re
from time import perf_counter, sleep

import httpx


def run_turn(client, endpoint, item, mode='rag'):
    text = item['text'] + item.get('repeat', '') * item.get('count', 0)
    started = perf_counter()
    events = []
    final = {}
    event = ''
    with client.stream('POST', endpoint, json={'text': text, 'mode': mode}) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if line.startswith('event: '):
                event = line[7:]
            elif line.startswith('data: '):
                data = json.loads(line[6:])
                events.append(dict(event=event, stage=data.get('stage'),
                                   native_stream=data.get('native_stream'), seconds=perf_counter() - started))
                if event in {'final', 'error', 'cancelled'}:
                    final = data
    message = final.get('message')
    metadata = message['metadata'] if isinstance(message, dict) else {}
    result = {'text': text, 'expect': item.get('expect'), 'events': events}
    if not metadata:
        return {**result, 'error': message or 'No terminal response was returned'}
    answer = message['content']
    if item.get('private'):
        return {**result, 'text': '[personal introduction omitted]',
                'answer_review': {'mentions_name': item['private'].casefold() in answer.casefold(),
                                  'asks_for_details': '?' in answer, 'used_retrieval': bool(metadata.get('sources'))},
                'metadata': {key: metadata.get(key) for key in ('route', 'timings')}}
    return {**result, 'answer': answer, 'metadata': metadata}


def readiness(client):
    for _ in range(300):
        try:
            health = client.get('/api/readiness', timeout=2).json()
            if health['status'] == 'ready':
                return health
            if health['status'] == 'error':
                raise RuntimeError(health.get('message', 'Model startup failed'))
        except httpx.RequestError:
            pass
        sleep(.25)
    raise RuntimeError('Local model did not become ready')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--port', type=int, default=8502)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text(encoding='utf-8'))
    report = {'label': args.label, 'cases': []}
    private_names = {item['private'] for case in cases for item in case['turns'] if 'private' in item}
    with httpx.Client(base_url=f'http://127.0.0.1:{args.port}', timeout=150, trust_env=False) as client:
        report['readiness'] = readiness(client)
        for case in cases:
            chat = client.post('/api/conversations').raise_for_status().json()['id']
            endpoint = f'/api/conversations/{chat}/messages'
            outputs = []
            for item in case['turns']:
                result = run_turn(client, endpoint, item)
                outputs.append(result)
                print(case['id'], len(outputs), result.get('metadata', {}).get('route'), flush=True)
            report['cases'].append({'id': case['id'], 'turns': outputs})
            serialized = json.dumps(report, ensure_ascii=False, indent=2)
            for name in private_names:
                serialized = re.sub(re.escape(name), '[name]', serialized, flags=re.I)
            args.output.write_text(serialized + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
