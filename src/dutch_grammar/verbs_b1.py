import dataclasses
import random
import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from dutch_grammar.clauses import ClauseFinder
from dutch_grammar.drills import drill_auxiliaries, observed_auxiliaries
from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.lexicon import Clause, Lexicon, Number, Person, Reading, Verb
from dutch_grammar.past import DETERMINERS, SUBJECTS
from dutch_grammar.questions import GAP, Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, capitalized_like, replace, tokenize
from dutch_grammar.verb_order import MODALS
from dutch_grammar.vocabulary import Vocabulary
from dutch_grammar.word_order import WordOrder
from dutch_grammar.word_order_a2 import mistake_of

CLAUSE_END = re.compile(r"[,.!?;:]")
PAIR_ITEM = re.compile(r"_(?:zich )?([^\W\d_]+) ([^\W\d_]+)_ \(([^)]+)\)")
LISTED = re.compile(r"_([^\W\d_]+)_")
WITHOUT_TE = frozenset(MODALS | {"gaan", "laten"})
PLURAL_SUBJECTS = {"wij", "we", "jullie"}
SINGULAR_SUBJECTS = {"ik", "jij", "je", "u", "hij", "het"}
POLITE_LISTENERS = {"je", "jij", "u", "jullie"}
REQUEST_WORDS = {"kunnen", "willen", "alsjeblieft", "alstublieft"}
OFFERS = {("zal", "ik"): "offer", ("zullen", "we"): "suggestion", ("zullen", "wij"): "suggestion"}
PROMISES = {("ik", "zal"), ("we", "zullen"), ("wij", "zullen")}
IN_ORDER_TO = re.compile(r"\b(in order to|so as to)\b")
PROGRESSIVE = re.compile(r"\b\w+ing\b")
OM_NOUNS = {"tijd", "zin", "geld", "kans"}
BECOME = re.compile(r"\b(become|becomes|became|becoming|get|gets|got|getting|gotten|grow|grows|grew|growing|grown|turn|turns|turned|turning)\b")
STATE = re.compile(r"\b(is|are|was|were|am|be|been)\b|'s\b|'re\b|'m\b")
HE = re.compile(r"\bhe\b")
SHE = re.compile(r"\bshe\b")
OBJECT_PRONOUNS = {"me", "mij", "je", "jou", "hem", "haar", "het", "ons", "jullie", "hen", "hun", "ze", "u", "zich", "elkaar", "dat", "dit"}
PARTICIPLE_PREFIXES = ("ge", "be", "ver", "ont", "her")
FUTURE = re.compile(r"\b(will be|going to be)\b|'ll be\b")
MAX_MIDDLE = 4
MAX_PREPOSITION_GAP = 5
ATTESTED_WINDOW = 2
MAX_DISTRACTORS = 2


def clause_end(text: str, start: int) -> int:
    found = CLAUSE_END.search(text, start)
    return found.start() if found else len(text)


def in_clause(text: str, tokens: list[Token], start: int) -> list[Token]:
    if start >= len(tokens):
        return []
    end = clause_end(text, tokens[start].start)
    return [token for token in tokens[start:] if token.end <= end]


def joined(text: str, tokens: list[Token]) -> str:
    return text[tokens[0].start:tokens[-1].end]


def infinitive_of(lexicon: Lexicon, word: str) -> Verb | None:
    found = lexicon.verbs.get(word, [])
    return found[0] if len(found) == 1 else None


def units(lexicon: Lexicon, words: list[Token]) -> list[str] | None:
    found, index = [], 0
    while index < len(words):
        word = words[index].lower
        kinds = lexicon.parts_of_speech.get(word, set())
        if word in OBJECT_PRONOUNS:
            found.append("pronoun")
            index += 1
            continue
        if "prep" in kinds or word in DETERMINERS or word == "het" or "noun" in kinds or words[index].text[:1].isupper():
            kind = "phrase with a preposition" if "prep" in kinds and word not in DETERMINERS else "phrase"
            index += 1
            while index < len(words) and (words[index].lower in DETERMINERS | {"het"} or lexicon.parts_of_speech.get(words[index].lower, set()) & {"adj", "noun", "num"}):
                index += 1
            found.append(kind)
            continue
        if kinds & {"adv", "adj"}:
            found.append("adverb")
            index += 1
            continue
        return None
    return found


