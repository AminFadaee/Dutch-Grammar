import pytest

from dutch_grammar.drills import demonstrative_grid, pronoun_grids, question_word_grid
from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.pronouns import (
    DemonstrativeQuestions, FormalQuestions, ObjectPronounQuestions, PossessiveQuestions, QuestionWordQuestions,
    StressedPronounQuestions, SubjectPronounQuestions,
)
from helpers import ENTRIES, noun, pair, plural_of, verb, vocabulary


def word(text: str, pos: str) -> dict:
    return {"word": text, "pos": pos, "senses": [{"glosses": [text]}]}


def pronoun(form: str, *tags: str) -> dict:
    return {"form": form, "tags": ["personal", "pronoun", *tags]}


TABLE = {
    "word": "ik", "pos": "pron", "senses": [{"glosses": ["I"]}],
    "forms": [
        pronoun("mij", "first-person", "objective", "singular", "stressed"),
        pronoun("me", "first-person", "objective", "singular", "unstressed"),
        pronoun("mijn", "first-person", "possessive", "singular", "stressed"),
        pronoun("m'n", "first-person", "possessive", "singular", "unstressed"),
        pronoun("me", "first-person", "possessive", "predicative", "reflexive"),
        pronoun("u", "formal", "objective", "second-person", "singular", "stressed"),
        pronoun("-", "formal", "objective", "second-person", "singular", "unstressed"),
        pronoun("hen", "objective", "plural", "stressed", "third-person"),
        pronoun("hun", "objective", "plural", "stressed", "third-person"),
        pronoun("ze", "objective", "plural", "third-person", "unstressed"),
    ],
}
EXTRA = [
    verb("zien", "nl-conj-st", ["zie", "ziet", "zie", "ziet", "zien"], ("zag", "zagen"), "gezien"),
    noun("fiets", "f", "fietsen"), noun("stoel", "m", "stoelen"), plural_of("stoelen", "stoel"),
    word("met", "prep"), word("groot", "adj"), TABLE,
]


@pytest.fixture(scope="module")
def words():
    return build_lexicon([*ENTRIES, *EXTRA])


def known(words):
    base = vocabulary(words)
    return type(base)(base.lemmas | {"zien"}, words)


@pytest.mark.parametrize(("make", "text", "id_", "wrong", "answer"), [
    (SubjectPronounQuestions, "Hij werkt hier.", 1, "Werkt hier.", "Hij werkt"),
    (SubjectPronounQuestions, "Toch werk ik hier.", 3, "Toch werk Ik hier.", "ik"),
    (StressedPronounQuestions, "Dit is mijn huis.", 1, "Dit is me huis.", "mijn"),
    (StressedPronounQuestions, "Ik werk met jou.", 3, "Ik werk met je.", "met jou"),
    (StressedPronounQuestions, "Ik zie je morgen.", 5, "Ik zie jij morgen.", "je"),
    (FormalQuestions, "Hebt u een hond?", 1, "Heb u een hond?", "Hebt u"),
    (FormalQuestions, "Bent u klaar?", 1, "Zijn u klaar?", "Bent u"),
    (FormalQuestions, "Is dit uw huis?", 3, "Is dit u huis?", "uw"),
    (FormalQuestions, "Ik zie u.", 5, "Ik zie U.", "u"),
    (DemonstrativeQuestions, "Dit huis is groot.", 1, "Deze huis is groot.", "Dit"),
    (QuestionWordQuestions, "Hoe laat is het?", 1, "Wat tijd is het?", "Hoe laat"),
    (QuestionWordQuestions, "Hoe heet je?", 1, "Wie heet je?", "Hoe"),
    (QuestionWordQuestions, "Welk boek lees je?", 1, "Welke boek lees je?", "Welk"),
])
def test_mistakes_follow_dutch_fluency(words, make, text, id_, wrong, answer):
    generator = make(words, known(words), mistakes=True) if make is DemonstrativeQuestions else make(words, known(words))
    question = generator(pair(text, id_))
    assert (question.question, question.accept) == (wrong, (answer,))
    assert question.problems() == []


def test_a_right_sentence_is_shown_unchanged(words):
    question = SubjectPronounQuestions(words, known(words))(pair("Hij werkt hier.", 2))
    assert (question.question, question.correct) == ("Hij werkt hier.", True)


@pytest.mark.parametrize(("make", "text", "options"), [
    (ObjectPronounQuestions, "Ik zie hem.", {"hem", "hij"}),
    (ObjectPronounQuestions, "Ik werk met haar.", {"haar", "zij"}),
    (PossessiveQuestions, "Is dit jouw fiets?", {"jouw", "jou"}),
    (DemonstrativeQuestions, "Deze stoel is groot.", {"Deze", "Dit"}),
    (DemonstrativeQuestions, "Die stoelen zijn groot.", {"Die", "Dat"}),
])
def test_choices_pair_the_form_with_its_lookalike(words, make, text, options):
    assert set(make(words, known(words))(pair(text)).options) == options


@pytest.mark.parametrize(("make", "text"), [
    (ObjectPronounQuestions, "Ik zie haar fiets."),
    (DemonstrativeQuestions, "Ik zie dat stoelen groot zijn."),
    (DemonstrativeQuestions, "Dat stoelen groot zijn."),
])
def test_possessives_and_conjunctions_are_not_asked(words, make, text):
    assert make(words, known(words))(pair(text)) is None


def test_pronoun_tables_come_from_wiktionary(words):
    objects, possessives = pronoun_grids(words)
    assert (objects.rules, possessives.rules) == (("object-pronouns",), ("possessive-pronouns",))
    assert dict(objects.cells) == {"ik": ("mij", "me"), "u": ("u",), "zij (they)": ("hen", "hun", "ze")}
    assert dict(possessives.cells) == {"ik": ("mijn",)}


def rule(details: str) -> Rule:
    return Rule("slug", "Title", "A1", "Pronouns", "2026-01-01", "CC BY-SA 4.0", "summary", details)


def test_dutch_fluency_lists_become_grids():
    words = question_word_grid(rule("## The pattern\n\n- _wie_ (who): _Wie is dat?_\n- _hoeveel_ (how much, how many): x\n\n## Examples\n- _wat_ (what)"), "q")
    assert words.cells == [("who", ("wie",)), ("how much, how many", ("hoeveel",))]
    pointing = demonstrative_grid(rule("- _de stoel_, close: _deze stoel_ (this chair)\n- plural, far: _die stoelen_, _die ramen_ (those)"), "d")
    assert pointing.cells == [("de stoel, close", ("deze",)), ("stoelen, far", ("die",)), ("ramen, far", ("die",))]
    assert pointing.spoken == "deze stoel. die stoelen. die ramen."
