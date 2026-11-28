import html
import re

LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
BOLD = re.compile(r"\*\*(.+?)\*\*")
ITALIC = re.compile(r"(?<!\w)_(.+?)_(?!\w)")
HEADING = re.compile(r"^#+ (.+)$")
TABLE_RULE = re.compile(r"^\|[\s|:-]+\|$")


def inline(text: str) -> str:
    text = LINK.sub(r"\1", html.escape(text, quote=False))
    return ITALIC.sub(r"<i>\1</i>", BOLD.sub(r"<b>\1</b>", text))


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def block(text: str) -> str:
    lines = text.splitlines()
    if heading := HEADING.match(lines[0]):
        return f"<h4>{inline(heading.group(1))}</h4>"
    if all(line.startswith("> ") for line in lines):
        return f"<blockquote>{inline(' '.join(line[2:] for line in lines))}</blockquote>"
    if all(line.startswith("- ") for line in lines):
        return "<ul>" + "".join(f"<li>{inline(line[2:])}</li>" for line in lines) + "</ul>"
    if all(line.startswith("|") for line in lines):
        rows = [line for line in lines if not TABLE_RULE.match(line)]
        return "<table>" + "".join(
            "<tr>" + "".join(f"<td>{inline(cell)}</td>" for cell in cells(row)) + "</tr>" for row in rows
        ) + "</table>"
    return f"<p>{inline(' '.join(lines))}</p>"


def to_html(markdown: str) -> str:
    return "".join(block(part.strip()) for part in re.split(r"\n\s*\n", markdown) if part.strip())
