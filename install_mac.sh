#!/bin/bash
# Installs Efia on macOS: Python environment in .venv and Efia.app in ~/Applications.
# Run again after moving the folder or updating requirements.txt.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
venv="$root/.venv"

py=""
for c in python3.14 python3.13 python3.12 python3.11 python3; do
  for p in "$(command -v "$c" || true)" "/opt/homebrew/bin/$c" "/usr/local/bin/$c"; do
    if [ -x "$p" ] && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then py="$p"; break 2; fi
  done
done
if [ -z "$py" ]; then
  brew="$(command -v brew || ls /opt/homebrew/bin/brew /usr/local/bin/brew 2>/dev/null | head -1 || true)"
  if [ -n "$brew" ]; then
    read -r -p "Python 3.11+ is not installed. Install it with Homebrew now? [Y/n] " a
    case "$a" in [Nn]*) exit 1;; esac
    "$brew" install python@3.13
    py="$("$brew" --prefix)/bin/python3.13"
  else
    echo "Python 3.11+ is needed. Opening python.org: install it and run this script again."
    open "https://www.python.org/downloads/"; exit 1
  fi
fi

[ -x "$venv/bin/python" ] || "$py" -m venv "$venv"
echo "Installing dependencies into $venv ..."
"$venv/bin/python" -m pip install -q -r "$root/requirements.txt"

app="$HOME/Applications/Efia.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"

set_dir="$(mktemp -d)/efia.iconset"; mkdir -p "$set_dir"
for s in 16 32 128 256; do
  sips -z $s $s "$root/static/icon.png" --out "$set_dir/icon_${s}x${s}.png" >/dev/null
done
iconutil -c icns "$set_dir" -o "$app/Contents/Resources/efia.icns" || echo "No icon (iconutil failed), continuing"

cat > "$app/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Efia</string>
  <key>CFBundleDisplayName</key><string>Efia</string>
  <key>CFBundleIdentifier</key><string>desktop.efia</string>
  <key>CFBundleExecutable</key><string>launcher</string>
  <key>CFBundleIconFile</key><string>efia</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>$(cat "$root/VERSION")</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict></plist>
PLIST

# macOS names a program after the bundle its binary lies in. Python's own binary lies in Python.app, so the Dock would
# say "Python": run a copy of that binary from inside Efia.app. __PYVENV_LAUNCHER__ tells it which environment to use.
rm -f "$app/Contents/MacOS/"*
bin="$("$venv/bin/python" -c 'import os, sys; p = os.path.join(sys.base_exec_prefix, "Resources/Python.app/Contents/MacOS/Python"); print(p if os.path.exists(p) else os.path.realpath(sys.executable))')"
tmp="$(mktemp -d)/Efia"
cp "$bin" "$tmp" && chmod 755 "$tmp"
codesign --force --sign - "$tmp" 2>/dev/null || true
cp "$tmp" "$app/Contents/MacOS/Efia"
if ! __PYVENV_LAUNCHER__="$venv/bin/python" "$app/Contents/MacOS/Efia" -c 'import webview, fastapi' 2>/dev/null; then
  rm -f "$app/Contents/MacOS/Efia"
  echo "Note: this Python cannot run from inside Efia.app, so the Dock may show it as Python."
  echo "Python from python.org or Homebrew does not have this problem: install it, delete .venv and run this script again."
fi

# apps opened from Finder get a bare PATH: add Homebrew so MCP servers find npx / uvx
{
  echo '#!/bin/bash'
  echo 'export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"'
  printf 'root=%q\n' "$root"
  echo 'cd "$root" && mkdir -p data'
  echo 'py="$(dirname "$0")/Efia"'
  echo 'if [ -x "$py" ]; then export __PYVENV_LAUNCHER__="$root/.venv/bin/python"; else py="$root/.venv/bin/python"; fi'
  echo 'exec "$py" "$root/main.py" "$@" >> "$root/data/localmind.log" 2>&1'
} > "$app/Contents/MacOS/launcher"
chmod +x "$app/Contents/MacOS/launcher"
touch "$app"
# make the system read the new name and icon now, not after the next login
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$app" 2>/dev/null || true
# the app used to be called Orin: remove that bundle if it starts this same folder
old="$HOME/Applications/Orin.app"
if grep -qF "$(printf 'root=%q' "$root")" "$old/Contents/MacOS/orin" 2>/dev/null; then rm -rf "$old"; fi
echo "Done: $app"
echo "Open it from Launchpad or Spotlight; to keep it in the Dock: right-click the icon -> Options -> Keep in Dock."
