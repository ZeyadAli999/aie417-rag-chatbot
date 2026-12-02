# LabFix AI

LabFix AI helps students troubleshoot Python environments, Git workflows, Docker containers, and PyTorch development using 24 pinned upstream documents. The React application runs locally with saved SQLite chats, inspectable sources, and an Evaluation page covering the historical runs and the final offline release.

For lightweight development on Python 3.12, install `requirements-dev.txt` and run `python -m pytest -q`. The suite needs no model weights or GPU. GitHub CI uses the same dependency file.

## Launch LabFix AI 2.0 on Windows

With the pinned models and the existing `.venv-labfix` environment prepared, install the web API dependencies once. Node.js 22.12 or later is required to build the web UI on the first launch.

```powershell
.\.venv-labfix\Scripts\python.exe -m pip install -r requirements-web-api.txt
powershell.exe -NoProfile -File .\Launch-LabFix-Web.ps1
```

The launcher opens [LabFix AI](http://127.0.0.1:8502/) and shows whether the model is ready. Use Ctrl+C to stop the API and model together. The launcher accepts `-CheckOnly`, `-Build`, `-NoBrowser`, and `-Port`. On a clean extraction, follow the one-time acquisition and build steps below.

The offline release uses Qwen3-4B Q4_K_M, llama.cpp b12868 with 24 Vulkan layers, a 2,048-token context, and CPU MiniLM embeddings. TASK-019 checks the identified Git command-scope failures and repeats the original 18 questions and six challenges in both modes. TASK-018 preserves the seven-question regression and its historical and fresh replays. Recorded outputs include wrong or incomplete answers with valid citations. [Final safety audit](docs/task019-safety-audit.md) · [TASK-018 results](docs/task018-offline-release.md) · [Instructor guide](docs/instructor-guide.md) · [AI assistance disclosure](docs/ai-assistance.md)

## How answers are produced

LabFix embeds 903 overlapping chunks with MiniLM. The web app searches using the routed query and, where useful, the user’s wording. It retrieves cosine candidates with explicit NumPy operations, reranks with weighted term coverage and source diversity, and selects up to five source chunks. The answer prompt retains relevant sections and fits them around the active conversation context. The baseline uses the same local model and routing without excerpts. The standalone Streamlit experiment retains plain NumPy cosine Top-K. [Architecture and verification boundaries](docs/architecture.md)

## Prepare a new Windows checkout once

Use 64-bit Python 3.12 and Node.js 22.12 or newer. These commands download dependencies, one embedding model, one local inference model, and the pinned Vulkan build. Use the prepared environment and built frontend for offline starts.

```powershell
py -3.12 -m venv .venv-labfix
.\.venv-labfix\Scripts\python.exe -m pip install -r requirements.txt -r requirements-web-api.txt -r requirements-dev.txt
.\.venv-labfix\Scripts\python.exe -m labfix.verify download --embedding-only
.\.venv-labfix\Scripts\python.exe -m labfix.acquire --runtime vulkan
powershell.exe -NoProfile -File .\Launch-LabFix-Web.ps1 -Build
```

The launcher reads the cached assets, binds to loopback, and runs one resident inference process. External links in the Sources drawer still require internet access. [Offline test and reproduction commands](docs/task018-offline-release.md)

## Run the Streamlit fallback

From the repository root, use this command if the environment and pinned models are already prepared:

```powershell
pwsh -NoProfile -File ./Launch-LabFix.ps1
```

Open [the local app](http://127.0.0.1:8501). Add `-CheckOnly` to check the environment without loading a model. Pass `-Runtime CPU` to use the separately installed CPU runtime, or `-Python C:\path\to\python.exe` to reuse a prepared compatible interpreter.

Use Python 3.12 with `requirements.txt` and `requirements-dev.txt`. Setup downloads an official llama.cpp binary archive and the exact 2.50 GB Qwen3 GGUF weight and verifies their SHA-256 hashes. The existing pinned MiniLM weights are also needed. Run only one generation process at a time.

```powershell
py -3.12 -m venv --system-site-packages .venv-labfix
.\.venv-labfix\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m labfix.verify download --embedding-only
python -m labfix.acquire --runtime vulkan
```

If you already have verified MiniLM weights, skip the embedding download.

The historical Streamlit RTX 3050 run used the verified `Vulkan0` device, 24 offloaded layers, 2,048 context tokens, 256 output tokens, and CPU embeddings. Use `llama-server.exe --list-devices` to confirm the NVIDIA device name on your system. For CPU-only operation, acquire the CPU archive and set `LABFIX_GPU_LAYERS=0` and `LABFIX_LLAMA_DEVICE=none`. CPU-only is a different runtime profile.

```powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='6'
$env:MKL_NUM_THREADS='6'
$env:LABFIX_BACKEND='qwen3'
$env:LABFIX_PROMPT='reliability-v1'
$env:LABFIX_GPU_LAYERS='24'
$env:LABFIX_LLAMA_DEVICE='Vulkan0'
$env:LABFIX_MAX_NEW_TOKENS='256'
python -m streamlit run app.py --server.address 127.0.0.1 --server.fileWatcherType none
```

The Evaluation view lets you choose historical or final results and shows the regression set separately. To reproduce all three sets without replacing published results, stop the app first, then use the same environment and a new experiment ID.

```powershell
$run='task012-reproduction'
$out="evaluation/experiments/$run"
python -m labfix.evaluation --set all --include-regression --experiment $run --backend qwen3 --prompt-profile reliability-v1 --max-new-tokens 256 --runtime-report "$out/runtime.json"
python -m labfix.report --original "$out/results.json" --challenge "$out/challenge-results.json" --regression "$out/regression-results.json" --output-dir $out
```

## Reproduce the TASK-007 initial experiment

The initial reference used Python 3.12, PyTorch `2.11.0+cu128`, Transformers `5.8.0` and Streamlit `1.56.0` on Windows with an i7-12700H and 16 GB RAM. Its CPU smoke reached 8.88 GiB sampled process memory, including model load.

```powershell
py -3.12 -m venv --system-site-packages .venv-labfix
.\.venv-labfix\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-dev.txt
python -c "import torch, transformers, sentence_transformers, streamlit; print(torch.__version__, transformers.__version__, sentence_transformers.__version__, streamlit.__version__)"
python -m labfix.verify download
```

On a fresh machine with no compatible torch installation, create a regular Python 3.12 virtual environment. To select the CPU wheel explicitly, install `torch==2.11.0` first using `--index-url https://download.pytorch.org/whl/cpu`, then install the project requirements.

The selected configuration uses CPU embeddings and CPU float32 generation with six compute threads, Top-5 retrieval, and a 128-token output cap. Use the same commands to reproduce the comparison into a separate directory. The runner saves each finished pair, so rerunning with the same settings resumes from its checkpoint.

```powershell
$env:HF_HUB_OFFLINE='1'
$env:CUDA_VISIBLE_DEVICES='-1'
$env:OMP_NUM_THREADS='4'
$env:MKL_NUM_THREADS='4'
python -m labfix.verify index --output .cache/reproduction/index.json
$env:OMP_NUM_THREADS='6'
$env:MKL_NUM_THREADS='6'
python -m labfix.verify smoke --max-new-tokens 96 --output .cache/reproduction/smoke-cpu.json
python -m labfix.evaluation --set original --max-new-tokens 128 --output .cache/reproduction/original.json
python -m labfix.evaluation --set challenge --max-new-tokens 128 --output .cache/reproduction/challenge.json
python -m labfix.report --original .cache/reproduction/original.json --challenge .cache/reproduction/challenge.json --output-dir .cache/reproduction
```

The index command validates and reuses an existing cache. On another machine with sufficient GPU headroom, assess its FP16 memory and latency separately with `python -m labfix.verify smoke --generation-device cuda:0 --precision float16` after exposing CUDA in that terminal.

To run the Streamlit demo with the same generation settings:

```powershell
$env:LABFIX_EMBEDDING_DEVICE='cpu'
$env:LABFIX_BACKEND='qwen25'
$env:LABFIX_PROMPT='historical'
$env:LABFIX_GENERATION_DEVICE='cpu'
$env:LABFIX_GENERATION_PRECISION='float32'
$env:LABFIX_MAX_NEW_TOKENS='128'
python -m streamlit run app.py --server.address 127.0.0.1
```

The Evaluation view reads the published JSON files by default. Use `node scripts/check_ui.cjs` with an installed Edge browser and the Playwright Node module to rerun the desktop checks against the live app. Set `LABFIX_PLAYWRIGHT_MODULE` to the module's directory if it is installed outside the project and `LABFIX_APP_URL` if the server is on another local port.

See the [runtime report](docs/runtime.md), [architecture and model revisions](docs/architecture.md), and [review protocol](evaluation/README.md).