def orderable(lexicon: Lexicon, words: list[Token]) -> bool:
    found = units(lexicon, words)
    return found is not None and (len(found) == 1 or found == ["pronoun", "adverb"])


class Verbs(WordOrder):
    def readings(self, word: str, infinitive: str) -> list[Reading]:
        return [
            reading for reading in self.lexicon.presents.get(word, []) + self.lexicon.pasts.get(word, [])
            if reading.verb.infinitive == infinitive and reading.clause is Clause.MAIN
        ]

    def forms_of(self, word: str, infinitives: Iterable[str]) -> str | None:
        found = {reading.verb.infinitive for reading in self.lexicon.presents.get(word, []) + self.lexicon.pasts.get(word, [])}
        found |= {verb.infinitive for verb in self.lexicon.participles.get(word, [])}
        found |= {word} if word in self.lexicon.verbs else set()
        found &= set(infinitives)
        return found.pop() if len(found) == 1 else None


class ToenTenseQuestions(Verbs):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, corpus: list[Pair], mistakes: bool = False):
        super().__init__(lexicon, vocabulary, mistakes)
        self.finder = ClauseFinder(lexicon, ("toen",))
        unsure = {
            verb.participle: infinitive for infinitive, verbs in lexicon.verbs.items() for verb in verbs[:1]
            if len(verbs) == 1 and verb.participle and (verb.assumed_auxiliary or not verb.auxiliaries)
        }
        self.observed = observed_auxiliaries(lexicon, corpus, unsure)

    def perfect(self, subject: Token, finite: Token) -> tuple[Verb, str] | None:
        readings = [reading for reading in self.lexicon.pasts.get(finite.lower, []) if reading.clause is Clause.SUBORDINATE or reading.verb.particle is None]
        verbs = {reading.verb.infinitive: reading for reading in readings}
        if len(verbs) != 1:
            return None
        reading = next(iter(verbs.values()))
        verb = reading.verb
        auxiliaries = drill_auxiliaries(verb, self.observed.get(verb.infinitive))
        if verb.assumed_auxiliary and verb.infinitive not in self.observed:
            return None
        if verb.particle or len(auxiliaries) != 1 or not verb.participle or verb.infinitive in MODALS:
            return None
        person = Person.PLURAL if reading.number is Number.PLURAL else SUBJECTS.get(subject.lower, Person.THIRD)
        auxiliary = next(iter(self.lexicon.verbs.get(auxiliaries[0], [])), None)
        form = auxiliary.present_form(person, Clause.MAIN) if auxiliary else None
        return (verb, f"{form} {verb.participle}") if form else None

    def __call__(self, pair: Pair) -> Question | None:
        clause = self.finder.find(pair)
        if clause is None or len(clause.accept) > 1 or clause.words[-1] is not clause.finite:
            return None
        before = clause.words[-2].lower if len(clause.words) > 1 else ""
        if f"{before}{clause.finite.lower}" in self.lexicon.pasts:
            return None
        found = self.perfect(clause.words[0], clause.finite)
        if found is None:
            return None
        verb, wrong = found
        finite = clause.finite
        facts = {"pattern": "state" if verb.infinitive in ("zijn", "hebben") else "event", "verb": verb.infinitive}
        if self.mistakes:
            return self.mistake(pair, finite.start, finite.end, wrong, verb.infinitive, facts)
        return self.choice(pair, finite.start, finite.end, wrong, verb.infinitive, facts)


