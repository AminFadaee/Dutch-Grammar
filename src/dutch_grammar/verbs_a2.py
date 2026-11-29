import re

from dutch_grammar.lexicon import Clause, Lexicon, Person, Verb
from dutch_grammar.present import (
    INVERTED_JIJ,
    T_KEEPING_SUBJECTS,
    PresentReader,
    cue,
    neighbours,
    shown_as_is,
    with_mistake,
)
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, capitalized_like, tokenize
from dutch_grammar.vocabulary import Vocabulary
from dutch_grammar.word_order import WordOrder

PERFECT_AUXILIARIES = {"is", "zijn", "was", "waren", "heeft", "hebben", "had", "hadden", "ben", "bent", "heb", "hebt"}
MAY = re.compile(r"\b(may|allowed|permitted|permission)\b", re.IGNORECASE)
CAN = re.compile(r"\b(able|possible|unable|impossible)\b", re.IGNORECASE)
KAN_MAG = {
    "kan": "mag", "kunt": "mag", "kunnen": "mogen", "kon": "mocht", "konden": "mochten",
    "mag": "kan", "mogen": "kunnen", "mocht": "kon", "mochten": "konden",
}
INSEPARABLE_PREFIXES = ("be", "ver", "ont", "her", "ge", "er")
POSTURE_VERBS = {"zitten", "staan", "liggen", "lopen"}
MAX_OBJECT_WORDS = 3


def mistake_of(generator: WordOrder, pair: Pair, options: list[tuple[int, int, str, str, str]]) -> Question | None:
    options = [option for option in options if option[2] != pair.dutch.text[option[0]:option[1]]]
    if not options:
        return None
    start, end, wrong, group, pattern = options[pair.dutch.id // 2 % len(options)]
    return generator.mistake(pair, start, end, wrong, group, {"pattern": pattern})


def d_stem(verb: Verb) -> bool:
    return verb.stem.endswith("d") and verb.present_form(Person.THIRD, Clause.MAIN) == f"{verb.stem}t"


class DtQuestions(PresentReader):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool, written: frozenset[str] = frozenset()):
        super().__init__(lexicon, vocabulary)
        self.mistakes = mistakes
        self.written = written

    def present(self, tokens: list[Token], index: int, asking: bool) -> tuple[str, str] | None:
        verb = self.verb(tokens, index)
        if verb is None or not d_stem(verb) or not self.has_subject(tokens, index) or self.after_auxiliary(tokens, index):
            return None
        word, stem = tokens[index].lower, verb.stem
        before, after = neighbours(tokens, index)
        if word == stem and after in INVERTED_JIJ and asking:
            return "jij after the verb", f"{stem}t"
        if word == stem and "ik" in (before, after):
            return "ik", f"{stem}t"
        if word == f"{stem}t" and after == "u":
            return "u keeps the t", stem
        if word == f"{stem}t" and (before in T_KEEPING_SUBJECTS | {"jij", "je"} or after in T_KEEPING_SUBJECTS or self.is_noun(tokens[index - 1])):
            return "stem plus t", stem
        return None

    def participle(self, tokens: list[Token], index: int) -> str | None:
        word = tokens[index].lower
        if index == 0 or tokens[index - 1].lower not in PERFECT_AUXILIARIES or not word.endswith("d"):
            return None
        wrong = f"{word[:-1]}t"
        verbs = self.lexicon.participles.get(word, [])
        return wrong if any(verb.present_form(Person.THIRD, Clause.MAIN) == wrong for verb in verbs) else None

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        asking = pair.dutch.text.rstrip().endswith("?")
        for index, token in enumerate(tokens):
            found = self.present(tokens, index, asking)
            if found:
                pattern, wrong = found
                verb = self.verb(tokens, index)
                facts = {"verb": verb.infinitive, "pattern": pattern}
                if not self.mistakes:
                    return cue(pair, token, verb.infinitive, (token.text,), verb.infinitive, facts)
                if pair.dutch.id % 2 == 0:
                    return shown_as_is(pair, token, (token.text,), verb.infinitive, facts)
                return with_mistake(pair, token, wrong, verb.infinitive, facts)
            if self.mistakes and (wrong := self.participle(tokens, index)):
                facts = {"verb": token.lower, "pattern": "participle with t"}
                if pair.dutch.id % 2 == 0:
                    return shown_as_is(pair, token, (token.text,), token.lower, facts)
                return with_mistake(pair, token, wrong, token.lower, facts)
        return None


class HoevenQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        hoeven = next((index for index, token in enumerate(tokens) if any(reading.verb.infinitive == "hoeven" for reading in self.finite(token))), None)
        if hoeven is None:
            return None
        verb = tokens[hoeven]
        options = []
        te = next((index for index in range(hoeven + 1, len(tokens)) if tokens[index].lower == "te"), None)
        if te is not None:
            for reading in self.finite(verb):
                moeten = next(iter(self.lexicon.verbs.get("moeten", [])), None)
                form = moeten.present_form(reading.person, Clause.MAIN) if moeten and reading.person else None
                if form:
                    options.append((verb.start, verb.end, capitalized_like(form, verb.text), "moeten", "moeten with te"))
                    break
            if te > hoeven + 1 and te + 1 < len(tokens):
                particle, infinitive = tokens[te - 1], tokens[te + 1]
                if f"{particle.lower}{infinitive.lower}" in self.lexicon.verbs:
                    options.append((particle.start, infinitive.end, f"te {particle.text}{infinitive.text}", particle.lower, "te inside a separable verb"))
        if hoeven + 1 < len(tokens) and verb.lower == "hoef" and tokens[hoeven + 1].lower in INVERTED_JIJ:
            options.append((verb.start, verb.end, capitalized_like("hoeft", verb.text), "hoef", "no t before jij"))
        return mistake_of(self, pair, options)


class KanMagQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        english = pair.translation.text
        for token in tokenize(pair.dutch.text):
            if token.lower not in KAN_MAG:
                continue
            permission = token.lower.startswith(("ma", "mo"))
            clear = (MAY if permission else CAN).search(english) and not (CAN if permission else MAY).search(english)
            if not clear:
                return None
            wrong = capitalized_like(KAN_MAG[token.lower], token.text)
            return self.choice(pair, token.start, token.end, wrong, token.lower, {"pattern": "permission" if permission else "ability"})
        return None


class KunnenMogenQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary):
        super().__init__(lexicon, vocabulary, mistakes=True)

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        options = []
        for index, token in enumerate(tokens):
            infinitives = {reading.verb.infinitive for reading in self.finite(token)}
            before, after = neighbours(tokens, index)
            if infinitives & {"kunnen", "mogen"}:
                last = tokens[-1]
                if index + 1 < len(tokens) - 1 and last.lower in self.lexicon.verbs and tokens[-2].lower != "te":
                    options.append((last.start, last.end, f"te {last.text}", token.lower, "te after kunnen or mogen"))
                if token.lower == "mag" and {before, after} & (T_KEEPING_SUBJECTS | {"jij"}):
                    options.append((token.start, token.end, capitalized_like("magt", token.text), "mag", "-t on mag"))
            if "durven" in infinitives and token.lower == "durft":
                options.append((token.start, token.end, capitalized_like("durf", token.text), "durft", "durven takes -t"))
        return mistake_of(self, pair, options)


def inseparable(verb: Verb) -> bool:
    prefix = next((prefix for prefix in INSEPARABLE_PREFIXES if verb.infinitive.startswith(prefix)), None)
    return bool(prefix and not verb.particle and verb.participle and verb.participle.startswith(prefix) and not verb.participle.startswith(f"ge{prefix}"))


class InseparableQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, written: frozenset[str]):
        super().__init__(lexicon, vocabulary, mistakes=True)
        self.written = written

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        options = []
        for index, token in enumerate(tokens):
            owners = self.lexicon.participles.get(token.lower, [])
            for verb in owners if all(inseparable(owner) for owner in owners) else []:
                wrong = f"ge{token.lower}"
                if any(earlier.lower in PERFECT_AUXILIARIES | {"wordt", "werd"} for earlier in tokens[:index]) and wrong not in self.written:
                    options.append((token.start, token.end, wrong, verb.infinitive, "ge- added"))
                    break
            for reading in self.finite(token):
                verb = reading.verb
                if not inseparable(verb):
                    continue
                third = verb.present_form(Person.THIRD, Clause.MAIN)
                if token.lower == third and third.endswith("t") and verb.participle == f"{third[:-1]}d":
                    options.append((token.start, token.end, verb.participle, verb.infinitive, "participle for the present"))
                prefix = next(prefix for prefix in INSEPARABLE_PREFIXES if verb.infinitive.startswith(prefix))
                rest = token.text[len(prefix):]
                if index == 1 and token.lower.startswith(prefix) and rest in self.lexicon.presents and text.endswith(".") and len(tokens) > 2:
                    last = tokens[-1]
                    middle = text[token.end:last.end]
                    options.append((token.start, last.end, f"{rest}{middle} {prefix}", verb.infinitive, "split like a separable verb"))
                break
        return mistake_of(self, pair, options)


class ProgressiveQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, kind: str):
        super().__init__(lexicon, vocabulary, mistakes=kind == "mistake")
        self.kind = kind

    def construction(self, tokens: list[Token]) -> tuple[int, int, int, str] | None:
        for index, token in enumerate(tokens):
            verbs = {reading.verb.infinitive for reading in self.finite(token)}
            last = len(tokens) - 1
            if not verbs or tokens[last].lower not in self.lexicon.verbs:
                continue
            if "zijn" in verbs and last >= index + 3 and tokens[last - 2].lower == "aan" and tokens[last - 1].lower == "het":
                if last - 2 - (index + 1) <= MAX_OBJECT_WORDS:
                    return index, last - 2, last, "zijn + aan het"
            idiom = index and tokens[index - 1].lower == "in" or any(token.lower == "om" for token in tokens[index + 1:last])
            if verbs & POSTURE_VERBS and not idiom and last >= index + 2 and tokens[last - 1].lower == "te":
                if last - 1 - (index + 1) <= MAX_OBJECT_WORDS:
                    return index, last - 1, last, "posture verb + te"
        return None

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        found = self.construction(tokens)
        if found is None:
            return None
        verb, link, infinitive, pattern = found
        group = tokens[infinitive].lower
        facts = {"pattern": pattern}
        start, end = tokens[link].start, tokens[infinitive - 1].end
        if self.kind == "choose":
            wrong = "te" if pattern == "zijn + aan het" else "aan het"
            return self.choice(pair, start, end, wrong, group, facts)
        if self.kind == "order":
            return self.order(pair, tokens[verb + 1:infinitive + 1], group, facts) if pattern == "zijn + aan het" else None
        objects = tokens[verb + 1:link]
        options = []
        last = tokens[infinitive]
        if pattern == "zijn + aan het":
            options.append((tokens[link].start, tokens[link + 1].end, "aan", group, "het dropped"))
            options.append((tokens[link].start, last.end, f"aan het te {last.text}", group, "te after aan het"))
            if objects:
                moved = text[objects[0].start:objects[-1].end]
                options.append((objects[0].start, last.end, f"aan het {last.text} {moved}", group, "object after the verb"))
        else:
            options.append((tokens[link].start, last.end, last.text, group, "te dropped"))
        return mistake_of(self, pair, options)
