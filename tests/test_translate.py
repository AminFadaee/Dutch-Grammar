from dutch_grammar.deck import explanation, rule_source
from dutch_grammar.dutch_fluency import Rule
import json

from dutch_grammar.translate import Language, Localization, Translation, export_tasks, fingerprint, import_results, problems, read_translations

RULE = Rule("al-nog-pas", "Al, nog, pas", "A2", "Small words", "2026-01-01", "CC BY-SA 4.0",
            "_Al_ means already, see [this](https://example.com).", "## The pattern\n\n- _al_: already\n- _nog_: still")
FARSI = Language("fa", "Persian (Farsi)")


def test_the_dutch_and_the_structure_must_survive_translation():
    assert problems(RULE.details, "## الگو\n\n- _al_: هنوز\n- _nog_: هنوز") == []
    assert problems(RULE.details, "## الگو\n\n- _all_: هنوز\n- _nog_: هنوز") == ["Dutch changed or missing: al"]
    assert problems(RULE.details, "## الگو\n\n- _al_: هنوز، _nog_: هنوز")[0].startswith("structure")


def test_a_current_translation_replaces_the_english_right_to_left():
    translated = Localization(FARSI, {RULE.slug: Translation(fingerprint(RULE), "", "_Al_ یعنی قبلاً.", "## الگو\n\n- _al_: x\n- _nog_: y")})
    html = explanation([RULE], translated)
    assert html.startswith('<div class="translated" lang="fa" dir="rtl"><p><i>Al</i> یعنی')
    assert "translated by Claude" in rule_source([RULE], translated)


def test_a_stale_translation_falls_back_to_english():
    stale = Localization(FARSI, {RULE.slug: Translation("0" * 16, "", "قدیمی", "")})
    assert explanation([RULE], stale) == explanation([RULE])
    assert "translated" not in rule_source([RULE], stale)


def test_exported_tasks_come_back_checked(tmp_path):
    tasks = tmp_path / "tasks"
    assert export_tasks(tmp_path, FARSI, [RULE], tasks) == 1
    assert json.loads((tasks / "al-nog-pas.task.json").read_text())["summary"] == "_Al_ means already, see this."
    (tasks / "al-nog-pas.result.json").write_text(json.dumps({"summary": "_Al_ یعنی دیگر.", "details": "## الگو\n\n- _al_: x، _nog_: y"}))
    assert import_results(tmp_path, FARSI, [RULE], tasks)[0] == 0
    (tasks / "al-nog-pas.result.json").write_text(json.dumps({"summary": "_Al_ یعنی دیگر.", "details": "## الگو\n\n- _al_: x\n- _nog_: y"}))
    assert import_results(tmp_path, FARSI, [RULE], tasks) == (1, [])
    assert read_translations(tmp_path, FARSI)[RULE.slug].source == fingerprint(RULE)
    assert export_tasks(tmp_path, FARSI, [RULE], tasks) == 0
