import time
from .documents import load_documents
from .chunking import chunk_documents
from .embeddings import Embeddings, cached_vectors
from .generation import Generator, build_messages, validate_citations
from .retrieval import top_k
from .config import ROOT, CHUNK_SIZE, CHUNK_OVERLAP

class Pipeline:
    def __init__(self, device='cpu', revision=None):
        self.docs = load_documents()
        self.embed = Embeddings(device, revision)
        self.chunks = chunk_documents(self.docs, self.embed.tokenizer, CHUNK_SIZE, CHUNK_OVERLAP)
        if not self.chunks:
            raise ValueError('Index is empty')
        self.vectors = cached_vectors(self.embed, self.docs, self.chunks, CHUNK_SIZE, CHUNK_OVERLAP, ROOT / '.cache')
        self.generator = Generator(device)
    def answer(self, question, rag=True, k=5):
        start = time.perf_counter()
        evidence = top_k(self.embed.encode([question])[0], self.vectors, self.chunks, k) if rag else []
        retrieval = time.perf_counter() - start if rag else 0.0
        start = time.perf_counter()
        answer = self.generator.generate(build_messages(question, evidence if rag else None))
        generation = time.perf_counter() - start
        return {'answer': answer, 'evidence': evidence, 'citations': validate_citations(answer, evidence) if rag else None, 'retrieval_seconds': retrieval, 'generation_seconds': generation}
