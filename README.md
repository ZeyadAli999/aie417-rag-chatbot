# LabFix AI

LabFix AI answers development troubleshooting questions using official Python, Git, PyTorch, and Docker documentation. The Streamlit app shows the retrieved evidence alongside the answer and can compare it with a response from the same model without retrieval.

For lightweight development on Python 3.12, install `requirements-dev.txt` and run `python -m pytest -q`. The suite needs no model weights or GPU. GitHub CI uses the same dependency file.

The TASK-007 initial experiment saved 48 responses. Hit@5 was 100% on answerable cases, but the smaller model omitted citations and often abstained even when retrieval found a labeled source. TASK-011 evaluates a stronger local model and keeps its outputs separate. See the [recovery report](docs/recovery.md), [initial runtime report](docs/runtime.md#completed-benchmarks), and [AI assistance disclosure](docs/ai-assistance.md).

## How answers are produced

LabFix normalizes the source markup and creates overlapping chunks with the MiniLM tokenizer. MiniLM embeds each chunk and question into 384 dimensions. NumPy computes cosine similarity from dot products and vector norms, then selects the highest-scoring chunks with stable tie ordering. RAG sends the five highest-ranked chunks and the question to Qwen's chat template. Baseline sends the same question without excerpts and uses the same model revision, runtime, sampling, and output budget. Citation syntax and source IDs are checked separately. Correctness and claim support require review.

## Run the TASK-011 recovery app

Use Python 3.12 with `requirements.txt` and `requirements-dev.txt`. Setup downloads an official llama.cpp binary archive and the exact 2.50 GB Qwen3 GGUF weight and verifies their SHA-256 hashes. The existing pinned MiniLM weights are also needed. Run only one generation process at a time.

```powershell
py -3.12 -m venv --system-site-packages .venv-labfix
.\.venv-labfix\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m labfix.verify download --embedding-only
python -m labfix.acquire --runtime vulkan
```

If you already have verified MiniLM weights, skip the embedding download.

The measured RTX 3050 run used the verified `Vulkan0` device, 24 offloaded layers, 2,048 context tokens, 256 output tokens, and CPU embeddings. Use `llama-server.exe --list-devices` to confirm the NVIDIA device name on your system. For CPU-only operation, acquire the CPU archive and set `LABFIX_GPU_LAYERS=0` and `LABFIX_LLAMA_DEVICE=none`. CPU-only is a different runtime profile.

```powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='6'
$env:MKL_NUM_THREADS='6'
$env:LABFIX_BACKEND='qwen3'
$env:LABFIX_PROMPT='numbered-v1'
$env:LABFIX_GPU_LAYERS='24'
$env:LABFIX_LLAMA_DEVICE='Vulkan0'
$env:LABFIX_MAX_NEW_TOKENS='256'
python -m streamlit run app.py --server.address 127.0.0.1 --server.fileWatcherType none
```

The Evaluation view has separate selectors for the experiment and question set. To reproduce both recovery sets without replacing the published results, use the same environment and a new experiment ID.

```powershell
$run='task011-reproduction'
$out="evaluation/experiments/$run"
python -m labfix.evaluation --set all --experiment $run --backend qwen3 --prompt-profile numbered-v1 --max-new-tokens 256 --runtime-report "$out/runtime.json"
python -m labfix.report --original "$out/results.json" --challenge "$out/challenge-results.json" --output-dir $out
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
