import html
import json
from collections import Counter
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

import genanki

from dutch_grammar.audio import table_text
from dutch_grammar.deck_rules import (
    DeckRule,
    Drill,
    Prompt,
    check_rules,
    read_deck_rules,
    read_rules,
)
from dutch_grammar.dutch_fluency import CREDIT, LICENSE, LICENSE_URL, Rule
from dutch_grammar.markdown import Points, to_html
from dutch_grammar.points import ANSWER, RulePoints, read_points
from dutch_grammar.questions import Question, QuestionType, from_dict
from dutch_grammar.translate import Localization

DECK_NAME = "Dutch Grammar"
FORMS_DECK_NAME = f"{DECK_NAME}::Forms"
DECK_ID = 1_764_327_601
MODEL_ID = 1_764_327_602
FORMS_DECK_ID = 1_764_327_603
FORM_MODEL_ID = 1_764_327_604
GRID_MODEL_ID = 1_764_327_606
VOCAB_DECK_ID = 1_764_327_614
VOCAB_MODEL_ID = 1_764_327_615
RULE_QUESTION_MODEL_ID = 1_764_327_618
VOCAB_FIELDS = ("Word", "Key", "Rule", "Level", "Meaning", "Forms", "Sentence", "SentenceTranslation", "Source", "WordAudio", "SentenceAudio")
GRID_FIELDS = ("Title", "Key", "Level", "Header", "Prompt", "Meaning", "Cells", "TitleAudio", "TableAudio")
RULE_QUESTION_FIELDS = ("Question", "Answer", "Key", "Rule", "Level", "Explanation", "RuleSource")
RULE_QUESTION_INSTRUCTION = "Answer from the rule"
GUID_NAMESPACE = "dutch-grammar"
REPOSITORY_URL = "https://github.com/AminFadaee/Dutch-Grammar"
LEVELS = ("A1", "A2", "B1", "B2", "C1")
CARD_NAMES = {
    QuestionType.CHANGE_FORM: "Change the form",
    QuestionType.CHOOSE: "Choose",
    QuestionType.ORDER: "Put in order",
    QuestionType.FILL_GAP: "Fill the gap",
    QuestionType.COMBINE: "Combine",
    QuestionType.FIND_MISTAKE: "Find the mistake",
    QuestionType.LISTEN: "Listen",
}
LEVEL_TAGS = "DG::Level::"
CHAPTER_TAGS = "DG::Chapter::"
RULE_TAGS = "DG::Rule::"
LESSON_TAGS = "DG::Lesson::"
LESSON_LEVELS = ("A1", "A2", "B1")
UMBRELLA_RULES = {"present-tense", "perfect-tense", "hebben-or-zijn"}


def type_field(type_: QuestionType) -> str:
    return "".join(part.capitalize() for part in type_.value.split("-"))


FIELDS = ("Rule", "Key", "Level", "Chapter", "Explanation", "RuleSource", *(type_field(type_) for type_ in CARD_NAMES))
DECK_RULES = "deck_rules.json"
RULES = "rules.json"
QUESTIONS = "questions.json"
DRILLS = "drills.json"
AUDIO = "audio.json"
AUDIO_DIR = "audio"
AUDIO_REVIEWS = "audio_reviews.json"
LETTERS = "letters.json"
MEDIA_PREFIX = "dg"
TATOEBA_SENTENCE = "https://tatoeba.org/en/sentences/show/{}"
CONJUNCTION_INSTRUCTION = "Choose the word order."
FORM_FIELDS = (
    "Infinitive", "Key", "Rule", "Level", "Meaning", "BaseLabel", "Label", "Form", "Forms", "Reverse", "Sentence", "SentenceTranslation", "Source",
    "InfinitiveAudio", "FormAudio", "SentenceAudio",
)
PLAYER = (
    '<button class="play" onclick="var a = this.nextElementSibling; a.currentTime = 0; a.play()">▶</button>'
)
NOTE_KEYS = "note_keys.json"
DUOLINGO_TAG = "DG::In_Duolingo_Dutch"
GUID_ALIASES = "guid_aliases.json"


class DeckError(ValueError):
    pass


def template(name: str) -> str:
    return resources.files("dutch_grammar").joinpath("templates", name).read_text(encoding="utf-8")


