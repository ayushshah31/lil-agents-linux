"""Application entry point with GTK4 lifecycle and graceful shutdown."""
from __future__ import annotations

import os
import signal
import sys
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import GLib, Gtk

from .config import Config, DEFAULT_CONFIG_PATH
from .controller import Controller


class LilAgentsApp(Gtk.Application):
    """Main GTK4 application class for lil-agents-linux."""

    def __init__(self) -> None:
        super().__init__(application_id="com.lilgents.linux")
        self._controller: Controller | None = None
        self._menu = None

    def do_activate(self) -> None:
        """Called when the application is activated. Set up controller and start."""
        config = Config.load(DEFAULT_CONFIG_PATH)
        self._controller = Controller(app=self, config=config)

        from .tray import create_settings_menu
        self._menu = create_settings_menu(self._controller)
        self._controller.attach_menu(self._menu)

        self._controller.start()

    def do_shutdown(self) -> None:
        """Called on application shutdown. Stop controller gracefully."""
        if self._controller is not None:
            self._controller.stop()
            self._controller = None
        Gtk.Application.do_shutdown(self)


def _load_dotenv() -> None:
    """Load .env file from the project root if it exists."""
    env_path = Path(__file__).resolve().parent.parent.parent / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip("'\"")
        if key and key not in os.environ:  # don't override existing env vars
            os.environ[key] = value


def main() -> int:
    """Entry point for the lil-agents application.

    Sets up SIGINT handling and runs the GTK application event loop.
    """
    _load_dotenv()

    # Allow Ctrl+C to exit cleanly
    GLib.unix_signal_add(
        GLib.PRIORITY_DEFAULT,
        signal.SIGINT,
        lambda: sys.exit(0),
    )

    app = LilAgentsApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
