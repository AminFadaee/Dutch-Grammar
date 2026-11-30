import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from random import Random

from dutch_grammar.clauses import plainly_verb
from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.lexicon import Adjective, Clause, Lexicon, Number, Person, Verb
from dutch_grammar.nouns import (
    OTHER_PLURAL,
    irregular_pattern,
    regular_plural,
)
from dutch_grammar.nt2lex import LEVELS
from dutch_grammar.numbers import (
    DAYS,
    MONTHS,
    NumberWords,
    clock_drill_times,
    dutch_times,
)
from dutch_grammar.participles import (
    AUXILIARIES,
    ParticipleKind,
    participle_kind,
    perfect_auxiliary,
)
from dutch_grammar.past import (
    DETERMINERS,
    INTENSIFIERS,
    NOT_SIMPLE_PAST,
    VerbClass,
    nominal_context,
    sentence_lemma,
    verb_class,
)
from dutch_grammar.present import is_regular_present, jij_forms
from dutch_grammar.questions import MAX_WORDS, MIN_PREFERRED_WORDS, Question, rank_key
from dutch_grammar.tatoeba import Pair, Sentence
from dutch_grammar.text import Token, tokenize
from dutch_grammar.verbs_a2 import d_stem
from dutch_grammar.vocabulary import Vocabulary

HIGHEST_LEVEL = "B2"
FIRST_LEVEL = "A1"
MIN_AUXILIARY_SIGHTINGS = 4
MIN_AUXILIARY_SHARE = 0.8
MAX_SPLIT_WORDS = 4
DIAERESES = {"ë", "ï", "ü", "ö"}
ZIJN_HEBBEN = frozenset({"zijn", "hebben"})
IRREGULAR_PRESENT = frozenset({"gaan", "doen", "staan", "slaan", "komen", "willen", "kunnen", "zullen", "mogen"})
MODALS = frozenset({"kunnen", "moeten", "willen", "mogen", "zullen"})
SIMPLE_PAST_LEVEL = "A2"
PARTICIPLE_LEVELS = {ParticipleKind.REGULAR: "A1", ParticipleKind.WITHOUT_GE: "A2", ParticipleKind.IRREGULAR: "A2"}


@dataclass(frozen=True)
class Example:
    sentence: Sentence
    translation: Sentence
    span: tuple[int, int]
    written: bool = False

    @classmethod
    def of(cls, question: Question) -> "Example":
        return cls(question.sentence, question.translation, question.answer_span)


@dataclass(frozen=True)
class FormDrill:
    infinitive: str
    meaning: str
    form: str
    forms: str
    level: str
    frequency: int
    reverse: bool
    rules: tuple[str, ...]
    example: Example | None
    duolingo: bool = False


class WrittenExampleError(ValueError):
    pass


def allowed_highlights(group: str, drill: FormDrill) -> Callable[[str], bool]:
    if group == "simple-past":
        pasts = {form for part in drill.forms.split(" · ")[1:] for form in part.split(" / ")}
        return lambda highlight: highlight in pasts
    if group == "separable":
        particle = drill.forms.split(" · ")[0].split("…")[1].strip()
        return lambda highlight: highlight.split()[-1] == particle and 2 <= len(highlight.split()) <= MAX_SPLIT_WORDS
    return lambda highlight: highlight == drill.form


def written_example(group: str, drill: FormDrill, entry: dict[str, str]) -> Example:
    sentence, highlight = entry["sentence"], entry["highlight"]
    found = [match.start() for match in re.finditer(rf"(?<!\w){re.escape(highlight)}(?!\w)", sentence)]
    if len(found) != 1 or not allowed_highlights(group, drill)(highlight):
        raise WrittenExampleError(f"{group}/{drill.infinitive}: {highlight!r} doesn't fit {sentence!r}")
    span = (found[0], found[0] + len(highlight))
    return Example(Sentence(0, sentence, ""), Sentence(0, entry["translation"], ""), span, written=True)


def with_written(group: str, drills: list[FormDrill], written: dict[str, dict[str, dict[str, str]]]) -> list[FormDrill]:
    entries = written.get(group, {})
    return [
        replace(drill, example=written_example(group, drill, entries[drill.infinitive]))
        if drill.example is None and drill.infinitive in entries else drill
        for drill in drills
    ]


def higher(first: str, second: str) -> str:
    return max(first, second, key=LEVELS.index)


