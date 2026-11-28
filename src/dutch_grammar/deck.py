import html
import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

import genanki

from dutch_grammar.audio import table_text
from dutch_grammar.deck_rules import DeckRule, Drill, Prompt, check_rules, read_deck_rules, read_rules
from dutch_grammar.dutch_fluency import CREDIT, LICENSE, LICENSE_URL, Rule
from dutch_grammar.markdown import to_html
from dutch_grammar.questions import Question, QuestionType, from_dict

DECK_NAME = "Dutch Grammar"
FORMS_DECK_NAME = f"{DECK_NAME}::Forms"
DECK_ID = 1_764_327_601
MODEL_ID = 1_764_327_602
FORMS_DECK_ID = 1_764_327_603
FORM_MODEL_ID = 1_764_327_604
CONJUGATION_DECK_ID = 1_764_327_605
CONJUGATION_MODEL_ID = 1_764_327_606
CONJUGATION_DECK_NAME = f"{FORMS_DECK_NAME}::Conjugation"
CONJUGATION_FIELDS = ("Infinitive", "Key", "Level", "Meaning", "Cells", "InfinitiveAudio", "TableAudio")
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


def type_field(type_: QuestionType) -> str:
    return "".join(part.capitalize() for part in type_.value.split("-"))


FIELDS = ("Rule", "Key", "Level", "Chapter", "Explanation", "RuleSource", *(type_field(type_) for type_ in CARD_NAMES))
DECK_RULES = "deck_rules.json"
RULES = "rules.json"
QUESTIONS = "questions.json"
DRILLS = "drills.json"
AUDIO = "audio.json"
AUDIO_DIR = "audio"
MEDIA_PREFIX = "dg"
TATOEBA_SENTENCE = "https://tatoeba.org/en/sentences/show/{}"
CONJUNCTION_INSTRUCTION = "Choose the word order."
FORM_FIELDS = (
    "Infinitive", "Key", "Rule", "Level", "Meaning", "Label", "Form", "Forms", "Reverse", "Sentence", "SentenceTranslation", "Source",
    "InfinitiveAudio", "FormAudio", "SentenceAudio",
)
PLAYER = (
    '<button class="play" onclick="var a = this.nextElementSibling; a.currentTime = 0; a.play()">▶</button>'
)
NOTE_KEYS = "note_keys.json"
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
FORM_DETAILS = (
    '<hr id="answer"><div class="forms">{{Forms}}</div>'
    '{{#Meaning}}<div class="meaning">{{Meaning}}</div>{{/Meaning}}'
    '{{#Sentence}}<div class="sentence">{{#SentenceAudio}}' + PLAYER + '{{SentenceAudio}}{{/SentenceAudio}}'
    '<span>{{Sentence}}</span></div><div class="translation">{{SentenceTranslation}}</div>'
    '<div class="source">{{Source}}</div>{{/Sentence}}'
)


def labelled(label: str, value: str) -> str:
    return f'<div class="label">{label}</div>{value}'


FORM_MODEL = genanki.Model(
    FORM_MODEL_ID,
    f"{DECK_NAME} verb forms",
    fields=[{"name": name} for name in FORM_FIELDS],
    templates=[
        {
            "name": "Form",
            "qfmt": FORM_HEADER + labelled("Infinitive", '<div class="word">{{Infinitive}}</div>{{InfinitiveAudio}}')
            + labelled("{{Label}}", '<div class="typed">{{type:Form}}</div>'),
            "afmt": "{{FrontSide}}{{FormAudio}}" + FORM_DETAILS,
        },
        {
            "name": "Infinitive",
            "qfmt": "{{#Reverse}}" + FORM_HEADER + labelled("{{Label}}", '<div class="word">{{Form}}</div>{{FormAudio}}')
            + labelled("Infinitive", '<div class="typed">{{type:Infinitive}}</div>') + "{{/Reverse}}",
            "afmt": "{{FrontSide}}{{InfinitiveAudio}}" + FORM_DETAILS,
        },
    ],
    css=template("card.css"),
    sort_field_index=0,
)


@dataclass(frozen=True)
class FormGroup:
    deck_id: int
    deck_name: str
    label: str