def side(name: str, type_: QuestionType) -> str:
    field = type_field(type_)
    return (
        f"{{{{#{field}}}}}"
        f'<div id="dg" class="dg" data-key="{{{{Key}}}}/{type_.value}" data-type="{type_.value}" data-side="{name}">'
        '<div class="rule">{{Rule}}<span class="level">{{Level}}</span></div>'
        '<div class="instruction" id="dg-instruction"></div>'
        '<div id="dg-card"></div>'
        + ('<div class="explanation">{{Explanation}}</div><div class="source" id="dg-source"> · {{RuleSource}}</div>'
           if name == "back" else "")
        + "</div>"
        f'<script type="application/json" id="dg-questions">{{{{{field}}}}}</script>'
        f"<script>\n{template('persistence.js')}\n</script>"
        f"<script>\n{template('daily.js')}\n</script>"
        f"<script>\n{template('card.js')}\n</script>"
        f"{{{{/{field}}}}}"
    )


MODEL = genanki.Model(
    MODEL_ID,
    DECK_NAME,
    fields=[{"name": name} for name in FIELDS],
    templates=[{"name": name, "qfmt": side("front", type_), "afmt": side("back", type_)} for type_, name in CARD_NAMES.items()],
    css=template("card.css"),
    sort_field_index=0,
)


FORM_HEADER = '<div class="rule">{{Rule}}<span class="level">{{Level}}</span></div>'
EXAMPLE_SENTENCE = (
    '{{#Sentence}}<div class="sentence">{{#SentenceAudio}}' + PLAYER + '{{SentenceAudio}}{{/SentenceAudio}}'
    '<span>{{Sentence}}</span></div><div class="translation">{{SentenceTranslation}}</div>'
    '<div class="source">{{Source}}</div>{{/Sentence}}'
)
FORM_DETAILS = (
    '<hr id="answer"><div class="forms">{{Forms}}</div>'
    '{{#Meaning}}<div class="meaning">{{Meaning}}</div>{{/Meaning}}' + EXAMPLE_SENTENCE
)


def labelled(label: str, value: str) -> str:
    return f'<div class="label">{label}</div>{value}'


FORM_MODEL = genanki.Model(
    FORM_MODEL_ID,
    f"{DECK_NAME} forms",
    fields=[{"name": name} for name in FORM_FIELDS],
    templates=[
        {
            "name": "Form",
            "qfmt": FORM_HEADER + labelled("{{BaseLabel}}", '<div class="word">{{Infinitive}}</div>{{InfinitiveAudio}}')
            + labelled("{{Label}}", '<div class="typed">{{type:Form}}</div>'),
            "afmt": "{{FrontSide}}{{FormAudio}}" + FORM_DETAILS,
        },
        {
            "name": "Infinitive",
            "qfmt": "{{#Reverse}}" + FORM_HEADER + labelled("{{Label}}", '<div class="word">{{Form}}</div>{{FormAudio}}')
            + labelled("{{BaseLabel}}", '<div class="typed">{{type:Infinitive}}</div>') + "{{/Reverse}}",
            "afmt": "{{FrontSide}}{{InfinitiveAudio}}" + FORM_DETAILS,
        },
    ],
    css=template("card.css"),
    sort_field_index=0,
)


VOCAB_MODEL = genanki.Model(
    VOCAB_MODEL_ID,
    f"{DECK_NAME} vocabulary",
    fields=[{"name": name} for name in VOCAB_FIELDS],
    templates=[{
        "name": "Meaning",
        "qfmt": FORM_HEADER + '<div class="word">{{Word}}</div>{{WordAudio}}',
        "afmt": '{{FrontSide}}<hr id="answer"><div class="meaning">{{Meaning}}</div><div class="forms">{{Forms}}</div>' + EXAMPLE_SENTENCE,
    }],
    css=template("card.css"),
    sort_field_index=0,
)


RULE_QUESTION_ASKED = f'<div class="instruction">{RULE_QUESTION_INSTRUCTION}</div><div class="rule-question">{{{{Question}}}}</div>'
RULE_QUESTION_MODEL = genanki.Model(
    RULE_QUESTION_MODEL_ID,
    f"{DECK_NAME} rule question",
    fields=[{"name": name} for name in RULE_QUESTION_FIELDS],
    templates=[{
        "name": "Rule question",
        "qfmt": f'<div class="dg">{RULE_QUESTION_ASKED}</div>',
        "afmt": f'<div class="dg">{FORM_HEADER}{RULE_QUESTION_ASKED}<hr id="answer"><div class="rule-answer">{{{{Answer}}}}</div>'
                '<div class="explanation">{{Explanation}}</div><div class="source"> · {{RuleSource}}</div></div>',
    }],
    css=template("card.css"),
    sort_field_index=0,
)


@dataclass(frozen=True)
class FormGroup:
    deck_id: int
    deck_name: str
    label: str
    base_label: str = "Infinitive"


