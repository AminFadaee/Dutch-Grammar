import pytest

from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.small_words_a2 import (
    AgoQuestions, AlNogPasChoice, AlNogPasMistakes, RouteChoice, RouteMistakes, SoftenerQuestions, TransportQuestions,
)
from dutch_grammar.tatoeba import Pair, Sentence
from helpers import ENTRIES, noun, pair, verb, vocabulary


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES,
        verb("komen", "nl-conj-st", ["kom", "komt", "kom", "komt", "komen"], ("kwam", "kwamen"), "gekomen"),
        verb("gaan", "nl-conj-irr", ["ga", "gaat", "ga", "gaat", "gaan"], ("ging", "gingen"), "gegaan"),
        verb("eten", "nl-conj-st", ["eet", "eet", "eet", "eet", "eten"], ("at", "aten"), "gegeten"),
        noun("park", "n", "parken"), noun("trein", "m", "treinen"), noun("vliegtuig", "n", "vliegtuigen"),
    ])


def known(words):
    base = vocabulary(words)
    return type(base)(base.lemmas | {"komen", "gaan", "eten"}, words)


def translated(dutch: str, english: str) -> Pair:
    return Pair(Sentence(1, dutch, "a"), Sentence(2, english, "b"))


def test_a_route_is_asked_only_when_the_english_settles_it(words):
    assert RouteChoice(words, known(words))(translated("Ik loop door het park.", "I walk through the park.")).accept == ("door",)
    assert RouteChoice(words, known(words))(translated("Ik loop door het park.", "I walk in the park.")) is None


def test_al_nog_pas_with_the_translation(words):
    assert AlNogPasChoice(words, known(words))(translated("Ik heb al gegeten.", "I have already eaten.")).accept == ("al",)


@pytest.mark.parametrize(("make", "text", "wrong"), [
    (RouteMistakes, "Ik kom uit Brazilië.", "Ik kom van Brazilië."),
    (AlNogPasMistakes, "Ik heb al gegeten.", "Ik heb gegeten al."),
    (AgoQuestions, "Ik kwam een paar dagen geleden.", "Ik kwam geleden een paar dagen."),
    (SoftenerQuestions, "Kun je me even helpen?", "Kun je even me helpen?"),
    (TransportQuestions, "Ik ga met de trein.", "Ik ga met trein."),
])
def test_dutch_fluencys_mistakes(words, make, text, wrong):
    generator = make(words, known(words), mistakes=True)
    found = {generator(pair(text, id_)).question for id_ in (1, 3, 5, 7)}
    assert wrong in found


def test_het_eens_zijn_is_not_the_softener(words):
    generator = SoftenerQuestions(words, known(words), mistakes=True)
    assert all(generator(pair("We zijn het eens.", id_)) is None for id_ in (1, 3, 5, 7))