def drillable(lexicon: Lexicon, word: str, levels: dict[str, str], used: Counter) -> Verb | None:
    verbs = lexicon.verbs.get(word)
    if not verbs or verbs[0].particle or word in NOT_SIMPLE_PAST or LEVELS.index(levels[word]) > LEVELS.index(HIGHEST_LEVEL):
        return None
    if {verb.infinitive for verb in lexicon.participles.get(word, [])} - {word}:
        return None
    candidates = [verb for verb in verbs if not verb.particle]
    if len({verb.past_form(Number.SINGULAR, Clause.MAIN) for verb in candidates}) == 1:
        return verbs[0]
    return verbs[0] if most_used(candidates, used) is verbs[0] else None


def most_used(verbs: list[Verb], used: Counter) -> Verb | None:
    counts = sorted(((sum(used[form] for form in set(verb.past.values()) | {verb.participle}), verb) for verb in verbs), key=lambda item: -item[0])
    if counts[0][0] == 0 or counts[0][0] == counts[1][0]:
        return None
    return counts[0][1]


def word_counts(corpus: list[Pair]) -> Counter:
    return Counter(token.lower for pair in corpus for token in tokenize(pair.dutch.text))


def examples_by_verb(questions: list[Question], vocabulary: Vocabulary) -> dict[str, list[Question]]:
    examples = defaultdict(list)
    for question in sorted(questions, key=lambda item: rank_key(item, vocabulary)):
        examples[question.facts["verb"]].append(question)
    return examples


def example(candidates: list[Question], form: str, forms: set[str]) -> Example | None:
    matching = [question for question in candidates if question.sentence.text[slice(*question.answer_span)].lower() in forms]
    chosen = next((question for question in matching if question.facts.get("past") == form), next(iter(matching), None))
    return Example.of(chosen) if chosen else None


def loose_examples(
    corpus: list[Pair], lexicon: Lexicon, vocabulary: Vocabulary, forms: dict[str, str], owner: Callable[[list[Token], int], str | None],
    after_determiners: bool = False,
) -> dict[str, Example]:
    found = {}
    for pair in corpus:
        tokens = tokenize(pair.dutch.text)
        if not MIN_PREFERRED_WORDS <= len(tokens) <= MAX_WORDS:
            continue
        for index, token in enumerate(tokens):
            verb = forms.get(token.lower)
            if verb is None or owner(tokens, index) != verb or (not after_determiners and index > 0 and tokens[index - 1].lower in DETERMINERS):
                continue
            key = (vocabulary.unknown(tokens), len(tokens), pair.dutch.id)
            if verb not in found or key < found[verb][0]:
                found[verb] = (key, Example(pair.dutch, pair.translation, (token.start, token.end)))
    return {verb: example for verb, (_, example) in found.items()}


def ordered(drills: list[FormDrill]) -> list[FormDrill]:
    return sorted(drills, key=lambda drill: (LEVELS.index(drill.level), -drill.frequency, drill.infinitive))


def simple_past_group(
    lexicon: Lexicon, levels: dict[str, str], frequencies: dict[str, int], examples: dict[str, list[Question]], corpus: list[Pair], vocabulary: Vocabulary,
) -> list[FormDrill]:
    used = word_counts(corpus)
    chosen = {}
    for word, level in levels.items():
        verb = drillable(lexicon, word, levels, used)
        kind = verb_class(verb) if verb else None
        if kind is None or (kind is VerbClass.REGULAR and level != FIRST_LEVEL):
            continue
        chosen[word] = (verb, kind)
    pasts = {word: verb.past_form(Number.SINGULAR, Clause.MAIN) for word, (verb, _) in chosen.items()}
    shared = Counter(pasts.values())
    unique_owner = lambda tokens, index: owner_of_past(lexicon, tokens, index)
    fallback = loose_examples(corpus, lexicon, vocabulary, {past: word for word, past in pasts.items() if not examples.get(word)}, unique_owner)
    return ordered([
        FormDrill(
            word, lexicon.meanings.get(word, ""), pasts[word],
            f"{word} · {' / '.join(verb.past_forms(Number.SINGULAR))} · {' / '.join(verb.past_forms(Number.PLURAL))}",
            higher(SIMPLE_PAST_LEVEL, levels[word]), frequencies.get(word, 0),
            kind is VerbClass.IRREGULAR and shared[pasts[word]] == 1,
            (f"simple-past-{kind.value}",),
            example(examples.get(word, []), pasts[word], set(verb.past.values()) | {form for forms in verb.past_alternatives.values() for form in forms}) or fallback.get(word),
        )
        for word, (verb, kind) in chosen.items()
    ])


