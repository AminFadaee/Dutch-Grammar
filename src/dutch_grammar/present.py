from collections import defaultdict

from dutch_grammar.lexicon import Clause, Lexicon, Number, Person, Reading, Verb
from dutch_grammar.past import DETERMINERS, SUBJECTS
from dutch_grammar.questions import GAP, Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, capitalized_like, replace, tokenize
from dutch_grammar.vocabulary import Vocabulary

VOWELS = "aeiou"
LENGTHENED = "aeou"
VOICED = {"v": "f", "z": "s"}
INVERTED_JIJ = {"jij", "je"}
PLURAL_SUBJECTS = {"wij", "we", "jullie", "zij", "ze"}
UNAMBIGUOUS_PLURAL = {"wij", "we", "jullie"}
MODIFIERS = {"adj", "adv"}
T_KEEPING_SUBJECTS = {"hij", "zij", "ze", "u", "het", "men"}
NOUN_ONLY = {"noun"}
ARTICLES = DETERMINERS | {"het"}
AUXILIARIES = {"hebben", "zijn", "worden"}
PRONOUN_SUBJECTS = {"niemand", "iemand", "iedereen", "alles", "iets", "niets", "wie", "dit", "dat", "die", "men"}


def stem_candidates(infinitive: str) -> dict[str, str]:
    if not infinitive.endswith("en") or len(infinitive) < 4:
        return {}
    base = infinitive[:-2]
    if base[-1] == base[-2] and base[-1] not in VOWELS:
        return {base[:-1]: "double consonant"}
    stems = {base: "no repair"}
    if base[-1] not in VOWELS and base[-2] in LENGTHENED and (len(base) < 3 or base[-3] not in VOWELS):
        stems = {f"{base[:-1]}{base[-2]}{base[-1]}": "long vowel", **stems}
    return {
        (f"{stem[:-1]}{VOICED[stem[-1]]}" if stem[-1] in VOICED else stem): ("v or z" if stem[-1] in VOICED else pattern)
        for stem, pattern in stems.items()
    }


def stem_rule(infinitive: str) -> tuple[str, str] | None:
    candidates = stem_candidates(infinitive)
    return next(iter(candidates.items()), None)


def follows_stem_rule(verb: Verb) -> bool:
    return verb.stem in stem_candidates(verb.infinitive)


def is_regular_present(verb: Verb) -> bool:
    stem = verb.stem
    if not stem or not follows_stem_rule(verb):
        return False
    third = stem if stem.endswith("t") else f"{stem}t"
    return verb.present_form(Person.THIRD, Clause.MAIN) == third and verb.present_form(Person.PLURAL, Clause.MAIN) == verb.infinitive


def jij_forms(verb: Verb) -> tuple[str, ...]:
    no_t = verb.present_form(Person.THIRD, Clause.MAIN) == verb.stem
    second = verb.present_forms(Person.SECOND)
    return tuple(form for form in second if form == second[0] or (no_t and form == verb.stem))


def neighbours(tokens: list[Token], index: int) -> tuple[str | None, str | None]:
    before = tokens[index - 1].lower if index > 0 else None
    after = tokens[index + 1].lower if index + 1 < len(tokens) else None
    return before, after


class PresentReader:
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary):
        self.lexicon = lexicon
        self.vocabulary = vocabulary

    def readings(self, tokens: list[Token], index: int) -> list[Reading]:
        word = tokens[index].lower
        if word in self.lexicon.pasts or word in self.lexicon.participles or (index > 0 and tokens[index - 1].lower in DETERMINERS):
            return []
        later = {token.lower for token in tokens[index + 1:]}
        readings = [reading for reading in self.lexicon.presents.get(word, []) if reading.clause is Clause.MAIN]
        if any(reading.verb.particle in later for reading in readings if reading.verb.particle):
            return []
        readings = [reading for reading in readings if not reading.verb.particle]
        only_verb = self.lexicon.parts_of_speech.get(word) == {"verb"}
        known = [reading for reading in readings if reading.verb.infinitive in self.vocabulary.lemmas]
        return readings if only_verb and not known else known

    def has_subject(self, tokens: list[Token], index: int) -> bool:
        before, after = neighbours(tokens, index)
        if before in SUBJECTS or after in SUBJECTS or after in ARTICLES:
            return True
        return index > 0 and (self.is_noun(tokens[index - 1]) or (index > 1 and self.is_name(tokens[index - 1])))

    def after_auxiliary(self, tokens: list[Token], index: int) -> bool:
        readings = [reading for token in tokens[:index] for reading in self.lexicon.presents.get(token.lower, []) + self.lexicon.pasts.get(token.lower, [])]
        return any(reading.verb.infinitive in AUXILIARIES for reading in readings)

    def is_noun(self, token: Token) -> bool:
        return token.text == token.lower and self.lexicon.article(token.text) is not None

    def is_name(self, token: Token) -> bool:
        return token.text[:1].isupper() and token.lower not in self.lexicon.lemmas

    def verb(self, tokens: list[Token], index: int) -> Verb | None:
        verbs = {reading.verb.infinitive: reading.verb for reading in self.readings(tokens, index)}
        return next(iter(verbs.values())) if len(verbs) == 1 else None


