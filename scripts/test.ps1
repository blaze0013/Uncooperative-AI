Set-Location (Split-Path $PSScriptRoot -Parent)
python -m pytest -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Push-Location frontend
try { npm run build } finally { Pop-Location }
exit $LASTEXITCODE
