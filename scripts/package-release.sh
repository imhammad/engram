#!/bin/zsh
# Build the unsigned (ad-hoc signed) Engram.app and a plain .dmg for GitHub Releases.
#
#   scripts/build-sidecar.sh          # first, if the engine changed
#   scripts/package-release.sh
#
# Tauri's own dmg step lays out the window by scripting Finder, which needs
# an Automation permission. This makes a plain dmg with hdiutil instead: the
# app and a link to Applications. Output: dist/Engram_<version>_aarch64.dmg
# and its SHA-256, plus install-models.sh to upload next to it.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.cargo/bin:$PATH"

version=$(python3 -c "import json;print(json.load(open('app/src-tauri/tauri.conf.json'))['version'])")
(cd app && npm run tauri build)

app="app/src-tauri/target/release/bundle/macos/Engram.app"
codesign --verify --deep --strict "$app"
mkdir -p dist
stage=$(mktemp -d)
cp -R "$app" "$stage/"
ln -s /Applications "$stage/Applications"
dmg="dist/Engram_${version}_aarch64.dmg"
rm -f "$dmg"
hdiutil create -volname "Engram" -srcfolder "$stage" -fs HFS+ -format UDZO -ov "$dmg" >/dev/null
rm -rf "$stage"
cp scripts/install-models.sh dist/install-models.sh
(cd dist && shasum -a 256 "$(basename "$dmg")" install-models.sh > SHA256SUMS.txt)
echo "Built $dmg ($(du -h "$dmg" | cut -f1))"
cat dist/SHA256SUMS.txt
