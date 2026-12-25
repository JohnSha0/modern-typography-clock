#!/usr/bin/env bash
set -euo pipefail

SRC_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/modernclock-xfce"
AUTOSTART_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"

mkdir -p "$APP_DIR/fonts" "$AUTOSTART_DIR"
cp "$SRC_DIR/clock.py" "$SRC_DIR/run-clock.sh" "$APP_DIR/"
cp "$SRC_DIR/fonts/"* "$APP_DIR/fonts/"
chmod +x "$APP_DIR/clock.py" "$APP_DIR/run-clock.sh"

cat > "$AUTOSTART_DIR/modernclock-xfce.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Modern Clock — XFCE Edition
Comment=Desktop typography clock for XFCE
Exec=/bin/bash "$APP_DIR/run-clock.sh"
Terminal=false
OnlyShowIn=XFCE;
X-GNOME-Autostart-enabled=true
EOF

echo "Installed Modern Clock (XFCE Edition) to $APP_DIR"
echo "Autostart entry created at $AUTOSTART_DIR/modernclock-xfce.desktop"