FORM_GROUPS = {
    Drill.SIMPLE_PAST: FormGroup(1_764_327_607, f"{FORMS_DECK_NAME}::Simple past", "Simple past · singular"),
    Drill.PARTICIPLES: FormGroup(1_764_327_608, f"{FORMS_DECK_NAME}::Past participles", "Past participle"),
    Drill.PLURALS: FormGroup(1_764_327_613, f"{FORMS_DECK_NAME}::Plurals", "Plural", "Singular"),
}


def grid_side(name: str) -> str:
    return (
        f'<div id="dgc" class="dg" data-key="{{{{Key}}}}" data-side="{name}">'
        '<div class="rule">{{Header}}<span class="level">{{Level}}</span></div>'
        + labelled("{{Prompt}}", '<div class="word" id="dgc-title">{{Title}}</div>')
        + ('{{TitleAudio}}' if name == "front" else
           '{{#Meaning}}<div class="meaning">{{Meaning}}</div>{{/Meaning}}'
           '{{#TableAudio}}<div class="conj-play">' + PLAYER + '{{TableAudio}}</div>{{/TableAudio}}')
        + '<div id="dgc-grid" class="conj-grid"></div></div>'
        '<script type="application/json" id="dgc-cells">{{Cells}}</script>'
        f"<script>\n{template('persistence.js')}\n</script>"
        f"<script>\n{template('daily.js')}\n</script>"
        f"<script>\n{template('grid.js')}\n</script>"
    )


GRID_MODEL = genanki.Model(
    GRID_MODEL_ID,
    f"{DECK_NAME} grid",
    fields=[{"name": name} for name in GRID_FIELDS],
    templates=[{"name": "Grid", "qfmt": grid_side("front"), "afmt": grid_side("back")}],
    css=template("card.css"),
    sort_field_index=0,
)


@dataclass(frozen=True)
class DrillDeck:
    deck_id: int
    deck_name: str


GRID_DECKS = {
    Drill.CONJUGATION: (conjugation := DrillDeck(1_764_327_605, f"{FORMS_DECK_NAME}::Conjugation")),
    Drill.DT: conjugation,
    Drill.NUMBERS: DrillDeck(1_764_327_609, f"{FORMS_DECK_NAME}::Numbers"),
    Drill.CALENDAR: DrillDeck(1_764_327_610, f"{FORMS_DECK_NAME}::Calendar"),
    Drill.PRONOUNS: (pronouns := DrillDeck(1_764_327_611, f"{FORMS_DECK_NAME}::Pronouns")),
    Drill.DEMONSTRATIVES: pronouns,
    Drill.QUESTION_WORDS: pronouns,
    Drill.REFLEXIVES: pronouns,
    Drill.ALPHABET: (alphabet := DrillDeck(1_764_327_612, f"{FORMS_DECK_NAME}::Alphabet")),
    Drill.SPELLING: alphabet,
    Drill.ADJECTIVES: (adjectives := DrillDeck(1_764_327_616, f"{FORMS_DECK_NAME}::Adjectives")),
    Drill.IRREGULAR_COMPARISON: adjectives,
}
ROTATING_DRILLS = {Drill.CLOCK: ("clock", Prompt(QuestionType.CHANGE_FORM, "Say the time in Dutch."))}


@dataclass(frozen=True)
class Built:
    notes: int
    removed: list[str]
    silent: int
    unreviewed: int


class MissingMediaError(FileNotFoundError):
    pass


