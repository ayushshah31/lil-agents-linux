# lil-agents-linux

Animated AI desktop companions for Linux (GNOME). Two characters walk across your screen and give you quick access to AI tools:

- **Goose** (blue) - Agentic coding assistant powered by Goose CLI
- **Gemini** (pink) - General AI chatbot powered by Gemini CLI

## Prerequisites

- Python 3.10+
- GTK4 (`libgtk-4-dev` or equivalent)
- PyGObject (`python3-gi`, `python3-gi-cairo`)
- pycairo (`pip install pycairo`)

### AI Backends

Install at least one:

- **Goose**: `curl -fsSL https://github.com/block/goose/releases/download/stable/download_cli.sh | bash`
- **Gemini**: `npm install -g @google/gemini-cli`

## Install

```bash
# System dependencies (Debian/Ubuntu)
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 libcairo2-dev

# Install the app
pip install -e .

# Generate placeholder sprites
python scripts/gen_placeholders.py
```

## Run

```bash
lil-agents
# or
python -m lil_agents.app
```

## Usage

- Click a character to open its chat
- Type messages and press Enter
- Slash commands: `/clear`, `/copy`, `/help`

## Themes

Switch via settings menu:
- **Peach** - Warm and friendly
- **Midnight** - Dark with orange accents
- **Cloud** - Clean and minimal
- **Moss** - Retro and earthy
