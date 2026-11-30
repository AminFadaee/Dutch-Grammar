import json
import sqlite3
import zipfile

import pytest

from dutch_grammar.deck import FIELDS, MediaLibrary, MissingMediaError, build_deck, card_questions
from dutch_grammar.deck_rules import Prompt, StaleRuleError
from dutch_grammar.dutch_fluency import DETAIL_SECTIONS, LicenseError, Listing, front_matter, opening_paragraph, parse_index, sections, to_rule
from dutch_grammar.markdown import to_html
from dutch_grammar.questions import QuestionType, to_dict
from test_questions import question

INDEX = """# Dutch Fluency Grammar

## Verbs in time

- [The simple past of regular verbs](https://www.dutchfluency.com/grammar/simple-past-regular.md) (A2): Stem plus -te.
"""
RULE = {"slug": "simple-past-regular", "title": "The simple past of regular verbs", "level": "A2", "chapter": "Verbs in time", "updated": "2026-10-09", "license": "CC BY-SA 4.0", "summary": "Add _-te_.", "details": "## The pattern\n\n- _werken_: _werkte_"}
DECK_RULE = {"id": "simple-past-regular", "dutch_fluency": ["simple-past-regular"], "questions": [{"type": "change-form", "instruction": "Put it in the past."}]}


def test_the_index_gives_chapters_and_levels():
    assert parse_index(INDEX) == [Listing("simple-past-regular", "The simple past of regular verbs", "A2", "Verbs in time", "https://www.dutchfluency.com/grammar/simple-past-regular.md")]


def test_a_rule_without_the_open_license_fails():
    listing = parse_index(INDEX)[0]
    fields = front_matter('---\ntitle: "Quoted \\"title\\""\nlicense: CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/)\n---\n# Body')
    assert to_rule(listing, fields).title == 'Quoted "title"'
    with pytest.raises(LicenseError):
        to_rule(listing, {"license": "All rights reserved"})


def write_data(directory, deck_rules=(DECK_RULE,)):
    item = question("Ik werkte.", "Ik werk.", (3, 7), ("werkte",))
    (directory / "rules.json").write_text(json.dumps({"rules": [RULE]}))
    (directory / "deck_rules.json").write_text(json.dumps(list(deck_rules)))
    (directory / "questions.json").write_text(json.dumps({"rules": {"simple-past-regular": {"change-form": [to_dict(item)]}}}))


def notes(path):
    with zipfile.ZipFile(path) as archive:
        archive.extract("collection.anki2", path.parent)
    with sqlite3.connect(path.parent / "collection.anki2") as connection:
        return connection.execute("select guid, flds from notes").fetchall()


def test_the_deck_has_one_note_per_rule_and_type(tmp_path):
    write_data(tmp_path)
    built = build_deck(tmp_path, tmp_path / "build", tmp_path / "build" / "deck.apkg")
    [(guid, flds)] = notes(tmp_path / "build" / "deck.apkg")
    fields = dict(zip(FIELDS, flds.split("\x1f")))
    assert built.notes == 1
    assert fields["Key"] == "simple-past-regular"
    assert json.loads(fields["ChangeForm"]) == {"i": "Put it in the past.", "q": [json.loads(fields["ChangeForm"])["q"][0]]}
    assert json.loads(fields["ChangeForm"])["q"][0]["a"] == ["werkte"]
    assert fields["FindMistake"] == ""
    assert fields["Explanation"].startswith("<p>Add <i>-te</i>.</p><details><summary><span class=\"more\">More</span>")
    assert json.loads((tmp_path / "note_keys.json").read_text()) == {"current": ["simple-past-regular"], "retired": []}


def test_note_identity_survives_a_renamed_rule(tmp_path):
    write_data(tmp_path)
    build_deck(tmp_path, tmp_path / "build", tmp_path / "build" / "first.apkg")
    [(before, _)] = notes(tmp_path / "build" / "first.apkg")
    renamed = {**DECK_RULE, "id": "past-regular"}
    write_data(tmp_path, [renamed])
    questions = json.loads((tmp_path / "questions.json").read_text())
    questions["rules"] = {"past-regular": questions["rules"]["simple-past-regular"]}
    (tmp_path / "questions.json").write_text(json.dumps(questions))
    (tmp_path / "guid_aliases.json").write_text(json.dumps({"simple-past-regular": "past-regular"}))
    build_deck(tmp_path, tmp_path / "build", tmp_path / "build" / "second.apkg")
    [(after, _)] = notes(tmp_path / "build" / "second.apkg")
    assert after == before


def test_a_rule_dutch_fluency_dropped_fails_the_build(tmp_path):
    write_data(tmp_path, [{**DECK_RULE, "dutch_fluency": ["gone"]}])
    with pytest.raises(StaleRuleError):
        build_deck(tmp_path, tmp_path / "build", tmp_path / "build" / "deck.apkg")


def test_question_text_cannot_close_the_script_tag(tmp_path):
    item = question("</script>a", "</script>b", (9, 10), ("a",))
    assert "</" not in card_questions(Prompt(QuestionType.CHANGE_FORM, "Go."), [item], MediaLibrary(tmp_path, tmp_path))


