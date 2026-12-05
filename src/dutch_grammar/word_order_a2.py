import random
from dataclasses import dataclass

from dutch_grammar.clauses import CLAUSE_END, WORD
from dutch_grammar.lexicon import Clause, Lexicon
from dutch_grammar.numbers import DAYS
from dutch_grammar.past import DETERMINERS, SUBJECTS
from dutch_grammar.questions import GAP, Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, capitalized_like, replace, tokenize
from dutch_grammar.vocabulary import Vocabulary
from dutch_grammar.word_order import WordOrder

TIME_WORDS = {
    "morgen", "vandaag", "gisteren", "vanavond", "vannacht", "vanochtend", "vanmorgen", "vanmiddag", "straks", "overmorgen",
    "eergisteren", "binnenkort", "later", "nu", "vroeg", "laat", "toen",
}
TIME_STARTS = {"elke", "iedere", "volgende", "vorige", "deze"}
TIME_NOUNS = {"dag", "week", "maand", "jaar", "ochtend", "middag", "avond", "nacht", "weekend", "keer"}
MANNER_WORDS = {"samen", "snel", "langzaam", "hard", "zachtjes"}
PHRASE_PREPOSITIONS = {"van", "tot", "voor", "sinds", "na"}
JOINING_WORDS = {"en", "of"}
OBJECT_PRONOUNS = {"mij", "me", "jou", "je", "hem", "haar", "ons", "jullie", "hen", "hun", "u"}
PLACE_WORDS = {"thuis", "buiten", "binnen", "hier", "daar", "overal"}
PLACE_PREPOSITIONS = {"naar", "in", "op", "bij", "uit", "aan"}
MAX_PHRASE = 4
TIME, MANNER, PLACE = "time", "manner", "place"
ORDER = (TIME, MANNER, PLACE)
MAIN_CONJUNCTIONS = ("en", "maar", "of", "want", "dus")
REPORTING_VERBS = {"denken", "weten", "zeggen", "hopen", "vinden", "geloven", "zien", "horen", "beseffen", "begrijpen"}
SUBORDINATORS = {"dat", "omdat", "als", "toen", "terwijl", "hoewel", "of", "voordat", "nadat", "zodat", "wanneer"}
ER_VERBS = {"is": "zijn", "zijn": "is", "was": "waren", "waren": "was"}
PLURAL_ER = {"zijn", "waren"}
COUNTING_WORDS = {"veel", "weinig", "twee", "drie", "vier", "vijf", "zes", "zeven", "acht", "negen", "tien", "honderd", "duizend", "enkele"}


@dataclass(frozen=True)
class Phrase:
    kind: str
    first: int
    last: int


