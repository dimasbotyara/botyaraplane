# Build from the repository root:
#   pyinstaller --clean packaging/botyaraplane.spec
# The asset directory is bundled beside the package so botyaraplane.paths works
# both in a normal wheel installation and in PyInstaller's _MEIPASS directory.
from pathlib import Path

ROOT = Path.cwd().resolve()

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        (str(ROOT / "assets"), "assets"),
        (str(ROOT / "LICENSE"), "."),
        (str(ROOT / "README.md"), "."),
    ],
    hiddenimports=[],
    hookspaths=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="botyaraplane",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_mode=False,
)
