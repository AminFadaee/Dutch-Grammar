from dutch_grammar.questions import Question, from_dict, select, to_dict
from dutch_grammar.tatoeba import Sentence, excluded
from helpers import vocabulary


def question(text: str, question_text: str, span: tuple[int, int], accept: tuple[str, ...], group: str = "g", id_: int = 1, **extra) -> Question:
    return Question(Sentence(id_, text, "a"), Sentence(id_ + 1, "t", "b"), question_text, span, accept, group, **extra)


def test_a_question_must_round_trip_to_its_sentence():
    assert question("Ik werkte.", "Ik werk.", (3, 7), ("werkte",)).problems() == []
    assert question("Ik werkte.", "Ik werk.", (3, 7), ("liep",)).problems() == ["the answer doesn't turn the question back into the sentence"]


def test_scrambled_words_must_not_already_be_in_order():
    found = question("omdat ik moe ben", "omdat ___", (6, 9), ("ik moe ben",), words=("ik", "moe", "ben"))
    assert found.problems() == ["the words are already in an accepted order"]


def test_questions_survive_serialisation():
    original = question("Het huis.", "___ huis.", (0, 3), ("Het",), options=("de", "het"), facts={"noun": "huis"})
    assert from_dict(to_dict(original)) == original


def test_selection_takes_one_per_group_before_repeating():
    questions = [
        question("Ik werkte.", "Ik werk.", (3, 7), ("werkte",), group="werken", id_=1),
        question("Ik werkte thuis.", "Ik werk thuis.", (3, 7), ("werkte",), group="werken", id_=2),
        question("Ik liep.", "Ik loop.", (3, 7), ("liep",), group="lopen", id_=3),
    ]
    assert [item.sentence.id for item in select(questions, vocabulary(), 2)] == [1, 3]


def test_belgian_and_flagged_sentences_are_excluded():
    assert excluded({"Dutch - Belgium"})
    assert excluded({"@needs native check"})
    assert not excluded({"proverb"})


def test_selection_prefers_known_words_and_fills_up_with_the_rest():
    questions = [
        question("Ik werkte.", "Ik werk.", (3, 7), ("werkte",), group="werken", id_=1),
        question("Ik liep.", "Ik loop.", (3, 7), ("liep",), group="lopen", id_=3),
        question("Ik begreep.", "Ik begrijp.", (3, 10), ("begreep",), group="begrijpen", id_=5),
    ]
    chosen = select(questions, vocabulary(), 3, known=lambda item: item.group == "begrijpen")
    assert [item.group for item in chosen][0] == "begrijpen"
    assert len(chosen) == 3


def test_given_forms_and_heard_words_survive_serialisation():
    original = question("Ik kan.", "Ik kann.", (3, 7), ("kan",), given=("Infinitive", "kunnen"), heard="kan")
    assert from_dict(to_dict(original)) == original
