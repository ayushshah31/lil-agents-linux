"""Markdown to Pango markup renderer for chat messages."""
import re
from xml.sax.saxutils import escape


def markdown_to_pango(text: str) -> str:
    """Convert markdown to Pango markup for GTK labels.

    Supports:
    - Headings: # H1, ## H2, ### H3
    - Bold: **text**
    - Inline code: `text`
    - Links: [text](url)
    - Code fences: ```code```
    - Bullet lists: - or * at start of line

    Args:
        text: Markdown text to convert

    Returns:
        Text with Pango markup applied
    """
    lines = text.split("\n")
    result_lines = []
    in_code_fence = False
    code_fence_content = []

    for line in lines:
        # Check for code fence markers
        if line.strip().startswith("```"):
            if in_code_fence:
                # End of code fence
                in_code_fence = False
                # Join code content, escape, and wrap in <tt>
                code_text = escape("\n".join(code_fence_content))
                result_lines.append(f"<tt>{code_text}</tt>")
                code_fence_content = []
            else:
                # Start of code fence
                in_code_fence = True
                code_fence_content = []
            continue

        if in_code_fence:
            # Accumulate code content
            code_fence_content.append(line)
            continue

        # Not in code fence, process normal lines
        processed_line = _process_line(line)
        result_lines.append(processed_line)

    return "\n".join(result_lines)


def _process_line(line: str) -> str:
    """Process a single line of markdown (not in code fence).

    Args:
        line: A single line of markdown

    Returns:
        Line with Pango markup applied
    """
    # Handle headings first (before escaping)
    h1_match = re.match(r"^#\s+(.+)$", line)
    if h1_match:
        text = escape(h1_match.group(1))
        return f'<span size="x-large"><b>{text}</b></span>'

    h2_match = re.match(r"^##\s+(.+)$", line)
    if h2_match:
        text = escape(h2_match.group(1))
        return f'<span size="large"><b>{text}</b></span>'

    h3_match = re.match(r"^###\s+(.+)$", line)
    if h3_match:
        text = escape(h3_match.group(1))
        return f'<span size="medium"><b>{text}</b></span>'

    # Handle bullet lists
    bullet_match = re.match(r"^[-*]\s+(.+)$", line)
    if bullet_match:
        line = f"  \u2022 {bullet_match.group(1)}"

    # Apply inline formatting to the (potentially modified) line
    line = _apply_inline_formatting(line)
    return line


def _apply_inline_formatting(text: str) -> str:
    """Apply inline markdown formatting (bold, code, links).

    Processing order:
    1. Links: [text](url)
    2. Bold+code combo: **`text`**
    3. Bold: **text**
    4. Inline code: `text`

    Args:
        text: Text to process

    Returns:
        Text with Pango markup applied
    """
    # First escape the text for XML safety
    text = escape(text)

    # 1. Process links: [text](url)
    # We need to unescape the content after escaping for link processing
    link_pattern = r"\[([^\]]+)\]\(([^)]+)\)"

    def replace_link(match):
        link_text = match.group(1)
        url = match.group(2)
        # Don't double-escape - text is already escaped, url shouldn't need escaping
        return f'<a href="{url}">{link_text}</a>'

    text = re.sub(link_pattern, replace_link, text)

    # 2. Process bold+code combo: **`text`** or `**text**`
    # This must be done before processing bold and code separately
    bold_code_pattern = r"\*\*`([^`]+)`\*\*|`\*\*([^*]+)\*\*`"

    def replace_bold_code(match):
        if match.group(1):
            inner = match.group(1)
        else:
            inner = match.group(2)
        return f"<b><tt>{inner}</tt></b>"

    text = re.sub(bold_code_pattern, replace_bold_code, text)

    # 3. Process bold: **text**
    bold_pattern = r"\*\*([^*]+)\*\*"

    def replace_bold(match):
        return f"<b>{match.group(1)}</b>"

    text = re.sub(bold_pattern, replace_bold, text)

    # 4. Process inline code: `text`
    code_pattern = r"`([^`]+)`"

    def replace_code(match):
        return f"<tt>{match.group(1)}</tt>"

    text = re.sub(code_pattern, replace_code, text)

    return text