def reads_as_present(lexicon: Lexicon, tokens: list[Token], index: int) -> bool:
    persons = {reading.person for reading in lexicon.presents.get(tokens[index].lower, [])}
    before = tokens[index - 1].lower if index else ""
    after = tokens[index + 1].lower if index + 1 < len(tokens) else ""
    return (before == "ik" and Person.FIRST in persons) or (after in ("je", "jij") and Person.SECOND_INVERTED in persons)


def owner_of_past(lexicon: Lexicon, tokens: list[Token], index: int) -> str | None:
    readings = lexicon.pasts.get(tokens[index].lower, [])
    plain = {reading.verb.infinitive for reading in readings if not reading.verb.particle}
    word = tokens[index].lower
    if len(plain) != 1 or word in lexicon.participles or nominal_context(lexicon, tokens, index) or reads_as_present(lexicon, tokens, index):
        return None
    lemma = sentence_lemma(readings, tokens, index)
    return lemma if lemma in plain else None


def auxiliary_forms(auxiliaries: tuple[str, ...], participle: str) -> str:
    third = {"hebben": "heeft", "zijn": "is"}
    return " ".join(["/".join(third[auxiliary] for auxiliary in auxiliaries), participle]).strip()


def observed_auxiliaries(lexicon: Lexicon, corpus: list[Pair], participles: dict[str, str]) -> dict[str, tuple[str, ...]]:
    counts = {form: Counter() for form in participles}
    for pair in corpus:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            if token.lower in counts and (auxiliary := perfect_auxiliary(lexicon, tokens[:index])):
                counts[token.lower][auxiliary] += 1
    found = {}
    for form, seen in counts.items():
        if seen and seen.total() >= MIN_AUXILIARY_SIGHTINGS:
            auxiliary, count = seen.most_common(1)[0]
            if count / seen.total() >= MIN_AUXILIARY_SHARE:
                found[participles[form]] = (auxiliary,)
    return found


def participle_group(lexicon: Lexicon, levels: dict[str, str], frequencies: dict[str, int], corpus: list[Pair], vocabulary: Vocabulary) -> list[FormDrill]:
    used = word_counts(corpus)
    chosen = {}
    for word, level in levels.items():
        verb = drillable(lexicon, word, levels, used)
        kind = participle_kind(verb) if verb else None
        if kind is None or (kind is not ParticipleKind.IRREGULAR and level != FIRST_LEVEL):
            continue
        chosen[word] = (verb, kind)
    participles = {verb.participle: word for word, (verb, _) in chosen.items()}
    unsure = {verb.participle: word for word, (verb, _) in chosen.items() if verb.assumed_auxiliary}
    observed = observed_auxiliaries(lexicon, corpus, unsure)
    auxiliaries = {word: drill_auxiliaries(verb, observed.get(word)) for word, (verb, _) in chosen.items()}
    found = loose_examples(
        corpus, lexicon, vocabulary, participles,
        lambda tokens, index: owner_of_participle(lexicon, tokens, index, set(chosen), auxiliaries, set(levels)),
    )
    return ordered([
        FormDrill(
            word, lexicon.meanings.get(word, ""), verb.participle, f"{word} · {auxiliary_forms(auxiliaries[word], ' / '.join(verb.participles))}",
            higher(PARTICIPLE_LEVELS[kind], levels[word]), frequencies.get(word, 0), False,
            (kind.value, "perfect-tense", "hebben-or-zijn"), found.get(word),
        )
        for word, (verb, kind) in chosen.items()
    ])


def drill_auxiliaries(verb: Verb, observed: tuple[str, ...] | None) -> tuple[str, ...]:
    if not verb.auxiliaries:
        return observed or ()
    if verb.assumed_auxiliary and observed and observed != verb.auxiliaries:
        return ()
    return verb.auxiliaries


