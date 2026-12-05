import pytest

from dutch_grammar.drills import alphabet_grids, letter_names, spelled, spelling_grids
from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.letters import candidates, spelled_sequences
from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.listening import LENGTH_CONTRASTS, VOWEL_CONTRASTS, listening_questions, minimal_pairs
from dutch_grammar.review import Pending, pending_clips
from dutch_grammar.spelling import (
    CapitalQuestions, SpellingQuestions, double_consonants, dropped_n, final_devoicing, g_and_ch, open_closed, schwa_endings, short_long,
    vowel_combinations,
)
from helpers import ENTRIES, noun, pair, verb, vocabulary


def wrongs(misspell, word):
    return {item.word for item in misspell(word)}


@pytest.mark.parametrize(("misspell", "word", "wrong"), [
    (short_long, "zie", "zee"), (short_long, "zoek", "zook"), (short_long, "naam", "nam"), (short_long, "kat", "kaat"),
    (open_closed, "bomen", "boomen"), (open_closed, "loop", "lop"), (open_closed, "grote", "groote"),
    (double_consonants, "zitten", "ziten"), (double_consonants, "wil", "will"), (double_consonants, "stopt", "stoppt"),
    (vowel_combinations, "mijn", "mein"), (vowel_combinations, "blauw", "blouw"), (vowel_combinations, "moe", "mu"),
    (g_and_ch, "zegt", "zecht"), (g_and_ch, "school", "skool"), (g_and_ch, "fantastisch", "fantasties"),
    (g_and_ch, "praktische", "praktiese"), (final_devoicing, "hond", "hont"), (final_devoicing, "heb", "hep"),
    (schwa_endings, "aardig", "aardug"), (schwa_endings, "moeilijk", "moeiluk"), (schwa_endings, "eigenlijk", "eigelijk"),
])
def test_each_rule_makes_dutch_fluencys_mistakes(misspell, word, wrong):
    assert wrong in wrongs(misspell, word)


@pytest.mark.parametrize(("misspell", "word", "not_wrong"), [
    (double_consonants, "zeggen", "zeggenn"), (double_consonants, "alles", "alless"), (short_long, "uw", "uuw"),
])
def test_unstressed_vowels_and_w_are_left_alone(misspell, word, not_wrong):
    assert not_wrong not in wrongs(misspell, word)


@pytest.fixture(scope="module")
def words():
    return build_lexicon([
        *ENTRIES, noun("fiets", "f", "fietsen"), {"word": "Nederlands", "pos": "adj", "senses": [{"glosses": ["Dutch"]}]},
        {"word": "T-shirt", "pos": "noun", "senses": [{"glosses": ["T-shirt"]}]},
        verb("zitten", "nl-conj-st", ["zit", "zit", "zit", "zit", "zitten"], ("zat", "zaten"), "gezeten"),
    ])


def test_a_misspelling_that_is_a_real_word_is_not_used(words):
    questions = SpellingQuestions(words, vocabulary(words), {"hont"}, final_devoicing)
    assert questions(pair("Ik heb een hond.", 1)) is None
    found = SpellingQuestions(words, vocabulary(words), set(), final_devoicing)(pair("Ik heb een hond.", 1))
    assert found.question == "Ik heb een hont."


@pytest.mark.parametrize(("text", "wrong"), [
    ("Ik spreek Nederlands.", "Ik spreek nederlands."), ("Ik heb een fiets.", "Ik heb een Fiets."), ("Ik woon in IJsland.", "Ik woon in Ijsland."),
])
def test_capitals_follow_the_rule(words, text, wrong):
    assert CapitalQuestions(words, vocabulary(words), set())(pair(text, 1)).question == wrong


def test_a_capital_from_a_letter_is_not_a_name(words):
    assert CapitalQuestions(words, vocabulary(words), set())(pair("Mijn T-shirt is rood.", 1)) is None


def test_minimal_pairs_need_both_words_and_skip_a_final_schwa():
    found = minimal_pairs({"man", "maan", "zon", "zoon", "me", "mee", "zout", "zoet", "kat"}, LENGTH_CONTRASTS)
    assert {(first, second) for first, second, _ in found} == {("man", "maan"), ("zon", "zoon")}
    assert [(first, second) for first, second, _ in minimal_pairs({"zout", "zoet"}, VOWEL_CONTRASTS)] == [("zout", "zoet")]


def test_each_word_of_a_pair_is_heard_once(words):
    lexicon = build_lexicon([
        {"word": "man", "pos": "noun", "senses": [{"glosses": ["man"]}]}, {"word": "maan", "pos": "noun", "senses": [{"glosses": ["moon"]}]},
    ])
    questions = listening_questions([("man", "maan", "a/aa")], lexicon)
    assert [(question.accept, set(question.options), question.translation.text) for question in questions] == [
        (("man",), {"man", "maan"}, "man"), (("maan",), {"man", "maan"}, "moon"),
    ]
    assert all(question.problems() == [] for question in questions)


