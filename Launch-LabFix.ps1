param(
    [ValidateSet('Vulkan', 'CPU')][string]$Runtime = 'Vulkan',
    [ValidateRange(1024, 65535)][int]$Port = 8501,
    [string]$Python,
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    if (-not $Python) { $Python = Join-Path $PSScriptRoot '.venv-labfix\Scripts\python.exe' }
    if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
        throw "Python environment missing at $Python. Create .venv-labfix using README.md or pass -Python with the prepared interpreter."
    }
    $env:HF_HUB_OFFLINE = '1'
    $env:OMP_NUM_THREADS = '6'
    $env:MKL_NUM_THREADS = '6'
    $env:LABFIX_BACKEND = 'qwen3'
    $env:LABFIX_PROMPT = 'reliability-v1'
    $env:LABFIX_EMBEDDING_DEVICE = 'cpu'
    $env:LABFIX_MAX_NEW_TOKENS = '256'
    if ($Runtime -eq 'CPU') {
        $env:LABFIX_GPU_LAYERS = '0'
        $env:LABFIX_LLAMA_DEVICE = 'none'
    } else {
        $env:LABFIX_GPU_LAYERS = '24'
        $env:LABFIX_LLAMA_DEVICE = 'Vulkan0'
    }
    & $Python -m labfix.preflight
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    if ($CheckOnly) { exit 0 }
    & $Python -m streamlit run app.py --server.address 127.0.0.1 --server.port $Port --server.headless true --server.fileWatcherType none
    exit $LASTEXITCODE
} catch {
    Write-Error -ErrorAction Continue $_.Exception.Message
    exit 1
} finally {
    Pop-Location
}
