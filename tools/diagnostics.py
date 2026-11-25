"""Diagnóstico local de OsintFsocietyHunter. No muestra claves ni contenido sensible."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _module(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def collect() -> dict:
    from app.config import APP_NAME, APP_TAGLINE, DATA_DIR, settings
    from app.db import db

    optional_tools = {tool: shutil.which(tool) for tool in ("exiftool", "tesseract", "tika", "amass", "subfinder", "ollama", "git")}
    db_path = Path(DATA_DIR) / "osint.db"
    counts = {}
    try:
        counts = db.table_counts()
    except Exception:  # noqa: BLE001
        counts = {"error": "no se pudo leer la base de datos"}
    return {
        "app": {"name": APP_NAME, "tagline": APP_TAGLINE, "version": _version()},
        "python": {"version": sys.version.split()[0], "executable": sys.executable, "frozen": bool(getattr(sys, "frozen", False))},
        "platform": {"system": platform.system(), "release": platform.release(), "machine": platform.machine()},
        "data": {
            "dir": str(DATA_DIR),
            "writable": os.access(DATA_DIR, os.W_OK),
            "db": str(db_path),
            "db_bytes": db_path.stat().st_size if db_path.exists() else 0,
            "schema": _schema(db),
            "fts5": bool(getattr(db, "fts_available", False)),
            "tables": counts,
        },
        "settings": {
            "storage_backend": settings.storage_backend,
            "ai_configured": bool(settings.get("ai_base_url") and settings.get("ai_model")),
            "api_keys_configured": sorted(k for k in settings._keys if settings.key(k)),
        },
        "dependencies": {
            name: _module(name)
            for name in ("fastapi", "uvicorn", "httpx", "dns", "phonenumbers", "PIL", "pypdf", "olefile", "keyring", "networkx")
        },
        "optional_tools": optional_tools,
        "port": int(os.environ.get("OSINT_PORT", "8787")),
    }


def _version() -> str:
    from app import __version__

    return __version__


def _schema(db) -> int:
    try:
        return db.schema_version()
    except Exception:  # noqa: BLE001
        return -1


def main() -> int:
    parser = argparse.ArgumentParser(description="Diagnóstico local de OsintFsocietyHunter (sin secretos)")
    parser.add_argument("--json", action="store_true", help="salida JSON")
    args = parser.parse_args()
    data = collect()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, default=str))
    else:
        print(f"{data['app']['name']} {data['app']['version']} — {data['app']['tagline']}")
        print(f"Python {data['python']['version']} · {data['platform']['system']} {data['platform']['machine']}")
        print(f"Datos: {data['data']['dir']} · schema v{data['data']['schema']} · FTS5={data['data']['fts5']}")
        print(f"Claves configuradas: {len(data['settings']['api_keys_configured'])} · IA: {data['settings']['ai_configured']}")
        print("Dependencias: " + ", ".join(f"{k}={'ok' if v else 'falta'}" for k, v in data["dependencies"].items()))
        print("Herramientas opcionales: " + ", ".join(f"{k}={'sí' if v else 'no'}" for k, v in data["optional_tools"].items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
