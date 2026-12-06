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
ANSWER = re.compile(r"\{\{a::(.+?)\}\}")
MARKER = re.compile(r"\{\{|\}\}")
KEY = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+){0,5}$")
DUTCH = re.compile(r"_([^_]+)_")

INSTRUCTIONS = """You write question cards for Anki from one Dutch grammar rule, and link practice questions to the part of
the rule they practise. The rule is written in English for learners of Dutch; Dutch words are between underscores.

You get the rule's title, the items of its pattern section numbered from 0 (item 0 is usually the whole rule in one
sentence), the question patterns the deck practises the rule with, each with a few sample questions, and the titles of
the deck's other rules.

1. Cards. Choose the items worth knowing by heart: a rule, a condition, an exception, or a case where something never
   happens, that a learner can apply to new words. Leave out items that only repeat another item with examples, only
   point to another page, or only describe how something sounds without a rule to apply. Most rules give 2 to 5 cards;
   give none rather than a weak one. Leave out a point that belongs to one of the other rules; cards stay on what this
   rule adds.
   For each card, write a question in English that the item answers, and mark the answer in the item.
   - The question stands on its own: someone who knows the rule can answer it without seeing the item or the rule's
     title (the front doesn't show it), and only one answer fits. Name the situation the rule is about, not the
     item's wording (never _What does the rule say about...?_).
   - It asks what a learner needs while speaking or writing Dutch: when something happens, before or after what,
     which form, letter or word to use. Phrase it as the doubt a learner has in the moment (_A word ends in a t sound:
     how do you know whether to write d or t?_). Not what a grammar term means (not _What is an open syllable?_), and
     not one word from the item (not _How do you pronounce hondje?_): name the kind of word, ending or sentence
     instead.
   - No card whose answer can be guessed: no yes/no questions, and no answers like "no change", "it stays the same" or
     "the spelling stays the same". When the action is obvious (double it, keep it), ask the condition instead (before
     which ending, after which vowel, in which clause: _Before which kind of ending does the consonant after a
     stressed short vowel double?_).
   - Don't let the question contain its own answer.
   - Ask about one thing. A list of the same kind (endings, letters, words) is one answer, asked whole. Separate rules
     in one item make separate cards. Two sides of one contrast (one letter here, two letters there) are one card with
     two marked parts, never two cards that answer each other.
   - When the item only gives an example of a group (_a few things, like..._), ask for "one" of them, or leave it out;
     never ask as if the example were the whole answer.
   - Use the item's exact scope: if the rule only covers some cases (long _a_, _e_, _o_ and _u_, not every long
     vowel), the question names that scope.
   - When two items are the two sides of one rule (the t stays before _hij_; the t drops before _jij_), make one card,
     on the exception: the side learners get wrong.
   - No card whose answer is "always", "whatever comes before it", "both" or "everywhere"; ask about the exception
     instead. No card that follows directly from another card of the same rule.
   - Ask "which" for a list only when the list is complete; if it leaves members out, ask for "one" of them or leave
     the card out.
   - When the learner chooses between two words, name both in the question (_want_ or _omdat_?), so no third word
     fits.
   - One question per card. Two parts only for the two sides of one contrast, and both parts the same kind of answer
     (two letters, two places, two conditions).
   - Keep Dutch words between underscores, and don't give away the answer in a Dutch example.
   Mark the answer by copying the item exactly, character for character, and wrapping only the words that answer the
   question in {{a::...}}: not the words the question already says (in _say d as t_, mark only _t_), and not a whole
   example sentence when the answer is one part of it (mark _op te bellen_, not the sentence). Use one span, or two
   only when the answer has two parts in different places (one {{a::_a_}} here, {{a::_aa_}} there). Never change,
   add or drop any other character.
   Give each card a key: 2 to 6 lowercase words or numbers joined by hyphens, naming what the card asks. When a
   previous version lists a key for the same idea, reuse it.
2. Patterns. For each question pattern, give the number of the item that states the rule the questions apply: prefer
   the item that states the rule over one that only lists examples of it. Give null when no item states a rule that
   decides every sample of the pattern."""

TRANSLATED_INSTRUCTIONS = """You carry English question cards for Anki over to their {name} translation. Each card asks a
question about one item of a Dutch grammar rule, written in English for learners of Dutch, and marks the answer in that
item; you get the English card and the same item of the rule's {name} translation. Dutch words are between underscores.

For each card:
- Translate the question into {name}, as a natural question for an adult learner. Keep every Dutch word between
  underscores exactly as it is in the English question.
- Copy the {name} item exactly, character for character, and wrap in {{{{a::...}}}} the part that translates what the
  English card marks, with as many marks as the English card. A marked Dutch word stays the same Dutch word. Never
  change, add or drop any other character.
Keep each card's key."""

