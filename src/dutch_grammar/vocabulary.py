import json
from dataclasses import dataclass
from pathlib import Path

from dutch_grammar.lexicon import Lexicon
from dutch_grammar.text import Token

DUOLINGO_DUTCH_COMMIT = "86beae7290a77b8cf5dfa23859559e2746b0ace1"
DUOLINGO_DUTCH_URL = f"https://raw.githubusercontent.com/AminFadaee/Duolingo-Dutch/{DUOLINGO_DUTCH_COMMIT}/data/lexicon.json"


def read_words(path: Path) -> set[str]:
    entries = json.loads(path.read_text(encoding="utf-8"))["entries"]
    return {entry["dutch"].replace("|", "").removeprefix("zich ") for entry in entries}


def read_lemmas(path: Path) -> set[str]:
    entries = json.loads(path.read_text(encoding="utf-8"))["entries"]
    return {headword.get("lemma") or headword["word"] for entry in entries for headword in entry.get("headwords", [])}


@dataclass(frozen=True)
class Vocabulary:
    lemmas: frozenset[str]
    lexicon: Lexicon
    words: frozenset[str] = frozenset()

    def knows(self, word: str) -> bool:
        return word in self.lemmas or bool(self.lexicon.lemmas.get(word, set()) & self.lemmas)

    def unknown(self, tokens: list[Token]) -> int:
        return sum(
            1 for index, token in enumerate(tokens)
            if not self.knows(token.lower) and not (index > 0 and token.text[:1].isupper())
        )
