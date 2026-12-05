import json
import re
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field, replace
from enum import Enum
from pathlib import Path

from dutch_grammar.numbers import english_number, plain_gloss

WIKTIONARY_URL = "https://kaikki.org/dictionary/Dutch/kaikki.org-dictionary-Dutch.jsonl"
RARE_SENSE_TAGS = {"archaic", "obsolete", "dated", "rare", "dialectal", "regional"}
EXCLUDED_FORM_TAGS = {"Flanders", "archaic", "colloquial", "subjunctive", "imperative", "majestic", "dated", "obsolete"}
CLAUSE_TAGS = {"main-clause", "subordinate-clause"}
TEMPLATE_MARKER = "inflection-template"
NUMBER_PARTS = {"num", "adj"}
HEBBEN_DEFAULT_TEMPLATES = {"nl-conj-wk", "nl-conj-wk-cht", "nl-conj-st"}
AUXILIARY = re.compile(r"hebben|zijn")
GENDER_ARTICLES = {"m": "de", "f": "de", "c": "de", "p": "de", "mf": "de", "mfbysense": "de", "n": "het"}


PRONOUN_TABLE_ENTRY = "ik"
GIVEN_NAME = "given name"
NAME_GENDER = re.compile(r"\b(female|male) given name")
NO_PLURAL = "-"
COMPOUND_TEMPLATES = {"compound", "com", "com+"}
BORROWING_TEMPLATES = {"bor", "bor+", "ubor", "lbor", "slbor"}
FRENCH = {"fr", "frm"}
REFLEXIVE = "reflexive"
MEEST = "meest "
GLOSSED_PARTS = {"noun", "verb", "adj", "adv", "prep", "pron", "num", "conj", "det", "article"}


class Person(Enum):
    FIRST = "1sg"
    SECOND = "2sg"
    SECOND_INVERTED = "2sg-inverted"
    FORMAL = "formal"
    THIRD = "3sg"
    PLURAL = "pl"


class Clause(Enum):
    MAIN = "main"
    SUBORDINATE = "subordinate"


class Number(Enum):
    SINGULAR = "singular"
    PLURAL = "plural"


PRESENT_TAGS = {
    frozenset({"first-person", "present", "singular"}): Person.FIRST,
    frozenset({"present", "second-person", "singular"}): Person.SECOND,
    frozenset({"formal", "present", "second-person", "singular"}): Person.FORMAL,
    frozenset({"present", "singular", "third-person"}): Person.THIRD,
    frozenset({"plural", "present"}): Person.PLURAL,
}
PAST_TAGS = {
    frozenset({"first-person", "past", "singular"}): Number.SINGULAR,
    frozenset({"past", "plural"}): Number.PLURAL,
}
PARTICIPLE_TAGS = frozenset({"participle", "past"})
IMPERATIVE_TAGS = frozenset({"imperative", "present", "singular"})


@dataclass(frozen=True)
class Verb:
    infinitive: str
    template: str
    particle: str | None
    present: dict[tuple[Person, Clause], str]
    past: dict[tuple[Number, Clause], str]
    participle: str | None
    alternatives: dict[tuple[Person, Clause], tuple[str, ...]] = field(default_factory=dict)
    imperative: str | None = None
    auxiliaries: tuple[str, ...] = ()
    assumed_auxiliary: bool = False
    past_alternatives: dict[tuple[Number, Clause], tuple[str, ...]] = field(default_factory=dict)
    participle_alternatives: tuple[str, ...] = ()

    def present_forms(self, person: Person, clause: Clause = Clause.MAIN) -> tuple[str, ...]:
        return self.alternatives.get((person, clause), ())

    def present_form(self, person: Person, clause: Clause) -> str | None:
        return self.present.get((person, clause))

    def past_form(self, number: Number, clause: Clause) -> str | None:
        return self.past.get((number, clause))

    def past_forms(self, number: Number, clause: Clause = Clause.MAIN) -> tuple[str, ...]:
        return self.past_alternatives.get((number, clause)) or tuple(filter(None, [self.past_form(number, clause)]))

    @property
    def participles(self) -> tuple[str, ...]:
        return self.participle_alternatives or tuple(filter(None, [self.participle]))

    @property
    def stem(self) -> str | None:
        return self.present_form(Person.FIRST, Clause.MAIN)

    @property
    def base(self) -> str:
        return self.infinitive.removeprefix(self.particle) if self.particle else self.infinitive


