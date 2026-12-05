import pytest
from helpers import ENTRIES, noun, pair, plural_of, verb, vocabulary

from dutch_grammar.drills import separable_group
from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.word_order_a2 import (
    CoordinatingQuestions,
    DatClauseQuestions,
    ErQuestions,
    MainOrderChoices,
    NietQuestions,
    OmdatWantQuestions,
    SeparableSubclauseQuestions,
    TimeMannerPlaceQuestions,
)


def adjective(base: str, inflected: str) -> dict:
    return {
        "word": base, "pos": "adj", "senses": [{"glosses": [base]}],
        "forms": [{"form": base, "tags": ["adverbial", "positive", "predicative"]}, {"form": inflected, "tags": ["definite", "positive"]}],
    }


def separable(infinitive: str, particle: str, forms: list[str], participle: str) -> dict:
    persons = [["first-person", "singular"], ["second-person", "singular"], ["singular", "third-person"], ["plural"]]
    entry_forms = [{"form": "nl-conj-wk", "tags": ["inflection-template"]}]
    for person, form in zip(persons, forms, strict=True):
        entry_forms += [
            {"form": f"{form} {particle}", "tags": [*person, "main-clause", "present"]},
            {"form": f"{particle}{form}", "tags": [*person, "present", "subordinate-clause"]},
        ]
    for tags, form in ((["first-person", "past", "singular"], f"{forms[0]}de"), (["past", "plural"], f"{forms[0]}den")):
        entry_forms += [
            {"form": f"{form} {particle}", "tags": [*tags, "main-clause"]},
            {"form": f"{particle}{form}", "tags": [*tags, "subordinate-clause"]},
        ]
    entry_forms += [{"form": participle, "tags": ["participle", "past"]}]
    return {
        "word": infinitive, "pos": "verb", "senses": [{"glosses": ["to phone"]}], "forms": entry_forms,
        "inflection_templates": [{"name": "nl-conj-wk", "args": {"sep": particle}}],
    }


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES,
        verb("gaan", "nl-conj-irr", ["ga", "gaat", "ga", "gaat", "gaan"], ("ging", "gingen"), "gegaan"),
        verb("denken", "nl-conj-irr", ["denk", "denkt", "denk", "denkt", "denken"], ("dacht", "dachten"), "gedacht"),
        separable("opbellen", "op", ["bel", "belt", "belt", "bellen"], "opgebeld"),
        verb("kennen", "nl-conj-wk", ["ken", "kent", "ken", "kent", "kennen"], ("kende", "kenden"), "gekend"),
        verb("blijven", "nl-conj-st", ["blijf", "blijft", "blijf", "blijft", "blijven"], ("bleef", "bleven"), "gebleven"),
        noun("trein", "m", "treinen"), noun("mens", "m", "mensen"), plural_of("mensen", "mens"), noun("melk", "f", "melken"),
        adjective("duur", "dure"), adjective("ziek", "zieke"), adjective("moe", "moede"),
    ])


def known(words):
    base = vocabulary(words)
    return type(base)(base.lemmas | {"gaan", "denken", "opbellen", "kennen", "blijven"}, words)


def test_time_manner_place_swaps_two_phrases(words):
    question = TimeMannerPlaceQuestions(words, known(words))(pair("Ik ga morgen met de trein.", 2))
    assert set(question.options) == {"morgen met de trein", "met de trein morgen"}
    assert question.facts["pattern"] == "time and manner"


@pytest.mark.parametrize("text", [
    "Ik ga morgen met de trein en de bus.", "Het is dan samen drie euro.", "Ik ben nu met pensioen.", "Ik zit tot vandaag met de trein.",
])
def test_time_manner_place_needs_whole_phrases_that_say_time_and_manner(words, text):
    assert TimeMannerPlaceQuestions(words, known(words))(pair(text, 2)) is None


@pytest.mark.parametrize(("text", "wrongs"), [
    ("Het is niet duur.", {"Het is duur niet."}),
    ("Ik ken Tom niet.", {"Ik ken niet Tom.", "Ik niet ken Tom."}),
])
def test_niet_moves_to_dutch_fluencys_wrong_spots(words, text, wrongs):
    assert NietQuestions(words, known(words), mistakes=True)(pair(text, 1)).question in wrongs


def test_van_niet_is_a_fixed_phrase(words):
    assert NietQuestions(words, known(words), mistakes=True)(pair("Ik denk van niet.", 1)) is None


@pytest.mark.parametrize(("text", "answer"), [("Ik blijf thuis omdat ik ziek ben.", "omdat"), ("Ik blijf thuis, want ik ben echt ziek.", "want")])
def test_the_clause_order_decides_omdat_or_want(words, text, answer):
    assert OmdatWantQuestions(words, known(words))(pair(text)).accept == (answer,)


def test_want_keeps_the_verb_second(words):
    question = CoordinatingQuestions(words, known(words), mistakes=True)(pair("Ik blijf thuis, want ik ben echt ziek.", 1))
    assert question.question in ("Ik blijf thuis, want ben ik echt ziek.", "Ik blijf thuis, want ik echt ziek ben.")


def test_the_main_clause_drill_moves_the_verb_to_the_end(words):
    question = MainOrderChoices(words, known(words), "maar")(pair("Ik ga, maar ik ben echt moe."))
    assert set(question.options) == {"ik ben echt moe", "ik echt moe ben"}


def test_dat_clause_mistakes(words):
    question = DatClauseQuestions(words, known(words), mistakes=True)(pair("Ik denk dat hij morgen opbelt.", 1))
    assert question.question in ("Ik denk dat hij opbelt morgen.", "Ik denk hij opbelt morgen.", "Ik denk dat hij belt morgen op.")


def test_a_separable_verb_joins_up_in_a_subclause(words):
    question = SeparableSubclauseQuestions(words, known(words), mistakes=True)(pair("Ik denk dat hij opbelt.", 1))
    assert question.question in ("Ik denk dat hij belt op.", "Ik denk dat hij op belt.")


@pytest.mark.parametrize(("text", "answer"), [("Er zijn veel mensen.", "zijn"), ("Er is geen melk.", "is")])
def test_er_agrees_with_the_noun(words, text, answer):
    assert ErQuestions(words, known(words))(pair(text)).accept == (answer,)


def test_separable_verbs_show_both_shapes(words):
    (drill,) = separable_group(words, {"opbellen": "A2"}, {}, [pair("Ik bel je morgen op.")], known(words))
    assert drill.forms == "ik bel … op · omdat ik opbel · opgebeld"
    assert drill.example.sentence.text == "Ik bel je morgen op."
    assert not drill.duolingo


def test_a_separable_verb_duolingo_dutch_teaches_is_marked(words):
    base = known(words)
    shared = type(base)(base.lemmas, words, frozenset({"opbellen"}))
    (drill,) = separable_group(words, {"opbellen": "A2"}, {}, [pair("Ik bel je morgen op.")], shared)
    assert drill.duolingo