FORM_GROUPS = {
    Drill.SIMPLE_PAST: FormGroup(1_764_327_607, f"{FORMS_DECK_NAME}::Simple past", "Simple past · singular"),
    Drill.PARTICIPLES: FormGroup(1_764_327_608, f"{FORMS_DECK_NAME}::Past participles", "Past participle"),
}


def conjugation_side(name: str) -> str:
    return (
        f'<div id="dgc" class="dg" data-key="{{{{Key}}}}" data-side="{name}">'
        '<div class="rule">Present tense<span class="level">{{Level}}</span></div>'
        + labelled("Conjugate", '<div class="word">{{Infinitive}}</div>')
        + ('{{InfinitiveAudio}}' if name == "front" else
           '{{#Meaning}}<div class="meaning">{{Meaning}}</div>{{/Meaning}}'
           '{{#TableAudio}}<div class="conj-play">' + PLAYER + '{{TableAudio}}</div>{{/TableAudio}}')
        + '<div id="dgc-grid" class="conj-grid"></div></div>'
        '<script type="application/json" id="dgc-cells">{{Cells}}</script>'
        f"<script>\n{template('persistence.js')}\n</script>"
        f"<script>\n{template('conjugation.js')}\n</script>"
    )


CONJUGATION_MODEL = genanki.Model(
    CONJUGATION_MODEL_ID,
    f"{DECK_NAME} conjugation",
    fields=[{"name": name} for name in CONJUGATION_FIELDS],
    templates=[{"name": "Present tense", "qfmt": conjugation_side("front"), "afmt": conjugation_side("back")}],
    css=template("card.css"),
    sort_field_index=0,
)


@dataclass(frozen=True)
class Built:
    notes: int
    removed: list[str]
    silent: int


class MissingMediaError(FileNotFoundError):
    pass


class MediaLibrary:
    def __init__(self, data_dir: Path, build_dir: Path):
        self.audio_dir = data_dir / AUDIO_DIR
        self.build_dir = build_dir / "media"
        self.clips = read_json(data_dir / AUDIO, {"clips": {}})["clips"]
        self.files: set[str] = set()
        self.silent: set[str] = set()

    def copy(self, text: str, name: str) -> str:
        if text not in self.clips:
            self.silent.add(text)
            return ""
        source = self.audio_dir / self.clips[text]
        if not source.exists():
            raise MissingMediaError(f"{source} is listed in {AUDIO} but missing")
        target = self.build_dir / name.format(self.clips[text])
        if not target.exists():
            self.build_dir.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
        self.files.add(str(target))
        return target.name

    def sound(self, text: str) -> str:
        return f"[sound:{name}]" if (name := self.copy(text, f"{MEDIA_PREFIX}-{{}}")) else ""

    def player_file(self, text: str) -> str:
        return self.copy(text, f"_{MEDIA_PREFIX}-{{}}")

    def player(self, text: str) -> str:
        return f'<audio src="{name}" preload="none"></audio>' if (name := self.player_file(text)) else ""


def card_questions(prompt: Prompt, questions: list[Question], media: MediaLibrary) -> str:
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
            **({"au": audio} if (audio := media.player_file(question.sentence.text)) else {}),
        }
        for question in questions
    ]
    return json.dumps({"i": prompt.instruction, "q": items}, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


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
        "Label": FORM_GROUPS[drill].label,
        "Form": html.escape(item["form"]),
        "Forms": html.escape(item["forms"]),
        "Reverse": "1" if item["reverse"] else "",
        "Sentence": highlighted(example["sentence"]["text"], example["span"]) if example else "",
        "SentenceTranslation": html.escape(example["translation"]["text"]) if example else "",
        "Source": f'<a href="{TATOEBA_SENTENCE.format(example["sentence"]["id"])}">Tatoeba</a>' if example else "",
        "InfinitiveAudio": media.sound(item["infinitive"]),
        "FormAudio": media.sound(item["form"]),
        "SentenceAudio": media.player(example["sentence"]["text"]) if example else "",
    }
    tags = [tag(LEVEL_TAGS, item["level"]), tag(CHAPTER_TAGS, rule.chapter), *(tag(RULE_TAGS, slug) for slug in item["rules"])]
    return key, genanki.Note(model=FORM_MODEL, fields=[fields[name] for name in FORM_FIELDS], guid=note_guid(key, aliases), tags=tags)


