from collections import Counter, defaultdict
from dataclasses import dataclass

from dutch_grammar.lexicon import Clause, Lexicon, Number, Person
from dutch_grammar.nt2lex import LEVELS
from dutch_grammar.past import DETERMINERS, NOT_SIMPLE_PAST, VerbClass, sentence_lemma, verb_class
from dutch_grammar.present import is_regular_present, jij_forms
from dutch_grammar.questions import MIN_PREFERRED_WORDS, MAX_WORDS, Question, rank_key
from dutch_grammar.tatoeba import Pair, Sentence
from dutch_grammar.text import tokenize
from dutch_grammar.vocabulary import Vocabulary

HIGHEST_LEVEL = "B2"
FIRST_LEVEL = "A1"
DIAERESES = {"ë", "ï", "ü", "ö"}
ZIJN_HEBBEN = frozenset({"zijn", "hebben"})
IRREGULAR_PRESENT = frozenset({"gaan", "doen", "staan", "slaan", "komen", "willen", "kunnen", "zullen", "mogen"})
MODALS = frozenset({"kunnen", "moeten", "willen", "mogen", "zullen"})


@dataclass(frozen=True)
class Example:
    sentence: Sentence
    translation: Sentence
    span: tuple[int, int]

    @classmethod
    def of(cls, question: Question) -> "Example":
        return cls(question.sentence, question.translation, question.answer_span)


@dataclass(frozen=True)
class VerbDrill:
    infinitive: str
    meaning: str
    past: str
    past_plural: str
    level: str
    frequency: int
    reverse: bool
    example: Example | None


def higher(first: str, second: str) -> str:
    return max(first, second, key=LEVELS.index)


def irregular_verbs(lexicon: Lexicon, levels: dict[str, str]) -> list[str]:
    return sorted(
        word for word, verbs in lexicon.verbs.items()
        if word in levels
        and LEVELS.index(levels[word]) <= LEVELS.index(HIGHEST_LEVEL)
        and word not in NOT_SIMPLE_PAST
        and not verbs[0].particle
        and not {verb.infinitive for verb in lexicon.participles.get(word, [])} - {word}
        and verb_class(verbs[0]) is VerbClass.IRREGULAR
    )


def examples_by_verb(questions: list[Question], vocabulary: Vocabulary) -> dict[str, list[Question]]:
    examples = defaultdict(list)
    for question in sorted(questions, key=lambda item: rank_key(item, vocabulary)):
        examples[question.facts["verb"]].append(question)
    return examples


def example(candidates: list[Question], past: str) -> Example | None:
    chosen = next((question for question in candidates if question.facts["past"] == past), next(iter(candidates), None))
    return Example.of(chosen) if chosen else None


def loose_examples(corpus: list[Pair], lexicon: Lexicon, vocabulary: Vocabulary, verbs: dict[str, str]) -> dict[str, Example]:
    owners = {
        past: verb for past, verb in verbs.items()
        if {reading.verb.infinitive for reading in lexicon.pasts.get(past, []) if not reading.verb.particle} == {verb}
        and past not in lexicon.participles
    }
    found = {}
    for pair in corpus:
        tokens = tokenize(pair.dutch.text)
        if not MIN_PREFERRED_WORDS <= len(tokens) <= MAX_WORDS:
            continue
        for index, token in enumerate(tokens):
            verb = owners.get(token.lower)
            if verb and sentence_lemma(lexicon.pasts[token.lower], tokens, index) != verb:
                continue
            if verb and not (index > 0 and tokens[index - 1].lower in DETERMINERS):
                key = (vocabulary.unknown(tokens), len(tokens), pair.dutch.id)
                if verb not in found or key < found[verb][0]:
                    found[verb] = (key, Example(pair.dutch, pair.translation, (token.start, token.end)))
    return {verb: example for verb, (_, example) in found.items()}


def verb_drills(
    lexicon: Lexicon,
    levels: dict[str, str],
    frequencies: dict[str, int],
    rule_level: str,
    examples: dict[str, list[Question]],
    corpus: list[Pair],
    vocabulary: Vocabulary,
) -> list[VerbDrill]:
    words = irregular_verbs(lexicon, levels)
    pasts = {word: lexicon.verbs[word][0].past_form(Number.SINGULAR, Clause.MAIN) for word in words}
    shared = Counter(pasts.values())
    missing = {past: word for word, past in pasts.items() if not examples.get(word)}
    fallback = loose_examples(corpus, lexicon, vocabulary, missing)
    return [
        VerbDrill(
            word,
            lexicon.meanings.get(word, ""),
            pasts[word],
            lexicon.verbs[word][0].past_form(Number.PLURAL, Clause.MAIN),
            higher(rule_level, levels[word]),
            frequencies.get(word, 0),
            shared[pasts[word]] == 1,
            example(examples.get(word, []), pasts[word]) or fallback.get(word),
        )
        for word in sorted(words, key=lambda word: (LEVELS.index(higher(rule_level, levels[word])), -frequencies.get(word, 0), word))
    ]


def by_level(drills: list[VerbDrill]) -> dict[str, int]:
    counts = defaultdict(int)
    for drill in drills:
        counts[drill.level] += 1
    return dict(sorted(counts.items()))


@dataclass(frozen=True)
class Conjugation:
    infinitive: str
    meaning: str
    level: str
    frequency: int
    cells: list[tuple[str, tuple[str, ...]]]
    rules: tuple[str, ...]


def conjugation_cells(verb) -> list[tuple[str, tuple[str, ...]]]:
    return [
        ("ik", verb.present_forms(Person.FIRST)),
        ("jij", jij_forms(verb)),
        ("u", verb.present_forms(Person.FORMAL)),
        ("hij/zij/het", verb.present_forms(Person.THIRD)),
        ("wij/jullie/zij", verb.present_forms(Person.PLURAL)),
    ]


def conjugation_rules(infinitive: str, rule: str) -> tuple[str, ...]:
    rules = [rule]
    if infinitive in ZIJN_HEBBEN:
        rules.append("zijn-and-hebben")
    if infinitive in IRREGULAR_PRESENT:
        rules.append("irregular-present")
    if infinitive in MODALS:
        rules.append("modal-verbs")
    return tuple(rules)


def conjugations(lexicon: Lexicon, levels: dict[str, str], frequencies: dict[str, int], rule: str) -> list[Conjugation]:
    found = []
    for word, level in levels.items():
        verbs = lexicon.verbs.get(word)
        if not verbs or verbs[0].particle or LEVELS.index(level) > LEVELS.index(HIGHEST_LEVEL):
            continue
        verb = verbs[0]
        cells = conjugation_cells(verb)
        if not all(forms for _, forms in cells):
            continue
        if level != FIRST_LEVEL and (is_regular_present(verb) or DIAERESES & set(word)):
            continue
        found.append(Conjugation(word, lexicon.meanings.get(word, ""), level, frequencies.get(word, 0), cells, conjugation_rules(word, rule)))
    return sorted(found, key=lambda item: (LEVELS.index(item.level), -item.frequency, item.infinitive))
