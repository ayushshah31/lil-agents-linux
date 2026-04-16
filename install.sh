#!/bin/bash
set -e

# ─── lil-agents-linux installer ───
# Installs system deps, generates sprites, creates desktop entries, and sets up autostart.

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ICON_PATH="$APP_DIR/assets/icons/lil-agents.png"
LAUNCHER="$APP_DIR/lil-agents.sh"
DESKTOP_FILE_NAME="lil-agents.desktop"

echo "╔══════════════════════════════════════╗"
echo "║     lil-agents-linux installer       ║"
echo "╚══════════════════════════════════════╝"
echo ""

# ── 1. System dependencies ──
echo "▸ Installing system dependencies..."
if command -v apt &>/dev/null; then
    sudo apt install -y python3-gi python3-gi-cairo gir1.2-gtk-4.0 libcairo2-dev \
        xdotool x11-utils x11-xserver-utils 2>/dev/null
elif command -v dnf &>/dev/null; then
    sudo dnf install -y python3-gobject python3-cairo gtk4 cairo-devel \
        xdotool xorg-x11-utils xrandr 2>/dev/null
elif command -v pacman &>/dev/null; then
    sudo pacman -S --noconfirm python-gobject python-cairo gtk4 cairo \
        xdotool xorg-xprop xorg-xrandr 2>/dev/null
else
    echo "  ⚠ Could not detect package manager. Install these manually:"
    echo "    python3-gi, python3-gi-cairo, gtk4, libcairo2-dev, xdotool, xprop, xrandr"
fi
echo ""

# ── 2. Generate pixel art sprites ──
echo "▸ Generating pixel art sprites..."
/usr/bin/python3 "$APP_DIR/scripts/gen_pixel_sprites.py"
echo ""

# ── 3. Make launcher executable ──
chmod +x "$LAUNCHER"

# ── 4. Create .desktop file ──
echo "▸ Creating desktop entries..."

DESKTOP_CONTENT="[Desktop Entry]
Name=Lil Agents
Comment=Animated AI desktop companions
Exec=$LAUNCHER
Icon=$ICON_PATH
Terminal=false
Type=Application
Categories=Utility;Development;
StartupNotify=false"

# App launcher
mkdir -p "$HOME/.local/share/applications"
echo "$DESKTOP_CONTENT" > "$HOME/.local/share/applications/$DESKTOP_FILE_NAME"

# Autostart on login
mkdir -p "$HOME/.config/autostart"
echo "$DESKTOP_CONTENT" > "$HOME/.config/autostart/$DESKTOP_FILE_NAME"

# Desktop shortcut (if ~/Desktop exists)
if [ -d "$HOME/Desktop" ]; then
    echo "$DESKTOP_CONTENT" > "$HOME/Desktop/$DESKTOP_FILE_NAME"
    chmod +x "$HOME/Desktop/$DESKTOP_FILE_NAME"  # some DEs need this
fi

echo ""

# ── 5. .env check ──
if [ ! -f "$APP_DIR/.env" ]; then
    echo "▸ Creating .env template..."
    cat > "$APP_DIR/.env" <<'ENVEOF'
# Add your API keys here
ANTHROPIC_API_KEY=
GEMINI_API_KEY=
ENVEOF
    echo "  ⚠ Edit $APP_DIR/.env and add your API keys"
    echo ""
fi

echo "╔══════════════════════════════════════╗"
echo "║          ✓ Install complete!         ║"
echo "╠══════════════════════════════════════╣"
echo "║                                      ║"
echo "║  Next steps:                         ║"
echo "║  1. Add API keys to .env             ║"
echo "║  2. Run: ./lil-agents.sh             ║"
echo "║     Or find 'Lil Agents' in apps     ║"
echo "║                                      ║"
echo "║  It will autostart on next login.    ║"
echo "╚══════════════════════════════════════╝"
