"""Own a single loopback llama.cpp server and call its native completion API."""
import atexit
import json
import os
from pathlib import Path
import re
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Lock
import time
import urllib.error
import urllib.request

from .config import ROOT

MODEL = 'Qwen/Qwen3-4B-GGUF'
REVISION = 'bc640142c66e1fdd12af0bd68f40445458f3869b'
WEIGHT = 'Qwen3-4B-Q4_K_M.gguf'
SHA256 = '7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5'
RELEASE = 'b12868'
RUNTIME_COMMIT = '3e23348afe000eb584a1536f2ee07edb01b01a26'
CONTEXT = 2048
THREADS = 6
SAMPLING = {'temperature': 0.7, 'top_p': 0.8, 'top_k': 20, 'min_p': 0.0,
            'presence_penalty': 1.5, 'seed': 417, 'samplers': ['penalties', 'top_k', 'top_p', 'min_p', 'temperature']}
NO_THINK = re.compile(r'<\|im_start\|>assistant\s*<think>\s*</think>\s*$')


def settings():
    layers = int(os.getenv('LABFIX_GPU_LAYERS', '0'))
    device = os.getenv('LABFIX_LLAMA_DEVICE', 'none' if layers == 0 else 'Vulkan0')
    if not 0 <= layers <= 36 or (layers == 0) != (device == 'none'):
        raise ValueError('Set 0 GPU layers with device none, or 1–36 layers on one explicit GPU device.')
    return {'model': MODEL, 'revision': REVISION, 'weight': WEIGHT, 'sha256': SHA256,
            'release': RELEASE, 'release_commit': RUNTIME_COMMIT, 'device': device,
            'gpu_layers': layers, 'context': CONTEXT, 'threads': THREADS, 'slots': 1,
            'batch': 256, 'microbatch': 128, 'flash_attention': 'on',
            'kv_type_k': 'f16', 'kv_type_v': 'f16', 'cache_prompt': False, 'log_verbosity': 4,
            'thinking': False, 'sampling': dict(SAMPLING)}


def model_file():
    path = os.getenv('LABFIX_GGUF')
    if path:
        return Path(path)
    from huggingface_hub import hf_hub_download
    return Path(hf_hub_download(MODEL, WEIGHT, revision=REVISION, local_files_only=True))