def mistake_of(generator: WordOrder, pair: Pair, options: list[tuple[int, int, str, str, str]]) -> Question | None:
    options = [option for option in options if option[2] != pair.dutch.text[option[0]:option[1]]]
    if not options:
        return None
    start, end, wrong, group, pattern = options[pair.dutch.id // 2 % len(options)]
    return generator.mistake(pair, start, end, wrong, group, {"pattern": pattern})


def joined(text: str, tokens: list[Token]) -> str:
    return text[tokens[0].start:tokens[-1].end]


class TimeMannerPlaceQuestions(WordOrder):
    def noun_phrase_end(self, tokens: list[Token], index: int) -> int | None:
        for end in range(index, min(index + MAX_PHRASE, len(tokens))):
            token = tokens[end]
            if end == index and token.lower in OBJECT_PRONOUNS and self.complete(tokens, end + 1):
                return end
            if token.lower in DETERMINERS | {"het"}:
                continue
            if self.lexicon.article(token.lower) or self.is_name(token):
                return end if self.complete(tokens, end + 1) else None
            if token.text not in self.lexicon.adjectives:
                return None
        return None

    def complete(self, tokens: list[Token], following: int) -> bool:
        if following >= len(tokens):
            return True
        token = tokens[following]
        return token.lower not in JOINING_WORDS and not (token.text == token.lower and self.lexicon.article(token.lower))

    def phrase(self, tokens: list[Token], index: int) -> Phrase | None:
        word = tokens[index].lower
        if index and tokens[index - 1].lower in PHRASE_PREPOSITIONS:
            return None
        if word in TIME_WORDS or tokens[index].text in {day.lower() for day in DAYS}:
            return Phrase(TIME, index, index)
        if word in TIME_STARTS and index + 1 < len(tokens) and tokens[index + 1].lower in TIME_NOUNS:
            return Phrase(TIME, index, index + 1)
        if word == "om" and index + 2 < len(tokens) and tokens[index + 2].lower == "uur":
            return Phrase(TIME, index, index + 2)
        if word in MANNER_WORDS:
            return Phrase(MANNER, index, index)
        if word == "met" and (end := self.noun_phrase_end(tokens, index + 1)) and (
            end > index + 1 or self.is_name(tokens[end]) or tokens[end].lower in OBJECT_PRONOUNS
        ):
            return Phrase(MANNER, index, end)
        if word in PLACE_WORDS:
            return Phrase(PLACE, index, index)
        if word in PLACE_PREPOSITIONS and (end := self.noun_phrase_end(tokens, index + 1)):
            return Phrase(PLACE, index, end)
        return None

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if len(tokens) < 4 or not self.finite(tokens[1]):
            return None
        phrases, index = [], 2
        while index < len(tokens):
            found = self.phrase(tokens, index)
            if found:
                if phrases and phrases[-1].last != index - 1:
                    phrases = []
                phrases.append(found)
                index = found.last + 1
            else:
                if len(phrases) >= 2:
                    break
                phrases, index = [], index + 1
        kinds = [phrase.kind for phrase in phrases]
        if len(phrases) < 2 or len(set(kinds)) != len(kinds) or kinds != sorted(kinds, key=ORDER.index):
            return None
        first, second = phrases[len(phrases) - 2:] if pair.dutch.id % 2 and len(phrases) == 3 else phrases[:2]
        start, end = tokens[first.first].start, tokens[second.last].end
        real = text[start:end]
        swapped = f"{joined(text, tokens[second.first:second.last + 1])} {joined(text, tokens[first.first:first.last + 1])}"
        pattern = "time, manner and place" if len(phrases) == 3 else f"{first.kind} and {second.kind}"
        options = [real, swapped]
        random.Random(pair.dutch.id).shuffle(options)
        question = replace(text, start, end, GAP)
        return Question(
            pair.dutch, pair.translation, question, (start, start + len(GAP)), (real,), pattern, options=tuple(options),
            facts={"pattern": pattern},
        )


class NietQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        positions = [index for index, token in enumerate(tokens) if token.lower == "niet"]
        if len(positions) != 1 or len(tokens) < 3 or not self.finite(tokens[1]) or not text.endswith((".", "!", "?")):
            return None
        niet = positions[0]
        token = tokens[niet]
        if niet == len(tokens) - 1 and tokens[niet - 1].lower == "van":
            return None
        options = []
        if niet > 2 and self.subject(tokens[0]):
            region = tokens[1:niet + 1]
            options.append((region[0].start, token.end, f"niet {joined(text, region[:-1])}", tokens[1].lower, "before the verb"))
        rest = tokens[niet + 1:]
        if len(rest) == 1 and rest[0].text in self.lexicon.adjectives:
            options.append((token.start, rest[0].end, f"{rest[0].text} niet", rest[0].lower, "after the adjective"))
        if rest and rest[0].lower in PLACE_PREPOSITIONS and len(rest) <= MAX_PHRASE:
            options.append((token.start, rest[-1].end, f"{joined(text, rest)} niet", rest[0].lower, "after the place phrase"))
        particles = {reading.verb.particle for reading in self.finite(tokens[1]) if reading.verb.particle}
        if len(rest) == 1 and rest[0].lower in particles:
            options.append((token.start, rest[0].end, f"{rest[0].text} niet", rest[0].lower, "after the separable part"))
        before = tokens[niet - 1]
        if niet > 2 and (before.lower in {"hem", "haar", "het", "ze", "ons", "jullie"} or self.is_name(before)):
            options.append((before.start, token.end, f"niet {before.text}", before.lower, "before the known object"))
        return mistake_of(self, pair, options)


@dataclass(frozen=True)
class MainClause:
    conjunction: Token
    words: list[Token]


class MainClauseReader(WordOrder):
    def main_clause(self, pair: Pair, conjunctions: tuple[str, ...]) -> MainClause | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        for index, token in enumerate(tokens[1:-2], 1):
            if token.lower not in conjunctions:
                continue
            end = CLAUSE_END.search(text, token.end)
            end = end.start() if end else len(text)
            words = [word for word in tokens[index + 1:] if word.end <= end]
            if not 3 <= len(words) <= 7 or words[0].lower not in SUBJECTS or not self.finite(words[1]):
                return None
            if not any(self.finite(earlier) for earlier in tokens[:index]) or self.finite(words[-1]) or words[-1].lower in self.lexicon.participles:
                return None
            if any(not WORD.match(word.text) or word.lower in SUBORDINATORS | set(MAIN_CONJUNCTIONS) for word in words):
                return None
            return MainClause(token, words)
        return None


class MainOrderChoices(MainClauseReader):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, conjunction: str):
        super().__init__(lexicon, vocabulary)
        self.conjunction = conjunction

    def __call__(self, pair: Pair) -> Question | None:
        clause = self.main_clause(pair, (self.conjunction,))
        if clause is None:
            return None
        text = pair.dutch.text
        subject, verb, *rest = clause.words
        real = joined(text, clause.words)
        wrong = " ".join(token.text for token in [subject, *rest, verb])
        options = [real, wrong]
        random.Random(pair.dutch.id).shuffle(options)
        start, end = clause.words[0].start, clause.words[-1].end
        question = replace(text, start, end, GAP)
        return Question(
            pair.dutch, pair.translation, question, (start, start + len(GAP)), (real,), verb.lower, options=tuple(options),
            facts={"conjunction": self.conjunction, "wrong": wrong},
        )


