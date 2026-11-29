import pytest

from dutch_grammar.drills import dt_grid
from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.tatoeba import Pair, Sentence
from dutch_grammar.verbs_a2 import (
    DtQuestions, HoevenQuestions, InseparableQuestions, KanMagQuestions, KunnenMogenQuestions, ProgressiveQuestions,
)
from helpers import ENTRIES, pair, verb, vocabulary


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES,
        verb("vinden", "nl-conj-st", ["vind", "vindt", "vind", "vindt", "vinden"], ("vond", "vonden"), "gevonden"),
        verb("betalen", "nl-conj-wk", ["betaal", "betaalt", "betaal", "betaalt", "betalen"], ("betaalde", "betaalden"), "betaald"),
        verb("vertellen", "nl-conj-wk", ["vertel", "vertelt", "vertel", "vertelt", "vertellen"], ("vertelde", "vertelden"), "verteld"),
        verb("hoeven", "nl-conj-wk", ["hoef", "hoeft", "hoef", "hoeft", "hoeven"], ("hoefde", "hoefden"), "gehoeven"),
        verb("moeten", "nl-conj-irr", ["moet", "moet", "moet", "moet", "moeten"], ("moest", "moesten"), "gemoeten"),
        verb("mogen", "nl-conj-irr", ["mag", "mag", "mag", "mag", "mogen"], ("mocht", "mochten"), "gemogen"),
        verb("komen", "nl-conj-st", ["kom", "komt", "kom", "komt", "komen"], ("kwam", "kwamen"), "gekomen"),
        verb("koken", "nl-conj-wk", ["kook", "kookt", "kook", "kookt", "koken"], ("kookte", "kookten"), "gekookt"),
        verb("zitten", "nl-conj-st", ["zit", "zit", "zit", "zit", "zitten"], ("zat", "zaten"), "gezeten"),
        verb("lezen", "nl-conj-st", ["lees", "leest", "lees", "leest", "lezen"], ("las", "lazen"), "gelezen"),
        verb("zwemmen", "nl-conj-st", ["zwem", "zwemt", "zwem", "zwemt", "zwemmen"], ("zwom", "zwommen"), "gezwommen"),
    ])


def known(words):
    base = vocabulary(words)
    extra = {"vinden", "betalen", "vertellen", "hoeven", "moeten", "mogen", "komen", "koken", "zitten", "lezen", "zwemmen"}
    return type(base)(base.lemmas | extra, words)


def translated(dutch: str, english: str) -> Pair:
    return Pair(Sentence(1, dutch, "a"), Sentence(2, english, "b"))


@pytest.mark.parametrize(("text", "id_", "wrong"), [
    ("Hij vindt het duur.", 1, "Hij vind het duur."), ("Vind jij het leuk?", 1, "Vindt jij het leuk?"),
])
def test_d_and_dt(words, text, id_, wrong):
    assert DtQuestions(words, known(words), mistakes=True)(pair(text, id_)).question == wrong


def test_dt_change_form_asks_from_the_infinitive(words):
    question = DtQuestions(words, known(words), mistakes=False)(pair("Hij vindt het duur."))
    assert (question.question, question.accept) == ("Hij vinden het duur.", ("vindt",))


def test_jij_after_the_verb_needs_a_question(words):
    assert DtQuestions(words, known(words), mistakes=False)(pair("Vind je vingers.")) is None


def test_hoeven_with_moeten_keeps_te_as_a_mistake(words):
    question = HoevenQuestions(words, known(words), mistakes=True)(pair("Je hoeft niet te komen.", 1))
    assert question.question == "Je moet niet te komen."


def test_kan_or_mag_only_when_the_english_is_clear(words):
    assert KanMagQuestions(words, known(words))(translated("Mag ik komen?", "May I come?")).accept == ("Mag",)
    assert KanMagQuestions(words, known(words))(translated("Mag ik komen?", "Can I come?")) is None


def test_no_te_after_kunnen_or_mogen(words):
    question = KunnenMogenQuestions(words, known(words))(pair("Ik mag hier zwemmen.", 1))
    assert question.question in ("Ik mag hier te zwemmen.", "Ik magt hier zwemmen.")


@pytest.mark.parametrize(("text", "wrongs"), [
    ("Ik heb de rekening betaald.", {"Ik heb de rekening gebetaald."}),
    ("Hij vertelt het altijd.", {"Hij verteld het altijd.", "Hij telt het altijd ver."}),
])
def test_inseparable_mistakes(words, text, wrongs):
    assert InseparableQuestions(words, known(words), frozenset())(pair(text, 1)).question in wrongs


@pytest.mark.parametrize(("text", "answer"), [("Ik ben aan het koken.", "aan het"), ("Ik zit te lezen.", "te")])
def test_aan_het_or_te_follows_the_helper_verb(words, text, answer):
    question = ProgressiveQuestions(words, known(words), "choose")(pair(text))
    assert question.accept == (answer,) and set(question.options) == {"aan het", "te"}


def test_the_object_goes_before_aan_het(words):
    question = ProgressiveQuestions(words, known(words), "mistake")(pair("Ik ben een boek aan het lezen.", 5))
    assert question.question in ("Ik ben een boek aan lezen.", "Ik ben een boek aan het te lezen.", "Ik ben aan het lezen een boek.")


def test_the_dt_grid_rotates_through_d_stem_verbs(words):
    grid = dt_grid(words, {"vinden": "A1", "koken": "A1"}, {}, "d-t-or-dt")
    (verb,) = grid.sets
    assert verb.title == "vinden"
    assert dict(verb.cells)["jij, after the verb"] == ("vind",) and dict(verb.cells)["hij"] == ("vindt",)
