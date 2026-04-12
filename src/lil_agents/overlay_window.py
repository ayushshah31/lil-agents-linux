"""Single overlay window for all characters.

NOTE: Characters render perfectly with background blending at this point.
Avoid modifying window opacity, CSS background properties, or adding
EventControllerMotion — previous attempts broke the rendering. Dock
integration should use a different approach (e.g., GNOME Shell extension).
"""
from __future__ import annotations

import subprocess

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gtk

from .overlay_canvas import OverlayCanvas

# Overlay window height
_OVERLAY_HEIGHT = 55


def _detect_dock_height() -> int:
    """Estimate GNOME dock height from icon size + padding."""
    try:
        result = subprocess.run(
            ["gsettings", "get",
             "org.gnome.shell.extensions.dash-to-dock", "dash-max-icon-size"],
            capture_output=True, text=True, timeout=2,
        )
        icon_size = int(result.stdout.strip())
        return icon_size + 20  # icon + padding/margins
    except Exception:
        return 70  # reasonable default


class OverlayWindow(Gtk.Window):
    """Full-width window positioned just above the GNOME dock."""

    def __init__(
        self,
        canvas: OverlayCanvas,
        screen_width: int,
        screen_height: int,
    ) -> None:
        super().__init__()
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_title("lil-agents")
        self.add_css_class("overlay-window")
        self.set_default_size(screen_width, _OVERLAY_HEIGHT)

        self._canvas = canvas
        self._screen_width = screen_width
        self._screen_height = screen_height
        self._dock_height = _detect_dock_height()

        self.set_child(canvas)

        # Try to use layer-shell for bottom anchoring
        self._try_layer_shell()

        # Position on X11 after window is mapped
        self.connect("realize", self._on_realize)

    @property
    def canvas(self) -> OverlayCanvas:
        return self._canvas

    def _get_target_monitor_x(self) -> int:
        """Find the X offset of the monitor with the mouse pointer."""
        try:
            # Get current pointer position
            result = subprocess.run(
                ["xdotool", "getmouselocation"],
                capture_output=True, text=True, timeout=2,
            )
            # Output: "x:2400 y:500 screen:0 window:12345"
            parts = result.stdout.strip().split()
            mouse_x = int(parts[0].split(":")[1])

            # Find which monitor the mouse is on
            result = subprocess.run(
                ["xrandr", "--listmonitors"],
                capture_output=True, text=True, timeout=2,
            )
            monitors = []
            for line in result.stdout.strip().split("\n")[1:]:  # skip header
                # Parse: "0: +*eDP-1-1 1920/344x1080/194+0+0"
                if "+" in line:
                    # Extract width and x offset
                    parts = line.split()
                    for p in parts:
                        if "/" in p and "x" in p and "+" in p:
                            # "1920/344x1080/194+1920+0"
                            dims_and_pos = p.split("+")
                            x_offset = int(dims_and_pos[-2])
                            width = int(dims_and_pos[0].split("/")[0])
                            monitors.append((x_offset, width))

            # Find which monitor contains the mouse
            for x_offset, width in monitors:
                if x_offset <= mouse_x < x_offset + width:
                    return x_offset

        except Exception:
            pass
        return 0  # fallback to primary

    def _position_with_xdotool(self, x: int, y: int) -> bool:
        """Use xdotool to move the window and set dock type. Returns False to not repeat."""
        try:
            result = subprocess.run(
                ["xdotool", "search", "--name", "^lil-agents$"],
                capture_output=True, text=True, timeout=2,
            )
            wids = result.stdout.strip().split("\n")
            if wids and wids[0].strip():
                wid = wids[0].strip()

                # Set window type to DOCK and skip taskbar/pager
                # so dash-to-dock intellihide ignores this window
                for prop, val in [
                    ("_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DOCK"),
                ]:
                    subprocess.run(
                        ["xprop", "-id", wid, "-f", prop, "32a", "-set", prop, val],
                        timeout=2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    )
                # Add skip-taskbar and below states
                subprocess.run(
                    ["xprop", "-id", wid, "-f", "_NET_WM_STATE", "32a",
                     "-set", "_NET_WM_STATE",
                     "_NET_WM_STATE_SKIP_TASKBAR, _NET_WM_STATE_SKIP_PAGER, _NET_WM_STATE_BELOW"],
                    timeout=2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )

                # Move to position
                subprocess.run(
                    ["xdotool", "windowmove", "--sync", wid, str(x), str(y)],
                    timeout=2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )

                print(f"[lil-agents] Moved window {wid} to ({x}, {y}), set as DOCK type")
        except Exception as e:
            print(f"[lil-agents] xdotool positioning failed: {e}")
        return False  # don't repeat

    def _try_layer_shell(self) -> None:
        """Try to use gtk4-layer-shell for Wayland bottom anchoring."""
        try:
            from ctypes import CDLL
            CDLL("libgtk4-layer-shell.so")
            import gi as _gi
            _gi.require_version("Gtk4LayerShell", "1.0")
            from gi.repository import Gtk4LayerShell as LayerShell

            if LayerShell.is_supported():
                LayerShell.init_for_window(self)
                LayerShell.set_layer(self, LayerShell.Layer.TOP)
                LayerShell.set_anchor(self, LayerShell.Edge.BOTTOM, True)
                LayerShell.set_anchor(self, LayerShell.Edge.LEFT, True)
                LayerShell.set_anchor(self, LayerShell.Edge.RIGHT, True)
                LayerShell.set_exclusive_zone(self, -1)
                LayerShell.set_keyboard_mode(self, LayerShell.KeyboardMode.NONE)
                LayerShell.set_namespace(self, "lil-agents")
                LayerShell.set_margin(self, LayerShell.Edge.BOTTOM, 0)
        except Exception:
            pass  # layer-shell not available, use fallback

    def _on_realize(self, widget) -> None:
        """Position window 100px from bottom using wmctrl/xdotool."""
        # Position above the dock zone. Dock is ~70px from bottom.
        # Place overlay so its bottom edge is above the dock top.
        y = self._screen_height - self._dock_height - _OVERLAY_HEIGHT - 10  # extra 10px gap above dock

        # Detect which monitor to use (prefer non-primary / external)
        monitor_x = self._get_target_monitor_x()

        # Schedule xdotool positioning after window is mapped
        from gi.repository import GLib
        print(f"[lil-agents] Target position: ({monitor_x}, {y})")
        GLib.timeout_add(1000, self._position_with_xdotool, monitor_x, y)
