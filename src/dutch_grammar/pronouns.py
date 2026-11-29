from itertools import pairwise

from dutch_grammar.lexicon import Clause, Lexicon, Person
from dutch_grammar.past import SUBJECTS
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, capitalized_like, tokenize
from dutch_grammar.word_order import WordOrder

NOUN_PHRASE = {"noun", "adj", "num"}
DROPPABLE_SUBJECTS = {"ik", "jij", "hij", "zij", "ze", "wij", "we"}
OBJECTS = {"mij": "ik", "jou": "jij", "hem": "hij", "haar": "zij", "ons": "wij", "hen": "zij"}
POSSESSIVE_LOOKALIKES = {"jouw": "jou", "uw": "u", "mijn": "me"}
PAIRS = {"deze": "dit", "dit": "deze", "die": "dat", "dat": "die"}
CLOSE = {"deze", "dit"}
STATEMENT_END = "."


def alternate(makers: list, pair: Pair) -> list:
    return makers[pair.dutch.id // 2 % len(makers):] + makers[:pair.dutch.id // 2 % len(makers)]


class Pronouns(WordOrder):
    def before_noun_phrase(self, tokens: list[Token], index: int) -> bool:
        return index + 1 < len(tokens) and bool(self.lexicon.parts_of_speech.get(tokens[index + 1].lower, set()) & NOUN_PHRASE)

    def is_preposition(self, token: Token) -> bool:
        return "prep" in self.lexicon.parts_of_speech.get(token.lower, set())

    def first(self, pair: Pair, makers: list) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        return next((question for make in alternate(makers, pair) if (question := make(pair, tokens))), None)


class SubjectPronounQuestions(Pronouns):
    def __call__(self, pair: Pair) -> Question | None:
        return self.first(pair, [self.dropped, self.capital_ik])

    def dropped(self, pair: Pair, tokens: list[Token]) -> Question | None:
        text = pair.dutch.text
        if len(tokens) < 3 or not text.endswith(STATEMENT_END):
            return None
        subject, verb = tokens[:2]
        if subject.lower not in DROPPABLE_SUBJECTS or text[subject.end:verb.start] != " " or not self.finite(verb):
            return None
        return self.mistake(pair, subject.start, verb.end, verb.text.capitalize(), verb.lower, {"pattern": "subject dropped"})

    def capital_ik(self, pair: Pair, tokens: list[Token]) -> Question | None:
        for before, token in pairwise(tokens):
            if token.text == "ik":
                return self.mistake(pair, token.start, token.end, "Ik", before.lower, {"pattern": "capital Ik"})
        return None


class StressedPronounQuestions(Pronouns):
    def __call__(self, pair: Pair) -> Question | None:
        return self.first(pair, [self.mijn, self.stressed_object, self.subject_form])

    def mijn(self, pair: Pair, tokens: list[Token]) -> Question | None:
        for index, token in enumerate(tokens):
            if token.lower == "mijn" and self.before_noun_phrase(tokens, index):
                wrong = capitalized_like("me", token.text)
                return self.mistake(pair, token.start, token.end, wrong, tokens[index + 1].lower, {"pattern": "me for mijn"})
        return None

    def stressed_object(self, pair: Pair, tokens: list[Token]) -> Question | None:
        text = pair.dutch.text
        if len(tokens) < 3 or tokens[-1].lower != "jou" or not self.is_preposition(tokens[-2]):
            return None
        if text[tokens[-1].end:].strip() not in (".", "?", "!"):
            return None
        preposition, pronoun = tokens[-2], tokens[-1]
        return self.mistake(pair, preposition.start, pronoun.end, f"{preposition.text} je", preposition.lower, {"pattern": "je at the end"})

    def subject_form(self, pair: Pair, tokens: list[Token]) -> Question | None:
        if len(tokens) < 3:
            return None
        subject, verb, pronoun = tokens[:3]
        if subject.lower not in SUBJECTS or subject.lower in ("je", "jij") or not self.finite(verb):
            return None
        if pronoun.lower not in ("je", "jou") or self.before_noun_phrase(tokens, 2):
            return None
        return self.mistake(pair, pronoun.start, pronoun.end, "jij", verb.lower, {"pattern": "jij as an object"})


class FormalQuestions(Pronouns):
    def __call__(self, pair: Pair) -> Question | None:
        return self.first(pair, [self.verb, self.uw, self.capital_u])

    def wrong_verb(self, verb: Token) -> str | None:
        if verb.lower == "bent":
            return capitalized_like("zijn", verb.text)
        for reading in self.finite(verb):
            if reading.person not in (Person.FORMAL, Person.SECOND) or not verb.lower.endswith("t"):
                continue
            stem = reading.verb.present.get((Person.FIRST, Clause.MAIN))
            if stem and stem != verb.lower:
                return capitalized_like(stem, verb.text)
        return None

    def verb(self, pair: Pair, tokens: list[Token]) -> Question | None:
        text = pair.dutch.text
        for index, token in enumerate(tokens):
            if token.lower != "u" or (index and token.text != "u"):
                continue
            for verb, start, end in (
                (tokens[index - 1], index - 1, index) if index else (None, 0, 0),
                (tokens[index + 1], index, index + 1) if index + 1 < len(tokens) else (None, 0, 0),
            ):
                if verb is None or text[tokens[start].end:tokens[end].start] != " " or not (wrong := self.wrong_verb(verb)):
                    continue
                left, right = tokens[start], tokens[end]
                phrase = text[left.start:right.end]
                return self.mistake(pair, left.start, right.end, phrase.replace(verb.text, wrong, 1), verb.lower, {"pattern": "verb with u"})
        return None

    def uw(self, pair: Pair, tokens: list[Token]) -> Question | None:
        for index, token in enumerate(tokens):
            if token.lower == "uw" and self.before_noun_phrase(tokens, index):
                wrong = capitalized_like("u", token.text)
                return self.mistake(pair, token.start, token.end, wrong, tokens[index + 1].lower, {"pattern": "u for uw"})
        return None

    def capital_u(self, pair: Pair, tokens: list[Token]) -> Question | None:
        for before, token in pairwise(tokens):
            if token.text == "u":
                return self.mistake(pair, token.start, token.end, "U", before.lower, {"pattern": "capital U"})
        return None


class ObjectPronounQuestions(Pronouns):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            if token.text not in OBJECTS or index == 0 or self.before_noun_phrase(tokens, index):
                continue
            before = tokens[index - 1]
            after_verb = index == 2 and tokens[0].lower in SUBJECTS and bool(self.finite(before))
            if not (after_verb or self.is_preposition(before)):
                continue
            pattern = "after a preposition" if self.is_preposition(before) else "after the verb"
            return self.choice(pair, token.start, token.end, OBJECTS[token.text], token.text, {"pattern": pattern})
        return None


class PossessiveQuestions(Pronouns):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            if token.lower in POSSESSIVE_LOOKALIKES and self.before_noun_phrase(tokens, index):
                wrong = capitalized_like(POSSESSIVE_LOOKALIKES[token.lower], token.text)
                return self.choice(pair, token.start, token.end, wrong, tokens[index + 1].lower, {"pattern": token.lower})
        return None


class DemonstrativeQuestions(Pronouns):
    def kind(self, noun: Token) -> str | None:
        if noun.text != noun.lower or self.lexicon.parts_of_speech.get(noun.text) != {"noun"}:
            return None
        if noun.text in self.lexicon.plurals:
            return "plural"
        article = self.lexicon.article(noun.text)
        return f"{article}-word" if article else None

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        for index, token in enumerate(tokens[:-1]):
            if token.lower not in PAIRS or text[token.end:tokens[index + 1].start] != " ":
                continue
            if index and (text[tokens[index - 1].end:token.start].strip() or self.lexicon.parts_of_speech.get(tokens[index - 1].lower, set()) & {"noun", "verb"}):
                continue
            kind = self.kind(tokens[index + 1])
            if kind is None or (token.lower in ("dit", "dat")) != (kind == "het-word"):
                continue
            wrong = capitalized_like(PAIRS[token.lower], token.text)
            facts = {"pattern": kind, "distance": "close" if token.lower in CLOSE else "far"}
            noun = tokens[index + 1].text
            if self.mistakes:
                return self.mistake(pair, token.start, token.end, wrong, noun, facts)
            return self.choice(pair, token.start, token.end, wrong, noun, facts)
        return None


class QuestionWordQuestions(Pronouns):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if len(tokens) < 2 or not text.endswith("?"):
            return None
        first, second = tokens[:2]
        if first.lower == "hoe" and second.lower == "laat":
            return self.mistake(pair, first.start, second.end, "Wat tijd", tokens[2].lower if len(tokens) > 2 else "", {"pattern": "hoe laat"})
        if first.lower == "hoe" and second.lower in ("heet", "heten"):
            return self.mistake(pair, first.start, first.end, "Wie", tokens[2].lower if len(tokens) > 2 else "", {"pattern": "hoe heet"})
        for index, token in enumerate(tokens[:-1]):
            noun = tokens[index + 1]
            if token.lower == "welk" and noun.text not in self.lexicon.plurals and self.lexicon.article(noun.text) == "het":
                return self.mistake(pair, token.start, token.end, capitalized_like("welke", token.text), noun.lower, {"pattern": "welk"})
        return None


REFLEXIVES = {
    "ik": ("me",), "jij": ("je",), "je": ("je",), "u": ("u", "zich"), "hij": ("zich",), "zij": ("zich",), "ze": ("zich",),
    "wij": ("ons",), "we": ("ons",), "jullie": ("je",),
}
OBJECT_LOOKALIKES = {"jij": "jou", "je": "jou", "hij": "hem", "jullie": "jullie"}
EMPHATIC = {"me": "mezelf", "ons": "onszelf"}
INDEFINITES = {"iedereen", "alles", "iemand", "niemand", "iets", "niets"}
WITH_S_ADJECTIVE = {"iets", "niets", "wat"}
POSSESSIVE_PAIRS = {"ons": "onze", "onze": "ons"}
WHICH_PAIRS = {"welk": "welke", "welke": "welk"}
WEATHER_VERBS = {"regenen", "sneeuwen", "waaien", "vriezen", "onweren", "hagelen", "stormen", "dooien", "miezeren", "bliksemen", "donderen"}
EMPTY_HET_VERBS = {"spijten", "lukken", "gaan"}
NON_SUBJECT_QUESTION_WORDS = {"hoe", "waarom", "waar", "wanneer"}
NUMBER_WORDS = {"een", "twee", "drie", "vier", "vijf", "zes", "zeven", "acht", "negen", "tien", "elf", "twaalf", "half", "kwart"}


class Reflexives(Pronouns):
    def verb_of(self, token: Token) -> str | None:
        readings = self.finite(token)
        return readings[0].verb.infinitive if readings else None

    def reflexive_later(self, tokens: list[Token], start: int) -> str | None:
        for token in tokens[start:]:
            for verb in [token.lower, *(verb.infinitive for verb in self.lexicon.participles.get(token.lower, []))]:
                if verb in self.lexicon.reflexive:
                    return verb
        return None

    def reflexive_verb(self, tokens: list[Token]) -> str | None:
        verb = self.verb_of(tokens[1])
        return verb if verb in self.lexicon.reflexive else self.reflexive_later(tokens, 3)

    def subject(self, tokens: list[Token]) -> str | None:
        first = tokens[0]
        if first.lower in REFLEXIVES:
            return first.lower
        return "name" if self.is_name(first) else None

    def expected(self, subject: str) -> tuple[str, ...]:
        return REFLEXIVES.get(subject, ("zich",))


class ReflexivePronounQuestions(Reflexives):
    def lookalike(self, tokens: list[Token], subject: str, pronoun: str) -> str | None:
        if pronoun in EMPHATIC and self.lexicon.reflexive.get(self.reflexive_verb(tokens) or ""):
            return EMPHATIC[pronoun]
        if subject in OBJECT_LOOKALIKES:
            return OBJECT_LOOKALIKES[subject]
        if pronoun != "zich":
            return None
        if subject == "name":
            return {"male": "hem", "female": "haar"}.get(self.lexicon.name_genders.get(tokens[0].text, ""))
        plural = any(reading.person is Person.PLURAL for reading in self.finite(tokens[1]))
        return {"hij": "hem", "zij": "hen" if plural else "haar", "ze": "hen" if plural else "haar"}.get(subject)

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        if len(tokens) < 3 or not self.finite(tokens[1]) or (subject := self.subject(tokens)) is None:
            return None
        pronoun = tokens[2]
        if pronoun.lower not in self.expected(subject) or self.reflexive_verb(tokens) is None or self.before_noun_phrase(tokens, 2):
            return None
        wrong = self.lookalike(tokens, subject, pronoun.lower)
        if not wrong:
            return None
        return self.choice(pair, pronoun.start, pronoun.end, wrong, pronoun.lower, {"pattern": f"{pronoun.lower} or {wrong}"})


class ReflexiveVerbQuestions(Reflexives):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if len(tokens) < 4 or not self.finite(tokens[1]) or (subject := self.subject(tokens)) is None:
            return None
        verb, pronoun = tokens[1], tokens[2]
        if pronoun.lower not in self.expected(subject) or text[verb.end:pronoun.start] != " ":
            return None
        options = []
        main = self.verb_of(verb)
        if self.lexicon.reflexive.get(main or ""):
            options.append((verb.start, pronoun.end, verb.text, main, "pronoun dropped"))
        if main in self.lexicon.reflexive:
            options.append((verb.start, pronoun.end, f"{pronoun.text} {verb.text}", main, "pronoun before the verb"))
        participle = tokens[3]
        owners = [owner.infinitive for owner in self.lexicon.participles.get(participle.lower, []) if owner.infinitive in self.lexicon.reflexive]
        if owners and len(tokens) == 4 and main in ("hebben", "zijn"):
            options.append((pronoun.start, participle.end, f"{participle.text} {pronoun.text}", owners[0], "pronoun after the participle"))
        if not options:
            return None
        start, end, wrong, group, pattern = options[pair.dutch.id // 2 % len(options)]
        return self.mistake(pair, start, end, wrong, group, {"pattern": pattern})


class DitIsQuestions(Pronouns):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        if len(tokens) < 3 or tokens[0].text not in ("Dit", "Dat") or tokens[1].text not in ("is", "zijn"):
            return None
        nouns = [token for token in tokens[2:5] if self.lexicon.parts_of_speech.get(token.text) == {"noun"}]
        if not nouns:
            return None
        noun = nouns[0].text
        plural = noun in self.lexicon.plurals
        if tokens[1].text == "zijn" and plural:
            return self.mistake(pair, tokens[1].start, tokens[1].end, "is", noun, {"pattern": "is for zijn"})
        if tokens[1].text == "is" and not plural and self.lexicon.article(noun) == "de":
            wrong = {"Dit": "Deze", "Dat": "Die"}[tokens[0].text]
            return self.mistake(pair, tokens[0].start, tokens[0].end, wrong, noun, {"pattern": f"{wrong.lower()} for {tokens[0].lower}"})
        return None


class IndefiniteQuestions(Pronouns):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        options = []
        if len(tokens) > 1 and tokens[0].lower in INDEFINITES:
            for reading in self.finite(tokens[1]):
                if reading.person is Person.THIRD and (plural := reading.verb.present.get((Person.PLURAL, Clause.MAIN))):
                    options.append((tokens[1].start, tokens[1].end, plural, tokens[0].lower, "plural verb"))
                    break
        for before, token in pairwise(tokens):
            base = token.lower[:-1]
            if before.lower in WITH_S_ADJECTIVE and token.lower.endswith("s") and any(adjective.base == base for adjective in self.lexicon.adjectives.get(base, [])):
                options.append((token.start, token.end, base, before.lower, "-s dropped"))
            if before.lower == "alles" and not self.before_noun_phrase(tokens, tokens.index(before)):
                options.append((before.start, before.end, capitalized_like("alle", before.text), "alles", "alle for alles"))
        if tokens and tokens[-1].lower == "alles":
            options.append((tokens[-1].start, tokens[-1].end, "alle", "alles", "alle for alles"))
        if not options:
            return None
        start, end, wrong, group, pattern = options[pair.dutch.id // 2 % len(options)]
        return self.mistake(pair, start, end, wrong, group, {"pattern": pattern})


class DummyHetQuestions(Pronouns):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if len(tokens) >= 2 and tokens[0].text == "Er" and tokens[1].text in ("is", "zijn"):
            return self.mistake(pair, tokens[0].start, tokens[1].end, "Het geeft", tokens[1].text, {"pattern": "het geeft for er is"})
        if len(tokens) < 3 or tokens[2].lower != "het" or not self.not_a_subject(tokens[0]) or text[tokens[1].end:tokens[2].start] != " ":
            return None
        kind = self.empty(tokens)
        unknown_next = len(tokens) > 3 and tokens[3].lower not in self.lexicon.parts_of_speech
        if kind is None or unknown_next or self.before_noun_phrase(tokens, 2):
            return None
        return self.mistake(pair, tokens[1].start, tokens[2].end, tokens[1].text, tokens[1].lower, {"pattern": kind})

    def not_a_subject(self, token: Token) -> bool:
        return "adv" in self.lexicon.parts_of_speech.get(token.lower, set()) or token.lower in NON_SUBJECT_QUESTION_WORDS

    def empty(self, tokens: list[Token]) -> str | None:
        verbs = {reading.verb.infinitive for reading in self.finite(tokens[1])}
        following = tokens[3] if len(tokens) > 3 else None
        if verbs & WEATHER_VERBS:
            return "weather"
        if verbs & EMPTY_HET_VERBS:
            return "fixed phrase"
        if verbs & {"zijn", "worden"} and following and (following.text in self.lexicon.adjectives or following.text in NUMBER_WORDS):
            return "time or description"
        return None


class AgreeingDeterminerQuestions(Pronouns):
    def __init__(self, lexicon: Lexicon, vocabulary, pairs: dict[str, str], neuter: str, mistakes: bool = False):
        super().__init__(lexicon, vocabulary, mistakes)
        self.pairs = pairs
        self.neuter = neuter

    def kind(self, tokens: list[Token], index: int) -> str | None:
        for token in tokens[index + 1:index + 3]:
            if self.lexicon.parts_of_speech.get(token.text) == {"noun"}:
                if token.text in self.lexicon.plurals:
                    return "plural"
                article = self.lexicon.article(token.text)
                return f"{article}-word" if article else None
            if token.text not in self.lexicon.adjectives:
                return None
        return None

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            if token.lower not in self.pairs:
                continue
            kind = self.kind(tokens, index)
            if kind is None or (token.lower == self.neuter) != (kind == "het-word"):
                continue
            wrong = capitalized_like(self.pairs[token.lower], token.text)
            facts = {"pattern": kind}
            if self.mistakes:
                return self.mistake(pair, token.start, token.end, wrong, tokens[index + 1].lower, facts)
            return self.choice(pair, token.start, token.end, wrong, tokens[index + 1].lower, facts)
        return None


class OnsQuestions(AgreeingDeterminerQuestions):
    def __init__(self, lexicon: Lexicon, vocabulary, mistakes: bool = False):
        super().__init__(lexicon, vocabulary, POSSESSIVE_PAIRS, "ons", mistakes)

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens[1:], 1):
            if token.text == "ons" and not self.before_noun_phrase(tokens, index) and (self.finite(tokens[index - 1]) or self.is_preposition(tokens[index - 1])):
                facts = {"pattern": "us"}
                if self.mistakes:
                    return self.mistake(pair, token.start, token.end, "onze", "ons", facts)
                return self.choice(pair, token.start, token.end, "onze", "ons", facts)
        return super().__call__(pair)


class WelkQuestions(AgreeingDeterminerQuestions):
    def __init__(self, lexicon: Lexicon, vocabulary, mistakes: bool = False):
        super().__init__(lexicon, vocabulary, WHICH_PAIRS, "welk", mistakes)

    def __call__(self, pair: Pair) -> Question | None:
        if not self.mistakes:
            return super().__call__(pair)
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            if token.lower in WHICH_PAIRS and self.kind(tokens, index):
                return self.mistake(pair, token.start, token.end, capitalized_like("wat", token.text), tokens[index + 1].lower, {"pattern": "wat for welke"})
        return None
