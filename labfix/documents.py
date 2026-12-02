import hashlib
import json
from pathlib import Path
from .config import ROOT
from .normalization import normalize

def load_documents(root=ROOT):
    root = Path(root).resolve()
    manifest = json.loads((root / 'knowledge/manifest.json').read_text(encoding='utf-8'))
    seen, result = set(), []
    for meta in manifest:
        if meta['id'] in seen:
            raise ValueError('Duplicate document ID')
        seen.add(meta['id'])
        path = (root / meta['path']).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Invalid document path')
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != meta['sha256']:
            raise ValueError(f"Hash mismatch: {meta['id']}")
        result.append((meta, normalize(data.decode('utf-8'), meta['path'])))
    return result
