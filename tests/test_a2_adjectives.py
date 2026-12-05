import pytest

from dutch_grammar.adjectives_a2 import (
    AdjectiveSpellingQuestions, ComparisonQuestions, DanAlsQuestions, IrregularComparisonQuestions, QuantityQuestions, irregular_forms,
    spelling_pattern,
)
from dutch_grammar.drills import adjective_grids, irregular_comparison_grid
from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.lexicon import Adjective, build_lexicon
from helpers import ENTRIES, noun, pair, plural_of, vocabulary


def adjective(base: str, inflected: str, comparative: str, superlative: str) -> dict:
    return {
        "word": base, "pos": "adj", "senses": [{"glosses": [base]}],
        "forms": [
            {"form": comparative, "tags": ["comparative"]}, {"form": superlative, "tags": ["superlative"]},
            {"form": base, "tags": ["adverbial", "positive", "predicative"]}, {"form": inflected, "tags": ["definite", "positive"]},
        ],
    }


RULE = Rule("irregular-comparison", "t", "A2", "Adjectives and adverbs", "d", "l", "s", "- _goed, beter, best_: good\n- _veel, meer, meest_: much")


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES, adjective("groot", "grote", "groter", "grootst"), adjective("duur", "dure", "duurder", "duurst"),
        adjective("mooi", "mooie", "mooier", "mooist"), noun("stad", "f", "steden"), noun("appel", "m", "appels"), plural_of("appels", "appel"),
        noun("water", "n", "wateren"), {"word": "suiker", "pos": "noun", "senses": [{"glosses": ["sugar"], "tags": ["uncountable"]}]},
    ])


@pytest.mark.parametrize(("adj", "pattern"), [
    (Adjective("groot", "grote"), "long vowel loses a letter"), (Adjective("dik", "dikke"), "consonant doubled"),
    (Adjective("lief", "lieve"), "f to v, s to z"), (Adjective("mooi", "mooie"), "plain -e"),
])
def test_spelling_patterns(adj, pattern):
    assert spelling_pattern(adj) == pattern


def test_the_adjective_ending_is_asked_from_the_base(words):
    question = AdjectiveSpellingQuestions(words, vocabulary(words))(pair("Het is een grote stad."))
    assert (question.question, question.accept) == ("Het is een groot stad.", ("grote",))
    assert AdjectiveSpellingQuestions(words, vocabulary(words), True)(pair("Het is een grote stad.", 1)).question == "Het is een groote stad."


def test_comparatives(words):
    assert ComparisonQuestions(words, vocabulary(words), "comparative")(pair("Rome is groter dan Parijs.")).accept == ("groter",)
    wrong = ComparisonQuestions(words, vocabulary(words), "comparative", True)(pair("Water is duurder dan wijn.", 1)).question
    assert wrong in ("Water is meer duur dan wijn.", "Water is duurer dan wijn.")


def test_superlatives_keep_their_e_before_a_noun(words):
    question = ComparisonQuestions(words, vocabulary(words), "superlative", True)(pair("Het is de grootste stad.", 1))
    assert question.question in ("Het is de grootst stad.", "Het is de grotste stad.")


def test_irregular_forms_come_from_dutch_fluency(words):
    forms = irregular_forms(RULE)
    assert [(form.base, form.comparative, form.superlative) for form in forms] == [("goed", "beter", "best"), ("veel", "meer", "meest")]
    assert IrregularComparisonQuestions(words, vocabulary(words), forms, True)(pair("Dit is beter.", 1)).question == "Dit is goeder."
    assert irregular_comparison_grid(forms).cells[:2] == [("goed, comparative", ("beter",)), ("goed, superlative", ("best",))]


@pytest.mark.parametrize(("text", "answer"), [("Rome is groter dan Parijs.", "dan"), ("Rome is zo groot als Parijs.", "als")])
def test_dan_or_als(words, text, answer):
    assert DanAlsQuestions(words, vocabulary(words))(pair(text)).accept == (answer,)


@pytest.mark.parametrize(("text", "answer"), [("Ik koop een paar appels.", "paar"), ("Ik wil een beetje suiker.", "beetje")])
def test_een_paar_or_een_beetje(words, text, answer):
    assert QuantityQuestions(words, vocabulary(words))(pair(text)).accept == (answer,)


def test_adjective_grids_keep_regular_ones_only_at_a1(words):
    grids = adjective_grids(words, {"groot": "A2", "mooi": "A2", "duur": "A1"}, {})
    assert {grid.title for grid in grids} == {"groot", "duur"}
    assert all(grid.level == "A2" for grid in grids)


def test_adjectives_with_a_meest_superlative_wait_for_b1():
    entry = adjective("logisch", "logische", "logischer", "logischt")
    entry["forms"].insert(1, {"form": "meest logisch", "tags": ["superlative"]})
    lexicon = build_lexicon([entry])
    assert lexicon.adjectives["logisch"][0].meest
    assert adjective_grids(lexicon, {"logisch": "A1"}, {}) == []


def test_graag_has_no_form_before_a_noun(words):
    forms = [Adjective("graag", "", "liever", "liefst")]
    generator = IrregularComparisonQuestions(words, vocabulary(words), forms)
    assert generator(pair("Je zegt de liefste dingen.", 1)) is None
    assert generator(pair("Ik eet het liefst vis.", 1)) is not None
