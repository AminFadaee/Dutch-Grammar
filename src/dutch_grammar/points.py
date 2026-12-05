import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.markdown import pattern_items
from dutch_grammar.translate import EFFORT, FALLBACK_BETA, MODEL, TRANSLATIONS, WORKERS, Language, Translation, digest, fingerprint, plain

POINTS = "points.json"
ATTEMPTS = 2
SAMPLES_PER_PATTERN = 3
CLOZE = re.compile(r"\{\{c1::(.+?)\}\}")
ANY_CLOZE = re.compile(r"\{\{c\d+::")
KEY = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+){0,5}$")

INSTRUCTIONS = """You turn one Dutch grammar rule into short cloze cards for Anki, and link practice questions to the part of
the rule they practise. The rule is written in English for learners of Dutch; Dutch words are between underscores.

You get the rule's title, the items of its pattern section numbered from 0 (item 0 is usually the whole rule in one
sentence), and the question patterns the deck practises the rule with, each with a few sample questions.

1. Cards. Choose the items worth memorising: a rule, a condition, an exception, or a case where something never
   happens, that a learner can apply to new words. Leave out items that only repeat another item with examples, only
   point to another page, or only describe how something sounds without a rule to apply. Most rules give 2 to 5 cards;
   give none rather than a weak one.
   For each card, copy the item exactly, character for character, and wrap the one thing the learner must recall in
   {{c1::...}}. Use two spans only for a pair that only makes sense together (d becomes _t_ and b becomes _p_). When
   an item lists several things of the same kind (endings, letters, words, exceptions), hide the whole list in one
   span: one card for the list, not one per member, since the members left showing would give each other away. When
   an item holds separate rules, make a card for each, from the same item. Blank the key of the rule (the condition, the
   ending, the letter or word that changes), not a whole sentence and not an English translation. A Dutch example may
   be blanked when it is the form the rule produces (_auto's_), but not the only Dutch word the learner would need to
   work it out. Never change, add or drop any other character.
   Give each card a key: 2 to 6 lowercase words or numbers joined by hyphens, naming what the card tests. When a
   previous version lists a key for the same idea, reuse it.
2. Patterns. For each question pattern, give the number of the item that states the rule the questions apply: prefer
   the item that states the rule over one that only lists examples of it. Give null when no item states a rule that
   decides every sample of the pattern."""

TRANSLATED_INSTRUCTIONS = """You carry English cloze cards for Anki over to their {name} translation. Each card blanks part
of one item of a Dutch grammar rule, written in English for learners of Dutch; you get the English card and the same
item of the rule's {name} translation. Dutch words are between underscores.

For each card, copy the {name} item exactly, character for character, and wrap in {{{{c1::...}}}} the part that
translates what the English card blanks, with as many blanks as the English card. A blanked Dutch word stays the same
Dutch word. Never change, add or drop any other character. Keep each card's key."""

TRANSLATED_SCHEMA = {
    "type": "object",
    "properties": {
        "cards": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"key": {"type": "string"}, "cloze": {"type": "string"}},
                "required": ["key", "cloze"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["cards"],
    "additionalProperties": False,
}

SCHEMA = {
    "type": "object",
    "properties": {
        "cards": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"item": {"type": "integer"}, "key": {"type": "string"}, "cloze": {"type": "string"}},
                "required": ["item", "key", "cloze"],
                "additionalProperties": False,
            },
        },
        "patterns": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"pattern": {"type": "string"}, "item": {"type": ["integer", "null"]}},
                "required": ["pattern", "item"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["cards", "patterns"],
    "additionalProperties": False,
}


class PointsError(Exception):
    pass


@dataclass(frozen=True)
class Point:
    key: str
    item: int
    cloze: str


@dataclass(frozen=True)
class RulePoints:
    source: str
    instructions: str
    points: tuple[Point, ...]
    patterns: dict[str, int | None]

    def item_for(self, pattern: str | None) -> int | None:
        return self.patterns.get(pattern) if pattern else None

    @classmethod
    def from_dict(cls, item: dict) -> "RulePoints":
        return cls(item["source"], item["instructions"], tuple(Point(**point) for point in item["points"]), item["patterns"])


@dataclass(frozen=True)
class TranslatedPoints:
    source: str
    instructions: str
    clozes: dict[str, str]

    @classmethod
    def from_dict(cls, item: dict) -> "TranslatedPoints":
        return cls(**item)


def blanks(cloze: str) -> list[str]:
    return CLOZE.findall(cloze)


def cloze_problems(key: str, cloze: str, item: str) -> list[str]:
    if not blanks(cloze) or len(ANY_CLOZE.findall(cloze)) != len(blanks(cloze)):
        return [f"card {key} needs its blanks written as {{{{c1::...}}}}"]
    if CLOZE.sub(r"\1", cloze) != item:
        return [f"card {key} changes its item instead of copying it exactly"]
    return []


