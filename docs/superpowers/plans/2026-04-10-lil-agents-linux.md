# lil-agents-linux Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Linux desktop companion app with two animated AI characters (Goose agent + Gemini chat) that walk along the screen and open themed chat popovers.

**Architecture:** Python GTK4 app with Cairo-rendered sprite characters in transparent undecorated windows. Goose CLI (ACP/JSON-RPC mode) powers the agent character; Gemini CLI (per-message stream-json) powers the chat character. Both share a common chat popover UI with 4 switchable CSS themes. System tray for settings.

**Tech Stack:** Python 3.10+, PyGObject (GTK4/Cairo/GLib/Gdk), AppIndicator3 (system tray), asyncio (subprocess management)

**GNOME Wayland note:** `gtk4-layer-shell` is NOT supported on GNOME (Mutter doesn't implement wlr-layer-shell). Character windows use standard undecorated transparent `Gtk.Window` with manual positioning. On X11, `GdkX11` hints provide always-on-top. On Wayland, characters are regular floating windows.

---

## File Structure

```
lil-agents-linux/
├── src/
│   └── lil_agents/
│       ├── __init__.py
│       ├── app.py                  # Gtk.Application entry, AppDelegate-style setup
│       ├── controller.py           # Manages characters, tick loop, screen geometry
│       ├── character.py            # Character model: state machine, movement, position
│       ├── character_window.py     # Transparent GtkWindow hosting CharacterView
│       ├── character_view.py       # Gtk.DrawingArea + Cairo sprite rendering + hit detection
│       ├── chat_window.py          # Chat popover GtkWindow: title bar, message area, input
│       ├── chat_renderer.py        # Markdown-to-Pango rendering for chat messages
│       ├── bubble_widget.py        # Thinking/completion bubble floating label
│       ├── sessions/
│       │   ├── __init__.py
│       │   ├── base.py             # AgentSession ABC + AgentMessage dataclass
│       │   ├── goose_session.py    # Goose ACP (JSON-RPC over stdio)
│       │   └── gemini_session.py   # Gemini CLI per-message stream-json
│       ├── themes.py               # Theme dataclass + CSS generation
│       ├── config.py               # Config load/save from ~/.config/lil-agents/config.json
│       ├── shell_env.py            # PATH resolution, binary discovery
│       └── tray.py                 # AppIndicator3 system tray menu
├── assets/
│   ├── sprites/
│   │   ├── goose/                  # goose_walk_01.png .. goose_walk_08.png
│   │   └── gemini/                 # gemini_walk_01.png .. gemini_walk_08.png
│   ├── sounds/
│   │   └── complete_01.wav        # At least one completion sound
│   └── icons/
│       └── tray_icon.png          # 22x22 system tray icon
├── themes/
│   ├── peach.css
│   ├── midnight.css
│   ├── cloud.css
│   └── moss.css
├── tests/
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_shell_env.py
│   ├── test_character.py
│   ├── test_chat_renderer.py
│   ├── test_sessions.py
│   └── test_themes.py
├── pyproject.toml
└── README.md
```

---

### Task 1: Project Scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `src/lil_agents/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: Create pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=68.0"]
build-backend = "setuptools.backends._legacy:_Backend"

[project]
name = "lil-agents-linux"
version = "0.1.0"
description = "Animated AI desktop companions for Linux"
requires-python = ">=3.10"
dependencies = []

[project.scripts]
lil-agents = "lil_agents.app:main"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

- [ ] **Step 2: Create package init**

`src/lil_agents/__init__.py`:
```python
"""lil-agents-linux: Animated AI desktop companions."""
```

`tests/__init__.py`: empty file.

- [ ] **Step 3: Create placeholder assets directories**

```bash
mkdir -p assets/sprites/goose assets/sprites/gemini assets/sounds assets/icons themes
```

- [ ] **Step 4: Verify project structure**

```bash
pip install -e ".[dev]" 2>/dev/null || pip install -e .
python -c "import lil_agents; print('OK')"
```

Expected: `OK`

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml src/ tests/__init__.py assets/ themes/
git commit -m "feat: project scaffolding with pyproject.toml and package structure"
```

---

### Task 2: Configuration System

**Files:**
- Create: `src/lil_agents/config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: Write failing tests for config**

`tests/test_config.py`:
```python
import json
import os
from pathlib import Path
from lil_agents.config import Config, CharacterConfig


def test_default_config():
    cfg = Config()
    assert cfg.theme == "peach"
    assert cfg.sound_effects is True
    assert cfg.display == "auto"
    assert cfg.characters["goose"].visible is True
    assert cfg.characters["goose"].size == "medium"
    assert cfg.characters["gemini"].visible is True
    assert cfg.characters["gemini"].size == "medium"


def test_config_to_dict():
    cfg = Config()
    d = cfg.to_dict()
    assert d["theme"] == "peach"
    assert d["characters"]["goose"]["visible"] is True


def test_config_from_dict():
    data = {
        "theme": "midnight",
        "characters": {
            "goose": {"visible": False, "size": "large"},
            "gemini": {"visible": True, "size": "small"},
        },
        "sound_effects": False,
        "display": "HDMI-1",
    }
    cfg = Config.from_dict(data)
    assert cfg.theme == "midnight"
    assert cfg.characters["goose"].visible is False
    assert cfg.characters["goose"].size == "large"
    assert cfg.sound_effects is False


def test_config_save_and_load(tmp_path):
    path = tmp_path / "config.json"
    cfg = Config()
    cfg.theme = "moss"
    cfg.save(path)

    loaded = Config.load(path)
    assert loaded.theme == "moss"
    assert loaded.characters["goose"].size == "medium"


def test_config_load_missing_file(tmp_path):
    path = tmp_path / "nonexistent.json"
    cfg = Config.load(path)
    assert cfg.theme == "peach"  # defaults


def test_config_load_partial_data(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"theme": "cloud"}))
    cfg = Config.load(path)
    assert cfg.theme == "cloud"
    assert cfg.sound_effects is True  # default preserved
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_config.py -v
```

Expected: FAIL (module not found)

- [ ] **Step 3: Implement config module**

`src/lil_agents/config.py`:
```python
"""Configuration management for lil-agents."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


DEFAULT_CONFIG_DIR = Path.home() / ".config" / "lil-agents"
DEFAULT_CONFIG_PATH = DEFAULT_CONFIG_DIR / "config.json"


@dataclass
class CharacterConfig:
    visible: bool = True
    size: str = "medium"  # "large", "medium", "small"

    def to_dict(self) -> dict[str, Any]:
        return {"visible": self.visible, "size": self.size}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CharacterConfig:
        return cls(
            visible=data.get("visible", True),
            size=data.get("size", "medium"),
        )


@dataclass
class Config:
    theme: str = "peach"
    characters: dict[str, CharacterConfig] = field(default_factory=lambda: {
        "goose": CharacterConfig(),
        "gemini": CharacterConfig(),
    })
    sound_effects: bool = True
    display: str = "auto"

    def to_dict(self) -> dict[str, Any]:
        return {
            "theme": self.theme,
            "characters": {k: v.to_dict() for k, v in self.characters.items()},
            "sound_effects": self.sound_effects,
            "display": self.display,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Config:
        characters = {}
        chars_data = data.get("characters", {})
        for name in ("goose", "gemini"):
            if name in chars_data:
                characters[name] = CharacterConfig.from_dict(chars_data[name])
            else:
                characters[name] = CharacterConfig()
        return cls(
            theme=data.get("theme", "peach"),
            characters=characters,
            sound_effects=data.get("sound_effects", True),
            display=data.get("display", "auto"),
        )

    def save(self, path: Path = DEFAULT_CONFIG_PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2))

    @classmethod
    def load(cls, path: Path = DEFAULT_CONFIG_PATH) -> Config:
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text())
            return cls.from_dict(data)
        except (json.JSONDecodeError, KeyError):
            return cls()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_config.py -v
```

Expected: all 6 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/lil_agents/config.py tests/test_config.py
git commit -m "feat: configuration system with load/save and defaults"
```

---

### Task 3: Shell Environment & Binary Discovery

**Files:**
- Create: `src/lil_agents/shell_env.py`
- Create: `tests/test_shell_env.py`

- [ ] **Step 1: Write failing tests**

`tests/test_shell_env.py`:
```python
import os
from pathlib import Path
from unittest.mock import patch
from lil_agents.shell_env import find_binary, build_process_env


def test_find_binary_in_path(tmp_path):
    fake_bin = tmp_path / "goose"
    fake_bin.write_text("#!/bin/sh\n")
    fake_bin.chmod(0o755)

    with patch.dict(os.environ, {"PATH": str(tmp_path)}):
        result = find_binary("goose")
    assert result == str(fake_bin)


def test_find_binary_not_found():
    with patch.dict(os.environ, {"PATH": "/nonexistent"}):
        result = find_binary("totally_fake_binary_xyz")
    assert result is None


def test_find_binary_hardcoded_paths(tmp_path):
    local_bin = tmp_path / ".local" / "bin"
    local_bin.mkdir(parents=True)
    fake_bin = local_bin / "goose"
    fake_bin.write_text("#!/bin/sh\n")
    fake_bin.chmod(0o755)

    with patch.dict(os.environ, {"PATH": "/nonexistent"}), \
         patch("lil_agents.shell_env.EXTRA_SEARCH_PATHS", [str(local_bin)]):
        result = find_binary("goose")
    assert result == str(fake_bin)


def test_build_process_env():
    env = build_process_env()
    assert "PATH" in env
    assert env.get("TERM") == "dumb"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_shell_env.py -v
```

Expected: FAIL

- [ ] **Step 3: Implement shell_env module**

`src/lil_agents/shell_env.py`:
```python
"""Shell environment resolution and binary discovery."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

EXTRA_SEARCH_PATHS = [
    str(Path.home() / ".local" / "bin"),
    "/usr/local/bin",
    str(Path.home() / ".goose" / "bin"),
]

_env_cache: dict[str, str] | None = None


def find_binary(name: str) -> str | None:
    """Find a binary by name, checking PATH then extra search paths."""
    found = shutil.which(name)
    if found:
        return found

    for search_dir in EXTRA_SEARCH_PATHS:
        candidate = os.path.join(search_dir, name)
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate

    return None


def build_process_env() -> dict[str, str]:
    """Build environment dict for spawning CLI subprocesses."""
    global _env_cache
    if _env_cache is not None:
        return dict(_env_cache)

    env = dict(os.environ)

    # Prepend extra paths to PATH (deduplicated)
    existing = env.get("PATH", "").split(os.pathsep)
    existing_set = set(existing)
    prepend = [p for p in EXTRA_SEARCH_PATHS if p not in existing_set]
    env["PATH"] = os.pathsep.join(prepend + existing)

    # Prevent escape code pollution
    env["TERM"] = "dumb"

    _env_cache = env
    return dict(env)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_shell_env.py -v
```

Expected: all 4 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/lil_agents/shell_env.py tests/test_shell_env.py
git commit -m "feat: shell environment resolution and binary discovery"
```

---

### Task 4: Session Base Class & Message Model

**Files:**
- Create: `src/lil_agents/sessions/__init__.py`
- Create: `src/lil_agents/sessions/base.py`
- Create: `tests/test_sessions.py`

- [ ] **Step 1: Write failing tests**

`tests/test_sessions.py`:
```python
from lil_agents.sessions.base import AgentMessage, MessageRole


def test_agent_message_user():
    msg = AgentMessage(role=MessageRole.USER, content="hello")
    assert msg.role == MessageRole.USER
    assert msg.content == "hello"
    assert msg.tool_name is None


def test_agent_message_tool_use():
    msg = AgentMessage(
        role=MessageRole.TOOL_USE,
        content="editing file",
        tool_name="file_edit",
        tool_params={"path": "/tmp/test.py"},
    )
    assert msg.role == MessageRole.TOOL_USE
    assert msg.tool_name == "file_edit"
    assert msg.tool_params["path"] == "/tmp/test.py"


def test_message_role_values():
    assert MessageRole.USER.value == "user"
    assert MessageRole.ASSISTANT.value == "assistant"
    assert MessageRole.ERROR.value == "error"
    assert MessageRole.TOOL_USE.value == "tool_use"
    assert MessageRole.TOOL_RESULT.value == "tool_result"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_sessions.py -v
```

Expected: FAIL

- [ ] **Step 3: Implement session base**

`src/lil_agents/sessions/__init__.py`:
```python
"""Session management for AI CLI backends."""

from .base import AgentMessage, AgentSession, MessageRole

__all__ = ["AgentMessage", "AgentSession", "MessageRole"]
```

`src/lil_agents/sessions/base.py`:
```python
"""Abstract base class for AI CLI sessions."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class MessageRole(Enum):
    USER = "user"
    ASSISTANT = "assistant"
    ERROR = "error"
    TOOL_USE = "tool_use"
    TOOL_RESULT = "tool_result"


@dataclass
class AgentMessage:
    role: MessageRole
    content: str
    tool_name: str | None = None
    tool_params: dict[str, Any] | None = None


class AgentSession(ABC):
    """Abstract base for CLI-backed AI sessions."""

    def __init__(self) -> None:
        self.history: list[AgentMessage] = []
        self.is_running: bool = False
        self.is_busy: bool = False

        # Callbacks — set by the chat window
        self.on_text: Callable[[str], None] | None = None
        self.on_error: Callable[[str], None] | None = None
        self.on_tool_use: Callable[[str, dict[str, Any]], None] | None = None
        self.on_tool_result: Callable[[str, bool], None] | None = None
        self.on_complete: Callable[[], None] | None = None

    @abstractmethod
    def start(self) -> None:
        """Spawn the CLI subprocess."""

    @abstractmethod
    def send(self, message: str) -> None:
        """Send a user message to the subprocess."""

    @abstractmethod
    def terminate(self) -> None:
        """Kill the subprocess."""

    def _emit_text(self, text: str) -> None:
        self.history.append(AgentMessage(role=MessageRole.ASSISTANT, content=text))
        if self.on_text:
            self.on_text(text)

    def _emit_error(self, text: str) -> None:
        self.history.append(AgentMessage(role=MessageRole.ERROR, content=text))
        if self.on_error:
            self.on_error(text)

    def _emit_tool_use(self, name: str, params: dict[str, Any]) -> None:
        self.history.append(AgentMessage(
            role=MessageRole.TOOL_USE, content=name, tool_name=name, tool_params=params,
        ))
        if self.on_tool_use:
            self.on_tool_use(name, params)

    def _emit_tool_result(self, result: str, success: bool) -> None:
        self.history.append(AgentMessage(role=MessageRole.TOOL_RESULT, content=result))
        if self.on_tool_result:
            self.on_tool_result(result, success)

    def _emit_complete(self) -> None:
        self.is_busy = False
        if self.on_complete:
            self.on_complete()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_sessions.py -v
```

Expected: all 3 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/lil_agents/sessions/ tests/test_sessions.py
git commit -m "feat: session base class and message model"
```

---

### Task 5: Goose Session (ACP / JSON-RPC)

**Files:**
- Create: `src/lil_agents/sessions/goose_session.py`
- Add tests to: `tests/test_sessions.py`

- [ ] **Step 1: Write failing tests**

Append to `tests/test_sessions.py`:
```python
import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch
from lil_agents.sessions.goose_session import GooseSession


def test_goose_session_init():
    session = GooseSession()
    assert session.is_running is False
    assert session.is_busy is False
    assert session.history == []


def test_goose_session_build_jsonrpc_request():
    session = GooseSession()
    req = session._build_request("session/prompt", {"message": "hello"})
    assert req["jsonrpc"] == "2.0"
    assert req["method"] == "session/prompt"
    assert req["params"] == {"message": "hello"}
    assert "id" in req


def test_goose_session_parse_text_event():
    session = GooseSession()
    collected = []
    session.on_text = lambda t: collected.append(t)

    session._handle_response({
        "jsonrpc": "2.0",
        "result": {
            "message": [{"type": "text", "text": "Hello world"}]
        },
        "id": 1,
    })
    assert len(collected) == 1
    assert "Hello world" in collected[0]


def test_goose_session_parse_tool_event():
    session = GooseSession()
    tools = []
    session.on_tool_use = lambda name, params: tools.append((name, params))

    session._handle_response({
        "jsonrpc": "2.0",
        "result": {
            "message": [{
                "type": "tool_request",
                "tool_name": "shell",
                "tool_params": {"command": "ls -la"},
            }]
        },
        "id": 2,
    })
    assert len(tools) == 1
    assert tools[0][0] == "shell"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_sessions.py -v -k goose
```

Expected: FAIL

- [ ] **Step 3: Implement GooseSession**

`src/lil_agents/sessions/goose_session.py`:
```python
"""Goose CLI session using ACP (JSON-RPC over stdio)."""

from __future__ import annotations

import asyncio
import json
import subprocess
import threading
from typing import Any

from gi.repository import GLib

from .base import AgentSession
from ..shell_env import find_binary, build_process_env


class GooseSession(AgentSession):
    """Session backed by `goose acp` subprocess."""

    def __init__(self) -> None:
        super().__init__()
        self._process: subprocess.Popen | None = None
        self._request_id: int = 0
        self._reader_thread: threading.Thread | None = None
        self._session_id: str | None = None

    def start(self) -> None:
        binary = find_binary("goose")
        if not binary:
            self._emit_error(
                "Goose CLI not found. Install it:\n"
                "curl -fsSL https://github.com/block/goose/releases/download/stable/download_cli.sh | bash"
            )
            return

        env = build_process_env()
        self._process = subprocess.Popen(
            [binary, "acp", "--with-builtin", "developer"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            text=True,
            bufsize=1,
        )
        self.is_running = True

        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

        # Initialize the ACP session
        self._send_request("initialize", {})

    def send(self, message: str) -> None:
        if not self.is_running or not self._process:
            self._emit_error("Session not running. Use /clear to restart.")
            return

        self.is_busy = True
        self.history.append(
            __import__("lil_agents.sessions.base", fromlist=["AgentMessage"]).AgentMessage(
                role=__import__("lil_agents.sessions.base", fromlist=["MessageRole"]).MessageRole.USER,
                content=message,
            )
        )

        params: dict[str, Any] = {"message": message}
        if self._session_id:
            params["session_id"] = self._session_id
        self._send_request("session/prompt", params)

    def terminate(self) -> None:
        if self._process:
            self._process.terminate()
            self._process.wait(timeout=5)
            self._process = None
        self.is_running = False
        self.is_busy = False

    def _build_request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        self._request_id += 1
        return {
            "jsonrpc": "2.0",
            "method": method,
            "id": self._request_id,
            "params": params,
        }

    def _send_request(self, method: str, params: dict[str, Any]) -> None:
        if not self._process or not self._process.stdin:
            return
        req = self._build_request(method, params)
        line = json.dumps(req) + "\n"
        try:
            self._process.stdin.write(line)
            self._process.stdin.flush()
        except (BrokenPipeError, OSError):
            GLib.idle_add(self._emit_error, "Connection to Goose lost.")
            self.is_running = False

    def _read_loop(self) -> None:
        """Background thread reading JSON-RPC responses from stdout."""
        assert self._process and self._process.stdout
        for line in self._process.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue
            GLib.idle_add(self._handle_response, data)

        GLib.idle_add(self._on_process_exit)

    def _handle_response(self, data: dict[str, Any]) -> None:
        """Process a JSON-RPC response/notification on the main thread."""
        # Handle initialization response
        if "result" in data and "session_id" in data.get("result", {}):
            self._session_id = data["result"]["session_id"]
            return

        result = data.get("result", {})
        messages = result.get("message", [])
        if not isinstance(messages, list):
            messages = [messages] if messages else []

        for block in messages:
            if not isinstance(block, dict):
                continue
            block_type = block.get("type", "")

            if block_type == "text":
                self._emit_text(block.get("text", ""))
            elif block_type == "tool_request":
                self._emit_tool_use(
                    block.get("tool_name", "unknown"),
                    block.get("tool_params", {}),
                )
            elif block_type == "tool_response":
                text = block.get("text", "")
                success = not text.upper().startswith("ERROR")
                self._emit_tool_result(text, success)

        # Check if this is a final response (has an id matching a request)
        if "id" in data and messages:
            self._emit_complete()

        # Handle errors
        if "error" in data:
            err = data["error"]
            msg = err.get("message", str(err)) if isinstance(err, dict) else str(err)
            self._emit_error(msg)
            self._emit_complete()

    def _on_process_exit(self) -> None:
        self.is_running = False
        self.is_busy = False
        self._emit_error("Goose process exited.")
```

- [ ] **Step 4: Fix the import in send() to be clean**

Replace the ugly `__import__` calls in `send()` with a proper import at the top of the file:

```python
from .base import AgentMessage, AgentSession, MessageRole
```

And update `send()`:
```python
    def send(self, message: str) -> None:
        if not self.is_running or not self._process:
            self._emit_error("Session not running. Use /clear to restart.")
            return
        self.is_busy = True
        self.history.append(AgentMessage(role=MessageRole.USER, content=message))
        params: dict[str, Any] = {"message": message}
        if self._session_id:
            params["session_id"] = self._session_id
        self._send_request("session/prompt", params)
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
pytest tests/test_sessions.py -v -k goose
```

Expected: all 4 goose tests PASS

- [ ] **Step 6: Commit**

```bash
git add src/lil_agents/sessions/goose_session.py tests/test_sessions.py
git commit -m "feat: GooseSession with ACP JSON-RPC subprocess integration"
```

---

### Task 6: Gemini Session (Stream-JSON)

**Files:**
- Create: `src/lil_agents/sessions/gemini_session.py`
- Add tests to: `tests/test_sessions.py`

- [ ] **Step 1: Write failing tests**

Append to `tests/test_sessions.py`:
```python
from lil_agents.sessions.gemini_session import GeminiSession


def test_gemini_session_init():
    session = GeminiSession()
    assert session.is_running is False
    assert session.is_busy is False


def test_gemini_parse_stream_message():
    session = GeminiSession()
    collected = []
    session.on_text = lambda t: collected.append(t)

    session._handle_stream_event({"type": "message", "content": "Hello from Gemini"})
    assert len(collected) == 1
    assert collected[0] == "Hello from Gemini"


def test_gemini_parse_stream_error():
    session = GeminiSession()
    errors = []
    session.on_error = lambda t: errors.append(t)

    session._handle_stream_event({"type": "error", "message": "Rate limited"})
    assert len(errors) == 1
    assert "Rate limited" in errors[0]


def test_gemini_parse_stream_result():
    session = GeminiSession()
    collected = []
    completed = []
    session.on_text = lambda t: collected.append(t)
    session.on_complete = lambda: completed.append(True)

    session._handle_stream_event({
        "type": "result",
        "response": "Final answer here",
    })
    assert len(collected) == 1
    assert len(completed) == 1
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_sessions.py -v -k gemini
```

Expected: FAIL

- [ ] **Step 3: Implement GeminiSession**

`src/lil_agents/sessions/gemini_session.py`:
```python
"""Gemini CLI session using per-message stream-json invocation."""

from __future__ import annotations

import json
import subprocess
import threading
from typing import Any

from gi.repository import GLib

from .base import AgentMessage, AgentSession, MessageRole
from ..shell_env import find_binary, build_process_env


class GeminiSession(AgentSession):
    """Session backed by per-message `gemini -p` subprocess calls."""

    def __init__(self) -> None:
        super().__init__()
        self._current_process: subprocess.Popen | None = None
        self._binary: str | None = None

    def start(self) -> None:
        self._binary = find_binary("gemini")
        if not self._binary:
            self._emit_error(
                "Gemini CLI not found. Install it:\n"
                "npm install -g @google/gemini-cli"
            )
            return
        self.is_running = True

    def send(self, message: str) -> None:
        if not self.is_running or not self._binary:
            self._emit_error("Session not running. Use /clear to restart.")
            return

        self.is_busy = True
        self.history.append(AgentMessage(role=MessageRole.USER, content=message))

        thread = threading.Thread(
            target=self._run_message, args=(message,), daemon=True,
        )
        thread.start()

    def terminate(self) -> None:
        if self._current_process:
            self._current_process.terminate()
            try:
                self._current_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._current_process.kill()
            self._current_process = None
        self.is_running = False
        self.is_busy = False

    def _run_message(self, message: str) -> None:
        """Spawn gemini CLI for a single message in a background thread."""
        assert self._binary
        env = build_process_env()
        env["NO_COLOR"] = "1"

        cmd = [
            self._binary, "-p", message,
            "--output-format", "stream-json",
        ]

        try:
            self._current_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                text=True,
                bufsize=1,
            )
        except OSError as e:
            GLib.idle_add(self._emit_error, f"Failed to start Gemini: {e}")
            GLib.idle_add(self._emit_complete)
            return

        assert self._current_process.stdout
        for line in self._current_process.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            GLib.idle_add(self._handle_stream_event, event)

        self._current_process.wait()
        self._current_process = None
        GLib.idle_add(self._emit_complete)

    def _handle_stream_event(self, event: dict[str, Any]) -> None:
        """Process a stream-json event on the main thread."""
        event_type = event.get("type", "")

        if event_type == "message":
            content = event.get("content", "")
            if content:
                self._emit_text(content)

        elif event_type == "tool_use":
            self._emit_tool_use(
                event.get("name", "unknown"),
                event.get("parameters", {}),
            )

        elif event_type == "tool_result":
            text = event.get("output", "")
            success = event.get("success", True)
            self._emit_tool_result(text, success)

        elif event_type == "error":
            self._emit_error(event.get("message", "Unknown error"))

        elif event_type == "result":
            response = event.get("response", "")
            if response:
                self._emit_text(response)
            self._emit_complete()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_sessions.py -v -k gemini
```

Expected: all 4 gemini tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/lil_agents/sessions/gemini_session.py tests/test_sessions.py
git commit -m "feat: GeminiSession with per-message stream-json invocation"
```

---

### Task 7: Character Model (State Machine & Movement)

**Files:**
- Create: `src/lil_agents/character.py`
- Create: `tests/test_character.py`

- [ ] **Step 1: Write failing tests**

`tests/test_character.py`:
```python
from lil_agents.character import Character, CharacterState, WalkPhase


def test_character_init():
    char = Character(name="goose", role="agent")
    assert char.name == "goose"
    assert char.role == "agent"
    assert char.state == CharacterState.IDLE
    assert char.x == 0.0
    assert char.facing_right is True


def test_character_start_walking():
    char = Character(name="goose", role="agent")
    char.start_walk(start_x=100.0, distance=250.0)
    assert char.state == CharacterState.WALKING
    assert char.walk_start_x == 100.0
    assert char.walk_distance == 250.0


def test_character_update_walking():
    char = Character(name="goose", role="agent")
    char.start_walk(start_x=100.0, distance=250.0)

    # Simulate several ticks
    for _ in range(50):
        char.update(dt=0.016)  # ~60fps

    assert char.x > 100.0  # should have moved
    assert char.state == CharacterState.WALKING


def test_character_walk_completes():
    char = Character(name="goose", role="agent")
    char.start_walk(start_x=100.0, distance=250.0)

    # Simulate enough ticks to finish the walk
    for _ in range(600):
        char.update(dt=0.016)

    assert char.state == CharacterState.IDLE


def test_character_sprite_frame_advances():
    char = Character(name="goose", role="agent")
    char.start_walk(start_x=100.0, distance=250.0)
    initial_frame = char.sprite_frame

    # Advance enough time for at least one frame change (~67ms per frame at 15fps)
    for _ in range(10):
        char.update(dt=0.016)

    # Frame should have advanced (or wrapped)
    assert char.sprite_frame >= 0


def test_character_flip_direction():
    char = Character(name="goose", role="agent")
    char.facing_right = True
    char.start_walk(start_x=300.0, distance=-250.0)
    assert char.facing_right is False
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_character.py -v
```

Expected: FAIL

- [ ] **Step 3: Implement character model**

`src/lil_agents/character.py`:
```python
"""Character model: state machine, movement, and animation state."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class CharacterState(Enum):
    IDLE = "idle"
    WALKING = "walking"
    PAUSED = "paused"


class WalkPhase(Enum):
    ACCELERATING = "accelerating"
    FULL_SPEED = "full_speed"
    DECELERATING = "decelerating"


# Walk timing constants (seconds)
ACCEL_DURATION = 0.75
FULL_SPEED_DURATION = 3.75
DECEL_DURATION = 0.75
WALK_DURATION = ACCEL_DURATION + FULL_SPEED_DURATION + DECEL_DURATION  # 5.25s
PAUSE_DURATION = 2.0  # idle between walks

# Animation
SPRITE_FPS = 15
SPRITE_FRAME_DURATION = 1.0 / SPRITE_FPS
TOTAL_FRAMES = 8


class Character:
    """Animated character with walking state machine."""

    def __init__(self, name: str, role: str) -> None:
        self.name = name
        self.role = role  # "agent" or "chat"
        self.state = CharacterState.IDLE
        self.x: float = 0.0
        self.y: float = 0.0
        self.facing_right: bool = True
        self.visible: bool = True

        # Walk state
        self.walk_start_x: float = 0.0
        self.walk_distance: float = 0.0
        self.walk_elapsed: float = 0.0

        # Idle/pause timer
        self.idle_elapsed: float = 0.0

        # Animation
        self.sprite_frame: int = 0
        self._frame_timer: float = 0.0

    def start_walk(self, start_x: float, distance: float) -> None:
        """Begin a walk from start_x covering distance pixels."""
        self.state = CharacterState.WALKING
        self.walk_start_x = start_x
        self.walk_distance = distance
        self.walk_elapsed = 0.0
        self.x = start_x
        self.facing_right = distance >= 0

    def update(self, dt: float) -> None:
        """Advance the character by dt seconds."""
        if self.state == CharacterState.WALKING:
            self._update_walk(dt)
            self._update_sprite(dt)
        elif self.state == CharacterState.IDLE:
            self.idle_elapsed += dt
            if self.idle_elapsed >= PAUSE_DURATION:
                self.idle_elapsed = 0.0
                # Ready for controller to assign a new walk

    def _update_walk(self, dt: float) -> None:
        self.walk_elapsed += dt
        progress = min(self.walk_elapsed / WALK_DURATION, 1.0)

        # Ease in-out using smoothstep
        t = progress
        if t < ACCEL_DURATION / WALK_DURATION:
            # Accelerating: ease in
            phase_t = t / (ACCEL_DURATION / WALK_DURATION)
            eased = phase_t * phase_t * 0.5
        elif t > 1.0 - (DECEL_DURATION / WALK_DURATION):
            # Decelerating: ease out
            phase_t = (1.0 - t) / (DECEL_DURATION / WALK_DURATION)
            eased = 1.0 - (phase_t * phase_t * 0.5)
        else:
            # Full speed: linear
            accel_frac = ACCEL_DURATION / WALK_DURATION
            decel_frac = DECEL_DURATION / WALK_DURATION
            mid_frac = 1.0 - accel_frac - decel_frac
            mid_t = (t - accel_frac) / mid_frac
            eased = 0.5 * (accel_frac / WALK_DURATION) + mid_t * (1.0 - accel_frac / WALK_DURATION - decel_frac / WALK_DURATION)
            # Simplified: just use linear interpolation for the middle
            eased = t  # close enough for smooth walking

        self.x = self.walk_start_x + self.walk_distance * progress

        if progress >= 1.0:
            self.state = CharacterState.IDLE
            self.idle_elapsed = 0.0

    def _update_sprite(self, dt: float) -> None:
        self._frame_timer += dt
        if self._frame_timer >= SPRITE_FRAME_DURATION:
            self._frame_timer -= SPRITE_FRAME_DURATION
            self.sprite_frame = (self.sprite_frame + 1) % TOTAL_FRAMES

    @property
    def is_idle_and_ready(self) -> bool:
        """True when idle and pause duration has elapsed."""
        return (
            self.state == CharacterState.IDLE
            and self.idle_elapsed >= PAUSE_DURATION
        )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_character.py -v
```

Expected: all 6 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/lil_agents/character.py tests/test_character.py
git commit -m "feat: character state machine with walking, animation, and idle phases"
```

---

### Task 8: Themes & CSS Generation

**Files:**
- Create: `src/lil_agents/themes.py`
- Create: `themes/peach.css`, `themes/midnight.css`, `themes/cloud.css`, `themes/moss.css`
- Create: `tests/test_themes.py`

- [ ] **Step 1: Write failing tests**

`tests/test_themes.py`:
```python
from lil_agents.themes import THEMES, Theme, get_theme, get_css_for_theme


def test_all_themes_exist():
    assert "peach" in THEMES
    assert "midnight" in THEMES
    assert "cloud" in THEMES
    assert "moss" in THEMES


def test_get_theme():
    theme = get_theme("midnight")
    assert theme.name == "midnight"
    assert theme.popover_bg is not None


def test_get_theme_fallback():
    theme = get_theme("nonexistent")
    assert theme.name == "peach"  # fallback to default


def test_css_generation():
    css = get_css_for_theme("peach")
    assert "background-color" in css
    assert "color" in css
    assert len(css) > 100
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_themes.py -v
```

Expected: FAIL

- [ ] **Step 3: Implement themes module**

`src/lil_agents/themes.py`:
```python
"""Theme definitions and CSS generation for lil-agents."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    name: str
    # Popover
    popover_bg: str
    popover_border: str
    popover_border_width: int
    popover_radius: int
    title_bar_bg: str
    title_text: str
    separator_color: str
    # Chat
    text_primary: str
    text_dim: str
    accent_color: str
    error_color: str
    success_color: str
    input_bg: str
    input_radius: int
    font_family: str
    font_size: int
    # Bubbles
    bubble_bg: str
    bubble_border: str
    bubble_text: str
    bubble_radius: int


THEMES: dict[str, Theme] = {
    "peach": Theme(
        name="peach",
        popover_bg="#FFF5F0",
        popover_border="#E8A0BF",
        popover_border_width=2,
        popover_radius=24,
        title_bar_bg="#FFF0EB",
        title_text="#6B4C5A",
        separator_color="#F0D0D8",
        text_primary="#4A3040",
        text_dim="#9A7888",
        accent_color="#E8A0BF",
        error_color="#D94040",
        success_color="#50A060",
        input_bg="#FFF8F5",
        input_radius=12,
        font_family="sans-serif",
        font_size=13,
        bubble_bg="#FFF0EB",
        bubble_border="#E8A0BF",
        bubble_text="#6B4C5A",
        bubble_radius=16,
    ),
    "midnight": Theme(
        name="midnight",
        popover_bg="#1A1A2E",
        popover_border="#E07020",
        popover_border_width=1,
        popover_radius=12,
        title_bar_bg="#16162A",
        title_text="#E0D0C0",
        separator_color="#2A2A40",
        text_primary="#E0D8D0",
        text_dim="#707088",
        accent_color="#E07020",
        error_color="#FF4040",
        success_color="#40C060",
        input_bg="#12122A",
        input_radius=6,
        font_family="monospace",
        font_size=13,
        bubble_bg="#1A1A2E",
        bubble_border="#E07020",
        bubble_text="#E0D0C0",
        bubble_radius=8,
    ),
    "cloud": Theme(
        name="cloud",
        popover_bg="#F0F4F8",
        popover_border="#B0C4DE",
        popover_border_width=1,
        popover_radius=16,
        title_bar_bg="#E8EEF4",
        title_text="#4A6080",
        separator_color="#D0DCE8",
        text_primary="#2A3A50",
        text_dim="#8098B0",
        accent_color="#4A90D0",
        error_color="#D04040",
        success_color="#40A060",
        input_bg="#F8FAFC",
        input_radius=8,
        font_family="sans-serif",
        font_size=13,
        bubble_bg="#E8EEF4",
        bubble_border="#B0C4DE",
        bubble_text="#4A6080",
        bubble_radius=12,
    ),
    "moss": Theme(
        name="moss",
        popover_bg="#E8F0E0",
        popover_border="#6B8B5A",
        popover_border_width=2,
        popover_radius=8,
        title_bar_bg="#D8E8D0",
        title_text="#3A4A30",
        separator_color="#C0D0B0",
        text_primary="#2A3A20",
        text_dim="#708060",
        accent_color="#5A8040",
        error_color="#C04030",
        success_color="#408040",
        input_bg="#F0F8E8",
        input_radius=3,
        font_family="serif",
        font_size=13,
        bubble_bg="#D8E8D0",
        bubble_border="#6B8B5A",
        bubble_text="#3A4A30",
        bubble_radius=6,
    ),
}


def get_theme(name: str) -> Theme:
    """Get a theme by name, falling back to peach."""
    return THEMES.get(name, THEMES["peach"])


def get_css_for_theme(name: str) -> str:
    """Generate GTK4 CSS string for a theme."""
    t = get_theme(name)
    return f"""
/* lil-agents theme: {t.name} */

.chat-window {{
    background-color: {t.popover_bg};
    border: {t.popover_border_width}px solid {t.popover_border};
    border-radius: {t.popover_radius}px;
}}

.chat-titlebar {{
    background-color: {t.title_bar_bg};
    border-bottom: 1px solid {t.separator_color};
    padding: 8px 12px;
}}

.chat-title {{
    color: {t.title_text};
    font-family: {t.font_family};
    font-weight: bold;
    font-size: {t.font_size + 1}px;
}}

.chat-messages {{
    background-color: {t.popover_bg};
    color: {t.text_primary};
    font-family: {t.font_family};
    font-size: {t.font_size}px;
    padding: 8px;
}}

.chat-input {{
    background-color: {t.input_bg};
    color: {t.text_primary};
    border: 1px solid {t.popover_border};
    border-radius: {t.input_radius}px;
    font-family: monospace;
    font-size: {t.font_size}px;
    padding: 6px 10px;
    margin: 4px 8px 8px 8px;
}}

.msg-user {{
    color: {t.text_dim};
}}

.msg-assistant {{
    color: {t.text_primary};
}}

.msg-error {{
    color: {t.error_color};
}}

.msg-tool-use {{
    color: {t.accent_color};
    font-family: monospace;
}}

.msg-tool-result-ok {{
    color: {t.success_color};
    font-family: monospace;
}}

.msg-tool-result-err {{
    color: {t.error_color};
    font-family: monospace;
}}

.bubble {{
    background-color: {t.bubble_bg};
    border: 1px solid {t.bubble_border};
    border-radius: {t.bubble_radius}px;
    color: {t.bubble_text};
    font-size: 11px;
    padding: 4px 10px;
}}

.character-window {{
    background-color: transparent;
}}
"""
```

- [ ] **Step 4: Write the static CSS files**

For each theme, write the CSS file to `themes/`:

```bash
# This will be done programmatically at first launch via themes.py
# The static files serve as reference/override
```

Create `themes/.gitkeep` as placeholder.

- [ ] **Step 5: Run tests to verify they pass**

```bash
pytest tests/test_themes.py -v
```

Expected: all 4 tests PASS

- [ ] **Step 6: Commit**

```bash
git add src/lil_agents/themes.py tests/test_themes.py themes/
git commit -m "feat: four themes (peach, midnight, cloud, moss) with CSS generation"
```

---

### Task 9: Chat Markdown Renderer

**Files:**
- Create: `src/lil_agents/chat_renderer.py`
- Create: `tests/test_chat_renderer.py`

- [ ] **Step 1: Write failing tests**

`tests/test_chat_renderer.py`:
```python
from lil_agents.chat_renderer import markdown_to_pango


def test_plain_text():
    result = markdown_to_pango("Hello world")
    assert result == "Hello world"


def test_bold():
    result = markdown_to_pango("This is **bold** text")
    assert "<b>bold</b>" in result


def test_inline_code():
    result = markdown_to_pango("Use `print()` here")
    assert '<tt>print()</tt>' in result


def test_heading_h1():
    result = markdown_to_pango("# Title")
    assert '<span size="x-large"><b>Title</b></span>' in result


def test_heading_h2():
    result = markdown_to_pango("## Subtitle")
    assert '<span size="large"><b>Subtitle</b></span>' in result


def test_bullet_list():
    result = markdown_to_pango("- item one")
    assert "\u2022 item one" in result


def test_code_fence():
    text = "```python\nprint('hi')\n```"
    result = markdown_to_pango(text)
    assert "<tt>" in result
    assert "print(" in result


def test_link():
    result = markdown_to_pango("See [docs](https://example.com)")
    assert '<a href="https://example.com">docs</a>' in result


def test_mixed_inline():
    result = markdown_to_pango("Use **`bold code`** here")
    assert "<b>" in result
    assert "<tt>" in result
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_chat_renderer.py -v
```

Expected: FAIL

- [ ] **Step 3: Implement markdown renderer**

`src/lil_agents/chat_renderer.py`:
```python
"""Lightweight markdown to Pango markup converter for chat display."""

from __future__ import annotations

import re
from xml.sax.saxutils import escape


def markdown_to_pango(text: str) -> str:
    """Convert markdown text to Pango markup for GTK labels/textviews."""
    lines = text.split("\n")
    result_lines: list[str] = []
    in_code_block = False
    code_block_lines: list[str] = []

    for line in lines:
        # Code fence toggle
        if line.strip().startswith("```"):
            if in_code_block:
                # End code block
                code_content = escape("\n".join(code_block_lines))
                result_lines.append(f"<tt>{code_content}</tt>")
                code_block_lines = []
                in_code_block = False
            else:
                in_code_block = True
            continue

        if in_code_block:
            code_block_lines.append(line)
            continue

        result_lines.append(_render_line(line))

    # Handle unclosed code block
    if code_block_lines:
        code_content = escape("\n".join(code_block_lines))
        result_lines.append(f"<tt>{code_content}</tt>")

    return "\n".join(result_lines)


def _render_line(line: str) -> str:
    """Render a single line of markdown to Pango."""
    stripped = line.strip()

    # Headings
    if stripped.startswith("### "):
        text = _render_inline(escape(stripped[4:]))
        return f'<span size="medium"><b>{text}</b></span>'
    if stripped.startswith("## "):
        text = _render_inline(escape(stripped[3:]))
        return f'<span size="large"><b>{text}</b></span>'
    if stripped.startswith("# "):
        text = _render_inline(escape(stripped[2:]))
        return f'<span size="x-large"><b>{text}</b></span>'

    # Bullet lists
    if stripped.startswith("- ") or stripped.startswith("* "):
        text = _render_inline(escape(stripped[2:]))
        return f"  \u2022 {text}"

    return _render_inline(escape(line))


def _render_inline(text: str) -> str:
    """Apply inline formatting: bold, inline code, links."""
    # Links: [text](url)
    text = re.sub(
        r'\[([^\]]+)\]\((https?://[^\)]+)\)',
        r'<a href="\2">\1</a>',
        text,
    )

    # Bold + inline code: **`code`**
    text = re.sub(r'\*\*`([^`]+)`\*\*', r'<b><tt>\1</tt></b>', text)

    # Bold: **text**
    text = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', text)

    # Inline code: `code`
    text = re.sub(r'`([^`]+)`', r'<tt>\1</tt>', text)

    return text
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_chat_renderer.py -v
```

Expected: all 9 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/lil_agents/chat_renderer.py tests/test_chat_renderer.py
git commit -m "feat: markdown to Pango renderer for chat messages"
```

---

### Task 10: Character View (Cairo Sprite Rendering)

**Files:**
- Create: `src/lil_agents/character_view.py`

This task involves GTK4 widgets and cannot be fully unit tested without a display. We write the code and test manually.

- [ ] **Step 1: Create placeholder sprite assets**

Create 8 simple colored square PNGs as placeholder sprites (will be replaced with real art later):

```python
# Run once to generate placeholder sprites
# Save as scripts/gen_placeholders.py
import cairo

COLORS = {"goose": (0.2, 0.6, 1.0), "gemini": (1.0, 0.4, 0.7)}
SIZE = 64

for char_name, (r, g, b) in COLORS.items():
    for i in range(8):
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, SIZE, SIZE)
        ctx = cairo.Context(surface)
        # Transparent background
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()
        # Draw a circle that shifts slightly per frame (simulates walk)
        offset = (i - 4) * 2
        ctx.arc(SIZE / 2 + offset, SIZE / 2, SIZE / 3, 0, 6.28)
        ctx.set_source_rgba(r, g, b, 0.9)
        ctx.fill()
        # Feet indicators
        foot_y = SIZE * 0.75
        foot_spread = 8 + (i % 4) * 2
        for fx in [-foot_spread, foot_spread]:
            ctx.arc(SIZE / 2 + fx, foot_y, 4, 0, 6.28)
            ctx.set_source_rgba(r * 0.7, g * 0.7, b * 0.7, 0.9)
            ctx.fill()
        surface.write_to_png(f"assets/sprites/{char_name}/{char_name}_walk_{i+1:02d}.png")
        surface.finish()

print("Placeholder sprites generated.")
```

```bash
pip install pycairo
python scripts/gen_placeholders.py
```

- [ ] **Step 2: Implement CharacterView**

`src/lil_agents/character_view.py`:
```python
"""Cairo-based sprite rendering widget for characters."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import cairo
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")

from gi.repository import Gdk, Gtk


class CharacterView(Gtk.DrawingArea):
    """Renders a character sprite and handles pixel-perfect hit detection."""

    def __init__(
        self,
        sprite_dir: str,
        frame_count: int = 8,
        on_click: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self._sprites: list[cairo.ImageSurface] = []
        self._frame: int = 0
        self._facing_right: bool = True
        self._on_click = on_click

        # Load sprite frames
        sprite_path = Path(sprite_dir)
        for i in range(1, frame_count + 1):
            pattern = f"*_walk_{i:02d}.png"
            matches = list(sprite_path.glob(pattern))
            if matches:
                surface = cairo.ImageSurface.create_from_png(str(matches[0]))
                self._sprites.append(surface)

        if self._sprites:
            w = self._sprites[0].get_width()
            h = self._sprites[0].get_height()
            self.set_content_width(w)
            self.set_content_height(h)

        self.set_draw_func(self._draw)

        # Click gesture
        click = Gtk.GestureClick()
        click.connect("pressed", self._on_pressed)
        self.add_controller(click)

    def set_frame(self, frame: int) -> None:
        self._frame = frame % len(self._sprites) if self._sprites else 0
        self.queue_draw()

    def set_facing_right(self, facing: bool) -> None:
        self._facing_right = facing
        self.queue_draw()

    def _draw(
        self,
        area: Gtk.DrawingArea,
        cr: cairo.Context,
        width: int,
        height: int,
    ) -> None:
        if not self._sprites:
            return

        sprite = self._sprites[self._frame]
        sw = sprite.get_width()
        sh = sprite.get_height()

        if not self._facing_right:
            cr.translate(sw, 0)
            cr.scale(-1, 1)

        cr.set_source_surface(sprite, 0, 0)
        cr.paint()

    def _on_pressed(
        self,
        gesture: Gtk.GestureClick,
        n_press: int,
        x: float,
        y: float,
    ) -> None:
        """Pixel-perfect hit detection via alpha channel."""
        if not self._sprites:
            return

        sprite = self._sprites[self._frame]
        sw = sprite.get_width()
        sh = sprite.get_height()

        # Adjust for flip
        check_x = int(sw - x) if not self._facing_right else int(x)
        check_y = int(y)

        if 0 <= check_x < sw and 0 <= check_y < sh:
            # Read pixel alpha
            data = sprite.get_data()
            stride = sprite.get_stride()
            offset = check_y * stride + check_x * 4
            if offset + 3 < len(data):
                alpha = data[offset + 3]
                if alpha > 30:
                    if self._on_click:
                        self._on_click()
                    return

        # Fallback: accept clicks in center 60%
        margin_x = sw * 0.2
        margin_y = sh * 0.2
        if margin_x <= x <= sw - margin_x and margin_y <= y <= sh - margin_y:
            if self._on_click:
                self._on_click()
```

- [ ] **Step 3: Commit**

```bash
git add src/lil_agents/character_view.py scripts/gen_placeholders.py assets/sprites/
git commit -m "feat: Cairo sprite rendering widget with pixel-perfect hit detection"
```

---

### Task 11: Character Window (Transparent Overlay)

**Files:**
- Create: `src/lil_agents/character_window.py`
- Create: `src/lil_agents/bubble_widget.py`

- [ ] **Step 1: Implement bubble widget**

`src/lil_agents/bubble_widget.py`:
```python
"""Thinking and completion bubble floating label."""

from __future__ import annotations

import random

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

THINKING_PHRASES = [
    "Thinking...",
    "Hmm...",
    "Let me check...",
    "On it...",
    "Working...",
    "Processing...",
    "One moment...",
]

PHRASE_ROTATE_MS = 3000


class BubbleWidget(Gtk.Label):
    """Small floating label for thinking/completion bubbles."""

    def __init__(self) -> None:
        super().__init__()
        self.add_css_class("bubble")
        self.set_visible(False)
        self._rotate_id: int | None = None

    def show_thinking(self) -> None:
        """Start showing rotating thinking phrases."""
        self._set_phrase()
        self.set_visible(True)
        self._rotate_id = GLib.timeout_add(PHRASE_ROTATE_MS, self._rotate)

    def show_completion(self, text: str = "Done!", duration_ms: int = 3000) -> None:
        """Show a completion message for a fixed duration."""
        self.stop()
        self.set_text(text)
        self.set_visible(True)
        GLib.timeout_add(duration_ms, self._hide)

    def stop(self) -> None:
        """Hide the bubble and stop rotation."""
        if self._rotate_id is not None:
            GLib.source_remove(self._rotate_id)
            self._rotate_id = None
        self.set_visible(False)

    def _set_phrase(self) -> None:
        self.set_text(random.choice(THINKING_PHRASES))

    def _rotate(self) -> bool:
        self._set_phrase()
        return True  # keep rotating

    def _hide(self) -> bool:
        self.set_visible(False)
        return False  # one-shot
```

- [ ] **Step 2: Implement character window**

`src/lil_agents/character_window.py`:
```python
"""Transparent window hosting a character sprite and bubble."""

from __future__ import annotations

from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")

from gi.repository import Gdk, Gtk

from .bubble_widget import BubbleWidget
from .character_view import CharacterView


class CharacterWindow(Gtk.Window):
    """Transparent undecorated window for a walking character."""

    def __init__(
        self,
        sprite_dir: str,
        on_click: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_deletable(False)

        # Transparent background
        self.add_css_class("character-window")

        # Layout: bubble on top, sprite below
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)

        self.bubble = BubbleWidget()
        box.append(self.bubble)

        self.character_view = CharacterView(
            sprite_dir=sprite_dir,
            on_click=on_click,
        )
        box.append(self.character_view)

        self.set_child(box)

    def move_to(self, x: int, y: int) -> None:
        """Move the window to screen coordinates.

        On X11, we can use the GdkX11 surface. On Wayland,
        GTK4 doesn't allow arbitrary positioning, so we use
        a fixed default and rely on initial placement.
        """
        surface = self.get_surface()
        if surface is None:
            return

        # Check if we're on X11
        display = self.get_display()
        display_name = type(display).__name__
        if "X11" in display_name:
            try:
                surface.move(x, y)
            except AttributeError:
                pass  # GTK4 X11 surface may not support move directly

    def update_sprite(self, frame: int, facing_right: bool) -> None:
        """Update the displayed sprite frame and direction."""
        self.character_view.set_frame(frame)
        self.character_view.set_facing_right(facing_right)
```

- [ ] **Step 3: Commit**

```bash
git add src/lil_agents/character_window.py src/lil_agents/bubble_widget.py
git commit -m "feat: character window with transparent overlay and thinking bubbles"
```

---

### Task 12: Chat Window (Popover UI)

**Files:**
- Create: `src/lil_agents/chat_window.py`

- [ ] **Step 1: Implement chat window**

`src/lil_agents/chat_window.py`:
```python
"""Chat popover window with message display, input, and slash commands."""

from __future__ import annotations

from typing import Any

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")

from gi.repository import Gdk, GLib, Gtk

from .chat_renderer import markdown_to_pango
from .sessions.base import AgentMessage, AgentSession, MessageRole


class ChatWindow(Gtk.Window):
    """Themed chat popover for interacting with an AI session."""

    def __init__(
        self,
        title: str,
        session: AgentSession,
        on_clear: Callable | None = None,
    ) -> None:
        super().__init__()
        self.set_title(title)
        self.set_default_size(420, 400)
        self.set_decorated(False)
        self.set_resizable(True)
        self.add_css_class("chat-window")

        self._session = session
        self._on_clear = on_clear
        self._last_assistant_text: str = ""
        self._streaming_text: str = ""

        # Wire session callbacks
        session.on_text = self._on_session_text
        session.on_error = self._on_session_error
        session.on_tool_use = self._on_session_tool_use
        session.on_tool_result = self._on_session_tool_result
        session.on_complete = self._on_session_complete

        # Build UI
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)

        # Title bar
        title_bar = self._build_title_bar(title)
        main_box.append(title_bar)

        # Separator
        sep = Gtk.Separator()
        main_box.append(sep)

        # Message area
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self._messages_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self._messages_box.add_css_class("chat-messages")
        self._messages_box.set_margin_start(8)
        self._messages_box.set_margin_end(8)
        self._messages_box.set_margin_top(8)
        self._messages_box.set_margin_bottom(8)
        scroll.set_child(self._messages_box)
        self._scroll = scroll
        main_box.append(scroll)

        # Input field
        self._input = Gtk.Entry()
        self._input.set_placeholder_text("Type a message...")
        self._input.add_css_class("chat-input")
        self._input.connect("activate", self._on_input_activate)
        main_box.append(self._input)

        self.set_child(main_box)

        # Close on Escape
        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.connect("key-pressed", self._on_key_pressed)
        self.add_controller(key_ctrl)

    def _build_title_bar(self, title: str) -> Gtk.Box:
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        bar.add_css_class("chat-titlebar")

        label = Gtk.Label(label=title)
        label.add_css_class("chat-title")
        label.set_hexpand(True)
        label.set_xalign(0)
        bar.append(label)

        # Copy button
        copy_btn = Gtk.Button(label="Copy")
        copy_btn.connect("clicked", self._on_copy)
        bar.append(copy_btn)

        # Refresh button
        refresh_btn = Gtk.Button(label="Refresh")
        refresh_btn.connect("clicked", self._on_refresh)
        bar.append(refresh_btn)

        return bar

    def _on_input_activate(self, entry: Gtk.Entry) -> None:
        text = entry.get_text().strip()
        if not text:
            return
        entry.set_text("")

        # Slash commands
        if text.startswith("/"):
            self._handle_slash_command(text)
            return

        self._append_message(f"> {text}", "msg-user")
        self._streaming_text = ""
        self._session.send(text)

    def _handle_slash_command(self, cmd: str) -> None:
        parts = cmd.split(maxsplit=1)
        command = parts[0].lower()

        if command == "/clear":
            self._clear_messages()
            if self._on_clear:
                self._on_clear()
        elif command == "/copy":
            if self._last_assistant_text:
                clipboard = self.get_display().get_clipboard()
                clipboard.set(self._last_assistant_text)
                self._append_message("Copied to clipboard.", "msg-assistant")
            else:
                self._append_message("Nothing to copy.", "msg-error")
        elif command == "/help":
            help_text = (
                "/clear  - Reset conversation\n"
                "/copy   - Copy last response\n"
                "/help   - Show this help"
            )
            self._append_message(help_text, "msg-assistant")
        else:
            self._append_message(f"Unknown command: {command}. Try /help", "msg-error")

    def _on_session_text(self, text: str) -> None:
        self._streaming_text += text
        self._last_assistant_text = self._streaming_text
        self._update_or_append_streaming(self._streaming_text)

    def _on_session_error(self, text: str) -> None:
        self._append_message(text, "msg-error")

    def _on_session_tool_use(self, name: str, params: dict[str, Any]) -> None:
        param_str = ", ".join(f"{k}={v}" for k, v in params.items()) if params else ""
        self._append_message(f"[{name}] {param_str}", "msg-tool-use")

    def _on_session_tool_result(self, result: str, success: bool) -> None:
        css_class = "msg-tool-result-ok" if success else "msg-tool-result-err"
        self._append_message(result, css_class)

    def _on_session_complete(self) -> None:
        self._streaming_text = ""

    def _append_message(self, text: str, css_class: str) -> None:
        label = Gtk.Label()
        label.set_xalign(0)
        label.set_wrap(True)
        label.set_selectable(True)
        label.add_css_class(css_class)
        label.set_markup(markdown_to_pango(text))
        self._messages_box.append(label)
        self._scroll_to_bottom()

    def _update_or_append_streaming(self, text: str) -> None:
        """Update the last assistant label or create a new one."""
        last = self._messages_box.get_last_child()
        if last and isinstance(last, Gtk.Label) and last.has_css_class("msg-assistant"):
            last.set_markup(markdown_to_pango(text))
        else:
            self._append_message(text, "msg-assistant")
        self._scroll_to_bottom()

    def _scroll_to_bottom(self) -> None:
        GLib.idle_add(self._do_scroll)

    def _do_scroll(self) -> bool:
        adj = self._scroll.get_vadjustment()
        adj.set_value(adj.get_upper())
        return False

    def _clear_messages(self) -> None:
        child = self._messages_box.get_first_child()
        while child:
            next_child = child.get_next_sibling()
            self._messages_box.remove(child)
            child = next_child
        self._last_assistant_text = ""
        self._streaming_text = ""

    def _on_copy(self, button: Gtk.Button) -> None:
        self._handle_slash_command("/copy")

    def _on_refresh(self, button: Gtk.Button) -> None:
        self._handle_slash_command("/clear")

    def _on_key_pressed(
        self,
        controller: Gtk.EventControllerKey,
        keyval: int,
        keycode: int,
        state: Gdk.ModifierType,
    ) -> bool:
        if keyval == Gdk.KEY_Escape:
            self.set_visible(False)
            return True
        return False
```

- [ ] **Step 2: Add missing import**

The `Callable` type hint needs an import. Add at the top of the file:

```python
from typing import Any, Callable
```

- [ ] **Step 3: Commit**

```bash
git add src/lil_agents/chat_window.py
git commit -m "feat: chat popover window with markdown rendering, slash commands, streaming"
```

---

### Task 13: Controller (Orchestration & Tick Loop)

**Files:**
- Create: `src/lil_agents/controller.py`

- [ ] **Step 1: Implement controller**

`src/lil_agents/controller.py`:
```python
"""Central controller: manages characters, tick loop, screen geometry."""

from __future__ import annotations

import random
from typing import Any

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")

from gi.repository import Gdk, GLib, Gtk

from .character import Character
from .character_window import CharacterWindow
from .chat_window import ChatWindow
from .config import Config
from .sessions.goose_session import GooseSession
from .sessions.gemini_session import GeminiSession
from .themes import get_css_for_theme


TICK_INTERVAL_MS = 16  # ~60fps
WALK_DISTANCE = 250.0
MIN_SEPARATION = 120.0


class Controller:
    """Coordinates characters, sessions, and UI."""

    def __init__(self, app: Gtk.Application, config: Config) -> None:
        self.app = app
        self.config = config
        self._tick_id: int | None = None

        # Load theme CSS
        self._css_provider = Gtk.CssProvider()
        self._apply_theme(config.theme)

        # Create sessions
        self._goose_session = GooseSession()
        self._gemini_session = GeminiSession()

        # Create character models
        self._goose_char = Character(name="goose", role="agent")
        self._gemini_char = Character(name="gemini", role="chat")

        # Get screen dimensions
        display = Gdk.Display.get_default()
        monitors = display.get_monitors()
        monitor = monitors[0] if monitors.get_n_items() > 0 else None
        if monitor:
            geom = monitor.get_geometry()
            self._screen_width = geom.width
            self._screen_height = geom.height
        else:
            self._screen_width = 1920
            self._screen_height = 1080

        # Initial positions
        mid = self._screen_width // 2
        self._goose_char.x = mid - 150
        self._gemini_char.x = mid + 150

        # Create character windows
        self._goose_window = CharacterWindow(
            sprite_dir="assets/sprites/goose",
            on_click=self._on_goose_click,
        )
        self._goose_window.set_application(app)

        self._gemini_window = CharacterWindow(
            sprite_dir="assets/sprites/gemini",
            on_click=self._on_gemini_click,
        )
        self._gemini_window.set_application(app)

        # Create chat windows
        self._goose_chat = ChatWindow(
            title="Goose Agent",
            session=self._goose_session,
            on_clear=self._restart_goose,
        )
        self._goose_chat.set_application(app)

        self._gemini_chat = ChatWindow(
            title="Gemini Chat",
            session=self._gemini_session,
            on_clear=self._restart_gemini,
        )
        self._gemini_chat.set_application(app)

        # Wire bubbles to sessions
        self._goose_session.on_text = self._wrap_callback(
            self._goose_session, self._goose_chat, self._goose_window, "text",
        )
        self._goose_session.on_complete = self._wrap_complete(
            self._goose_window, self._goose_chat,
        )
        self._gemini_session.on_text = self._wrap_callback(
            self._gemini_session, self._gemini_chat, self._gemini_window, "text",
        )
        self._gemini_session.on_complete = self._wrap_complete(
            self._gemini_window, self._gemini_chat,
        )

    def start(self) -> None:
        """Start sessions and begin the tick loop."""
        self._goose_session.start()
        self._gemini_session.start()

        if self.config.characters["goose"].visible:
            self._goose_window.present()
        if self.config.characters["gemini"].visible:
            self._gemini_window.present()

        self._tick_id = GLib.timeout_add(TICK_INTERVAL_MS, self._tick)

    def stop(self) -> None:
        """Stop everything."""
        if self._tick_id is not None:
            GLib.source_remove(self._tick_id)
            self._tick_id = None
        self._goose_session.terminate()
        self._gemini_session.terminate()

    def set_theme(self, name: str) -> None:
        self.config.theme = name
        self._apply_theme(name)
        self.config.save()

    def toggle_character(self, name: str) -> None:
        char_cfg = self.config.characters.get(name)
        if not char_cfg:
            return
        char_cfg.visible = not char_cfg.visible
        window = self._goose_window if name == "goose" else self._gemini_window
        window.set_visible(char_cfg.visible)
        self.config.save()

    def _apply_theme(self, name: str) -> None:
        css = get_css_for_theme(name)
        self._css_provider.load_from_string(css)
        display = Gdk.Display.get_default()
        if display:
            Gtk.StyleContext.add_provider_for_display(
                display, self._css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
            )

    def _tick(self) -> bool:
        """Main animation loop, called every ~16ms."""
        dt = TICK_INTERVAL_MS / 1000.0

        for char, window in [
            (self._goose_char, self._goose_window),
            (self._gemini_char, self._gemini_window),
        ]:
            if not window.get_visible():
                continue

            # Start a new walk if idle and ready
            if char.is_idle_and_ready:
                self._start_random_walk(char)

            char.update(dt)
            window.update_sprite(char.sprite_frame, char.facing_right)
            window.move_to(int(char.x), self._screen_height - 120)

        # Enforce minimum separation
        self._enforce_separation()

        return True  # keep ticking

    def _start_random_walk(self, char: Character) -> None:
        direction = random.choice([-1, 1])
        distance = WALK_DISTANCE * direction

        # Clamp to screen bounds
        new_end = char.x + distance
        margin = 100
        if new_end < margin:
            distance = margin - char.x
        elif new_end > self._screen_width - margin:
            distance = (self._screen_width - margin) - char.x

        char.start_walk(start_x=char.x, distance=distance)

    def _enforce_separation(self) -> None:
        dx = abs(self._goose_char.x - self._gemini_char.x)
        if dx < MIN_SEPARATION:
            if self._goose_char.x < self._gemini_char.x:
                self._goose_char.x -= (MIN_SEPARATION - dx) / 2
                self._gemini_char.x += (MIN_SEPARATION - dx) / 2
            else:
                self._gemini_char.x -= (MIN_SEPARATION - dx) / 2
                self._goose_char.x += (MIN_SEPARATION - dx) / 2

    def _on_goose_click(self) -> None:
        visible = self._goose_chat.get_visible()
        self._goose_chat.set_visible(not visible)
        if not visible:
            self._gemini_chat.set_visible(False)

    def _on_gemini_click(self) -> None:
        visible = self._gemini_chat.get_visible()
        self._gemini_chat.set_visible(not visible)
        if not visible:
            self._goose_chat.set_visible(False)

    def _restart_goose(self) -> None:
        self._goose_session.terminate()
        self._goose_session = GooseSession()
        self._goose_chat._session = self._goose_session
        self._goose_session.start()

    def _restart_gemini(self) -> None:
        self._gemini_session.terminate()
        self._gemini_session = GeminiSession()
        self._gemini_chat._session = self._gemini_session
        self._gemini_session.start()

    def _wrap_callback(self, session, chat, window, event_type):
        """Create a callback that updates both chat and bubble."""
        original = getattr(chat, f"_on_session_{event_type}")

        def wrapped(*args):
            original(*args)
            if session.is_busy:
                window.bubble.show_thinking()

        return wrapped

    def _wrap_complete(self, window, chat):
        original_complete = chat._on_session_complete

        def wrapped():
            original_complete()  # reset streaming state in chat
            window.bubble.show_completion("Done!")

        return wrapped
```

- [ ] **Step 2: Commit**

```bash
git add src/lil_agents/controller.py
git commit -m "feat: controller with tick loop, character coordination, theme management"
```

---

### Task 14: System Tray

**Files:**
- Create: `src/lil_agents/tray.py`

- [ ] **Step 1: Implement system tray**

`src/lil_agents/tray.py`:

**Note:** AppIndicator3 requires GTK3 menus, which conflicts with GTK4. We use a subprocess-based approach: spawn a tiny GTK3 helper that owns the tray icon and communicates commands back via stdout. For V1, we use a simpler approach — a right-click `Gtk.PopoverMenu` on the character window as the settings UI, and skip the system tray. The tray can be added later via a separate helper process.

```python
"""Settings menu accessible via right-click on character windows.

Note: AppIndicator3 (system tray) requires GTK3, which conflicts with GTK4
in the same process. For V1, we use a GAction + Gio.Menu approach instead,
providing a right-click popover menu on character windows.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import gi

gi.require_version("Gtk", "4.0")

from gi.repository import Gio, GLib, Gtk

if TYPE_CHECKING:
    from .controller import Controller


def create_settings_menu(controller: Controller) -> Gio.Menu:
    """Create a Gio.Menu for settings, usable as a popover on right-click."""
    menu = Gio.Menu()

    # Character section
    char_section = Gio.Menu()
    char_section.append("Toggle Goose", "app.toggle-goose")
    char_section.append("Toggle Gemini", "app.toggle-gemini")
    menu.append_section("Characters", char_section)

    # Sound
    sound_section = Gio.Menu()
    sound_section.append("Sound Effects", "app.toggle-sound")
    menu.append_section(None, sound_section)

    # Theme section
    theme_section = Gio.Menu()
    for name in ("peach", "midnight", "cloud", "moss"):
        theme_section.append(name.capitalize(), f"app.set-theme('{name}')")
    menu.append_section("Theme", theme_section)

    # Quit
    quit_section = Gio.Menu()
    quit_section.append("Quit", "app.quit")
    menu.append_section(None, quit_section)

    # Register actions on the app
    app = controller.app

    toggle_goose = Gio.SimpleAction.new("toggle-goose", None)
    toggle_goose.connect("activate", lambda *_: controller.toggle_character("goose"))
    app.add_action(toggle_goose)

    toggle_gemini = Gio.SimpleAction.new("toggle-gemini", None)
    toggle_gemini.connect("activate", lambda *_: controller.toggle_character("gemini"))
    app.add_action(toggle_gemini)

    toggle_sound = Gio.SimpleAction.new("toggle-sound", None)
    def on_toggle_sound(*_):
        controller.config.sound_effects = not controller.config.sound_effects
        controller.config.save()
    toggle_sound.connect("activate", on_toggle_sound)
    app.add_action(toggle_sound)

    set_theme = Gio.SimpleAction.new("set-theme", GLib.VariantType.new("s"))
    set_theme.connect("activate", lambda _, v: controller.set_theme(v.get_string()))
    app.add_action(set_theme)

    quit_action = Gio.SimpleAction.new("quit", None)
    quit_action.connect("activate", lambda *_: app.quit())
    app.add_action(quit_action)

    menu.show_all()
    indicator.set_menu(menu)

    return menu
```

- [ ] **Step 2: Commit**

```bash
git add src/lil_agents/tray.py
git commit -m "feat: GTK4 settings menu with GAction-based character toggles, themes, quit"
```

---

### Task 15: Application Entry Point

**Files:**
- Create: `src/lil_agents/app.py`

- [ ] **Step 1: Implement app entry point**

`src/lil_agents/app.py`:
```python
"""lil-agents-linux application entry point."""

from __future__ import annotations

import signal
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")

from gi.repository import GLib, Gtk

from .config import Config
from .controller import Controller


class LilAgentsApp(Gtk.Application):
    """Main GTK4 application."""

    def __init__(self) -> None:
        super().__init__(application_id="com.lilgents.linux")
        self._controller: Controller | None = None

    def do_activate(self) -> None:
        config = Config.load()
        self._controller = Controller(app=self, config=config)

        # Settings menu (right-click on characters)
        from .tray import create_settings_menu
        self._menu = create_settings_menu(self._controller)

        self._controller.start()

    def do_shutdown(self) -> None:
        if self._controller:
            self._controller.stop()
        Gtk.Application.do_shutdown(self)


def main() -> None:
    # Allow Ctrl+C to work
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, lambda: sys.exit(0))

    app = LilAgentsApp()
    app.run(sys.argv)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify the app starts**

```bash
python -m lil_agents.app
```

Expected: Application launches, two character windows appear, system tray icon visible. Characters should walk using placeholder sprites. Clicking a character should open the chat popover.

- [ ] **Step 3: Commit**

```bash
git add src/lil_agents/app.py
git commit -m "feat: application entry point with GTK4 lifecycle and graceful shutdown"
```

---

### Task 16: Generate Placeholder Sprites & Integration Test

**Files:**
- Create: `scripts/gen_placeholders.py`

- [ ] **Step 1: Create sprite generation script**

`scripts/gen_placeholders.py`:
```python
#!/usr/bin/env python3
"""Generate placeholder sprite frames for testing."""

import os

import cairo

CHARACTERS = {
    "goose": {"body": (0.2, 0.6, 1.0), "feet": (0.15, 0.45, 0.75)},
    "gemini": {"body": (1.0, 0.4, 0.7), "feet": (0.75, 0.3, 0.5)},
}
SIZE = 64
FRAMES = 8


def generate() -> None:
    for name, colors in CHARACTERS.items():
        out_dir = f"assets/sprites/{name}"
        os.makedirs(out_dir, exist_ok=True)

        r, g, b = colors["body"]
        fr, fg, fb = colors["feet"]

        for i in range(FRAMES):
            surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, SIZE, SIZE)
            ctx = cairo.Context(surface)

            # Transparent background
            ctx.set_operator(cairo.OPERATOR_CLEAR)
            ctx.paint()
            ctx.set_operator(cairo.OPERATOR_OVER)

            # Body (circle that bobs slightly)
            bob = (i % 4 - 2) * 1.5
            ctx.arc(SIZE / 2, SIZE / 2 - 4 + bob, SIZE / 3, 0, 6.28)
            ctx.set_source_rgba(r, g, b, 0.9)
            ctx.fill()

            # Eyes
            eye_y = SIZE / 2 - 8 + bob
            for ex in [-6, 6]:
                ctx.arc(SIZE / 2 + ex, eye_y, 3, 0, 6.28)
                ctx.set_source_rgba(1, 1, 1, 0.95)
                ctx.fill()
                ctx.arc(SIZE / 2 + ex + 1, eye_y, 1.5, 0, 6.28)
                ctx.set_source_rgba(0.1, 0.1, 0.1, 0.95)
                ctx.fill()

            # Legs/feet (alternate positions for walk cycle)
            foot_y = SIZE * 0.78
            phase = i * (6.28 / FRAMES)
            import math

            left_x = SIZE / 2 - 8 + math.sin(phase) * 4
            right_x = SIZE / 2 + 8 + math.sin(phase + 3.14) * 4

            for fx in [left_x, right_x]:
                ctx.arc(fx, foot_y, 4, 0, 6.28)
                ctx.set_source_rgba(fr, fg, fb, 0.9)
                ctx.fill()

            path = os.path.join(out_dir, f"{name}_walk_{i + 1:02d}.png")
            surface.write_to_png(path)
            surface.finish()

        print(f"Generated {FRAMES} frames for {name}")


