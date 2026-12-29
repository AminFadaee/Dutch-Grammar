import pytest

from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.pronouns_b1 import EachOtherQuestions, RelativeQuestions
from helpers import ENTRIES, noun, pair, plural_of, verb, vocabulary


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES,
        verb("zien", "nl-conj-st", ["zie", "ziet", "zie", "ziet", "zien"], ("zag", "zagen"), "gezien"),
        verb("wonen", "nl-conj-wk", ["woon", "woont", "woon", "woont", "wonen"], ("woonde", "woonden"), "gewoond"),
        verb("kopen", "nl-conj-irr", ["koop", "koopt", "koop", "koopt", "kopen"], ("kocht", "kochten"), "gekocht"),
        noun("man", "m", "mannen"), noun("kind", "n", "kinderen"), plural_of("mannen", "man"), noun("hand", "f", "handen"),
        {"word": "met", "pos": "prep", "senses": [{"glosses": ["with"]}]},
        {"word": "gisteren", "pos": "adv", "senses": [{"glosses": ["yesterday"]}]},
        {"word": "hier", "pos": "adv", "senses": [{"glosses": ["here"]}]},
    ])


def known(words):
    base = vocabulary(words)
    return type(base)(base.lemmas | {"zien", "wonen", "kopen"}, words)


def test_elkaar_is_moved_after_the_final_verb(words):
    question = EachOtherQuestions(words, known(words), mistakes=True)(pair("We hebben elkaar gisteren gezien.", 1))
    assert question.question == "We hebben gisteren gezien elkaar." and question.accept == ("elkaar gisteren gezien",)


def test_elkaars_gets_no_apostrophe(words):
    question = EachOtherQuestions(words, known(words), mistakes=True)(pair("We kennen elkaars huis.", 1))
    assert question.question == "We kennen elkaar's huis."


def test_elkaar_after_a_preposition_is_left_alone(words):
    assert EachOtherQuestions(words, known(words))(pair("We hebben met elkaar gisteren gewerkt.")) is None


def test_the_bracket_from_elkaar_to_the_final_verb_is_shuffled(words):
    question = EachOtherQuestions(words, known(words))(pair("We hebben elkaar gisteren gezien."))
    assert question.question == "We hebben ___." and sorted(question.words) == ["elkaar", "gezien", "gisteren"]


@pytest.mark.parametrize(("text", "answer", "pattern"), [
    ("Ik ken de man die hier woont.", "die", "de-word"),
    ("Ik ken het kind dat hier woont.", "dat", "het-word"),
    ("Ik ken de mannen die hier wonen.", "die", "plural"),
])
def test_relative_pronouns_follow_the_noun(words, text, answer, pattern):
    question = RelativeQuestions(words, known(words))(pair(text))
    assert question.accept == (answer,) and set(question.options) == {"die", "dat"} and question.facts["pattern"] == pattern


def test_a_relative_pronoun_that_disagrees_with_the_noun_is_skipped(words):
    assert RelativeQuestions(words, known(words))(pair("Ik ken de man dat hier woont.")) is None


def test_relative_mistakes(words):
    make = RelativeQuestions(words, known(words), mistakes=True)
    assert make(pair("Ik ken de man die hier woont.", 1)).question == "Ik ken de man dat hier woont."
    assert make(pair("Ik ken de man die hier woont.", 3)).question == "Ik ken de man die woont hier."
