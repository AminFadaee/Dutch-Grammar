import re

from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.lexicon import Adjective, Lexicon
from dutch_grammar.nouns import LINKING_VERBS, NOUN_ONLY
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, capitalized_like, replace, tokenize
from dutch_grammar.vocabulary import Vocabulary
from dutch_grammar.word_order import WordOrder

IRREGULAR = {"goed", "veel", "weinig", "graag"}
ADVERBS_ONLY = {"graag"}
COMPLEMENT_VERBS = {"vinden", "maken", "noemen", "houden"}
LONG_VOWEL = re.compile(r"(aa|ee|oo|uu)(?=[^aeiou]$)")


def mistake_of(generator: WordOrder, pair: Pair, options: list[tuple[int, int, str, str, str]]) -> Question | None:
    options = [option for option in options if option[2] != pair.dutch.text[option[0]:option[1]]]
    if not options:
        return None
    start, end, wrong, group, pattern = options[pair.dutch.id // 2 % len(options)]
    return generator.mistake(pair, start, end, wrong, group, {"pattern": pattern})


def spelling_pattern(adjective: Adjective) -> str:
    base, inflected = adjective.base, adjective.inflected
    if inflected == f"{base}e":
        return "plain -e"
    if inflected == f"{base}{base[-1]}e":
        return "consonant doubled"
    if base.endswith(("f", "s")) and inflected.endswith(("ve", "ze")):
        return "f to v, s to z"
    if LONG_VOWEL.search(base):
        return "long vowel loses a letter"
    return "other"


class AdjectiveReader(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool = False, written: frozenset[str] = frozenset()):
        super().__init__(lexicon, vocabulary, mistakes)
        self.written = written

    def real(self, word: str) -> bool:
        return word in self.written or word in self.lexicon.parts_of_speech

    def cue(self, pair: Pair, token: Token, base: str, group: str, pattern: str) -> Question:
        shown = capitalized_like(base, token.text)
        question = replace(pair.dutch.text, token.start, token.end, shown)
        return Question(
            pair.dutch, pair.translation, question, (token.start, token.start + len(shown)), (token.text,), group, facts={"pattern": pattern},
        )

    def before_noun(self, tokens: list[Token], index: int) -> bool:
        return index + 1 < len(tokens) and self.lexicon.parts_of_speech.get(tokens[index + 1].lower) == NOUN_ONLY


class AdjectiveSpellingQuestions(AdjectiveReader):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            adjectives = [adjective for adjective in self.lexicon.adjectives.get(token.text, []) if adjective.inflected == token.text]
            if len(adjectives) != 1 or not self.before_noun(tokens, index):
                continue
            adjective = adjectives[0]
            pattern = spelling_pattern(adjective)
            if not self.mistakes:
                return self.cue(pair, token, adjective.base, adjective.base, pattern)
            naive = f"{adjective.base}e"
            wrong = None if pattern == "plain -e" or self.real(naive) else naive
            return self.mistake(pair, token.start, token.end, wrong, adjective.base, {"pattern": pattern})
        return None


class ComparisonQuestions(AdjectiveReader):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, degree: str, mistakes: bool = False, written: frozenset[str] = frozenset()):
        super().__init__(lexicon, vocabulary, mistakes, written)
        self.degree = degree

    def found(self, tokens: list[Token], index: int) -> Adjective | None:
        adjectives = [
            adjective for adjective in self.lexicon.compared.get(tokens[index].lower, [])
            if getattr(adjective, self.degree) in (tokens[index].lower, tokens[index].lower[:-1]) and adjective.base not in IRREGULAR
            and not (self.degree == "superlative" and adjective.meest)
        ]
        return adjectives[0] if len(adjectives) == 1 else None

    def comparative(self, pair: Pair, tokens: list[Token], index: int, adjective: Adjective) -> Question | None:
        token = tokens[index]
        if not any(later.lower == "dan" for later in tokens[index + 1:]) and not self.before_noun(tokens, index):
            return None
        base = adjective.base
        pattern = "-der after r" if base.endswith("r") else "spelling change" if not adjective.comparative.startswith(base) else "-er"
        if not self.mistakes:
            return self.cue(pair, token, base, base, pattern)
        options = [(token.start, token.end, f"meer {base}", base, "meer instead of -er")] if token.lower == adjective.comparative else []
        naive = f"{base}er"
        if naive != adjective.comparative and not self.real(naive) and token.lower == adjective.comparative:
            options.append((token.start, token.end, naive, base, "-der after r" if base.endswith("r") else "spelling change"))
        return mistake_of(self, pair, options)

    def superlative(self, pair: Pair, tokens: list[Token], index: int, adjective: Adjective) -> Question | None:
        token = tokens[index]
        before = tokens[index - 1].lower if index else ""
        attributive = token.lower.endswith("e") and self.before_noun(tokens, index)
        predicative = not token.lower.endswith("e") and before == "het" and not self.before_noun(tokens, index)
        if not attributive and not predicative:
            return None
        pattern = "before a noun: -ste" if attributive else "after a verb: het -st"
        if not self.mistakes:
            return self.cue(pair, token, adjective.base, adjective.base, pattern)
        options = []
        if attributive:
            options.append((token.start, token.end, token.text[:-1], adjective.base, "-e dropped before the noun"))
        else:
            options.append((tokens[index - 1].start, token.end, token.text, adjective.base, "het dropped"))
        if adjective.base.endswith("s"):
            options.append((token.start, token.end, token.text.replace(f"{adjective.base}t", f"{adjective.base}st", 1), adjective.base, "-s takes only -t"))
        elif LONG_VOWEL.search(adjective.base) and adjective.comparative:
            short = adjective.comparative[:-2]
            options.append((token.start, token.end, token.text.replace(adjective.superlative, f"{short}st", 1), adjective.base, "spelling kept"))
        return mistake_of(self, pair, [option for option in options if option[4] in ("-e dropped before the noun", "het dropped") or not self.real(option[2].lower())])

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            adjective = self.found(tokens, index)
            if adjective:
                make = self.comparative if self.degree == "comparative" else self.superlative
                return make(pair, tokens, index, adjective)
        return None


