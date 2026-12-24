# Run from the project folder: pyinstaller --noconfirm packaging/app.spec
import re
import sys
from pathlib import Path

root = Path(SPECPATH).parent
mac = sys.platform == "darwin"
version = re.search(r'__version__ = "([\d.]+)"', (root / "src/petapp/__init__.py").read_text())[1]
# Python's own build record. It names the home folder of whoever builds the app, and nothing here needs it.
record = "_sysconfigdata__darwin_darwin"
icon = str(root / "packaging" / ("AnyPets.icns" if mac else "AnyPets.ico"))
a = Analysis(
    [str(root / "packaging/start.py")],
    pathex=[str(root / "src")],
    datas=[(str(root / "src/petapp/resources"), "resources"), (str(root / "licences"), "licences"), (str(root / "LICENSE"), "licences")],
    excludes=["tkinter", record, "PySide6.QtQml", "PySide6.QtQuick", "petapp.platform.windows" if mac else "petapp.platform.macos"],
)
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="AnyPets", console=False, upx=False, icon=icon)
# The `pet` command. It shares the app's files, and needs no window code.
b = Analysis([str(root / "packaging/pet.py")], pathex=[str(root / "src")], excludes=["tkinter", record, "PySide6"])
command = EXE(PYZ(b.pure), b.scripts, exclude_binaries=True, name="pet", console=True, upx=False, icon=icon)
files = COLLECT(exe, command, b.binaries, b.datas, a.binaries, a.datas, name="AnyPets", upx=False)
if mac:
    ID = "io.github.delta96040.anypets"            # never change this: "Open at login" depends on it
    app = BUNDLE(files, name="AnyPets.app", icon=icon, version=version, bundle_identifier=ID, info_plist={
        "CFBundleVersion": version, "LSUIElement": True, "LSMinimumSystemVersion": "14.0", "NSHighResolutionCapable": True,
        "CFBundleDocumentTypes": [{"CFBundleTypeName": "AnyPets pet", "CFBundleTypeRole": "Viewer", "LSHandlerRank": "Owner",
                                   "LSItemContentTypes": [ID + ".petpack"]}],
        "UTExportedTypeDeclarations": [{"UTTypeIdentifier": ID + ".petpack", "UTTypeDescription": "AnyPets pet",
                                        "UTTypeConformsTo": ["public.data"],
                                        "UTTypeTagSpecification": {"public.filename-extension": ["petpack"]}}]})
