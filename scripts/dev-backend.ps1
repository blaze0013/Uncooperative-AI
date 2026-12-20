Set-Location (Split-Path $PSScriptRoot -Parent)
if (Test-Path '.\.venv\Scripts\python.exe') {
    .\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --port 8000
} else {
    python -m uvicorn app.main:app --app-dir backend --reload --port 8000
}
