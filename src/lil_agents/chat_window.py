"""Chat popover window with markdown rendering, slash commands, and streaming."""
from __future__ import annotations

from typing import Callable

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GLib, Gtk

from .chat_renderer import markdown_to_pango
from .sessions.base import AgentSession, MessageRole

_HELP_TEXT = """\
/clear  - Clear chat history
/copy   - Copy last message to clipboard
/help   - Show this help
"""


class ChatWindow(Gtk.Window):
    """420x400 undecorated chat window.

    Layout:
      - Title bar: title label + copy button + refresh button
      - ScrolledWindow with message Box (.chat-messages)
      - Entry (.chat-input)

    Supports slash commands: /clear, /copy, /help
    Streams text from session callbacks.
    """

    def __init__(
        self,
        title: str,
        session: AgentSession,
        on_clear: Callable | None = None,
        on_terminal: Callable | None = None,
    ) -> None:
        super().__init__()

        self._session = session
        self._on_clear_callback = on_clear
        self._on_terminal_callback = on_terminal
        self._current_assistant_label: Gtk.Label | None = None
        self._current_assistant_text: str = ""

        # Window setup
        self.set_default_size(420, 400)
        self.set_decorated(False)
        self.add_css_class("chat-window")
        self.set_visible(False)

        # Escape key closes window
        key_ctrl = Gtk.EventControllerKey.new()
        key_ctrl.connect("key-pressed", self._on_key_pressed)
        self.add_controller(key_ctrl)

        # Root vertical box
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        # --- Title bar ---
        title_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        title_bar.add_css_class("chat-titlebar")
        title_bar.set_margin_start(8)
        title_bar.set_margin_end(8)
        title_bar.set_margin_top(6)
        title_bar.set_margin_bottom(6)

        title_label = Gtk.Label(label=title)
        title_label.add_css_class("chat-title")
        title_label.set_hexpand(True)
        title_label.set_xalign(0.0)
        title_bar.append(title_label)

        # Make title bar draggable (window is undecorated)
        drag = Gtk.GestureDrag()
        drag.connect("drag-begin", self._on_drag_begin)
        drag.connect("drag-update", self._on_drag_update)
        title_bar.add_controller(drag)

        terminal_btn = Gtk.Button(label="Terminal")
        terminal_btn.connect("clicked", self._on_terminal_clicked)
        title_bar.append(terminal_btn)

        copy_btn = Gtk.Button(label="Copy")
        copy_btn.connect("clicked", self._on_copy_clicked)
        title_bar.append(copy_btn)

        refresh_btn = Gtk.Button(label="Refresh")
        refresh_btn.connect("clicked", self._on_refresh_clicked)
        title_bar.append(refresh_btn)

        root.append(title_bar)

        # Separator
        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        root.append(sep)

        # --- Message area ---
        self._scrolled = Gtk.ScrolledWindow()
        self._scrolled.set_vexpand(True)
        self._scrolled.set_hexpand(True)
        self._scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self._messages_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self._messages_box.add_css_class("chat-messages")
        self._messages_box.set_margin_start(8)
        self._messages_box.set_margin_end(8)
        self._messages_box.set_margin_top(8)
        self._messages_box.set_margin_bottom(8)

        self._scrolled.set_child(self._messages_box)
        root.append(self._scrolled)

        # Separator
        sep2 = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        root.append(sep2)

        # --- Input area ---
        input_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        input_box.set_margin_start(8)
        input_box.set_margin_end(8)
        input_box.set_margin_top(6)
        input_box.set_margin_bottom(6)

        self._entry = Gtk.Entry()
        self._entry.add_css_class("chat-input")
        self._entry.set_hexpand(True)
        self._entry.set_placeholder_text("Type a message…")
        self._entry.connect("activate", self._on_entry_activate)
        input_box.append(self._entry)

        root.append(input_box)

        # Wire up session callbacks
        self._wire_session()

    # ------------------------------------------------------------------
    # Session wiring
    # ------------------------------------------------------------------

    def _wire_session(self) -> None:
        """Attach session event callbacks."""
        self._session.on_text = self._on_session_text
        self._session.on_error = self._on_session_error
        self._session.on_tool_use = self._on_session_tool_use
        self._session.on_tool_result = self._on_session_tool_result
        self._session.on_complete = self._on_session_complete

    def wrap_on_text(self, extra: Callable[[str], None]) -> None:
        """Add an extra callback on top of the existing on_text handler."""
        original = self._session.on_text

        def combined(text: str) -> None:
            if original:
                original(text)
            extra(text)

        self._session.on_text = combined

    def wrap_on_complete(self, extra: Callable[[], None]) -> None:
        """Add an extra callback on top of the existing on_complete handler."""
        original = self._session.on_complete

        def combined() -> None:
            if original:
                original()
            extra()

        self._session.on_complete = combined

    # ------------------------------------------------------------------
    # Session callbacks (run on main thread via GLib.idle_add from sessions)
    # ------------------------------------------------------------------

    def _on_session_text(self, text: str) -> None:
        """Accumulate streaming text into the current assistant label."""
        if self._current_assistant_label is None:
            self._current_assistant_text = text
            label = self._make_message_label(text, MessageRole.ASSISTANT)
            self._messages_box.append(label)
            self._current_assistant_label = label
        else:
            self._current_assistant_text += text
            try:
                markup = markdown_to_pango(self._current_assistant_text)
                self._current_assistant_label.set_markup(markup)
            except Exception:
                self._current_assistant_label.set_text(self._current_assistant_text)
        self._scroll_to_bottom()

    def _on_session_error(self, text: str) -> None:
        """Show error message."""
        self._current_assistant_label = None
        self._current_assistant_text = ""
        label = self._make_message_label(f"Error: {text}", MessageRole.ERROR)
        self._messages_box.append(label)
        self._scroll_to_bottom()

    def _on_session_tool_use(self, name: str, params: dict) -> None:
        """Show tool use message."""
        params_str = ", ".join(f"{k}={v}" for k, v in (params or {}).items())
        text = f"[tool] {name}({params_str})"
        label = self._make_message_label(text, MessageRole.TOOL_USE)
        self._messages_box.append(label)
        self._scroll_to_bottom()

    def _on_session_tool_result(self, result: str, success: bool) -> None:
        """Show tool result message."""
        role = MessageRole.TOOL_RESULT
        prefix = "" if success else "[error] "
        label = self._make_message_label(f"{prefix}{result}", role)
        # Apply specific CSS class based on success
        if success:
            label.add_css_class("msg-tool-result-ok")
        else:
            label.add_css_class("msg-tool-result-err")
        self._messages_box.append(label)
        self._scroll_to_bottom()

    def _on_session_complete(self) -> None:
        """Reset the streaming assistant label after completion."""
        self._current_assistant_label = None
        self._current_assistant_text = ""

    # ------------------------------------------------------------------
    # Input handling
    # ------------------------------------------------------------------

    def _on_entry_activate(self, entry: Gtk.Entry) -> None:
        """Handle Enter key in the text entry."""
        text = entry.get_text().strip()
        if not text:
            return
        entry.set_text("")

        if text.startswith("/"):
            self._handle_slash_command(text)
        else:
            self._send_user_message(text)

    def _handle_slash_command(self, command: str) -> None:
        """Handle slash commands: /clear, /copy, /help."""
        cmd = command.strip().lower()

        if cmd == "/clear":
            self._clear_messages()
            if self._on_clear_callback:
                self._on_clear_callback()

        elif cmd == "/copy":
            self._copy_last_message()

        elif cmd == "/help":
            self._show_info_message(_HELP_TEXT)

        else:
            self._show_info_message(f"Unknown command: {command}\nType /help for help.")

    def _send_user_message(self, text: str) -> None:
        """Display user message and send to session."""
        # Reset streaming state
        self._current_assistant_label = None
        self._current_assistant_text = ""

        label = self._make_message_label(text, MessageRole.USER)
        self._messages_box.append(label)
        self._scroll_to_bottom()

        self._session.send(text)

    # ------------------------------------------------------------------
    # Message display helpers
    # ------------------------------------------------------------------

    def _make_message_label(self, text: str, role: MessageRole) -> Gtk.Label:
        """Create a styled label for a message."""
        label = Gtk.Label()
        label.set_wrap(True)
        label.set_xalign(0.0)
        label.set_selectable(True)
        label.set_hexpand(True)

        # Try to render markup for assistant messages
        if role == MessageRole.ASSISTANT:
            try:
                markup = markdown_to_pango(text)
                label.set_markup(markup)
            except Exception:
                label.set_text(text)
        else:
            label.set_text(text)

        # Apply CSS class based on role
        css_map = {
            MessageRole.USER: "msg-user",
            MessageRole.ASSISTANT: "msg-assistant",
            MessageRole.ERROR: "msg-error",
            MessageRole.TOOL_USE: "msg-tool-use",
            MessageRole.TOOL_RESULT: "msg-tool-result-ok",
        }
        css_class = css_map.get(role)
        if css_class:
            label.add_css_class(css_class)

        return label

    def _show_info_message(self, text: str) -> None:
        """Show an informational message in the chat."""
        label = Gtk.Label(label=text)
        label.set_wrap(True)
        label.set_xalign(0.0)
        label.add_css_class("msg-assistant")
        self._messages_box.append(label)
        self._scroll_to_bottom()

    def _clear_messages(self) -> None:
        """Remove all messages from the message box."""
        child = self._messages_box.get_first_child()
        while child is not None:
            next_child = child.get_next_sibling()
            self._messages_box.remove(child)
            child = next_child
        self._current_assistant_label = None
        self._current_assistant_text = ""

    def _copy_last_message(self) -> None:
        """Copy the last assistant message text to the clipboard."""
        # Walk children in reverse to find last assistant label
        last_text = None
        child = self._messages_box.get_last_child()
        while child is not None:
            if isinstance(child, Gtk.Label) and child.has_css_class("msg-assistant"):
                last_text = child.get_text()
                break
            child = child.get_prev_sibling()

        if last_text:
            display = Gdk.Display.get_default()
            if display is not None:
                clipboard = display.get_clipboard()
                clipboard.set(last_text)

    def _scroll_to_bottom(self) -> None:
        """Schedule a scroll to the bottom of the message area."""
        GLib.idle_add(self._do_scroll_to_bottom)

    def _do_scroll_to_bottom(self) -> bool:
        """Perform the scroll to bottom."""
        adj = self._scrolled.get_vadjustment()
        adj.set_value(adj.get_upper() - adj.get_page_size())
        return False  # don't repeat

    # ------------------------------------------------------------------
    # Key handling
    # ------------------------------------------------------------------

    def _on_key_pressed(
        self,
        ctrl: Gtk.EventControllerKey,
        keyval: int,
        keycode: int,
        state,
    ) -> bool:
        """Close window on Escape."""
        if keyval == Gdk.KEY_Escape:
            self.set_visible(False)
            return True
        return False

    # ------------------------------------------------------------------
    # Button callbacks
    # ------------------------------------------------------------------

    def _on_copy_clicked(self, btn: Gtk.Button) -> None:
        """Copy button in title bar."""
        self._copy_last_message()

    def _on_refresh_clicked(self, btn: Gtk.Button) -> None:
        """Refresh button: clear messages and restart session."""
        self._clear_messages()
        if self._on_clear_callback:
            self._on_clear_callback()

    def _on_terminal_clicked(self, btn: Gtk.Button) -> None:
        """Launch the CLI in a system terminal."""
        if self._on_terminal_callback:
            self._on_terminal_callback()
            self.set_visible(False)

    # ------------------------------------------------------------------
    # Window dragging (title bar)
    # ------------------------------------------------------------------

    def _on_drag_begin(self, gesture, start_x, start_y) -> None:
        """Begin dragging — initiate a window move via the surface."""
        try:
            native = self.get_native()
            if native is None:
                return
            surface = native.get_surface()
            if surface is None:
                return
            # GTK4 translate_coordinates returns (x, y) not (success, x, y)
            coords = gesture.get_widget().translate_coordinates(native, start_x, start_y)
            if coords is None:
                return
            wx, wy = coords[0], coords[1]
            surface.begin_move(
                gesture.get_device(),
                gesture.get_current_button(),
                wx, wy,
                gesture.get_current_event_time(),
            )
        except Exception:
            pass

    def _on_drag_update(self, gesture, offset_x, offset_y) -> None:
        """No-op — the window manager handles the move after begin_move."""
        pass
