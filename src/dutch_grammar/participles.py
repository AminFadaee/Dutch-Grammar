import random
from enum import Enum

from dutch_grammar.lexicon import Lexicon, Verb
from dutch_grammar.nouns import without_accents
from dutch_grammar.past import KOFSCHIP, PastQuestions, VerbClass, kofschip_ending
from dutch_grammar.questions import GAP, Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, capitalized_like, replace, tokenize
from dutch_grammar.vocabulary import Vocabulary

GE = "ge"
AUXILIARIES = frozenset({"hebben", "zijn"})
STEM_ENDS = ("t", "d")
VOICED = ("v", "z")
SEPARABLE = "separable"
LOAN = "loan verb in -eren"
LOAN_ENDING = "eren"
UNSTRESSED_PREFIXES = ("be", "ge", "ver", "ont", "her", "er")


class ParticipleKind(Enum):
    REGULAR = "regular-participles"
    WITHOUT_GE = "participles-without-ge"
    IRREGULAR = "irregular-participles"


def regular_ending(verb: Verb) -> str | None:
    if not verb.stem:
        return None
    if verb.stem.endswith(STEM_ENDS):
        return ""
    ending = kofschip_ending(verb)
    return ending[0] if ending else None


def regular_participle(verb: Verb) -> str | None:
    ending = regular_ending(verb)
    return None if ending is None or verb.particle else f"{GE}{verb.stem}{ending}"


def participle_kind(verb: Verb) -> ParticipleKind | None:
    if not verb.participle or verb.particle:
        return None
    regular = regular_participle(verb)
    if regular and without_accents(verb.participle) == without_accents(regular):
        return ParticipleKind.REGULAR
    if regular and verb.participle == regular.removeprefix(GE):
        return ParticipleKind.WITHOUT_GE
    return ParticipleKind.IRREGULAR


def participle_pattern(verb: Verb) -> str:
    if verb.stem.endswith(STEM_ENDS):
        return "stem ends in t or d"
    if verb.base[:-2].endswith(VOICED):
        return "v or z"
    return f"-{regular_ending(verb)}"


def kind_of(verb: Verb) -> str | None:
    if verb.particle and verb.participle:
        return SEPARABLE
    kind = participle_kind(verb)
    return kind.value if kind else None


def is_loan(verb: Verb, lexicon: Lexicon) -> bool:
    if not verb.infinitive.endswith(LOAN_ENDING) or verb.infinitive.startswith(UNSTRESSED_PREFIXES) or verb.infinitive not in lexicon.pronunciations:
        return False
    from dutch_grammar.stress import stressed_syllable

    ipa, parts = lexicon.pronunciations[verb.infinitive]
    return len(parts) >= 3 and stressed_syllable(ipa, len(parts)) == len(parts) - 2


def irregular_pattern(verb: Verb) -> str:
    if verb.participle == f"{GE}{verb.infinitive}":
        return "ge- + infinitive"
    if verb.participle.endswith("cht"):
        return "-cht"
    return "-en with a vowel change" if verb.participle.endswith("en") else "one of a kind"


def kind_pattern(verb: Verb, kind: str) -> str:
    if kind == ParticipleKind.IRREGULAR.value:
        return irregular_pattern(verb)
    if kind == SEPARABLE:
        return "separable: ge- in the middle"
    if kind == LOAN:
        return "-eren loan verb keeps ge-"
    if kind == ParticipleKind.WITHOUT_GE.value:
        return "unstressed prefix, no ge-"
    return participle_pattern(verb)


class ParticipleReader:
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, kinds: frozenset[str] = frozenset({ParticipleKind.REGULAR.value})):
        self.lexicon = lexicon
        self.vocabulary = vocabulary
        self.kinds = kinds

    def kind(self, verb: Verb) -> str | None:
        kind = kind_of(verb)
        if kind == ParticipleKind.IRREGULAR.value and not verb.participle.startswith(GE):
            return ParticipleKind.WITHOUT_GE.value
        return LOAN if LOAN in self.kinds and kind == ParticipleKind.REGULAR.value and is_loan(verb, self.lexicon) else kind

    def regular(self, tokens: list[Token], index: int) -> Verb | None:
        word = tokens[index].lower
        verbs = {
            verb.infinitive: verb for verb in self.lexicon.participles.get(word, [])
            if verb.infinitive in self.vocabulary.lemmas and self.kind(verb) in self.kinds
        }
        if len(verbs) != 1:
            return None
        verb = next(iter(verbs.values()))
        return verb if perfect_auxiliary(self.lexicon, tokens[:index]) in verb.auxiliaries else None


def perfect_auxiliary(lexicon: Lexicon, tokens: list[Token]) -> str | None:
    found = {reading.verb.infinitive for token in tokens for reading in lexicon.presents.get(token.lower, [])} & AUXILIARIES
    past = {reading.verb.infinitive for token in tokens for reading in lexicon.pasts.get(token.lower, [])} & AUXILIARIES
    return found.pop() if len(found) == 1 and not past else None


