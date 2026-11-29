from dutch_grammar.drills import auxiliary_forms, observed_auxiliaries
from dutch_grammar.lexicon import build_lexicon
from helpers import ENTRIES, pair


def test_an_auxiliary_wiktionary_lacks_is_read_from_the_sentences():
    words = build_lexicon(ENTRIES)
    corpus = [pair(text, id_) for id_, text in enumerate(
        ["Ik ben ziek geweest.", "Hij is thuis geweest.", "Ben je er geweest?", "We zijn daar geweest.", "Ik heb het gehad."],
    )]
    assert observed_auxiliaries(words, corpus, {"geweest": "zijn", "gehad": "hebben"}) == {"zijn": ("zijn",)}


def test_without_a_known_auxiliary_the_card_shows_only_the_participle():
    assert auxiliary_forms(("zijn",), "geweest") == "is geweest"
    assert auxiliary_forms(("hebben", "zijn"), "gevlogen") == "heeft/is gevlogen"
    assert auxiliary_forms((), "gewild") == "gewild"
