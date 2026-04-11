"""Theme definitions and CSS generation for lil-agents UI."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    """A complete theme definition with colors and styling."""

    # Basic identification
    name: str

    # Popover styling (title bar, borders, etc.)
    popover_bg: str
    popover_border: str
    popover_border_width: str
    popover_radius: str
    popover_title_bar_bg: str
    popover_title_text: str
    popover_separator_color: str

    # Chat window styling
    chat_text_primary: str
    chat_text_dim: str
    chat_accent_color: str
    chat_error_color: str
    chat_success_color: str
    chat_input_bg: str
    chat_input_radius: str
    chat_font_family: str
    chat_font_size: str

    # Bubble styling (message bubbles)
    bubble_bg: str
    bubble_border: str
    bubble_text: str
    bubble_radius: str


# Define the four themes
PEACH = Theme(
    name="peach",
    # Popover: warm cream and rose tones
    popover_bg="#FFF5F0",
    popover_border="#E8CFCC",
    popover_border_width="1px",
    popover_radius="8px",
    popover_title_bar_bg="#F4D9D0",
    popover_title_text="#5A3A34",
    popover_separator_color="#DEB5A8",
    # Chat: warm palette
    chat_text_primary="#3D2A24",
    chat_text_dim="#8B6F66",
    chat_accent_color="#D97760",
    chat_error_color="#C84B31",
    chat_success_color="#9B6B3A",
    chat_input_bg="#FFEAE0",
    chat_input_radius="6px",
    chat_font_family="Sans",
    chat_font_size="11px",
    # Bubble: soft peachy tones
    bubble_bg="#F9E9E0",
    bubble_border="#E8CFCC",
    bubble_text="#3D2A24",
    bubble_radius="10px",
)

MIDNIGHT = Theme(
    name="midnight",
    # Popover: dark with orange accents
    popover_bg="#1A1A1A",
    popover_border="#2D2D2D",
    popover_border_width="1px",
    popover_radius="8px",
    popover_title_bar_bg="#252525",
    popover_title_text="#FF8C00",
    popover_separator_color="#333333",
    # Chat: dark with orange highlights
    chat_text_primary="#E0E0E0",
    chat_text_dim="#808080",
    chat_accent_color="#FF8C00",
    chat_error_color="#FF4444",
    chat_success_color="#66BB6A",
    chat_input_bg="#2D2D2D",
    chat_input_radius="6px",
    chat_font_family="Monospace",
    chat_font_size="11px",
    # Bubble: dark tones
    bubble_bg="#2D2D2D",
    bubble_border="#404040",
    bubble_text="#E0E0E0",
    bubble_radius="10px",
)

CLOUD = Theme(
    name="cloud",
    # Popover: light blue-gray
    popover_bg="#F0F4F8",
    popover_border="#D0DCE8",
    popover_border_width="1px",
    popover_radius="8px",
    popover_title_bar_bg="#E0EAF5",
    popover_title_text="#1E3A5F",
    popover_separator_color="#C4D7E8",
    # Chat: cool blue palette
    chat_text_primary="#1F2937",
    chat_text_dim="#6B7280",
    chat_accent_color="#2563EB",
    chat_error_color="#EF4444",
    chat_success_color="#10B981",
    chat_input_bg="#FFFFFF",
    chat_input_radius="6px",
    chat_font_family="Sans",
    chat_font_size="11px",
    # Bubble: soft blue tones
    bubble_bg="#E0EAF5",
    bubble_border="#D0DCE8",
    bubble_text="#1F2937",
    bubble_radius="10px",
)

MOSS = Theme(
    name="moss",
    # Popover: earthy green tones
    popover_bg="#F1F4ED",
    popover_border="#D4DCC8",
    popover_border_width="1px",
    popover_radius="8px",
    popover_title_bar_bg="#E8EFE0",
    popover_title_text="#3D5436",
    popover_separator_color="#C5D3BC",
    # Chat: earthy palette
    chat_text_primary="#2D3D2D",
    chat_text_dim="#6B7A66",
    chat_accent_color="#5A9B6B",
    chat_error_color="#C84B31",
    chat_success_color="#6BA86B",
    chat_input_bg="#FFFFFF",
    chat_input_radius="6px",
    chat_font_family="Serif",
    chat_font_size="11px",
    # Bubble: soft green tones
    bubble_bg="#E8EFE0",
    bubble_border="#D4DCC8",
    bubble_text="#2D3D2D",
    bubble_radius="10px",
)

# Registry of all themes
THEMES = {
    "peach": PEACH,
    "midnight": MIDNIGHT,
    "cloud": CLOUD,
    "moss": MOSS,
}


def parse_hex_color(hex_str: str) -> tuple:
    """Convert '#RRGGBB' to (r, g, b, a) floats for Cairo."""
    hex_str = hex_str.lstrip("#")
    r = int(hex_str[0:2], 16) / 255.0
    g = int(hex_str[2:4], 16) / 255.0
    b = int(hex_str[4:6], 16) / 255.0
    return (r, g, b, 1.0)


def get_theme(name: str) -> Theme:
    """Get a theme by name, falling back to peach if not found.

    Args:
        name: The theme name (peach, midnight, cloud, moss)

    Returns:
        The Theme object, or PEACH theme if name is not found
    """
    return THEMES.get(name, PEACH)


def get_css_for_theme(name: str) -> str:
    """Generate GTK4 CSS for a theme.

    Args:
        name: The theme name

    Returns:
        GTK4 CSS string with theme classes and colors
    """
    theme = get_theme(name)

    css = f"""