class MediaLibrary:
    def __init__(self, data_dir: Path, build_dir: Path):
        self.audio_dir = data_dir / AUDIO_DIR
        self.build_dir = build_dir / "media"
        audio = read_json(data_dir / AUDIO, {"clips": {}})
        self.clips = audio["clips"]
        self.careful = audio.get("careful", {})
        reviews = read_json(data_dir / AUDIO_REVIEWS, {"approved": [], "rejected": {}})
        self.approved, self.rejected = set(reviews["approved"]), set(reviews["rejected"])
        self.files: set[str] = set()
        self.silent: set[str] = set()
        self.unreviewed: set[str] = set()
        self.sequences = read_json(data_dir / LETTERS, {"sequences": {}})["sequences"]

    def clip(self, text: str, careful: bool, gated: bool) -> str | None:
        if not careful:
            return self.clips.get(text)
        name = self.careful.get(text)
        if name and gated and name not in self.approved:
            if name not in self.rejected:
                self.unreviewed.add(name)
            return None
        return name

    def copy(self, text: str, name: str, careful: bool = False, gated: bool = False) -> str:
        clip = self.clip(text, careful, gated)
        if clip is None:
            if not careful or text not in self.careful:
                self.silent.add(text)
            return ""
        source = self.audio_dir / clip
        if not source.exists():
            raise MissingMediaError(f"{source} is listed in {AUDIO} but missing")
        target = self.build_dir / name.format(clip)
        if not target.exists():
            self.build_dir.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
        self.files.add(str(target))
        return target.name

    def sound(self, text: str) -> str:
        return f"[sound:{name}]" if (name := self.copy(text, f"{MEDIA_PREFIX}-{{}}")) else ""

    def player_file(self, text: str, careful: bool = False, gated: bool = False) -> str:
        return self.copy(text, f"_{MEDIA_PREFIX}-{{}}", careful, gated)

    def spelled_file(self, letters: list[str]) -> str:
        clip = self.sequences.get(" ".join(letters))
        if clip is None:
            self.silent.add(" ".join(letters))
            return ""
        target = self.build_dir / f"_{MEDIA_PREFIX}-{Path(clip).name}"
        if not target.exists():
            self.build_dir.mkdir(parents=True, exist_ok=True)
            target.write_bytes((self.audio_dir / clip).read_bytes())
        self.files.add(str(target))
        return target.name

    def spelled(self, letters: list[str]) -> str:
        return f'<audio src="{name}" preload="none"></audio>' if (name := self.spelled_file(letters)) else ""

    def player(self, text: str) -> str:
        return f'<audio src="{name}" preload="none"></audio>' if (name := self.player_file(text)) else ""


def card_questions(
    prompt: Prompt, questions: list[Question], media: MediaLibrary, careful: bool = False, points: RulePoints | None = None,
) -> str:
    gated = prompt.type is QuestionType.LISTEN or prompt.reviewed
    items = [
        {
            "t": question.sentence.text,
            "e": question.translation.text,
            "q": question.question,
            "s": list(question.span),
            "a": list(question.accept),
            **({"o": list(question.options)} if question.options else {}),
            **({"w": list(question.words)} if question.words else {}),
            "src": [question.sentence.id, question.sentence.author, question.translation.id, question.translation.author],
            **({"au": audio} if (audio := media.player_file(question.audio_text, careful, gated)) else {}),
            **({"g": list(question.given)} if question.given else {}),
            **({"hw": heard} if question.heard and (heard := media.player_file(question.heard, careful)) else {}),
            **({"m": question.facts["mistake"]} if question.correct and question.facts.get("mistake") else {}),
            **({"p": item} if points and (item := points.item_for(question.facts.get("pattern"))) is not None else {}),
        }
        for question in questions
    ]
    if prompt.type is QuestionType.LISTEN:
        items = [item for item in items if "au" in item]
    if not items:
        return ""
    payload = {"i": prompt.instruction, **({"tf": 1} if prompt.translated else {}), "q": items}
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def highlighted(text: str, span: list[int]) -> str:
    start, end = span
    return f"{html.escape(text[:start])}<b>{html.escape(text[start:end])}</b>{html.escape(text[end:])}"


def form_note(drill: Drill, item: dict, rules: dict[str, Rule], aliases: dict[str, str], media: MediaLibrary) -> tuple[str, genanki.Note]:
    key = f"{drill.value}/{item['infinitive']}"
    example = item.get("example")
    rule = rules[item["rules"][0]]
    fields = {
        "Infinitive": html.escape(item["infinitive"]),
        "Key": key,
        "Rule": html.escape(rule.title),
        "Level": item["level"],
        "Meaning": html.escape(item["meaning"]),
        "BaseLabel": FORM_GROUPS[drill].base_label,
        "Label": FORM_GROUPS[drill].label,
        "Form": html.escape(item["form"]),
        "Forms": html.escape(item["forms"]),
        "Reverse": "1" if item["reverse"] else "",
        "Sentence": highlighted(example["sentence"]["text"], example["span"]) if example else "",
        "SentenceTranslation": html.escape(example["translation"]["text"]) if example else "",
        "Source": example_source(example),
        "InfinitiveAudio": media.sound(item["infinitive"]),
        "FormAudio": media.sound(item["form"]),
        "SentenceAudio": media.player(example["sentence"]["text"]) if example else "",
    }
    tags = [tag(LEVEL_TAGS, item["level"]), tag(CHAPTER_TAGS, rule.chapter), *(tag(RULE_TAGS, slug) for slug in item["rules"])]
    return key, genanki.Note(model=FORM_MODEL, fields=[fields[name] for name in FORM_FIELDS], guid=note_guid(key, aliases), tags=tags)


