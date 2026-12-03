# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for OsintFsocietyHunter (Windows, Linux, macOS)."""

import os

from PyInstaller.utils.hooks import collect_submodules, copy_metadata

ROOT = os.path.abspath(".")

hiddenimports = []
for package in ("uvicorn", "dns", "phonenumbers", "pypdf", "keyring", "app", "networkx", "cryptography"):
    try:
        hiddenimports += collect_submodules(package)
    except Exception:
        pass
hiddenimports += [
    "keyring.backends.Windows",
    "keyring.backends.SecretService",
    "keyring.backends.macOS",
    "keyring.backends.fail",
    "keyring.backends.null",
]

datas = [
    (os.path.join(ROOT, "web"), "web"),
    (os.path.join(ROOT, "app", "resources"), "app/resources"),
]
try:
    datas += copy_metadata("keyring")
except Exception:
    pass

icon = os.path.join(ROOT, "build", "osintfsocietyhunter.ico")
if not os.path.exists(icon):
    icon = None

a = Analysis(
    [os.path.join(ROOT, "osintfsocietyhunter.py")],
    pathex=[ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "pandas", "scipy"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="OsintFsocietyHunter",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon,
)
