"""Reproduce the pinned official source corpus and attribution files."""
import hashlib
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPOS = {
    'python': ('python/cpython', '40533a46d2dcef742cd56d6e4098da23c813a518', 'PSF-2.0', 'LICENSE'),
    'git': ('git/git', '566b6997dd4710b625c0882cf10a7443bf52d183', 'GPL-2.0-only', 'COPYING'),
    'pytorch': ('pytorch/pytorch', '6093194fa16ba5299080b3c32492b22392c02d8c', 'BSD-3-Clause', 'LICENSE'),
    'docker': ('docker/docs', '5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8', 'Apache-2.0', 'LICENSE'),
}
SOURCES = {
    'python': [('venv', 'Virtual environments', 'Doc/library/venv.rst'), ('installing', 'Installing Python modules', 'Doc/installing/index.rst'), ('ensurepip', 'Bootstrapping pip', 'Doc/library/ensurepip.rst'), ('sys-path', 'Python path initialization', 'Doc/library/sys_path_init.rst'), ('windows', 'Using Python on Windows', 'Doc/using/windows.rst'), ('cmdline', 'Python command line and environment', 'Doc/using/cmdline.rst')],
    'git': [('status', 'Git status', 'Documentation/git-status.adoc'), ('add', 'Git add', 'Documentation/git-add.adoc'), ('commit', 'Git commit', 'Documentation/git-commit.adoc'), ('branch', 'Git branch', 'Documentation/git-branch.adoc'), ('merge', 'Git merge', 'Documentation/git-merge.adoc'), ('push', 'Git push', 'Documentation/git-push.adoc')],
    'pytorch': [('cuda', 'CUDA semantics', 'docs/source/notes/cuda.md'), ('faq', 'PyTorch FAQ', 'docs/source/notes/faq.md'), ('amp', 'Automatic mixed precision examples', 'docs/source/notes/amp_examples.md'), ('multiprocessing', 'Multiprocessing best practices', 'docs/source/notes/multiprocessing.md'), ('autograd', 'Autograd mechanics', 'docs/source/notes/autograd.md'), ('numerical', 'Numerical accuracy', 'docs/source/notes/numerical_accuracy.md')],
    'docker': [('gpu', 'GPU containers', 'content/manuals/engine/containers/gpu.md'), ('resources', 'Resource constraints', 'content/manuals/engine/containers/resource_constraints.md'), ('restart', 'Start containers automatically', 'content/manuals/engine/containers/start-containers-automatically.md'), ('multiservice', 'Multi-service containers', 'content/manuals/engine/containers/multi-service_container.md'), ('filter', 'CLI filters', 'content/manuals/engine/cli/filter.md'), ('format', 'CLI formatting', 'content/manuals/engine/cli/formatting.md')],
}

def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'LabFix-AI-corpus'})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read()

def main():
    out = []
    for topic, (repo, rev, license_id, license_path) in REPOS.items():
        license_file = ROOT / 'knowledge' / 'LICENSES' / f'{topic}.txt'
        license_file.parent.mkdir(parents=True, exist_ok=True)
        license_file.write_bytes(fetch(f'https://raw.githubusercontent.com/{repo}/{rev}/{license_path}'))
        for key, title, path in SOURCES[topic]:
            data = fetch(f'https://raw.githubusercontent.com/{repo}/{rev}/{path}')
            local = f'knowledge/documents/{topic}-{key}{Path(path).suffix}'
            dest = ROOT / local
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            out.append(dict(id=f'{topic}-{key}', title=title, topic=topic, url=f'https://github.com/{repo}/blob/{rev}/{path}', revision=rev, license=license_id, license_path=f'knowledge/LICENSES/{topic}.txt', path=local, sha256=hashlib.sha256(data).hexdigest()))
    (ROOT / 'knowledge/manifest.json').write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8')
    print(f'Collected {len(out)} pinned documents')

if __name__ == '__main__':
    main()
