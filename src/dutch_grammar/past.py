import re
from enum import Enum

from dutch_grammar.lexicon import Clause, Lexicon, Number, Person, Reading, Verb
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, capitalized_like, replace, tokenize
from dutch_grammar.vocabulary import Vocabulary

SUBJECTS = {
    "ik": Person.FIRST,
    "jij": Person.SECOND,
    "je": Person.SECOND,
    "u": Person.FORMAL,
    "hij": Person.THIRD,
    "zij": Person.THIRD,
    "ze": Person.THIRD,
    "het": Person.THIRD,
    "men": Person.THIRD,
    "wij": Person.PLURAL,
    "we": Person.PLURAL,
    "jullie": Person.PLURAL,
}
SPEAKER_OR_LISTENER = {"ik", "jij", "je", "u", "wij", "we", "jullie"}
NOT_SIMPLE_PAST = {"zullen"}
AUXILIARIES = {"hebben", "zijn", "worden"}
DETERMINERS = {"de", "een", "deze", "die", "dit", "dat", "mijn", "jouw", "uw", "zijn", "haar", "onze", "ons", "hun"}
KOFSCHIP = ("t", "k", "f", "s", "ch", "p")
REGULAR_ENDINGS = {"te", "de"}
WEAK_TEMPLATE = "nl-conj-wk"
LINKING_E = "e"


class VerbClass(Enum):
    REGULAR = "regular"
    IRREGULAR = "irregular"


def kofschip_ending(verb: Verb) -> str | None:
    if not verb.base.endswith("en"):
        return None
    return "te" if verb.base[:-2].endswith(KOFSCHIP) else "de"


def verb_class(verb: Verb) -> VerbClass | None:
    stem = verb.stem
    singular = verb.past_form(Number.SINGULAR, Clause.MAIN)
    plural = verb.past_form(Number.PLURAL, Clause.MAIN)
    if not stem or not singular or not plural:
        return None
    ending = singular.removeprefix(stem)
    if verb.template == WEAK_TEMPLATE:
        ending = ending.removeprefix(LINKING_E) if ending not in REGULAR_ENDINGS else ending
    regular = singular.startswith(stem) and ending in REGULAR_ENDINGS and plural == f"{singular}n"
    if not regular:
        return VerbClass.IRREGULAR
    return VerbClass.REGULAR if singular == f"{stem}{kofschip_ending(verb)}" else None


def subject_person(tokens: list[Token], index: int, number: Number) -> Person | None:
    if number is Number.PLURAL:
        return Person.PLURAL
    before = tokens[index - 1].lower if index > 0 else None
    after = tokens[index + 1].lower if index + 1 < len(tokens) else None
    if Person.FIRST in (SUBJECTS.get(before), SUBJECTS.get(after)):
        return Person.FIRST
    if (person := SUBJECTS.get(before)) and person is not Person.PLURAL:
        return person
    if (person := SUBJECTS.get(after)) and person is not Person.PLURAL:
        return Person.SECOND_INVERTED if person is Person.SECOND else person
    if not SPEAKER_OR_LISTENER & {token.lower for token in tokens}:
        return Person.THIRD
    return None


def preferred(readings: list[Reading], vocabulary: Vocabulary) -> list[Reading]:
    known = [reading for reading in readings if reading.verb.infinitive in vocabulary.lemmas]
    return known or readings


def sentence_lemma(readings: list[Reading], tokens: list[Token], index: int) -> str:
    later = {token.lower for token in tokens[index + 1:]}
    separable = sorted(reading.verb.infinitive for reading in readings if reading.verb.particle in later)
    plain = sorted(reading.verb.infinitive for reading in readings if not reading.verb.particle)
    return (separable or plain or sorted(reading.verb.infinitive for reading in readings))[0]


NOMINAL = {"noun", "adj", "name"}
INDEFINITE_SUBJECTS = {"niemand", "iemand", "iedereen", "alles", "niets", "iets", "er"}
NOUN_PREPOSITIONS = {"in", "op", "aan", "met", "van", "voor", "naar", "uit", "bij", "onder", "over", "door", "zonder", "tegen"}
INTENSIFIERS = {"heel", "erg", "zo", "zeer", "nogal", "best", "echt", "vrij", "behoorlijk", "te", "beetje"}


