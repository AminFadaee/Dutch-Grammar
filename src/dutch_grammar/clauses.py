import random
import re
from dataclasses import dataclass

from dutch_grammar.lexicon import Clause as LexiconClause
from dutch_grammar.lexicon import Lexicon, Person
from dutch_grammar.past import SUBJECTS
from dutch_grammar.questions import GAP, Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, replace, tokenize

CONJUNCTIONS = ("dat", "omdat", "als", "toen", "terwijl", "hoewel", "of")
AFTER_A_VERB_ONLY = {"dat"}
PERFECT_AUXILIARIES = {"hebben", "zijn"}
AMBIGUOUS_NUMBER = {"ze", "zij"}
CLAUSE_END = re.compile(r"[,.!?;:]")
ABBREVIATION = re.compile(r"\b\w\.\w")
VERB_WORDS = {"hebben", "zijn", "worden", "kunnen", "moeten", "willen", "mogen", "zullen", "gaan", "komen", "blijven", "laten"}
OTHER_WORD_TYPES = {"adj", "adv", "noun", "particle", "prep", "num", "pron", "det", "conj", "intj", "name"}
WORD = re.compile(r"^[^\W\d_]+$")
MIN_WORDS, MAX_WORDS = 3, 6
MAX_CLUSTER = 3
SHUFFLES = 50


@dataclass(frozen=True)
class Clause:
    conjunction: Token
    start: int
    end: int
    words: list[Token]
    finite: Token
    accept: tuple[str, ...]


def plainly_verb(lexicon: Lexicon, word: str) -> bool:
    readings = lexicon.presents.get(word, []) + lexicon.pasts.get(word, []) + lexicon.participles.get(word, [])
    infinitives = {reading.verb.infinitive if hasattr(reading, "verb") else reading.infinitive for reading in readings}
    other = lexicon.parts_of_speech.get(word, set()) & OTHER_WORD_TYPES
    return not other or bool(infinitives & VERB_WORDS and not other & {"det", "pron"})


class ClauseFinder:
    def __init__(self, lexicon: Lexicon, conjunctions: tuple[str, ...] = CONJUNCTIONS):
        self.lexicon = lexicon
        self.conjunctions = conjunctions

    def find(self, pair: Pair) -> Clause | None:
        tokens = tokenize(pair.dutch.text)
        if ABBREVIATION.search(pair.dutch.text) or any(first.lower == second.lower for first, second in zip(tokens, tokens[1:])):
            return None
        for index, token in enumerate(tokens):
            if token.lower in self.conjunctions and (clause := self.clause(pair.dutch.text, tokens, index)):
                return clause
        return None

    def clause(self, text: str, tokens: list[Token], index: int) -> Clause | None:
        conjunction = tokens[index]
        if conjunction.lower in AFTER_A_VERB_ONLY and not (index > 0 and self.is_verb(tokens[index - 1].lower)):
            return None
        end = CLAUSE_END.search(text, conjunction.end)
        end = end.start() if end else len(text)
        if index == 0 and text[end:end + 1] != ",":
            return None
        words = [token for token in tokens[index + 1:] if token.end <= end]
        if not MIN_WORDS <= len(words) <= MAX_WORDS or words[0].lower not in SUBJECTS:
            return None
        if words[0].lower == "het" and self.lexicon.parts_of_speech.get(words[1].lower, set()) & {"noun", "adj"}:
            return None
        if any(token.lower in CONJUNCTIONS or not WORD.match(token.text) for token in words):
            return None
        start = words[0].start
        if text[start:end].split() != [token.text for token in words]:
            return None
        plural_subject = SUBJECTS[words[0].lower] is Person.PLURAL or words[0].lower in AMBIGUOUS_NUMBER
        cluster = self.final_cluster(words, plural_subject)
        if cluster is None:
            return None
        finite = next(token for token in cluster if self.definitely_finite(token.lower, plural_subject))
        answer = " ".join(token.text for token in words)
        return Clause(conjunction, start, end, words, finite, (answer, *self.alternatives(words, cluster)))

    def is_verb(self, word: str) -> bool:
        return self.lexicon.is_finite(word) or word in self.lexicon.participles

    def cluster_verb(self, word: str) -> bool:
        return self.is_verb(word) and plainly_verb(self.lexicon, word)

    def definitely_finite(self, word: str, plural_subject: bool) -> bool:
        if word in self.lexicon.pasts:
            return True
        return any(plural_subject or reading.person is not Person.PLURAL for reading in self.lexicon.presents.get(word, []))

    def final_cluster(self, words: list[Token], plural_subject: bool) -> list[Token] | None:
        size = 0
        while size < len(words) - 1 and self.cluster_verb(words[len(words) - 1 - size].lower):
            size += 1
        if not 1 <= size <= MAX_CLUSTER:
            return None
        body, cluster = words[:-size], words[-size:]
        if any(self.definitely_finite(token.lower, False) for token in body[1:]):
            return None
        if not any(self.definitely_finite(token.lower, plural_subject) for token in cluster):
            return None
        return cluster

    def alternatives(self, words: list[Token], cluster: list[Token]) -> list[str]:
        if len(cluster) != 2:
            return []
        first, second = (token.lower for token in cluster)
        participle, auxiliary = (first, second) if first in self.lexicon.participles else (second, first)
        readings = self.lexicon.presents.get(auxiliary, []) + self.lexicon.pasts.get(auxiliary, [])
        if participle not in self.lexicon.participles or not {reading.verb.infinitive for reading in readings} & PERFECT_AUXILIARIES:
            return []
        swapped = [*words[:-2], cluster[1], cluster[0]]
        return [" ".join(token.text for token in swapped)]