def owner_of_participle(
    lexicon: Lexicon, tokens: list[Token], index: int, drilled: set[str], auxiliaries: dict[str, tuple[str, ...]], known: set[str],
) -> str | None:
    word = tokens[index].lower
    verbs = {verb.infinitive for verb in lexicon.participles.get(word, []) if not verb.particle}
    owners = verbs & drilled if len(verbs) > 1 and not (verbs - drilled) & known else verbs
    if len(owners) != 1 or not plain_participle(lexicon, tokens, index):
        return None
    owner = owners.pop()
    auxiliary = perfect_auxiliary(lexicon, tokens[:index])
    return owner if auxiliary and auxiliary in (auxiliaries.get(owner) or AUXILIARIES) else None


def plain_participle(lexicon: Lexicon, tokens: list[Token], index: int) -> bool:
    before = tokens[index - 1].lower if index else ""
    after = tokens[index + 1].lower if index + 1 < len(tokens) else ""
    subordinate = any(token.lower in SUBORDINATORS for token in tokens[:index])
    return (
        before not in INTENSIFIERS | {"te", "dan", "om"}
        and not (after and (lexicon.participles.get(after) or after in lexicon.verbs))
        and not (tokens[index].lower in lexicon.pasts and subordinate)
    )


def by_level(drills: list) -> dict[str, int]:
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


@dataclass(frozen=True)
class GridDrill:
    key: str
    title: str
    header: str
    prompt: str
    level: str
    cells: list[tuple[str, tuple[str, ...]]]
    spoken: str
    rules: tuple[str, ...]
    letters: tuple[str, ...] = ()


NUMBER_GROUPS = (
    ("1–10", range(1, 11)), ("11–19", range(11, 20)), *((f"{tens}–{tens + 9}", range(tens, tens + 10)) for tens in range(20, 100, 10)),
)


def number_grids(words: NumberWords, rule: str) -> list[GridDrill]:
    grids = []
    for ordinal in (False, True):
        groups = [*NUMBER_GROUPS, *(() if ordinal else (("100 and 1000", (100, 1000)),))]
        for title, values in groups:
            cells = [
                (f"{value}e" if ordinal else str(value), (word,))
                for value in values
                if (word := words.ordinal(value) if ordinal else words.cardinal(value))
            ]
            kind = "ordinals" if ordinal else "cardinals"
            grids.append(GridDrill(
                f"numbers/{kind}/{title}", f"{title}{'e' if ordinal else ''}", "Ordinal numbers" if ordinal else "Numbers",
                "Write in words", FIRST_LEVEL, cells, ", ".join(forms[0] for _, forms in cells) + ".", (rule,),
            ))
    return grids


def calendar_grids(lexicon: Lexicon, rule: str) -> list[GridDrill]:
    grids = []
    for key, header, names in (("days", "Days of the week", DAYS), ("months", "Months", MONTHS)):
        cells = [(name, (lexicon.glossed_nouns[name],)) for name in names if name in lexicon.glossed_nouns]
        grids.append(GridDrill(
            f"calendar/{key}", header.lower(), header, "In Dutch", FIRST_LEVEL, cells,
            ", ".join(forms[0] for _, forms in cells) + ".", (rule,),
        ))
    return grids


def clock_questions() -> list[Question]:
    questions = []
    for time in clock_drill_times():
        readings = dutch_times(time)
        sentence = Sentence(0, f"Het is {readings[0]}.", "")
        question = f"Het is {time.digits}."
        start = len("Het is ")
        questions.append(Question(
            sentence, Sentence(0, f"It's {time.digits}.", ""), question, (start, start + len(time.digits)), readings,
            f":{time.minute:02d}", facts={"pattern": f":{time.minute:02d}"},
        ))
    return questions


PRONOUN_ROWS = (
    ("ik", {"first-person", "singular"}), ("jij", {"second-person", "singular"}), ("u", {"second-person", "formal"}),
    ("hij", {"masculine", "third-person"}), ("zij (she)", {"feminine", "third-person"}), ("het", {"neuter", "third-person"}),
    ("wij", {"first-person", "plural"}), ("jullie", {"second-person", "plural"}), ("zij (they)", {"third-person", "plural"}),
)
PRONOUN_CASES = (
    ("objective", "Object pronouns", "Object form", "object-pronouns"),
    ("possessive", "Possessive pronouns", "Before a noun", "possessive-pronouns"),
)
NOT_TABLE_FORMS = {"predicative", "reflexive", "archaic", "genitive"}
LIST_ITEM = re.compile(r"^- _(?P<word>[\w ]+)_ \((?P<gloss>[^)]+)\)", re.MULTILINE)
DEMONSTRATIVE_ITEM = re.compile(r"^- (?:_(?P<noun>(?:de|het) \w+)_|plural), (?P<distance>close|far): (?P<forms>.+?) \(", re.MULTILINE)
ITALIC = re.compile(r"_([^_]+)_")