IRREGULAR_LINE = re.compile(r"^- _(\w+), (\w+), (\w+)_:", re.MULTILINE)


def irregular_forms(rule: Rule) -> list[Adjective]:
    return [Adjective(base, "", comparative, superlative) for base, comparative, superlative in IRREGULAR_LINE.findall(rule.details)]


class IrregularComparisonQuestions(AdjectiveReader):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, forms: list[Adjective], mistakes: bool = False, written: frozenset[str] = frozenset()):
        super().__init__(lexicon, vocabulary, mistakes, written)
        self.forms = {}
        for adjective in forms:
            self.forms |= {adjective.comparative: (adjective, True), adjective.superlative: (adjective, False)}
            if adjective.base not in ADVERBS_ONLY:
                self.forms[f"{adjective.superlative}e"] = (adjective, False)

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            if token.lower not in self.forms:
                continue
            adjective, comparative = self.forms[token.lower]
            if not comparative and not (index and tokens[index - 1].lower in ("de", "het")):
                continue
            pattern = f"{adjective.base}: {'comparative' if comparative else 'superlative'}"
            if not self.mistakes:
                return self.cue(pair, token, adjective.base, adjective.base, pattern)
            options = []
            if comparative:
                options.append((token.start, token.end, capitalized_like(f"{adjective.base}er", token.text), adjective.base, "regular -er"))
            elif token.lower.endswith("e") and self.before_noun(tokens, index):
                options.append((token.start, token.end, token.text[:-1], adjective.base, "-e dropped before the noun"))
                if adjective.base == "veel" and tokens[index - 1].lower == "de":
                    article = tokens[index - 1]
                    options.append((article.start, token.end, capitalized_like(token.text, article.text), adjective.base, "de dropped"))
            return mistake_of(self, pair, [option for option in options if option[4] != "regular -er" or not self.real(option[2].lower())])
        return None


class AdverbQuestions(AdjectiveReader):
    def adverb(self, token: Token) -> bool:
        kinds = self.lexicon.parts_of_speech.get(token.text, set())
        return token.text == token.lower and "adj" in kinds and kinds <= {"adj", "adv"}

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        verbs = {reading.verb.infinitive for token in tokens for reading in self.finite(token)}
        if len(tokens) < 3 or not verbs or verbs & (LINKING_VERBS | COMPLEMENT_VERBS):
            return None
        options = []
        last = tokens[-1]
        for index, token in enumerate(tokens[2:], 2):
            adjectives = [adjective for adjective in self.lexicon.adjectives.get(token.text, []) if adjective.base == token.text]
            if adjectives and self.adverb(token) and not self.before_noun(tokens, index) and not verbs & {"hebben"}:
                options.append((token.start, token.end, adjectives[0].inflected, token.text, "-e on an adverb"))
                break
        if len(tokens) >= 4 and verbs & {"hebben", "zijn"} and last.lower in self.lexicon.participles:
            before = tokens[-2]
            if self.adverb(before) and any(adjective.base == before.text for adjective in self.lexicon.adjectives.get(before.text, [])):
                options.append((before.start, last.end, f"{last.text} {before.text}", before.text, "adverb after the participle"))
        return mistake_of(self, pair, options)


