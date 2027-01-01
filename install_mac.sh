#!/bin/bash
# Installs Orin on macOS: Python environment in .venv and Orin.app in ~/Applications.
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

app="$HOME/Applications/Orin.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"

set_dir="$(mktemp -d)/orin.iconset"; mkdir -p "$set_dir"
for s in 16 32 128 256; do
  sips -z $s $s "$root/static/icon.png" --out "$set_dir/icon_${s}x${s}.png" >/dev/null
done
iconutil -c icns "$set_dir" -o "$app/Contents/Resources/orin.icns" || echo "No icon (iconutil failed), continuing"

cat > "$app/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Orin</string>
  <key>CFBundleDisplayName</key><string>Orin</string>
  <key>CFBundleIdentifier</key><string>desktop.orin</string>
  <key>CFBundleExecutable</key><string>orin</string>
  <key>CFBundleIconFile</key><string>orin</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict></plist>
PLIST

# apps opened from Finder get a bare PATH: add Homebrew so MCP servers find npx / uvx
{
  echo '#!/bin/bash'
  echo 'export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"'
  printf 'root=%q\n' "$root"
  echo 'cd "$root" && mkdir -p data'
  echo 'exec "$root/.venv/bin/python" "$root/main.py" "$@" >> "$root/data/localmind.log" 2>&1'
} > "$app/Contents/MacOS/orin"
chmod +x "$app/Contents/MacOS/orin"
touch "$app"
echo "Done: $app"
echo "Open it from Launchpad or Spotlight; to keep it in the Dock: right-click the icon -> Options -> Keep in Dock."