/* {theme.name} theme */

/* Chat window */
.chat-window {{
    background-color: {theme.popover_bg};
    color: {theme.chat_text_primary};
}}

/* Title bar */
.chat-titlebar {{
    background-color: {theme.popover_title_bar_bg};
    border-bottom: {theme.popover_border_width} solid {theme.popover_border};
}}

.chat-title {{
    color: {theme.popover_title_text};
    font-weight: bold;
}}

/* Message area */
.chat-messages {{
    background-color: {theme.popover_bg};
    color: {theme.chat_text_primary};
    padding: 8px;
}}

/* Input area */
.chat-input {{
    background-color: {theme.chat_input_bg};
    color: {theme.chat_text_primary};
    border-radius: {theme.chat_input_radius};
    font-family: {theme.chat_font_family};
    font-size: {theme.chat_font_size};
    border: 1px solid {theme.popover_border};
    padding: 8px;
}}

/* Message types */
.msg-user {{
    background-color: {theme.chat_accent_color};
    color: white;
    border-radius: {theme.bubble_radius};
    padding: 8px 12px;
    margin: 4px 0;
}}

.msg-assistant {{
    background-color: {theme.bubble_bg};
    color: {theme.bubble_text};
    border: 1px solid {theme.bubble_border};
    border-radius: {theme.bubble_radius};
    padding: 8px 12px;
    margin: 4px 0;
}}

.msg-error {{
    background-color: {theme.chat_error_color};
    color: white;
    border-radius: {theme.bubble_radius};
    padding: 8px 12px;
    margin: 4px 0;
}}

.msg-tool-use {{
    background-color: {theme.chat_input_bg};
    color: {theme.chat_text_dim};
    border-radius: {theme.bubble_radius};
    padding: 8px 12px;
    margin: 4px 0;
    font-family: Monospace;
    font-size: 10px;
}}

.msg-tool-result-ok {{
    background-color: {theme.chat_success_color};
    color: white;
    border-radius: {theme.bubble_radius};
    padding: 8px 12px;
    margin: 4px 0;
}}

.msg-tool-result-err {{
    background-color: {theme.chat_error_color};
    color: white;
    border-radius: {theme.bubble_radius};
    padding: 8px 12px;
    margin: 4px 0;
}}

/* Generic bubble */
.bubble {{
    background-color: {theme.bubble_bg};
    border: 1px solid {theme.bubble_border};
    color: {theme.bubble_text};
    border-radius: {theme.bubble_radius};
    padding: 8px 12px;
}}

/* Overlay window - must use 'unset' not 'transparent' for GTK4 */
window.background.overlay-window {{
    background: unset;
}}

/* Also unset DrawingArea background */
window.background.overlay-window drawingarea {{
    background: unset;
}}
"""
    return css