class ParticipleQuestions(ParticipleReader):
    def __init__(
        self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool, written: frozenset[str] = frozenset(),
        kinds: frozenset[str] = frozenset({ParticipleKind.REGULAR.value}),
    ):
        super().__init__(lexicon, vocabulary, kinds)
        self.mistakes = mistakes
        self.written = written

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            verb = self.regular(tokens, index)
            if verb is None or verb.participle == verb.infinitive:
                continue
            facts = {"verb": verb.infinitive, "pattern": kind_pattern(verb, self.kind(verb))}
            if not self.mistakes:
                shown = capitalized_like(verb.infinitive, token.text)
                question = replace(pair.dutch.text, token.start, token.end, shown)
                return Question(pair.dutch, pair.translation, question, (token.start, token.start + len(shown)), (token.text,), verb.infinitive, facts=facts)
            wrong = self.mistakes_for(verb)
            if not wrong:
                return None
            mistake = wrong[pair.dutch.id // 2 % len(wrong)]
            if pair.dutch.id % 2 == 0:
                return Question(
                    pair.dutch, pair.translation, pair.dutch.text, (token.start, token.end), (token.text,), verb.infinitive,
                    facts={**facts, "mistake": mistake}, correct=True,
                )
            question = replace(pair.dutch.text, token.start, token.end, mistake)
            return Question(
                pair.dutch, pair.translation, question, (token.start, token.start + len(mistake)), (token.text,), verb.infinitive,
                facts={**facts, "mistake": mistake}, correct=False,
            )
        return None

    def mistakes_for(self, verb: Verb) -> list[str]:
        kind = self.kind(verb)
        if kind == ParticipleKind.IRREGULAR.value:
            ending = "" if verb.stem.endswith(STEM_ENDS) else "t" if verb.stem.endswith(KOFSCHIP) else "d"
            candidates = [f"{GE}{verb.stem}{ending}" if verb.stem else None]
        elif kind == ParticipleKind.WITHOUT_GE.value:
            candidates = [f"{GE}{verb.participle}"]
        elif kind == SEPARABLE:
            rest = verb.participle[len(verb.particle):]
            candidates = [f"{GE}{verb.particle}{rest.removeprefix(GE)}"]
        elif kind == LOAN:
            candidates = [verb.participle.removeprefix(GE)]
        else:
            naive = verb.base[:-2]
            candidates = [f"{GE}{naive}{regular_ending(verb)}" if naive != verb.stem else None]
            if verb.stem.endswith(STEM_ENDS):
                candidates.append(f"{GE}{verb.stem}{verb.stem[-1]}")
        return [
            form for form in candidates
            if form and form != verb.participle and not {form, form.capitalize()} & self.lexicon.lemmas.keys() and form not in self.written
        ]


def other_ending(form: str, plural: bool) -> str:
    ending = form[-3:] if plural else form[-2:]
    swapped = {"te": "de", "de": "te", "ten": "den", "den": "ten"}[ending]
    return f"{form[:-len(ending)]}{swapped}"


class KofschipQuestions(ParticipleReader):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary):
        super().__init__(lexicon, vocabulary)
        self.pasts = PastQuestions(lexicon, vocabulary, VerbClass.REGULAR)

    def __call__(self, pair: Pair) -> Question | None:
        makers = [self.participle, self.past]
        if pair.dutch.id % 2:
            makers.reverse()
        return next((question for make in makers if (question := make(pair))), None)

    def choice(self, pair: Pair, start: int, end: int, wrong: str, verb: Verb, kind: str) -> Question:
        real = pair.dutch.text[start:end]
        options = [real, capitalized_like(wrong, real)]
        random.Random(pair.dutch.id).shuffle(options)
        question = replace(pair.dutch.text, start, end, GAP)
        return Question(
            pair.dutch, pair.translation, question, (start, start + len(GAP)), (real,), verb.infinitive,
            options=tuple(options), facts={"verb": verb.infinitive, "pattern": f"{kind}, {participle_pattern(verb)}"},
        )

    def participle(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            verb = self.regular(tokens, index)
            if verb is None or verb.stem.endswith(STEM_ENDS):
                continue
            wrong = f"{token.lower[:-1]}{'d' if token.lower.endswith('t') else 't'}"
            return self.choice(pair, token.start, token.end, wrong, verb, "participle")
        return None

    def past(self, pair: Pair) -> Question | None:
        found = self.pasts(pair)
        if found is None:
            return None
        start, end = found.answer_span
        verb = self.lexicon.verbs[found.facts["verb"]][0]
        word = pair.dutch.text[start:end].lower()
        plural = word.endswith("n")
        if verb.stem.endswith(STEM_ENDS):
            if plural:
                return None
            wrong = f"{verb.stem}e"
        else:
            wrong = other_ending(word, plural)
        return self.choice(pair, start, end, wrong, verb, "simple past")


IRREGULAR_KINDS = frozenset({ParticipleKind.IRREGULAR.value})
WITHOUT_GE_KINDS = frozenset({ParticipleKind.WITHOUT_GE.value, SEPARABLE, LOAN})
