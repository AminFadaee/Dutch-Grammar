from dutch_grammar.lexicon import Lexicon
from dutch_grammar.nouns import LINKING_VERBS, NOUN_ONLY
from dutch_grammar.past import DETERMINERS
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, replace, tokenize
from dutch_grammar.vocabulary import Vocabulary
from dutch_grammar.word_order import WordOrder

DIMINUTIVE_ENDINGS = ("etje", "pje", "kje", "tje", "je")
WORK_DETERMINERS = {"het", "mijn", "je", "zijn", "haar", "ons", "jullie", "hun"}
MEASURE_WORDS = {
    "glas", "glaasje", "kop", "kopje", "fles", "flesje", "stuk", "stukje", "kilo", "liter", "gram", "pak", "pakje", "beetje",
    "plak", "plakje", "zak", "zakje", "bord", "emmer", "doos", "pond", "blik", "lepel",
}
NOT_BEFORE_EEN = DETERMINERS | {"het", "geen", "veel", "weinig", "wat", "meer", "minder", "genoeg", "zoveel", "al", "elk", "ieder"}
S_SOUNDS = ("s", "x", "z")
SINGLE_VOWELS = "aiouy"
VOWELS = "aeiouyé"
GENDERED = {"male": "z'n", "female": "d'r"}
ADJECTIVE_ONLY = {"adj"}


def mistake_at(generator: WordOrder, pair: Pair, options: list[tuple[int, int, str, str, str]]) -> Question | None:
    options = [option for option in options if option[2] != pair.dutch.text[option[0]:option[1]]]
    if not options:
        return None
    start, end, wrong, group, pattern = options[pair.dutch.id // 2 % len(options)]
    return generator.mistake(pair, start, end, wrong, group, {"pattern": pattern})


class NoArticleQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary):
        super().__init__(lexicon, vocabulary, mistakes=True)

    def linking(self, token: Token) -> bool:
        return any(reading.verb.infinitive in LINKING_VERBS for reading in self.finite(token))

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        options = []
        for index in range(len(tokens) - 3):
            verb, een, adjective, noun = tokens[index:index + 4]
            if self.linking(verb) and een.text == "een" and adjective.text in self.lexicon.adjectives and self.lexicon.parts_of_speech.get(noun.text) == NOUN_ONLY:
                options.append((een.start, noun.end, pair.dutch.text[adjective.start:noun.end], noun.text, "een before an adjective"))
        for index in range(len(tokens) - 2):
            op, determiner, werk = tokens[index:index + 3]
            if op.lower == "op" and determiner.lower in WORK_DETERMINERS and werk.text == "werk":
                options.append((op.start, werk.end, f"{op.text} werk", "werk", "op werk"))
        return mistake_at(self, pair, options)


def diminutive_ending(diminutive: str, base: str) -> str:
    if diminutive.endswith("etje") and diminutive[:-4] in (base, base + base[-1]):
        return "-etje"
    if diminutive.endswith("kje") and base.endswith("ng"):
        return "-kje"
    if diminutive.endswith("pje") and base.endswith("m"):
        return "-pje"
    return "-tje" if diminutive.endswith("tje") else "-je"


def diminutive_mistakes(base: str) -> list[str]:
    doubled = base + base[-1] if base[-1] not in VOWELS else base
    return [f"{base}je", f"{base}tje", f"{base}pje", f"{doubled}etje", f"{base}etje"]


class DiminutiveQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, written: frozenset[str], mistakes: bool = False):
        super().__init__(lexicon, vocabulary, mistakes)
        self.written = written

    def base(self, word: str) -> str | None:
        base = self.lexicon.diminutives.get(word)
        if base is None or not word.endswith(DIMINUTIVE_ENDINGS) or word in self.lexicon.glosses or not word.startswith(base[:-1]):
            return None
        if self.lexicon.article(base) is None:
            return None
        return base

    def real(self, word: str) -> bool:
        return word in self.written or word in self.lexicon.parts_of_speech

    def __call__(self, pair: Pair) -> Question | None:
        for token in tokenize(pair.dutch.text):
            base = self.base(token.text)
            if base is None:
                continue
            facts = {"pattern": diminutive_ending(token.text, base)}
            if not self.mistakes:
                question = replace(pair.dutch.text, token.start, token.end, base)
                return Question(
                    pair.dutch, pair.translation, question, (token.start, token.start + len(base)), (token.text,), base, facts=facts,
                )
            wrong = [form for form in dict.fromkeys(diminutive_mistakes(base)) if form != token.text and not self.real(form)]
            return self.mistake(pair, token.start, token.end, wrong[pair.dutch.id // 2 % len(wrong)] if wrong else None, base, facts)
        return None


class UncountableQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, written: frozenset[str]):
        super().__init__(lexicon, vocabulary, mistakes=True)
        self.written = written

    def uncountable(self, token: Token) -> bool:
        return token.text in self.lexicon.uncountable and self.lexicon.parts_of_speech.get(token.text) == NOUN_ONLY

    def plural(self, noun: str) -> str:
        return f"{noun}s" if noun[-1] in VOWELS else f"{noun}en"

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        options = []
        for index, token in enumerate(tokens):
            following = tokens[index + 1] if index + 1 < len(tokens) else None
            if token.lower in MEASURE_WORDS and following and self.lexicon.parts_of_speech.get(following.text) == NOUN_ONLY and text[token.end:following.start] == " ":
                options.append((token.start, following.end, f"{token.text} van {following.text}", following.text, "van after a measure word"))
            if not self.uncountable(token):
                continue
            plural = self.plural(token.text)
            if plural not in self.written and plural not in self.lexicon.parts_of_speech:
                options.append((token.start, token.end, plural, token.text, "plural of an uncountable noun"))
            before = tokens[index - 1] if index else None
            ahead = tokens[index - 2] if index > 1 else None
            if before and self.lexicon.parts_of_speech.get(before.text) == ADJECTIVE_ONLY and ahead and ahead.text == ahead.lower and ahead.lower not in NOT_BEFORE_EEN:
                options.append((before.start, token.end, f"een {text[before.start:token.end]}", token.text, "een before an uncountable noun"))
        return mistake_at(self, pair, options)


def possessive(name: str) -> str:
    if name.endswith(S_SOUNDS):
        return f"{name}'"
    if name[-1] in SINGLE_VOWELS and name[-2:-1] not in VOWELS:
        return f"{name}'s"
    return f"{name}s"


def wrong_possessive(name: str) -> tuple[str, str]:
    if name.endswith(S_SOUNDS):
        return f"{name}'s", "name ending in an s-sound"
    if name[-1] in SINGLE_VOWELS and name[-2:-1] not in VOWELS:
        return f"{name}s", "name ending in a vowel"
    if name[-1] in VOWELS:
        return f"{name}'s", "name ending in -e or a vowel pair"
    return f"{name}'s", "name ending in a consonant"


class PossessionQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary):
        super().__init__(lexicon, vocabulary, mistakes=True)

    def owner(self, text: str, token: Token) -> tuple[str, int] | None:
        end = token.end + 1 if text[token.end:token.end + 1] == "'" else token.end
        written = text[token.start:end]
        if written.rstrip("'") in self.lexicon.parts_of_speech or written.lower() in self.lexicon.parts_of_speech:
            return None
        for name in (written[:-2], written[:-1], written.rstrip("'")):
            if name in self.lexicon.given_names and possessive(name) == written:
                return name, end
        return None

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        options = []
        for index, token in enumerate(tokens[:-1]):
            following = tokens[index + 1]
            if not token.text[:1].isupper() or self.lexicon.parts_of_speech.get(following.text) != NOUN_ONLY and following.text not in GENDERED.values():
                continue
            if owner := self.owner(text, token):
                name, end = owner
                wrong, pattern = wrong_possessive(name)
                options.append((token.start, end, wrong, name, pattern))
            gender = self.lexicon.name_genders.get(token.text)
            if gender and following.text == GENDERED[gender]:
                other = next(word for word in GENDERED.values() if word != following.text)
                options.append((following.start, following.end, other, token.text, "z'n or d'r"))
        return mistake_at(self, pair, options)

