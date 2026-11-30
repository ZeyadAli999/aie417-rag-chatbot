# LabFix AI

LabFix AI is a local, evidence-based assistant for development environment troubleshooting. It retrieves official documentation and compares grounded responses with a no-retrieval baseline. See [architecture](docs/architecture.md) and [evaluation](evaluation/README.md).

Python 3.10 or later is required. After the separate MTP training has finished, in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -c "from huggingface_hub import snapshot_download; snapshot_download('sentence-transformers/all-MiniLM-L6-v2'); snapshot_download('Qwen/Qwen2.5-1.5B-Instruct')"
streamlit run app.py
python -m labfix.evaluation --device cpu --output evaluation/results.json
```

Model downloads and the first index build can consume substantial resources. To reproduce the pinned corpus, run `python scripts/collect.py`; to run the lightweight suite, run `python -m pytest -q`. Set `LABFIX_DEVICE` and, if resolution fails, `LABFIX_EMBEDDING_REVISION` to the cached immutable model revision. Never interpret cosine similarity as a calibrated probability. Model quality and runtime have not yet been evaluated.
