import pytest

from dutch_grammar.lexicon import Clause, Person
from dutch_grammar.past import MistakeQuestions, PastQuestions, VerbClass, verb_class
from dutch_grammar.lexicon import build_lexicon
from helpers import ENTRIES, lexicon, pair, verb, vocabulary


@pytest.fixture(scope="module")
def words():
    return lexicon()


def generate(words, wanted, text):
    return PastQuestions(words, vocabulary(words), wanted)(pair(text))


def test_only_the_first_conjugation_table_is_read(words):
    assert words.verbs["kunnen"][0].present_form(Person.SECOND_INVERTED, Clause.MAIN) == "kun"
    assert words.verbs["werken"][0].present_form(Person.SECOND_INVERTED, Clause.MAIN) == "werk"
    assert words.verbs["lopen"][0].present_form(Person.SECOND, Clause.MAIN) == "loopt"


@pytest.mark.parametrize(("verb", "expected"), [
    ("werken", VerbClass.REGULAR),
    ("leven", VerbClass.REGULAR),
    ("lopen", VerbClass.IRREGULAR),
    ("hebben", VerbClass.IRREGULAR),
])
def test_verbs_are_classed_by_their_past_forms(words, verb, expected):
    assert verb_class(words.verbs[verb][0]) is expected


@pytest.mark.parametrize(("text", "wanted", "question"), [
    ("Ik werkte thuis.", VerbClass.REGULAR, "Ik werk thuis."),
    ("Werkte jij thuis?", VerbClass.REGULAR, "Werk jij thuis?"),
    ("Jij werkte thuis.", VerbClass.REGULAR, "Jij werkt thuis."),
    ("Mijn vader werkte thuis.", VerbClass.REGULAR, "Mijn vader werkt thuis."),
    ("Wij werkten thuis.", VerbClass.REGULAR, "Wij werken thuis."),
    ("Kon je dat?", VerbClass.IRREGULAR, "Kun je dat?"),
    ("Toen liep ik naar huis.", VerbClass.IRREGULAR, "Toen loop ik naar huis."),
])
def test_the_past_verb_becomes_present(words, text, wanted, question):
    found = generate(words, wanted, text)
    assert found.question == question
    assert found.problems() == []


@pytest.mark.parametrize("text", [
    "Begrepen.",
    "Ik werkte en hij liep.",
    "Hij werkte en hij is moe.",
    "Gisteren werkte de man van mijn zus thuis met je.",
])
@pytest.mark.parametrize("wanted", list(VerbClass))
def test_unsuitable_sentences_are_skipped(words, text, wanted):
    assert generate(words, wanted, text) is None


def test_a_regular_verb_is_not_an_irregular_question(words):
    assert generate(words, VerbClass.IRREGULAR, "Ik werkte thuis.") is None


def test_hebben_with_a_participle_is_not_a_simple_past(words):
    assert generate(words, VerbClass.IRREGULAR, "Hij had gewerkt.") is None


def test_a_mistake_question_regularises_the_irregular_past(words):
    question = MistakeQuestions(words, vocabulary(words))(pair("Toen liep ik naar huis.", id_=1))
    assert question.question == "Toen loopte ik naar huis."
    assert question.accept == ("liep",)
    assert question.correct is False
    assert question.problems() == []


def test_every_other_mistake_question_shows_the_real_sentence(words):
    question = MistakeQuestions(words, vocabulary(words))(pair("Toen liep ik naar huis.", id_=2))
    assert question.question == "Toen liep ik naar huis."
    assert question.correct is True
    assert question.problems() == []


def test_a_possessive_is_not_a_subject(words):
    assert generate(words, VerbClass.IRREGULAR, "Zijn liepen gaan door.") is None


def test_a_past_belongs_to_the_separable_verb_when_its_particle_follows():
    words = build_lexicon([*ENTRIES, verb("weglopen", "nl-conj-st", ["loop weg", "loopt weg", "loop weg", "loopt weg", "lopen weg"], ("liep weg", "liepen weg"), "weggelopen", particle="weg")])
    assert generate(words, VerbClass.IRREGULAR, "Toen liep ik weg.").facts["verb"] == "weglopen"
    assert generate(words, VerbClass.IRREGULAR, "Toen liep ik naar huis.").facts["verb"] == "lopen"
