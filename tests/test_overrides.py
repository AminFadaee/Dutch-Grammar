import pytest

from dutch_grammar.deck import DeckError, origins
from dutch_grammar.lexicon import Number, StaleOverrideError, apply_overrides, build_lexicon
from helpers import ENTRIES, verb


@pytest.fixture
def words():
    return build_lexicon([*ENTRIES, verb("jagen", "nl-conj-st", ["jaag", "jaagt", "jaag", "jaagt", "jagen"], ("joeg", "joegen"), "gejaagd")])


def test_hand_overrides_add_forms_auxiliaries_and_meanings(words):
    apply_overrides(words, {
        "add_past_forms": {"jagen": {"singular": ["jaagde"], "plural": ["jaagden"]}},
        "add_participles": {"jagen": ["gejaagt"]},
        "auxiliaries": {"jagen": ["hebben"]},
        "meanings": {"jagen": "to hunt; to chase"},
        "adjectives_left_out": ["dood"],
    })
    jagen = words.verbs["jagen"][0]
    assert jagen.past_forms(Number.SINGULAR) == ("joeg", "jaagde")
    assert jagen.participles == ("gejaagd", "gejaagt")
    assert jagen.auxiliaries == ("hebben",) and not jagen.assumed_auxiliary
    assert words.meanings["jagen"] == "to hunt; to chase"
    assert "dood" in words.left_out_adjectives


def test_an_override_wiktionary_has_caught_up_with_fails(words):
    with pytest.raises(StaleOverrideError):
        apply_overrides(words, {"add_past_forms": {"jagen": {"singular": ["joeg"]}}})


def test_aliases_resolve_the_same_way_every_time_and_reject_cycles():
    assert origins({"old": "middle", "middle": "new"}) == {"new": "old"}
    with pytest.raises(DeckError):
        origins({"a": "b", "c": "b"})
    with pytest.raises(DeckError):
        origins({"a": "b", "b": "a"})


def test_a_cycle_away_from_the_start_keys_is_caught():
    with pytest.raises(DeckError):
        origins({"x": "y", "a": "b", "b": "a"})