class ZullenQuestions(Verbs):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool = False):
        super().__init__(lexicon, vocabulary, mistakes)
        self.finder = ClauseFinder(lexicon)

    def offer(self, pair: Pair, tokens: list[Token]) -> Question | None:
        text = pair.dutch.text
        if len(tokens) < 4:
            return None
        start = (tokens[0].lower, tokens[1].lower)
        if start in OFFERS and text.rstrip().endswith("?"):
            pattern = OFFERS[start]
        elif start in PROMISES and text.rstrip().endswith((".", "!")):
            pattern = "promise or decision"
        else:
            return None
        words = in_clause(text, tokens, 2)
        if words != tokens[2:] or not 3 <= len(words) <= 6 or words[-1].lower not in self.lexicon.verbs:
            return None
        if any(token.lower in self.lexicon.verbs or self.lexicon.is_finite(token.lower) for token in words[:-1]) or not orderable(self.lexicon, words[:-1]):
            return None
        return self.order(pair, words, words[-1].lower, {"pattern": pattern})

    def mistakes_in(self, pair: Pair, tokens: list[Token]) -> list[tuple[int, int, str, str, str]]:
        text = pair.dutch.text
        options = []
        for index, token in enumerate(tokens):
            readings = [reading for reading in self.readings(token.lower, "zullen") if reading.person]
            if not readings:
                continue
            neighbours = {tokens[index - 1].lower if index else "", tokens[index + 1].lower if index + 1 < len(tokens) else ""}
            words = in_clause(text, tokens, index)
            last = words[-1]
            if len(words) < 2 or last.lower not in self.lexicon.verbs or any(self.lexicon.is_finite(word.lower) or word.lower in self.lexicon.verbs for word in words[1:-1]):
                continue
            if token.lower == "zal" and "ik" in neighbours:
                options.append((token.start, token.end, capitalized_like("zul", token.text), "zal", "zul for zal"))
            worden = next(iter(self.lexicon.verbs.get("worden", [])), None)
            person = readings[0].person
            form = worden.present_form(person, Clause.MAIN) if worden and person and len({reading.person for reading in readings}) == 1 else None
            if form:
                options.append((token.start, token.end, capitalized_like(form, token.text), token.lower, "worden for zullen"))
            middle = words[1:-1]
            if index == 1 and self.subject(tokens[0]) and middle and len(middle) <= MAX_MIDDLE and "prep" not in self.lexicon.parts_of_speech.get(middle[0].lower, set()) and middle[-1].lower not in self.lexicon.participles:
                options.append((middle[0].start, last.end, f"{last.text} {joined(text, middle)}", token.lower, "infinitive before the rest"))
            break
        clause = self.finder.find(pair)
        if clause and len(clause.words) >= 4 and [word.lower for word in clause.words[-2:]][0] in ("zal", "zullen") and clause.words[-1].lower in self.lexicon.verbs:
            subject, *rest = clause.words
            middle, zal, last = rest[:-2], rest[-2], rest[-1]
            wrong = " ".join([subject.text, zal.text, *(word.text for word in middle), last.text])
            options.append((clause.words[0].start, clause.words[-1].end, wrong, zal.lower, "zal not at the end of a subordinate clause"))
        return options

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        if not self.mistakes:
            return self.offer(pair, tokens)
        return mistake_of(self, pair, self.mistakes_in(pair, tokens))


class ZouQuestions(Verbs):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, kind: str):
        super().__init__(lexicon, vocabulary, kind == "mistake")
        self.kind = kind

    def polite(self, text: str, tokens: list[Token], index: int) -> Token | None:
        if index == 0 and len(tokens) > 2 and tokens[1].lower in POLITE_LISTENERS and text.rstrip().endswith("?"):
            if "noun" in self.lexicon.parts_of_speech.get(tokens[2].lower, set()) or not {token.lower for token in tokens} & REQUEST_WORDS:
                return None
            return tokens[1]
        if index == 1 and index + 1 < len(tokens) and tokens[index + 1].lower == "graag":
            return tokens[0]
        return None

    def plural(self, subject: Token) -> bool | None:
        if subject.lower in PLURAL_SUBJECTS:
            return True
        if subject.lower in SINGULAR_SUBJECTS or (subject.lower not in SUBJECTS and self.is_name(subject)):
            return False
        return None

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        found = [index for index, token in enumerate(tokens) if token.lower in ("zou", "zouden")]
        if len(found) != 1 or len([token for token in tokens[found[0] + 1:] if token.lower in self.lexicon.verbs]) >= 3:
            return None
        index = found[0]
        zou = tokens[index]
        subject = self.polite(text, tokens, index)
        plural = self.plural(subject) if subject else None
        if plural is None or (zou.lower == "zouden") != plural:
            return None
        other = capitalized_like("zou" if plural else "zouden", zou.text)
        pattern = "request" if index == 0 else "wish"
        facts = {"pattern": pattern, "subject": subject.lower}
        words = in_clause(text, tokens, index + 2)
        last = words[-1] if words else None
        middle = words[:-1]
        tail = bool(last) and last.lower in self.lexicon.verbs and 1 <= len(middle) <= MAX_MIDDLE and not any(
            word.lower in self.lexicon.verbs or self.lexicon.is_finite(word.lower) for word in middle
        )
        if self.kind == "choose":
            return self.choice(pair, zou.start, zou.end, other, subject.lower, facts)
        if self.kind == "order":
            return self.order(pair, words, last.lower, facts) if tail and len(words) >= 3 and orderable(self.lexicon, middle) else None
        options = [(zou.start, zou.end, other, subject.lower, "zou or zouden")]
        if tail and "prep" not in self.lexicon.parts_of_speech.get(middle[0].lower, set()):
            options.append((middle[0].start, last.end, f"{last.text} {joined(text, middle)}", last.lower, "infinitive before the rest"))
        return mistake_of(self, pair, options)


