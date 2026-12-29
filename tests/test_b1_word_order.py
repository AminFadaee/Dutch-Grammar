import pytest

from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.tatoeba import Pair, Sentence
from dutch_grammar.word_order_b1 import (
    AdverbPositionQuestions,
    AlsToenQuestions,
    ErJobQuestions,
    ErNumberQuestions,
    LinkingAdverbQuestions,
    SubclauseFirstQuestions,
)
from helpers import ENTRIES, noun, pair, verb, vocabulary


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES,
        verb("blijven", "nl-conj-st", ["blijf", "blijft", "blijf", "blijft", "blijven"], ("bleef", "bleven"), "gebleven"),
        verb("regenen", "nl-conj-wk", ["regen", "regent", "regen", "regent", "regenen"], ("regende", "regenden"), "geregend"),
        verb("wonen", "nl-conj-wk", ["woon", "woont", "woon", "woont", "wonen"], ("woonde", "woonden"), "gewoond"),
        verb("zien", "nl-conj-st", ["zie", "ziet", "zie", "ziet", "zien"], ("zag", "zagen"), "gezien"),
        verb("weten", "nl-conj-irr", ["weet", "weet", "weet", "weet", "weten"], ("wist", "wisten"), "geweten"),
        verb("komen", "nl-conj-st", ["kom", "komt", "kom", "komt", "komen"], ("kwam", "kwamen"), "gekomen"),
        verb("denken", "nl-conj-irr", ["denk", "denkt", "denk", "denkt", "denken"], ("dacht", "dachten"), "gedacht"),
        noun("kind", "n", "kinderen"),
        {"word": "thuis", "pos": "adv", "senses": [{"glosses": ["at home"]}]},
        {"word": "daarom", "pos": "adv", "senses": [{"glosses": ["therefore"]}]},
        {"word": "vaak", "pos": "adv", "senses": [{"glosses": ["often"]}]},
        {"word": "ook", "pos": "adv", "senses": [{"glosses": ["also"]}]},
        {"word": "naar", "pos": "prep", "senses": [{"glosses": ["to"]}]},
        {"word": "erover", "pos": "adv", "senses": [{"glosses": ["about it"]}]},
        {"word": "klein", "pos": "adj", "senses": [{"glosses": ["small"]}]},
    ])


def known(words):
    base = vocabulary(words)
    return type(base)(base.lemmas | {"blijven", "regenen", "wonen", "zien", "weten", "komen", "denken"}, words)


def translated(text: str, english: str, id_: int = 1) -> Pair:
    return Pair(Sentence(id_, text, "author"), Sentence(id_ + 1000, english, "translator"))


def test_the_main_clause_inverts_after_a_leading_clause(words):
    english = "If I see the child, I stay home."
    question = SubclauseFirstQuestions(words, known(words))(translated("Als ik het kind zie, blijf ik thuis.", english))
    assert question.accept == ("blijf ik",) and set(question.options) == {"blijf ik", "ik blijf"}
    question = SubclauseFirstQuestions(words, known(words), mistakes=True)(translated("Als ik het kind zie, blijf ik thuis.", english, 1))
    assert question.question == "Als ik het kind zie, ik blijf thuis."


def test_linking_adverbs_invert(words):
    question = LinkingAdverbQuestions(words, known(words))(pair("Daarom blijf ik thuis."))
    assert question.accept == ("blijf ik",) and "ik blijf" in question.options


def test_an_imperative_main_clause_is_skipped(words):
    assert SubclauseFirstQuestions(words, known(words))(translated("Als ik het kind zie, blijf ik thuis.", "If you see the child, stay home.")) is None


def test_a_name_that_looks_like_dan_is_skipped(words):
    assert LinkingAdverbQuestions(words, known(words))(translated("Dan blijft thuis.", "Dan stays home.")) is None


def test_als_for_now_and_toen_for_one_past_moment(words):
    make = AlsToenQuestions(words, known(words))
    assert make(translated("Ik blijf thuis als ik het kind zie.", "I stay home when I see the child.")).accept == ("als",)
    assert make(translated("Ik bleef thuis toen ik het kind zag.", "I stayed home when I saw the child.")).accept == ("toen",)
    assert make(translated("Wanneer kom je?", "When are you coming?")) is None


def test_number_er_is_dropped_in_the_mistake(words):
    question = ErNumberQuestions(words, known(words), mistakes=True)(pair("Ik zag er twee.", 1))
    assert question.question == "Ik zag twee." and question.accept == ("er twee",)


def test_er_plus_a_preposition_becomes_the_preposition_plus_het(words):
    question = ErJobQuestions(words, known(words), mistakes=True)(translated("Ik denk erover.", "I'm thinking about it.", 1))
    assert question.question == "Ik denk over het."


@pytest.mark.parametrize(("text", "wrong"), [
    ("Ik zie hem vaak.", "Ik zie vaak hem."),
    ("Ik woon ook naar huis.", "Ik woon naar huis ook."),
])
def test_middle_field_adverbs(words, text, wrong):
    found = {AdverbPositionQuestions(words, known(words), mistakes=True)(pair(text, id_)).question for id_ in (1, 3, 5, 7)}
    assert wrong in found