def cue(pair: Pair, token: Token, infinitive: str, accept: tuple[str, ...], group: str, facts: dict) -> Question:
    shown = capitalized_like(infinitive, token.text)
    question = replace(pair.dutch.text, token.start, token.end, shown)
    return Question(pair.dutch, pair.translation, question, (token.start, token.start + len(shown)), accept, group, facts=facts)


def shown_as_is(pair: Pair, token: Token, accept: tuple[str, ...], group: str, facts: dict) -> Question:
    return Question(
        pair.dutch, pair.translation, pair.dutch.text, (token.start, token.end), accept, group,
        facts={**facts, "mistake": "none"}, correct=True,
    )


def with_mistake(pair: Pair, token: Token, wrong: str, group: str, facts: dict) -> Question:
    wrong = capitalized_like(wrong, token.text)
    question = replace(pair.dutch.text, token.start, token.end, wrong)
    return Question(
        pair.dutch, pair.translation, question, (token.start, token.start + len(wrong)), (token.text,), group,
        facts={**facts, "mistake": wrong.lower()}, correct=False,
    )


class StemQuestions(PresentReader):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool, written: frozenset[str] = frozenset()):
        super().__init__(lexicon, vocabulary)
        self.mistakes = mistakes
        self.written = written

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            if "ik" not in neighbours(tokens, index):
                continue
            verb = self.verb(tokens, index)
            if verb is None or token.lower != verb.stem or token.lower == verb.infinitive or not follows_stem_rule(verb):
                continue
            pattern = stem_candidates(verb.infinitive)[verb.stem]
            facts = {"verb": verb.infinitive, "pattern": pattern}
            if not self.mistakes:
                return cue(pair, token, verb.infinitive, (token.text,), verb.infinitive, facts)
            if pair.dutch.id % 2 == 0:
                return shown_as_is(pair, token, (token.text,), verb.infinitive, facts)
            naive = verb.infinitive[:-2]
            if naive == verb.stem:
                return with_mistake(pair, token, verb.infinitive, verb.infinitive, facts)
            if {naive, naive.capitalize()} & self.lexicon.lemmas.keys() or naive in self.written:
                return None
            return with_mistake(pair, token, naive, verb.infinitive, facts)
        return None


class PresentTenseQuestions(PresentReader):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool):
        super().__init__(lexicon, vocabulary)
        self.mistakes = mistakes

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            verb = self.verb(tokens, index)
            if verb is None or not is_regular_present(verb) or not self.has_subject(tokens, index):
                continue
            if self.after_auxiliary(tokens, index) or "adj" in self.lexicon.parts_of_speech.get(token.lower, set()):
                continue
            before, after = neighbours(tokens, index)
            if index == 0 and after not in SUBJECTS:
                continue
            if before in ARTICLES and self.lexicon.article(token.lower) is not None:
                continue
            if after in INVERTED_JIJ or ("ik" in (before, after) and not self.mistakes):
                continue
            word, stem = token.lower, verb.stem
            if word == verb.infinitive:
                subject_first = index == 1 and before in UNAMBIGUOUS_PLURAL
                question = index == 0 and after in UNAMBIGUOUS_PLURAL
                if not (subject_first or question) or not self.mistakes:
                    continue
                pattern = "plural"
            elif word == stem and word != verb.present_form(Person.THIRD, Clause.MAIN):
                if "ik" not in (before, after):
                    continue
                pattern = "ik"
            elif word == verb.present_form(Person.THIRD, Clause.MAIN):
                pattern = "stem ends in t" if stem.endswith("t") else "stem ends in d" if stem.endswith("d") else "stem plus t"
            else:
                continue
            facts = {"verb": verb.infinitive, "pattern": pattern}
            if not self.mistakes:
                if pattern == "ik":
                    continue
                return cue(pair, token, verb.infinitive, (token.text,), verb.infinitive, facts)
            if pair.dutch.id % 2 == 0:
                return shown_as_is(pair, token, (token.text,), verb.infinitive, facts)
            wrong = {"ik": verb.infinitive, "plural": verb.present_form(Person.THIRD, Clause.MAIN)}.get(pattern)
            if pattern in ("stem plus t", "stem ends in d"):
                wrong = stem
            if wrong is None:
                return None
            return with_mistake(pair, token, wrong, verb.infinitive, facts)
        return None