class IntensifierQuestions(AdjectiveReader):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        options = []
        for index, token in enumerate(tokens[:-1]):
            following = tokens[index + 1]
            plain = any(adjective.base == following.text for adjective in self.lexicon.adjectives.get(following.text, []))
            if token.lower in ("erg", "heel") and plain:
                options.append((token.start, token.end, capitalized_like("veel", token.text), following.text, "veel for erg or heel"))
            if token.lower in ("de", "het") and following.lower == "hele" and index + 2 < len(tokens) and self.lexicon.parts_of_speech.get(tokens[index + 2].lower) == NOUN_ONLY:
                options.append((following.start, following.end, "heel", "hele", "heel for hele"))
        if len(tokens) > 2 and tokens[-1].lower == "erg" and self.finite(tokens[1]) and not {reading.verb.infinitive for reading in self.finite(tokens[1])} & LINKING_VERBS:
            options.append((tokens[-1].start, tokens[-1].end, "heel", "erg", "heel with a verb"))
        return mistake_of(self, pair, options)


class DanAlsQuestions(AdjectiveReader):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens[1:], 1):
            before = tokens[index - 1]
            compared = before.lower in self.lexicon.compared and any(adjective.comparative == before.lower for adjective in self.lexicon.compared[before.lower])
            if token.lower == "dan" and (compared or before.lower in ("meer", "minder", "anders")):
                pattern = "anders dan" if before.lower == "anders" else "dan after a comparative"
                if not self.mistakes:
                    return self.choice(pair, token.start, token.end, "als", before.lower, {"pattern": pattern})
                wrong = "van" if before.lower == "anders" else "als"
                return self.mistake(pair, token.start, token.end, wrong, before.lower, {"pattern": pattern})
            sameness = index >= 2 and tokens[index - 2].lower in ("zo", "even")
            if token.lower == "als" and sameness and before.text in self.lexicon.adjectives:
                pattern = "zo or even ... als"
                if not self.mistakes:
                    return self.choice(pair, token.start, token.end, "dan", before.lower, {"pattern": pattern})
                return self.mistake(pair, token.start, token.end, "zoals", before.lower, {"pattern": pattern})
        return None


class QuantityQuestions(AdjectiveReader):
    def kind(self, token: Token) -> str | None:
        if token.lower in self.lexicon.plurals:
            return "paar"
        if token.lower in self.lexicon.uncountable and self.lexicon.parts_of_speech.get(token.lower) == NOUN_ONLY:
            return "beetje"
        return None

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        options = []
        for index, token in enumerate(tokens[:-2]):
            word, noun = tokens[index + 1], tokens[index + 2]
            if token.lower == "een" and word.lower in ("paar", "beetje") and self.kind(noun) == word.lower:
                if not self.mistakes:
                    wrong = "beetje" if word.lower == "paar" else "paar"
                    return self.choice(pair, word.start, word.end, wrong, noun.lower, {"pattern": f"een {word.lower}"})
                if word.lower == "paar" and index + 3 < len(tokens) and tokens[index + 3].lower == "zijn" and index == 0:
                    options.append((tokens[index + 3].start, tokens[index + 3].end, "is", noun.lower, "singular verb after een paar"))
        if self.mistakes:
            for index, token in enumerate(tokens[:-1]):
                following = tokens[index + 1]
                if token.lower == "veel" and self.lexicon.parts_of_speech.get(following.lower) == NOUN_ONLY:
                    options.append((following.start, following.end, f"van {following.text}", following.lower, "van after veel"))
                if token.lower == "te" and following.lower == "veel":
                    options.append((token.start, following.end, "teveel", "te veel", "teveel as one word"))
            return mistake_of(self, pair, options)
        return None
