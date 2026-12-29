import pytest

from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.verbs_b1 import (
    FixedPrepositionQuestions,
    OmTeQuestions,
    TeInfinitiveQuestions,
    ToenTenseQuestions,
    WordenQuestions,
    ZouQuestions,
    ZullenQuestions,
    fixed_pairs,
    te_verbs,
)
from helpers import ENTRIES, pair, verb, vocabulary

TE_RULE = Rule(
    "infinitive-with-te", "Infinitives with te", "B1", "Verbs in time", "d", "l", "s",
    "## The pattern\n\n- With _te_: _proberen_ (try), _beginnen_ (start).\n- _Zitten_, _staan_ + _te_ shows an action in progress: _Ik sta te koken._\n",
)
PREPOSITION_RULE = Rule(
    "verbs-with-prepositions", "Verbs with a fixed preposition", "B1", "Verbs in time", "d", "l", "s",
    "## The pattern\n\n- Different from English: _wachten op_ (wait for), _denken aan_ (think of, remember).\n\n## Examples\n\n| _praten over_ (talk) |",
)


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES,
        verb("zullen", "nl-conj-irr", ["zal", "zult", "zal", "zal", "zullen"], ("zou", "zouden"), "gezuld"),
        verb("worden", "nl-conj-st", ["word", "wordt", "word", "wordt", "worden"], ("werd", "werden"), "geworden"),
        verb("krijgen", "nl-conj-st", ["krijg", "krijgt", "krijg", "krijgt", "krijgen"], ("kreeg", "kregen"), "gekregen"),
        verb("helpen", "nl-conj-st", ["help", "helpt", "help", "helpt", "helpen"], ("hielp", "hielpen"), "geholpen"),
        verb("proberen", "nl-conj-wk", ["probeer", "probeert", "probeer", "probeert", "proberen"], ("probeerde", "probeerden"), "geprobeerd"),
        verb("slapen", "nl-conj-st", ["slaap", "slaapt", "slaap", "slaapt", "slapen"], ("sliep", "sliepen"), "geslapen"),
        verb("kopen", "nl-conj-irr", ["koop", "koopt", "koop", "koopt", "kopen"], ("kocht", "kochten"), "gekocht"),
        verb("wachten", "nl-conj-wk", ["wacht", "wacht", "wacht", "wacht", "wachten"], ("wachtte", "wachtten"), "gewacht"),
        verb("wonen", "nl-conj-wk", ["woon", "woont", "woon", "woont", "wonen"], ("woonde", "woonden"), "gewoond"),
        {"word": "moe", "pos": "adj", "senses": [{"glosses": ["tired"]}]},
        {"word": "melk", "pos": "noun", "senses": [{"glosses": ["milk"]}], "head_templates": [{"name": "nl-noun", "args": {"1": "f"}}]},
        {"word": "graag", "pos": "adv", "senses": [{"glosses": ["gladly"]}]},
        {"word": "hard", "pos": "adv", "senses": [{"glosses": ["hard"]}]},
    ])


def known(words):
    base = vocabulary(words)
    return type(base)(base.lemmas | {"zullen", "worden", "helpen", "proberen", "slapen", "kopen", "wachten", "wonen"}, words)


def test_rule_lists_come_from_dutch_fluency():
    assert te_verbs(TE_RULE) == ({"proberen", "beginnen"}, {"zitten", "staan"})
    assert [(item.head, item.preposition) for item in fixed_pairs(PREPOSITION_RULE)] == [("wachten", "op"), ("denken", "aan")]
    assert fixed_pairs(PREPOSITION_RULE)[1].english.search("i often remember it")


def test_toen_with_a_perfect_is_the_mistake(words):
    corpus = [pair("Ik heb daar gewoond.", id_) for id_ in range(10, 15)]
    question = ToenTenseQuestions(words, known(words), corpus, mistakes=True)(pair("Toen ik daar woonde, werkte ik veel.", 1))
    assert question.question == "Toen ik daar heb gewoond, werkte ik veel." and question.accept == ("woonde",)


def test_zullen_mistakes(words):
    make = ZullenQuestions(words, known(words), mistakes=True)
    assert make(pair("Ik zal je helpen.", 1)).question in {"Ik zul je helpen.", "Ik word je helpen.", "Ik zal helpen je."}


def test_zou_follows_its_subject(words):
    question = ZouQuestions(words, known(words), "choose")(pair("Ik zou graag melk kopen."))
    assert question.accept == ("zou",) and set(question.options) == {"zou", "zouden"}
    assert ZouQuestions(words, known(words), "choose")(pair("Hij zou het kopen.")) is None


def test_zou_puts_the_infinitive_last(words):
    question = ZouQuestions(words, known(words), "order")(pair("Ik zou graag de melk kopen."))
    assert question.question == "Ik zou graag ___." and question.accept == ("de melk kopen",)


def test_te_after_proberen_and_none_after_a_modal(words):
    make = TeInfinitiveQuestions(words, known(words), TE_RULE)
    question = make(pair("Ik probeer te slapen."))
    assert question.accept == ("te slapen",) and set(question.options) == {"te slapen", "slapen"}
    question = make(pair("Ik kan slapen."))
    assert question.accept == ("slapen",) and set(question.options) == {"slapen", "te slapen"}


def test_te_mistakes(words):
    question = TeInfinitiveQuestions(words, known(words), TE_RULE, mistakes=True)(pair("Ik probeer melk te kopen.", 1))
    assert question.question in {"Ik probeer melk kopen.", "Ik probeer te kopen melk."}


def test_om_te_keeps_the_object_inside(words):
    question = OmTeQuestions(words, known(words), mistakes=True)(pair("Ik werk hard om melk te kopen.", 1))
    assert question.question in {"Ik werk hard voor melk te kopen.", "Ik werk hard om te kopen melk."}
    question = OmTeQuestions(words, known(words))(pair("Ik werk hard om melk te kopen."))
    assert question.question == "Ik werk hard om ___." and question.accept == ("melk te kopen",)


def test_worden_mistakes(words):
    make = WordenQuestions(words, known(words), mistakes=True)
    assert make(pair("Ik werd moe.", 1)).question in {"Ik werdt moe.", "Ik kreeg moe."}


def test_worden_or_zijn_follows_the_translation(words):
    item = pair("Ik word moe.")
    item = type(item)(item.dutch, type(item.translation)(2, "I'm getting tired.", "translator"))
    question = WordenQuestions(words, known(words))(item)
    assert question.accept == ("word",) and set(question.options) == {"word", "ben"}


def test_fixed_preposition_distractors_never_follow_the_verb(words):
    item = pair("Ik wacht op de bus.", 7)
    item = type(item)(item.dutch, type(item.translation)(8, "I'm waiting for the bus.", "translator"))
    question = FixedPrepositionQuestions(words, known(words), fixed_pairs(PREPOSITION_RULE), [pair("Ik wacht op de trein.", 5)])(item)
    assert question.accept == ("op",) and set(question.options) == {"op", "aan"}
    assert FixedPrepositionQuestions(words, known(words), fixed_pairs(PREPOSITION_RULE), [pair("Ik wacht aan de deur.", 6)])(item) is None