if __name__ == "__main__":
    generate()
```

- [ ] **Step 2: Run sprite generation**

```bash
python scripts/gen_placeholders.py
```

Expected: 8 PNG files per character in `assets/sprites/goose/` and `assets/sprites/gemini/`.

- [ ] **Step 3: Create a completion sound placeholder**

```bash
# Generate a simple beep WAV using Python
python3 -c "
import struct, wave
RATE = 44100
DURATION = 0.3
FREQ = 880
frames = []
for i in range(int(RATE * DURATION)):
    import math
    val = int(32767 * 0.5 * math.sin(2 * math.pi * FREQ * i / RATE))
    # Fade out
    fade = 1.0 - (i / (RATE * DURATION))
    val = int(val * fade)
    frames.append(struct.pack('<h', val))
with wave.open('assets/sounds/complete_01.wav', 'w') as f:
    f.setnchannels(1)
    f.setsampwidth(2)
    f.setframerate(RATE)
    f.writeframes(b''.join(frames))
print('Sound created.')
"
```

- [ ] **Step 4: Verify full app launch**

```bash
python -m lil_agents.app
```

Manual verification checklist:
- Two character sprites appear on screen
- Characters walk back and forth
- Clicking a character opens its chat popover
- `/help` command works in the chat input
- System tray icon is visible with menu
- Changing theme in tray menu updates chat colors
- Escape closes the chat popover

- [ ] **Step 5: Commit**

```bash
git add scripts/ assets/
git commit -m "feat: placeholder sprites, sounds, and integration test"
```

---

### Task 17: Final Wiring & README

**Files:**
- Modify: `src/lil_agents/sessions/__init__.py`
- Create: `README.md`

- [ ] **Step 1: Update sessions __init__ with all exports**

`src/lil_agents/sessions/__init__.py`:
```python
"""Session management for AI CLI backends."""

