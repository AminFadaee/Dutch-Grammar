import re
from enum import Enum

from dutch_grammar.clauses import shuffle
from dutch_grammar.lexicon import Clause, Lexicon, Person, Verb
from dutch_grammar.past import DETERMINERS, SUBJECTS
from dutch_grammar.questions import GAP, Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, replace, tokenize
from dutch_grammar.vocabulary import Vocabulary

MODALS = frozenset({"kunnen", "moeten", "willen", "mogen", "zullen"})
PERFECT_AUXILIARIES = frozenset({"hebben", "zijn"})
ARTICLES = DETERMINERS | {"het"}
SENTENCE_END = re.compile(r"^[.!?]?$")
MAX_MIDDLE = 2


def plain(text: str, tokens: list[Token]) -> bool:
    gaps = [text[first.end:second.start] for first, second in zip(tokens, tokens[1:])]
    return all(gap == " " for gap in gaps) and SENTENCE_END.match(text[tokens[-1].end:].strip()) is not None


def phrase(text: str, tokens: list[Token]) -> str:
    return text[tokens[0].start:tokens[-1].end]


class VerbOrder:
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool):
        self.lexicon = lexicon
        self.vocabulary = vocabulary
        self.mistakes = mistakes

    def subject(self, token: Token) -> bool:
        return token.lower in SUBJECTS or (token.text[:1].isupper() and token.lower not in self.lexicon.lemmas)

    def middle_ok(self, middle: list[Token]) -> bool:
        if not 1 <= len(middle) <= MAX_MIDDLE or any(token.lower in self.lexicon.verbs for token in middle):
            return False
        return len(middle) == 1 or middle[0].lower in ARTICLES

    def order(self, pair: Pair, words: list[Token], group: str, facts: dict) -> Question | None:
        text = pair.dutch.text
        answer = phrase(text, words)
        shuffled = shuffle([token.text for token in words], {answer}, pair.dutch.id)
        if shuffled is None:
            return None
        start, end = words[0].start, words[-1].end
        return Question(
            pair.dutch, pair.translation, replace(text, start, end, GAP), (start, start + len(GAP)), (answer,), group,
            words=tuple(shuffled), facts=facts,
        )

    def mistake(self, pair: Pair, region: list[Token], wrong: str | None, group: str, facts: dict) -> Question | None:
        text = pair.dutch.text
        start, end = region[0].start, region[-1].end
        answer = text[start:end]
        if pair.dutch.id % 2 == 0:
            return Question(
                pair.dutch, pair.translation, text, (start, end), (answer,), group, facts={**facts, "mistake": "none"}, correct=True,
            )
        if wrong is None or wrong == answer:
            return None
        return Question(
            pair.dutch, pair.translation, replace(text, start, end, wrong), (start, start + len(wrong)), (answer,), group,
            facts={**facts, "mistake": wrong}, correct=False,
        )


class Mistake(Enum):
    TE = "te"
    BEFORE_OBJECT = "before the object"
    STEM = "stem"