def spoken_cells(cells: list[tuple[str, tuple[str, ...]]]) -> str:
    return ". ".join(f"{label.split(' (')[0]}, {forms[0]}" for label, forms in cells) + "."


def pronoun_grids(lexicon: Lexicon) -> list[GridDrill]:
    grids = []
    for case, header, prompt, rule in PRONOUN_CASES:
        cells = []
        for label, tags in PRONOUN_ROWS:
            forms = []
            for form, form_tags in lexicon.pronoun_table:
                if case not in form_tags or not tags <= form_tags or form_tags & NOT_TABLE_FORMS:
                    continue
                if ("formal" in form_tags) != ("formal" in tags) or form == "-" or "'" in form or form in forms:
                    continue
                forms.append(form)
            if forms:
                cells.append((label, tuple(forms)))
        grids.append(GridDrill(f"pronouns/{case}", header.lower(), header, prompt, FIRST_LEVEL, cells, spoken_cells(cells), (rule,)))
    return grids


INFLECTED_QUESTION_WORDS = {"welke": ("welk",)}


def question_word_grid(rule: Rule, rule_id: str) -> GridDrill:
    cells = [
        (match["gloss"], (match["word"], *INFLECTED_QUESTION_WORDS.get(match["word"], ())))
        for match in LIST_ITEM.finditer(rule.details.split("## Examples")[0])
    ]
    spoken = ". ".join(forms[0] for _, forms in cells) + "."
    return GridDrill("pronouns/question-words", "question words", "Question words", "In Dutch", rule.level, cells, spoken, (rule_id,))


def demonstrative_grid(rule: Rule, rule_id: str) -> GridDrill:
    cells, phrases = [], []
    for match in DEMONSTRATIVE_ITEM.finditer(rule.details.split("## Examples")[0]):
        for phrase in ITALIC.findall(match["forms"]):
            demonstrative, noun = phrase.split(" ", 1)
            cells.append((f"{match['noun'] or noun}, {match['distance']}", (demonstrative,)))
            phrases.append(phrase)
    spoken = ". ".join(phrases) + "."
    return GridDrill("pronouns/demonstratives", "this and that", "Deze, die, dit, dat", "Which word?", rule.level, cells, spoken, (rule_id,))


ALPHABET_LINE = re.compile(r"The whole alphabet, out loud: _([^_]+)_")
Y_LINE = re.compile(r"^- The y is called .*$", re.MULTILINE)
IJ_ON_THE_PHONE = re.compile(r"_([^_]+)_ means i plus j")
ALPHABET_GROUPS = ("abcdefg", "hijklmn", "opqrstu", "vwxyz")
NAME = re.compile(r"[a-z]{3,8}")
SPELLED_NAMES = 40
POSTCODES = 30
SURPRISING_LETTERS = {*"gjqvwxz", "y", "ij"}
POSTCODE_LETTERS = "ABCDEGHJKLMNPRSTVWXZ"
POSTCODE_PAIRS_NOT_USED = {"SS", "SD", "SA"}


@dataclass(frozen=True)
class GridSet:
    title: str
    cells: list[tuple[str, tuple[str, ...]]]
    letters: tuple[str, ...] = ()
    spoken: str = ""


@dataclass(frozen=True)
class RotatingGrid:
    key: str
    header: str
    prompt: str
    level: str
    sets: list[GridSet]
    rules: tuple[str, ...]


def letter_names(rule: Rule) -> dict[str, tuple[str, ...]]:
    names = dict(zip("abcdefghijklmnopqrstuvwxyz", ((name,) for name in ALPHABET_LINE.search(rule.details)[1].split(", ")), strict=True))
    names["y"] = tuple(dict.fromkeys([*names["y"], *ITALIC.findall(Y_LINE.search(rule.details)[0])]))
    names["ij"] = (IJ_ON_THE_PHONE.search(rule.details)[1], *names["y"][:1])
    return names


def spelled(word: str) -> tuple[str, ...]:
    return tuple(re.findall(r"ij|[a-z]", word.lower()))