def test_a_sentence_carries_its_audio_with_a_name_check_media_keeps(tmp_path):
    write_data(tmp_path)
    (tmp_path / "audio").mkdir()
    (tmp_path / "audio" / "nl-1.mp3").write_bytes(b"mp3")
    (tmp_path / "audio.json").write_text(json.dumps({"clips": {"Ik werkte.": "nl-1.mp3"}}))
    built = build_deck(tmp_path, tmp_path / "build", tmp_path / "build" / "deck.apkg")
    [(_, flds)] = notes(tmp_path / "build" / "deck.apkg")
    fields = dict(zip(FIELDS, flds.split("\x1f")))
    assert json.loads(fields["ChangeForm"])["q"][0]["au"] == "_dg-nl-1.mp3"
    assert built.silent == 0
    with zipfile.ZipFile(tmp_path / "build" / "deck.apkg") as archive:
        assert json.loads(archive.read("media")) == {"0": "_dg-nl-1.mp3"}


def test_a_listed_clip_that_is_missing_fails_the_build(tmp_path):
    write_data(tmp_path)
    (tmp_path / "audio.json").write_text(json.dumps({"clips": {"Ik werkte.": "nl-1.mp3"}}))
    with pytest.raises(MissingMediaError):
        build_deck(tmp_path, tmp_path / "build", tmp_path / "build" / "deck.apkg")


PAGE = """---
title: "Rule"
---

# Rule

The answer, _first_.
Still the answer.

## The pattern

> Keep it.

## Quick check

1. Not on the card.

## Watch out

- Not: _x_. Say: [y](https://example.com).
"""


def test_the_opening_paragraph_and_explanatory_sections_are_kept():
    assert opening_paragraph(PAGE) == "The answer, _first_. Still the answer."
    assert sections(PAGE, DETAIL_SECTIONS) == "## The pattern\n\n> Keep it.\n\n## Watch out\n\n- Not: _x_. Say: [y](https://example.com)."


def test_markdown_becomes_simple_html_without_links():
    assert to_html("## Watch out\n\n- Not: _x_ <b>. Say: [y](https://example.com).\n\n| **A** | b |\n|---|---|") == (
        "<h4>Watch out</h4><ul><li>Not: <i>x</i> &lt;b&gt;. Say: y.</li></ul><table><tr><td><b>A</b></td><td>b</td></tr></table>"
    )


def test_drill_kinds_are_distinct():
    from dutch_grammar.deck_rules import Drill
    assert len(set(Drill)) == len(Drill.__members__)
    assert Drill.SIMPLE_PAST != Drill.PARTICIPLES


def test_rotating_drill_notes_keep_their_keys(tmp_path):
    from dutch_grammar.deck import rotating_note, MediaLibrary
    from dutch_grammar.deck_rules import DeckRule
    from dutch_grammar.dutch_fluency import Rule
    item = question("Hij is moe, omdat ik ziek ben.", "Hij is moe, omdat ___.", (18, 21), ("ik ziek ben",), options=("ik ziek ben", "ik ben ziek"))
    rule = Rule(**RULE)
    deck_rule = DeckRule("subordinate-clauses", ("simple-past-regular",), ())
    key, _ = rotating_note(deck_rule, [rule], "subordinate-clauses/conjunction/omdat", "omdat", Prompt(QuestionType.CHOOSE, "Choose."), [to_dict(item)], {}, MediaLibrary(tmp_path, tmp_path))
    assert key == "subordinate-clauses/conjunction/omdat"


def test_a_form_goes_to_its_most_specific_lesson_at_its_own_level():
    from dutch_grammar.deck import Lessons
    from dutch_grammar.deck_rules import DeckRule
    from dutch_grammar.dutch_fluency import Rule

    def rule(slug, level):
        return Rule(slug, slug, level, "Verbs now", "2026-01-01", "CC BY-SA 4.0", "summary", "")

    rules = {slug: rule(slug, level) for slug, level in [("present-tense", "A1"), ("zijn-and-hebben", "A1"), ("simple-past", "A2")]}
    lessons = Lessons([DeckRule(slug, (slug,), ()) for slug in rules], rules)
    assert lessons.tags(["present-tense", "zijn-and-hebben"], "A1") == ["DG::Lesson::002_zijn-and-hebben"]
    assert lessons.tags(["present-tense"], "A1") == ["DG::Lesson::001_present-tense"]
    assert lessons.tags(["present-tense"], "A2") == []
    assert lessons.tags(["simple-past"], "A2") == ["DG::Lesson::003_simple-past"]


def test_a_rule_can_adopt_drills_of_a_lower_rule_at_its_own_level():
    from dutch_grammar.deck import Lessons
    from dutch_grammar.deck_rules import DeckRule
    from dutch_grammar.dutch_fluency import Rule

    def rule(slug, level):
        return Rule(slug, slug, level, "Verbs now", "2026-01-01", "CC BY-SA 4.0", "summary", "")

    rules = {"present-tense": rule("present-tense", "A1"), "d-t-or-dt": rule("d-t-or-dt", "A2")}
    deck_rules = [DeckRule("present-tense", ("present-tense",), ()), DeckRule("d-t-or-dt", ("d-t-or-dt",), (), adopts=("present-tense",))]
    lessons = Lessons(deck_rules, rules)
    assert lessons.tags(["present-tense"], "A2") == ["DG::Lesson::002_d-t-or-dt"]
    assert lessons.tags(["present-tense"], "A1") == ["DG::Lesson::001_present-tense"]
    assert lessons.tags(["present-tense"], "B1") == []
