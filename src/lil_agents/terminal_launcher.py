"""Launch AI CLI tools in the system terminal emulator."""
from __future__ import annotations

import os
import subprocess
from .shell_env import find_binary, build_process_env


# Terminal emulators in preference order
_TERMINALS = [
    # (binary_name, args_template)
    # {title} = window title, {cmd} = command to run
    ("kitty", ["kitty", "--title", "{title}", "-e", "{cmd}"]),
    ("alacritty", ["alacritty", "--title", "{title}", "-e", "{cmd}"]),
    ("wezterm", ["wezterm", "start", "--", "{cmd}"]),
    ("gnome-terminal", ["gnome-terminal", "--title={title}", "--", "bash", "-c", "{cmd}; exec bash"]),
    ("xterm", ["xterm", "-T", "{title}", "-e", "{cmd}"]),
]


def _find_terminal() -> tuple[str, list[str]] | None:
    """Find the first available terminal emulator."""
    for name, template in _TERMINALS:
        path = find_binary(name)
        if path:
            return name, template
    return None


def launch_agent_terminal() -> bool:
    """Launch Claude Code CLI in an interactive terminal session.

    Returns True if successfully launched, False otherwise.
    """
    claude_bin = find_binary("claude")
    if not claude_bin:
        return False

    terminal = _find_terminal()
    if not terminal:
        return False

    name, template = terminal
    cmd = claude_bin
    title = "Claude Agent"

    args = []
    for arg in template:
        arg = arg.replace("{title}", title).replace("{cmd}", cmd)
        args.append(arg)

    env = build_process_env()
    for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY"):
        if key in os.environ:
            env[key] = os.environ[key]

    try:
        subprocess.Popen(args, env=env, start_new_session=True)
        return True
    except Exception:
        return False


def launch_gemini_terminal() -> bool:
    """Launch gemini in an interactive terminal session.

    Returns True if successfully launched, False otherwise.
    """
    gemini_bin = find_binary("gemini")
    if not gemini_bin:
        return False

    terminal = _find_terminal()
    if not terminal:
        return False

    name, template = terminal
    cmd = gemini_bin
    title = "Gemini Chat"

    args = []
    for arg in template:
        arg = arg.replace("{title}", title).replace("{cmd}", cmd)
        args.append(arg)

    env = build_process_env()
    for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY"):
        if key in os.environ:
            env[key] = os.environ[key]

    try:
        subprocess.Popen(args, env=env, start_new_session=True)
        return True
    except Exception:
        return False
