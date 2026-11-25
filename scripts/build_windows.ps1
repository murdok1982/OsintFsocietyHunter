$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not (Test-Path ".venv-build")) {
    py -3 -m venv .venv-build
}
& ".venv-build\Scripts\python.exe" -m pip install --upgrade pip
& ".venv-build\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller
& ".venv-build\Scripts\python.exe" tools\make_icon.py
& ".venv-build\Scripts\python.exe" -m PyInstaller --noconfirm --clean osintfsocietyhunter.spec

Write-Host ""
Write-Host "Listo: dist\OsintFsocietyHunter.exe"
Write-Host "Datos: carpeta data\ junto al ejecutable (o OSINT_DATA_DIR)."
