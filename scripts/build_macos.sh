#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"
VENV="${VENV:-.venv-build}"

if [ ! -d "$VENV" ]; then
  "$PYTHON" -m venv "$VENV"
fi
# shellcheck disable=SC1091
source "$VENV/bin/activate"
python -m pip install --upgrade pip >/dev/null
python -m pip install -r requirements.txt pyinstaller
python tools/make_icon.py
python -m PyInstaller --noconfirm --clean osintfsocietyhunter.spec
printf '\nListo: dist/OsintFsocietyHunter.app (o binario equivalente)\n'
printf 'Datos: ~/Library/Application Support/OsintFsocietyHunter/data si data/ no es escribible.\n'
