# Installation Guide

OsintFsocietyHunter — Advanced Intelligence Platform runs locally on Python 3.11+ and stores everything
in SQLite. There are no mandatory cloud services or paid APIs.

## 1. Requirements

| Component | Minimum | Notes |
|---|---|---|
| Python | 3.11 | Tested on 3.11–3.14 |
| RAM | 1 GB free | 2 GB recommended for large graphs |
| Disk | 300 MB | Plus case/evidence data |
| OS | Windows 10+, Linux, macOS | Local desktop use |
| Browser | Any modern browser | Chromium, Firefox, Safari |

Optional external tools (not bundled): ExifTool, Tesseract, Apache Tika, Amass, Subfinder, Ollama.
They are detected at runtime; the app works without them.

## 2. Windows

### Executable

```bat
build_exe.bat
dist\OsintFsocietyHunter.exe
```

The app opens `http://127.0.0.1:8787`. Data lives in `data\` next to the executable. If that folder
is read-only, the fallback is `%LOCALAPPDATA%\OsintFsocietyHunter\data`.

### From source

```bat
start.bat
```

Or manually:

```bat
py -3 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m app
```

## 3. Linux

```bash
git clone <your-repository> osintfsocietyhunter
cd osintfsocietyhunter
./start.sh
```

Manual:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app
```

Build a standalone binary:

```bash
bash scripts/build_linux.sh
./dist/OsintFsocietyHunter
```

If the system lacks a Secret Service (GNOME Keyring/KWallet), API keys fall back to a local file with
the current user's permissions. The app logs a warning; see [SECURITY.md](SECURITY.md).

## 4. macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app
```

Build:

```bash
bash scripts/build_macos.sh
```

Data fallback: `~/Library/Application Support/OsintFsocietyHunter/data`.

## 5. Configuration

Environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `OSINT_PORT` | `8787` | Local HTTP port |
| `OSINT_DATA_DIR` | `./data` or OS app-data fallback | Database, settings and backups |
| `OSINT_LOG_LEVEL` | `INFO` | Structured JSON log level |
| `OSINT_DISABLE_KEYRING` | unset | `1` disables keyring and uses DPAPI/file fallback |
| `OSINT_KEYRING_SERVICE` | `OsintFsocietyHunter` | Credential-store service name |

The server binds only to `127.0.0.1` and validates the `Host` header. Do not expose it to a network.

## 6. Optional tools

| Tool | Unlock |
|---|---|
| `exiftool` | Richer document/image metadata (the Python fallback uses Pillow/pypdf/olefile) |
| `tesseract` | OCR for images (not required by the current UI) |
| `amass` / `subfinder` | Additional subdomain discovery (crt.sh remains the built-in source) |
| `ollama` | Local AI agents (`ollama serve`) |

Install them with your OS package manager. Check detection with:

```bash
python tools/diagnostics.py
```

## 7. Clean-install validation

```bash
python3 -m venv /tmp/ofh-venv
/tmp/ofh-venv/bin/pip install -r requirements.txt
OSINT_DATA_DIR=/tmp/ofh-data /tmp/ofh-venv/bin/python -m compileall app
OSINT_DATA_DIR=/tmp/ofh-data /tmp/ofh-venv/bin/python -m app --no-browser
curl -s http://127.0.0.1:8787/api/health
```

Expected: `status: ok`, `schema: 3`, `fts: true`.

## 8. Update

- Source installs: `git pull`, then `pip install -r requirements.txt` and restart.
- Executables: replace the binary. The SQLite schema migrates automatically and preserves existing data.
- Backups: `POST /api/system/backup` or use **Settings → Diagnostics**; files go to `data/backups/`.

## 9. Uninstall

1. Stop the app.
2. Delete the executable/folder.
3. Optionally delete the data directory (`data/`, `%LOCALAPPDATA%\OsintFsocietyHunter`, or
   `~/Library/Application Support/OsintFsocietyHunter`).
4. Remove stored API keys from your OS credential store if desired.

No registry entries, services or background daemons are installed.
