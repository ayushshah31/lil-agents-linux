"""Tests for markdown to Pango rendering."""
from lil_agents.chat_renderer import markdown_to_pango


def test_plain_text():
    """Test plain text passes through unchanged."""
    assert markdown_to_pango("Hello world") == "Hello world"


def test_bold():
    """Test bold markdown is converted to Pango bold."""
    result = markdown_to_pango("This is **bold** text")
    assert "<b>bold</b>" in result


def test_inline_code():
    """Test inline code markdown is converted to Pango monospace."""
    result = markdown_to_pango("Use `print()` here")
    assert '<tt>print()</tt>' in result


def test_heading_h1():
    """Test H1 heading markdown is converted to large bold text."""
    result = markdown_to_pango("# Title")
    assert '<span size="x-large"><b>Title</b></span>' in result


def test_heading_h2():
    """Test H2 heading markdown is converted to large bold text."""
    result = markdown_to_pango("## Subtitle")
    assert '<span size="large"><b>Subtitle</b></span>' in result


def test_bullet_list():
    """Test bullet list markdown is converted with bullet character."""
    result = markdown_to_pango("- item one")
    assert "\u2022 item one" in result


def test_code_fence():
    """Test code fence markdown preserves content in monospace."""
    result = markdown_to_pango("```python\nprint('hi')\n```")
    assert "<tt>" in result and "print(" in result


def test_link():
    """Test markdown link is converted to Pango hyperlink."""
    result = markdown_to_pango("See [docs](https://example.com)")
    assert '<a href="https://example.com">docs</a>' in result


def test_mixed_inline():
    """Test bold and code together work correctly."""
    result = markdown_to_pango("Use **`bold code`** here")
    assert "<b>" in result and "<tt>" in result
