import dataclasses
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from enum import Enum
from itertools import zip_longest

from dutch_grammar.tatoeba import Pair, Sentence
from dutch_grammar.text import replace, tokenize
from dutch_grammar.vocabulary import Vocabulary

GAP = "___"
MAX_WORDS = 12
MIN_PREFERRED_WORDS = 4


class QuestionType(Enum):
    CHANGE_FORM = "change-form"
    CHOOSE = "choose"
    ORDER = "order"
    FILL_GAP = "fill-gap"
    COMBINE = "combine"
    FIND_MISTAKE = "find-mistake"
    LISTEN = "listen"


@dataclass(frozen=True)
class Question:
    sentence: Sentence
    translation: Sentence
    question: str
    span: tuple[int, int]
    accept: tuple[str, ...]
    group: str
    options: tuple[str, ...] = ()
    words: tuple[str, ...] = ()
    facts: dict[str, str] = field(default_factory=dict)
    correct: bool | None = None
    spoken: str | None = None
    given: tuple[str, str] | None = None
    heard: str | None = None

    @property
    def audio_text(self) -> str:
        return self.spoken or self.sentence.text

    @property
    def answer_span(self) -> tuple[int, int]:
        return self.span[0], self.span[0] + len(self.accept[0])

    def problems(self) -> list[str]:
        found = []
        start, end = self.span
        if self.correct:
            if self.question != self.sentence.text:
                found.append("a correct question isn't the sentence itself")
            if self.question[start:end] != self.accept[0]:
                found.append("a correct question doesn't mark its answer")
            return found
        if replace(self.question, start, end, self.accept[0]) != self.sentence.text:
            found.append("the answer doesn't turn the question back into the sentence")
        if self.question == self.sentence.text:
            found.append("the question is the sentence itself")
        if self.options and not any(same(answer, option) for answer in self.accept for option in self.options):
            found.append("no option is the answer")
        if self.words:
            words = sorted(word.lower() for word in self.words)
            if any(sorted(answer.lower().split()) != words for answer in self.accept):
                found.append("the words don't make up every accepted answer")
            if " ".join(self.words).lower() in {answer.lower() for answer in self.accept}:
                found.append("the words are already in an accepted order")
        return found


def same(first: str, second: str) -> bool:
    return first.casefold() == second.casefold()


Generator = Callable[[Pair], Question | None]


def generate(pairs: Iterable[Pair], generator: Generator) -> tuple[list[Question], list[str]]:
    questions, rejected = [], []
    for pair in pairs:
        if len(tokenize(pair.dutch.text)) > MAX_WORDS:
            continue
        question = generator(pair)
        if question is None:
            continue
        if problems := question.problems():
            rejected.append(f"{pair.dutch.id} {pair.dutch.text}: {'; '.join(problems)}")
        else:
            questions.append(question)
    return questions, rejected


def rank_key(question: Question, vocabulary: Vocabulary) -> tuple:
    tokens = tokenize(question.sentence.text)
    return vocabulary.unknown(tokens), len(tokens) < MIN_PREFERRED_WORDS, len(tokens), question.sentence.id


def capped(questions: list[Question], vocabulary: Vocabulary, per_group: int) -> list[Question]:
    seen, kept = Counter(), []
    for question in sorted(questions, key=lambda question: rank_key(question, vocabulary)):
        seen[question.group] += 1
        if seen[question.group] <= per_group:
            kept.append(question)
    return kept


def select(
    questions: list[Question], vocabulary: Vocabulary, limit: int, used: set[int] = frozenset(), per_group: int | None = None,
    known: Callable[[Question], bool] | None = None,
) -> list[Question]:
    if per_group:
        questions = capped(questions, vocabulary, per_group)
    fresh = [question for question in questions if question.sentence.id not in used]
    if len(fresh) >= limit:
        questions = fresh
    if all(question.correct is None for question in questions):
        return round_robin(questions, vocabulary, limit, known)
    wrong = round_robin([question for question in questions if question.correct is False], vocabulary, limit // 2, known)
    right = round_robin([question for question in questions if question.correct], vocabulary, limit - len(wrong), known)
    return right + wrong


def round_robin(questions: list[Question], vocabulary: Vocabulary, limit: int, known: Callable[[Question], bool] | None = None) -> list[Question]:
    def rank(question: Question) -> tuple:
        return (known is not None and not known(question), *rank_key(question, vocabulary))

    groups = defaultdict(list)
    for question in sorted(questions, key=rank):
        groups[question.group].append(question)
    queues = sorted(groups.values(), key=lambda group: rank(group[0]))
    by_pattern = defaultdict(list)
    for queue in queues:
        by_pattern[queue[0].facts.get("pattern", "")].append(queue)
    queues = [queue for batch in zip_longest(*by_pattern.values()) for queue in batch if queue]
    chosen = []
    while queues and len(chosen) < limit:
        for queue in queues:
            if queue and len(chosen) < limit:
                chosen.append(queue.pop(0))
        queues = [queue for queue in queues if queue]
    return chosen


def to_dict(question: Question) -> dict:
    return {
        "sentence": {"id": question.sentence.id, "text": question.sentence.text, "author": question.sentence.author},
        "translation": {"id": question.translation.id, "text": question.translation.text, "author": question.translation.author},
        "question": question.question,
        "span": list(question.span),
        "accept": list(question.accept),
        "group": question.group,
        "options": list(question.options),
        "words": list(question.words),
        "facts": question.facts,
        **({"correct": question.correct} if question.correct is not None else {}),
        **({"spoken": question.spoken} if question.spoken else {}),
        **({"given": list(question.given)} if question.given else {}),
        **({"heard": question.heard} if question.heard else {}),
    }


def from_dict(item: dict) -> Question:
    return Question(
        Sentence(**item["sentence"]),
        Sentence(**item["translation"]),
        item["question"],
        tuple(item["span"]),
        tuple(item["accept"]),
        item["group"],
        tuple(item.get("options", ())),
        tuple(item.get("words", ())),
        item.get("facts", {}),
        item.get("correct"),
        item.get("spoken"),
        tuple(item["given"]) if item.get("given") else None,
        item.get("heard"),
    )


class OrderIndex:
    def __init__(self, pairs: Iterable[Pair]):
        self.texts = defaultdict(dict)
        for pair in pairs:
            self.texts[sorted_words(pair.dutch.text)][pair.dutch.text] = meaning(pair.translation.text)

    def attested(self, question: Question) -> Question:
        if not question.words:
            return question
        start, end = question.span
        prefix, suffix = question.question[:start], question.question[end:]
        words = sorted(word.lower() for word in question.words)
        found = []
        same = self.texts.get(sorted_words(question.sentence.text), {})
        for text in sorted(same):
            if text == question.sentence.text or not text.startswith(prefix) or not text.endswith(suffix):
                continue
            if same[text] != meaning(question.translation.text):
                continue
            middle = text[len(prefix):len(text) - len(suffix)]
            if sorted(middle.lower().split()) == words and middle not in question.accept:
                found.append(middle)
        return dataclasses.replace(question, accept=(*question.accept, *found)) if found else question


def meaning(translation: str) -> str:
    return " ".join(word.lower() for word in translation.replace(",", " ").split()).strip(".!?")


def sorted_words(text: str) -> tuple[str, ...]:
    return (*sorted(token.lower for token in tokenize(text)), text.rstrip()[-1:])