def letter_cells(units: tuple[str, ...], names: dict[str, tuple[str, ...]]) -> list[tuple[str, tuple[str, ...]]]:
    return [(unit.upper() if unit != "ij" else "IJ", names[unit]) for unit in units]


def alphabet_grids(rule: Rule, rule_id: str) -> list[GridDrill]:
    names = letter_names(rule)
    return [
        GridDrill(
            f"alphabet/{group[0]}-{group[-1]}", f"{group[0].upper()}–{group[-1].upper()}", "The alphabet", "Name the letters",
            rule.level, letter_cells(tuple(group), names), "", (rule_id,), tuple(group),
        )
        for group in ALPHABET_GROUPS
    ]


def spelling_grids(rule: Rule, rule_id: str, lexicon: Lexicon, pairs: Iterable[Pair]) -> list[RotatingGrid]:
    names = letter_names(rule)
    seen = Counter(
        token.text for pair in pairs for token in tokenize(pair.dutch.text)[1:]
        if token.text in lexicon.given_names and lexicon.parts_of_speech[token.text] == {"name"} and token.lower not in lexicon.parts_of_speech
    )
    chosen = [
        name for name, _ in seen.most_common() if NAME.fullmatch(name.lower()) and set(spelled(name)) & SURPRISING_LETTERS
    ][:SPELLED_NAMES]
    random = Random(rule_id)
    postcodes = []
    while len(postcodes) < POSTCODES:
        code = f"{random.randint(1000, 9999)} {random.choice(POSTCODE_LETTERS)}{random.choice(POSTCODE_LETTERS)}"
        if code[-2:] not in POSTCODE_PAIRS_NOT_USED and code not in postcodes:
            postcodes.append(code)
    return [
        RotatingGrid(
            "alphabet/names", "Spell a name", "Spell it, letter by letter", rule.level,
            [GridSet(name, letter_cells(spelled(name), names), spelled(name)) for name in chosen], (rule_id,),
        ),
        RotatingGrid(
            "alphabet/postcodes", "Spell a postcode", "Spell the letters", rule.level,
            [GridSet(code, letter_cells(spelled(code[-2:]), names), spelled(code[-2:])) for code in postcodes], (rule_id,),
        ),
    ]


PLURAL_LEVEL = "A2"
NOT_DRILLED = {"-heid becomes -heden", OTHER_PLURAL}
DRILLED_LEVELS = LEVELS[:LEVELS.index("B2") + 1]


def irregular_plural_group(
    lexicon: Lexicon, levels: dict[str, str], frequencies: dict[str, int], corpus: list[Pair], vocabulary: Vocabulary,
) -> list[FormDrill]:
    chosen = {}
    for noun, level in levels.items():
        plurals = sorted(lexicon.noun_plurals.get(noun, ()))
        if not plurals or " " in noun or level not in DRILLED_LEVELS or "pron" in lexicon.parts_of_speech.get(noun, ()):
            continue
        drilled = [plural for plural in plurals if irregular_pattern(noun, plural) not in NOT_DRILLED and "'" not in plural]
        if lexicon.article(noun) and drilled and not any(regular_plural(noun, plural) or plural == noun for plural in plurals):
            chosen[noun] = (drilled[0], plurals)
    heads = {
        noun: value for noun, value in chosen.items()
        if not any(noun.endswith(head) and noun != head and value[0].endswith(chosen[head][0]) for head in chosen)
    }
    owners = {plural: noun for noun, (plural, _) in heads.items()}
    def owner(tokens: list[Token], index: int) -> str | None:
        word = tokens[index].lower
        singulars = lexicon.singulars.get(word, set())
        return next(iter(singulars)) if len(singulars) == 1 and not lexicon.is_finite(word) else None

    found = loose_examples(corpus, lexicon, vocabulary, owners, owner, after_determiners=True)
    shared = Counter(plural for plural, _ in heads.values())
    return ordered([
        FormDrill(
            noun, lexicon.noun_glosses.get(noun, ""), plural, f"{lexicon.article(noun)} {noun} · de {' / '.join(plurals)}",
            higher(PLURAL_LEVEL, levels[noun]), frequencies.get(noun, 0), shared[plural] == 1, ("irregular-plurals",), found.get(noun),
        )
        for noun, (plural, plurals) in heads.items()
    ])


