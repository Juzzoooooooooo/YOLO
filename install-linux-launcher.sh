#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAUNCH_SCRIPT="$PROJECT_DIR/launch-linux-app.sh"
ICON_FILE="$PROJECT_DIR/assets/traffic-control-system.svg"
APPLICATIONS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"

if command -v xdg-user-dir >/dev/null 2>&1; then
    DESKTOP_DIR="$(xdg-user-dir DESKTOP)"
else
    DESKTOP_DIR="$HOME/Desktop"
fi

APPLICATION_ENTRY="$APPLICATIONS_DIR/traffic-control-system.desktop"
DESKTOP_ENTRY="$DESKTOP_DIR/traffic-control-system.desktop"

chmod +x "$LAUNCH_SCRIPT" "$PROJECT_DIR/install-linux-launcher.sh"
mkdir -p "$APPLICATIONS_DIR" "$DESKTOP_DIR"

write_desktop_entry() {
    local target_file="$1"

    cat > "$target_file" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Traffic Control System
Comment=Start the Raspberry Pi traffic-control dashboard
Exec="$LAUNCH_SCRIPT"
Icon=$ICON_FILE
Path=$PROJECT_DIR
Terminal=true
Categories=Development;Utility;
StartupNotify=true
EOF

    chmod +x "$target_file"
}

write_desktop_entry "$APPLICATION_ENTRY"
write_desktop_entry "$DESKTOP_ENTRY"

if command -v gio >/dev/null 2>&1; then
    gio set "$DESKTOP_ENTRY" metadata::trusted true >/dev/null 2>&1 || true
fi

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPLICATIONS_DIR" >/dev/null 2>&1 || true
fi

echo "Traffic Control System launcher installed."
echo "Desktop icon: $DESKTOP_ENTRY"
echo "Application menu entry: $APPLICATION_ENTRY"
echo ""
echo "Double-click the icon and choose 'Launch' or 'Allow Launching' if prompted."