def vocabulary_note(item: dict, rules: dict[str, Rule], aliases: dict[str, str], media: MediaLibrary) -> tuple[str, genanki.Note]:
    key = f"separable/{item['infinitive']}"
    example = item.get("example")
    rule = rules[item["rules"][0]]
    fields = {
        "Word": html.escape(item["infinitive"]),
        "Key": key,
        "Rule": html.escape(rule.title),
        "Level": item["level"],
        "Meaning": html.escape(item["meaning"]),
        "Forms": html.escape(item["forms"]),
        "Sentence": highlighted(example["sentence"]["text"], example["span"]) if example else "",
        "SentenceTranslation": html.escape(example["translation"]["text"]) if example else "",
        "Source": example_source(example),
        "WordAudio": media.sound(item["infinitive"]),
        "SentenceAudio": media.player(example["sentence"]["text"]) if example else "",
    }
    tags = [tag(LEVEL_TAGS, item["level"]), tag(CHAPTER_TAGS, rule.chapter), *(tag(RULE_TAGS, slug) for slug in item["rules"])]
    tags += [DUOLINGO_TAG] if item.get("duolingo") else []
    return key, genanki.Note(model=VOCAB_MODEL, fields=[fields[name] for name in VOCAB_FIELDS], guid=note_guid(key, aliases), tags=tags)


def rotating_note(
    deck_rule: DeckRule, sources: list[Rule], key: str, name: str, prompt: Prompt, items: list[dict], aliases: dict[str, str], media: MediaLibrary,
    localization: Localization | None = None,
) -> tuple[str, genanki.Note] | None:
    chosen = checked_questions(deck_rule, prompt, items)
    if not chosen:
        return None
    first = sources[0]
    cards = {prompt.type: card_questions(prompt, chosen, media)}
    fields = [
        f"{html.escape(first.title)} · <i>{html.escape(name)}</i>", key, first.level, first.chapter,
        explanation(sources, localization), rule_source(sources, localization), *(cards.get(type_, "") for type_ in CARD_NAMES),
    ]
    tags = [tag(LEVEL_TAGS, first.level), tag(CHAPTER_TAGS, first.chapter), tag(RULE_TAGS, deck_rule.id)]
    return key, genanki.Note(model=MODEL, fields=fields, guid=note_guid(key, aliases), tags=tags)


