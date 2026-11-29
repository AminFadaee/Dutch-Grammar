import pytest

from dutch_grammar.drills import reflexive_grid
from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.pronouns import (
    DitIsQuestions, DummyHetQuestions, IndefiniteQuestions, OnsQuestions, ReflexivePronounQuestions, ReflexiveVerbQuestions,
    WelkQuestions,
)
from helpers import ENTRIES, noun, pair, plural_of, verb, vocabulary


def reflexive(entry: dict, always: bool = True) -> dict:
    senses = [{"glosses": [entry["word"]], "tags": ["reflexive"]}] + ([] if always else [{"glosses": ["other"]}])
    return {**entry, "senses": senses}


def adjective(base: str, inflected: str) -> dict:
    return {
        "word": base, "pos": "adj", "senses": [{"glosses": [base]}],
        "forms": [{"form": base, "tags": ["adverbial", "positive", "predicative"]}, {"form": inflected, "tags": ["definite", "positive"]}],
    }


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES,
        reflexive(verb("vergissen", "nl-conj-wk", ["vergis", "vergist", "vergis", "vergist", "vergissen"], ("vergiste", "vergisten"), "vergist")),
        reflexive(verb("voelen", "nl-conj-wk", ["voel", "voelt", "voel", "voelt", "voelen"], ("voelde", "voelden"), "gevoeld"), always=False),
        verb("regenen", "nl-conj-wk", ["regen", "regent", "regen", "regent", "regenen"], ("regende", "regenden"), "geregend"),
        noun("zus", "f", "zussen"), noun("ouder", "m", "ouders"), plural_of("ouders", "ouder"), noun("trein", "m", "treinen"),
        adjective("leuk", "leuke"), {"word": "vandaag", "pos": "adv", "senses": [{"glosses": ["today"]}]},
    ])


def known(words):
    base = vocabulary(words)
    return type(base)(base.lemmas | {"vergissen", "voelen", "regenen"}, words)


@pytest.mark.parametrize(("text", "options"), [
    ("Ik vergis me.", {"me", "mezelf"}), ("Hij vergist zich.", {"zich", "hem"}), ("Jij voelt je moe.", {"je", "jou"}),
])
def test_reflexive_pronouns_are_paired_with_their_lookalike(words, text, options):
    assert set(ReflexivePronounQuestions(words, known(words))(pair(text)).options) == options


@pytest.mark.parametrize(("text", "id_", "wrong"), [
    ("Ik vergis me vaak.", 1, "Ik vergis vaak."), ("Ik voel me moe.", 1, "Ik me voel moe."),
])
def test_reflexive_verb_mistakes(words, text, id_, wrong):
    assert ReflexiveVerbQuestions(words, known(words), mistakes=True)(pair(text, id_)).question == wrong


@pytest.mark.parametrize(("make", "text", "wrong"), [
    (DitIsQuestions, "Dit is mijn zus.", "Deze is mijn zus."),
    (DitIsQuestions, "Dit zijn mijn ouders.", "Dit is mijn ouders."),
    (IndefiniteQuestions, "Ik wil iets leuks.", "Ik wil iets leuk."),
    (DummyHetQuestions, "Vandaag regent het.", "Vandaag regent."),
    (DummyHetQuestions, "Er is een trein.", "Het geeft een trein."),
    (OnsQuestions, "Ons huis is groot.", "Onze huis is groot."),
    (WelkQuestions, "Welke trein komt?", "Wat trein komt?"),
])
def test_mistakes(words, make, text, wrong):
    assert make(words, known(words), mistakes=True)(pair(text, 1)).question == wrong


@pytest.mark.parametrize(("make", "text", "answer"), [
    (OnsQuestions, "Onze ouders zijn hier.", "Onze"), (WelkQuestions, "Welk huis is het?", "Welk"),
])
def test_agreeing_determiners_follow_the_noun(words, make, text, answer):
    question = make(words, known(words))(pair(text))
    assert question.accept == (answer,) and len(question.options) == 2


def test_the_reflexive_grid_comes_from_dutch_fluency():
    details = "- _ik_: _me_ (also _mij_, which sounds formal)\n- _u_: _u_ or _zich_ (both are correct)\n- _zij_ / _ze_ (they): _zich_\n- Long forms: _mezelf_"
    grid = reflexive_grid(Rule("reflexive-pronouns", "t", "A2", "Pronouns", "d", "l", "s", details), "reflexive-pronouns")
    assert grid.cells == [("ik", ("me", "mij")), ("u", ("u", "zich")), ("zij / ze (they)", ("zich",))]
