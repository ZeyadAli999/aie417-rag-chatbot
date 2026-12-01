import time
import json
from pathlib import Path
from threading import Lock
from .documents import load_documents
from .chunking import chunk_documents
from .embeddings import Embeddings, cached_vectors, fingerprint, read_cached_vectors
from .generation import Generator, PROMPT_BUILDERS, reported_insufficient_evidence, validate_citations
from .grounding import verify_answer
from .retrieval import top_k
from .storage import write_json
from .config import ROOT, CHUNK_SIZE, CHUNK_OVERLAP, EMBEDDING_REVISION, EMBEDDING_DIMENSIONS, MAX_NEW_TOKENS

CACHE_DIR = ROOT / '.cache'


def index_statistics(documents, cache_dir=CACHE_DIR):
    key = fingerprint(documents, EMBEDDING_REVISION, CHUNK_SIZE, CHUNK_OVERLAP)
    path = Path(cache_dir)
    try:
        stats = json.loads((path / 'index.json').read_text(encoding='utf-8'))
        if stats['fingerprint'] == key and stats['documents'] == len(documents) and read_cached_vectors(
            path / f'{key}.npz', key, (stats['chunks'], EMBEDDING_DIMENSIONS),
        ) is not None:
            return stats
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return None


class Index:
    def __init__(self, device='cpu'):
        started = time.perf_counter()
        self.documents = load_documents()
        self.embed = Embeddings(device)
        self.embedding_seconds = time.perf_counter() - started
        index_started = time.perf_counter()
        self.chunks = chunk_documents(
            self.documents, self.embed.tokenizer, CHUNK_SIZE, CHUNK_OVERLAP, max_length=self.embed.max_length,
        )
        key = fingerprint(self.documents, self.embed.revision, CHUNK_SIZE, CHUNK_OVERLAP)
        self.vectors = read_cached_vectors(CACHE_DIR / f'{key}.npz', key, (len(self.chunks), self.embed.dimensions))
        self.cache_hit = self.vectors is not None
        if not self.cache_hit:
            self.vectors = cached_vectors(self.embed, self.documents, self.chunks, CHUNK_SIZE, CHUNK_OVERLAP, CACHE_DIR)
        self.stats = {
            'documents': len(self.documents), 'chunks': len(self.chunks), 'dimensions': self.embed.dimensions,
            'fingerprint': key,
            'max_chunk_tokens': max(
                len(self.embed.tokenizer.encode(chunk['text'].strip(), add_special_tokens=True)) for chunk in self.chunks
            ),
        }
        write_json(CACHE_DIR / 'index.json', self.stats)
        self.load_seconds = time.perf_counter() - started
        self.index_seconds = time.perf_counter() - index_started

    def retrieve(self, question, k):
        limit = self.embed.max_length
        if len(self.embed.tokenizer.encode(question, add_special_tokens=True, verbose=False)) > limit:
            raise ValueError(f'Question exceeds the embedding limit of {limit} tokens. Shorten it and try again.')
        return top_k(self.embed.encode([question])[0], self.vectors, self.chunks, k)


class Pipeline:
    def __init__(self, embedding_device='cpu', generation_device='cpu', precision='float32',
                 max_new_tokens=MAX_NEW_TOKENS, backend='qwen25', prompt_profile='historical'):
        if backend not in {'qwen25', 'qwen3'} or prompt_profile not in PROMPT_BUILDERS:
            raise ValueError('Unknown generation backend or prompt profile.')
        if backend == 'qwen3' and embedding_device != 'cpu':
            raise ValueError('Qwen3 mode requires CPU embeddings.')
        self.embedding_device = embedding_device
        self.generation_device = generation_device
        self.precision = precision
        self.max_new_tokens = max_new_tokens
        self.backend = backend
        self.prompt_builder = PROMPT_BUILDERS[prompt_profile]
        self.verify = prompt_profile == 'reliability-v1'
        self.index = None
        self.generator = None
        self.initialization = Lock()

    def answer(self, question, rag=True, k=5):
        request_start = time.perf_counter()
        question = question.strip()
        if not question:
            raise ValueError('Enter a troubleshooting question.')
        if rag and self.index is None:
            with self.initialization:
                if self.index is None:
                    self.index = Index(self.embedding_device)
        start = time.perf_counter()
        evidence = self.index.retrieve(question, k) if rag else []
        retrieval = time.perf_counter() - start if rag else 0.0
        if self.generator is None:
            with self.initialization:
                if self.generator is None:
                    if self.backend == 'qwen3':
                        from .llamacpp import LlamaGenerator
                        self.generator = LlamaGenerator()
                    else:
                        self.generator = Generator(self.generation_device, self.precision)
        start = time.perf_counter()
        generated = self.generator.generate_result(self.prompt_builder(question, evidence if rag else None), self.max_new_tokens)
        generation = time.perf_counter() - start
        raw_answer = generated['answer']
        answer = raw_answer
        audit = {}
        if self.verify:
            verification_start = time.perf_counter()
            answer, decision = verify_answer(question, raw_answer, evidence, rag)
            audit = {
                'raw_answer': raw_answer, 'raw_citations': validate_citations(raw_answer, evidence) if rag else None,
                'raw_insufficient': reported_insufficient_evidence(raw_answer),
                'verification': decision, 'verification_seconds': time.perf_counter() - verification_start,
            }
        return {
            **generated, **audit, 'answer': answer, 'evidence': evidence,
            'citations': validate_citations(answer, evidence) if rag else None,
            'insufficient': reported_insufficient_evidence(answer),
            'retrieval_seconds': retrieval, 'generation_seconds': generation,
            'total_seconds': time.perf_counter() - request_start,
        }