def grid_note(drill: Drill, item: dict, chapter: str, aliases: dict[str, str], media: MediaLibrary) -> tuple[str, genanki.Note]:
    if drill is Drill.CONJUGATION:
        key, title, header, prompt = f"conjugation/{item['infinitive']}", item["infinitive"], "Present tense", "Conjugate"
        title_audio, spoken, meaning = media.sound(item["infinitive"]), table_text(item["cells"]), item["meaning"]
    else:
        key, header, prompt = item["key"], item["header"], item["prompt"]
        title, title_audio, spoken, meaning = item.get("title", ""), "", item.get("spoken", ""), ""
    if "sets" in item:
        cells = {"sets": [
            {"t": entry["title"], "c": entry["cells"], "au": media.spelled_file(entry["letters"]) if entry["letters"] else media.player_file(entry["spoken"])}
            for entry in item["sets"]
        ]}
        table_audio = ""
    else:
        cells = item["cells"]
        table_audio = media.spelled(item["letters"]) if item.get("letters") else media.player(spoken)
    fields = {
        "Title": html.escape(title),
        "Key": key,
        "Level": item["level"],
        "Header": html.escape(header),
        "Prompt": html.escape(prompt),
        "Meaning": html.escape(meaning),
        "Cells": json.dumps(cells, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
        "TitleAudio": title_audio,
        "TableAudio": table_audio,
    }
    tags = [tag(LEVEL_TAGS, item["level"]), tag(CHAPTER_TAGS, chapter), *(tag(RULE_TAGS, rule) for rule in item["rules"])]
    return key, genanki.Note(model=GRID_MODEL, fields=[fields[name] for name in GRID_FIELDS], guid=note_guid(key, aliases), tags=tags)


def example_source(example: dict | None) -> str:
    if not example:
        return ""
    if example.get("written"):
        return "Example written for this deck"
    return f'<a href="{TATOEBA_SENTENCE.format(example["sentence"]["id"])}">Tatoeba</a>'


def explanation(rules: list[Rule], localization: Localization | None = None, applied: int | None = None) -> str:
    texts = localization.texts(rules) if localization else None
    summary = "".join(to_html(text.summary) for text in texts or rules)
    details = "".join(
        to_html(text.details, Points(applied) if index == 0 else None) for index, text in enumerate(texts or rules) if text.details
    )
    more = f'<details><summary><span class="more">More</span><span class="less">Less</span></summary><div class="details">{details}</div></details>' if details else ""
    if texts:
        language = localization.language
        return f'<div class="translated" lang="{language.code}" dir="{language.direction}">{summary}{more}</div>'
    return f"{summary}{more}"


def rule_source(rules: list[Rule], localization: Localization | None = None) -> str:
    translated = " · translated by Claude" if localization and localization.texts(rules) else ""
    return f'<a href="{rules[0].url}">Dutch Fluency</a>{translated}'


def description(localization: Localization | None = None) -> str:
    translated = (
        f" Here they are translated into {html.escape(localization.language.name)} by Claude (Anthropic), keeping the Dutch"
        " examples as written; a rule whose translation is missing or out of date is shown in English."
        if localization else ""
    )
    return f"""
<p><b>{DECK_NAME}</b>: the grammar for the Dutch civic integration exam at A2 (inburgeringsexamen), practised by applying
each rule to real sentences: every A1 and A2 rule, and the B1 rules an A2 candidate needs.</p>
<p>One note per rule, with a card for each kind of question that rule is practised with, each card holding up to 100
questions; every review shows a different one. Next to each rule are a few rule questions, answered by a sentence
of the rule, for the parts worth knowing by heart. Drills for what must be learned word by word, such as irregular verbs,
are in the Forms subdeck. Notes are tagged with their CEFR level, chapter and rule. The Forms drills also hold irregular
verbs and plurals up to B2; for just the exam, use <code>tag:DG::Level::A1 or tag:DG::Level::A2 or tag:DG::Lesson::1*</code>.
To go rule by rule, suspend everything and unsuspend one lesson
at a time: <code>tag:DG::Lesson::001*</code>, then 002, and so on. For the article of every noun, see the Duolingo Dutch deck; if you study it too, suspend the cards tagged <code>DG::In_Duolingo_Dutch</code>, which it already covers. Suspend cards rather than deleting them, because deleted cards come back
when you import an update.</p>
<p>Rules, levels and chapters from the {html.escape(CREDIT)} (<a href="{LICENSE_URL}">{LICENSE}</a>); sentences and
translations from Tatoeba, by the authors named on each sentence's page (CC BY 2.0 FR), except a few drill examples
written for the deck by Claude where Tatoeba has none, marked as such; verb forms and articles from
Wiktionary; audio by Supertonic, and the letter names recorded by Marcel Coenders, GerardM and Jcwf on Wikimedia Commons
(CC BY-SA 3.0, CC BY 2.5); the word levels from NT2Lex (Tack, François, Desmet &amp; Fairon, 2018). The explanations are
sections of the Dutch Fluency rules, converted from Markdown with their links removed; the rule questions are written
from them by Claude (Anthropic).{translated}
Shared under CC BY-SA 4.0.</p>
<p>Source code, data and new releases: <a href="{REPOSITORY_URL}">{REPOSITORY_URL.removeprefix("https://")}</a>.</p>
"""


def rule_question_notes(
    deck_rule: DeckRule, sources: list[Rule], points: RulePoints, aliases: dict[str, str], localization: Localization | None = None,
) -> list[tuple[str, genanki.Note]]:
    first = sources[0]
    translated = localization.points.get(deck_rule.id, {}) if localization else {}
    notes = []
    for point in points.points:
        key = f"{deck_rule.id}/question/{point.key}"
        card = translated.get(point.key)
        fields = {
            "Question": in_language(rule_markdown(card.question if card else point.question), localization if card else None),
            "Answer": in_language(rule_markdown(card.answer if card else point.answer), localization if card else None),
            "Key": key,
            "Rule": html.escape(first.title),
            "Level": first.level,
            "Explanation": explanation(sources, localization, point.item),
            "RuleSource": rule_source(sources, localization),
        }
        tags = [tag(LEVEL_TAGS, first.level), tag(CHAPTER_TAGS, first.chapter), tag(RULE_TAGS, deck_rule.id)]
        note = genanki.Note(model=RULE_QUESTION_MODEL, fields=[fields[name] for name in RULE_QUESTION_FIELDS], guid=note_guid(key, aliases), tags=tags)
        notes.append((key, note))
    return notes


def rule_markdown(text: str) -> str:
    return ANSWER.sub(r'<span class="answer">\1</span>', to_html(text).removeprefix("<p>").removesuffix("</p>"))


def in_language(text: str, localization: Localization | None) -> str:
    if localization is None:
        return text
    language = localization.language
    return f'<div class="translated" lang="{language.code}" dir="{language.direction}">{text}</div>'


def tag(prefix: str, text: str) -> str:
    return prefix + "_".join(text.replace("&", "and").split())


def origins(aliases: dict[str, str]) -> dict[str, str]:
    for start in sorted(aliases):
        current, seen = start, {start}
        while current in aliases:
            current = aliases[current]
            if current in seen:
                raise DeckError(f"guid_aliases.json has a cycle through {current}")
            seen.add(current)
    found = {}
    for old in sorted(aliases.keys() - set(aliases.values())):
        current, seen = old, {old}
        while current in aliases:
            current = aliases[current]
            if current in seen:
                raise DeckError(f"guid_aliases.json has a cycle through {current}")
            seen.add(current)
        if current in found:
            raise DeckError(f"guid_aliases.json maps both {found[current]} and {old} to {current}")
        found[current] = old
    return found


def note_guid(key: str, aliases: dict[str, str]) -> str:
    return genanki.guid_for(GUID_NAMESPACE, origins(aliases).get(key, key))


def read_json(path: Path, default: object) -> object:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


class Lessons:
    def __init__(self, deck_rules: list[DeckRule], rules: dict[str, Rule]):
        numbered = [rule for rule in ordered(deck_rules, rules) if rules[rule.dutch_fluency[0]].level in LESSON_LEVELS]
        self.numbers = {rule.id: number for number, rule in enumerate(numbered, 1)}
        self.levels = {rule.id: rules[rule.dutch_fluency[0]].level for rule in numbered}
        self.adopted = {(adopted, self.levels[rule.id]): rule.id for rule in numbered for adopted in rule.adopts}

    def tags(self, rule_ids: list[str], level: str) -> list[str]:
        found = [rule for rule in rule_ids if rule in self.numbers and self.levels[rule] == level]
        found = found or [self.adopted[(rule, level)] for rule in rule_ids if (rule, level) in self.adopted]
        specific = [rule for rule in found if rule not in UMBRELLA_RULES] or found
        if not specific:
            return []
        rule = min(specific, key=self.numbers.__getitem__)
        return [f"{LESSON_TAGS}{self.numbers[rule]:03d}_{rule}"]


def ordered(deck_rules: list[DeckRule], rules: dict[str, Rule]) -> list[DeckRule]:
    chapters = list(dict.fromkeys(rule.chapter for rule in rules.values()))
    positions = {slug: position for position, slug in enumerate(rules)}

    def position(deck_rule: DeckRule) -> tuple:
        first = rules[deck_rule.dutch_fluency[0]]
        return LEVELS.index(first.level), chapters.index(first.chapter), positions[first.slug]

    return sorted(deck_rules, key=position)


def checked_questions(deck_rule: DeckRule, prompt: Prompt, items: list[dict]) -> list[Question]:
    questions = [from_dict(item) for item in items]
    problems = [f"{question.sentence.id}: {'; '.join(found)}" for question in questions if (found := question.problems())]
    if problems:
        raise DeckError(f"{prompt.type.value} questions for {deck_rule.id} fail their checks:\n" + "\n".join(problems))
    return questions


def build_deck(data_dir: Path, build_dir: Path, output: Path, localization: Localization | None = None) -> Built:
    rules = read_rules(data_dir / RULES)
    deck_rules = read_deck_rules(data_dir / DECK_RULES)
    check_rules(deck_rules, rules)
    questions = json.loads((data_dir / QUESTIONS).read_text(encoding="utf-8"))["rules"]
    aliases = read_json(data_dir / GUID_ALIASES, {})
    drills = read_json(data_dir / DRILLS, {"rules": {}})["rules"]
    points = read_points(data_dir)
    media = MediaLibrary(data_dir, build_dir)
    deck = genanki.Deck(DECK_ID, DECK_NAME, description(localization))
    forms = genanki.Deck(FORMS_DECK_ID, FORMS_DECK_NAME)
    decks_by_id = {group.deck_id: genanki.Deck(group.deck_id, group.deck_name) for group in GRID_DECKS.values()}
    vocabulary = genanki.Deck(VOCAB_DECK_ID, f"{FORMS_DECK_NAME}::Separable verbs")
    grid_decks = {drill: decks_by_id[group.deck_id] for drill, group in GRID_DECKS.items()}
    groups = {drill: genanki.Deck(group.deck_id, group.deck_name) for drill, group in FORM_GROUPS.items()}
    lessons = Lessons(deck_rules, rules)
    keys = []
    for deck_rule in ordered(deck_rules, rules):
        found = questions.get(deck_rule.id, {})
        cards = {
            prompt.type: card
            for prompt in deck_rule.prompts
            if (chosen := checked_questions(deck_rule, prompt, found.get(prompt.type.value, [])))
            and (card := card_questions(prompt, chosen, media, deck_rule.careful_audio, points.get(deck_rule.id)))
        }
        sources = [rules[slug] for slug in deck_rule.dutch_fluency]
        first = sources[0]
        if cards:
            fields = [
                html.escape(first.title), deck_rule.id, first.level, first.chapter,
                explanation(sources, localization), rule_source(sources, localization),
                *(cards.get(type_, "") for type_ in CARD_NAMES),
            ]
            tags = [tag(LEVEL_TAGS, first.level), tag(CHAPTER_TAGS, first.chapter), tag(RULE_TAGS, deck_rule.id)]
            tags += lessons.tags([deck_rule.id], first.level)
            deck.add_note(genanki.Note(model=MODEL, fields=fields, guid=note_guid(deck_rule.id, aliases), tags=tags, due=len(keys)))
            keys.append(deck_rule.id)
        for key, note in rule_question_notes(deck_rule, sources, points[deck_rule.id], aliases, localization) if deck_rule.id in points else []:
            note.tags += lessons.tags([deck_rule.id], first.level)
            note.due = len(keys)
            deck.add_note(note)
            keys.append(key)
    for deck_rule in ordered(deck_rules, rules):
        sources = [rules[slug] for slug in deck_rule.dutch_fluency]
        built = drills.get(deck_rule.id, {})
        for drill in FORM_GROUPS:
            for item in built.get(drill.value, []):
                key, note = form_note(drill, item, rules, aliases, media)
                note.tags += lessons.tags(item["rules"], item["level"])
                note.due = len(keys)
                groups[drill].add_note(note)
                keys.append(key)
        conjunction_prompt = Prompt(QuestionType.CHOOSE, CONJUNCTION_INSTRUCTION)
        notes = [
            note for conjunction, items in built.get(Drill.CONJUNCTIONS.value, {}).items()
            if (note := rotating_note(
                deck_rule, sources, f"{deck_rule.id}/conjunction/{conjunction}", conjunction, conjunction_prompt, items, aliases, media,
                localization,
            ))
        ]
        notes += [
            note for drill, (name, prompt) in ROTATING_DRILLS.items()
            if (note := rotating_note(
                deck_rule, sources, f"{deck_rule.id}/{name}", name, prompt, built.get(drill.value, []), aliases, media, localization,
            ))
        ]
        for key, note in notes:
            note.tags += lessons.tags([deck_rule.id], sources[0].level)
            note.due = len(keys)
            forms.add_note(note)
            keys.append(key)
        for item in built.get(Drill.SEPARABLE.value, []):
            key, note = vocabulary_note(item, rules, aliases, media)
            note.tags += lessons.tags(item["rules"], item["level"])
            note.due = len(keys)
            vocabulary.add_note(note)
            keys.append(key)
        for drill in GRID_DECKS:
            for item in built.get(drill.value, []):
                key, note = grid_note(drill, item, sources[0].chapter, aliases, media)
                note.tags += lessons.tags(item["rules"], item["level"])
                note.due = len(keys)
                grid_decks[drill].add_note(note)
                keys.append(key)
    duplicated = sorted(key for key, count in Counter(keys).items() if count > 1)
    guids = Counter(note_guid(key, aliases) for key in keys)
    duplicated += sorted(key for key in keys if guids[note_guid(key, aliases)] > 1 and key not in duplicated)
    if duplicated:
        raise DeckError("Notes would share a GUID: " + ", ".join(dict.fromkeys(duplicated)))
    recorded = read_json(data_dir / NOTE_KEYS, {"current": [], "retired": []})
    removed = [key for key in recorded["current"] if key not in keys and key not in aliases]
    retired = (set(recorded["retired"]) | set(removed)) - set(keys)
    record = {"current": sorted(set(keys)), "retired": sorted(retired)}
    (data_dir / NOTE_KEYS).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    build_dir.mkdir(parents=True, exist_ok=True)
    package = genanki.Package([deck, forms, *decks_by_id.values(), *groups.values(), vocabulary])
    package.media_files = sorted(media.files)
    package.write_to_file(output)
    return Built(len(keys), removed, len(media.silent), len(media.unreviewed))