class JijQuestions(PresentReader):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens[:-1]):
            before = tokens[index - 1] if index > 0 else None
            if before and (before.lower in SUBJECTS.keys() | PRONOUN_SUBJECTS or self.is_noun(before) or (index > 1 and self.is_name(before))):
                continue
            verb = self.verb(tokens, index)
            if verb is None or verb.stem.endswith("t"):
                continue
            with_t = verb.present_form(Person.THIRD, Clause.MAIN)
            if with_t != f"{verb.stem}t" or verb.present_form(Person.SECOND_INVERTED, Clause.MAIN) != verb.stem:
                continue
            after, following = tokens[index + 1], tokens[index + 2] if index + 2 < len(tokens) else None
            if after.lower in INVERTED_JIJ and not self.possessive(after, following):
                pattern, answer = "jij after the verb", verb.stem
            elif after.lower == "je":
                pattern, answer = "je meaning your", with_t
            elif after.lower in T_KEEPING_SUBJECTS or (after.text[:1].isupper() and after.text.lower() not in self.lexicon.lemmas):
                pattern, answer = "other subject", with_t
            else:
                continue
            if token.lower != answer:
                continue
            options = (capitalized_like(verb.stem, token.text), capitalized_like(with_t, token.text))
            question = replace(pair.dutch.text, token.start, token.end, GAP)
            return Question(
                pair.dutch, pair.translation, question, (token.start, token.start + len(GAP)), (token.text,), verb.infinitive,
                options=options, facts={"verb": verb.infinitive, "pattern": pattern},
            )
        return None

    def possessive(self, je: Token, following: Token | None) -> bool:
        return (
            je.lower == "je" and following is not None and following.text == following.lower
            and self.lexicon.parts_of_speech.get(following.text) == NOUN_ONLY and self.lexicon.article(following.text) is not None
        )


