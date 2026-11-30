import argparse
import hashlib
from importlib.metadata import version
from inspect import getsource
import json
import os
import platform
from pathlib import Path
import re

from .config import (
    CONTEXT_BUDGET, EMBEDDING_MODEL, EMBEDDING_REVISION, GENERATION_MODEL, GENERATION_REVISION, MAX_NEW_TOKENS, ROOT,
)
from .documents import load_documents
from .embeddings import fingerprint
from .config import CHUNK_SIZE, CHUNK_OVERLAP
from .storage import write_json

SETS = {'original': 'questions.json', 'challenge': 'challenge.json'}
EVALUATION_VERSION = 3


def result_path(set_name, experiment=None):
    name = 'results.json' if set_name == 'original' else 'challenge-results.json'
    if experiment is None:
        return ROOT / 'evaluation' / name
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,62}', experiment):
        raise ValueError('Use a lowercase experiment identifier of letters, digits and hyphens.')
    return ROOT / 'evaluation' / 'experiments' / experiment / name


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
    settings = {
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
    if args.experiment:
        from .generation import build_messages, numbered_messages
        messages = numbered_messages if args.prompt_profile == 'numbered-v1' else build_messages
        settings.update(
            experiment=args.experiment, prompt_profile=args.prompt_profile, backend=args.backend,
            prompt_builder_sha256=hashlib.sha256(getsource(messages).encode()).hexdigest(),
            rag_system_prompt=messages('', [])[0]['content'], baseline_system_prompt=messages('')[0]['content'],
        )
    if args.backend == 'qwen3':
        from .llamacpp import settings as llama_settings
        runtime = llama_settings()
        settings.update(
            generation_model=runtime['model'], generation_revision=runtime['revision'],
            generation_device=runtime['device'], precision='Q4_K_M',
            context_budget=runtime['context'], do_sample=True, runtime=runtime,
        )
    return settings


def add_device_arguments(parser):
    parser.add_argument('--embedding-device', default='cpu')
    parser.add_argument('--generation-device', '--device', default='cpu')
    parser.add_argument('--precision', choices=('float32', 'float16', 'bfloat16'), default='float32')


def main():
    parser = argparse.ArgumentParser()
    add_device_arguments(parser)
    parser.add_argument('--set', choices=(*SETS, 'all'), default='original')
    parser.add_argument('--k', type=int, default=5)
    parser.add_argument('--max-new-tokens', type=int, choices=range(1, MAX_NEW_TOKENS + 1), default=MAX_NEW_TOKENS, metavar='1–256')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--experiment')
    parser.add_argument('--runtime-report', type=Path)
    parser.add_argument('--backend', choices=('qwen25', 'qwen3'), default='qwen25')
    parser.add_argument('--prompt-profile', choices=('historical', 'numbered-v1'), default='historical')
    args = parser.parse_args()
    if args.k < 1:
        parser.error('--k must be positive.')
    if not args.experiment and (args.backend != 'qwen25' or args.prompt_profile != 'historical'):
        parser.error('Changed generation requires a separate --experiment identifier.')
    if args.set == 'all' and (not args.experiment or args.output):
        parser.error('--set all requires --experiment and uses the default per-set output paths.')
    immutable = {path.resolve() for path in (ROOT / 'evaluation').glob('*.json')}
    if args.experiment and (any(path and path.resolve() in immutable for path in (args.output, args.runtime_report))):
        parser.error('The TASK-007 benchmark and its root JSON artifacts are immutable.')
    from .pipeline import Pipeline
    pipe = Pipeline(args.embedding_device, args.generation_device, args.precision, args.max_new_tokens,
                    args.backend, args.prompt_profile)
    names = SETS if args.set == 'all' else [args.set]
    if args.runtime_report:
        from .runtime_measure import MemorySampling
        with MemorySampling() as memory:
            run_sets(names, args, pipe)
        server_log = pipe.generator.log() if hasattr(pipe.generator, 'log') else ''
        write_json(args.runtime_report, {'model_load_seconds': getattr(pipe.generator, 'load_seconds', None),
                                         **memory.stats(server_log)})
    else:
        run_sets(names, args, pipe)


def run_sets(names, args, pipe):
    for name in names:
        args.set = name
        questions_bytes = (ROOT / 'evaluation' / SETS[name]).read_bytes()
        run_evaluation(
            json.loads(questions_bytes), pipe, runtime_settings(args, questions_bytes),
            args.output or result_path(name, args.experiment),
        )


if __name__ == '__main__':
    main()
