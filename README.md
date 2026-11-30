# LabFix AI

LabFix AI answers development troubleshooting questions using official Python, Git, PyTorch, and Docker documentation. The Streamlit app shows the retrieved evidence alongside the answer and can compare it with a response from the same model without retrieval.

For lightweight development on Python 3.12, install `requirements-dev.txt` and run `python -m pytest -q`. The suite needs no model weights or GPU. GitHub CI uses the same dependency file.

## Real model setup

Run the following in PowerShell after the separate MTP experiment is confirmed complete. On the reviewed Windows machine, the host Python has PyTorch `2.11.0+cu128`, which satisfies the project’s `torch==2.11.0` pin. A virtual environment with system site packages can reuse that build.

```powershell
cd C:\Users\zezos\Documents\selectedtopics\rag-chatbot
py -3.12 -m venv --system-site-packages .venv-labfix
.\.venv-labfix\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-dev.txt
python -c "import torch, transformers, sentence_transformers, streamlit; print(torch.__version__, transformers.__version__, sentence_transformers.__version__, streamlit.__version__)"
python -m labfix.verify download
python -m labfix.verify index
python -m labfix.verify smoke --output .cache/smoke-cpu.json
```

On a fresh machine with no compatible torch installation, create a regular Python 3.12 virtual environment. To select the CPU wheel explicitly, install `torch==2.11.0` first using `--index-url https://download.pytorch.org/whl/cpu`, then install the project requirements.

CPU embeddings and CPU float32 generation are the initial reference configuration. If the GPU is available after MTP and has room for the candidate, compare it with `python -m labfix.verify smoke --generation-device cuda:0 --precision float16 --output .cache/smoke-cuda.json`. Review the raw responses as well as the process RSS, GPU allocator peaks and latency before selecting a runtime. The smoke samples RSS every 50 ms, so the observed peak can miss brief spikes.

Use the selected device and precision consistently in both benchmarks and the app. The commands below use the CPU reference settings.

```powershell
python -m labfix.evaluation --set original --generation-device cpu --precision float32
python -m labfix.evaluation --set challenge --generation-device cpu --precision float32
python -m streamlit run app.py
```

The app accepts `LABFIX_EMBEDDING_DEVICE`, `LABFIX_GENERATION_DEVICE`, and `LABFIX_GENERATION_PRECISION`. After real inference, verify the three views on desktop and capture sanitized screenshots for the PR. See [architecture and model revisions](docs/architecture.md) and the [review protocol](evaluation/README.md).
