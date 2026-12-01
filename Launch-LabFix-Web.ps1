param(
    [ValidateRange(1024, 65535)][int]$Port = 8502,
    [string]$Python,
    [switch]$Build,
    [switch]$CheckOnly,
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
$browserJob = $null
try {
    if (-not $Python) { $Python = Join-Path $PSScriptRoot '.venv-labfix\Scripts\python.exe' }
    if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
        throw 'The existing Python environment is missing. Follow the setup in README.md.'
    }
    $Python = (Resolve-Path -LiteralPath $Python).Path
    $env:HF_HUB_OFFLINE = '1'
    $env:OMP_NUM_THREADS = '6'
    $env:MKL_NUM_THREADS = '6'
    $env:LABFIX_EMBEDDING_DEVICE = 'cpu'
    $env:LABFIX_GPU_LAYERS = '24'
    $env:LABFIX_LLAMA_DEVICE = 'Vulkan0'

    & $Python -c 'import fastapi, uvicorn, pydantic, httpx'
    if ($LASTEXITCODE -ne 0) { throw 'Install the web API dependencies with .venv-labfix\Scripts\python.exe -m pip install -r requirements-web.txt.' }
    & $Python -m labfix.preflight
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    if ($Build -or -not (Test-Path -LiteralPath 'web\dist\index.html' -PathType Leaf)) {
        if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
            throw 'Node.js 22.12 or later and npm are required for the frontend build.'
        }
        Push-Location -LiteralPath (Join-Path $PSScriptRoot 'web')
        try {
            & npm.cmd ci --no-audit --no-fund
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
            & npm.cmd run build
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        } finally { Pop-Location }
    }
    if ($CheckOnly) { exit 0 }

    $url = "http://127.0.0.1:$Port/"
    $testSocket = New-Object Net.Sockets.TcpClient
    try {
        $testSocket.Connect('127.0.0.1', $Port)
        throw "Port $Port is already in use. Close the existing instance or choose another port."
    } catch [Net.Sockets.SocketException] {
        if ($_.Exception.SocketErrorCode -ne [Net.Sockets.SocketError]::ConnectionRefused) { throw }
    } finally { $testSocket.Dispose() }

    if (-not $NoBrowser) {
        $browserJob = Start-Job -ArgumentList $url -ScriptBlock {
            param($base)
            $deadline = [DateTime]::UtcNow.AddSeconds(45)
            do {
                try {
                    $status = Invoke-RestMethod -Uri ($base + 'api/readiness') -TimeoutSec 2
                    if ($status.status -in @('starting', 'ready', 'error')) {
                        Start-Process $base
                        return
                    }
                } catch {}
                Start-Sleep -Milliseconds 300
            } while ([DateTime]::UtcNow -lt $deadline)
        }
    }
    Write-Host "LabFix AI at $url. The browser reports model readiness. Press Ctrl+C to shut down."
    & $Python -m uvicorn labfix.web_api:app --host 127.0.0.1 --port $Port --workers 1 --no-access-log
    exit $LASTEXITCODE
} catch {
    Write-Error -ErrorAction Continue $_.Exception.Message
    exit 1
} finally {
    if ($browserJob) { Remove-Job -Job $browserJob -Force -ErrorAction SilentlyContinue }
    Pop-Location
}
