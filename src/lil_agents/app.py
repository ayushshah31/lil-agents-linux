"""Application entry point with GTK4 lifecycle and graceful shutdown."""
from __future__ import annotations

import signal
import sys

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
        # Load transparency CSS early — must be applied before any windows are created
        from gi.repository import Gdk
        transparency_css = Gtk.CssProvider()
        try:
            transparency_css.load_from_string("""
                window.background.overlay-window {
                    background: unset;
                }
                window.background.overlay-window drawingarea {
                    background: unset;
                }
            """)
        except TypeError:
            transparency_css.load_from_data(b"""
                window.background.overlay-window {
                    background: unset;
                }
                window.background.overlay-window drawingarea {
                    background: unset;
                }
            """)
        display = Gdk.Display.get_default()
        if display:
            Gtk.StyleContext.add_provider_for_display(
                display, transparency_css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1,
            )

        config = Config.load(DEFAULT_CONFIG_PATH)
        self._controller = Controller(app=self, config=config)

        from .tray import create_settings_menu
        self._menu = create_settings_menu(self._controller)

        self._controller.start()

    def do_shutdown(self) -> None:
        """Called on application shutdown. Stop controller gracefully."""
        if self._controller is not None:
            self._controller.stop()
            self._controller = None
        Gtk.Application.do_shutdown(self)


def main() -> int:
    """Entry point for the lil-agents application.

    Sets up SIGINT handling and runs the GTK application event loop.
    """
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
