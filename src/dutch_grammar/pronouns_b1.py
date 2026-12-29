import dataclasses
import re

from dutch_grammar.past import DETERMINERS, SUBJECTS
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, tokenize
from dutch_grammar.word_order import WordOrder
from dutch_grammar.word_order_a2 import mistake_of

CLAUSE_END = re.compile(r"[,.!?;:]")
NOT_NOUNS = {"verb", "adj", "adv", "pron", "det", "prep", "conj", "num"}
FIXED_WITH_ELKAAR = {"verliefd": ("op", "met"), "wachten": ("op", "voor")}
MAX_BRACKET = 6
MAX_RELATIVE = 6


def clause_end(text: str, start: int) -> int:
    found = CLAUSE_END.search(text, start)
    return found.start() if found else len(text)


class EachOtherQuestions(WordOrder):
    def bracket(self, pair: Pair, tokens: list[Token], index: int) -> list[Token] | None:
        if index == 0 or "prep" in self.lexicon.parts_of_speech.get(tokens[index - 1].lower, set()):
            return None
        if not any(self.finite(token) for token in tokens[:index]):
            return None
        end = clause_end(pair.dutch.text, tokens[index].end)
        words = [token for token in tokens[index:] if token.end <= end]
        last = words[-1]
        if not 2 <= len(words) <= MAX_BRACKET or not (last.lower in self.lexicon.participles or last.lower in self.lexicon.verbs):
            return None
        if words[-2].lower in DETERMINERS | {"het"}:
            return None
        if any(self.finite(token) and token.lower not in self.lexicon.participles and token.lower not in self.lexicon.verbs for token in words[1:]):
            return None
        return words

    def cluster_orders(self, words: list[Token]) -> list[str]:
        first, second = words[-2].lower, words[-1].lower
        auxiliaries = {reading.verb.infinitive for reading in self.lexicon.presents.get(second, []) + self.lexicon.pasts.get(second, [])}
        if first not in self.lexicon.participles or not auxiliaries & {"hebben", "zijn"}:
            return []
        return [" ".join(word.text for word in [*words[:-2], words[-1], words[-2]])]

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        found = [index for index, token in enumerate(tokens) if token.lower in ("elkaar", "elkaars")]
        if len(found) != 1:
            return None
        index = found[0]
        token = tokens[index]
        words = self.bracket(pair, tokens, index) if token.lower == "elkaar" else None
        if not self.mistakes:
            if not words or len(words) < 3:
                return None
            question = self.order(pair, words, words[-1].lower, {"pattern": "elkaar before the final verb"})
            return question and dataclasses.replace(question, accept=(*question.accept, *self.cluster_orders(words)))
        options = []
        if words:
            moved = " ".join([*(word.text for word in words[1:]), token.text])
            options.append((words[0].start, words[-1].end, moved, words[-1].lower, "elkaar after the final verb"))
        if token.lower == "elkaars":
            options.append((token.start, token.end, "elkaar's", "elkaars", "elkaar's with an apostrophe"))
        if index >= 2 and tokens[index - 1].lower == "op":
            word = tokens[index - 2]
            verbs = {word.lower} | {reading.verb.infinitive for reading in self.lexicon.presents.get(word.lower, []) + self.lexicon.pasts.get(word.lower, [])}
            for head, (right, wrong) in FIXED_WITH_ELKAAR.items():
                if head in verbs:
                    options.append((tokens[index - 1].start, tokens[index - 1].end, wrong, head, f"{wrong} for {right}"))
        return mistake_of(self, pair, options)


class RelativeQuestions(WordOrder):
    def expected(self, tokens: list[Token], index: int) -> tuple[str, str] | None:
        noun = tokens[index - 1]
        kinds = self.lexicon.parts_of_speech.get(noun.lower, set())
        if noun.text != noun.lower or "noun" not in kinds or kinds & NOT_NOUNS:
            return None
        starts = [position for position in range(max(index - 4, 0), index - 1) if tokens[position].lower in DETERMINERS | {"het"}]
        if not starts:
            return None
        if starts[0] and "prep" in self.lexicon.parts_of_speech.get(tokens[starts[0] - 1].lower, set()):
            return None
        article = self.lexicon.article(noun.lower)
        if noun.lower in self.lexicon.plurals and article is None:
            return "die", "plural"
        if article == "het":
            return "dat", "diminutive" if noun.lower.endswith("je") else "het-word"
        return ("die", "de-word") if article == "de" else None

    def clause(self, pair: Pair, tokens: list[Token], index: int, pronoun: str) -> list[Token] | None:
        end = clause_end(pair.dutch.text, tokens[index].end)
        words = [token for token in tokens[index + 1:] if token.end <= end]
        if not 1 <= len(words) <= MAX_RELATIVE or not self.lexicon.is_finite(words[-1].lower):
            return None
        if any(self.lexicon.is_finite(token.lower) and self.lexicon.parts_of_speech.get(token.lower) == {"verb"} for token in words[:-1]):
            return None
        if any(token.lower == "te" for token in words) or words[0].lower == "er" or self.lexicon.parts_of_speech.get(words[0].lower, set()) & {"noun"}:
            return None
        if pronoun == "dat" and (words[0].lower in set(SUBJECTS) | DETERMINERS or self.is_name(words[0])):
            return None
        return words

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens[1:], 1):
            if token.text not in ("die", "dat") or pair.dutch.text[tokens[index - 1].end:token.start] not in (" ", ", "):
                continue
            found = self.expected(tokens, index)
            words = self.clause(pair, tokens, index, token.text)
            if found is None or words is None or found[0] != token.text:
                continue
            noun = tokens[index - 1].lower
            wrong = "dat" if token.text == "die" else "die"
            facts = {"pattern": found[1], "noun": noun}
            if not self.mistakes:
                return self.choice(pair, token.start, token.end, wrong, noun, facts)
            options = [(token.start, token.end, wrong, noun, f"{wrong} after a {found[1]}")]
            verb, middle = words[-1], words[:-1]
            cluster = middle and (middle[-1].lower in self.lexicon.verbs or self.lexicon.is_finite(middle[-1].lower))
            if middle and not cluster and "prep" not in self.lexicon.parts_of_speech.get(middle[0].lower, set()):
                moved = " ".join([verb.text, *(word.text for word in middle)])
                options.append((middle[0].start, verb.end, moved, noun, "verb not at the end"))
            return mistake_of(self, pair, options)
        return None