def nominal_context(lexicon: Lexicon, tokens: list[Token], index: int) -> bool:
    if not lexicon.parts_of_speech.get(tokens[index].lower, set()) & NOMINAL:
        return False
    neighbours = tokens[max(index - 1, 0):index] + tokens[index + 1:index + 2]
    return not any(subject_like(lexicon, token, token is tokens[0]) for token in neighbours)


def subject_like(lexicon: Lexicon, token: Token, first: bool) -> bool:
    if token.lower != "het" and (token.lower in SUBJECTS or token.lower in INDEFINITE_SUBJECTS):
        return True
    return token.text[:1].isupper() and (not first or token.lower not in lexicon.parts_of_speech)


class PastQuestions:
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, wanted: VerbClass):
        self.lexicon = lexicon
        self.vocabulary = vocabulary
        self.wanted = wanted

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        pasts = [index for index, token in enumerate(tokens) if token.lower in self.lexicon.pasts]
        if len(pasts) != 1 or self.has_singular_present(tokens):
            return None
        index = pasts[0]
        token = tokens[index]
        if not self.is_verb_here(tokens, index):
            return None
        readings = preferred(self.lexicon.pasts[token.lower], self.vocabulary)
        numbers = {reading.number for reading in readings}
        if len(numbers) != 1:
            return None
        number = numbers.pop()
        person = subject_person(tokens, index, number)
        if person is None:
            return None
        if self.could_be_present(token.lower, person):
            return None
        presents = {reading.verb.present_form(person, reading.clause) for reading in readings}
        classes = {verb_class(reading.verb) for reading in readings}
        lemmas = {reading.verb.infinitive for reading in readings}
        if len(presents) != 1 or None in presents or classes != {self.wanted} or lemmas & NOT_SIMPLE_PAST:
            return None
        if lemmas & AUXILIARIES and any(other.lower in self.lexicon.participles for other in tokens):
            return None
        present = capitalized_like(presents.pop(), token.text)
        question = replace(text, token.start, token.end, present)
        lemma = sentence_lemma(self.lexicon.pasts[token.lower], tokens, index)
        verb = next(iter(self.lexicon.verbs.get(lemma, [])), readings[0].verb)
        facts = {
            "verb": lemma, "person": person.value, "number": number.value, "present": present.lower(), "past": token.lower,
            "pattern": past_pattern(verb, self.wanted),
        }
        others = [capitalized_like(form, token.text) for form in verb.past_forms(number) if form != token.lower]
        return Question(
            pair.dutch, pair.translation, question, (token.start, token.start + len(present)), (token.text, *others), group=lemma,
            facts=facts,
        )

    def is_verb_here(self, tokens: list[Token], index: int) -> bool:
        word = tokens[index].lower
        if word in self.lexicon.participles or (index > 0 and tokens[index - 1].lower in DETERMINERS):
            return False
        if nominal_context(self.lexicon, tokens, index):
            return False
        if index == 0 and (len(tokens) == 1 or tokens[1].lower not in SUBJECTS):
            return False
        lemmas = {reading.verb.infinitive for reading in self.lexicon.pasts[word]}
        return self.lexicon.parts_of_speech.get(word) == {"verb"} or bool(lemmas & self.vocabulary.lemmas)

    def has_singular_present(self, tokens: list[Token]) -> bool:
        for token in tokens:
            if token.lower in self.lexicon.pasts:
                continue
            only_verb = self.lexicon.parts_of_speech.get(token.lower) == {"verb"}
            for reading in self.lexicon.presents.get(token.lower, []):
                if reading.person is not Person.PLURAL and (only_verb or reading.verb.infinitive in self.vocabulary.lemmas):
                    return True
        return False

    def could_be_present(self, word: str, person: Person) -> bool:
        readings = [reading for reading in self.lexicon.presents.get(word, []) if reading.person is person]
        if not readings:
            return False
        past_lemmas = {reading.verb.infinitive for reading in self.lexicon.pasts[word]}
        present_lemmas = {reading.verb.infinitive for reading in readings}
        known = self.vocabulary.lemmas
        return not (past_lemmas & known and not present_lemmas & known)


VOWEL_GROUP = re.compile(r"ij|[aeiou]+")
GRAMMAR_MISTAKES = {"singular for a plural"}


