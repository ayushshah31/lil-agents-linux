"""Tests for the themes system."""
from lil_agents.themes import THEMES, Theme, get_theme, get_css_for_theme


def test_all_themes_exist():
    """Test that all required themes are defined."""
    assert "peach" in THEMES
    assert "midnight" in THEMES
    assert "cloud" in THEMES
    assert "moss" in THEMES


def test_get_theme():
    """Test get_theme returns correct theme with all required properties."""
    theme = get_theme("midnight")
    assert theme.name == "midnight"
    assert theme.popover_bg is not None
    assert theme.popover_border is not None
    assert theme.popover_border_width is not None
    assert theme.popover_radius is not None
    assert theme.popover_title_bar_bg is not None
    assert theme.popover_title_text is not None
    assert theme.popover_separator_color is not None
    assert theme.chat_text_primary is not None
    assert theme.chat_text_dim is not None
    assert theme.chat_accent_color is not None
    assert theme.chat_error_color is not None
    assert theme.chat_success_color is not None
    assert theme.chat_input_bg is not None
    assert theme.chat_input_radius is not None
    assert theme.chat_font_family is not None
    assert theme.chat_font_size is not None
    assert theme.bubble_bg is not None
    assert theme.bubble_border is not None
    assert theme.bubble_text is not None
    assert theme.bubble_radius is not None


def test_get_theme_fallback():
    """Test get_theme falls back to peach for nonexistent theme."""
    theme = get_theme("nonexistent")
    assert theme.name == "peach"


def test_css_generation():
    """Test CSS generation produces valid GTK4 CSS."""
    css = get_css_for_theme("peach")
    assert "background-color" in css
    assert "color" in css
    assert len(css) > 100
    # Check for expected CSS classes
    assert ".chat-window" in css
    assert ".chat-titlebar" in css
    assert ".chat-title" in css
    assert ".chat-messages" in css
    assert ".chat-input" in css
    assert ".msg-user" in css
    assert ".msg-assistant" in css
    assert ".msg-error" in css
    assert ".msg-tool-use" in css
    assert ".msg-tool-result-ok" in css
    assert ".msg-tool-result-err" in css
    assert ".bubble" in css
    assert ".character-window" in css
