import pytest

from dutch_grammar.drills import conjugation_cells, conjugations
from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.present import (
    ImperativeQuestions, IrregularPresentQuestions, JijQuestions, PresentTenseQuestions, StemQuestions, jij_forms, stem_candidates,
)
from dutch_grammar.verb_order import ModalQuestions, SeparableQuestions
from helpers import ENTRIES, noun, pair, verb, vocabulary

EXTRA = [
    verb("zitten", "nl-conj-st", ["zit", "zit", "zit", "zit", "zitten"], ("zat", "zaten"), "gezeten"),
    verb("reizen", "nl-conj-wk", ["reis", "reist", "reis", "reist", "reizen"], ("reisde", "reisden"), "gereisd"),
    verb("vinden", "nl-conj-st", ["vind", "vindt", "vind", "vindt", "vinden"], ("vond", "vonden"), "gevonden"),
    verb("fietsen", "nl-conj-wk", ["fiets", "fietst", "fiets", "fietst", "fietsen"], ("fietste", "fietsten"), "gefietst"),
    verb("wandelen", "nl-conj-wk", ["wandel", "wandelt", "wandel", "wandelt", "wandelen"], ("wandelde", "wandelden"), "gewandeld"),
    verb("opbellen", "nl-conj-wk", ["bel", "belt", "bel", "belt", "bellen"], ("belde", "belden"), "opgebeld", particle="op"),
    verb("staan", "nl-conj-st", ["sta", "staat", "sta", "staat", "staan"], ("stond", "stonden"), "gestaan"),
    verb("doen", "nl-conj-st", ["doe", "doet", "doe", "doet", "doen"], ("deed", "deden"), "gedaan"),
    verb("slaan", "nl-conj-st", ["sla", "slaat", "sla", "slaat", "slaan"], ("sloeg", "sloegen"), "geslagen"),
    {**verb("komen", "nl-conj-st", ["kom", "komt", "kom", "komt", "komen"], ("kwam", "kwamen"), "gekomen")},
    noun("broer", "m", "broers"),
]


@pytest.fixture(scope="module")
def words():
    entries = [*ENTRIES, *EXTRA]
    for entry in entries:
        if entry["word"] in ("werken", "lopen", "komen", "fietsen", "zijn"):
            entry["forms"].append({"form": entry["forms"][1]["form"] if entry["word"] != "zijn" else "wees", "tags": ["imperative", "present", "singular"]})
    return build_lexicon(entries)


def known(words):
    base = vocabulary(words)
    return type(base)(base.lemmas | {"zitten", "reizen", "vinden", "fietsen", "wandelen", "opbellen", "komen"}, words)


@pytest.mark.parametrize(("infinitive", "stems"), [
    ("werken", {"werk": "no repair"}),
    ("lopen", {"loop": "long vowel", "lop": "no repair"}),
    ("zitten", {"zit": "double consonant"}),
    ("reizen", {"reis": "v or z"}),
    ("leven", {"leef": "v or z", "lef": "v or z"}),
    ("wandelen", {"wandeel": "long vowel", "wandel": "no repair"}),
])
def test_the_stem_rule_allows_the_vowel_to_be_doubled_or_not(infinitive, stems):
    assert stem_candidates(infinitive) == stems


def test_jij_takes_the_bare_form_only_where_hij_has_no_t(words):
    assert jij_forms(words.verbs["kunnen"][0]) == ("kunt", "kan")
    assert jij_forms(words.verbs["werken"][0]) == ("werkt",)


@pytest.mark.parametrize(("text", "question"), [
    ("Ik zit thuis.", "Ik zitten thuis."),
    ("Morgen fiets ik.", "Morgen fietsen ik."),
])
def test_the_stem_is_asked_after_ik(words, text, question):
    assert StemQuestions(words, known(words), mistakes=False)(pair(text)).question == question


def test_a_stem_mistake_leaves_out_the_spelling_repair(words):
    assert StemQuestions(words, known(words), mistakes=True)(pair("Ik reis veel.", 1)).question == "Ik reiz veel."


@pytest.mark.parametrize(("text", "question"), [
    ("Hij vindt het goed.", "Hij vinden het goed."),
    ("Mijn broer fietst graag.", "Mijn broer fietsen graag."),
])
def test_the_present_is_asked_from_the_infinitive(words, text, question):
    assert PresentTenseQuestions(words, known(words), mistakes=False)(pair(text)).question == question


