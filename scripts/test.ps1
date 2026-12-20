Set-Location (Split-Path $PSScriptRoot -Parent)
if (Test-Path '.\.venv\Scripts\python.exe') {
    .\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
} else {
    python -m pytest -q -p no:cacheprovider
}
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Push-Location frontend
try { npm run build } finally { Pop-Location }
exit $LASTEXITCODE