@dataclass(frozen=True)
class Reading:
    verb: Verb
    clause: Clause
    person: Person | None = None
    number: Number | None = None


@dataclass(frozen=True)
class Adjective:
    base: str
    inflected: str
    comparative: str = ""
    superlative: str = ""
    meest: bool = False


@dataclass
class Lexicon:
    verbs: dict[str, list[Verb]] = field(default_factory=lambda: defaultdict(list))
    articles: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    parts_of_speech: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    lemmas: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    plurals: set[str] = field(default_factory=set)
    pasts: dict[str, list[Reading]] = field(default_factory=lambda: defaultdict(list))
    presents: dict[str, list[Reading]] = field(default_factory=lambda: defaultdict(list))
    participles: dict[str, list[Verb]] = field(default_factory=lambda: defaultdict(list))
    meanings: dict[str, str] = field(default_factory=dict)
    left_out_adjectives: frozenset[str] = frozenset()
    noun_plurals: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    singulars: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    adjectives: dict[str, list[Adjective]] = field(default_factory=lambda: defaultdict(list))
    numbers: dict[tuple[int, bool], list[str]] = field(default_factory=lambda: defaultdict(list))
    glossed_nouns: dict[str, str] = field(default_factory=dict)
    pronoun_table: list[tuple[str, frozenset[str]]] = field(default_factory=list)
    glosses: dict[str, str] = field(default_factory=dict)
    given_names: set[str] = field(default_factory=set)
    pronunciations: dict[str, tuple[str, tuple[str, ...]]] = field(default_factory=dict)
    diminutives: dict[str, str] = field(default_factory=dict)
    uncountable: set[str] = field(default_factory=set)
    name_genders: dict[str, str] = field(default_factory=dict)
    compounds: dict[str, tuple[str, ...]] = field(default_factory=dict)
    noun_glosses: dict[str, str] = field(default_factory=dict)
    reflexive: dict[str, bool] = field(default_factory=dict)
    compared: dict[str, list[Adjective]] = field(default_factory=lambda: defaultdict(list))
    french_loans: set[str] = field(default_factory=set)

    def add_verb(self, verb: Verb) -> None:
        self.verbs[verb.infinitive].append(verb)
        for (number, clause), form in verb.past.items():
            self.pasts[form].append(Reading(verb, clause, number=number))
        for (person, clause), form in verb.present.items():
            self.presents[form].append(Reading(verb, clause, person=person))
        if verb.participle:
            self.participles[verb.participle].append(verb)

    def article(self, noun: str) -> str | None:
        articles = self.articles.get(noun, set())
        return next(iter(articles)) if len(articles) == 1 else None

    def is_finite(self, word: str) -> bool:
        return word in self.pasts or word in self.presents


def is_rare(entry: dict) -> bool:
    senses = [sense for sense in entry.get("senses", []) if not sense.get("form_of")]
    return bool(senses) and all(set(sense.get("tags", [])) & RARE_SENSE_TAGS for sense in senses)


def is_form_of(entry: dict) -> bool:
    senses = entry.get("senses", [])
    return bool(senses) and all(sense.get("form_of") for sense in senses)


def first_table(forms: list[dict]) -> Iterator[dict]:
    markers = 0
    for form in forms:
        if TEMPLATE_MARKER in form.get("tags", []):
            markers += 1
            if markers > 1:
                return
            continue
        if markers:
            yield form


def clauses_of(tags: set[str]) -> tuple[Clause, ...]:
    if "main-clause" in tags:
        return (Clause.MAIN,)
    if "subordinate-clause" in tags:
        return (Clause.SUBORDINATE,)
    return (Clause.MAIN, Clause.SUBORDINATE)


def conjugation_template(entry: dict) -> str | None:
    return next((template["name"] for template in entry.get("inflection_templates", []) if template["name"].startswith("nl-conj")), None)


