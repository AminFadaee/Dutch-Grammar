import html
import re
from collections.abc import Callable
from itertools import count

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


def parts(markdown: str) -> list[list[str]]:
    return [part.strip().splitlines() for part in re.split(r"\n\s*\n", markdown) if part.strip()]


def is_quote(lines: list[str]) -> bool:
    return all(line.startswith("> ") for line in lines)


def is_list(lines: list[str]) -> bool:
    return all(line.startswith("- ") for line in lines)


def is_table(lines: list[str]) -> bool:
    return all(line.startswith("|") for line in lines)


def pattern_items(details: str) -> list[str]:
    items, headings = [], 0
    for lines in parts(details):
        if HEADING.match(lines[0]):
            headings += 1
            if headings > 1:
                break
        elif is_quote(lines):
            items.append(" ".join(line[2:] for line in lines))
        elif is_list(lines):
            items += [line[2:] for line in lines]
        elif not is_table(lines):
            items.append(" ".join(lines))
    return items


class Points:
    def __init__(self, applied: int | None = None):
        self.numbers = count()
        self.applied = applied

    def __call__(self) -> str:
        number = next(self.numbers)
        return f' data-point="{number}"' + (' class="applied"' if number == self.applied else "")


def unmarked() -> str:
    return ""


def block(lines: list[str], mark: Callable[[], str] = unmarked) -> str:
    if heading := HEADING.match(lines[0]):
        return f"<h4>{inline(heading.group(1))}</h4>"
    if is_quote(lines):
        return f"<blockquote{mark()}>{inline(' '.join(line[2:] for line in lines))}</blockquote>"
    if is_list(lines):
        return "<ul>" + "".join(f"<li{mark()}>{inline(line[2:])}</li>" for line in lines) + "</ul>"
    if is_table(lines):
        rows = [line for line in lines if not TABLE_RULE.match(line)]
        return "<table>" + "".join(
            "<tr>" + "".join(f"<td>{inline(cell)}</td>" for cell in cells(row)) + "</tr>" for row in rows
        ) + "</table>"
    return f"<p{mark()}>{inline(' '.join(lines))}</p>"


def to_html(markdown: str, points: Points | None = None) -> str:
    found, headings = [], 0
    for lines in parts(markdown):
        headings += bool(HEADING.match(lines[0]))
        found.append(block(lines, points if points and headings == 1 else unmarked))
    return "".join(found)
