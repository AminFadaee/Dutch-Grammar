import hashlib
import json
import os
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.markdown import ITALIC, LINK

MODEL = "claude-sonnet-5-5"
EFFORT = "medium"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
TRANSLATIONS = "translations"
ATTEMPTS = 2
WORKERS = 4
RTL_LANGUAGES = {"ar", "fa", "he", "ur"}

INSTRUCTIONS = """You translate short Dutch grammar explanations, written in English for learners of Dutch, into {name}.

- Translate the English. Copy every fragment between underscores (_like this_) unchanged, underscores included: these
  are Dutch words and sentences, and must stay exactly as written.
- Keep the Markdown structure exactly: the same paragraphs, the same bullet lines starting with "- ", the same
  "> " quote lines, "#" headings and "|" table rows, in the same order, and **bold** where the English has it.
- Use the grammar terms a {name} speaker would meet in a Dutch course or grammar book written in {name}. Where a
  term has no settled equivalent, translate its meaning plainly.
- Where the text compares Dutch with English or another language, keep the comparison about that language, as
  written: translate the explanation, but keep quoted English words in English. Never turn it into a statement
  about {name}.
- Write for an adult learner: clear, natural and as short as the English. Do not add or drop information."""

SCHEMA = {
    "type": "object",
    "properties": {"summary": {"type": "string"}, "details": {"type": "string"}},
    "required": ["summary", "details"],
    "additionalProperties": False,
}


class TranslationError(Exception):
    pass


@dataclass(frozen=True)
class Language:
    code: str
    name: str

    @property
    def direction(self) -> str:
        return "rtl" if self.code in RTL_LANGUAGES else "ltr"


@dataclass(frozen=True)
class Translation:
    source: str
    instructions: str
    summary: str
    details: str


def plain(markdown: str) -> str:
    return LINK.sub(r"\1", markdown)


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def fingerprint(rule: Rule) -> str:
    return digest(f"{plain(rule.summary)}\n\n{plain(rule.details)}")


def instructions_fingerprint(glossary: str) -> str:
    return digest(f"{MODEL}\n{INSTRUCTIONS}\n{glossary}")


def blocks(markdown: str) -> list[str]:
    kinds = []
    for part in re.split(r"\n\s*\n", markdown.strip()):
        lines = part.strip().splitlines()
        if lines:
            kinds.append(next((mark for mark in ("#", "> ", "- ", "|") if lines[0].startswith(mark)), "p") + f"×{len(lines)}")
    return kinds


def problems(english: str, translated: str) -> list[str]:
    found = []
    missing = Counter(ITALIC.findall(english)) - Counter(ITALIC.findall(translated))
    if missing:
        found.append("Dutch changed or missing: " + ", ".join(sorted(missing)))
    if blocks(english) != blocks(translated):
        found.append(f"structure {blocks(english)} became {blocks(translated)}")
    return found


def path_for(data_dir: Path, language: Language) -> Path:
    return data_dir / TRANSLATIONS / f"{language.code}.json"


def read_glossary(data_dir: Path, language: Language) -> str:
    path = data_dir / TRANSLATIONS / f"{language.code}.glossary.md"
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""


def read_translations(data_dir: Path, language: Language) -> dict[str, Translation]:
    path = path_for(data_dir, language)
    if not path.exists():
        return {}
    rules = json.loads(path.read_text(encoding="utf-8"))["rules"]
    return {slug: Translation(**item) for slug, item in rules.items()}


def write_translations(data_dir: Path, language: Language, translations: dict[str, Translation]) -> None:
    path = path_for(data_dir, language)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "language": language.code, "name": language.name, "model": MODEL,
        "rules": {slug: vars(translations[slug]) for slug in sorted(translations)},
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def current(translations: dict[str, Translation], rule: Rule) -> Translation | None:
    found = translations.get(rule.slug)
    return found if found and found.source == fingerprint(rule) else None


def finished(translations: dict[str, Translation], rule: Rule, glossary: str) -> bool:
    found = current(translations, rule)
    return bool(found) and found.instructions == instructions_fingerprint(glossary)


@dataclass(frozen=True)
class Localization:
    language: Language
    translations: dict[str, Translation]
    points: dict[str, dict] = field(default_factory=dict)

    def texts(self, rules: list[Rule]) -> list[Translation] | None:
        found = [current(self.translations, rule) for rule in rules]
        return found if all(found) else None