CARD = {
    "type": "object",
    "properties": {
        "item": {"type": "integer"}, "key": {"type": "string"}, "question": {"type": "string"}, "answer": {"type": "string"},
    },
    "required": ["item", "key", "question", "answer"],
    "additionalProperties": False,
}

SCHEMA = {
    "type": "object",
    "properties": {
        "cards": {"type": "array", "items": CARD},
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

TRANSLATED_SCHEMA = {
    "type": "object",
    "properties": {
        "cards": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"key": {"type": "string"}, "question": {"type": "string"}, "answer": {"type": "string"}},
                "required": ["key", "question", "answer"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["cards"],
    "additionalProperties": False,
}


class PointsError(Exception):
    pass


@dataclass(frozen=True)
class Point:
    key: str
    item: int
    question: str
    answer: str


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
class TranslatedCard:
    question: str
    answer: str


@dataclass(frozen=True)
class TranslatedPoints:
    source: str
    instructions: str
    cards: dict[str, TranslatedCard]

    @classmethod
    def from_dict(cls, item: dict) -> "TranslatedPoints":
        return cls(item["source"], item["instructions"], {key: TranslatedCard(**card) for key, card in item["cards"].items()})


def marks(answer: str) -> list[str]:
    return ANSWER.findall(answer)


def card_problems(key: str, question: str, answer: str, item: str) -> list[str]:
    found = []
    if not question.strip().endswith(("?", "؟")) or MARKER.search(question):
        found.append(f"card {key} needs a plain question ending in a question mark")
    if not marks(answer) or len(MARKER.findall(answer)) != 2 * len(marks(answer)):
        found.append(f"card {key} needs its answer marked as {{{{a::...}}}}")
    elif ANSWER.sub(r"\1", answer) != item:
        found.append(f"card {key} changes its item instead of copying it exactly")
    return found


@dataclass(frozen=True)
class Task:
    rule_id: str
    rule: Rule
    samples: dict[str, list[dict]]
    others: tuple[str, ...] = ()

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
            "other_rules": list(self.others),
        }
        if previous:
            task["previous"] = [{"key": point.key, "question": point.question, "answer": point.answer} for point in previous.points]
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
            found += card_problems(card["key"], card["question"], card["answer"], items[card["item"]])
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
        cards = sorted(result["cards"], key=lambda card: card["item"])
        points = tuple(Point(card["key"], card["item"], card["question"].strip(), card["answer"]) for card in cards)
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
        cards = [
            {"key": point.key, "question": point.question, "answer": point.answer, "translated_item": self.items[point.item]}
            for point in self.english.points
        ]
        return json.dumps({"cards": cards}, ensure_ascii=False, indent=1)

    def problems(self, result: dict) -> list[str]:
        english = {point.key: point for point in self.english.points}
        given = {card["key"] for card in result["cards"]}
        found = [f"card {key} is missing" for key in english if key not in given]
        for card in result["cards"]:
            if (point := english.get(card["key"])) is None:
                found.append(f"card {card['key']} isn't one of the cards given")
                continue
            found += card_problems(card["key"], card["question"], card["answer"], self.items[point.item])
            if len(marks(card["answer"])) != len(marks(point.answer)):
                found.append(f"card {card['key']} needs {len(marks(point.answer))} marked answers, like the English card")
            missing = Counter(DUTCH.findall(point.question)) - Counter(DUTCH.findall(card["question"]))
            if missing:
                found.append(f"card {card['key']} changes or drops Dutch in its question: " + ", ".join(sorted(missing)))
        return found

    def accepted(self, result: dict, instructions: str) -> TranslatedPoints:
        if found := self.problems(result):
            raise PointsError(f"{self.rule_id}: " + "; ".join(found))
        cards = {card["key"]: TranslatedCard(card["question"].strip(), card["answer"]) for card in result["cards"]}
        return TranslatedPoints(self.source, instructions, cards)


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


def translated_cards(kind: Kind, tasks: list[TranslationTask]) -> dict[str, dict[str, TranslatedCard]]:
    records = kind.read()
    return {task.rule_id: records[task.rule_id].cards for task in tasks if kind.current(records.get(task.rule_id), task)}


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
