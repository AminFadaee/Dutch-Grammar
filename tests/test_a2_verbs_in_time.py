import pytest

from dutch_grammar.lexicon import Number, build_lexicon
from dutch_grammar.participles import IRREGULAR_KINDS, WITHOUT_GE_KINDS, ParticipleKind, ParticipleQuestions, participle_kind
from dutch_grammar.past import MistakeQuestions, VerbClass, past_pattern
from dutch_grammar.verbs_a2 import AuxiliaryQuestions, PerfectumQuestions
from helpers import ENTRIES, pair, verb, vocabulary


def with_auxiliary(entry: dict, auxiliary: str) -> dict:
    return {**entry, "inflection_templates": [{"name": entry["inflection_templates"][0]["name"], "args": {"aux": auxiliary}}]}


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES,
        verb("schrijven", "nl-conj-st", ["schrijf", "schrijft", "schrijf", "schrijft", "schrijven"], ("schreef", "schreven"), "geschreven"),
        verb("betalen", "nl-conj-wk", ["betaal", "betaalt", "betaal", "betaalt", "betalen"], ("betaalde", "betaalden"), "betaald"),
        verb("eindigen", "nl-conj-wk", ["eindig", "eindigt", "eindig", "eindigt", "eindigen"], ("eindigde", "eindigden"), "geëindigd"),
        with_auxiliary(verb("gaan", "nl-conj-irr", ["ga", "gaat", "ga", "gaat", "gaan"], ("ging", "gingen"), "gegaan"), "zijn"),
        verb("wachten", "nl-conj-wk", ["wacht", "wacht", "wacht", "wacht", "wachten"], ("wachtte", "wachtten"), "gewacht"),
        verb("komen", "nl-conj-st", ["kom", "komt", "kom", "komt", "komen"], ("kwam", "kwamen"), "gekomen"),
    ])


def known(words):
    base = vocabulary(words)
    return type(base)(base.lemmas | {"schrijven", "betalen", "eindigen", "gaan", "wachten", "komen"}, words)


def test_a_trema_alone_does_not_make_a_participle_irregular(words):
    assert participle_kind(words.verbs["eindigen"][0]) is ParticipleKind.REGULAR


@pytest.mark.parametrize(("kinds", "text", "wrong"), [
    (IRREGULAR_KINDS, "Ik heb een brief geschreven.", "Ik heb een brief geschrijft."),
    (WITHOUT_GE_KINDS, "Ik heb de rekening betaald.", "Ik heb de rekening gebetaald."),
])
def test_participle_mistakes_by_kind(words, kinds, text, wrong):
    assert ParticipleQuestions(words, known(words), True, frozenset(), kinds)(pair(text, 1)).question == wrong


def test_hebben_or_zijn_follows_the_verbs_only_auxiliary(words):
    question = AuxiliaryQuestions(words, known(words))(pair("Ik ben gegaan."))
    assert question.accept == ("ben",) and set(question.options) == {"ben", "heb"}
    assert AuxiliaryQuestions(words, known(words), mistakes=True)(pair("Ik ben gegaan.", 1)).question == "Ik heb gegaan."


def test_perfectum_or_imperfectum_pairs_the_participle_with_the_past(words):
    question = PerfectumQuestions(words, known(words))(pair("Ik heb gewacht.", 1))
    assert set(question.options) == {"gewacht", "wachtte"}


@pytest.mark.parametrize(("kind", "infinitive", "pattern"), [
    (VerbClass.REGULAR, "wachten", "stem ends in t or d"), (VerbClass.REGULAR, "betalen", "long vowel keeps two letters"),
    (VerbClass.IRREGULAR, "schrijven", "ij → ee"),
])
def test_simple_past_sub_cases(words, kind, infinitive, pattern):
    assert past_pattern(words.verbs[infinitive][0], kind) == pattern


def test_irregular_simple_past_mistakes_include_the_singular_for_a_plural(words):
    generator = MistakeQuestions(words, known(words), VerbClass.IRREGULAR)
    patterns = {pattern for _, pattern in generator.irregular_mistakes(words.verbs["komen"][0], "kwamen", Number.PLURAL, "pl")}
    assert {"singular for a plural", "doubled consonant", "regular ending"} <= patterns