ALPHABET = Rule(
    "alphabet", "The Dutch alphabet", "A1", "Sounds and spelling", "2026-01-01", "CC BY-SA 4.0", "summary",
    "- The y is called _ij_ in the alphabet. When spelling, people usually say _Griekse ij_. You may also hear _ypsilon_.\n"
    "- On the phone, _lange ij_ means i plus j and _korte ei_ means e plus i.\n"
    "The whole alphabet, out loud: _aa, bee, cee, dee, ee, ef, gee, haa, ie, jee, kaa, el, em, en, oo, pee, kuu, er, es, tee, uu, vee, wee, iks, ij, zet_.",
)


def test_letter_names_come_from_dutch_fluency():
    names = letter_names(ALPHABET)
    assert (names["g"], names["j"], names["z"]) == (("gee",), ("jee",), ("zet",))
    assert names["y"] == ("ij", "Griekse ij", "ypsilon")
    assert names["ij"] == ("lange ij", "ij")
    assert [grid.title for grid in alphabet_grids(ALPHABET, "alphabet")] == ["A–G", "H–N", "O–U", "V–Z"]


def test_names_are_spelled_with_ij_as_one_letter():
    assert spelled("Lodewijk") == ("l", "o", "d", "e", "w", "ij", "k")


def test_spelling_grids_pick_real_names_with_surprising_letters():
    lexicon = build_lexicon([
        {"word": name, "pos": "name", "senses": [{"glosses": ["a male given name"]}]} for name in ("Gijs", "Tom", "Toon")
    ] + [{"word": "toon", "pos": "noun", "senses": [{"glosses": ["tone"]}]}])
    sentences = [pair("Ik ben Gijs.", 1), pair("Ik ben Tom.", 3), pair("Ik ben Toon.", 5), pair("Gijs komt.", 7)]
    names, postcodes = spelling_grids(ALPHABET, "alphabet", lexicon, sentences)
    assert [entry.title for entry in names.sets] == ["Gijs"]
    assert dict(names.sets[0].cells) == {"G": ("gee",), "IJ": ("lange ij", "ij"), "S": ("es",)}
    codes = [entry.title for entry in postcodes.sets]
    assert len(codes) == len(set(codes)) == 30
    assert all(code[-2:] not in {"SS", "SD", "SA"} and not set(code[-2:]) & set("FIOQUY") for code in codes)


def test_letter_overrides_replace_the_default_recording():
    assert candidates("g", {}) == ["Nl-g.ogg", "Nl-G.ogg"]
    assert candidates("s", {"s": {"file": "Nl-es.ogg"}}) == ["Nl-es.ogg"]


def test_every_grid_and_set_is_spelled():
    drills = {"alphabet": {"alphabet": [{"letters": ["a", "b"]}], "spelling": [{"sets": [{"letters": ["g", "ij", "s"]}]}]}}
    assert spelled_sequences(drills) == [("a", "b"), ("g", "ij", "s")]


def test_only_listening_clips_are_reviewed():
    questions = {"sounds": {"find-mistake": [{"sentence": {"text": "Ik zie je."}}], "listen": [{"sentence": {"text": "zon"}}, {"sentence": {"text": "zoon"}}]}}
    clips = {"Ik zie je.": "a.mp3", "zon": "b.mp3", "zoon": "c.mp3"}
    assert pending_clips(questions, [("sounds", "listen")], clips, set()) == [Pending("sounds", "listen", "zon", "b.mp3"), Pending("sounds", "listen", "zoon", "c.mp3")]
    assert pending_clips(questions, [("sounds", "listen")], clips, {"b.mp3"}) == [Pending("sounds", "listen", "zoon", "c.mp3")]


def test_a_spelling_mistake_comes_with_the_form_that_shows_the_rule(words):
    found = SpellingQuestions(words, vocabulary(words), set(), double_consonants)(pair("Wij zitten hier.", 1))
    assert (found.question, found.given) == ("Wij ziten hier.", ("ik form", "zit"))
    found = SpellingQuestions(words, vocabulary(words), set(), final_devoicing)(pair("Ik heb een hond.", 2))
    assert (found.question, found.given, found.facts["mistake"]) == ("Ik heb een hond.", ("Plural", "honden"), "hont")


def test_a_doubling_mistake_without_a_form_that_shows_it_is_left_out(words):
    assert SpellingQuestions(words, vocabulary(words), set(), double_consonants)(pair("Wij kunnen het.", 1)) is None


def test_a_one_syllable_word_has_no_en_ending_to_drop():
    assert dropped_n("ben") == [] and [item.word for item in dropped_n("lopen")] == ["lope"]
