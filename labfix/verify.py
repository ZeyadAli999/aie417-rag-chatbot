"""Explicit model acquisition and post-MTP runtime measurements."""
import argparse
import json
from pathlib import Path
import re
from threading import Event, Thread
import time

from .config import (
    EMBEDDING_LIMIT, EMBEDDING_MODEL, EMBEDDING_REVISION, GENERATION_MODEL, GENERATION_REVISION, MAX_NEW_TOKENS,
)
from .evaluation import add_device_arguments
from .storage import write_json

TOKENIZER_FILES = ['config.json', 'tokenizer*.json', 'special_tokens_map.json', 'vocab.*', 'merges.txt']
SHARD = re.compile(r'model-\d+-of-\d+\.safetensors')


def safetensor_files(files):
    if 'model.safetensors' in files:
        return ['model.safetensors']
    index = 'model.safetensors.index.json'
    shards = sorted(name for name in files if SHARD.fullmatch(name))
    if index in files and shards:
        return [index, *shards]
    raise ValueError('Pinned snapshot lacks standard PyTorch safetensors weights and shard metadata.')


def download(embedding_only=False):
    from huggingface_hub import list_repo_files, snapshot_download
    models = (
        (EMBEDDING_MODEL, EMBEDDING_REVISION, [
            'modules.json', '1_Pooling/config.json', 'sentence_bert_config.json', 'config_sentence_transformers.json',
        ]),
        (GENERATION_MODEL, GENERATION_REVISION, ['generation_config.json']),
    )
    for model, revision, files in models[:1] if embedding_only else models:
        weights = safetensor_files(list_repo_files(model, revision=revision))
        print(f"{model}@{revision}: {', '.join(weights)}", flush=True)
        snapshot_download(model, revision=revision, allow_patterns=[*TOKENIZER_FILES, *files, *weights], max_workers=2)
        print(f'{model}@{revision} cached', flush=True)


def memory_mib(num_bytes):
    return round(num_bytes / (1024 * 1024), 2)


def verify_index(device):
    import numpy as np
    from .embeddings import read_cached_vectors
    from .pipeline import CACHE_DIR, Index

    index = Index(device)
    key = index.stats['fingerprint']
    started = time.perf_counter()
    reloaded = read_cached_vectors(CACHE_DIR / f'{key}.npz', key, index.vectors.shape)
    reload_seconds = time.perf_counter() - started
    norms = np.linalg.norm(index.vectors, axis=1)
    if len(index.documents) != 24 or index.stats['max_chunk_tokens'] > EMBEDDING_LIMIT:
        raise ValueError('Index does not match the expected corpus count or embedding context limit.')
    if not np.isfinite(norms).all() or not (norms > 0).all() or not np.array_equal(index.vectors, reloaded):
        raise ValueError('Index contains non-finite or zero embeddings, or its cache failed the verified reload.')
    queries = []
    for question in (
        'How can I bootstrap pip if it is missing?',
        'Which changes will git commit record after I edit a staged file again?',
        'Which Docker restart policy respects a manual stop after the daemon restarts?',
    ):
        started = time.perf_counter()
        evidence = index.retrieve(question, 5)
        queries.append({'question': question, 'retrieval_seconds': time.perf_counter() - started, 'evidence': evidence})
    return {
        **index.stats, 'embedding_device': device, 'initial_cache_hit': index.cache_hit,
        'index_build_or_load_seconds': index.load_seconds, 'cache_reload_seconds': reload_seconds,
        'cache_reload_equal': True, 'finite_nonzero_embeddings': len(norms),
        'min_vector_norm': float(norms.min()), 'max_vector_norm': float(norms.max()),
        'queries': queries,
    }


