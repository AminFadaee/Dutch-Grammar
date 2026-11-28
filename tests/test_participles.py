import pytest

from dutch_grammar.drills import participle_group
from dutch_grammar.lexicon import Person, StaleOverrideError, apply_overrides, build_lexicon
from dutch_grammar.participles import KofschipQuestions, ParticipleKind, ParticipleQuestions, participle_kind
from dutch_grammar.verb_order import Mistake, ModalQuestions, PerfectQuestions
from helpers import ENTRIES, pair, verb, vocabulary

EXTRA = [
    verb("wonen", "nl-conj-wk", ["woon", "woont", "woon", "woont", "wonen"], ("woonde", "woonden"), "gewoond"),
    verb("wachten", "nl-conj-wk", ["wacht", "wacht", "wacht", "wacht", "wachten"], ("wachtte", "wachtten"), "gewacht"),
    verb("maken", "nl-conj-wk", ["maak", "maakt", "maak", "maakt", "maken"], ("maakte", "maakten"), "gemaakt"),
    verb("betalen", "nl-conj-wk", ["betaal", "betaalt", "betaal", "betaalt", "betalen"], ("betaalde", "betaalden"), "betaald"),
    verb("eten", "nl-conj-st", ["eet", "eet", "eet", "eet", "eten"], ("at", "aten"), "gegeten"),
    verb("gaan", "nl-conj-st", ["ga", "gaat", "ga", "gaat", "gaan"], ("ging", "gingen"), "gegaan"),
]


@pytest.fixture(scope="module")
def words():
    entries = [*ENTRIES, *EXTRA]
    for entry in entries:
        if entry["word"] == "gaan":
            entry["inflection_templates"][0]["args"]["aux"] = "zijn"
    return build_lexicon(entries)


def known(words):
    base = vocabulary(words)
    return type(base)(base.lemmas | {"wonen", "wachten", "maken", "betalen", "eten", "gaan"}, words)


@pytest.mark.parametrize(("infinitive", "kind"), [
    ("werken", ParticipleKind.REGULAR),
    ("wonen", ParticipleKind.REGULAR),
    ("wachten", ParticipleKind.REGULAR),
    ("betalen", ParticipleKind.WITHOUT_GE),
    ("eten", ParticipleKind.IRREGULAR),
])
def test_participles_are_sorted_by_the_rule_they_follow(words, infinitive, kind):
    assert participle_kind(words.verbs[infinitive][0]) is kind


def test_the_auxiliary_comes_from_wiktionary_with_hebben_as_default(words):
    assert words.verbs["gaan"][0].auxiliaries == ("zijn",)
    assert words.verbs["werken"][0].auxiliaries == ("hebben",)


def test_a_regular_participle_is_asked_from_the_infinitive(words):
    question = ParticipleQuestions(words, known(words), mistakes=False)(pair("Ik heb in Leiden gewoond."))
    assert question.question == "Ik heb in Leiden wonen."


@pytest.mark.parametrize("text", ["Ik had in Leiden gewoond.", "Ik ben in Leiden gewoond."])
def test_only_a_present_auxiliary_the_verb_takes_makes_a_perfect(words, text):
    assert ParticipleQuestions(words, known(words), mistakes=False)(pair(text)) is None


@pytest.mark.parametrize(("text", "mistake"), [
    ("Ik heb soep gemaakt.", "gemakt"),
    ("Ik heb op de bus gewacht.", "gewachtt"),
])
def test_participle_mistakes_are_the_ones_learners_make(words, text, mistake):
    assert mistake in ParticipleQuestions(words, known(words), mistakes=True)(pair(text, 1)).question


def test_kofschip_offers_the_other_ending(words):
    question = KofschipQuestions(words, known(words))(pair("Ik heb in Leiden gewoond.", 2))
    assert sorted(question.options) == ["gewoond", "gewoont"]
    assert question.problems() == []


def test_the_perfect_puts_the_participle_last(words):
    question = PerfectQuestions(words, known(words), mistakes=False)(pair("Ik heb soep gemaakt."))
    assert sorted(question.words) == ["gemaakt", "heb", "soep"]
    mistake = PerfectQuestions(words, known(words), mistakes=True)(pair("Ik heb soep gemaakt.", 1))
    assert mistake.question == "Ik heb gemaakt soep."


def test_the_future_with_gaan_uses_only_its_own_mistakes(words):
    questions = ModalQuestions(words, known(words), mistakes=True, verbs=frozenset({"gaan"}), kinds=(Mistake.TE, Mistake.BEFORE_OBJECT))
    assert questions(pair("Ik ga soep eten.", 1)).question == "Ik ga soep te eten."
    assert questions(pair("Ik ga soep eten.", 3)).question == "Ik ga eten soep."


def test_regular_participles_are_drilled_only_at_a1(words):
    levels = {"werken": "A1", "wonen": "A2", "eten": "A2", "betalen": "A1"}
    found = {item.infinitive: (item.level, item.rules[0], item.forms) for item in participle_group(words, levels, {}, [], known(words))}
    assert found == {
        "werken": ("A1", "regular-participles", "werken · heeft gewerkt"),
        "betalen": ("A2", "participles-without-ge", "betalen · heeft betaald"),
        "eten": ("A2", "irregular-participles", "eten · heeft gegeten"),
    }


def test_a_form_override_removes_a_form_and_fails_when_stale():
    words = build_lexicon(ENTRIES)
    apply_overrides(words, {"remove_present_forms": {"hebben": {"formal": ["hebt"]}}})
    assert words.verbs["hebben"][0].present_forms(Person.FORMAL) == ()
    with pytest.raises(StaleOverrideError):
        apply_overrides(words, {"remove_present_forms": {"hebben": {"formal": ["hebt"]}}})