@pytest.mark.parametrize("text", ["Fiets thuis.", "Ik fiets graag.", "Fiets je graag?", "Hij heeft gefietst."])
def test_the_present_tense_leaves_commands_ik_and_inversion_to_other_rules(words, text):
    assert PresentTenseQuestions(words, known(words), mistakes=False)(pair(text)) is None


def test_a_plural_mistake_needs_an_unambiguous_plural_subject(words):
    questions = PresentTenseQuestions(words, known(words), mistakes=True)
    assert questions(pair("Wij fietsen graag.", 1)).question == "Wij fietst graag."
    assert questions(pair("Ze fietsen graag.", 1)) is None


@pytest.mark.parametrize(("text", "options", "pattern"), [
    ("Werk jij morgen?", ("Werk", "Werkt"), "jij after the verb"),
    ("Morgen werkt hij thuis.", ("werk", "werkt"), "other subject"),
    ("Werkt je broer thuis?", ("Werk", "Werkt"), "je meaning your"),
])
def test_jij_inversion_offers_the_form_with_and_without_t(words, text, options, pattern):
    question = JijQuestions(words, known(words))(pair(text))
    assert (question.options, question.facts["pattern"]) == (options, pattern)
    assert question.problems() == []


def test_jij_inversion_skips_a_subject_before_the_verb(words):
    assert JijQuestions(words, known(words))(pair("Hij werkt het hele jaar.")) is None


def test_both_jij_forms_of_kunnen_are_accepted(words):
    question = IrregularPresentQuestions(words, known(words), frozenset({"kunnen"}), mistakes=False)(pair("Jij kunt zwemmen."))
    assert question.question == "Jij kunnen zwemmen."
    assert question.accept == ("kunt", "kan")


def test_an_irregular_mistake_is_another_form_of_the_verb(words):
    question = IrregularPresentQuestions(words, known(words), frozenset({"hebben"}), mistakes=True)(pair("Hij heeft een broer.", 1))
    assert question.question in ("Hij heb een broer.", "Hij hebt een broer.")


@pytest.mark.parametrize(("text", "question", "accept"), [
    ("Werk niet te hard!", "Werken niet te hard!", ("Werk",)),
    ("Wees stil!", "Zijn stil!", ("Wees",)),
])
def test_a_command_is_asked_from_the_infinitive(words, text, question, accept):
    found = ImperativeQuestions(words, known(words), mistakes=False)(pair(text))
    assert (found.question, found.accept) == (question, accept)


def test_a_question_is_not_a_command(words):
    assert ImperativeQuestions(words, known(words), mistakes=False)(pair("Werk je thuis?")) is None


def test_modal_words_are_shuffled_after_the_subject(words):
    question = ModalQuestions(words, known(words), mistakes=False)(pair("Ik kan thuis werken."))
    assert question.question == "Ik ___."
    assert sorted(question.words) == ["kan", "thuis", "werken"]
    assert question.problems() == []


def test_a_modal_mistake_adds_te(words):
    assert ModalQuestions(words, known(words), mistakes=True)(pair("Ik kan thuis werken.", 1)).question == "Ik kan thuis te werken."


def test_a_separable_verb_splits_in_a_main_clause(words):
    question = SeparableQuestions(words, known(words), mistakes=False)(pair("Ik bel Tom op."))
    assert question.accept == ("bel Tom op",)
    mistake = SeparableQuestions(words, known(words), mistakes=True)(pair("Ik bel Tom op.", 1))
    assert mistake.question == "Ik opbel Tom."


def test_conjugation_covers_a1_and_irregular_verbs_only(words):
    levels = {"werken": "A1", "fietsen": "A2", "kunnen": "A2", "komen": "B1", "opbellen": "A1"}
    found = conjugations(words, levels, {}, "present-tense")
    assert [(item.infinitive, item.level) for item in found] == [("werken", "A1"), ("kunnen", "A2")]
    assert dict(conjugation_cells(words.verbs["kunnen"][0]))["jij"] == ("kunt", "kan")
    assert found[1].rules == ("present-tense", "irregular-present", "modal-verbs")


def test_a_quoted_question_is_not_a_command(words):
    assert ImperativeQuestions(words, known(words), mistakes=False)(pair('"Wees stil?" "Ja."')) is None


def test_ze_can_be_plural_so_its_form_is_not_asked(words):
    assert PresentTenseQuestions(words, known(words), mistakes=False)(pair("Ze vindt het leuk.")) is None

