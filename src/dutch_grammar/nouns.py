import unicodedata
from enum import Enum

from dutch_grammar.lexicon import Lexicon
from dutch_grammar.past import DETERMINERS
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, replace, tokenize
from dutch_grammar.vocabulary import Vocabulary

EEN = "een"
NOUN_ONLY = {"noun"}
PREPOSITION = "prep"
LINKING_VERBS = {"zijn", "worden", "blijven", "heten", "lijken"}
WITHOUT_ARTICLE = {"als", "zonder", "per"}
NUMBERS = {"twee", "drie", "vier", "vijf", "zes", "zeven", "acht", "negen", "tien", "elf", "twaalf", "honderd", "duizend"}
NOT_BEFORE_EEN = DETERMINERS | NUMBERS | {"het"}


class EenQuestions:
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary):
        self.lexicon = lexicon
        self.vocabulary = vocabulary

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        found = self.een_phrase(pair.dutch.text, tokens)
        if pair.dutch.id % 2 == 1:
            mistakes = [lambda: found and self.left_out(pair, tokens, *found), lambda: self.before_plural(pair, tokens)]
            if pair.dutch.id % 4 == 3:
                mistakes.reverse()
            return next((question for make in mistakes if (question := make())), None)
        if found is None or self.left_out(pair, tokens, *found) is None:
            return None
        article, noun = found
        phrase = pair.dutch.text[article.start:noun.end]
        return Question(
            pair.dutch, pair.translation, pair.dutch.text, (article.start, noun.end), (phrase,), noun.lower,
            facts={"noun": noun.lower, "mistake": noun.text}, correct=True,
        )

    def countable(self, word: str) -> bool:
        return (
            self.lexicon.parts_of_speech.get(word) == NOUN_ONLY
            and self.lexicon.article(word) is not None
            and bool(self.lexicon.noun_plurals.get(word))
        )

    def een_phrase(self, text: str, tokens: list[Token]) -> tuple[Token, Token] | None:
        for article, noun in zip(tokens, tokens[1:]):
            if article.lower == EEN and noun.text == noun.lower and text[article.end:noun.start] == " " and self.countable(noun.text):
                return article, noun
        return None

    def verb_lemmas(self, word: str) -> set[str]:
        if word in NOT_BEFORE_EEN:
            return set()
        readings = self.lexicon.presents.get(word, []) + self.lexicon.pasts.get(word, [])
        lemmas = {reading.verb.infinitive for reading in readings}
        return lemmas if self.lexicon.parts_of_speech.get(word) == {"verb"} else lemmas & self.vocabulary.lemmas

    def left_out(self, pair: Pair, tokens: list[Token], article: Token, noun: Token) -> Question | None:
        index = tokens.index(article)
        if index == 0:
            return None
        before = tokens[index - 1].lower
        lemmas = self.verb_lemmas(before)
        if before in WITHOUT_ARTICLE or not lemmas or lemmas & LINKING_VERBS:
            return None
        phrase = pair.dutch.text[article.start:noun.end]
        question = replace(pair.dutch.text, article.start, noun.end, noun.text)
        return Question(
            pair.dutch, pair.translation, question, (article.start, article.start + len(noun.text)), (phrase,), noun.lower,
            facts={"noun": noun.lower, "mistake": "left out"}, correct=False,
        )

    def before_plural(self, pair: Pair, tokens: list[Token]) -> Question | None:
        for before, plural in zip(tokens, tokens[1:]):
            if plural.text != plural.lower or self.lexicon.parts_of_speech.get(plural.text) != NOUN_ONLY:
                continue
            if pair.dutch.text[before.end:plural.start] != " ":
                continue
            singulars = {word for word in self.lexicon.singulars.get(plural.text, set()) if self.countable(word)}
            if not singulars or plural.text in singulars:
                continue
            after_verb = bool(self.verb_lemmas(before.lower))
            after_preposition = PREPOSITION in self.lexicon.parts_of_speech.get(before.lower, set())
            if not (after_verb or after_preposition) or before.lower in WITHOUT_ARTICLE | NOT_BEFORE_EEN:
                continue
            question = replace(pair.dutch.text, plural.start, plural.start, f"{EEN} ")
            span = (plural.start, plural.start + len(EEN) + 1 + len(plural.text))
            return Question(
                pair.dutch, pair.translation, question, span, (plural.text,), min(singulars),
                facts={"noun": min(singulars), "mistake": "before a plural"}, correct=False,
            )
        return None


PLURAL_MARKERS = NUMBERS | {"veel", "vele", "alle", "beide", "enkele", "sommige", "meerdere", "paar"}
LONG_VOWELS = ("aa", "ee", "oo", "uu")
VOICED = {"s": "z", "f": "v"}
SINGLE_VOWELS = ("a", "i", "o", "u", "y")
VOWEL_PAIRS = ("au", "eau", "ou", "ay", "ey", "oy", "ie", "ee", "oo")
WEAK_ENDINGS = ("el", "em", "en", "er")


OTHER_PLURAL = "other"


class PluralEnding(Enum):
    EN = "-en"
    S = "-s"
    IRREGULAR = "irregular"