class CoordinatingQuestions(MainClauseReader):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        options = []
        clause = self.main_clause(pair, ("want",))
        if clause:
            subject, verb, *rest = clause.words
            start, end = subject.start, clause.words[-1].end
            options.append((subject.start, verb.end, f"{verb.text} {subject.text}", verb.lower, "inversion after want"))
            options.append((start, end, " ".join(token.text for token in [subject, *rest, verb]), verb.lower, "verb at the end after want"))
        tokens = tokenize(text)
        for index in range(len(tokens) - 3):
            en, dan, verb, subject = tokens[index:index + 4]
            if en.lower == "en" and dan.lower == "dan" and self.finite(verb) and subject.lower in SUBJECTS:
                options.append((verb.start, subject.end, f"{subject.text} {verb.text}", verb.lower, "no inversion after en dan"))
        return mistake_of(self, pair, options)


class OmdatWantQuestions(WordOrder):
    def clause_after(self, tokens: list[Token], index: int, text: str) -> list[Token] | None:
        end = CLAUSE_END.search(text, tokens[index].end)
        end = end.start() if end else len(text)
        words = [word for word in tokens[index + 1:] if word.end <= end]
        if not 3 <= len(words) <= 7 or words[0].lower not in SUBJECTS:
            return None
        return words

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        for index, token in enumerate(tokens):
            if token.lower not in ("omdat", "want") or index == 0:
                continue
            words = self.clause_after(tokens, index, text)
            if words is None:
                return None
            second, last = self.finite(words[1]), self.finite(words[-1])
            if token.lower == "want" and second and not last:
                kind, wrong_order = "want: verb second", [words[0], *words[2:], words[1]]
            elif token.lower == "omdat" and last and not second and len(words) >= 3:
                kind, wrong_order = "omdat: verb at the end", [words[0], words[-1], *words[1:-1]]
            else:
                return None
            facts = {"pattern": kind}
            if not self.mistakes:
                other = "want" if token.lower == "omdat" else "omdat"
                return self.choice(pair, token.start, token.end, capitalized_like(other, token.text), kind, facts)
            wrong = " ".join(word.text for word in wrong_order)
            return self.mistake(pair, words[0].start, words[-1].end, wrong, kind, facts)
        return None


class SubordinateReader(WordOrder):
    def subordinate(self, tokens: list[Token], text: str, conjunctions: set[str]) -> tuple[int, list[Token]] | None:
        for index, token in enumerate(tokens[1:], 1):
            if token.lower not in conjunctions:
                continue
            end = CLAUSE_END.search(text, token.end)
            end = end.start() if end else len(text)
            words = [word for word in tokens[index + 1:] if word.end <= end]
            if 2 <= len(words) <= 7 and words[0].lower in SUBJECTS and self.finite_subordinate(words[-1]) and not self.is_verb(words[-2]):
                return index, words
            return None
        return None

    def is_verb(self, token: Token) -> bool:
        word = token.lower
        return word in self.lexicon.verbs or self.lexicon.is_finite(word) or word in self.lexicon.participles

    def finite_subordinate(self, token: Token) -> list:
        return [
            reading for reading in self.lexicon.presents.get(token.lower, []) + self.lexicon.pasts.get(token.lower, [])
            if reading.clause is Clause.SUBORDINATE
        ]


