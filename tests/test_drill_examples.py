from dataclasses import replace

import pytest

from dutch_grammar.drills import (
    FormDrill,
    WrittenExampleError,
    auxiliary_forms,
    drill_auxiliaries,
    observed_auxiliaries,
    with_written,
    written_example,
)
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


def drill(infinitive: str, form: str, forms: str) -> FormDrill:
    return FormDrill(infinitive, "", form, forms, "A2", 0, False, (), None)


def test_a_written_example_must_show_the_drilled_form():
    entry = {"sentence": "Ik heb hem nooit gemogen.", "translation": "I never liked him.", "highlight": "gemogen"}
    example = written_example("participles", drill("mogen", "gemogen", "mogen · heeft gemogen"), entry)
    assert example.written and entry["sentence"][slice(*example.span)] == "gemogen"
    with pytest.raises(WrittenExampleError):
        written_example("participles", drill("mogen", "gemogen", "mogen · heeft gemogen"), {**entry, "highlight": "heb"})


def test_a_written_separable_example_must_split_the_verb():
    separable = drill("thuiskomen", "thuiskomen", "ik kom … thuis · omdat ik thuiskom · thuisgekomen")
    entry = {"sentence": "Ik kom morgen thuis.", "translation": "I'm coming home tomorrow.", "highlight": "kom morgen thuis"}
    assert written_example("separable", separable, entry).span == (3, 19)
    with pytest.raises(WrittenExampleError):
        written_example("separable", separable, {**entry, "sentence": "Wil je thuiskomen?", "highlight": "thuiskomen"})


def test_a_written_example_only_fills_a_gap():
    found = drill("mogen", "gemogen", "mogen · heeft gemogen")
    entry = {"sentence": "Ik heb hem nooit gemogen.", "translation": "I never liked him.", "highlight": "gemogen"}
    (filled,) = with_written("participles", [found], {"participles": {"mogen": entry}})
    assert filled.example.written
    tatoeba = replace(filled, example=replace(filled.example, written=False))
    assert with_written("participles", [tatoeba], {"participles": {"mogen": entry}}) == [tatoeba]


def test_an_assumed_auxiliary_the_sentences_contradict_is_left_off():
    from dutch_grammar.lexicon import Verb

    def verb(auxiliaries, assumed):
        return Verb("vallen", "nl-conj-st", None, {}, {}, "gevallen", auxiliaries=auxiliaries, assumed_auxiliary=assumed)

    assert drill_auxiliaries(verb(("hebben",), True), ("zijn",)) == ()
    assert drill_auxiliaries(verb(("hebben",), False), ("zijn",)) == ("hebben",)
    assert drill_auxiliaries(verb(("hebben",), True), None) == ("hebben",)
    assert drill_auxiliaries(verb((), True), ("zijn",)) == ("zijn",)
