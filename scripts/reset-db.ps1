param(
  [string]$Path = "inquisitor.db"
)

foreach ($suffix in @("", "-wal", "-shm")) {
  $target = "$Path$suffix"
  if (Test-Path $target) {
    Remove-Item -Force $target -ErrorAction SilentlyContinue
    if (Test-Path $target) {
      Write-Warning "Could not remove $target (stop any running backend server first)."
    } else {
      Write-Host "Removed $target"
    }
  }
}
Write-Host "Dev database reset complete."