def load_key(env_file: Path) -> None:
    if os.environ.get("ANTHROPIC_API_KEY") or not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        name, _, value = line.partition("=")
        if name.strip() == "ANTHROPIC_API_KEY":
            os.environ["ANTHROPIC_API_KEY"] = value.strip().strip("'\"")


def system_prompt(language: Language, glossary: str) -> str:
    return INSTRUCTIONS.format(name=language.name) + (f"\n\n{glossary}" if glossary else "")


def task_content(rule: Rule) -> str:
    return json.dumps({"summary": plain(rule.summary), "details": plain(rule.details)}, ensure_ascii=False)


def result_problems(rule: Rule, result: dict) -> list[str]:
    return problems(plain(rule.summary), result["summary"]) + problems(plain(rule.details), result["details"])


class Translator:
    def __init__(self, language: Language, glossary: str):
        import anthropic

        self.client = anthropic.Anthropic()
        self.language = language
        self.glossary = glossary
        self.system = system_prompt(language, glossary)
        self.usage = Counter()

    def request(self, rule: Rule, feedback: list[str]) -> dict:
        content = task_content(rule)
        if feedback:
            content += "\n\nA previous translation had these problems; avoid them:\n" + "\n".join(feedback)
        response = self.client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            betas=[FALLBACK_BETA],
            fallbacks="default",
            system=self.system,
            messages=[{"role": "user", "content": content}],
            output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": SCHEMA}},
        )
        self.usage.update(input=response.usage.input_tokens, output=response.usage.output_tokens)
        if response.stop_reason != "end_turn":
            raise TranslationError(f"{rule.slug}: stopped with {response.stop_reason}")
        return json.loads(next(block.text for block in response.content if block.type == "text"))

    def __call__(self, rule: Rule) -> Translation:
        feedback = []
        for _ in range(ATTEMPTS):
            result = self.request(rule, feedback)
            feedback = result_problems(rule, result)
            if not feedback:
                return Translation(fingerprint(rule), instructions_fingerprint(self.glossary), result["summary"], result["details"])
        raise TranslationError(f"{rule.slug}: " + "; ".join(feedback))


def translate(data_dir: Path, language: Language, rules: list[Rule], limit: int | None = None) -> tuple[int, list[str], Counter]:
    translations = read_translations(data_dir, language)
    glossary = read_glossary(data_dir, language)
    wanted = [rule for rule in rules if not finished(translations, rule, glossary)][:limit]
    translator = Translator(language, glossary)
    failed = []
    with ThreadPoolExecutor(WORKERS) as pool:
        for rule, outcome in zip(wanted, pool.map(lambda rule: attempt(translator, rule), wanted)):
            if isinstance(outcome, Translation):
                translations[rule.slug] = outcome
                write_translations(data_dir, language, translations)
            else:
                failed.append(outcome)
    return len(wanted) - len(failed), failed, translator.usage


def export_tasks(data_dir: Path, language: Language, rules: list[Rule], directory: Path) -> int:
    translations = read_translations(data_dir, language)
    glossary = read_glossary(data_dir, language)
    wanted = [rule for rule in rules if not finished(translations, rule, glossary)]
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "instructions.md").write_text(
        system_prompt(language, glossary) + "\n\nAnswer with JSON matching this schema:\n" + json.dumps(SCHEMA, indent=1) + "\n",
        encoding="utf-8",
    )
    for rule in wanted:
        (directory / f"{rule.slug}.task.json").write_text(task_content(rule) + "\n", encoding="utf-8")
    return len(wanted)


def import_results(data_dir: Path, language: Language, rules: list[Rule], directory: Path) -> tuple[int, list[str]]:
    translations = read_translations(data_dir, language)
    glossary = read_glossary(data_dir, language)
    done, failed = 0, []
    for rule in rules:
        path = directory / f"{rule.slug}.result.json"
        if not path.exists():
            continue
        try:
            result = json.loads(path.read_text(encoding="utf-8"))
            if found := result_problems(rule, result):
                failed.append(f"{rule.slug}: " + "; ".join(found))
                continue
        except (json.JSONDecodeError, KeyError, TypeError) as error:
            failed.append(f"{rule.slug}: {error}")
            continue
        translations[rule.slug] = Translation(fingerprint(rule), instructions_fingerprint(glossary), result["summary"], result["details"])
        done += 1
    write_translations(data_dir, language, translations)
    return done, failed


def attempt(translator: Translator, rule: Rule) -> Translation | str:
    import anthropic

    try:
        return translator(rule)
    except TranslationError as error:
        return str(error)
    except anthropic.APIError as error:
        return f"{rule.slug}: {error}"