def smoke(args):
    import psutil
    import torch
    from .generation import Generator, build_messages, reported_insufficient_evidence, validate_citations
    from .pipeline import Index

    device = torch.device(args.generation_device)
    if device.type == 'cuda':
        torch.cuda.init()
        torch.cuda.reset_peak_memory_stats(device)
        available, total = torch.cuda.mem_get_info(device)
    process = psutil.Process()
    starting_rss = process.memory_info().rss
    peak = starting_rss
    finished = Event()

    def sample():
        nonlocal peak
        while not finished.wait(0.05):
            peak = max(peak, process.memory_info().rss)

    sampler = Thread(target=sample, daemon=True)
    sampler.start()
    try:
        index = Index(args.embedding_device)
        started = time.perf_counter()
        generator = Generator(args.generation_device, args.precision)
        if device.type == 'cuda':
            torch.cuda.synchronize(device)
        model_load = time.perf_counter() - started
        rows = []
        for question in [
            'I staged a file and edited it again. Which version does git commit record?',
            'What exact Windows driver version is required by PyTorch 2.4.1 cu124 on an RTX 3050?',
        ]:
            started = time.perf_counter()
            evidence = index.retrieve(question, 5)
            retrieval_seconds = time.perf_counter() - started
            messages = build_messages(question, evidence)
            started = time.perf_counter()
            response = generator.generate_result(messages, args.max_new_tokens)
            if device.type == 'cuda':
                torch.cuda.synchronize(device)
            generation_seconds = time.perf_counter() - started
            rows.append({
                'question': question, **response, 'evidence': evidence,
                'citations': validate_citations(response['answer'], evidence),
                'insufficient': reported_insufficient_evidence(response['answer']),
                'retrieval_seconds': retrieval_seconds, 'generation_seconds': generation_seconds,
            })
        rss = process.memory_info().rss
    finally:
        finished.set()
        sampler.join()
    return {
        'runtime': {
            'embedding_model': EMBEDDING_MODEL, 'embedding_revision': EMBEDDING_REVISION,
            'generation_model': GENERATION_MODEL, 'generation_revision': GENERATION_REVISION,
            'embedding_device': args.embedding_device, 'generation_device': args.generation_device,
            'device_name': torch.cuda.get_device_name(device) if device.type == 'cuda' else 'CPU',
            'precision': args.precision, 'torch': torch.__version__, 'threads': torch.get_num_threads(),
            'max_new_tokens': args.max_new_tokens, 'do_sample': False,
        },
        'index': index.stats, 'embedding_context_limit': EMBEDDING_LIMIT,
        'index_load_seconds': index.load_seconds, 'generation_model_load_seconds': model_load,
        'memory': {
            'starting_process_rss_mib': memory_mib(starting_rss),
            'ending_process_rss_mib': memory_mib(rss),
            'sampled_process_peak_rss_mib': memory_mib(max(peak, rss)),
            'model_parameter_and_buffer_mib': memory_mib(sum(
                tensor.numel() * tensor.element_size()
                for tensor in (*generator.model.parameters(), *generator.model.buffers())
            )),
            'cuda_peak_allocated_mib': memory_mib(torch.cuda.max_memory_allocated(device)) if device.type == 'cuda' else None,
            'cuda_peak_reserved_mib': memory_mib(torch.cuda.max_memory_reserved(device)) if device.type == 'cuda' else None,
            'cuda_free_before_load_mib': memory_mib(available) if device.type == 'cuda' else None,
            'cuda_total_mib': memory_mib(total) if device.type == 'cuda' else None,
        },
        'cases': rows,
    }


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest='command', required=True)
    downloader = commands.add_parser('download', help='Download only the pinned PyTorch safetensors and required metadata')
    downloader.add_argument('--embedding-only', action='store_true', help='Skip the legacy Qwen2.5 model')
    index_parser = commands.add_parser('index')
    index_parser.add_argument('--embedding-device', default='cpu')
    index_parser.add_argument('--output', type=Path)
    smoke_parser = commands.add_parser('smoke')
    add_device_arguments(smoke_parser)
    smoke_parser.add_argument('--max-new-tokens', type=int, choices=range(1, MAX_NEW_TOKENS + 1), default=96, metavar='1–256')
    smoke_parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.command == 'download':
        download(args.embedding_only)
        return
    result = verify_index(args.embedding_device) if args.command == 'index' else smoke(args)
    if args.output:
        write_json(args.output, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
