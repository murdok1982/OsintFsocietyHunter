#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

if [ ! -x ".venv/bin/python" ]; then
  echo "[OsintFsocietyHunter] Creando entorno virtual..."
  "$PYTHON" -m venv .venv
fi

echo "[OsintFsocietyHunter] Comprobando dependencias..."
.venv/bin/python -m pip install --disable-pip-version-check -q -r requirements.txt

echo "[OsintFsocietyHunter] Iniciando en http://127.0.0.1:${OSINT_PORT:-8787}"
exec .venv/bin/python -m app "$@"
