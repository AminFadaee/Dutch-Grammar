import pytest

from dutch_grammar.drills import calendar_grids, clock_questions, number_grids
from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.numbers import CLOCK_PHRASE, ClockTime, NumberWords, dutch_times, english_number, parse_clock
from dutch_grammar.small_words import ClockQuestions, NumberQuestions, TimePrepositionQuestions, fixed_prepositions
from helpers import ENTRIES, noun, pair, vocabulary


def number(word: str, gloss: str, pos: str = "num") -> dict:
    return {"word": word, "pos": pos, "senses": [{"glosses": [gloss]}]}


def day(word: str, gloss: str) -> dict:
    return {**noun(word, "m", f"{word}en"), "senses": [{"glosses": [gloss]}]}


EXTRA = [
    number("een", "one"), number("twee", "two"), number("drie", "three"), number("twintig", "twenty"),
    number("eerste", "first", "adj"), number("tweede", "second, number two", "adj"), number("twintigste", "twentieth", "adj"),
    number("eenentwintig", "twenty-one"),
    *(day(word, gloss) for word, gloss in [
        ("maandag", "Monday"), ("dinsdag", "Tuesday"), ("woensdag", "Wednesday"), ("donderdag", "Thursday"),
        ("vrijdag", "Friday"), ("zaterdag", "Saturday"), ("zondag", "Sunday"), ("mei", "May (month)"), ("april", "the month of April"),
    ]),
    noun("school", "f", "scholen"),
]


@pytest.fixture(scope="module")
def words():
    return build_lexicon([*ENTRIES, *EXTRA])


@pytest.mark.parametrize(("gloss", "found"), [
    ("twenty-one", (21, False)), ("eighty-two", (82, False)), ("second, number two", (2, True)),
    ("twenty-first", (21, True)), ("hundredth", (100, True)), ("energetic", None),
])
def test_english_glosses_give_the_number(gloss, found):
    assert english_number(gloss) == found


def test_compound_numbers_follow_the_rule_and_agree_with_wiktionary(words):
    numbers = NumberWords(words.numbers)
    assert [numbers.cardinal(value) for value in (21, 22, 23)] == ["eenentwintig", "tweeëntwintig", "drieëntwintig"]
    assert numbers.ordinal(22) == "tweeëntwintigste"
    assert numbers.conflicts == []


@pytest.mark.parametrize(("time", "readings"), [
    (ClockTime(2, 30), ("half drie",)),
    (ClockTime(3, 40), ("tien over half vier", "twintig voor vier")),
    (ClockTime(3, 20), ("tien voor half vier", "twintig over drie")),
    (ClockTime(1, 0), ("een uur", "één uur")),
    (ClockTime(12, 35), ("vijf over half een", "vijf over half één")),
])
def test_clock_times_are_said_from_the_coming_hour(time, readings):
    assert dutch_times(time) == readings
    assert parse_clock(CLOCK_PHRASE.match(readings[0])) == time


def test_the_clock_drill_has_one_time_per_shape():
    minutes = [question.facts["pattern"] for question in clock_questions()]
    assert len(minutes) == len(set(minutes)) == 12
    assert all(question.problems() == [] for question in clock_questions())


def test_a_real_clock_time_is_asked_from_digits(words):
    question = ClockQuestions(words, vocabulary(words))(pair("De school begint om half negen."))
    assert question.question == "De school begint om 8:30."
    assert question.accept == ("half negen",)


def test_a_written_number_is_asked_from_digits(words):
    question = NumberQuestions(words, vocabulary(words))(pair("Ik ben eenentwintig jaar."))
    assert question.question == "Ik ben 21 jaar."


@pytest.mark.parametrize(("text", "kind"), [
    ("De les begint om acht uur.", "om, clock time"),
    ("Ik kom op 23 mei.", "op, day or date"),
    ("Ik werk op maandag.", "op, day or date"),
    ("Het regent in mei.", "in, month, season or year"),
])
def test_time_prepositions_are_sorted_by_what_follows(words, text, kind):
    assert TimePrepositionQuestions(words, vocabulary(words))(pair(text)).facts["pattern"] == kind


def test_a_date_mistake_keeps_the_number(words):
    question = TimePrepositionQuestions(words, vocabulary(words), mistakes=True)(pair("Ik kom op 23 mei.", 1))
    assert question.question == "Ik kom in 23 mei."


def test_only_nouns_with_one_dominant_preposition_are_fixed(words):
    sentences = [pair("Ik ben op school.", index) for index in range(9)] + [pair("Ik ben in school.", 99)]
    assert fixed_prepositions(sentences, words) == {"school": "op"}
    assert fixed_prepositions(sentences[:8] + [pair("Ik ben in school.", 98), pair("Ik ben in school.", 97)], words) == {}


def test_number_and_calendar_grids(words):
    grids = {grid.key: grid for grid in number_grids(NumberWords(words.numbers), "numbers")}
    assert dict(grids["numbers/cardinals/20–29"].cells)["22"] == ("tweeëntwintig",)
    days, months = calendar_grids(words, "days-months-dates")
    assert [forms[0] for _, forms in days.cells] == ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]
    assert ("May", ("mei",)) in months.cells and ("April", ("april",)) in months.cells
