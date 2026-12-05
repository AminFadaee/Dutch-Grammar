import pytest

from dutch_grammar.articles import ArticleQuestions, compound_clue, de_clue, het_clue
from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.noun_use import (
    diminutive_ending,
    DiminutiveQuestions, NoArticleQuestions, PossessionQuestions, UncountableQuestions, possessive, wrong_possessive,
)
from dutch_grammar.nouns import PluralEnding, PluralQuestions, irregular_pattern, plural_mistakes, regular_plural
from dutch_grammar.questions import capped
from helpers import ENTRIES, noun, pair, plural_of, verb, vocabulary


def adjective(base: str, inflected: str) -> dict:
    return {
        "word": base, "pos": "adj", "senses": [{"glosses": [base]}],
        "forms": [{"form": base, "tags": ["adverbial", "positive", "predicative"]}, {"form": inflected, "tags": ["definite", "positive"]}],
    }


def with_forms(entry: dict, *forms: tuple[str, list[str]]) -> dict:
    return {**entry, "forms": entry["forms"] + [{"form": form, "tags": tags} for form, tags in forms]}


def compound(entry: dict, *parts: str) -> dict:
    return {**entry, "etymology_templates": [{"name": "compound", "args": {"1": "nl", **{str(i + 2): part for i, part in enumerate(parts)}}}]}


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES,
        noun("stad", "f", "steden"), plural_of("steden", "stad"),
        noun("vrijheid", "f", "vrijheden"), plural_of("vrijheden", "vrijheid"),
        with_forms(noun("glas", "n", "glazen"), ("glaasje", ["diminutive"])),
        noun("deur", "f", "deuren"), noun("pad", "n", "paden"),
        compound(noun("huisdeur", "f", "huisdeuren"), "huis", "deur"), compound(noun("fietspad", "n", "fietspaden"), "fiets", "pad"),
        noun("fiets", "f", "fietsen"), noun("gesprek", "n", "gesprekken"), noun("woning", "f", "woningen"),
        verb("spreken", "nl-conj-st", ["spreek", "spreekt", "spreek", "spreekt", "spreken"], ("sprak", "spraken"), "gesproken"),
        {"word": "nieuws", "pos": "noun", "senses": [{"glosses": ["news"], "tags": ["uncountable"]}], "head_templates": [{"name": "nl-noun", "args": {"1": "n", "2": "-"}}]},
        noun("water", "n", "wateren"), noun("arts", "m", "artsen"), adjective("goed", "goede"),
        {"word": "Tom", "pos": "name", "senses": [{"glosses": ["a male given name"]}]},
        {"word": "Anna", "pos": "name", "senses": [{"glosses": ["a female given name"]}]},
    ])


@pytest.mark.parametrize(("singular", "plural", "regular"), [
    ("boek", "boeken", True), ("knie", "knieën", True), ("zieke", "zieken", True), ("stad", "steden", False), ("kind", "kinderen", False),
])
def test_regular_plurals_include_tremas_and_e_plus_n(singular, plural, regular):
    assert regular_plural(singular, plural) is regular


def test_irregular_plural_mistakes_look_regular():
    assert {"staden", "stadden", "stads"} <= set(plural_mistakes("stad", "steden", PluralEnding.IRREGULAR))
    assert "kinder" in plural_mistakes("kind", "kinderen", PluralEnding.IRREGULAR)
    assert "koeeen" not in plural_mistakes("koe", "koeien", PluralEnding.IRREGULAR)
    assert irregular_pattern("vrijheid", "vrijheden") == "-heid becomes -heden"
    assert irregular_pattern("museum", "musea") == "Latin"


def test_an_irregular_plural_is_asked_in_any_plural_context(words):
    question = PluralQuestions(words, PluralEnding.IRREGULAR, mistakes=False)(pair("De steden zijn groot."))
    assert (question.question, question.accept) == ("De stad zijn groot.", ("steden",))


def test_a_diminutive_is_asked_from_its_noun(words):
    question = DiminutiveQuestions(words, vocabulary(words), frozenset())(pair("Ik wil een glaasje."))
    assert (question.question, question.facts["pattern"]) == ("Ik wil een glas.", "-je")
    mistake = DiminutiveQuestions(words, vocabulary(words), frozenset(), mistakes=True)(pair("Ik wil een glaasje.", 1))
    assert mistake.question != "Ik wil een glaasje." and mistake.accept == ("glaasje",)


@pytest.mark.parametrize(("make", "text", "pattern"), [
    (het_clue, "Het gesprek is lang.", "ge-, be-, ver-, ont-"),
    (de_clue, "De woning is groot.", "-ing, -heid, -teit, -tie"),
    (de_clue, "De steden zijn groot.", "plural"),
    (compound_clue, "Het fietspad is lang.", "the last part decides"),
    (compound_clue, "De huisdeur is dicht.", "the last part decides"),
])
def test_article_clues(words, make, text, pattern):
    question = ArticleQuestions(words, make(words))(pair(text))
    assert question.facts["pattern"] == pattern


def test_without_a_clue_nothing_is_asked(words):
    assert ArticleQuestions(words, het_clue(words))(pair("De fiets is rood.")) is None


def test_een_comes_back_before_an_adjective(words):
    question = NoArticleQuestions(words, vocabulary(words))(pair("Hij is een goede arts.", 1))
    assert question.question == "Hij is goede arts."


@pytest.mark.parametrize(("text", "wrong"), [
    ("Ik wil een glas water.", "Ik wil een glas van water."), ("Ik heb nieuws.", "Ik heb nieuwsen."),
])
def test_uncountable_mistakes(words, text, wrong):
    assert UncountableQuestions(words, vocabulary(words), frozenset())(pair(text, 1)).question == wrong


@pytest.mark.parametrize(("name", "right", "wrong"), [
    ("Peter", "Peters", "Peter's"), ("Anna", "Anna's", "Annas"), ("Thomas", "Thomas'", "Thomas's"), ("Marie", "Maries", "Marie's"),
])
def test_possessive_names_follow_their_ending(name, right, wrong):
    assert possessive(name) == right
    assert wrong_possessive(name)[0] == wrong


def test_possession_in_a_sentence(words):
    assert PossessionQuestions(words, vocabulary(words))(pair("Dit is Toms fiets.", 1)).question == "Dit is Tom's fiets."


def test_a_group_is_capped(words):
    questions = [PossessionQuestions(words, vocabulary(words))(pair("Dit is Toms fiets.", index)) for index in (2, 4, 6)]
    assert len(capped(questions, vocabulary(words), 2)) == 2


@pytest.mark.parametrize(("diminutive", "base", "ending"), [
    ("stukje", "stuk", "-je"), ("balletje", "bal", "-etje"), ("filmpje", "film", "-pje"), ("koninkje", "koning", "-kje"),
    ("jongetje", "jongen", "-tje"), ("glaasje", "glas", "-je"), ("bloempje", "bloem", "-pje"),
])
def test_a_diminutive_is_labelled_by_what_was_added(diminutive, base, ending):
    assert diminutive_ending(diminutive, base) == ending