@dataclass(frozen=True)
class TeGroup:
    verb: Token
    words: list[Token]
    te: Token
    infinitive: Token
    particle: Token | None


class TeInfinitiveQuestions(Verbs):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, rule: Rule, mistakes: bool = False):
        super().__init__(lexicon, vocabulary, mistakes)
        self.te_verbs, self.position_verbs = te_verbs(rule)

    def group(self, text: str, tokens: list[Token]) -> tuple[str, TeGroup] | None:
        for index, token in enumerate(tokens):
            verb = self.forms_of(token.lower, self.te_verbs | self.position_verbs)
            if verb is None or not self.lexicon.is_finite(token.lower) and token.lower not in self.lexicon.participles:
                continue
            if index and "prep" in self.lexicon.parts_of_speech.get(tokens[index - 1].lower, set()):
                continue
            if verb in self.position_verbs and (not self.lexicon.is_finite(token.lower) or token.lower in self.lexicon.verbs or index and "noun" in self.lexicon.parts_of_speech.get(tokens[index - 1].lower, set())):
                continue
            words = in_clause(text, tokens, index + 1)
            tes = [position for position, word in enumerate(words) if word.lower == "te"]
            if not words or len(tes) != 1 or tes[0] + 2 != len(words) or any(word.lower in ("om", "te") for word in words[:tes[0]]):
                return None
            te, infinitive = words[tes[0]], words[-1]
            particle = words[tes[0] - 1] if tes[0] and f"{words[tes[0] - 1].lower}{infinitive.lower}" in self.lexicon.verbs else None
            if infinitive.lower not in self.lexicon.verbs and not particle:
                return None
            if any(self.lexicon.is_finite(word.lower) and word.lower not in self.lexicon.verbs for word in words[:tes[0]]):
                return None
            return verb, TeGroup(token, words, te, infinitive, particle)
        return None

    def modal(self, text: str, tokens: list[Token]) -> tuple[Token, str] | None:
        for index, token in enumerate(tokens[:-1]):
            if not self.lexicon.is_finite(token.lower) or token.lower in self.lexicon.verbs and index:
                continue
            verb = self.forms_of(token.lower, WITHOUT_TE)
            if verb is None:
                return None
            words = in_clause(text, tokens, index + 1)
            if not words or words[-1].lower not in self.lexicon.verbs or any(verb.particle for verb in self.lexicon.verbs[words[-1].lower]):
                return None
            if any(word.lower in ("te", "om") or word.lower in self.lexicon.verbs or self.lexicon.is_finite(word.lower) for word in words[:-1]):
                return None
            return words[-1], verb
        return None

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        found = self.group(text, tokens)
        if found is None:
            if self.mistakes or not (bare := self.modal(text, tokens)):
                return None
            infinitive, verb = bare
            return self.choice(pair, infinitive.start, infinitive.end, f"te {infinitive.text}", infinitive.lower, {"pattern": "no te after a modal", "verb": verb})
        verb, group = found
        if verb in self.position_verbs and not PROGRESSIVE.search(pair.translation.text.lower()):
            return None
        pattern = "te after a position verb" if verb in self.position_verbs else f"te after {verb}"
        start = (group.particle or group.te).start
        real = text[start:group.infinitive.end]
        bare = f"{group.particle.text}{group.infinitive.text}" if group.particle else group.infinitive.text
        facts = {"pattern": pattern, "verb": verb}
        if not self.mistakes:
            return self.choice(pair, start, group.infinitive.end, bare, group.infinitive.lower, facts)
        options = [(start, group.infinitive.end, bare, verb, "te dropped")]
        if group.particle:
            options.append((start, group.infinitive.end, f"te {bare}", verb, "te before a separable verb"))
        middle = group.words[:group.words.index(group.particle or group.te)]
        inverted = any(word.lower in SUBJECTS for word in middle) or tokens[0].lower == "er"
        if middle and not inverted and len(middle) <= 3 and "prep" not in self.lexicon.parts_of_speech.get(middle[0].lower, set()) and not group.particle:
            options.append((middle[0].start, group.infinitive.end, f"{real} {joined(text, middle)}", verb, "te before the object"))
        return mistake_of(self, pair, options)


