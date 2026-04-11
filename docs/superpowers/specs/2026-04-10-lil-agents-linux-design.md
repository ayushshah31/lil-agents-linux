# lil-agents-linux Design Spec

**Date**: 2026-04-10
**Status**: Draft
**Inspired by**: [ryanstephen/lil-agents](https://github.com/ryanstephen/lil-agents) (macOS)

## Overview

A Linux (GNOME) desktop companion app featuring two animated AI characters that walk along the screen edge. Each character serves a distinct purpose:

- **Goose character (Agent)**: Agentic coding assistant powered by [Goose CLI](https://github.com/block/goose). Handles file edits, shell commands, code search, and multi-step coding tasks.
- **Gemini character (Chat)**: General AI chatbot powered by Gemini CLI. For questions, brainstorming, writing, and conversation.

Clicking a character opens a themed chat popover. Both characters share the same UI framework but route to different CLI backends.

## Tech Stack

- **Language**: Python 3.10+
- **UI Framework**: GTK4 via PyGObject
- **Animation**: Cairo-based sprite sheet rendering on `Gtk.DrawingArea`
- **Overlay Windows**: `gtk4-layer-shell` for Wayland, standard window hints for X11
- **CLI Integration**: Python `subprocess` / `asyncio` for spawning and piping to CLI tools
- **Target Platform**: Linux with GNOME desktop (Wayland preferred, X11 supported)

## Project Structure

```
lil-agents-linux/
├── src/
│   ├── app.py                  # GTK4 Application entry point
│   ├── controller.py           # Coordinates characters, animation tick, screen geometry
│   ├── character.py            # Character class (sprite state, movement, popover)
│   ├── character_view.py       # Cairo DrawingArea for sprite rendering + hit detection
│   ├── sessions/
│   │   ├── base.py             # AgentSession abstract base class
│   │   ├── goose_session.py    # Goose CLI subprocess (agentic coding)
│   │   └── gemini_session.py   # Gemini CLI subprocess (chat)
│   ├── chat_view.py            # Chat popover UI — markdown, input, slash commands
│   ├── themes.py               # 4 themes as GTK4 CSS
│   └── shell_env.py            # PATH resolution, binary discovery
├── assets/
│   ├── sprites/
│   │   ├── goose/              # Agent character walk frames (PNG)
│   │   └── gemini/             # Chat character walk frames (PNG)
│   ├── sounds/                 # Completion sound effects
│   └── icons/                  # System tray icon
├── themes/                     # Per-theme GTK CSS files
├── pyproject.toml              # Project config, dependencies
└── docs/
```

## Architecture

### Core Flow

1. `app.py` starts a `Gtk.Application`, creates the `Controller`.
2. `Controller` creates two `Character` instances (Goose agent, Gemini chat).
3. Each `Character` owns a transparent overlay window containing a `CharacterView` (Cairo sprite renderer).
4. Characters walk along the bottom of the screen near the GNOME panel.
5. Clicking a character opens its `ChatView` popover window.
6. The popover routes user messages to the character's CLI subprocess and streams responses back.

### Dependencies

- `PyGObject` — GTK4, GLib, Gdk, Cairo bindings
- `gtk4-layer-shell` — reliable overlay positioning on Wayland
- `asyncio` / `subprocess` — CLI process management
- Python standard library for JSON parsing, file I/O, path resolution

## Character Animation System

### Sprite-Based Walking

- Each character has a sprite sheet PNG containing 8-12 frames of a walking cycle.
- A `GLib.timeout_add()` timer fires at ~15-20 FPS to cycle through frames.
- Cairo draws the current frame on a `Gtk.DrawingArea` inside a transparent `Gtk.Window`.
- The window uses RGBA visual + `gtk4-layer-shell` for overlay positioning on Wayland.

### Movement

- Characters walk a fixed pixel distance (~250px) along the bottom of the screen.
- Walk cycle phases: idle -> accelerate -> full speed -> decelerate -> idle -> pause -> repeat.
- Two characters maintain a minimum separation of ~120px to avoid overlap.
- Movement direction flips the sprite horizontally via Cairo scale transform.

### Hit Detection

- On click, read the alpha channel of the current sprite frame at the click coordinate.
- If alpha > 30, the click is valid (on the character's visible pixels, not transparent background).
- This provides pixel-perfect click targeting.

### Thinking Bubbles

- Small floating label positioned above the character.
- Displayed when the backend is processing a request.
- Rotates through playful phrases: "Thinking...", "Hmm...", "Let me check...", "On it..."
- Fades in/out with opacity transitions.

### Completion Bubbles

- Brief text ("Done!" or a short summary) appears for ~3 seconds after task completion.
- Accompanied by a random completion sound from the sounds directory.

## Session Management & CLI Integration

### AgentSession Base Class

```
Abstract base class defining the session interface:
- start()           -> spawn the CLI subprocess
- send(message)     -> write user message to stdin
- terminate()       -> kill the subprocess
- on_text           -> callback for text output
- on_error          -> callback for error output
- on_tool_use       -> callback for tool invocation display
- on_tool_result    -> callback for tool result display
- on_complete       -> callback for turn completion
- is_running        -> bool, whether subprocess is alive
- is_busy           -> bool, whether a response is in progress
- history           -> list of AgentMessage objects
```

### GooseSession (Agent Character)

- Spawns `goose` CLI as a subprocess.
- Binary discovery: searches `~/.local/bin/goose`, `/usr/local/bin/goose`, then `$PATH`.
- Pipes user messages to stdin, reads streamed responses from stdout.
- Parses tool-use output (file edits, shell commands) and surfaces them distinctly in the chat UI.
- Tracks busy state to drive thinking bubble display.

### GeminiSession (Chat Character)

- Spawns `gemini` CLI as a subprocess.
- Same binary discovery pattern as GooseSession.
- Simpler output parsing — primarily text responses, no tool-use blocks.
- Queues messages sent before the process is ready.

### Shell Environment (shell_env.py)

- Resolves PATH by spawning a login shell (`zsh -l -i` or `bash -l`) and reading `env`.
- Caches resolved environment statically to avoid repeated shell spawns.
- Sets `TERM=dumb` to prevent escape code pollution in subprocess output.
- Prepends common binary locations (`~/.local/bin`, `/usr/local/bin`) to PATH with deduplication.

## Chat Popover UI

### Layout

Both characters use the same `ChatView` component, themed per character:

- **Title bar**: Character name + role label ("Goose Agent" / "Gemini Chat"), refresh button (restarts session), copy button (copies last response).
- **Message area**: Scrollable, non-editable text display with markdown rendering.
- **Input field**: Single-line text input at the bottom with monospace font, rounded corners, padding.

### Markdown Rendering

Line-by-line parsing supporting:
- Code fences with language detection
- Headings (H1-H3 with progressive sizing)
- Bullet lists (bullet character substitution)
- Inline code (backtick-wrapped, monospace)
- Bold text (double-asterisk)
- Links with URL validation
- Auto-detected HTTP/HTTPS URLs as clickable links

### Message Display by Type

| Role | Rendering |
|------|-----------|
| User | Prefixed with `>`, dimmed color |
| Assistant | Full markdown rendering, primary text color |
| Tool Use (Goose) | Accent-colored block showing tool name and parameters |
| Tool Result (Goose) | Green for success, red if prefixed with "ERROR:" |
| Error | Red text |

### Slash Commands

- `/clear` — reset conversation history, restart session
- `/copy` — copy last assistant response to clipboard
- `/help` — display available commands with descriptions

### Behavior

- Auto-scrolls to bottom on each new streamed message chunk.
- Streaming state tracked to prevent duplicate input during response generation.
- History replay on session restart: re-renders previous messages by role.

## Theming System

Four themes, each defined as a GTK4 CSS file:

| Theme | Vibe | Background | Accent | Font Style |
|-------|------|-----------|--------|------------|
| **Peach** | Warm, friendly | Cream / rose | Soft pink | System rounded |
| **Midnight** | Dark, hacker | Dark gray | Orange | Monospace (e.g. JetBrains Mono) |
| **Cloud** | Clean, minimal | Light blue-gray | Blue | System |
| **Moss** | Retro, earthy | Moss green | Dark green | Retro / serif |

### Theme Properties

Each theme defines:
- **Popover**: background color, border color/width, corner radius, title bar background, title text color, separator color.
- **Terminal/Chat**: primary text, dimmed text, accent color, error color, success color, input background, input corner radius, font family and size.
- **Bubbles**: background, border, text color, completion border/text, corner radius.

### Theme Management

- Each theme is a separate CSS file in `themes/` loaded at runtime via `Gtk.CssProvider`.
- Theme selection persisted in `~/.config/lil-agents/config.json`.
- Switchable from the system tray menu; change triggers CSS reload and popover rebuild.

## System Tray & Menu

GNOME system tray integration via `libappindicator` (AppIndicator3):

- **Tray icon**: App logo, always visible when running.
- **Menu structure**:
  - Toggle Goose character (show/hide)
  - Toggle Gemini character (show/hide)
  - Sound effects on/off
  - Theme submenu: Peach / Midnight / Cloud / Moss
  - Size submenu: Large / Medium / Small
  - Quit

## Configuration & Persistence

All user preferences stored in `~/.config/lil-agents/config.json`:

```json
{
  "theme": "peach",
  "characters": {
    "goose": { "visible": true, "size": "medium" },
    "gemini": { "visible": true, "size": "medium" }
  },
  "sound_effects": true,
  "display": "auto"
}
```

## Error Handling

- **CLI not found**: On startup, check if `goose` and `gemini` binaries exist in PATH. Show a notification bubble on the character if its backend is missing, with install instructions displayed in the chat popover.
- **Process crash**: If a CLI subprocess dies unexpectedly, display an error message in the chat and offer a "Restart" button / `/clear` command to respawn.
- **Wayland/X11 fallback**: Use `gtk4-layer-shell` for Wayland overlay windows. Detect display server at startup; fall back to standard `GtkWindow` type hints on X11.
- **Multi-monitor**: Default to primary display. Display selection available in the system tray menu.
- **Graceful shutdown**: On app quit, terminate all running CLI subprocesses before exiting.

## Sprite Assets

Characters need walk-cycle sprite sheets (PNG). Options for sourcing:
- AI-generated pixel art (e.g. via image generation tools)
- Open-source sprite assets from game asset repositories
- Custom pixel art (8-12 frames per character, transparent background)

Each character's sprites go in `assets/sprites/<character>/` as individual frame PNGs or a single sprite sheet.

## Out of Scope (V1)

- Additional AI backends beyond Goose and Gemini
- Custom character creation / user-uploaded sprites
- Conversation persistence across app restarts
- Plugin / extension system
- Auto-update mechanism