def parse_verb(entry: dict) -> Verb | None:
    template = conjugation_template(entry)
    if template is None:
        return None
    args = next((template_["args"] for template_ in entry.get("inflection_templates", []) if template_["name"] == template), {})
    particle = args.get("sep")
    auxiliary = args.get("aux") or ("hebben" if template in HEBBEN_DEFAULT_TEMPLATES else "")
    present, past, participle, imperative = {}, {}, None, None
    alternatives, past_alternatives, participles = defaultdict(list), defaultdict(list), []
    for form in first_table(entry.get("forms", [])):
        tags = set(form.get("tags", []))
        core = frozenset(tags - CLAUSE_TAGS)
        if core == IMPERATIVE_TAGS and imperative is None:
            imperative = form["form"].split()[0]
        if tags & EXCLUDED_FORM_TAGS:
            continue
        word = form["form"].split()[0]
        for clause in clauses_of(tags):
            if (person := PRESENT_TAGS.get(core)) is not None:
                present.setdefault((person, clause), word)
                if word not in alternatives[(person, clause)]:
                    alternatives[(person, clause)].append(word)
                if person is Person.SECOND:
                    inverted = present.get((Person.SECOND, clause), word).removesuffix("t")
                    if word == inverted:
                        present.setdefault((Person.SECOND_INVERTED, clause), word)
            elif (number := PAST_TAGS.get(core)) is not None:
                past.setdefault((number, clause), word)
                if word not in past_alternatives[(number, clause)]:
                    past_alternatives[(number, clause)].append(word)
            elif core == PARTICIPLE_TAGS:
                participle = participle or word
                if word not in participles:
                    participles.append(word)
    for clause in Clause:
        if (Person.SECOND_INVERTED, clause) not in present and (Person.FIRST, clause) in present:
            present[(Person.SECOND_INVERTED, clause)] = present[(Person.FIRST, clause)]
    if not present or not past:
        return None
    frozen = {key: tuple(words) for key, words in alternatives.items()}
    return Verb(
        entry["word"], template, particle, present, past, participle, frozen, imperative, tuple(AUXILIARY.findall(auxiliary)),
        not args.get("aux"), {key: tuple(words) for key, words in past_alternatives.items()}, tuple(participles),
    )


BASE_TAGS = frozenset({"adverbial", "positive", "predicative"})
INFLECTED_TAGS = frozenset({"definite", "positive"})


def parse_adjective(entry: dict) -> Adjective | None:
    forms = {frozenset(form.get("tags", [])): form["form"] for form in reversed(entry.get("forms", []))}
    base, inflected = forms.get(BASE_TAGS), forms.get(INFLECTED_TAGS)
    if not base or not inflected or base == inflected or " " in base + inflected or "-" in (base, inflected):
        return None
    comparative = next((form["form"] for form in entry.get("forms", []) if form.get("tags") == ["comparative"] and " " not in form["form"]), "")
    superlative = next((form["form"] for form in entry.get("forms", []) if form.get("tags") == ["superlative"] and " " not in form["form"]), "")
    meest = any(form.get("tags") == ["superlative"] and form["form"].startswith(MEEST) for form in entry.get("forms", []))
    return Adjective(base, inflected, comparative, superlative, meest)


def noun_articles(entry: dict) -> set[str]:
    for template in entry.get("head_templates", []):
        if template["name"] == "nl-noun":
            genders = template["args"].get("1", "").split(",")
            return {GENDER_ARTICLES[gender.strip()] for gender in genders if gender.strip() in GENDER_ARTICLES}
    return set()


def ipa_and_syllables(entry: dict) -> tuple[str, tuple[str, ...]] | None:
    ipa = next((sound["ipa"] for sound in entry.get("sounds", []) if "ipa" in sound), None)
    parts = next((tuple(item["parts"]) for item in entry.get("hyphenations", []) if item.get("parts")), None)
    return (ipa, parts) if ipa and parts else None


def reflexive_senses(entry: dict) -> list[bool]:
    marked = [REFLEXIVE in sense.get("tags", []) for sense in entry.get("senses", []) if not sense.get("form_of")]
    return marked if any(marked) else []


def compound_parts(entry: dict) -> tuple[str, ...] | None:
    for template in entry.get("etymology_templates", []):
        if template.get("name") in COMPOUND_TEMPLATES:
            args = template.get("args", {})
            parts = tuple(args[key] for key in sorted((key for key in args if key.isdigit() and key != "1"), key=int))
            if len(parts) >= 2 and all(parts):
                return parts
    return None


