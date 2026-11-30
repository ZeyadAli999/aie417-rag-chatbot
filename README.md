# LabFix AI

LabFix AI answers development troubleshooting questions using official Python, Git, PyTorch, and Docker documentation. The Streamlit app shows the retrieved evidence alongside the answer and can compare it with a response from the same model without retrieval.

For lightweight development on Python 3.12, install `requirements-dev.txt` and run `python -m pytest -q`. The suite needs no model weights or GPU. GitHub CI uses the same dependency file.

Both frozen benchmarks are complete with 48 saved responses. Hit@5 was 100% on the answerable cases in each set. Qwen omitted source IDs and often reported insufficient evidence even when retrieval found a labeled source. The automatic results and unscored review worksheet are available in the [runtime report](docs/runtime.md#completed-benchmarks).

## How answers are produced

LabFix normalizes the source markup and creates overlapping chunks with the MiniLM tokenizer. MiniLM embeds each chunk and the question into 384 dimensions. NumPy computes cosine similarity from the dot products and vector norms, then selects the highest-scoring chunks with stable tie ordering. The RAG mode sends the five highest-ranked chunks and the question to Qwen's chat template. Baseline mode sends the same question without the chunks, using the same Qwen revision, precision, device, and greedy decoding. The automatic checks measure retrieval and citation IDs. Correctness and claim support require review.

## Real model setup

The reference run used Python 3.12, PyTorch `2.11.0+cu128`, Transformers `5.8.0` and Streamlit `1.56.0` on Windows with an i7-12700H and 16 GB RAM. System site packages allowed the project environment to reuse PyTorch. The pinned model files total approximately 3.18 GB. The bounded CPU smoke reached 8.88 GiB of sampled process memory, including model load. Leave memory headroom and run one model process at a time on comparable hardware.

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
$env:LABFIX_GENERATION_DEVICE='cpu'
$env:LABFIX_GENERATION_PRECISION='float32'
$env:LABFIX_MAX_NEW_TOKENS='128'
python -m streamlit run app.py --server.address 127.0.0.1
```

The Evaluation view reads the published JSON files by default. Use `node scripts/check_ui.cjs` with an installed Edge browser and the Playwright Node module to rerun the desktop checks against the live app. Set `LABFIX_PLAYWRIGHT_MODULE` to the module's directory if it is installed outside the project and `LABFIX_APP_URL` if the server is on another local port.

See the [runtime report](docs/runtime.md), [architecture and model revisions](docs/architecture.md), and [review protocol](evaluation/README.md).