def conjunction_note(
    deck_rule: DeckRule, sources: list[Rule], conjunction: str, items: list[dict], aliases: dict[str, str], media: MediaLibrary,
) -> tuple[str, genanki.Note] | None:
    prompt = Prompt(QuestionType.CHOOSE, CONJUNCTION_INSTRUCTION)
    chosen = checked_questions(deck_rule, prompt, items)
    if not chosen:
        return None
    key = f"{deck_rule.id}/conjunction/{conjunction}"
    first = sources[0]
    cards = {QuestionType.CHOOSE: card_questions(prompt, chosen, media)}
    fields = [
        f"{html.escape(first.title)} · <i>{html.escape(conjunction)}</i>", key, first.level, first.chapter,
        explanation(sources), rule_source(sources), *(cards.get(type_, "") for type_ in CARD_NAMES),
    ]
    tags = [tag(LEVEL_TAGS, first.level), tag(CHAPTER_TAGS, first.chapter), tag(RULE_TAGS, deck_rule.id)]
    return key, genanki.Note(model=MODEL, fields=fields, guid=note_guid(key, aliases), tags=tags)


def conjugation_note(verb: dict, chapter: str, aliases: dict[str, str], media: MediaLibrary) -> tuple[str, genanki.Note]:
    key = f"conjugation/{verb['infinitive']}"
    cells = json.dumps(verb["cells"], ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    fields = {
        "Infinitive": html.escape(verb["infinitive"]),
        "Key": key,
        "Level": verb["level"],
        "Meaning": html.escape(verb["meaning"]),
        "Cells": cells,
        "InfinitiveAudio": media.sound(verb["infinitive"]),
        "TableAudio": media.player(table_text(verb["cells"])),
    }
    tags = [tag(LEVEL_TAGS, verb["level"]), tag(CHAPTER_TAGS, chapter), *(tag(RULE_TAGS, rule) for rule in verb["rules"])]
    return key, genanki.Note(model=CONJUGATION_MODEL, fields=[fields[name] for name in CONJUGATION_FIELDS], guid=note_guid(key, aliases), tags=tags)


def explanation(rules: list[Rule]) -> str:
    summary = "".join(to_html(rule.summary) for rule in rules)
    details = "".join(to_html(rule.details) for rule in rules if rule.details)
    more = f'<details><summary><span class="more">More</span><span class="less">Less</span></summary><div class="details">{details}</div></details>' if details else ""
    return f"{summary}{more}"


def rule_source(rules: list[Rule]) -> str:
    return f'<a href="{rules[0].url}">Dutch Fluency</a>'


def description() -> str:
    return f"""
<p><b>{DECK_NAME}</b>: practise Dutch grammar by applying each rule to real sentences, from A1 to B2.</p>
<p>One note per rule, with a card for each kind of question that rule is practised with, each card holding up to 100
questions; every review shows a different one. Drills for what must be learned word by word, such as irregular verbs,
are in the Forms subdeck. Notes are tagged with their CEFR level, chapter and rule: to study up to A2, use
<code>tag:DG::Level::A1 or tag:DG::Level::A2</code>. For the article of every noun, see the Duolingo Dutch deck. Suspend cards rather than deleting them, because deleted cards come back
when you import an update.</p>
<p>Rules, levels and chapters from the {html.escape(CREDIT)} (<a href="{LICENSE_URL}">{LICENSE}</a>); sentences and
translations from Tatoeba, by the authors named on each sentence's page (CC BY 2.0 FR); verb forms and articles from
Wiktionary; audio by Supertonic; the levels of the drilled verbs from NT2Lex (Tack, François, Desmet &amp; Fairon, 2018). The explanations are
sections of the Dutch Fluency rules, converted from Markdown with their links removed.
Shared under CC BY-SA 4.0.</p>
<p>Source code, data and new releases: <a href="{REPOSITORY_URL}">{REPOSITORY_URL.removeprefix("https://")}</a>.</p>
"""


def tag(prefix: str, text: str) -> str:
    return prefix + "_".join(text.replace("&", "and").split())


def origins(aliases: dict[str, str]) -> dict[str, str]:
    found = {}
    for old in aliases.keys() - set(aliases.values()):
        current = old
        while current in aliases:
            current = aliases[current]
        found[current] = old
    return found


def note_guid(key: str, aliases: dict[str, str]) -> str:
    return genanki.guid_for(GUID_NAMESPACE, origins(aliases).get(key, key))


def read_json(path: Path, default: object) -> object:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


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


def build_deck(data_dir: Path, build_dir: Path, output: Path) -> Built:
    rules = read_rules(data_dir / RULES)
    deck_rules = read_deck_rules(data_dir / DECK_RULES)
    check_rules(deck_rules, rules)
    questions = json.loads((data_dir / QUESTIONS).read_text(encoding="utf-8"))["rules"]
    aliases = read_json(data_dir / GUID_ALIASES, {})
    drills = read_json(data_dir / DRILLS, {"rules": {}})["rules"]
    media = MediaLibrary(data_dir, build_dir)
    deck = genanki.Deck(DECK_ID, DECK_NAME, description())
    forms = genanki.Deck(FORMS_DECK_ID, FORMS_DECK_NAME)
    conjugation = genanki.Deck(CONJUGATION_DECK_ID, CONJUGATION_DECK_NAME)
    groups = {drill: genanki.Deck(group.deck_id, group.deck_name) for drill, group in FORM_GROUPS.items()}
    keys = []
    for deck_rule in ordered(deck_rules, rules):
        found = questions.get(deck_rule.id, {})
        cards = {
            prompt.type: card_questions(prompt, chosen, media)
            for prompt in deck_rule.prompts
            if (chosen := checked_questions(deck_rule, prompt, found.get(prompt.type.value, [])))
        }
        if not cards:
            continue
        sources = [rules[slug] for slug in deck_rule.dutch_fluency]
        first = sources[0]
        fields = [
            html.escape(first.title), deck_rule.id, first.level, first.chapter, explanation(sources), rule_source(sources),
            *(cards.get(type_, "") for type_ in CARD_NAMES),
        ]
        tags = [tag(LEVEL_TAGS, first.level), tag(CHAPTER_TAGS, first.chapter), tag(RULE_TAGS, deck_rule.id)]
        deck.add_note(genanki.Note(model=MODEL, fields=fields, guid=note_guid(deck_rule.id, aliases), tags=tags, due=len(keys)))
        keys.append(deck_rule.id)
    for deck_rule in ordered(deck_rules, rules):
        sources = [rules[slug] for slug in deck_rule.dutch_fluency]
        built = drills.get(deck_rule.id, {})
        for drill in FORM_GROUPS:
            for item in built.get(drill.value, []):
                key, note = form_note(drill, item, rules, aliases, media)
                note.due = len(keys)
                groups[drill].add_note(note)
                keys.append(key)
        notes = [
            note for conjunction, items in built.get(Drill.CONJUNCTIONS.value, {}).items()
            if (note := conjunction_note(deck_rule, sources, conjunction, items, aliases, media))
        ]
        for key, note in notes:
            note.due = len(keys)
            forms.add_note(note)
            keys.append(key)
        for verb in built.get(Drill.CONJUGATION.value, []):
            key, note = conjugation_note(verb, sources[0].chapter, aliases, media)
            note.due = len(keys)
            conjugation.add_note(note)
            keys.append(key)
    recorded = read_json(data_dir / NOTE_KEYS, [])
    removed = [key for key in recorded if key not in keys and key not in aliases]
    (data_dir / NOTE_KEYS).write_text(json.dumps(sorted(set(recorded) | set(keys)), indent=2) + "\n", encoding="utf-8")
    build_dir.mkdir(parents=True, exist_ok=True)
    package = genanki.Package([deck, forms, conjugation, *groups.values()])
    package.media_files = sorted(media.files)
    package.write_to_file(output)
    return Built(len(keys), removed, len(media.silent))
