import argparse
import hashlib
from importlib.metadata import version
import json
import os
import platform
from pathlib import Path

from .config import (
    CONTEXT_BUDGET, EMBEDDING_MODEL, EMBEDDING_REVISION, GENERATION_MODEL, GENERATION_REVISION, MAX_NEW_TOKENS, ROOT,
)
from .documents import load_documents
from .embeddings import fingerprint
from .config import CHUNK_SIZE, CHUNK_OVERLAP
from .storage import write_json

SETS = {'original': 'questions.json', 'challenge': 'challenge.json'}
EVALUATION_VERSION = 3


def result_path(set_name):
    return ROOT / 'evaluation' / ('results.json' if set_name == 'original' else 'challenge-results.json')


def retrieval_metrics(retrieved, relevant):
    relevant = set(relevant)
    if not relevant:
        return {'hit': None, 'recall': None}
    found = set(retrieved) & relevant
    return {'hit': float(bool(found)), 'recall': len(found) / len(relevant)}


def run_evaluation(questions, pipe, settings, path):
    path = Path(path)
    result = {'settings': settings, 'total_cases': len(questions), 'index': None, 'results': []}
    if path.exists():
        result = json.loads(path.read_text(encoding='utf-8'))
        if result.get('settings') != settings or result.get('total_cases') != len(questions):
            raise ValueError('Existing results use a different benchmark or runtime. Choose a new --output path.')
    completed = {row['question']['id'] for row in result['results']}
    for question in questions:
        if question['id'] in completed:
            continue
        rag = pipe.answer(question['question'], True, settings['k'])
        baseline = pipe.answer(question['question'], False, settings['k'])
        metrics = retrieval_metrics(
            [chunk['metadata']['id'] for chunk in rag['evidence']],
            question['relevant_source_ids'] if question['answerable'] else [],
        )
        result['index'] = pipe.index.stats
        result['results'].append({
            'question': question, 'rag': rag, 'baseline': baseline,
            'retrieval_metrics': metrics, 'human_review': None,
        })
        write_json(path, result)
        print(f"{question['id']} saved ({len(result['results'])}/{len(questions)})", flush=True)
    return result


def runtime_settings(args, questions_bytes):
    documents = load_documents()
    return {
        'evaluation_version': EVALUATION_VERSION,
        'set': args.set,
        'benchmark_sha256': hashlib.sha256(questions_bytes).hexdigest(),
        'index_fingerprint': fingerprint(documents, EMBEDDING_REVISION, CHUNK_SIZE, CHUNK_OVERLAP),
        'embedding_model': EMBEDDING_MODEL, 'embedding_revision': EMBEDDING_REVISION,
        'generation_model': GENERATION_MODEL, 'generation_revision': GENERATION_REVISION,
        'embedding_device': args.embedding_device, 'generation_device': args.generation_device,
        'precision': args.precision, 'k': args.k, 'context_budget': CONTEXT_BUDGET,
        'max_new_tokens': args.max_new_tokens, 'do_sample': False,
        'python': platform.python_version(),
        'thread_limits': {name: os.getenv(name) for name in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS')},
        'packages': {name: version(name) for name in ('torch', 'transformers', 'sentence-transformers', 'numpy')},
    }


def add_device_arguments(parser):
    parser.add_argument('--embedding-device', default='cpu')
    parser.add_argument('--generation-device', '--device', default='cpu')
    parser.add_argument('--precision', choices=('float32', 'float16', 'bfloat16'), default='float32')


def main():
    parser = argparse.ArgumentParser()
    add_device_arguments(parser)
    parser.add_argument('--set', choices=SETS, default='original')
    parser.add_argument('--k', type=int, default=5)
    parser.add_argument('--max-new-tokens', type=int, choices=range(1, MAX_NEW_TOKENS + 1), default=MAX_NEW_TOKENS, metavar='1–256')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.k < 1:
        parser.error('--k must be positive.')
    from .pipeline import Pipeline
    questions_bytes = (ROOT / 'evaluation' / SETS[args.set]).read_bytes()
    pipe = Pipeline(args.embedding_device, args.generation_device, args.precision, args.max_new_tokens)
    run_evaluation(
        json.loads(questions_bytes), pipe, runtime_settings(args, questions_bytes), args.output or result_path(args.set),
    )


if __name__ == '__main__':
    main()
