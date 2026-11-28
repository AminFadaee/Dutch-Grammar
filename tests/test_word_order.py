import pytest

from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.questions import OrderIndex
from dutch_grammar.word_order import (
    GeenNietQuestions, InversionQuestions, VerbBracketQuestions, VerbSecondQuestions, WhQuestions, YesNoQuestions,
)
from dutch_grammar.tatoeba import Pair, Sentence
from helpers import ENTRIES, noun, pair, plural_of, verb, vocabulary

EXTRA = [
    verb("doen", "nl-conj-irr", ["doe", "doet", "doe", "doet", "doen"], ("deed", "deden"), "gedaan"),
    verb("wonen", "nl-conj-wk", ["woon", "woont", "woon", "woont", "wonen"], ("woonde", "woonden"), "gewoond"),
    noun("auto", "m", "auto's"),
    plural_of("auto's", "auto"),
    {"word": "vaak", "pos": "adv", "senses": [{"glosses": ["often"]}]},
    {"word": "morgen", "pos": "adv", "senses": [{"glosses": ["tomorrow"]}]},
    {"word": "ernaar", "pos": "adv", "senses": [{"glosses": ["to it"]}]},
    {"word": "hier", "pos": "adv", "senses": [{"glosses": ["here"]}]},
    {"word": "de", "pos": "article", "senses": [{"glosses": ["the"]}]},
    {"word": "de", "pos": "adv", "senses": [{"glosses": ["the (with comparatives)"]}]},
    {"word": "koud", "pos": "adj", "senses": [{"glosses": ["cold"]}]},
    {"word": "in", "pos": "prep", "senses": [{"glosses": ["in"]}]},
]


@pytest.fixture(scope="module")
def words():
    return build_lexicon([*ENTRIES, *EXTRA])


def known(words):
    base = vocabulary(words)
    return type(base)(base.lemmas | {"doen", "wonen", "auto"}, words)


def test_verb_second_offers_the_adverb_before_the_verb(words):
    question = VerbSecondQuestions(words, known(words))(pair("Ik werk vaak thuis.", 2))
    assert sorted(question.options) == ["vaak werk", "werk vaak"]
    assert VerbSecondQuestions(words, known(words))(pair("Ik kijk ernaar.", 2)) is None


def test_inversion_fixes_the_first_element_and_shuffles_the_rest(words):
    question = InversionQuestions(words, known(words))(pair("Morgen werk ik hier."))
    assert question.question == "Morgen ___."
    assert question.accept == ("werk ik hier",)


@pytest.mark.parametrize("text", ["De man werkt hier.", "Ik werk morgen hier.", "Morgen werk ik hier?"])
def test_inversion_needs_an_adverb_or_preposition_first(words, text):
    assert InversionQuestions(words, known(words))(pair(text)) is None


def test_an_inversion_mistake_puts_the_subject_first(words):
    question = InversionQuestions(words, known(words), mistakes=True)(pair("Morgen werk ik hier.", 1))
    assert question.question == "Morgen ik werk hier."


def test_a_yes_no_question_hides_which_word_comes_first(words):
    question = YesNoQuestions(words, known(words))(pair("Woon je hier?"))
    assert "Woon" not in question.words and "woon" in question.words


@pytest.mark.parametrize(("text", "mistake"), [
    ("Woon je hier?", "Doe je hier wonen?"),
    ("Woont hij hier?", "Doet hij hier wonen?"),
])
def test_a_yes_no_mistake_adds_english_do(words, text, mistake):
    assert YesNoQuestions(words, known(words), mistakes=True)(pair(text, 1)).question == mistake


def test_a_question_word_mistake_moves_the_verb_to_the_end(words):
    question = WhQuestions(words, known(words), mistakes=True)(pair("Waar woont hij nu?", 1))
    assert question.question == "Waar hij nu woont?"


def test_a_question_phrase_stays_together(words):
    question = WhQuestions(words, known(words))(pair("Welke auto heb je?"))
    assert question.question == "Welke auto ___?"


def test_the_verb_bracket_mixes_endings(words):
    question = VerbBracketQuestions(words, known(words))(pair("Ik kan hier vaak werken."))
    assert question.facts["pattern"] == "infinitive"


@pytest.mark.parametrize(("text", "pattern"), [
    ("Ik heb geen auto.", "geen for een"),
    ("Ik heb geen auto's.", "geen before a plural or uncountable noun"),
    ("Het is niet koud.", "niet with an adjective"),
    ("Ik werk niet.", "niet with a verb"),
])
def test_geen_or_niet_is_sorted_into_its_case(words, text, pattern):
    question = GeenNietQuestions(words, known(words))(pair(text))
    assert question.facts["pattern"] == pattern
    assert question.options == ("geen", "niet")


def test_geen_or_niet_skips_contrasts_with_maar(words):
    assert GeenNietQuestions(words, known(words))(pair("Het is niet koud maar warm.")) is None


def with_translation(text: str, id_: int, translation: str) -> Pair:
    return Pair(Sentence(id_, text, "a"), Sentence(id_ + 1000, translation, "b"))


def test_another_native_order_with_the_same_meaning_is_accepted(words):
    question = InversionQuestions(words, known(words))(with_translation("Morgen werk ik hier.", 1, "I work here tomorrow."))
    same = OrderIndex([with_translation("Morgen ik werk hier.", 5, "I work here tomorrow")])
    different = OrderIndex([with_translation("Morgen ik werk hier.", 5, "Tomorrow, I work here.")])
    assert same.attested(question).accept == ("werk ik hier", "ik werk hier")
    assert different.attested(question).accept == ("werk ik hier",)
