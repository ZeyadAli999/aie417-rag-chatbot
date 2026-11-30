"""Acquire and check the pinned Qwen3 model and official Windows runtime."""
import argparse
from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj
from urllib.request import urlopen
from zipfile import ZipFile

from .config import ROOT
from .llamacpp import MODEL, RELEASE, REVISION, SHA256, WEIGHT

ARCHIVE_SHA256 = {
    'cpu': '0e3b26770cf2268a0d4b85f7bf2cbaf66f7604be912f2f61c593e1ec7573121f',
    'vulkan': '1f752e73e83deb161133ab79538883525cfc18d8c84a37c4fb61f072ced213e0',
}


def sha(path):
    with path.open('rb') as handle:
        return file_digest(handle, 'sha256').hexdigest()


def acquire_runtime(backend):
    cache = ROOT / '.cache' / f'llama-{RELEASE}'
    cache.mkdir(parents=True, exist_ok=True)
    asset = f'llama-{RELEASE}-bin-win-{backend}-x64.zip'
    archive = cache / asset
    expected = ARCHIVE_SHA256[backend]
    if not archive.exists() or sha(archive) != expected:
        url = f'https://github.com/ggml-org/llama.cpp/releases/download/{RELEASE}/{asset}'
        temporary = archive.with_suffix('.part')
        try:
            with urlopen(url, timeout=120) as response, temporary.open('wb') as output:
                copyfileobj(response, output)
            if sha(temporary) != expected:
                raise RuntimeError(f'Unexpected SHA-256 for {asset}')
            temporary.replace(archive)
        finally:
            temporary.unlink(missing_ok=True)
    destination = cache / backend
    with ZipFile(archive) as bundle:
        bundle.extractall(destination)
    print(f'{asset}: SHA-256 verified')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--runtime', choices=ARCHIVE_SHA256, default='cpu')
    args = parser.parse_args()
    acquire_runtime(args.runtime)
    from huggingface_hub import hf_hub_download
    weight = Path(hf_hub_download(MODEL, WEIGHT, revision=REVISION))
    if sha(weight) != SHA256:
        raise RuntimeError(f'Unexpected SHA-256 for {WEIGHT}')
    print(f'{MODEL}@{REVISION} / {WEIGHT}: SHA-256 verified')


if __name__ == '__main__':
    main()
