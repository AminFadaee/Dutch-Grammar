import bz2
import tarfile
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from dutch_grammar.text import tokenize

EXPORTS = "https://downloads.tatoeba.org/exports"
DUTCH_URL = f"{EXPORTS}/per_language/nld/nld_sentences_detailed.tsv.bz2"
ENGLISH_URL = f"{EXPORTS}/per_language/eng/eng_sentences_detailed.tsv.bz2"
LINKS_URL = f"{EXPORTS}/per_language/nld/nld-eng_links.tsv.bz2"
USER_LANGUAGES_URL = f"{EXPORTS}/user_languages.tar.bz2"
TAGS_URL = f"{EXPORTS}/tags.tar.bz2"
URLS = (DUTCH_URL, ENGLISH_URL, LINKS_URL, USER_LANGUAGES_URL, TAGS_URL)
SENTENCE_PAGE = "https://tatoeba.org/en/sentences/show/{}"
NATIVE = "5"
BELGIAN = "Dutch - Belgium"
BELGIAN_WORDS = frozenset({"ge", "gij", "zijt", "gijlie", "geraken", "wenen", "ween", "weent", "weende", "weenden", "geweend", "mislopen"})
MAINTENANCE_PREFIX = "@"
NULL = "\\N"
INVISIBLE = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"))


@dataclass(frozen=True)
class Sentence:
    id: int
    text: str
    author: str

    @property
    def url(self) -> str:
        return SENTENCE_PAGE.format(self.id)


@dataclass(frozen=True)
class Pair:
    dutch: Sentence
    translation: Sentence


@dataclass(frozen=True)
class Files:
    dutch: Path
    english: Path
    links: Path
    user_languages: Path
    tags: Path


def read_sentences(path: Path, wanted: set[int] | None = None) -> dict[int, Sentence]:
    sentences = {}
    with bz2.open(path, "rt", encoding="utf-8") as file:
        for line in file:
            id_, _, text, author, *_ = line.rstrip("\n").split("\t")
            if wanted is None or int(id_) in wanted:
                sentences[int(id_)] = Sentence(int(id_), text.translate(INVISIBLE), "" if author == NULL else author)
    return sentences


def archive_rows(path: Path) -> Iterator[list[str]]:
    with tarfile.open(path, "r:bz2") as archive:
        member = next(member for member in archive if member.name.endswith(".csv"))
        with archive.extractfile(member) as file:
            for line in file:
                yield line.decode("utf-8").rstrip("\n").split("\t")


def native_speakers(path: Path, language: str = "nld") -> set[str]:
    return {row[2] for row in archive_rows(path) if row[0] == language and row[1] == NATIVE}


def sentence_tags(path: Path, ids: set[int]) -> dict[int, set[str]]:
    tags = defaultdict(set)
    for row in archive_rows(path):
        if int(row[0]) in ids:
            tags[int(row[0])].add(row[1])
    return tags


def excluded(tags: set[str]) -> bool:
    return BELGIAN in tags or any(tag.startswith(MAINTENANCE_PREFIX) for tag in tags)


def belgian_words(text: str) -> bool:
    return any(token.lower in BELGIAN_WORDS for token in tokenize(text))


def english_links(path: Path, dutch_ids: set[int]) -> dict[int, list[int]]:
    links = defaultdict(list)
    with bz2.open(path, "rt") as file:
        for line in file:
            source, target = line.split("\t")
            if int(source) in dutch_ids:
                links[int(source)].append(int(target))
    return links


def pairs(files: Files) -> list[Pair]:
    natives = native_speakers(files.user_languages)
    dutch = {id_: sentence for id_, sentence in read_sentences(files.dutch).items() if sentence.author in natives}
    tags = sentence_tags(files.tags, set(dutch))
    dutch = {id_: sentence for id_, sentence in dutch.items() if not excluded(tags.get(id_, set())) and not belgian_words(sentence.text)}
    links = english_links(files.links, set(dutch))
    english = read_sentences(files.english, {target for targets in links.values() for target in targets})
    found = []
    for id_, sentence in sorted(dutch.items()):
        translations = [english[target] for target in links.get(id_, []) if target in english]
        if translations:
            found.append(Pair(sentence, min(translations, key=lambda item: (len(item.text), item.id))))
    return found
