$tempDb = [System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), "inquisitor_e2e_" + [guid]::NewGuid().ToString("N") + ".db")
$env:E2E_DB_PATH = $tempDb
Push-Location frontend
try {
  npx playwright test
  exit $LASTEXITCODE
} finally {
  Pop-Location
  foreach ($suffix in @("", "-wal", "-shm")) {
    Remove-Item -Force "$tempDb$suffix" -ErrorAction SilentlyContinue
  }
}
