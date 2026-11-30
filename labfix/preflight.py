"""Check a prepared environment without starting either model."""
import importlib.util
import os
from pathlib import Path
import sys

from .config import EMBEDDING_MODEL, EMBEDDING_REVISION, ROOT
from .llamacpp import MODEL, RELEASE, WEIGHT, model_file, settings


def main():
    dependencies = ('streamlit', 'numpy', 'torch', 'transformers', 'sentence_transformers', 'huggingface_hub', 'psutil')
    missing = [name for name in dependencies if importlib.util.find_spec(name) is None]
    if missing:
        raise RuntimeError(f"Missing dependencies: {', '.join(missing)}. Install requirements.txt in the specified Python environment.")
    runtime = settings()
    backend = 'cpu' if runtime['gpu_layers'] == 0 else 'vulkan'
    default = ROOT / '.cache' / f'llama-{RELEASE}' / backend / 'llama-server.exe'
    path = Path(os.getenv('LABFIX_LLAMA_SERVER', str(default)))
    if not path.is_file():
        raise RuntimeError(f'Missing llama.cpp {RELEASE}. Run python -m labfix.acquire --runtime {backend}.')
    try:
        weight = model_file()
        if not weight.is_file() or weight.stat().st_size != 2497280256:
            raise FileNotFoundError(WEIGHT)
    except (OSError, ValueError):
        raise RuntimeError(f'Missing or incomplete {MODEL} weights. Run python -m labfix.acquire --runtime {backend}.') from None
    from huggingface_hub import hf_hub_download
    try:
        for filename in ('model.safetensors', 'modules.json', 'tokenizer.json', '1_Pooling/config.json'):
            hf_hub_download(EMBEDDING_MODEL, filename, revision=EMBEDDING_REVISION, local_files_only=True)
    except (OSError, ValueError):
        raise RuntimeError('Missing pinned MiniLM files. Run python -m labfix.verify download --embedding-only.') from None
    print(f'LabFix ready. Qwen3 Q4_K_M, llama.cpp {RELEASE}, device {runtime["device"]}, {runtime["gpu_layers"]} GPU layers.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError) as error:
        print(f'LabFix setup check failed. {error}', file=sys.stderr)
        sys.exit(1)
