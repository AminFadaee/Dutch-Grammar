import random
import re

from dutch_grammar.past import DETERMINERS, SUBJECTS
from dutch_grammar.questions import GAP, Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, capitalized_like, replace, tokenize
from dutch_grammar.word_order import WordOrder

ROUTE_WORDS = {
    "naar": re.compile(r"\bto\b"), "uit": re.compile(r"\b(out of|from)\b"), "door": re.compile(r"\bthrough\b"),
    "langs": re.compile(r"\b(along|past)\b"), "over": re.compile(r"\b(across|over|about)\b"),
}
TIME_WORDS = {
    "al": re.compile(r"\b(already|yet)\b"), "nog": re.compile(r"\bstill\b"), "pas": re.compile(r"\b(only|not until|just)\b"),
}
TALKING_VERBS = {"praten", "spreken", "vertellen", "lezen", "schrijven", "discussiëren"}
DURATIONS = {"seconde", "seconden", "minuut", "minuten", "uur", "uren", "dag", "dagen", "week", "weken", "maand", "maanden", "jaar", "jaren", "eeuw", "eeuwen"}
AMOUNTS = {"een", "twee", "drie", "vier", "vijf", "zes", "zeven", "acht", "negen", "tien", "twintig", "honderd", "paar", "enkele", "vele"}
SHORT_PRONOUNS = {"me", "je", "het", "hem", "haar", "ons", "ze"}
SOFTENERS = {"even", "maar", "eens"}
VEHICLES = {"trein", "bus", "auto", "tram", "vliegtuig", "fiets", "boot", "metro", "taxi", "schip", "brommer", "scooter", "motor"}