def te_verbs(rule: Rule) -> tuple[frozenset[str], frozenset[str]]:
    with_te, position = set(), set()
    for line in rule.details.splitlines():
        if line.startswith("- With _te_:"):
            with_te = {word.lower() for word in LISTED.findall(line.removeprefix("- With _te_:"))}
        elif "+ _te_ shows" in line:
            position = {word.lower() for word in LISTED.findall(line.split("+ _te_")[0])}
    return frozenset(with_te), frozenset(position)


class OmTeQuestions(Verbs):
    def group(self, text: str, tokens: list[Token]) -> tuple[int, list[Token], Token | None] | None:
        oms = [index for index, token in enumerate(tokens) if token.lower == "om"]
        if len(oms) != 1 or oms[0] == 0 and tokens[0].text != "Om":
            return None
        index = oms[0]
        words = in_clause(text, tokens, index + 1)
        if len(words) < 2 or words[-2].lower != "te" or [word.lower for word in words].count("te") != 1:
            return None
        infinitive = words[-1]
        particle = words[-3] if len(words) >= 3 and f"{words[-3].lower}{infinitive.lower}" in self.lexicon.verbs else None
        if infinitive.lower not in self.lexicon.verbs and not particle:
            return None
        if len(words) - 2 > MAX_MIDDLE + 1 or any(word.text.isdigit() or self.lexicon.is_finite(word.lower) and word.lower not in self.lexicon.verbs for word in words[:-2]):
            return None
        return index, words, particle

    def kind(self, tokens: list[Token], index: int) -> str:
        before = tokens[index - 1] if index else None
        if before is None:
            return "purpose first"
        kinds = self.lexicon.parts_of_speech.get(before.lower, set())
        if before.lower in OM_NOUNS:
            return "after a noun"
        if "noun" in kinds or self.lexicon.is_finite(before.lower) or before.lower in self.lexicon.participles or before.lower in self.lexicon.verbs:
            return ""
        if before.lower == "genoeg" or "adj" in kinds:
            return "after an adjective"
        return "purpose" if "adv" in kinds or "particle" in kinds else ""

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        found = self.group(text, tokens)
        if found is None:
            return None
        index, words, particle = found
        kind = self.kind(tokens, index)
        if not kind:
            return None
        om, te, infinitive = tokens[index], words[-2], words[-1]
        middle = words[:-3] if particle else words[:-2]
        facts = {"pattern": kind}
        if not self.mistakes:
            if len(words) < 3 or not orderable(self.lexicon, middle):
                return None
            question = self.order(pair, words, infinitive.lower, facts)
            moved = [word.text for word in words if word not in middle] + [word.text for word in middle]
            prepositional = units(self.lexicon, middle) == ["phrase with a preposition"]
            return question and (dataclasses.replace(question, accept=(*question.accept, " ".join(moved))) if prepositional else question)
        options = []
        if kind == "purpose first" or kind == "purpose" and IN_ORDER_TO.search(pair.translation.text.lower()):
            options.append((om.start, words[0].end, capitalized_like(words[0].text, om.text), infinitive.lower, "om dropped"))
        options.append((om.start, om.end, capitalized_like("voor", om.text), infinitive.lower, "voor for om"))
        if particle:
            options.append((particle.start, infinitive.end, f"te {particle.text}{infinitive.text}", infinitive.lower, "te before a separable verb"))
        elif middle and len(middle) <= 3 and "prep" not in self.lexicon.parts_of_speech.get(middle[0].lower, set()) and middle[0].lower not in SUBJECTS:
            options.append((middle[0].start, infinitive.end, f"te {infinitive.text} {joined(text, middle)}", infinitive.lower, "object after the infinitive"))
        return mistake_of(self, pair, options)