@dataclass(frozen=True)
class Task:
    rule_id: str
    rule: Rule
    samples: dict[str, list[dict]]

    @property
    def items(self) -> list[str]:
        return pattern_items(plain(self.rule.details))

    @property
    def source(self) -> str:
        return digest(json.dumps({"items": self.items, "patterns": sorted(self.samples)}, ensure_ascii=False))

    def content(self, previous: RulePoints | None) -> str:
        task = {
            "title": self.rule.title,
            "items": [{"number": number, "text": text} for number, text in enumerate(self.items)],
            "patterns": [{"pattern": pattern, "samples": samples} for pattern, samples in sorted(self.samples.items())],
        }
        if previous:
            task["previous"] = [{"key": point.key, "cloze": point.cloze} for point in previous.points]
        return json.dumps(task, ensure_ascii=False, indent=1)

    def problems(self, result: dict) -> list[str]:
        items, found = self.items, []
        keys = Counter(card["key"] for card in result["cards"])
        found += [f"key {key} is used twice" for key, times in keys.items() if times > 1]
        for card in result["cards"]:
            if not 0 <= card["item"] < len(items):
                found.append(f"card {card['key']} names item {card['item']}, which doesn't exist")
                continue
            if not KEY.match(card["key"]):
                found.append(f"key {card['key']} isn't 2 to 6 lowercase words joined by hyphens")
            found += cloze_problems(card["key"], card["cloze"], items[card["item"]])
        named = {entry["pattern"] for entry in result["patterns"]}
        found += [f"pattern {pattern} is missing" for pattern in sorted(set(self.samples) - named)]
        found += [f"pattern {pattern} isn't one of the patterns given" for pattern in sorted(named - set(self.samples))]
        found += [
            f"pattern {entry['pattern']} names item {entry['item']}, which doesn't exist"
            for entry in result["patterns"] if entry["item"] is not None and not 0 <= entry["item"] < len(items)
        ]
        return found

    def accepted(self, result: dict, instructions: str) -> RulePoints:
        if found := self.problems(result):
            raise PointsError(f"{self.rule_id}: " + "; ".join(found))
        points = tuple(Point(card["key"], card["item"], card["cloze"]) for card in sorted(result["cards"], key=lambda card: card["item"]))
        patterns = {entry["pattern"]: entry["item"] for entry in sorted(result["patterns"], key=lambda entry: entry["pattern"])}
        return RulePoints(self.source, instructions, points, patterns)


@dataclass(frozen=True)
class TranslationTask:
    rule_id: str
    english: RulePoints
    items: list[str]

    @property
    def source(self) -> str:
        cards = [asdict(point) for point in self.english.points]
        return digest(json.dumps({"cards": cards, "items": self.items}, ensure_ascii=False))

    def content(self, previous: TranslatedPoints | None) -> str:
        cards = [{"key": point.key, "english": point.cloze, "translated_item": self.items[point.item]} for point in self.english.points]
        return json.dumps({"cards": cards}, ensure_ascii=False, indent=1)

    def problems(self, result: dict) -> list[str]:
        english = {point.key: point for point in self.english.points}
        given = {card["key"] for card in result["cards"]}
        found = [f"card {key} is missing" for key in english if key not in given]
        for card in result["cards"]:
            if (point := english.get(card["key"])) is None:
                found.append(f"card {card['key']} isn't one of the cards given")
                continue
            found += cloze_problems(card["key"], card["cloze"], self.items[point.item])
            if len(blanks(card["cloze"])) != len(blanks(point.cloze)):
                found.append(f"card {card['key']} needs {len(blanks(point.cloze))} blanks, like the English card")
        return found

    def accepted(self, result: dict, instructions: str) -> TranslatedPoints:
        if found := self.problems(result):
            raise PointsError(f"{self.rule_id}: " + "; ".join(found))
        return TranslatedPoints(self.source, instructions, {card["key"]: card["cloze"] for card in result["cards"]})