def past_pattern(verb: Verb, kind: VerbClass) -> str:
    if kind is VerbClass.IRREGULAR:
        before, after = VOWEL_GROUP.search(verb.base), VOWEL_GROUP.search(verb.past_form(Number.SINGULAR, Clause.MAIN) or "")
        return f"{before.group()} → {after.group()}" if before and after else "other"
    if verb.stem.endswith(("t", "d")):
        return "stem ends in t or d"
    if verb.base[:-2].endswith(("v", "z")):
        return "v or z"
    if verb.base[:-2] != verb.stem:
        return "long vowel keeps two letters"
    return f"-{kofschip_ending(verb)[0]}" if kofschip_ending(verb) else "other"


def regularised(verb: Verb, number: Number) -> str | None:
    ending = kofschip_ending(verb)
    if ending is None or not verb.stem:
        return None
    return f"{verb.stem}{ending}{'n' if number is Number.PLURAL else ''}"


class MistakeQuestions:
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, kind: VerbClass = VerbClass.IRREGULAR, written: frozenset[str] = frozenset()):
        self.lexicon = lexicon
        self.kind = kind
        self.written = written
        self.pasts = PastQuestions(lexicon, vocabulary, kind)

    def real(self, word: str) -> bool:
        return word in self.lexicon.lemmas or word in self.written

    def irregular_mistakes(self, verb: Verb, past: str, number: Number, person: str) -> list[tuple[str, str]]:
        singular, plural = verb.past_form(Number.SINGULAR, Clause.MAIN), verb.past_form(Number.PLURAL, Clause.MAIN)
        found = [(regularised(verb, number), "regular ending")]
        if number is Number.SINGULAR and person == Person.SECOND.value:
            found.append((f"{past}t", "-t after jij"))
        if number is Number.PLURAL:
            found += [(singular, "singular for a plural"), (f"{singular}en", "plural built from the singular")]
            found.append((f"{singular}{singular[-1]}en", "doubled consonant"))
        return [(form, pattern) for form, pattern in found if form and form != past and form != plural]

    def regular_mistakes(self, verb: Verb, past: str, number: Number) -> list[tuple[str, str]]:
        ending = past[len(verb.stem):]
        found = []
        if verb.stem.endswith(("t", "d")):
            found.append((past[:len(verb.stem) - 1] + ending, "tt or dd"))
        else:
            other = {"te": "de", "de": "te", "ten": "den", "den": "ten"}.get(ending)
            pattern = "v or z" if verb.base[:-2].endswith(("v", "z")) else "te or de"
            found.append((f"{verb.stem}{other}" if other else None, pattern))
        if verb.base[:-2] != verb.stem and not verb.base[:-2].endswith(("v", "z")):
            doubled = verb.base[-3] == verb.base[-4]
            found.append((f"{verb.base[:-2]}{ending}", "double consonant dropped" if doubled else "long vowel keeps two letters"))
        if number is Number.PLURAL:
            found.append((past[:-1], "plural -n dropped"))
        return [(form, pattern) for form, pattern in found if form and form != past]

    def __call__(self, pair: Pair) -> Question | None:
        found = self.pasts(pair)
        if found is None:
            return None
        start, end = found.answer_span
        past = pair.dutch.text[start:end]
        verb = self.lexicon.verbs[found.facts["verb"]][0]
        number = Number(found.facts["number"])
        if self.kind is VerbClass.IRREGULAR:
            options = self.irregular_mistakes(verb, past.lower(), number, found.facts["person"])
        else:
            options = self.regular_mistakes(verb, past.lower(), number)
        options = [(form, pattern) for form, pattern in options if pattern in GRAMMAR_MISTAKES or not self.real(form)]
        if not options:
            return None
        wrong, pattern = options[pair.dutch.id // 2 % len(options)]
        wrong = capitalized_like(wrong, past)
        facts = {"verb": found.facts["verb"], "past": past.lower(), "mistake": wrong, "pattern": pattern}
        if pair.dutch.id % 2 == 0:
            return Question(pair.dutch, pair.translation, pair.dutch.text, (start, end), (past,), found.group, facts=facts, correct=True)
        question = replace(pair.dutch.text, start, end, wrong)
        return Question(pair.dutch, pair.translation, question, (start, start + len(wrong)), (past,), found.group, facts=facts, correct=False)