class IrregularPresentQuestions(PresentReader):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, verbs: frozenset[str], mistakes: bool, written: frozenset[str] = frozenset()):
        super().__init__(lexicon, vocabulary)
        self.verbs = verbs
        self.mistakes = mistakes
        self.written = written

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            readings = [reading for reading in self.readings(tokens, index) if reading.verb.infinitive in self.verbs]
            if not readings:
                continue
            verb = readings[0].verb
            before, after = neighbours(tokens, index)
            subject = self.subject(before, after)
            if subject is None:
                continue
            accept = self.accepted(verb, token, subject)
            facts = {"verb": verb.infinitive, "pattern": subject.value}
            if not self.mistakes:
                if token.lower == verb.infinitive:
                    continue
                return cue(pair, token, verb.infinitive, accept, verb.infinitive, facts)
            if pair.dutch.id % 2 == 0:
                return shown_as_is(pair, token, accept, verb.infinitive, facts)
            wrong = self.mistake(verb, token.lower, subject, {answer.lower() for answer in accept}, pair.dutch.id // 2)
            if wrong is None:
                return None
            return with_mistake(pair, token, wrong, verb.infinitive, facts)
        return None

    def subject(self, before: str | None, after: str | None) -> Person | None:
        if after in INVERTED_JIJ:
            return Person.SECOND_INVERTED
        for word in (before, after):
            if word in SUBJECTS:
                person = SUBJECTS[word]
                if word == "u":
                    return Person.FORMAL
                if word in ("zij", "ze"):
                    return None
                return person
        return None

    def accepted(self, verb: Verb, token: Token, subject: Person) -> tuple[str, ...]:
        forms = {token.lower}
        if subject is Person.FORMAL:
            forms |= set(verb.present_forms(Person.FORMAL))
        if subject is Person.SECOND:
            forms |= set(jij_forms(verb))
        return tuple([token.text, *sorted(capitalized_like(form, token.text) for form in forms - {token.lower})])

    def mistake(self, verb: Verb, word: str, subject: Person, right: set[str], seed: int) -> str | None:
        candidates = []
        if subject is Person.FIRST:
            candidates += [verb.infinitive, stem_rule(verb.infinitive)[0] if stem_rule(verb.infinitive) else None]
        if subject is Person.THIRD:
            candidates += [verb.stem, f"{word}t", verb.present_form(Person.SECOND, Clause.MAIN)]
        if subject is Person.SECOND_INVERTED:
            candidates += [verb.present_form(Person.SECOND, Clause.MAIN)]
        if subject is Person.PLURAL:
            candidates += [verb.present_form(Person.SECOND, Clause.MAIN)]
        if subject is Person.SECOND:
            candidates += [f"{word}t" if not word.endswith("t") else None]
        usable = [
            candidate for candidate in dict.fromkeys(candidates)
            if candidate and candidate not in right and (self.is_form(verb, candidate) or not self.attested(candidate))
        ]
        return usable[seed % len(usable)] if usable else None

    def is_form(self, verb: Verb, word: str) -> bool:
        return word == verb.infinitive or any(word in verb.present_forms(person) for person in Person)

    def attested(self, word: str) -> bool:
        return bool({word, word.capitalize()} & self.lexicon.lemmas.keys()) or word in self.written


class ImperativeQuestions(PresentReader):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool):
        super().__init__(lexicon, vocabulary)
        self.mistakes = mistakes
        self.imperatives, self.formal = defaultdict(list), defaultdict(list)
        for verbs in lexicon.verbs.values():
            verb = verbs[0]
            if verb.particle or verb.infinitive not in vocabulary.lemmas:
                continue
            if verb.imperative:
                self.imperatives[verb.imperative].append(verb)
            if formal := verb.present_form(Person.FORMAL, Clause.MAIN):
                self.formal[formal].append(verb)

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text.rstrip()
        if text.endswith("?"):
            return None
        tokens = tokenize(text)
        if len(tokens) < 2:
            return None
        first, second = tokens[0], tokens[1].lower
        if self.singular_finite(second) or self.lexicon.parts_of_speech.get(first.lower, set()) & MODIFIERS:
            return None
        verbs = self.imperative_verbs(first.lower, second)
        if len(verbs) != 1:
            return None
        verb, pattern = verbs[0]
        facts = {"verb": verb.infinitive, "pattern": pattern}
        accept = (first.text,)
        if pattern == "bare stem":
            accept += tuple(capitalized_like(form, first.text) for form in dict.fromkeys((verb.stem, verb.imperative)) if form != first.lower)
        if not self.mistakes:
            return cue(pair, first, verb.infinitive, accept, verb.infinitive, facts)
        if pair.dutch.id % 2 == 0:
            return shown_as_is(pair, first, accept, verb.infinitive, facts)
        wrong = {
            "polite": verb.stem,
            "wees": verb.stem,
            "bare stem": None if verb.stem.endswith("t") else f"{verb.stem}t",
        }[pattern]
        if wrong is None or wrong == first.lower:
            return None
        return with_mistake(pair, first, wrong, verb.infinitive, facts)

    def singular_finite(self, word: str) -> bool:
        readings = self.lexicon.presents.get(word, []) + self.lexicon.pasts.get(word, [])
        return any(
            (reading.person is not Person.PLURAL if reading.person else reading.number is Number.SINGULAR)
            and reading.verb.infinitive in self.vocabulary.lemmas
            for reading in readings
        )

    def imperative_verbs(self, word: str, second: str) -> list[tuple[Verb, str]]:
        if second == "u":
            return [(verb, "polite") for verb in self.formal.get(word, [])]
        if second in SUBJECTS:
            return []
        return [(verb, "wees" if verb.imperative != verb.stem else "bare stem") for verb in self.imperatives.get(word, [])]