@dataclass(frozen=True)
class Kind:
    path: Path
    instructions: str
    schema: dict
    record: type

    @property
    def fingerprint(self) -> str:
        return digest(f"{MODEL}\n{self.instructions}")

    def read(self) -> dict:
        if not self.path.exists():
            return {}
        rules = json.loads(self.path.read_text(encoding="utf-8"))["rules"]
        return {rule_id: self.record.from_dict(item) for rule_id, item in rules.items()}

    def write(self, records: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {"model": MODEL, "rules": {rule_id: asdict(records[rule_id]) for rule_id in sorted(records)}}
        self.path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def current(self, record, task) -> bool:
        return record is not None and record.source == task.source and record.instructions == self.fingerprint

    def outdated(self, tasks: list, records: dict) -> list:
        return [task for task in tasks if task.items and not self.current(records.get(task.rule_id), task)]


def points_kind(data_dir: Path) -> Kind:
    return Kind(data_dir / POINTS, INSTRUCTIONS, SCHEMA, RulePoints)


def translated_kind(data_dir: Path, language: Language, glossary: str) -> Kind:
    instructions = TRANSLATED_INSTRUCTIONS.format(name=language.name) + (f"\n\n{glossary}" if glossary else "")
    return Kind(data_dir / TRANSLATIONS / f"{language.code}.points.json", instructions, TRANSLATED_SCHEMA, TranslatedPoints)


def samples(questions: dict) -> dict[str, list[dict]]:
    found: dict[str, list[dict]] = {}
    for items in questions.values():
        for item in items:
            pattern = item.get("facts", {}).get("pattern")
            if pattern and len(found.setdefault(pattern, [])) < SAMPLES_PER_PATTERN:
                start, end = item["span"]
                sample = {"question": item["question"], "marked": item["question"][start:end], "answer": item["accept"][0]}
                if item.get("correct") is not None:
                    sample["mistake"] = item["facts"].get("mistake")
                if item.get("given"):
                    sample["given"] = ": ".join(item["given"])
                found[pattern].append(sample)
    return found


def read_points(data_dir: Path) -> dict[str, RulePoints]:
    return points_kind(data_dir).read()


def translation_tasks(
    points: dict[str, RulePoints], translations: dict[str, Translation], sources: dict[str, Rule],
) -> list[TranslationTask]:
    tasks = []
    for rule_id, english in sorted(points.items()):
        rule = sources[rule_id]
        translation = translations.get(rule.slug)
        if translation and translation.source == fingerprint(rule):
            items = pattern_items(translation.details)
            if len(items) == len(pattern_items(plain(rule.details))):
                tasks.append(TranslationTask(rule_id, english, items))
    return tasks


def translated_clozes(kind: Kind, tasks: list[TranslationTask]) -> dict[str, dict[str, str]]:
    records = kind.read()
    return {task.rule_id: records[task.rule_id].clozes for task in tasks if kind.current(records.get(task.rule_id), task)}


class Writer:
    def __init__(self, kind: Kind):
        import anthropic

        self.client = anthropic.Anthropic()
        self.kind = kind
        self.usage = Counter()

    def request(self, content: str, feedback: list[str]) -> dict:
        if feedback:
            content += "\n\nA previous answer had these problems; avoid them:\n" + "\n".join(feedback)
        response = self.client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            betas=[FALLBACK_BETA],
            fallbacks="default",
            system=self.kind.instructions,
            messages=[{"role": "user", "content": content}],
            output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": self.kind.schema}},
        )
        self.usage.update(input=response.usage.input_tokens, output=response.usage.output_tokens)
        if response.stop_reason != "end_turn":
            raise PointsError(f"stopped with {response.stop_reason}")
        return json.loads(next(block.text for block in response.content if block.type == "text"))

    def __call__(self, task, previous):
        import anthropic

        feedback = []
        try:
            for _ in range(ATTEMPTS):
                result = self.request(task.content(previous), feedback)
                if not (feedback := task.problems(result)):
                    return task.accepted(result, self.kind.fingerprint)
        except (PointsError, anthropic.APIError) as error:
            return f"{task.rule_id}: {error}"
        return f"{task.rule_id}: " + "; ".join(feedback)


def write_with_claude(kind: Kind, tasks: list) -> tuple[int, list[str], Counter]:
    records = kind.read()
    wanted = kind.outdated(tasks, records)
    writer, failed = Writer(kind), []
    with ThreadPoolExecutor(WORKERS) as pool:
        for task, outcome in zip(wanted, pool.map(lambda task: writer(task, records.get(task.rule_id)), wanted)):
            if isinstance(outcome, str):
                failed.append(outcome)
            else:
                records[task.rule_id] = outcome
                kind.write(records)
    return len(wanted) - len(failed), failed, writer.usage


def export_tasks(kind: Kind, tasks: list, directory: Path) -> int:
    records = kind.read()
    wanted = kind.outdated(tasks, records)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "instructions.md").write_text(
        kind.instructions + "\n\nAnswer with JSON matching this schema:\n" + json.dumps(kind.schema, indent=1) + "\n", encoding="utf-8",
    )
    for task in wanted:
        (directory / f"{task.rule_id}.task.json").write_text(task.content(records.get(task.rule_id)) + "\n", encoding="utf-8")
    return len(wanted)


def import_results(kind: Kind, tasks: list, directory: Path) -> tuple[int, list[str]]:
    records, done, failed = kind.read(), 0, []
    for task in tasks:
        path = directory / f"{task.rule_id}.result.json"
        if not path.exists():
            continue
        try:
            records[task.rule_id] = task.accepted(json.loads(path.read_text(encoding="utf-8")), kind.fingerprint)
            done += 1
        except (PointsError, json.JSONDecodeError, KeyError, TypeError) as error:
            failed.append(f"{task.rule_id}: {error}")
    kind.write(records)
    return done, failed
