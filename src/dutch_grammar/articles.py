from collections.abc import Callable

from dutch_grammar.lexicon import Lexicon
from dutch_grammar.questions import GAP, Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import replace, tokenize

ARTICLES = ("de", "het")
NOUN_ONLY = {"noun"}
EXCEPTION = "exception"
PLURAL = "plural"
HET_PREFIXES = ("ge", "be", "ver", "ont")
DE_SUFFIXES = ("ing", "heid", "teit", "tie")
MIN_SUFFIXED_LENGTH = 6
MIN_REST = 3

Clue = Callable[[str], tuple[str, str] | None]


def de_suffix(noun: str) -> bool:
    return noun.endswith(DE_SUFFIXES) and len(noun) >= MIN_SUFFIXED_LENGTH


def prefixed(noun: str, lexicon: Lexicon) -> bool:
    prefix = next((prefix for prefix in HET_PREFIXES if noun.startswith(prefix)), None)
    if prefix is None or de_suffix(noun) or noun in lexicon.compounds:
        return False
    rest = noun[len(prefix):]
    return len(rest) >= MIN_REST and (rest in lexicon.parts_of_speech or f"{rest}en" in lexicon.verbs)


def het_clue(lexicon: Lexicon) -> Clue:
    def clue(noun: str) -> tuple[str, str] | None:
        if noun in lexicon.diminutives:
            return "diminutive", "het"
        if noun in lexicon.verbs:
            return "verb as a noun", "het"
        if noun.endswith(("isme", "ment")):
            return "-isme or -ment", "het"
        if noun.endswith("um"):
            return "-um", "het"
        if prefixed(noun, lexicon):
            return "ge-, be-, ver-, ont-", "het"
        return None
    return clue


def de_clue(lexicon: Lexicon) -> Clue:
    def clue(noun: str) -> tuple[str, str] | None:
        if noun in lexicon.plurals:
            return PLURAL, "de"
        if de_suffix(noun):
            return "-ing, -heid, -teit, -tie", "de"
        if noun.endswith(("ij", "nis")) and len(noun) >= MIN_SUFFIXED_LENGTH:
            return "-ij or -nis", "de"
        return None
    return clue


def compound_clue(lexicon: Lexicon) -> Clue:
    def clue(noun: str) -> tuple[str, str] | None:
        parts = lexicon.compounds.get(noun)
        if not parts:
            return None
        head, first = lexicon.article(parts[-1]), lexicon.article(parts[0])
        return ("the last part decides", head) if head and first and head != first else None
    return clue


class ArticleQuestions:
    def __init__(self, lexicon: Lexicon, clue: Clue | None = None):
        self.lexicon = lexicon
        self.clue = clue
        self.disagreements: list[str] = []

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        for article, noun in zip(tokens, tokens[1:]):
            if article.lower not in ARTICLES or noun.text != noun.lower or text[article.end:noun.start] != " ":
                continue
            if self.lexicon.parts_of_speech.get(noun.text) != NOUN_ONLY:
                continue
            found = self.clue(noun.text) if self.clue else None
            if self.clue and found is None:
                continue
            plural = noun.text in self.lexicon.plurals
            if plural and not (found and found[0] == PLURAL):
                continue
            expected = "de" if plural else self.lexicon.article(noun.text)
            if expected is None:
                continue
            if expected != article.lower:
                if article.lower == "de" and not plural:
                    self.disagreements.append(f"{pair.dutch.id} {text}: Wiktionary has {expected} {noun.text}")
                continue
            facts = {"noun": noun.text, "article": expected}
            if found:
                facts["pattern"] = found[0] if found[1] == expected else EXCEPTION
            question = replace(text, article.start, article.end, GAP)
            return Question(
                pair.dutch, pair.translation, question, (article.start, article.start + len(GAP)), (article.text,),
                group=noun.text, options=ARTICLES, facts=facts,
            )
        return None
