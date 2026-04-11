"""Settings menu using Gio.Menu and GAction (GTK4-native, no GTK3 conflict)."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk


def create_settings_menu(controller) -> Gio.Menu:
    """Build a Gio.Menu and register GActions on controller.app.

    Sections:
      - Characters: toggle-goose, toggle-gemini
      - Sound: toggle-sound
      - Theme: set-theme (string parameter)
      - App: quit

    Args:
        controller: The Controller instance (must have .app: Gtk.Application,
                    .config, .toggle_character(), .set_theme())

    Returns:
        A Gio.Menu suitable for use with Gtk.PopoverMenu.
    """
    app: Gtk.Application = controller.app

    # --- toggle-goose ---
    action_goose = Gio.SimpleAction.new("toggle-goose", None)
    action_goose.connect("activate", lambda a, p: controller.toggle_character("goose"))
    app.add_action(action_goose)

    # --- toggle-gemini ---
    action_gemini = Gio.SimpleAction.new("toggle-gemini", None)
    action_gemini.connect(
        "activate", lambda a, p: controller.toggle_character("gemini")
    )
    app.add_action(action_gemini)

    # --- toggle-sound ---
    # Use a stateful boolean action
    sound_state = GLib.Variant.new_boolean(
        getattr(getattr(controller, "config", None), "sound_effects", True)
    )
    action_sound = Gio.SimpleAction.new_stateful(
        "toggle-sound", None, sound_state
    )

    def _on_toggle_sound(action: Gio.SimpleAction, param) -> None:
        current = action.get_state().get_boolean()
        new_state = not current
        action.set_state(GLib.Variant.new_boolean(new_state))
        if hasattr(controller, "config"):
            controller.config.sound_effects = new_state
            try:
                from .config import DEFAULT_CONFIG_PATH
                controller.config.save(DEFAULT_CONFIG_PATH)
            except Exception:
                pass

    action_sound.connect("activate", _on_toggle_sound)
    app.add_action(action_sound)

    # --- set-theme (string parameter) ---
    action_theme = Gio.SimpleAction.new(
        "set-theme", GLib.VariantType.new("s")
    )
    action_theme.connect(
        "activate",
        lambda a, p: controller.set_theme(p.get_string()),
    )
    app.add_action(action_theme)

    # --- quit ---
    action_quit = Gio.SimpleAction.new("quit", None)
    action_quit.connect("activate", lambda a, p: app.quit())
    app.add_action(action_quit)

    # ------------------------------------------------------------------
    # Build menu structure
    # ------------------------------------------------------------------
    menu = Gio.Menu()

    # Characters section
    char_section = Gio.Menu()
    char_section.append("Show/Hide Goose", "app.toggle-goose")
    char_section.append("Show/Hide Gemini", "app.toggle-gemini")
    menu.append_section("Characters", char_section)

    # Sound section
    sound_section = Gio.Menu()
    sound_section.append("Toggle Sound", "app.toggle-sound")
    menu.append_section("Sound", sound_section)

    # Theme section
    theme_section = Gio.Menu()
    for theme_name in ("peach", "midnight", "cloud", "moss"):
        label = theme_name.capitalize()
        item = Gio.MenuItem.new(label, None)
        item.set_action_and_target_value(
            "app.set-theme", GLib.Variant.new_string(theme_name)
        )
        theme_section.append_item(item)
    menu.append_section("Theme", theme_section)

    # Quit section
    quit_section = Gio.Menu()
    quit_section.append("Quit", "app.quit")
    menu.append_section(None, quit_section)

    return menu
