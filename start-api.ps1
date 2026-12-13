$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "Project Python environment not found. Create it with: python -m venv .venv"
}

$previousPythonPath = $env:PYTHONPATH
$sourcePath = Join-Path $PSScriptRoot "src"
if ($previousPythonPath) {
    $env:PYTHONPATH = "$sourcePath;$previousPythonPath"
} else {
    $env:PYTHONPATH = $sourcePath
}

try {
    & $python -m uvicorn pulseiq.api.main:app --host 127.0.0.1 --port 8000
    if ($LASTEXITCODE -ne 0) {
        throw "PulseIQ API exited with code $LASTEXITCODE."
    }
} finally {
    $env:PYTHONPATH = $previousPythonPath
}
