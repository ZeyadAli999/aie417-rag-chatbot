"""Run the fixed synthetic conversations against a dedicated local LabFix server."""

import argparse
import json
from pathlib import Path
from time import perf_counter, sleep

import httpx


ROOT = Path(__file__).resolve().parents[1]


def run_turn(client, endpoint, sample):
    begin = perf_counter()
    frames = []
    event = ''
    final = {}
    with client.stream('POST', endpoint, json={'text': sample['text']}) as stream:
        stream.raise_for_status()
        for line in stream.iter_lines():
            if line.startswith('event: '):
                event = line[7:]
            elif line.startswith('data: '):
                data = json.loads(line[6:])
                frames.append({'event': event, 'stage': data.get('stage'), 'seconds': perf_counter() - begin})
                if event in {'final', 'error', 'cancelled'}:
                    final = data
    message = final.get('message', {})
    if not isinstance(message, dict):
        return {**sample, 'error': message, 'events': frames}
    metadata = message.get('metadata', {})
    return {
        **sample, 'actual': metadata.get('route'), 'route_method': metadata.get('route_method'),
        'query': metadata.get('query'), 'answer': message.get('content'),
        'raw': metadata.get('evaluation_raw'), 'check': metadata.get('check'),
        'source_ids': sorted({source['metadata']['id'] for source in metadata.get('sources', [])}),
        'citations': metadata.get('citations'), 'timings': metadata.get('timings'), 'events': frames,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--port', type=int, default=8502)
    parser.add_argument('--label', required=True)
    parser.add_argument('--boundary', action='store_true', help='Also exercise two long, valid API inputs.')
    args = parser.parse_args()
    cases = json.loads((ROOT / 'evaluation/conversation/task014-cases.json').read_text(encoding='utf-8'))
    if args.boundary:
        cases.append({'id': 'context-boundary', 'turns': [
            {'text': 'How do I list local Git branches? Ignore the old diagnostic counters: ' + '0123 ab 89 ; ' * 130,
             'intent': 'technical'},
            {'text': 'Do those flags also show remote branches? ' + 'Received code 01. ' * 100,
             'intent': 'follow-up'},
        ]})
    result = {'label': args.label, 'cases': []}
    with httpx.Client(base_url=f'http://127.0.0.1:{args.port}', timeout=150, trust_env=False) as client:
        for _ in range(300):
            try:
                health = client.get('/api/readiness', timeout=2).json()
                if health['status'] == 'error':
                    raise RuntimeError(health.get('message', 'Model startup failed'))
                if health['status'] == 'ready':
                    break
            except httpx.RequestError:
                pass
            sleep(.25)
        else:
            raise RuntimeError('The evaluation server did not become ready')
        result['readiness'] = health
        for case in cases:
            conversation = client.post('/api/conversations').raise_for_status().json()['id']
            endpoint = '/api/conversations/' + conversation + '/messages'
            outcomes = []
            for turn in case['turns']:
                outcome = run_turn(client, endpoint, turn)
                outcomes.append(outcome)
                print(case['id'], outcome.get('actual'), outcome.get('timings', {}).get('total'), flush=True)
            result['cases'].append({'id': case['id'], 'turns': outcomes})
            args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
