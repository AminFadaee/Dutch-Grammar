from itertools import pairwise

from dutch_grammar.lexicon import Clause, Person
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
