import re
from collections import Counter, defaultdict
from collections.abc import Iterable

from dutch_grammar.lexicon import Lexicon
from dutch_grammar.numbers import (
    CLOCK_PHRASE,
    DAYS,
    MONTHS,
    NumberWords,
    dutch_times,
    parse_clock,
)
from dutch_grammar.past import DETERMINERS
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, capitalized_like, replace, tokenize
from dutch_grammar.vocabulary import Vocabulary
from dutch_grammar.word_order import WordOrder

PLACE_PREPOSITIONS = ("in", "op", "aan", "bij")
NOUN_DETERMINERS = DETERMINERS | {"het"}
FIXED_SHARE = 0.9
MIN_SEEN = 5
SEASONS = ("lente", "zomer", "herfst", "winter")
PARTS_OF_DAY = ("ochtends", "morgens", "middags", "avonds", "nachts")
YEAR = re.compile(r"^\d{4}$")
DAY_NUMBER = re.compile(r"^\d{1,2}$")


def place_noun(tokens: list[Token], index: int, lexicon: Lexicon) -> Token | None:
    following = tokens[index + 1:index + 3]
    if following and following[0].lower in NOUN_DETERMINERS:
        following = following[1:]
    if not following or following[0].text != following[0].lower or lexicon.parts_of_speech.get(following[0].text) != {"noun"}:
        return None
    return following[0]


def fixed_prepositions(pairs: Iterable[Pair], lexicon: Lexicon) -> dict[str, str]:
    seen = defaultdict(Counter)
    for pair in pairs:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            if token.lower in PLACE_PREPOSITIONS and (noun := place_noun(tokens, index, lexicon)):
                seen[noun.text][token.lower] += 1
    fixed = {}
    for noun, counts in seen.items():
        preposition, count = counts.most_common(1)[0]
        if count >= MIN_SEEN and count / sum(counts.values()) >= FIXED_SHARE:
            fixed[noun] = preposition
    return fixed


class PlacePrepositionQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, fixed: dict[str, str]):
        super().__init__(lexicon, vocabulary)
        self.fixed = fixed

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        for index, token in enumerate(tokens):
            if token.text not in PLACE_PREPOSITIONS:
                continue
            noun = place_noun(tokens, index, self.lexicon)
            if noun is None or self.fixed.get(noun.text) != token.text:
                continue
            question = replace(pair.dutch.text, token.start, token.end, "___")
            return Question(
                pair.dutch, pair.translation, question, (token.start, token.start + 3), (token.text,), noun.text,
                options=PLACE_PREPOSITIONS, facts={"pattern": token.text, "noun": noun.text},
            )
        return None


def calendar_words(lexicon: Lexicon) -> tuple[set[str], set[str]]:
    days = {lexicon.glossed_nouns[day] for day in DAYS if day in lexicon.glossed_nouns}
    return days, {lexicon.glossed_nouns[month] for month in MONTHS if month in lexicon.glossed_nouns}


class TimePrepositionQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool = False):
        super().__init__(lexicon, vocabulary, mistakes)
        self.days, self.months = calendar_words(lexicon)
        months = "|".join(sorted(self.months))
        self.date = re.compile(rf"\d{{1,2}} ({months})\b")
        self.year = re.compile(r"\d{4}\b")
        self.season = re.compile(rf"de ({'|'.join(SEASONS)})\b")

    def phrase(self, text: str, start: int) -> tuple[str, int, str | None] | None:
        word = text[start:].split(" ", 1)[0].strip(".,!?").lower()
        if (clock := CLOCK_PHRASE.match(text, start)) and parse_clock(clock):
            return "om, clock time", clock.end(), "op"
        if match := self.date.match(text, start):
            return "op, day or date", match.end(), "in"
        if word in self.days:
            return "op, day or date", start + len(word), "in"
        if word in self.months:
            return "in, month, season or year", start + len(word), "op"
        if match := self.year.match(text, start):
            return "in, month, season or year", match.end(), "op"
        if match := self.season.match(text, start):
            return "in, month, season or year", match.end(), None
        return None

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        for token in tokenize(text):
            if token.text not in ("om", "op", "in") or text[token.end:token.end + 1] != " ":
                continue
            found = self.phrase(text, token.end + 1)
            if found is None or not found[0].startswith(token.text):
                continue
            kind, end, other = found
            if not self.mistakes:
                return Question(
                    pair.dutch, pair.translation, replace(text, token.start, token.end, "___"), (token.start, token.start + 3),
                    (token.text,), kind, options=("om", "op", "in"), facts={"pattern": kind},
                )
            rest = text[token.end + 1:end]
            wrong = f"{other} {rest}" if other else f"{token.text} {rest.removeprefix('de ')}"
            return self.mistake(pair, token.start, end, wrong, kind, {"pattern": kind})
        return None


class ClockQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        for match in CLOCK_PHRASE.finditer(text):
            before = text[:match.start()].split()
            if not before or before[-1].lower() not in ("om", "is", "rond", "tot", "na", "voor", "van"):
                continue
            time = parse_clock(match)
            if time is None:
                continue
            accepted = dutch_times(time)
            if match.group() not in accepted:
                continue
            answers = (match.group(), *[answer for answer in accepted if answer != match.group()])
            question = replace(text, match.start(), match.end(), time.digits)
            return Question(
                pair.dutch, pair.translation, question, (match.start(), match.start() + len(time.digits)), answers, time.digits,
                facts={"pattern": f":{time.minute:02d}"},
            )
        return None


class NumberQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary):
        super().__init__(lexicon, vocabulary)
        self.words = NumberWords(lexicon.numbers)
        self.values = {}
        for value in range(11, 100):
            for ordinal in (False, True):
                if word := (self.words.ordinal(value) if ordinal else self.words.cardinal(value)):
                    self.values[word] = (value, ordinal)

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        for token in tokenize(text):
            found = self.values.get(token.lower)
            if found is None or token.text != token.lower:
                continue
            value, ordinal = found
            shown = f"{value}e" if ordinal else str(value)
            question = replace(text, token.start, token.end, shown)
            pattern = "ordinal" if ordinal else "teen" if value < 20 else "tens" if value % 10 == 0 else "compound"
            return Question(
                pair.dutch, pair.translation, question, (token.start, token.start + len(shown)), (token.text,), str(value),
                facts={"pattern": pattern},
            )
        return None


class CalendarQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary):
        super().__init__(lexicon, vocabulary, mistakes=True)
        self.days, self.months = calendar_words(lexicon)

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        for index, token in enumerate(tokens):
            if index == 0 or token.text not in self.days | self.months:
                continue
            before = tokens[index - 1]
            if before.lower == "op" and DAY_NUMBER.match(text[before.end:token.start].strip() or "x"):
                number = text[before.end:token.start].strip()
                wrongs = [f"{before.text} {token.text} {number}", f"{capitalized_like('in', before.text)} {number} {token.text}"]
                return self.mistake(pair, before.start, token.end, wrongs[pair.dutch.id // 2 % 2], token.text, {"pattern": "date"})
            if before.lower == "in" and token.text in self.months:
                wrongs = [f"{capitalized_like('op', before.text)} {token.text}", f"{before.text} {capitalized_like(token.text, 'X')}"]
                return self.mistake(pair, before.start, token.end, wrongs[pair.dutch.id // 2 % 2], token.text, {"pattern": "month"})
            if before.lower == "op" and token.text in self.days:
                return self.mistake(pair, before.start, token.end, f"{before.text} {capitalized_like(token.text, 'X')}", token.text, {"pattern": "day"})
        return None
