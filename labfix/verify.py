"""Explicit model acquisition and post-MTP runtime measurements."""
import argparse
import json
from pathlib import Path
from threading import Event, Thread
import time

from .config import (
    EMBEDDING_LIMIT, EMBEDDING_MODEL, EMBEDDING_REVISION, GENERATION_MODEL, GENERATION_REVISION, MAX_NEW_TOKENS,
)
from .evaluation import add_device_arguments
from .storage import write_json

TOKENIZER_FILES = ['config.json', 'tokenizer*.json', 'special_tokens_map.json', 'vocab.*', 'merges.txt']


def download():
    from huggingface_hub import snapshot_download
    for model, revision, files in (
        (EMBEDDING_MODEL, EMBEDDING_REVISION, [
            'modules.json', '1_Pooling/config.json', 'sentence_bert_config.json', 'config_sentence_transformers.json',
        ]),
        (GENERATION_MODEL, GENERATION_REVISION, ['generation_config.json']),
    ):
        snapshot_download(model, revision=revision, allow_patterns=[*TOKENIZER_FILES, *files, 'model.safetensors'])
        print(f'{model}@{revision} cached', flush=True)


def memory_mib(num_bytes):
    return round(num_bytes / (1024 * 1024), 2)


def smoke(args):
    import psutil
    import torch
    from .generation import Generator, build_messages, chat_inputs
    from .pipeline import Index
    from .retrieval import top_k

    device = torch.device(args.generation_device)
    if device.type == 'cuda':
        torch.cuda.init()
        torch.cuda.reset_peak_memory_stats(device)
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
            vector = index.embed.encode([question])[0]
            evidence = top_k(vector, index.vectors, index.chunks, 5)
            retrieval_seconds = time.perf_counter() - started
            messages = build_messages(question, evidence)
            inputs = chat_inputs(generator.tokenizer, messages)
            started = time.perf_counter()
            response = generator.generate(messages)
            if device.type == 'cuda':
                torch.cuda.synchronize(device)
            generation_seconds = time.perf_counter() - started
            rows.append({
                'question': question, 'answer': response, 'evidence': evidence,
                'prompt_tokens': inputs['input_ids'].shape[-1],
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
            'max_new_tokens': MAX_NEW_TOKENS, 'do_sample': False,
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
        },
        'cases': rows,
    }


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('download', help='Download only the pinned PyTorch safetensors and required metadata')
    index_parser = commands.add_parser('index')
    index_parser.add_argument('--embedding-device', default='cpu')
    smoke_parser = commands.add_parser('smoke')
    add_device_arguments(smoke_parser)
    smoke_parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.command == 'download':
        download()
    elif args.command == 'index':
        from .pipeline import Index
        print(json.dumps(Index(args.embedding_device).stats, indent=2))
    else:
        result = smoke(args)
        if args.output:
            write_json(args.output, result)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