def borrowed_from(entry: dict) -> str | None:
    for template in entry.get("etymology_templates", []):
        if template.get("name") in BORROWING_TEMPLATES:
            return template.get("args", {}).get("2")
    return None


def is_uncountable(entry: dict) -> bool:
    plural = entry.get("head_templates", [{}])[0].get("args", {}).get("2")
    senses = entry.get("senses", [])
    return plural == NO_PLURAL or bool(senses) and all("uncountable" in sense.get("tags", []) for sense in senses)


def first_gloss(entry: dict) -> str | None:
    for sense in entry.get("senses", []):
        if not sense.get("form_of") and not set(sense.get("tags", [])) & RARE_SENSE_TAGS and sense.get("glosses"):
            return sense["glosses"][0]
    return None


def read_entries(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as file:
        for line in file:
            yield json.loads(line)


def build_lexicon(entries: Iterable[dict]) -> Lexicon:
    lexicon = Lexicon()
    for entry in entries:
        word, pos = entry["word"], entry["pos"]
        lexicon.parts_of_speech[word].add(pos)
        if word not in lexicon.pronunciations and (pronunciation := ipa_and_syllables(entry)):
            lexicon.pronunciations[word] = pronunciation
        if is_form_of(entry):
            for sense in entry["senses"]:
                for target in sense["form_of"]:
                    lexicon.lemmas[word].add(target["word"])
            continue
        lexicon.lemmas[word].add(word)
        if borrowed_from(entry) in FRENCH:
            lexicon.french_loans.add(word)
        for form in entry.get("forms", []):
            tags = set(form.get("tags", []))
            if not tags & ({TEMPLATE_MARKER, "table-tags", "class"} | EXCLUDED_FORM_TAGS):
                for part in form["form"].split():
                    lexicon.lemmas[part].add(word)
            if pos == "noun" and "plural" in tags:
                lexicon.plurals.add(form["form"])
        if is_rare(entry):
            continue
        if word == PRONOUN_TABLE_ENTRY and pos == "pron" and not lexicon.pronoun_table:
            lexicon.pronoun_table = [
                (form["form"], frozenset(form["tags"])) for form in entry.get("forms", []) if "personal" in form.get("tags", [])
            ]
        gloss = first_gloss(entry)
        if gloss and pos in GLOSSED_PARTS:
            lexicon.glosses.setdefault(word, gloss)
        if gloss and pos == "name" and GIVEN_NAME in gloss:
            lexicon.given_names.add(word)
            if gender := NAME_GENDER.search(gloss):
                lexicon.name_genders.setdefault(word, gender[1])
        if pos == "noun":
            for form in entry.get("forms", []):
                tags = set(form.get("tags", []))
                if "diminutive" in tags and "plural" not in tags:
                    lexicon.diminutives.setdefault(form["form"], word)
            if is_uncountable(entry):
                lexicon.uncountable.add(word)
            if (parts := compound_parts(entry)) and word.endswith(parts[-1]):
                lexicon.compounds.setdefault(word, parts)
        found = english_number(gloss) if pos in NUMBER_PARTS and gloss else None
        if found and (pos == "num") != found[1] and word not in lexicon.numbers[found]:
            lexicon.numbers[found].append(word)
        if pos == "noun" and gloss:
            lexicon.glossed_nouns.setdefault(plain_gloss(gloss), word)
            lexicon.noun_glosses.setdefault(word, gloss)
        if pos == "noun":
            lexicon.articles[word] |= noun_articles(entry)
            for form in entry.get("forms", []):
                if form.get("tags") == ["plural"] and " " not in form["form"]:
                    lexicon.noun_plurals[word].add(form["form"])
                    lexicon.singulars[form["form"]].add(word)
        elif pos == "adj" and (adjective := parse_adjective(entry)):
            for form in (adjective.base, adjective.inflected):
                if adjective not in lexicon.adjectives[form]:
                    lexicon.adjectives[form].append(adjective)
            for degree in filter(None, (adjective.comparative, adjective.superlative)):
                for form in (degree, f"{degree}e"):
                    if adjective not in lexicon.compared[form]:
                        lexicon.compared[form].append(adjective)
        elif pos == "verb" and (verb := parse_verb(entry)):
            lexicon.add_verb(verb)
            if gloss := first_gloss(entry):
                lexicon.meanings.setdefault(word, gloss)
        if pos == "verb" and (marked := reflexive_senses(entry)):
            lexicon.reflexive[word] = lexicon.reflexive.get(word, True) and all(marked)
    return lexicon


class StaleOverrideError(ValueError):
    pass


def apply_overrides(lexicon: Lexicon, overrides: dict) -> None:
    stale = []
    for infinitive, persons in overrides.get("remove_present_forms", {}).items():
        verbs = lexicon.verbs.get(infinitive)
        for person_name, forms in persons.items():
            key = (Person(person_name), Clause.MAIN)
            current = verbs[0].alternatives.get(key, ()) if verbs else ()
            missing = [form for form in forms if form not in current]
            if missing:
                stale.append(f"{infinitive} {person_name}: Wiktionary no longer lists {', '.join(missing)}")
                continue
            verbs[0].alternatives[key] = tuple(form for form in current if form not in forms)
    for infinitive, numbers in overrides.get("add_past_forms", {}).items():
        verb = lexicon.verbs[infinitive][0]
        alternatives = dict(verb.past_alternatives)
        for number_name, forms in numbers.items():
            key = (Number(number_name), Clause.MAIN)
            current = verb.past_forms(Number(number_name))
            if set(forms) & set(current):
                stale.append(f"{infinitive} {number_name}: Wiktionary now lists {', '.join(set(forms) & set(current))}")
            alternatives[key] = (*current, *(form for form in forms if form not in current))
        replace_verb(lexicon, verb, replace(verb, past_alternatives=alternatives))
    for infinitive, numbers in overrides.get("remove_past_forms", {}).items():
        verb = lexicon.verbs[infinitive][0]
        alternatives = dict(verb.past_alternatives)
        for number_name, forms in numbers.items():
            current = verb.past_forms(Number(number_name))
            if not set(forms) <= set(current):
                stale.append(f"{infinitive} {number_name}: Wiktionary no longer lists {', '.join(set(forms) - set(current))}")
            alternatives[(Number(number_name), Clause.MAIN)] = tuple(form for form in current if form not in forms)
        replace_verb(lexicon, verb, replace(verb, past_alternatives=alternatives))
    for noun, plurals in overrides.get("remove_plurals", {}).items():
        if not set(plurals) <= lexicon.noun_plurals.get(noun, set()):
            stale.append(f"{noun}: Wiktionary no longer lists the plural {', '.join(plurals)}")
        lexicon.noun_plurals[noun] -= set(plurals)
    for noun, plurals in overrides.get("add_plurals", {}).items():
        if set(plurals) & lexicon.noun_plurals.get(noun, set()):
            stale.append(f"{noun}: Wiktionary now lists the plural {', '.join(plurals)}")
        lexicon.noun_plurals[noun] |= set(plurals)
    for infinitive, forms in overrides.get("add_participles", {}).items():
        verb = lexicon.verbs[infinitive][0]
        if set(forms) & set(verb.participles):
            stale.append(f"{infinitive}: Wiktionary now lists {', '.join(set(forms) & set(verb.participles))}")
        replace_verb(lexicon, verb, replace(verb, participle_alternatives=(*verb.participles, *(f for f in forms if f not in verb.participles))))
    for infinitive, auxiliaries in overrides.get("auxiliaries", {}).items():
        verb = lexicon.verbs[infinitive][0]
        if not verb.assumed_auxiliary and verb.auxiliaries == tuple(auxiliaries):
            stale.append(f"{infinitive}: Wiktionary now gives the auxiliary {' and '.join(auxiliaries)}")
        replace_verb(lexicon, verb, replace(verb, auxiliaries=tuple(auxiliaries), assumed_auxiliary=False))
    for word, meaning in overrides.get("meanings", {}).items():
        if word not in lexicon.meanings:
            stale.append(f"{word}: no longer in Wiktionary")
        lexicon.meanings[word] = meaning
    lexicon.left_out_adjectives = frozenset(overrides.get("adjectives_left_out", []))
    if stale:
        raise StaleOverrideError("Overrides that no longer apply:\n" + "\n".join(stale))


def replace_verb(lexicon: Lexicon, old: Verb, new: Verb) -> None:
    lexicon.verbs[old.infinitive] = [new if verb is old else verb for verb in lexicon.verbs[old.infinitive]]
