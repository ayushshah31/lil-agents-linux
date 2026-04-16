# lil-agents-linux

Animated AI desktop companions for Linux (GNOME), inspired by [lil-agents](https://github.com/ryanstephen/lil-agents) for macOS. Two pixel art characters walk above your dock, each launching a different AI tool on click.

- **Claude** (white goose) — Opens [Claude Code](https://docs.anthropic.com/en/docs/claude-code) CLI in a terminal for agentic coding
- **Gemini** (purple crystal) — Opens [Gemini CLI](https://github.com/google-gemini/gemini-cli) in a terminal for AI chat

![Python](https://img.shields.io/badge/python-3.10+-blue)
![GTK4](https://img.shields.io/badge/GTK-4.0-green)
![License](https://img.shields.io/badge/license-MIT-yellow)

## Features

- 🎮 Pixel art characters with walk animations (8-frame sprite sheets)
- 🖥️ Dual monitor support — characters appear on whichever screen your mouse is on
- 🔽 Sits behind app windows, visible on desktop above the dock
- 🖱️ Click a character to launch its AI CLI in your terminal emulator
- 📋 Right-click for settings menu (toggle characters, themes, quit)
- 🚀 Autostart on login — runs as a standalone desktop app
- 🎨 Multiple themes (Peach, Midnight, Cloud, Moss)

## Prerequisites

- Python 3.10+
- GTK4 with PyGObject
- X11 tools (`xdotool`, `xprop`, `xrandr`)
- A terminal emulator (auto-detects kitty, alacritty, wezterm, gnome-terminal, xterm)

### AI Backends

Install the CLI tools you want to use:

- **Claude Code**: `npm install -g @anthropic-ai/claude-code`
- **Gemini CLI**: `npm install -g @google/gemini-cli`

## Install

```bash
# System dependencies (Debian/Ubuntu)
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 libcairo2-dev xdotool x11-utils x11-xserver-utils

# Clone and install
git clone https://github.com/ayushshah31/lil-agents-linux.git
cd lil-agents-linux
pip install -e .

# Generate pixel art sprites
python scripts/gen_pixel_sprites.py
```

## Configuration

Create a `.env` file in the project root with your API keys:

```
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=...
```

## Run

```bash
# From terminal
python -m lil_agents.app

# Or use the launcher script (loads .env + nvm)
./lil-agents.sh
```

### Desktop App Setup

To install as a desktop app with autostart:

```bash
# Copy the .desktop file
cp lil-agents.desktop ~/.local/share/applications/
cp lil-agents.desktop ~/.config/autostart/
cp lil-agents.desktop ~/Desktop/

# Make sure the launcher is executable
chmod +x lil-agents.sh
```

## Usage

| Action | What happens |
|--------|-------------|
| **Left-click Claude** (goose) | Opens Claude Code CLI in a terminal |
| **Left-click Gemini** (crystal) | Opens Gemini CLI in a terminal |
| **Right-click anywhere on overlay** | Settings menu (toggle characters, themes, quit) |

Characters walk back and forth across the middle 25–75% of your screen with smooth acceleration/deceleration.

## Project Structure

```
lil-agents-linux/
├── src/lil_agents/
│   ├── app.py              # GTK4 Application entry point
│   ├── controller.py       # Central orchestration
│   ├── overlay_window.py   # Transparent overlay positioning
│   ├── overlay_canvas.py   # Cairo sprite rendering
│   ├── character.py        # Walk state machine
│   ├── terminal_launcher.py# Terminal emulator detection & launch
│   ├── shell_env.py        # PATH + nvm resolution
│   ├── tray.py             # Settings menu (GAction-based)
│   ├── config.py           # Persistent config
│   └── themes.py           # Theme definitions
├── assets/
│   ├── sprites/            # Pixel art walk frames
│   └── icons/              # App icon
├── scripts/
│   └── gen_pixel_sprites.py# Sprite generator
├── lil-agents.sh           # Launcher script
└── .env                    # API keys (gitignored)
```

## Closing the App

- **Right-click → Quit** from the overlay menu
- **`pkill -f lil_agents.app`** from any terminal

## Credits

- Inspired by [lil-agents](https://github.com/ryanstephen/lil-agents) by Ryan Stephen
- Built with Python, GTK4, and Cairo

## Author

Ayush Shah <shahayush934@gmail.com>