class WordenQuestions(Verbs):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool = False):
        super().__init__(lexicon, vocabulary, mistakes)

    def counterpart(self, word: str, source: str, target: str) -> str | None:
        readings = self.readings(word, source)
        verb = next(iter(self.lexicon.verbs.get(target, [])), None)
        if not readings or verb is None:
            return None
        forms = {
            verb.present_form(reading.person, Clause.MAIN) if reading.person else verb.past_form(reading.number, Clause.MAIN)
            for reading in readings
        }
        return forms.pop() if len(forms) == 1 and None not in forms else None

    def plain_link(self, text: str, tokens: list[Token], index: int) -> bool:
        words = in_clause(text, tokens, index + 1)
        if not words or len(words) > MAX_MIDDLE + 1:
            return False
        if any(self.participle_like(word.lower) or word.lower in self.lexicon.verbs or word.lower in ("te", "aan", "er") for word in words):
            return False
        return any("adj" in self.lexicon.parts_of_speech.get(word.lower, set()) or "noun" in self.lexicon.parts_of_speech.get(word.lower, set()) for word in words)

    def participle_like(self, word: str) -> bool:
        return word in self.lexicon.participles or word.startswith(PARTICIPLE_PREFIXES) and word.endswith(("d", "t", "n")) and word not in self.lexicon.adjectives

    def only_adjectives(self, text: str, tokens: list[Token], index: int) -> bool:
        return not any(
            self.lexicon.parts_of_speech.get(word.lower, set()) & {"noun", "pron", "det", "num"} or self.is_name(word)
            for word in in_clause(text, tokens, index + 1)
        )

    def link(self, tokens: list[Token]) -> list[tuple[int, str]]:
        found = []
        for index, token in enumerate(tokens):
            if token.lower == "zijn" and index + 1 < len(tokens) and "noun" in self.lexicon.parts_of_speech.get(tokens[index + 1].lower, set()):
                continue
            for verb in ("worden", "zijn"):
                if self.readings(token.lower, verb):
                    found.append((index, verb))
        return found

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        english = pair.translation.text.lower()
        if not self.mistakes:
            links = self.link(tokens)
            if len(links) != 1:
                return None
            index, verb = links[0]
            token = tokens[index]
            if not self.plain_link(text, tokens, index) or verb == "zijn" and FUTURE.search(english):
                return None
            becomes = bool(BECOME.search(english))
            if becomes == (verb == "zijn") or verb == "zijn" and not STATE.search(english):
                return None
            other = self.counterpart(token.lower, verb, "zijn" if verb == "worden" else "worden")
            if other is None:
                return None
            facts = {"pattern": "change" if verb == "worden" else "state"}
            return self.choice(pair, token.start, token.end, capitalized_like(other, token.text), token.lower, facts)
        options = []
        for index, token in enumerate(tokens):
            if token.lower == "werd" and not any(self.participle_like(word.lower) for word in in_clause(text, tokens, index + 1)):
                options.append((token.start, token.end, capitalized_like("werdt", token.text), "werd", "werdt for werd"))
            if self.readings(token.lower, "zijn") and any(word.lower == "geworden" for word in in_clause(text, tokens, index + 1)):
                other = self.counterpart(token.lower, "zijn", "hebben")
                if other:
                    options.append((token.start, token.end, capitalized_like(other, token.text), "geworden", "hebben with geworden"))
            if self.readings(token.lower, "worden") and BECOME.search(english) and self.plain_link(text, tokens, index) and self.only_adjectives(text, tokens, index):
                other = self.counterpart(token.lower, "worden", "krijgen")
                if other:
                    options.append((token.start, token.end, capitalized_like(other, token.text), token.lower, "krijgen for worden"))
        return mistake_of(self, pair, options)


