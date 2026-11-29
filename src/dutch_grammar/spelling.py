import re
from collections.abc import Callable
from dataclasses import dataclass

from dutch_grammar.lexicon import Lexicon, Person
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



TREMAS = {"a": "ä", "e": "ë", "i": "ï", "o": "ö", "u": "ü"}
TIME_WORDS = {"morgens", "ochtends", "middags", "avonds", "nachts"}
SINGLE_VOWELS = "aiouy"
PLAIN_S_ENDINGS = ("aus", "ays", "eys", "oys", "és")


def trema_and_hyphen(word: str, words: set[str]) -> list[Misspelling]:
    found = [*swapped(word, "dots dropped", r"ë", "e"), *swapped(word, "dots dropped", r"ï", "i")]
    if word.count("-") == 1 and all(part in words for part in word.split("-")):
        found += swapped(word, "hyphen dropped", rf"(?<=[{VOWELS}])-(?=[{VOWELS}])", "")
        found += [
            Misspelling(word[:match.start()] + TREMAS[match[1]] + word[match.end():], "dots for a hyphen")
            for match in re.finditer(rf"(?<=[{VOWELS}])-([aeiou])", word)
        ]
    return found


class FricativeQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, attested: set[str]):
        super().__init__(lexicon, vocabulary, mistakes=True)
        self.attested = attested

    def real(self, word: str) -> bool:
        return word in self.attested or word in self.lexicon.parts_of_speech

    def misspellings(self, word: str) -> list[Misspelling]:
        found = []
        for singular in self.lexicon.singulars.get(word, ()):
            if word.endswith(("zen", "ven")) and singular.endswith({"z": "s", "v": "f"}[word[-3]]):
                found.append(Misspelling(word[:-3] + {"z": "sen", "v": "fen"}[word[-3]], "plural"))
            elif re.search(r"[^sf][sf]en$", word) and singular.endswith(word[-3]):
                found.append(Misspelling(word[:-3] + {"s": "zen", "f": "ven"}[word[-3]], "never switches"))
        for adjective in self.lexicon.adjectives.get(word, ()):
            if word == adjective.inflected and word.endswith(("ze", "ve")) and adjective.base.endswith({"z": "s", "v": "f"}[word[-2]]):
                found.append(Misspelling(word[:-2] + {"z": "se", "v": "fe"}[word[-2]], "adjective"))
        for reading in self.lexicon.presents.get(word, ()):
            infinitive = reading.verb.infinitive
            if reading.person is Person.FIRST and infinitive.endswith(("zen", "ven")) and word.endswith(("s", "f")):
                found.append(Misspelling(word[:-1] + {"s": "z", "f": "v"}[word[-1]], "verb stem"))
        return [item for item in dict.fromkeys(found) if not self.real(item.word)]

    def __call__(self, pair: Pair) -> Question | None:
        tokens = [token for token in tokenize(pair.dutch.text) if token.text == token.lower]
        options = [(token, item) for token in tokens for item in self.misspellings(token.lower)]
        if not options:
            return None
        token, item = options[pair.dutch.id // 2 % len(options)]
        return self.mistake(pair, token.start, token.end, item.word, token.lower, {"pattern": item.pattern})


class ApostropheQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, attested: set[str]):
        super().__init__(lexicon, vocabulary, mistakes=True)
        self.attested = attested

    def misspellings(self, tokens: list[Token]) -> list[tuple[Token, Token, str, str]]:
        found = []
        for index, token in enumerate(tokens):
            following = tokens[index + 1] if index + 1 < len(tokens) else None
            stem = token.text[:-2]
            if token.text.endswith("'s") and stem and stem == stem.lower() and (stem[-1] in SINGLE_VOWELS or not re.search(r"[aeiouy]", stem)):
                found.append((token, token, stem + "s", "apostrophe dropped"))
            elif token.text == token.lower and token.text.endswith(PLAIN_S_ENDINGS) and token.text in self.lexicon.singulars:
                found.append((token, token, token.text[:-1] + "'s", "apostrophe added"))
            elif token.text.endswith("s") and token.text[:-1] in self.lexicon.given_names and following and following.text == following.lower:
                found.append((token, token, token.text[:-1] + "'s", "name with -s"))
            elif token.lower == "'s" and following and following.lower in TIME_WORDS:
                wrong = f"'S {following.lower}" if index == 0 else f"s'{following.text}"
                found.append((token, following, wrong, "'s with a time word"))
        return [item for item in found if item[2].lower() not in self.attested]

    def __call__(self, pair: Pair) -> Question | None:
        options = self.misspellings(tokenize(pair.dutch.text))
        if not options:
            return None
        first, last, wrong, pattern = options[pair.dutch.id // 2 % len(options)]
        return self.mistake(pair, first.start, last.end, wrong, first.lower, {"pattern": pattern})