def en_plurals(singular: str) -> dict[str, str]:
    shortened = singular[:-3] + singular[-2:] if singular[-3:-1] in LONG_VOWELS else singular
    voiced = shortened[:-1] + VOICED.get(shortened[-1], shortened[-1])
    patterns = {}
    for plural, pattern in (
        (f"{singular}en", "plain"),
        (f"{singular}{singular[-1]}en", "doubled consonant"),
        (f"{shortened}en", "long vowel"),
        (f"{voiced}en", "s to z, f to v"),
    ):
        patterns.setdefault(plural, pattern)
    return patterns


def plural_pattern(singular: str, plural: str) -> tuple[PluralEnding, str] | None:
    if plural == f"{singular}'s":
        return PluralEnding.S, "apostrophe"
    if plural == f"{singular}s":
        return PluralEnding.S, "-s"
    pattern = en_plurals(singular).get(plural)
    return (PluralEnding.EN, pattern) if pattern else None


def without_accents(word: str) -> str:
    return "".join(character for character in unicodedata.normalize("NFD", word) if not unicodedata.combining(character))


def regular_plural(singular: str, plural: str) -> bool:
    return bool(plural_pattern(singular, plural) or plural_pattern(singular, without_accents(plural))) or (
        singular.endswith("e") and without_accents(plural) == without_accents(f"{singular}n")
    )


def irregular_pattern(singular: str, plural: str) -> str:
    if singular.endswith("heid") and plural == f"{singular[:-4]}heden":
        return "-heid becomes -heden"
    if plural.endswith("eren"):
        return "-eren"
    if singular.endswith(("um", "us")) and plural.endswith(("a", "i")):
        return "Latin"
    return "vowel change" if plural.endswith("en") else OTHER_PLURAL


def plural_mistakes(singular: str, plural: str, ending: PluralEnding) -> list[str]:
    if ending is PluralEnding.IRREGULAR:
        forms = [form for form in en_plurals(singular) if not (singular[-1] in "aeiou" and form == f"{singular}{singular[-1]}en")]
        forms += [f"{singular}s"] + ([plural[:-2]] if plural.endswith("eren") else [])
        return [form for form in dict.fromkeys(forms) if form != plural]
    if ending is PluralEnding.EN:
        forms = [f"{singular}en"] + ([] if singular.endswith("s") else [f"{singular}s"])
        return [form for form in forms if form != plural]
    if plural.endswith("'s"):
        return [plural.replace("'", "")]
    if singular.endswith(VOWEL_PAIRS):
        return [f"{singular}'s"]
    return [f"{singular}en"] if singular.endswith(WEAK_ENDINGS) else []


class PluralQuestions:
    def __init__(self, lexicon: Lexicon, ending: PluralEnding, mistakes: bool, written: frozenset[str] = frozenset()):
        self.lexicon = lexicon
        self.ending = ending
        self.mistakes = mistakes
        self.written = written

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for before, plural in zip(tokens, tokens[1:]):
            if pair.dutch.text[before.end:plural.start] != " ":
                continue
            if before.lower not in PLURAL_MARKERS and self.ending is not PluralEnding.IRREGULAR:
                continue
            found = self.noun(plural.text)
            if found is None:
                continue
            singular, pattern = found
            facts = {"noun": singular, "plural": plural.text, "pattern": pattern}
            if not self.mistakes:
                question = replace(pair.dutch.text, plural.start, plural.end, singular)
                return Question(
                    pair.dutch, pair.translation, question, (plural.start, plural.start + len(singular)), (plural.text,),
                    singular, facts=facts,
                )
            wrong = [
                form for form in plural_mistakes(singular, plural.text, self.ending)
                if not {form, form.capitalize()} & self.lexicon.lemmas.keys() and form not in self.written
            ]
            if not wrong:
                return None
            mistake = wrong[pair.dutch.id // 2 % len(wrong)]
            if pair.dutch.id % 2 == 0:
                return Question(
                    pair.dutch, pair.translation, pair.dutch.text, (plural.start, plural.end), (plural.text,), singular,
                    facts={**facts, "mistake": mistake}, correct=True,
                )
            question = replace(pair.dutch.text, plural.start, plural.end, mistake)
            return Question(
                pair.dutch, pair.translation, question, (plural.start, plural.start + len(mistake)), (plural.text,), singular,
                facts={**facts, "mistake": mistake}, correct=False,
            )
        return None

    def noun(self, word: str) -> tuple[str, str] | None:
        if word != word.lower() or self.lexicon.parts_of_speech.get(word) != NOUN_ONLY:
            return None
        singulars = self.lexicon.singulars.get(word, set())
        if len(singulars) != 1:
            return None
        singular = next(iter(singulars))
        if self.lexicon.parts_of_speech.get(singular) != NOUN_ONLY or self.lexicon.article(singular) is None or self.lexicon.noun_plurals.get(singular) != {word}:
            return None
        if self.ending is PluralEnding.IRREGULAR:
            pattern = irregular_pattern(singular, word)
            return None if regular_plural(singular, word) or pattern == OTHER_PLURAL else (singular, pattern)
        found = plural_pattern(singular, word)
        if found is None or found[0] is not self.ending:
            return None
        return singular, found[1]