@dataclass(frozen=True)
class FixedPair:
    head: str
    preposition: str
    english: re.Pattern


def fixed_pairs(rule: Rule) -> list[FixedPair]:
    pattern = rule.details.split("## Examples")[0]
    found = []
    for head, preposition, glosses in PAIR_ITEM.findall(pattern):
        alternatives = [english_pattern(gloss) for gloss in re.split(r"[,;]", glosses) if gloss.strip() and not gloss.strip().startswith("_")]
        found.append(FixedPair(head, preposition, re.compile("|".join(alternatives))))
    return found


def english_pattern(gloss: str) -> str:
    words = [word for word in gloss.strip().removeprefix("be ").removeprefix("really ").split() if word != "someone"]
    return r"\b" + re.escape(words[0]) + r"\w*" + "".join(r"\s+" + re.escape(word) for word in words[1:]) + r"\b"


def mismatched_pronoun(tokens: list[Token], english: str) -> bool:
    dutch = {token.lower for token in tokens}
    return "hij" in dutch and SHE.search(english) is not None and HE.search(english) is None or "zij" in dutch and HE.search(english) is not None and SHE.search(english) is None


class FixedPrepositionQuestions(Verbs):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, pairs: list[FixedPair], corpus: list[Pair], mistakes: bool = False):
        super().__init__(lexicon, vocabulary, mistakes)
        self.pairs = pairs
        self.prepositions = sorted({pair.preposition for pair in pairs})
        self.heads = {pair.head: pair for pair in pairs}
        self.forms = defaultdict(set)
        for pair in pairs:
            for form in self.head_forms(pair.head):
                self.forms[form].add(pair.head)
        self.attested = defaultdict(set)
        for sentence in corpus:
            words = [token.lower for token in tokenize(sentence.dutch.text)]
            for index, word in enumerate(words):
                for head in self.forms.get(word, ()):
                    self.attested[head] |= set(words[index + 1:index + 1 + ATTESTED_WINDOW])

    def head_forms(self, head: str) -> set[str]:
        forms = {head}
        for verb in self.lexicon.verbs.get(head, []):
            forms |= set(verb.present.values()) | set(verb.past.values()) | set(verb.participles)
        for adjective in self.lexicon.adjectives.get(head, []):
            forms |= {adjective.base, adjective.inflected}
        return {form for form in forms if " " not in form}

    def find(self, pair: Pair, tokens: list[Token]) -> tuple[FixedPair, Token] | None:
        english = pair.translation.text.lower()
        if len([token for token in tokens if token.lower in self.forms]) != 1 or mismatched_pronoun(tokens, english):
            return None
        for index, token in enumerate(tokens):
            for head in self.forms.get(token.lower, ()):
                fixed = self.heads[head]
                if not fixed.english.search(english):
                    continue
                after = tokens[index + 1:index + 1 + MAX_PREPOSITION_GAP]
                before = tokens[max(index - MAX_PREPOSITION_GAP, 0):index]
                matches = [word for word in after + before if word.lower == fixed.preposition]
                if len(matches) == 1 and not [word for word in tokens if word.lower == fixed.preposition][1:]:
                    return fixed, matches[0]
        return None

    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        found = self.find(pair, tokens)
        if found is None:
            return None
        fixed, preposition = found
        wrongs = [word for word in self.prepositions if word != fixed.preposition and word not in self.attested[fixed.head]]
        if not wrongs:
            return None
        random.Random(pair.dutch.id).shuffle(wrongs)
        facts = {"pattern": f"{fixed.head} {fixed.preposition}"}
        group = fixed.head
        if self.mistakes:
            return self.mistake(pair, preposition.start, preposition.end, capitalized_like(wrongs[0], preposition.text), group, facts)
        options = [preposition.text, *(capitalized_like(word, preposition.text) for word in wrongs[:MAX_DISTRACTORS])]
        random.Random(pair.dutch.id).shuffle(options)
        question = replace(pair.dutch.text, preposition.start, preposition.end, GAP)
        return Question(
            pair.dutch, pair.translation, question, (preposition.start, preposition.start + len(GAP)), (preposition.text,), group,
            options=tuple(options), facts=facts,
        )
