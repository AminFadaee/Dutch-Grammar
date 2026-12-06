import pytest

from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.given import Given, given_for
from dutch_grammar.markdown import Points, pattern_items, to_html
from dutch_grammar.points import Point, PointsError, RulePoints, Task, TranslationTask
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Sentence
from dutch_grammar.lexicon import build_lexicon
from helpers import lexicon, verb

DETAILS = (
    "## The pattern\n\n> After a single final vowel, the _-s_ becomes _'s_.\n\n"
    "- With _'s_: _de auto_, _auto's_.\n- No apostrophe after a vowel combination: _cadeaus_.\n\n"
    "## Watch out\n\n- Not: _autos_."
)
RULE = Rule("plural-s", "Plurals with -s", "A1", "Nouns", "2026-01-01", "CC BY-SA 4.0", "summary", DETAILS)


def test_pattern_items_are_the_quote_and_bullets_of_the_first_section():
    assert pattern_items(DETAILS) == [
        "After a single final vowel, the _-s_ becomes _'s_.", "With _'s_: _de auto_, _auto's_.",
        "No apostrophe after a vowel combination: _cadeaus_.",
    ]


def test_only_pattern_items_are_numbered_and_the_applied_one_is_marked():
    found = to_html(DETAILS, Points(2))
    assert found.count("data-point") == 3
    assert '<li data-point="2" class="applied">No apostrophe' in found
    assert "<li>Not: <i>autos</i>.</li>" in found


def task() -> Task:
    return Task("plurals-s", RULE, {"apostrophe": [{"question": "drie autos", "marked": "autos", "answer": "auto's"}]})


QUESTION = "Which plurals in -s never take an apostrophe?"


def test_a_card_asks_a_question_and_marks_its_answer_in_the_exact_item():
    result = {
        "cards": [{"item": 2, "key": "vowel-combination", "question": QUESTION,
                   "answer": "No apostrophe after a {{a::vowel combination}}: _cadeaus_."}],
        "patterns": [{"pattern": "apostrophe", "item": 1}],
    }
    points = task().accepted(result, "")
    assert (points.points[0].question, points.item_for("apostrophe")) == (QUESTION, 1)
    result["cards"][0]["answer"] = "No {{a::apostrophe}} after vowels: _cadeaus_."
    with pytest.raises(PointsError, match="instead of copying it exactly"):
        task().accepted(result, "")
    result["cards"][0].update(answer="No apostrophe after a {{a::vowel combination}}: _cadeaus_.", question="Vowel combinations")
    with pytest.raises(PointsError, match="question ending in a question mark"):
        task().accepted(result, "")


def test_every_question_pattern_needs_an_answer():
    with pytest.raises(PointsError, match="pattern apostrophe is missing"):
        task().accepted({"cards": [], "patterns": []}, "")


def test_the_article_comes_from_wiktionary():
    found = Question(Sentence(1, "Dit huis.", "a"), Sentence(2, "t", "b"), "Deze huis.", (0, 4), ("Dit",), "huis")
    assert given_for(Given.ARTICLE, found, lexicon()) == ("Noun", "het huis")


def translation_task() -> TranslationTask:
    english = RulePoints("s", "i", (Point("vowel-combination", 1, "When does _cadeaus_ take no apostrophe?", "No apostrophe after a {{a::vowel combination}}: _cadeaus_."),), {})
    return TranslationTask("plurals-s", english, ["الگو", "بعد از ترکیب دو حرف صدادار، آپاستروف نمی‌آید: _cadeaus_."])


def test_a_translated_card_keeps_the_dutch_and_marks_as_many_answers():
    card = {"key": "vowel-combination", "question": "چرا _cadeaus_ آپاستروف نمی‌گیرد؟",
            "answer": "بعد از {{a::ترکیب دو حرف صدادار}}، آپاستروف نمی‌آید: _cadeaus_."}
    assert translation_task().accepted({"cards": [card]}, "f").cards["vowel-combination"].question == card["question"]
    two = {**card, "answer": "بعد از {{a::ترکیب دو حرف صدادار}}، {{a::آپاستروف}} نمی‌آید: _cadeaus_."}
    assert translation_task().problems({"cards": [two]}) == ["card vowel-combination needs 1 marked answers, like the English card"]
    dropped = {**card, "question": "چرا آپاستروف نمی‌آید؟"}
    assert translation_task().problems({"cards": [dropped]}) == ["card vowel-combination changes or drops Dutch in its question: cadeaus"]
    assert translation_task().problems({"cards": []}) == ["card vowel-combination is missing"]


def test_the_infinitive_hint_leaves_out_a_particle_the_asked_word_lacks():
    words = build_lexicon([verb("opstaan", "nl-conj-st", ["sta op", "staat op", "staat op", "staat op", "staan op"], ("stond op", "stonden op"), "opgestaan", "op")])
    past = Question(Sentence(1, "Ik stond op.", "a"), Sentence(2, "t", "b"), "Ik sta op.", (3, 6), ("stond",), "opstaan", facts={"verb": "opstaan"})
    participle = Question(Sentence(1, "Ik ben opgestaan.", "a"), Sentence(2, "t", "b"), "Ik ben ___.", (7, 10), ("opgestaan",), "opstaan", facts={"verb": "opstaan"})
    assert given_for(Given.INFINITIVE, past, words) == ("Infinitive", "staan")
    assert given_for(Given.INFINITIVE, participle, words) == ("Infinitive", "opstaan")


def test_no_article_hint_when_the_answer_is_the_noun_itself():
    found = Question(Sentence(1, "Hij woont naast ons.", "a"), Sentence(2, "t", "b"), "Hij woont naast ___.", (16, 19), ("ons",), "ons")
    assert given_for(Given.ARTICLE, found, lexicon()) is None