class LlamaGenerator:
    def __init__(self, log_verbosity=None, *, context=CONTEXT):
        self.runtime = settings()
        if context not in (2048, 3072, 4096):
            raise ValueError('Unsupported diagnostic context size.')
        self.runtime['context'] = context
        if log_verbosity is not None:
            self.runtime['log_verbosity'] = log_verbosity
        self.lock = Lock()
        config = self.runtime
        kind = 'cpu' if config['gpu_layers'] == 0 else 'vulkan'
        default = ROOT / '.cache' / f'llama-{RELEASE}' / kind / 'llama-server.exe'
        executable = Path(os.getenv('LABFIX_LLAMA_SERVER', str(default))).resolve()
        if not executable.is_file():
            raise RuntimeError(f'Install the verified llama.cpp {RELEASE} server or set LABFIX_LLAMA_SERVER.')
        version = subprocess.run(
            [str(executable), '--version'], capture_output=True, text=True, check=True,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        if not re.search(rf'\b{RELEASE[1:]}\b.*\b{RUNTIME_COMMIT[:7]}', version.stdout + version.stderr):
            raise RuntimeError(f'Unexpected llama.cpp build. Use the verified {RELEASE} archive.')
        model = model_file()
        if not model.is_file() or model.stat().st_size != 2497280256:
            raise RuntimeError('The pinned 2,497,280,256-byte GGUF is missing or incomplete.')
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            port = listener.getsockname()[1]
        self.url = f'http://127.0.0.1:{port}'
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self.directory = TemporaryDirectory(prefix='labfix-llama-')
        self.log_file = Path(self.directory.name) / 'server.log'
        command = [
            str(executable), '--model', str(model), '--host', '127.0.0.1', '--port', str(port),
            '--jinja', '--reasoning', 'off', '--reasoning-budget', '0', '--chat-template-kwargs',
            '{"enable_thinking":false}', '--ctx-size', str(context), '--threads', str(THREADS),
            '--parallel', '1', '--batch-size', '256', '--ubatch-size', '128', '--flash-attn', 'on',
            '--cache-type-k', 'f16', '--cache-type-v', 'f16', '--device', config['device'],
            '--gpu-layers', str(config['gpu_layers']), '--fit', 'off', '--no-context-shift', '--no-cache-prompt',
            '--log-verbosity', str(config['log_verbosity']),
        ]
        started = time.perf_counter()
        with self.log_file.open('wb') as log:
            self.process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try:
            deadline = started + 120
            while time.perf_counter() < deadline and self.process.poll() is None:
                try:
                    if self._request('/health', timeout=2).get('status') == 'ok':
                        break
                except (OSError, ValueError):
                    pass
                time.sleep(0.15)
            else:
                raise RuntimeError('llama.cpp did not initialize:\n' + self.log()[-1800:])
            self.load_seconds = time.perf_counter() - started
            self.inspect_inputs([{'role': 'user', 'content': 'Template check.'}])
            self.thinking_token_ids = {
                tokens[0] for tag in ('<think>', '</think>')
                if len(tokens := self._request('/tokenize', {'content': tag, 'parse_special': True})['tokens']) == 1
            }
        except Exception:
            self.close()
            raise
        atexit.register(self.close)

    def _request(self, route, data=None, timeout=300):
        body = json.dumps(data).encode() if data is not None else None
        request = urllib.request.Request(self.url + route, data=body, headers={'Content-Type': 'application/json'})
        try:
            with self.opener.open(request, timeout=timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if route == '/health':
                raise
            detail = error.read(1024).decode(errors='replace')
            raise RuntimeError(f'llama.cpp {route} returned HTTP {error.code}: {detail}') from error

    def inspect_inputs(self, messages):
        rendered = self._request('/apply-template', {
            'messages': messages, 'chat_template_kwargs': {'enable_thinking': False},
            'reasoning_effort': 'none',
        })['prompt']
        if not NO_THINK.search(rendered):
            raise RuntimeError(f'The built-in template did not close the empty thinking block: {rendered[-160:]!r}')
        tokens = self._request('/tokenize', {'content': rendered, 'add_special': False, 'parse_special': True})['tokens']
        return {'serialized_prompt': rendered, 'input_ids': tokens, 'thinking_block_prefilled_empty': True}

    def generate_result(self, messages, max_new_tokens, *, sampling=None):
        with self.lock:
            inputs = self.inspect_inputs(messages)
            tokens = inputs['input_ids']
            context = self.runtime['context']
            if max_new_tokens <= 0 or len(tokens) + max_new_tokens > context:
                raise ValueError(f'Prompt and output exceed the {context}-token context. Reduce evidence chunks or question length.')
            result = self._request('/completion', {
                'prompt': tokens, 'n_predict': max_new_tokens, 'cache_prompt': False,
                'stream': False, 'return_tokens': True, **SAMPLING, **(sampling or {}),
            })
        timing = result['timings']
        output = result['content']
        output_ids = result.get('tokens', [])
        has_reasoning = bool(self.thinking_token_ids.intersection(output_ids) or re.search(r'</?think>', output, re.I))
        settings_used = result.get('generation_settings', {})
        return {
            'answer': output, 'prompt_tokens': len(tokens), 'generated_tokens': timing['predicted_n'],
            'prompt_processing_seconds': timing['prompt_ms'] / 1000,
            'decode_seconds': timing['predicted_ms'] / 1000,
            'tokens_per_second': timing['predicted_per_second'],
            'truncated': result.get('stop_type') == 'limit',
            'reasoning_tags_generated': has_reasoning,
            'output_token_ids': output_ids,
            'effective_sampling': {name: settings_used[name] for name in SAMPLING if name in settings_used},
        }

    def log(self):
        return self.log_file.read_text(encoding='utf-8', errors='replace')

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)
        self.directory.cleanup()
