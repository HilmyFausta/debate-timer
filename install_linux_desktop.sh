#!/usr/bin/env bash
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
chmod +x "$SCRIPT_DIR/linux/debate_timer.py" "$SCRIPT_DIR/run_linux.sh"

DESKTOP_FILE="$HOME/.local/share/applications/debate-timer.desktop"
mkdir -p "$HOME/.local/share/applications"
cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Type=Application
Name=Debate Timer
Comment=Floating always-on-top timer for debate moderators and OBS
Exec=/usr/bin/python3 $SCRIPT_DIR/linux/debate_timer.py
Icon=preferences-system-time
Terminal=false
Categories=Utility;
StartupWMClass=debate-timer
EOF
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
echo "Shortcut terpasang di: $DESKTOP_FILE"
