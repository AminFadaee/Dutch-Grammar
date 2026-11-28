import re
from collections.abc import Callable
from dataclasses import dataclass

from dutch_grammar.lexicon import Lexicon
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, tokenize
from dutch_grammar.vocabulary import Vocabulary
from dutch_grammar.word_order import WordOrder

VOWELS = "aeiouy"
CONSONANTS = "bcdfghjklmnpqrstvwxz"
CLOSING = "bcdfghklmnpqrstvxz"
VOWEL_GROUP = re.compile(rf"[{VOWELS}]+")
DOUBLING = "bdfgklmnprst"


@dataclass(frozen=True)
class Misspelling:
    word: str
    pattern: str


Misspeller = Callable[[str], list[Misspelling]]


def swapped(word: str, pattern: str, regex: str, replacement: str) -> list[Misspelling]:
    return [Misspelling(word[:match.start()] + match.expand(replacement) + word[match.end():], pattern) for match in re.finditer(regex, word)]


def short_long(word: str) -> list[Misspelling]:
    return [
        *swapped(word, "English ee for ie", r"ie", "ee"),
        *swapped(word, "English oo for oe", r"oe", "oo"),
        *swapped(word, "long vowel made short", rf"(?<![{VOWELS}])([aou])\1(?=[{CLOSING}](?:[{CONSONANTS}]|$))", r"\1"),
        *swapped(word, "short vowel made long", rf"(?<![{VOWELS}])([aou])(?=[{CLOSING}](?:[{CONSONANTS}]|$))", r"\1\1"),
    ]


def open_closed(word: str) -> list[Misspelling]:
    return [
        *swapped(word, "two letters in an open syllable", rf"(?<![{VOWELS}])([aou])(?=[{DOUBLING}vz][ae])", r"\1\1"),
        *swapped(word, "one letter in a closed syllable", rf"(?<![{VOWELS}])([aou])\1(?=[{CLOSING}](?:[{CONSONANTS}]|$))", r"\1"),
    ]


def double_consonants(word: str) -> list[Misspelling]:
    found = swapped(word, "consonant not doubled", rf"(?<![{VOWELS}])([aeiou])([{DOUBLING}])\2(?=[{VOWELS}])", r"\1\2")
    if len(VOWEL_GROUP.findall(word)) == 1:
        found += swapped(word, "consonant doubled at the end", rf"(?<![{VOWELS}])([aeiou])([{DOUBLING}])(?=t?$)", r"\1\2\2")
    return found


def vowel_combinations(word: str) -> list[Misspelling]:
    return [
        *swapped(word, "ei for ij", r"ij", "ei"),
        *swapped(word, "ij for ei", r"ei", "ij"),
        *swapped(word, "ou for au", r"au", "ou"),
        *swapped(word, "au for ou", r"ou(?!w)", "au"),
        *swapped(word, "u for oe", r"oe", "u"),
    ]


def g_and_ch(word: str) -> list[Misspelling]:
    return [
        *swapped(word, "ch for g", r"g(?=t$)", "ch"),
        *swapped(word, "sk for sch", r"^sch", "sk"),
        *swapped(word, "ies for isch", r"isch(e?)$", r"ies\1"),
    ]


def final_devoicing(word: str) -> list[Misspelling]:
    return [*swapped(word, "t for d", r"(?<=[^dt])d$", "t"), *swapped(word, "p for b", r"(?<=[^b])b$", "p")]


def schwa_endings(word: str) -> list[Misspelling]:
    return [
        *swapped(word, "-ug for -ig", r"(?<=[^aeiou])ig(e?)$", r"ug\1"),
        *swapped(word, "-luk for -lijk", r"lijk(e?)$", r"luk\1"),
        *swapped(word, "n of -enlijk dropped", r"enlijk(e?)$", r"elijk\1"),
    ]


def dropped_n(word: str) -> list[Misspelling]:
    return swapped(word, "n of -en dropped", r"(?<=[^aeiou])en$", "e")


class SpellingQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, attested: set[str], misspell: Misspeller, verbs_only: Misspeller | None = None):
        super().__init__(lexicon, vocabulary, mistakes=True)
        self.attested = attested
        self.misspell = misspell
        self.verbs_only = verbs_only

    def real(self, word: str) -> bool:
        return word in self.attested or word in self.lexicon.parts_of_speech or word.capitalize() in self.lexicon.parts_of_speech

    def candidates(self, token: Token) -> list[Misspelling]:
        found = self.misspell(token.lower)
        if self.verbs_only and self.lexicon.is_finite(token.lower) or self.verbs_only and token.lower in self.lexicon.verbs:
            found += self.verbs_only(token.lower)
        return [item for item in found if item.word != token.lower and not self.real(item.word)]

    def __call__(self, pair: Pair) -> Question | None:
        tokens = [token for token in tokenize(pair.dutch.text) if token.text == token.lower and token.lower in self.lexicon.parts_of_speech]
        options = [(token, item) for token in tokens for item in self.candidates(token)]
        if not options:
            return None
        token, item = options[pair.dutch.id // 2 % len(options)]
        return self.mistake(pair, token.start, token.end, item.word, token.lower, {"pattern": item.pattern})


class CapitalQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, attested: set[str]):
        super().__init__(lexicon, vocabulary, mistakes=True)
        self.attested = attested

    def misspellings(self, tokens: list[Token]) -> list[tuple[Token, str, str]]:
        found = []
        for index, token in enumerate(tokens):
            pos = self.lexicon.parts_of_speech
            if token.text.startswith("IJ") and token.text[2:3].islower():
                found.append((token, "I" + token.text[1].lower() + token.text[2:], "IJ as a pair"))
            elif index and token.text[:1].isupper() and token.text in pos and token.lower not in pos and pos[token.text] & {"adj", "noun"}:
                found.append((token, token.lower, "name or language"))
            elif index and token.text == token.lower and pos.get(token.text) == {"noun"} and token.text.capitalize() not in pos:
                found.append((token, token.text.capitalize(), "ordinary noun"))
        return found

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        options = self.misspellings(tokens)
        by_pattern = {}
        for option in options:
            by_pattern.setdefault(option[2], option)
        if not by_pattern:
            return None
        patterns = sorted(by_pattern)
        token, wrong, pattern = by_pattern[patterns[pair.dutch.id // 2 % len(patterns)]]
        return self.mistake(pair, token.start, token.end, wrong, token.lower, {"pattern": pattern})

