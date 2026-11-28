import json
import re
import time
from dataclasses import dataclass
from pathlib import Path


GRAMMAR_URL = "https://www.dutchfluency.com/grammar"
INDEX_URL = f"{GRAMMAR_URL}/index.md"
LICENSE = "CC BY-SA 4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
CREDIT = f"Dutch Fluency Grammar, {GRAMMAR_URL}"
CHAPTER = re.compile(r"^## (.+)$")
ENTRY = re.compile(r"^- \[(?P<title>.+)\]\((?P<url>https://www\.dutchfluency\.com/grammar/(?P<slug>[\w-]+)\.md)\) \((?P<level>[ABC][12])\)")
FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
FIELD = re.compile(r"^(\w+): (.*)$")
HEADING = re.compile(r"^# ", re.MULTILINE)
SECTION = re.compile(r"^## (.+)$", re.MULTILINE)
DETAIL_SECTIONS = ("The pattern", "Examples", "Why it works this way", "Watch out")
POLITE_DELAY = 0.5


class LicenseError(ValueError):
    pass


@dataclass(frozen=True)
class Rule:
    slug: str
    title: str
    level: str
    chapter: str
    updated: str
    license: str
    summary: str
    details: str

    @property
    def url(self) -> str:
        return f"{GRAMMAR_URL}/{self.slug}"


@dataclass(frozen=True)
class Listing:
    slug: str
    title: str
    level: str
    chapter: str
    url: str


def parse_index(text: str) -> list[Listing]:
    listings, chapter = [], None
    for line in text.splitlines():
        if match := CHAPTER.match(line):
            chapter = match.group(1)
        elif (match := ENTRY.match(line)) and chapter:
            listings.append(Listing(match["slug"], match["title"], match["level"], chapter, match["url"]))
    return listings


def front_matter(text: str) -> dict[str, str]:
    match = FRONT_MATTER.match(text)
    if not match:
        return {}
    return {field[1]: unquoted(field[2]) for line in match.group(1).splitlines() if (field := FIELD.match(line))}


def unquoted(value: str) -> str:
    return json.loads(value) if value.startswith('"') else value


def opening_paragraph(text: str) -> str:
    body = FRONT_MATTER.sub("", text)
    heading = HEADING.search(body)
    if not heading:
        return ""
    paragraphs = body[heading.start():].split("\n\n")
    return next((" ".join(paragraph.split()) for paragraph in paragraphs[1:] if paragraph.strip()), "")


def sections(text: str, names: tuple[str, ...]) -> str:
    found = {}
    headings = list(SECTION.finditer(text))
    for heading, following in zip(headings, [*headings[1:], None]):
        end = following.start() if following else len(text)
        found[heading.group(1)] = text[heading.start():end].strip()
    return "\n\n".join(found[name] for name in names if name in found)


def license_name(value: str) -> str:
    return value.split(" (", 1)[0]


def to_rule(listing: Listing, fields: dict[str, str], summary: str = "", details: str = "") -> Rule:
    license_ = license_name(fields.get("license", ""))
    if license_ != LICENSE:
        raise LicenseError(f"{listing.url} is licensed {license_ or 'without a license'}, not {LICENSE}")
    return Rule(
        listing.slug, fields.get("title", listing.title), fields.get("level", listing.level), listing.chapter,
        fields.get("updated", ""), license_, summary, details,
    )


def fetch_rules(cache_dir: Path) -> list[Rule]:
    from dutch_grammar.sources import download

    index = download(INDEX_URL, cache_dir / "dutch-fluency", "index.md")
    rules = []
    for listing in parse_index(index.path.read_text(encoding="utf-8")):
        page = download(listing.url, cache_dir / "dutch-fluency", f"{listing.slug}.md")
        text = page.path.read_text(encoding="utf-8")
        rules.append(to_rule(listing, front_matter(text), opening_paragraph(text), sections(text, DETAIL_SECTIONS)))
        time.sleep(POLITE_DELAY)
    return rules
