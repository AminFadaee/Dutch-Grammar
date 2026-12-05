import json
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from dutch_grammar.dutch_fluency import LICENSE, Rule
from dutch_grammar.given import Given
from dutch_grammar.questions import QuestionType


class StaleRuleError(ValueError):
    pass


class Drill(Enum):
    SIMPLE_PAST = "simple-past"
    PARTICIPLES = "participles"
    CONJUNCTIONS = "conjunctions"
    CONJUGATION = "conjugation"
    CLOCK = "clock"
    NUMBERS = "numbers"
    CALENDAR = "calendar"
    PRONOUNS = "pronouns"
    DEMONSTRATIVES = "demonstratives"
    QUESTION_WORDS = "question-words"
    ALPHABET = "alphabet"
    SPELLING = "spelling"
    PLURALS = "plurals"
    REFLEXIVES = "reflexives"
    DT = "dt"
    SEPARABLE = "separable"
    MAIN_CONJUNCTIONS = "main-conjunctions"
    ADJECTIVES = "adjectives"
    IRREGULAR_COMPARISON = "irregular-comparison"


@dataclass(frozen=True)
class Prompt:
    type: QuestionType
    instruction: str
    translated: bool = False
    reviewed: bool = False
    max_per_group: int | None = None
    given: Given | None = None
    heard: bool = False


@dataclass(frozen=True)
class DeckRule:
    id: str
    dutch_fluency: tuple[str, ...]
    prompts: tuple[Prompt, ...]
    drills: tuple[Drill, ...] = ()
    careful_audio: bool = False
    adopts: tuple[str, ...] = ()


def read_deck_rules(path: Path) -> list[DeckRule]:
    return [
        DeckRule(
            item["id"],
            tuple(item["dutch_fluency"]),
            tuple(
                Prompt(
                    QuestionType(prompt["type"]), prompt["instruction"], prompt.get("translated", False), prompt.get("reviewed", False),
                    prompt.get("max_per_group"), Given(prompt["given"]) if "given" in prompt else None, prompt.get("heard", False),
                )
                for prompt in item["questions"]
            ),
            tuple(Drill(drill) for drill in item.get("drills", [])),
            item.get("audio") == "careful",
            tuple(item.get("adopts", [])),
        )
        for item in json.loads(path.read_text(encoding="utf-8"))
    ]


def read_rules(path: Path) -> dict[str, Rule]:
    return {item["slug"]: Rule(**item) for item in json.loads(path.read_text(encoding="utf-8"))["rules"]}


def duplicates(items: list[str]) -> list[str]:
    return sorted({item for item in items if items.count(item) > 1})


def check_rules(deck_rules: list[DeckRule], rules: dict[str, Rule]) -> None:
    problems = []
    for deck_rule in deck_rules:
        for slug in deck_rule.dutch_fluency:
            if slug not in rules:
                problems.append(f"{deck_rule.id} names {slug}, which Dutch Fluency no longer lists")
            elif rules[slug].license != LICENSE:
                problems.append(f"{slug} is licensed {rules[slug].license}, not {LICENSE}")
        problems += [
            f"{deck_rule.id} lists {type_} twice" for type_ in duplicates([prompt.type.value for prompt in deck_rule.prompts])
        ]
    problems += [f"{id_} is listed twice" for id_ in duplicates([deck_rule.id for deck_rule in deck_rules])]
    if problems:
        raise StaleRuleError("\n".join(problems))
