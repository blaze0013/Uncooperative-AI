Set-Location (Split-Path $PSScriptRoot -Parent)
python -m uvicorn app.main:app --app-dir backend --reload --port 8000
