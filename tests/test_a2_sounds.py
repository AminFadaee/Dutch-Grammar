import pytest

from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.false_friends import FalseFriendQuestions, false_friend_pairs
from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.listening import r_pairs
from dutch_grammar.spelling import ApostropheQuestions, FricativeQuestions, trema_and_hyphen
from dutch_grammar.stress import stress_pattern, stress_questions, stressed_syllable
from helpers import ENTRIES, noun, pair, plural_of, verb, vocabulary


def rule(details: str) -> Rule:
    return Rule("false-friends", "False friends", "A2", "Start here", "2026-01-01", "CC BY-SA 4.0", "summary", details)


def test_false_friend_pairs_come_from_dutch_fluencys_list():
    details = "- _slim_ = clever (English slim is _slank_)\n- _het kind_ = child (kind is _aardig_)\n- _het monster_ = sample (it can also mean a monster)\n## Examples\n- _x_ = y (_z_)"
    assert false_friend_pairs(rule(details)) == [("slim", "slank"), ("kind", "aardig")]


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES,
        verb("bellen", "nl-conj-wk", ["bel", "belt", "bel", "belt", "bellen"], ("belde", "belden"), "gebeld"),
        verb("noemen", "nl-conj-wk", ["noem", "noemt", "noem", "noemt", "noemen"], ("noemde", "noemden"), "genoemd"),
        verb("reizen", "nl-conj-wk", ["reis", "reist", "reis", "reist", "reizen"], ("reisde", "reisden"), "gereisd"),
        noun("huis", "n", "huizen"), plural_of("huizen", "huis"), noun("mens", "m", "mensen"), plural_of("mensen", "mens"),
        noun("auto", "m", "auto's"), {"word": "Tom", "pos": "name", "senses": [{"glosses": ["a male given name"]}]},
        {"word": "Noor", "pos": "name", "senses": [{"glosses": ["a female given name"]}]},
        {"word": "Noors", "pos": "adj", "senses": [{"glosses": ["Norwegian"]}]},
    ])


def test_a_false_friend_keeps_the_verb_form(words):
    question = FalseFriendQuestions(words, vocabulary(words), [("bellen", "noemen")])(pair("Ze wordt Yotchan genoemd."))
    assert set(question.options) == {"genoemd", "gebeld"}


@pytest.mark.parametrize(("text", "wrong"), [
    ("De huizen zijn oud.", "De huisen zijn oud."), ("De mensen zijn oud.", "De menzen zijn oud."), ("Ik reis graag.", "Ik reiz graag."),
])
def test_v_and_z_follow_the_ending(words, text, wrong):
    assert FricativeQuestions(words, vocabulary(words), set())(pair(text, 1)).question == wrong


@pytest.mark.parametrize(("word", "wrongs"), [
    ("geïnteresseerd", {"geinteresseerd"}), ("auto-ongeluk", {"autoongeluk", "autoöngeluk"}), ("make-up", set()),
])
def test_tremas_and_hyphens(word, wrongs):
    assert {item.word for item in trema_and_hyphen(word, {"auto", "ongeluk"})} == wrongs


@pytest.mark.parametrize(("text", "wrong"), [
    ("Ik heb twee auto's.", "Ik heb twee autos."), ("Toms fiets is rood.", "Tom's fiets is rood."), ("Ik werk 's nachts.", "Ik werk s'nachts."),
])
def test_apostrophes(words, text, wrong):
    assert ApostropheQuestions(words, vocabulary(words), set())(pair(text, 1)).question == wrong


def test_r_pairs_drop_one_r():
    assert r_pairs({"kaars", "kaas", "recht", "echt", "broer", "boer"}) == [
        ("broer", "boer", "r after a consonant"), ("kaars", "kaas", "r after a vowel"), ("recht", "echt", "r at the start"),
    ]


@pytest.mark.parametrize(("ipa", "syllables", "stressed"), [
    ("/teː.ləˈfoːn/", 3, 2), ("/ˈɣraːtɪs/", 2, 0), ("/proːˈdʏkt/", 2, 1), ("/ˈʋoːrdə(n)ˌbuk/", 3, 0), ("/ˈtaːfəl/", 3, None),
])
def test_the_stressed_syllable_comes_from_the_ipa(ipa, syllables, stressed):
    assert stressed_syllable(ipa, syllables) == stressed


def test_stress_questions_write_the_stressed_syllable_in_capitals():
    lexicon = build_lexicon([{
        "word": "telefoon", "pos": "noun", "senses": [{"glosses": ["telephone"]}],
        "sounds": [{"ipa": "/teː.ləˈfoːn/"}], "hyphenations": [{"parts": ["te", "le", "foon"]}],
        "etymology_templates": [{"name": "bor", "args": {"1": "nl", "2": "fr", "3": "téléphone"}}],
    }])
    (question,) = stress_questions({"telefoon"}, lexicon)
    assert (question.accept, set(question.options), question.spoken) == (("teleFOON",), {"TElefoon", "teLEfoon", "teleFOON"}, "telefoon")
    assert question.facts["pattern"] == "French loanword"
    assert question.problems() == []


def test_stress_patterns_follow_dutch_fluency(words):
    assert stress_pattern("beginnen", ("be", "gin", "nen"), 1, words) == "unstressed prefix"
    assert stress_pattern("vriendin", ("vrien", "din"), 1, words) == "stressed ending"
    assert stress_pattern("advies", ("ad", "vies"), 1, words) is None
    assert stress_pattern("alleen", ("al", "leen"), 1, words) is None
    assert stress_pattern("leren", ("le", "ren"), 0, words) == "first syllable"


def test_only_words_borrowed_from_french_count_as_french_loanwords():
    lexicon = build_lexicon([
        {"word": "cadeau", "pos": "noun", "etymology_templates": [{"name": "bor", "args": {"1": "nl", "2": "fr"}}]},
        {"word": "fabriek", "pos": "noun", "etymology_templates": [
            {"name": "bor", "args": {"1": "nl", "2": "la"}}, {"name": "bor", "args": {"1": "nl", "2": "fr"}},
        ]},
    ])
    assert lexicon.french_loans == {"cadeau"}
    assert stress_pattern("cadeau", ("ca", "deau"), 1, lexicon) == "French loanword"


def test_a_name_plus_s_that_is_a_word_is_not_a_possessive(words):
    assert ApostropheQuestions(words, vocabulary(words), set())(pair("Ik spreek Noors heel goed.", 1)) is None
