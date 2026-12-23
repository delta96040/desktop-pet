# Run from the project folder: pyinstaller --noconfirm packaging/app.spec
import sys
from pathlib import Path

root = Path(SPECPATH).parent
mac = sys.platform == "darwin"
a = Analysis(
    [str(root / "packaging/start.py")],
    pathex=[str(root / "src")],
    datas=[(str(root / "src/petapp/resources"), "resources")],
    excludes=["tkinter", "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "petapp.platform.windows" if mac else "petapp.platform.macos"],
)
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="DesktopPet", console=False, upx=False)
files = COLLECT(exe, a.binaries, a.datas, name="DesktopPet", upx=False)
if mac:
    app = BUNDLE(files, name="DesktopPet.app", bundle_identifier="local.desktoppet.dev", info_plist={
        "LSUIElement": True, "LSMinimumSystemVersion": "14.0", "NSHighResolutionCapable": True,
        "CFBundleShortVersionString": "0.1.0"})