REFLEXIVE_ITEM = re.compile(r"^- (?P<who>_.+?_)(?: \((?P<note>[^)]*)\))?: (?P<forms>.+)$", re.MULTILINE)


def reflexive_grid(rule: Rule, rule_id: str) -> GridDrill:
    cells = []
    for match in REFLEXIVE_ITEM.finditer(rule.details.split("## Examples")[0]):
        who = " / ".join(ITALIC.findall(match["who"])) + (f" ({match['note']})" if match["note"] else "")
        cells.append((who, tuple(ITALIC.findall(match["forms"]))))
    spoken = ". ".join(f"{who.split(' ')[0]}, {forms[0]}" for who, forms in cells) + "."
    return GridDrill("pronouns/reflexive", "reflexive pronouns", "Reflexive pronouns", "Reflexive form", rule.level, cells, spoken, (rule_id,))


DT_LABELS = (
    ("ik", Person.FIRST), ("jij", Person.SECOND), ("jij, after the verb", Person.SECOND_INVERTED), ("u", Person.FORMAL),
    ("hij", Person.THIRD),
)
DT_LEVELS = LEVELS[:LEVELS.index("B1") + 1]


def dt_grid(lexicon: Lexicon, levels: dict[str, str], frequencies: dict[str, int], rule: str) -> RotatingGrid:
    chosen = []
    for word, level in levels.items():
        verb = next((verb for verb in lexicon.verbs.get(word, []) if not verb.particle), None)
        if verb is None or level not in DT_LEVELS or not is_regular_present(verb) or not d_stem(verb):
            continue
        forms = [(label, verb.present_form(person, Clause.MAIN)) for label, person in DT_LABELS]
        if all(form for _, form in forms):
            chosen.append((LEVELS.index(level), -frequencies.get(word, 0), word, forms))
    sets = [
        GridSet(
            word, [(label, (form,)) for label, form in forms], (),
            ", ".join(f"{form} jij" if label.startswith("jij,") else f"{label} {form}" for label, form in forms) + ".",
        )
        for _, _, word, forms in sorted(chosen)
    ]
    return RotatingGrid("dt/verbs", "Verbs with a d stem", "Conjugate", "A2", sets, (rule,))


SEPARABLE_LEVELS = LEVELS[:LEVELS.index("A2") + 1]


PRONOMINAL_STARTS = {"waar", "daar", "hier", "er"}
CIRCUMPOSITIONS = {"af": {"van"}, "toe": {"naar", "op"}, "binnen": {"naar"}, "buiten": {"naar"}, "heen": {"door", "over"}, "uit": {"van"}}
SUBORDINATORS = {"waar", "dat", "die", "omdat", "als", "toen", "wanneer", "terwijl", "of", "wie", "wat", "hoewel", "nadat", "voordat", "zodat"}


def is_finite_form(lexicon: Lexicon, word: str) -> bool:
    return bool(lexicon.presents.get(word) or lexicon.pasts.get(word)) and plainly_verb(lexicon, word)


def clean_split(lexicon: Lexicon, text_between: str, verb: Token, between: list[Token], finite: list[int], particle: str) -> bool:
    return (
        not re.search(r"[,.!?;:\"“”]", text_between)
        and len(finite) == 1
        and not (between and between[-1].lower in DETERMINERS | {"het"})
        and not {token.lower for token in between} & CIRCUMPOSITIONS.get(particle, set())
    )


def split_examples(corpus: list[Pair], lexicon: Lexicon, vocabulary: Vocabulary, owners: dict[tuple[str, str], str]) -> dict[str, Example]:
    found = {}
    for pair in corpus:
        tokens = tokenize(pair.dutch.text)
        if not MIN_PREFERRED_WORDS <= len(tokens) <= MAX_WORDS or tokens[0].lower in PRONOMINAL_STARTS:
            continue
        particle = tokens[-1].lower
        finite = [
            index for index, token in enumerate(tokens[:-1])
            if (token.lower, particle) in owners or is_finite_form(lexicon, token.lower)
        ]
        if not finite or not 0 < finite[0] < len(tokens) - 2:
            continue
        index = finite[0]
        token, between = tokens[index], tokens[index + 1:-1]
        verb = owners.get((token.lower, particle))
        if verb is None or tokens[index - 1].lower in DETERMINERS | {"het"}:
            continue
        if not clean_split(lexicon, pair.dutch.text[token.end:tokens[-1].start], token, between, finite, particle):
            continue
        key = (vocabulary.unknown(tokens), len(tokens), pair.dutch.id)
        if verb not in found or key < found[verb][0]:
            found[verb] = (key, Example(pair.dutch, pair.translation, (token.start, tokens[-1].end)))
    return {verb: example for verb, (_, example) in found.items()}


