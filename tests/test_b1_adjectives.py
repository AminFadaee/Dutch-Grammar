import pytest

from dutch_grammar.adjectives_b1 import AnderQuestions, MeestQuestions
from dutch_grammar.lexicon import build_lexicon
from helpers import ENTRIES, noun, pair, plural_of, verb, vocabulary


def adjective(base: str, inflected: str, comparative: str, superlative: str) -> dict:
    return {
        "word": base, "pos": "adj", "senses": [{"glosses": [base]}],
        "forms": [
            {"form": base, "tags": ["adverbial", "positive", "predicative"]}, {"form": inflected, "tags": ["definite", "positive"]},
            {"form": comparative, "tags": ["comparative"]}, {"form": superlative, "tags": ["superlative"]},
        ],
    }


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES,
        verb("lezen", "nl-conj-st", ["lees", "leest", "lees", "leest", "lezen"], ("las", "lazen"), "gelezen"),
        adjective("groot", "grote", "groter", "grootst"),
        noun("bus", "m", "bussen"), noun("mens", "m", "mensen"), plural_of("mensen", "mens"),
        {"word": "iets", "pos": "pron", "senses": [{"glosses": ["something"]}]},
    ])


def test_meer_and_er_together_is_the_mistake(words):
    question = MeestQuestions(words, vocabulary(words), mistakes=True)(pair("Het huis is groter dan de hond.", 1))
    assert question.question == "Het huis is meer groter dan de hond."


def test_a_participle_takes_meest(words):
    found = {MeestQuestions(words, vocabulary(words), mistakes=True)(pair("Het is het meest gelezen boek.", id_)).question for id_ in (1, 3)}
    assert found == {"Het is het gelezenste boek.", "Het is het meeste gelezen boek."}


@pytest.mark.parametrize(("text", "answer"), [
    ("Ik heb een ander huis.", "ander"), ("Ik neem de andere bus.", "andere"), ("Ik ken andere mensen.", "andere"),
    ("Wil je iets anders?", "anders"),
])
def test_ander_andere_anders(words, text, answer):
    question = AnderQuestions(words, vocabulary(words))(pair(text))
    assert question.accept == (answer,) and set(question.options) == {"ander", "andere", "anders"}


def test_anders_mistakes(words):
    assert AnderQuestions(words, vocabulary(words), mistakes=True)(pair("Ik heb een ander huis.", 1)).question == "Ik heb een andere huis."