class DatClauseQuestions(SubordinateReader):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        found = self.subordinate(tokens, text, {"dat"})
        if found is None:
            return None
        index, words = found
        reporting = {reading.verb.infinitive for reading in self.finite(tokens[index - 1])}
        if not reporting & REPORTING_VERBS:
            return None
        subject, *middle, verb = words
        options = []
        if middle:
            options.append((subject.start, verb.end, " ".join(token.text for token in [subject, verb, *middle]), verb.lower, "verb not at the end"))
            dat = tokens[index]
            options.append((dat.start, verb.end, " ".join(token.text for token in [subject, verb, *middle]), verb.lower, "dat dropped"))
        for reading in self.finite_subordinate(verb):
            particle = reading.verb.particle
            if particle and verb.lower.startswith(particle) and middle:
                main = reading.verb.present_form(reading.person, Clause.MAIN) if reading.person else None
                if main:
                    options.append((subject.start, verb.end, " ".join([subject.text, main, *(token.text for token in middle), particle]), verb.lower, "separable verb left split"))
                break
        return mistake_of(self, pair, options)


class SeparableSubclauseQuestions(SubordinateReader):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        options = []
        found = self.subordinate(tokens, text, SUBORDINATORS)
        if found:
            _, words = found
            verb = words[-1]
            for reading in self.finite_subordinate(verb):
                particle = reading.verb.particle
                if not particle or not verb.lower.startswith(particle):
                    continue
                rest = verb.text[len(particle):]
                options.append((verb.start, verb.end, f"{rest} {particle}", verb.lower, "split at the end"))
                options.append((verb.start, verb.end, f"{particle} {rest}", verb.lower, "written as two words"))
                break
        for index, token in enumerate(tokens[1:], 1):
            for verb in self.lexicon.verbs.get(token.lower, []):
                if verb.particle and token.lower.startswith(verb.particle) and token.lower == verb.infinitive and self.finite(tokens[index - 1]) and index == len(tokens) - 1:
                    rest = token.text[len(verb.particle):]
                    options.append((token.start, token.end, f"{rest} {verb.particle}", token.lower, "particle after the infinitive"))
                    break
            adjective = "adj" in self.lexicon.parts_of_speech.get(token.lower, set())
            for verb in [] if adjective else self.lexicon.participles.get(token.lower, []):
                if verb.particle and token.lower.startswith(verb.particle) and index == len(tokens) - 1:
                    rest = token.text[len(verb.particle):]
                    options.append((token.start, token.end, f"{rest} {verb.particle}", token.lower, "particle after the participle"))
                    break
        return mistake_of(self, pair, options)


class ErQuestions(WordOrder):
    def number(self, tokens: list[Token], start: int) -> str | None:
        for token in tokens[start:start + MAX_PHRASE]:
            if token.lower in COUNTING_WORDS:
                continue
            if self.lexicon.parts_of_speech.get(token.lower) == {"noun"}:
                return "plural" if token.lower in self.lexicon.plurals else "singular"
        return None

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        for index, token in enumerate(tokens[:-2]):
            following = tokens[index + 1]
            if token.lower == "er" and following.lower in ER_VERBS and index == 0:
                verb, noun_start = following, index + 2
            elif token.lower in ER_VERBS and following.lower == "er" and index > 0:
                verb, noun_start = token, index + 2
            else:
                continue
            number = self.number(tokens, noun_start)
            if number is None or (verb.lower in PLURAL_ER) != (number == "plural"):
                return None
            facts = {"pattern": number}
            wrong = capitalized_like(ER_VERBS[verb.lower], verb.text)
            if not self.mistakes:
                return self.choice(pair, verb.start, verb.end, wrong, number, facts)
            options = [(verb.start, verb.end, wrong, number, "number")]
            if verb is token and index > 0:
                options.append((token.start, following.end, f"er {token.text}", token.lower, "er before the verb"))
            return mistake_of(self, pair, options)
        found = SubordinateReader(self.lexicon, self.vocabulary).subordinate(tokens, text, SUBORDINATORS) if self.mistakes else None
        if found:
            _, words = found
            if len(words) > 3 and words[0].lower == "er" and words[-1].lower in ER_VERBS:
                er, *middle, verb = words
                return mistake_of(self, pair, [(er.start, verb.end, " ".join(token.text for token in [er, verb, *middle]), verb.lower, "verb not at the end")])
        return None