def separable_group(
    lexicon: Lexicon, levels: dict[str, str], frequencies: dict[str, int], corpus: list[Pair], vocabulary: Vocabulary,
) -> list[FormDrill]:
    chosen = {}
    for word, level in levels.items():
        verbs = lexicon.verbs.get(word, [])
        verb = next((verb for verb in verbs if verb.particle), None)
        if verb is None or level not in SEPARABLE_LEVELS or not verb.participle or any(not other.particle for other in verbs):
            continue
        main = verb.present_form(Person.FIRST, Clause.MAIN)
        joined = verb.present_form(Person.FIRST, Clause.SUBORDINATE)
        if main and joined:
            chosen[word] = (verb, level, f"ik {main} … {verb.particle} · omdat ik {joined} · {verb.participle}")
    owners = {
        (form, verb.particle): word for word, (verb, _, _) in chosen.items()
        for (_, clause), form in verb.present.items()
        if clause is Clause.MAIN and all(
            reading.verb.infinitive.removeprefix(reading.verb.particle or "") == verb.infinitive.removeprefix(verb.particle)
            for reading in lexicon.pasts.get(form, []) + lexicon.presents.get(form, [])
        )
    }
    examples = split_examples(corpus, lexicon, vocabulary, owners)
    return ordered([
        FormDrill(
            word, lexicon.meanings.get(word, ""), word, forms, level, frequencies.get(word, 0), False, SEPARABLE_RULES,
            examples.get(word), word in vocabulary.words,
        )
        for word, (verb, level, forms) in chosen.items()
    ])


SEPARABLE_RULES = ("separable-verbs", "separable-in-subclauses")


ADJECTIVE_TAG = "ADJ"
ADJECTIVE_LEVEL = "A2"
ADJECTIVE_RULES = ("adjective-spelling", "comparatives", "superlatives")
IRREGULAR_ADJECTIVES = ("goed", "veel", "weinig", "graag")


def regular_forms(adjective: Adjective) -> bool:
    base = adjective.base
    return (adjective.inflected, adjective.comparative, adjective.superlative) == (f"{base}e", f"{base}{'d' if base.endswith('r') else ''}er", f"{base}st")


def adjective_grids(lexicon: Lexicon, levels: dict[str, str], frequencies: dict[str, int]) -> list[GridDrill]:
    chosen = []
    for word, level in levels.items():
        adjective = next((adjective for adjective in lexicon.adjectives.get(word, []) if adjective.base == word), None)
        if adjective is None or word in IRREGULAR_ADJECTIVES or word in lexicon.left_out_adjectives or adjective.meest or not (adjective.comparative and adjective.superlative):
            continue
        if level not in SEPARABLE_LEVELS or (level != FIRST_LEVEL and regular_forms(adjective)):
            continue
        chosen.append((LEVELS.index(level), -frequencies.get(word, 0), word, adjective))
    return [
        GridDrill(
            f"adjective/{word}", word, "Adjective forms", "Fill in the forms", higher(ADJECTIVE_LEVEL, LEVELS[level]),
            [("with -e", (adjective.inflected,)), ("comparative", (adjective.comparative,)), ("superlative", (adjective.superlative,))],
            f"{word}, {adjective.inflected}, {adjective.comparative}, {adjective.superlative}.", ADJECTIVE_RULES,
        )
        for level, _, word, adjective in sorted(chosen)
    ]


def irregular_comparison_grid(forms: list[Adjective]) -> GridDrill:
    cells = []
    for adjective in forms:
        cells += [(f"{adjective.base}, comparative", (adjective.comparative,)), (f"{adjective.base}, superlative", (adjective.superlative,))]
    spoken = ". ".join(f"{word.split(',')[0]}, {forms_[0]}" for word, forms_ in cells) + "."
    return GridDrill(
        "adjective/irregular", ", ".join(adjective.base for adjective in forms), "Irregular comparison", "Fill in the forms", ADJECTIVE_LEVEL,
        cells, spoken, ("irregular-comparison",),
    )