def mistake_of(generator: WordOrder, pair: Pair, options: list[tuple[int, int, str, str, str]]) -> Question | None:
    options = [option for option in options if option[2] != pair.dutch.text[option[0]:option[1]]]
    if not options:
        return None
    start, end, wrong, group, pattern = options[pair.dutch.id // 2 % len(options)]
    return generator.mistake(pair, start, end, wrong, group, {"pattern": pattern})


class TranslatedChoice(WordOrder):
    def __init__(self, lexicon, vocabulary, cues: dict[str, re.Pattern], mistakes: bool = False):
        super().__init__(lexicon, vocabulary, mistakes)
        self.cues = cues

    def follows(self, tokens: list[Token], index: int) -> bool:
        return True

    def clear(self, word: str, english: str) -> bool:
        return bool(self.cues[word].search(english)) and not any(cue.search(english) for other, cue in self.cues.items() if other != word)

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        words = [index for index, token in enumerate(tokens) if token.lower in self.cues]
        if len(words) != 1 or not self.follows(tokens, words[0]):
            return None
        token = tokens[words[0]]
        if not self.clear(token.lower, pair.translation.text.lower()):
            return None
        options = [capitalized_like(word, token.text) for word in self.cues]
        random.Random(pair.dutch.id).shuffle(options)
        question = replace(pair.dutch.text, token.start, token.end, GAP)
        group = tokens[words[0] + 1].lower if words[0] + 1 < len(tokens) else token.lower
        return Question(
            pair.dutch, pair.translation, question, (token.start, token.start + len(GAP)), (token.text,), group,
            options=tuple(options), facts={"pattern": token.lower},
        )


class RouteChoice(TranslatedChoice):
    def __init__(self, lexicon, vocabulary):
        super().__init__(lexicon, vocabulary, ROUTE_WORDS)

    def follows(self, tokens: list[Token], index: int) -> bool:
        following = tokens[index + 1:index + 3]
        return bool(following) and (following[0].lower in DETERMINERS | {"het"} or self.is_name(following[0]) or self.lexicon.article(following[0].lower) is not None)


class AlNogPasChoice(TranslatedChoice):
    def __init__(self, lexicon, vocabulary):
        super().__init__(lexicon, vocabulary, TIME_WORDS)

    def follows(self, tokens: list[Token], index: int) -> bool:
        return not (index + 1 < len(tokens) and tokens[index].lower == "nog" and tokens[index + 1].lower in ("een", "eens", "meer"))


class RouteMistakes(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        options = []
        for index, token in enumerate(tokens[:-1]):
            following = tokens[index + 1]
            verbs = {reading.verb.infinitive for reading in self.finite(tokens[index - 1])} if index else set()
            if token.lower == "uit" and "komen" in verbs and self.is_name(following):
                options.append((token.start, token.end, "van", following.text, "van for uit"))
            if token.lower == "naar" and following.lower == "huis" and "gaan" in verbs:
                options.append((token.start, following.end, "thuis", "huis", "thuis for naar huis"))
            if token.lower == "over" and verbs & TALKING_VERBS:
                options.append((token.start, token.end, "van", tokens[index - 1].lower, "van for over"))
        return mistake_of(self, pair, options)


class AlNogPasMistakes(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        options = []
        last = tokens[-1] if tokens else None
        for index, token in enumerate(tokens[:-1]):
            following = tokens[index + 1]
            if token.lower == "al" and following is last and last.lower in self.lexicon.participles:
                options.append((token.start, last.end, f"{last.text} al", last.lower, "al after the participle"))
            if token.lower == "nog" and following.lower == "niet" and index + 2 == len(tokens) - 1:
                options.append((token.start, last.end, f"niet {last.text} nog", last.lower, "nog after niet"))
            if token.lower == "pas" and (following.lower in AMOUNTS or following.text.isdigit() or following.lower == "om"):
                options.append((token.start, token.end, capitalized_like("alleen", token.text), "pas", "alleen for pas"))
            if token.lower == "nog" and following.lower == "geen":
                options.append((following.start, following.end, "niet", "geen", "nog niet for nog geen"))
        return mistake_of(self, pair, options)


class AgoQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        options = []
        for index in range(len(tokens) - 2):
            amount, duration, geleden = tokens[index:index + 3]
            if geleden.lower != "geleden" or duration.lower not in DURATIONS or not (amount.lower in AMOUNTS or amount.text.isdigit()):
                continue
            first = tokens[index - 1] if index and amount.lower == "paar" and tokens[index - 1].lower == "een" else amount
            phrase = pair.dutch.text[first.start:duration.end]
            wrong = f"{capitalized_like('geleden', first.text)} {phrase[0].lower() + phrase[1:] if first.text[:1].isupper() else phrase}"
            options.append((first.start, geleden.end, wrong, duration.lower, "geleden before the time"))
            if index == 0 and len(tokens) > 4 and self.finite(tokens[3]) and tokens[4].lower in SUBJECTS:
                verb, subject = tokens[3], tokens[4]
                options.append((verb.start, subject.end, f"{subject.text} {verb.text}", verb.lower, "no inversion after the time"))
        return mistake_of(self, pair, options)


class SoftenerQuestions(WordOrder):
    def agreeing(self, tokens: list[Token], index: int) -> bool:
        return tokens[index].lower == "het" and tokens[index + 1].lower == "eens" and any(
            reading.verb.infinitive == "zijn" for token in tokens for reading in self.finite(token)
        )

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        options = []
        last = tokens[-1] if tokens else None
        for index, token in enumerate(tokens[:-1]):
            following = tokens[index + 1]
            if token.lower in SHORT_PRONOUNS and following.lower in SOFTENERS and index > 1 and not self.agreeing(tokens, index):
                options.append((token.start, following.end, f"{following.text} {token.text}", following.lower, "particle before the pronoun"))
            if token.lower in SOFTENERS and following is last and index > 0 and (last.lower in self.lexicon.verbs or "adv" in self.lexicon.parts_of_speech.get(last.lower, set())):
                options.append((token.start, last.end, f"{last.text} {token.text}", token.lower, "particle at the end"))
        if len(tokens) > 3 and tokens[0].text == "Mag" and tokens[1].lower == "ik" and tokens[2].lower == "even":
            options.append((tokens[2].start, tokens[2].end, "maar", "even", "maar for even in a request"))
        if tokens and tokens[0].text == "Zelfs":
            options.append((tokens[0].start, tokens[0].end, "Even", "zelfs", "even for zelfs"))
        return mistake_of(self, pair, options)


class TransportQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        options = []
        for index in range(len(tokens) - 2):
            met, article, vehicle = tokens[index:index + 3]
            if met.lower != "met" or article.lower not in ("de", "het") or vehicle.lower not in VEHICLES:
                continue
            options.append((met.start, vehicle.end, f"{met.text} {vehicle.text}", vehicle.lower, "article dropped"))
            options.append((article.start, article.end, "het" if article.lower == "de" else "de", vehicle.lower, "wrong article"))
            options.append((met.start, met.end, capitalized_like("bij", met.text), vehicle.lower, "bij for met"))
        for index in range(len(tokens) - 1):
            if tokens[index].lower == "te" and tokens[index + 1].lower == "voet":
                options.append((tokens[index].start, tokens[index].end, capitalized_like("op", tokens[index].text), "voet", "op voet"))
        return mistake_of(self, pair, options)
