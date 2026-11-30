from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EMBEDDING_MODEL = 'sentence-transformers/all-MiniLM-L6-v2'
GENERATION_MODEL = 'Qwen/Qwen2.5-1.5B-Instruct'
CHUNK_SIZE = 180
CHUNK_OVERLAP = 30
