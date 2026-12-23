#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
APP_DIR="$HOME/.local/share/applications"

mkdir -p "$BIN_DIR" "$ICON_DIR" "$APP_DIR"

cat > "$BIN_DIR/keyforge" <<EOF
#!/usr/bin/env bash
exec python3 "$PROJECT_DIR/keyforge_cli.py" "\$@"
EOF
chmod +x "$BIN_DIR/keyforge"

cp "$PROJECT_DIR/assets/dev.keyforge.App.svg" "$ICON_DIR/dev.keyforge.App.svg"

cat > "$APP_DIR/keyforge.desktop" <<EOF
[Desktop Entry]
Name=KeyForge
Comment=Modify Fedora, Hyprland & Caelestia keyboard shortcuts
Exec=$BIN_DIR/keyforge
Icon=dev.keyforge.App
Terminal=false
Type=Application
Categories=Settings;System;Utility;
StartupNotify=true
EOF

echo "Installed KeyForge to $BIN_DIR/keyforge"
