#!/bin/sh
# Builds the app and puts it in dist/AnyPets-<version>.dmg. Mac only.
set -e
cd "$(dirname "$0")/.."
if pgrep -f "^[^ ]*dist/AnyPets.app/Contents/MacOS/AnyPets" >/dev/null; then echo "Quit AnyPets first."; exit 1; fi
version=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' src/petapp/__init__.py)
.venv/bin/pyinstaller --noconfirm --log-level ERROR packaging/app.spec
codesign --verify --deep --strict dist/AnyPets.app
.venv/bin/python packaging/check_private.py dist/AnyPets.app
stage=$(mktemp -d)
cp -R dist/AnyPets.app "$stage/"
ln -s /Applications "$stage/Applications"
cp docs/INSTALL.md "$stage/How to install.txt"
rm -f "dist/AnyPets-$version.dmg"
hdiutil create -quiet -volname AnyPets -srcfolder "$stage" -format UDZO -fs HFS+ "dist/AnyPets-$version.dmg"
rm -r "$stage"
ls -lh "dist/AnyPets-$version.dmg"
