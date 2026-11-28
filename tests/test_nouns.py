import pytest

from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.nouns import EenQuestions, PluralEnding, PluralQuestions, plural_mistakes, plural_pattern
from helpers import ENTRIES, noun, pair, plural_of, vocabulary

NOUNS = [
    noun("fiets", "f", "fietsen"),
    noun("appel", "m", "appels"),
    noun("kat", "f", "katten"),
    noun("boom", "m", "bomen"),
    noun("brief", "m", "brieven"),
    noun("auto", "m", "auto's"),
    noun("cadeau", "n", "cadeaus"),
    noun("kamer", "f", "kamers"),
]


@pytest.fixture(scope="module")
def words():
    plurals = [plural_of(entry["forms"][0]["form"], entry["word"]) for entry in NOUNS]
    return build_lexicon([*ENTRIES, *NOUNS, *plurals])


@pytest.mark.parametrize(("singular", "plural", "found"), [
    ("boek", "boeken", (PluralEnding.EN, "plain")),
    ("kat", "katten", (PluralEnding.EN, "doubled consonant")),
    ("boom", "bomen", (PluralEnding.EN, "long vowel")),
    ("huis", "huizen", (PluralEnding.EN, "s to z, f to v")),
    ("brief", "brieven", (PluralEnding.EN, "s to z, f to v")),
    ("kamer", "kamers", (PluralEnding.S, "-s")),
    ("auto", "auto's", (PluralEnding.S, "apostrophe")),
    ("stad", "steden", None),
])
def test_plurals_are_sorted_into_the_rule_and_its_sub_case(singular, plural, found):
    assert plural_pattern(singular, plural) == found


@pytest.mark.parametrize(("singular", "plural", "ending", "mistakes"), [
    ("boom", "bomen", PluralEnding.EN, ["boomen", "booms"]),
    ("bus", "bussen", PluralEnding.EN, ["busen"]),
    ("kamer", "kamers", PluralEnding.S, ["kameren"]),
    ("auto", "auto's", PluralEnding.S, ["autos"]),
    ("cadeau", "cadeaus", PluralEnding.S, ["cadeau's"]),
    ("meisje", "meisjes", PluralEnding.S, []),
])
def test_mistakes_are_the_ones_learners_make(singular, plural, ending, mistakes):
    assert plural_mistakes(singular, plural, ending) == mistakes


def test_the_singular_stands_in_for_a_plural_after_a_number(words):
    question = PluralQuestions(words, PluralEnding.EN, mistakes=False)(pair("Ik heb twee katten."))
    assert question.question == "Ik heb twee kat."
    assert question.accept == ("katten",)
    assert question.problems() == []


def test_a_plural_without_a_number_is_skipped(words):
    assert PluralQuestions(words, PluralEnding.EN, mistakes=False)(pair("De katten slapen.")) is None


def test_a_mistake_seen_in_real_sentences_is_not_used(words):
    plurals = PluralQuestions(words, PluralEnding.EN, mistakes=True, written=frozenset({"katen", "kats"}))
    assert plurals(pair("Ik heb twee katten.", id_=1)) is None
    assert PluralQuestions(words, PluralEnding.EN, mistakes=True)(pair("Ik heb twee katten.", id_=1)).question == "Ik heb twee katen."


@pytest.mark.parametrize(("text", "id_", "question"), [
    ("Ik heb een fiets.", 2, "Ik heb een fiets."),
    ("Ik heb een fiets.", 1, "Ik heb fiets."),
    ("Ik heb appels.", 3, "Ik heb een appels."),
])
def test_een_is_left_out_or_put_before_a_plural(words, text, id_, question):
    found = EenQuestions(words, vocabulary(words))(pair(text, id_))
    assert found.question == question
    assert found.problems() == []


@pytest.mark.parametrize("text", ["Hij is een fiets.", "Ik heb mijn appels.", "Ik heb 70 appels."])
def test_een_mistakes_are_not_made_where_dutch_allows_them(words, text):
    assert EenQuestions(words, vocabulary(words))(pair(text, 1)) is None