class ClauseQuestions(ClauseFinder):
    def __call__(self, pair: Pair) -> Question | None:
        clause = self.find(pair)
        if clause is None:
            return None
        shuffled = shuffle([token.text for token in clause.words], set(clause.accept), pair.dutch.id)
        if shuffled is None:
            return None
        question = replace(pair.dutch.text, clause.start, clause.end, GAP)
        return Question(
            pair.dutch, pair.translation, question, (clause.start, clause.start + len(GAP)), clause.accept,
            group=clause.conjunction.lower, words=tuple(shuffled), facts={"conjunction": clause.conjunction.lower},
        )


class OrderChoices(ClauseFinder):
    def __init__(self, lexicon: Lexicon, conjunction: str):
        super().__init__(lexicon, (conjunction,))

    def split_verb(self, word: str) -> tuple[str, str] | None:
        joined = [
            reading for reading in self.lexicon.presents.get(word, []) + self.lexicon.pasts.get(word, [])
            if reading.verb.particle and reading.clause is LexiconClause.SUBORDINATE
        ]
        forms = {
            (
                reading.verb.present_form(reading.person, LexiconClause.MAIN) if reading.person is not None
                else reading.verb.past_form(reading.number, LexiconClause.MAIN),
                reading.verb.particle,
            )
            for reading in joined
        }
        return forms.pop() if len(forms) == 1 and None not in next(iter(forms)) else None

    def __call__(self, pair: Pair) -> Question | None:
        clause = self.find(pair)
        if clause is None:
            return None
        subject, *rest = clause.words
        others = [token.text for token in rest if token is not clause.finite]
        split = self.split_verb(clause.finite.lower)
        if split:
            finite, particle = split
            main_order = " ".join([subject.text, finite, *others, particle])
        else:
            main_order = " ".join([subject.text, clause.finite.text, *others])
        if main_order in clause.accept:
            return None
        options = [clause.accept[0], main_order]
        random.Random(pair.dutch.id).shuffle(options)
        question = replace(pair.dutch.text, clause.start, clause.end, GAP)
        return Question(
            pair.dutch, pair.translation, question, (clause.start, clause.start + len(GAP)), clause.accept,
            group=clause.finite.lower, options=tuple(options), facts={"conjunction": clause.conjunction.lower, "wrong": main_order},
        )


def clause_end(text: str, start: int) -> int:
    found = CLAUSE_END.search(text, start)
    return found.start() if found else len(text)


def clause_words(text: str, tokens: list[Token], start: int) -> list[Token]:
    if start >= len(tokens):
        return []
    end = clause_end(text, tokens[start].start)
    return [token for token in tokens[start:] if token.end <= end]


def cluster_orders(lexicon: Lexicon, words: list[Token]) -> list[str]:
    first, second = words[-2].lower, words[-1].lower
    auxiliaries = {reading.verb.infinitive for reading in lexicon.presents.get(first, []) + lexicon.presents.get(second, [])}
    if not auxiliaries & PERFECT_AUXILIARIES or not {first, second} & set(lexicon.participles):
        return []
    return [" ".join(word.text for word in [*words[:-2], words[-1], words[-2]])]


def shuffle(words: list[str], accepted: set[str], seed: int) -> list[str] | None:
    generator = random.Random(seed)
    for _ in range(SHUFFLES):
        candidate = words[:]
        generator.shuffle(candidate)
        if " ".join(candidate) not in accepted:
            return candidate
    return None
