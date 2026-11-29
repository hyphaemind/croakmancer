# Run the studio CLI from the project virtual environment.
# Usage: scripts/studio.ps1 <command> [args]   e.g. scripts/studio.ps1 list
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root ".venv/Scripts/python.exe"
if (-not (Test-Path $py)) { Write-Error "Missing .venv - follow the setup in README.md first."; exit 1 }
& $py -m studio_cli @args
exit $LASTEXITCODE