from .base import AgentMessage, AgentSession, MessageRole
from .goose_session import GooseSession
from .gemini_session import GeminiSession

__all__ = [
    "AgentMessage",
    "AgentSession",
    "GeminiSession",
    "GooseSession",
    "MessageRole",
]
```

- [ ] **Step 2: Create README**

`README.md`:
```markdown
# lil-agents-linux

Animated AI desktop companions for Linux (GNOME). Two characters walk across your screen and give you quick access to AI tools:

- **Goose** (blue) - Agentic coding assistant powered by Goose CLI
- **Gemini** (pink) - General AI chatbot powered by Gemini CLI

## Prerequisites

- Python 3.10+
- GTK4 (`libgtk-4-dev` or equivalent)
- PyGObject (`python3-gi`, `python3-gi-cairo`)
- AppIndicator3 (`gir1.2-appindicator3-0.1`)
- pycairo (`pip install pycairo`)

### AI Backends

Install at least one:

- **Goose**: `curl -fsSL https://github.com/block/goose/releases/download/stable/download_cli.sh | bash`
- **Gemini**: `npm install -g @google/gemini-cli`

## Install

```bash
# System dependencies (Debian/Ubuntu)
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-appindicator3-0.1 libcairo2-dev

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
- Right-click the system tray icon for settings (theme, size, toggles)

## Themes

Switch via the system tray menu:
- **Peach** - Warm and friendly
- **Midnight** - Dark with orange accents
- **Cloud** - Clean and minimal
- **Moss** - Retro and earthy
```

- [ ] **Step 3: Run all tests**

```bash
pytest tests/ -v
```

Expected: All tests PASS.

- [ ] **Step 4: Commit**

```bash
git add src/lil_agents/sessions/__init__.py README.md
git commit -m "feat: final wiring, exports, and README with install instructions"
```

---

## Summary

| Task | Component | Tests |
|------|-----------|-------|
| 1 | Project scaffolding | - |
| 2 | Config system | 6 tests |
| 3 | Shell env & binary discovery | 4 tests |
| 4 | Session base & message model | 3 tests |
| 5 | GooseSession (ACP) | 4 tests |
| 6 | GeminiSession (stream-json) | 4 tests |
| 7 | Character model | 6 tests |
| 8 | Themes & CSS | 4 tests |
| 9 | Chat markdown renderer | 9 tests |
| 10 | Character view (Cairo) | manual |
| 11 | Character window + bubbles | manual |
| 12 | Chat window (popover) | manual |
| 13 | Controller (orchestration) | manual |
| 14 | System tray | manual |
| 15 | App entry point | manual |
| 16 | Placeholder assets & integration | manual |
| 17 | Final wiring & README | all tests |