class ModalQuestions(VerbOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool, verbs: frozenset[str] = MODALS, kinds: tuple[Mistake, ...] = tuple(Mistake)):
        super().__init__(lexicon, vocabulary, mistakes)
        self.verbs = verbs
        self.kinds = kinds

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if len(tokens) < 4 or not plain(text, tokens) or not self.subject(tokens[0]):
            return None
        modal, middle, infinitive = tokens[1], tokens[2:-1], tokens[-1]
        modals = {reading.verb.infinitive for reading in self.lexicon.presents.get(modal.lower, [])} & self.verbs
        verbs = self.lexicon.verbs.get(infinitive.lower)
        if len(modals) != 1 or not verbs or infinitive.lower not in self.vocabulary.lemmas or not self.middle_ok(middle):
            return None
        facts = {"modal": modals.pop(), "verb": infinitive.lower}
        if not self.mistakes:
            return self.order(pair, tokens[1:], facts["verb"], facts)
        middle_text = phrase(text, middle)
        wrongs = {
            Mistake.TE: f"{modal.text} {middle_text} te {infinitive.text}",
            Mistake.BEFORE_OBJECT: f"{modal.text} {infinitive.text} {middle_text}",
            Mistake.STEM: f"{modal.text} {middle_text} {verbs[0].stem}" if verbs[0].stem != infinitive.lower else None,
        }
        kind = self.kinds[pair.dutch.id // 2 % len(self.kinds)]
        return self.mistake(pair, tokens[1:], wrongs[kind] or wrongs[Mistake.TE], facts["verb"], facts)


class PerfectQuestions(VerbOrder):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if len(tokens) < 4 or not plain(text, tokens) or not self.subject(tokens[0]):
            return None
        auxiliary, middle, participle = tokens[1], tokens[2:-1], tokens[-1]
        auxiliaries = {reading.verb.infinitive: reading for reading in self.lexicon.presents.get(auxiliary.lower, []) if reading.verb.infinitive in PERFECT_AUXILIARIES}
        verbs = {verb.infinitive: verb for verb in self.lexicon.participles.get(participle.lower, []) if verb.infinitive in self.vocabulary.lemmas}
        if len(auxiliaries) != 1 or len(verbs) != 1 or not self.middle_ok(middle):
            return None
        reading = next(iter(auxiliaries.values()))
        if reading.verb.infinitive not in next(iter(verbs.values())).auxiliaries:
            return None
        facts = {"auxiliary": reading.verb.infinitive, "verb": next(iter(verbs))}
        if not self.mistakes:
            return self.order(pair, tokens[1:], facts["verb"], facts)
        middle_text = phrase(text, middle)
        wrong_person = self.wrong_person(tokens[0], auxiliary.lower, reading.verb)
        wrongs = [
            f"{auxiliary.text} {participle.text} {middle_text}",
            f"{middle_text} {participle.text}",
            f"{wrong_person} {middle_text} {participle.text}" if wrong_person else None,
        ]
        wrong = wrongs[pair.dutch.id // 2 % len(wrongs)] or wrongs[0]
        return self.mistake(pair, tokens[1:], wrong, facts["verb"], facts)

    def wrong_person(self, subject: Token, form: str, auxiliary: Verb) -> str | None:
        first, third = auxiliary.present_form(Person.FIRST, Clause.MAIN), auxiliary.present_form(Person.THIRD, Clause.MAIN)
        if subject.lower == "ik" and form == first:
            return third
        if (subject.lower in ("hij", "het") or self.subject(subject) and subject.lower not in SUBJECTS) and form == third:
            return first
        return None


class SeparableQuestions(VerbOrder):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if len(tokens) < 4 or not plain(text, tokens) or not self.subject(tokens[0]):
            return None
        return self.split(pair, tokens) or (self.mistakes and self.after_modal(pair, tokens)) or None

    def separable(self, finite: str, particle: str) -> Verb | None:
        readings = self.lexicon.presents.get(finite, []) + self.lexicon.pasts.get(finite, [])
        verbs = {
            reading.verb.infinitive: reading.verb for reading in readings
            if reading.clause is Clause.MAIN and reading.verb.particle == particle and reading.verb.infinitive in self.vocabulary.lemmas
        }
        return next(iter(verbs.values())) if len(verbs) == 1 else None

    def split(self, pair: Pair, tokens: list[Token]) -> Question | None:
        finite, middle, particle = tokens[1], tokens[2:-1], tokens[-1]
        verb = self.separable(finite.lower, particle.lower)
        if verb is None or not self.middle_ok(middle):
            return None
        facts = {"verb": verb.infinitive, "particle": particle.lower}
        if not self.mistakes:
            return self.order(pair, tokens[1:], verb.infinitive, facts)
        middle_text = phrase(pair.dutch.text, middle)
        wrongs = [f"{particle.text}{finite.text} {middle_text}", f"{finite.text} {particle.text} {middle_text}"]
        return self.mistake(pair, tokens[1:], wrongs[pair.dutch.id // 2 % 2], verb.infinitive, facts)

    def after_modal(self, pair: Pair, tokens: list[Token]) -> Question | None:
        modal, infinitive = tokens[1], tokens[-1]
        if not {reading.verb.infinitive for reading in self.lexicon.presents.get(modal.lower, [])} & MODALS:
            return None
        verbs = [verb for verb in self.lexicon.verbs.get(infinitive.lower, []) if verb.particle and verb.infinitive in self.vocabulary.lemmas]
        if not verbs or not self.middle_ok(tokens[2:-1]):
            return None
        particle = verbs[0].particle
        wrong = f"{infinitive.text[:len(particle)]} {infinitive.text[len(particle):]}"
        facts = {"verb": verbs[0].infinitive, "particle": particle, "pattern": "after a modal"}
        return self.mistake(pair, [infinitive], wrong, verbs[0].infinitive, facts)
