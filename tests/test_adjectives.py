import pytest

from dutch_grammar.adjectives import AdjectiveEndingQuestions, FrequencyQuestions, LikingQuestions, PredicativeQuestions
from dutch_grammar.lexicon import build_lexicon
from helpers import ENTRIES, noun, pair, plural_of, verb, vocabulary


def adjective(base: str, inflected: str) -> dict:
    return {
        "word": base, "pos": "adj", "senses": [{"glosses": [base]}],
        "forms": [{"form": base, "tags": ["adverbial", "positive", "predicative"]}, {"form": inflected, "tags": ["definite", "positive"]}],
    }


EXTRA = [
    adjective("groot", "grote"),
    adjective("koud", "koude"),
    noun("stad", "f", "steden"),
    plural_of("steden", "stad"),
    noun("water", "n", "wateren"),
    verb("drinken", "nl-conj-st", ["drink", "drinkt", "drink", "drinkt", "drinken"], ("dronk", "dronken"), "gedronken"),
    verb("zwemmen", "nl-conj-st", ["zwem", "zwemt", "zwem", "zwemt", "zwemmen"], ("zwom", "zwommen"), "gezwommen"),
]


@pytest.fixture(scope="module")
def words():
    return build_lexicon([*ENTRIES, *EXTRA])


def known(words):
    base = vocabulary(words)
    return type(base)(base.lemmas | {"drinken", "zwemmen", "stad", "water"}, words)


@pytest.mark.parametrize(("text", "answer", "pattern"), [
    ("Het is een grote stad.", "grote", "de-word"),
    ("Ik heb een groot huis.", "groot", "het-word after een or no article"),
    ("Het grote huis is van mij.", "grote", "het-word after het, dit or mijn"),
    ("Er zijn grote steden.", "grote", "plural"),
    ("Ik drink koud water.", "koud", "het-word after een or no article"),
])
def test_the_ending_follows_the_noun_and_what_comes_before(words, text, answer, pattern):
    question = AdjectiveEndingQuestions(words, known(words))(pair(text))
    assert (question.accept[0], question.facts["pattern"]) == (answer, pattern)
    assert sorted(question.options) == sorted({answer, "groot" if answer.startswith("gro") else "koud", "grote" if answer.startswith("gro") else "koude"})


def test_a_sentence_that_breaks_the_rule_is_skipped(words):
    assert AdjectiveEndingQuestions(words, known(words))(pair("Ik heb een grote huis.")) is None


@pytest.mark.parametrize(("text", "pattern"), [("Het huis is groot.", "after the verb"), ("Het is een grote stad.", "before a noun")])
def test_after_a_linking_verb_both_cases_are_asked(words, text, pattern):
    question = PredicativeQuestions(words, known(words))(pair(text, 2))
    assert question.facts["pattern"] == pattern


def test_graag_goes_after_the_verb(words):
    question = LikingQuestions(words, known(words))(pair("Ik drink graag water."))
    assert sorted(question.words) == ["drink", "graag", "water"]
    mistake = LikingQuestions(words, known(words), mistakes=True)(pair("Ik drink graag water.", 1))
    assert mistake.question in ("Ik graag drink water.", "Ik graag water.")


def test_a_short_pronoun_comes_before_the_frequency_word(words):
    question = FrequencyQuestions(words, known(words))(pair("Ik drink het vaak."))
    assert question.facts["pattern"] == "with a pronoun"
    mistake = FrequencyQuestions(words, known(words), mistakes=True)(pair("Ik drink het vaak.", 1))
    assert mistake.question == "Ik drink vaak het."


def test_nooit_gets_no_niet(words):
    mistake = FrequencyQuestions(words, known(words), mistakes=True)(pair("Ik zwem nooit.", 1))
    assert mistake.question in ("Ik zwem nooit niet.", "Ik nooit zwem.")
