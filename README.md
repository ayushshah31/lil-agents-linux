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

## Quick Start

### 1. Install AI CLIs

Install the CLI tools you want to use:

```bash
# Claude Code
npm install -g @anthropic-ai/claude-code

# Gemini CLI
npm install -g @google/gemini-cli
```

### 2. Clone and Install

```bash
git clone https://github.com/ayushshah31/lil-agents-linux.git
cd lil-agents-linux
./install.sh
```

The install script will:
- Install system dependencies (GTK4, PyGObject, Cairo, xdotool, etc.)
- Generate pixel art sprites
- Create a desktop app entry in your application menu
- Set up autostart on login
- Add a shortcut to your desktop
- Create a `.env` template for your API keys

### 3. Add API Keys

Edit the `.env` file in the project folder:

```bash
nano .env
```

```
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=...
```

### 4. Launch

```bash
# Run from terminal
./lil-agents.sh

# Or find "Lil Agents" in your GNOME application menu
```

It will autostart on every login going forward.

## Usage

| Action | What happens |
|--------|-------------|
| **Left-click goose** | Opens Claude Code CLI in a terminal |
| **Left-click crystal** | Opens Gemini CLI in a terminal |
| **Right-click overlay** | Settings menu — toggle characters, change themes, quit |

Characters walk back and forth across the middle 25–75% of your screen with smooth acceleration/deceleration.

## Closing the App

- **Right-click → Quit** from the overlay menu
- Or from any terminal: `pkill -f lil_agents.app`

## Uninstall

```bash
rm ~/.local/share/applications/lil-agents.desktop
rm ~/.config/autostart/lil-agents.desktop
rm ~/Desktop/lil-agents.desktop
rm -rf /path/to/lil-agents-linux
```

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
├── install.sh              # One-step installer
├── lil-agents.sh           # Launcher script
└── .env                    # API keys (gitignored)
```

## Credits

- Inspired by [lil-agents](https://github.com/ryanstephen/lil-agents) by Ryan Stephen
- Built with Python, GTK4, and Cairo

## Author

Ayush Shah <shahayush934@gmail.com>
