import pytest

from dutch_grammar.articles import ArticleQuestions
from dutch_grammar.clauses import ClauseQuestions
from helpers import lexicon, pair


@pytest.fixture(scope="module")
def words():
    return lexicon()


def test_the_article_of_a_singular_noun_is_blanked(words):
    question = ArticleQuestions(words)(pair("Het huis is groot."))
    assert question.question == "___ huis is groot."
    assert question.accept == ("Het",)
    assert question.problems() == []


@pytest.mark.parametrize("text", ["De huizen zijn groot.", "Het is mooi.", "Een hond blaft."])
def test_sentences_without_a_singular_article_noun_are_skipped(words, text):
    assert ArticleQuestions(words)(pair(text)) is None


def test_a_wrong_article_is_reported_not_used(words):
    generator = ArticleQuestions(words)
    assert generator(pair("De boek is dik.")) is None
    assert generator.disagreements == ["1 De boek is dik.: Wiktionary has het boek"]


def test_the_subordinate_clause_is_scrambled(words):
    question = ClauseQuestions(words)(pair("Hij blijft thuis, omdat ik moe ben."))
    assert question.question == "Hij blijft thuis, omdat ___."
    assert question.accept == ("ik moe ben",)
    assert sorted(question.words) == ["ben", "ik", "moe"]
    assert question.problems() == []


def test_both_orders_of_auxiliary_and_participle_are_accepted(words):
    question = ClauseQuestions(words)(pair("Hij is moe, omdat hij thuis heeft gewerkt."))
    assert question.accept == ("hij thuis heeft gewerkt", "hij thuis gewerkt heeft")


@pytest.mark.parametrize("text", [
    "Omdat ik moe ben.",
    "Hij loopt als een hond.",
    "Het boek dat ik heb is dik.",
    "Hij blijft thuis, omdat ik ben moe.",
])
def test_clauses_that_dont_show_the_rule_are_skipped(words, text):
    assert ClauseQuestions(words)(pair(text)) is None
