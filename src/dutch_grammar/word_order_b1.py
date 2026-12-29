import dataclasses
import re

from dutch_grammar.clauses import ClauseFinder
from dutch_grammar.lexicon import Clause, Lexicon, Person
from dutch_grammar.past import SUBJECTS
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, capitalized_like, tokenize
from dutch_grammar.vocabulary import Vocabulary
from dutch_grammar.word_order import WordOrder
from dutch_grammar.word_order_a2 import mistake_of

CLAUSE_END = re.compile(r"[,.!?;:]")
OPENERS = ("als", "omdat", "toen", "wanneer", "terwijl", "voordat", "nadat", "zodra", "hoewel", "sinds", "zodat", "totdat")
LINKERS = ("daarom", "toch", "dan", "daarna")
GLUE = {"en", "maar", "of"}
COUNTERS = {"veel", "weinig", "geen", "genoeg", "hoeveel", "twee", "drie", "vier", "vijf", "zes", "zeven", "acht", "negen", "tien", "één"}
ER_PREPOSITIONS = {"op", "aan", "in", "over", "van", "voor", "naar", "uit", "bij", "om", "door", "tegen", "achter", "onder", "tussen", "naast", "mee"}
SPLIT_ER = {"mee": "met", "toe": "tot"}
SHORT_PRONOUNS = {"het", "hem", "ze", "me", "je"}
MIDDLE_ADVERBS = {"al", "nog", "graag", "vaak", "ook"}
WHEN = re.compile(r"\bwhen\b")
IF_OR_WHEN = re.compile(r"\b(if|when|whenever|once)\b")
NOT_ONE_MOMENT = re.compile(r"\b(whenever|every time|if|always|used to)\b")
WHETHER_VERBS = {"weten", "vragen", "zien", "kijken", "twijfelen"}
STANDALONE_AMOUNTS = {"veel", "weinig", "genoeg"}
DUMMY_VERBS = {"is", "zijn", "was", "waren"}
IT = re.compile(r"\b(it|them|that)\b")
ENGLISH_SUBJECTS = {"i", "i'll", "i'd", "i'm", "you", "you'll", "you'd", "you're", "he", "he'll", "he's", "she", "she'll", "she's", "it", "it's", "it'll", "we", "we'll", "we're", "they", "they'll", "they're", "there", "there's", "that", "this", "nobody", "everyone", "everybody", "someone", "somebody", "the", "my", "our", "your", "his", "her", "their"}
MAX_MAIN = 6


def clause_end(text: str, start: int) -> int:
    found = CLAUSE_END.search(text, start)
    return found.start() if found else len(text)


def words_until(text: str, tokens: list[Token], start: int) -> list[Token]:
    if start >= len(tokens):
        return []
    end = clause_end(text, tokens[start].start)
    return [token for token in tokens[start:] if token.end <= end]


def cluster_orders(lexicon: Lexicon, words: list[Token]) -> list[str]:
    first, second = words[-2].lower, words[-1].lower
    auxiliaries = {reading.verb.infinitive for reading in lexicon.presents.get(first, []) + lexicon.presents.get(second, [])}
    if not auxiliaries & {"hebben", "zijn"} or not ({first, second} & set(lexicon.participles)):
        return []
    return [" ".join(word.text for word in [*words[:-2], words[-1], words[-2]])]


def joined(text: str, tokens: list[Token]) -> str:
    return text[tokens[0].start:tokens[-1].end]


class Inverted(WordOrder):
    def inverted_after(self, text: str, tokens: list[Token], index: int) -> tuple[Token, Token] | None:
        if index + 2 > len(tokens):
            return None
        verb, subject = tokens[index], tokens[index + 1] if index + 1 < len(tokens) else None
        if subject is None or not self.finite(verb) or not self.subject(subject) or text[verb.end:subject.start] != " ":
            return None
        if subject.lower == "het" and index + 2 < len(tokens) and self.lexicon.parts_of_speech.get(tokens[index + 2].lower, set()) & {"noun", "adj"}:
            return None
        return verb, subject

    def stated(self, english: str) -> bool:
        main = english.split(",", 1)[1] if "," in english else ""
        words = main.split()
        return bool(words) and (words[0].lower().strip("'\"") in ENGLISH_SUBJECTS or words[0][:1].isupper())

    def possessive(self, tokens: list[Token], subject: Token) -> bool:
        index = next(position for position, token in enumerate(tokens) if token.start == subject.start)
        following = tokens[index + 1] if index + 1 < len(tokens) else None
        return subject.lower in ("je", "ze", "het") and following is not None and "noun" in self.lexicon.parts_of_speech.get(following.lower, set())

    def swapped(self, verb: Token, subject: Token) -> str:
        return f"{subject.text if self.is_name(subject) else subject.lower} {self.regular_jij(verb, subject) or verb.text}"

    def regular_jij(self, verb: Token, subject: Token) -> str | None:
        if subject.lower not in ("je", "jij"):
            return None
        readings = [reading for reading in self.finite(verb) if reading.person is Person.SECOND_INVERTED]
        forms = {reading.verb.present_form(Person.SECOND, Clause.MAIN) for reading in readings}
        forms.discard(verb.lower)
        return forms.pop() if len(forms) == 1 and None not in forms else None


class SubclauseFirstQuestions(Inverted):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool = False):
        super().__init__(lexicon, vocabulary, mistakes)
        self.finder = ClauseFinder(lexicon, OPENERS)

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if not tokens or tokens[0].lower not in OPENERS:
            return None
        clause = self.finder.find(pair)
        if clause is None or clause.conjunction.start != tokens[0].start:
            return None
        after = next((index for index, token in enumerate(tokens) if token.start > clause.end), None)
        found = self.inverted_after(text, tokens, after) if after is not None else None
        if found is None:
            return None
        verb, subject = found
        if not self.stated(pair.translation.text) or self.possessive(tokens, subject):
            return None
        conjunction = tokens[0].lower
        facts = {"pattern": conjunction}
        wrong = self.swapped(verb, subject)
        if not self.mistakes:
            return self.choice(pair, verb.start, subject.end, wrong, conjunction, facts)
        options = [(verb.start, subject.end, wrong, conjunction, "no inversion after the clause")]
        if regular := self.regular_jij(verb, subject):
            options.append((verb.start, verb.end, regular, conjunction, "t kept before je"))
        return mistake_of(self, pair, options)


class LinkingAdverbQuestions(Inverted):
    def opener(self, text: str, tokens: list[Token]) -> int | None:
        for index, token in enumerate(tokens[:-2]):
            if token.lower not in LINKERS:
                continue
            first = index == 0 or text[tokens[index - 1].end:token.start].strip() in (",", ";") or tokens[index - 1].lower in GLUE
            if first and (index == 0 or tokens[index - 1].lower != "en" or token.lower != "dan"):
                return index
        return None

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        index = self.opener(text, tokens)
        if index is None or pair.translation.text.startswith(f"{tokens[index].text} "):
            return None
        found = self.inverted_after(text, tokens, index + 1)
        if found is None:
            return None
        verb, subject = found
        linker = tokens[index].lower
        facts = {"pattern": linker}
        wrong = self.swapped(verb, subject)
        if not self.mistakes:
            return self.choice(pair, verb.start, subject.end, wrong, linker, facts)
        options = [(verb.start, subject.end, wrong, linker, "no inversion after the linking word")]
        rest = words_until(text, tokens, index + 3)
        if rest and len(rest) <= MAX_MAIN and not any(self.lexicon.is_finite(token.lower) or token.lower in self.lexicon.verbs for token in rest):
            moved = " ".join([subject.lower if not self.is_name(subject) else subject.text, *(token.text for token in rest), self.regular_jij(verb, subject) or verb.text])
            options.append((verb.start, rest[-1].end, moved, linker, "verb at the end"))
        return mistake_of(self, pair, options)


class AlsToenQuestions(Inverted):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool = False):
        super().__init__(lexicon, vocabulary, mistakes)
        self.finder = ClauseFinder(lexicon, ("als", "toen", "of"))

    def tense(self, word: str) -> str | None:
        past = word in self.lexicon.pasts
        present = word in self.lexicon.presents
        return None if past == present else ("past" if past else "present")

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        english = pair.translation.text.lower()
        if tokens and tokens[0].text == "Wanneer" and text.rstrip().endswith("?") and len(tokens) > 2 and self.finite(tokens[1]):
            if self.mistakes:
                return self.mistake(pair, tokens[0].start, tokens[0].end, "Als", "wanneer", {"pattern": "wanneer in a question"})
            return self.choice(pair, tokens[0].start, tokens[0].end, "Als", "wanneer", {"pattern": "wanneer in a question"})
        clause = self.finder.find(pair)
        if clause is None or len(clause.accept) > 1:
            return None
        conjunction = clause.conjunction
        index = tokens.index(next(token for token in tokens if token.start == conjunction.start))
        if conjunction.lower == "of":
            before = {reading.verb.infinitive for reading in self.lexicon.presents.get(tokens[index - 1].lower, []) + self.lexicon.pasts.get(tokens[index - 1].lower, [])} if index else set()
            if not self.mistakes or not before & WHETHER_VERBS:
                return None
            return self.mistake(pair, conjunction.start, conjunction.end, "als", "of", {"pattern": "als for of"})
        tense = self.tense(clause.finite.lower)
        if conjunction.lower == "als" and tense == "present" and IF_OR_WHEN.search(english):
            pattern, other = "als: now or later", "toen"
        elif conjunction.lower == "toen" and tense == "past" and WHEN.search(english) and not NOT_ONE_MOMENT.search(english):
            pattern, other = "toen: one moment in the past", "als"
        else:
            return None
        facts = {"pattern": pattern}
        if not self.mistakes:
            return self.choice(pair, conjunction.start, conjunction.end, capitalized_like(other, conjunction.text), pattern, facts)
        options = [(conjunction.start, conjunction.end, capitalized_like(other, conjunction.text), pattern, f"{other} for {conjunction.lower}")]
        subject, *rest = clause.words
        separable = any(reading.verb.particle for reading in self.lexicon.presents.get(clause.finite.lower, []) + self.lexicon.pasts.get(clause.finite.lower, []))
        jumped = rest[:-1]
        if len(clause.words) >= 3 and clause.words[-1] is clause.finite and not separable and jumped and "prep" not in self.lexicon.parts_of_speech.get(jumped[0].lower, set()):
            moved = " ".join([subject.text, clause.finite.text, *(token.text for token in rest[:-1])])
            options.append((clause.start, clause.end, moved, pattern, "verb not at the end"))
        return mistake_of(self, pair, options)


class ErJobQuestions(WordOrder):
    def number_gap(self, text: str, tokens: list[Token], index: int) -> Token | None:
        if tokens[index - 1].lower in OPENERS + ("dat", "of") or tokens[index - 1].lower in DUMMY_VERBS:
            return None
        if not any(self.subject(token) for token in tokens[:index]) or not any(self.finite(token) for token in tokens[:index]):
            return None
        words = words_until(text, tokens, index + 1)
        for position, token in enumerate(words):
            if not (token.lower in COUNTERS or token.text.isdigit()):
                if self.lexicon.parts_of_speech.get(token.lower, set()) - {"adv"} or token.lower not in self.lexicon.parts_of_speech:
                    return None
                continue
            rest = words[position + 1:]
            if any(word.lower in ER_PREPOSITIONS or word.lower in self.lexicon.plurals or not self.verb_like(word.lower) for word in rest):
                return None
            return token
        return None

    def fixed_er(self, tokens: list[Token], index: int) -> bool:
        following = tokens[index + 1].lower if index + 1 < len(tokens) else ""
        seeing = any(reading.verb.infinitive == "zien" for token in tokens for reading in self.lexicon.presents.get(token.lower, []) + self.lexicon.pasts.get(token.lower, []))
        return following in ("dat", "om", "of") or tokens[index].lower == "eruit" and seeing

    def verb_like(self, word: str) -> bool:
        return self.lexicon.is_finite(word) or word in self.lexicon.participles or word in self.lexicon.verbs or word == "meer"

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        options = []
        for index, token in enumerate(tokens):
            if token.lower.startswith("er") and token.lower[2:] in ER_PREPOSITIONS and not self.fixed_er(tokens, index):
                preposition = SPLIT_ER.get(token.lower[2:], token.lower[2:])
                if token.lower == "ermee":
                    options.append((token.start, token.end, "ermet", "ermee", "ermet for ermee"))
                if self.lexicon.parts_of_speech.get(token.lower, set()) & {"adv"} and IT.search(pair.translation.text.lower()):
                    options.append((token.start, token.end, f"{preposition} het", token.lower, "preposition plus het"))
        return mistake_of(self, pair, options)


class ErNumberQuestions(ErJobQuestions):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        for index, token in enumerate(tokens):
            if token.lower != "er" or index == 0 or (index + 1 < len(tokens) and tokens[index + 1].lower in ("zijn", "is", "waren", "was")):
                continue
            counter = self.number_gap(text, tokens, index)
            if counter is None:
                continue
            words = words_until(text, tokens, index)
            if not self.mistakes:
                if not 3 <= len(words) <= MAX_MAIN:
                    return None
                question = self.order(pair, words, counter.lower, {"pattern": counter.lower})
                return question and dataclasses.replace(question, accept=(*question.accept, *cluster_orders(self.lexicon, words)))
            if counter.lower in STANDALONE_AMOUNTS:
                return None
            between = [word for word in tokens if token.end < word.start and word.end <= counter.end]
            return self.mistake(pair, token.start, counter.end, joined(text, between), counter.lower, {"pattern": "er dropped"})
        return None


class AdverbPositionQuestions(WordOrder):
    def bound(self, tokens: list[Token], index: int) -> bool:
        token = tokens[index]
        following = tokens[index + 1].lower if index + 1 < len(tokens) else ""
        if token.lower == "nog":
            return following in ("een", "geen", "meer", "eens") or any(adjective.comparative == following for adjective in self.lexicon.compared.get(following, []))
        return token.lower == "al" and following in ("genoeg", "lang", "die", "de", "het", "mijn", "zijn", "haar", "onze")

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        options = []
        for index, token in enumerate(tokens[:-1]):
            following = tokens[index + 1]
            if self.bound(tokens, index) or token.lower in SHORT_PRONOUNS and index + 2 < len(tokens) and self.bound(tokens, index + 1):
                continue
            if token.lower == "het" and index + 2 < len(tokens) and "noun" in self.lexicon.parts_of_speech.get(tokens[index + 2].lower, set()):
                continue
            if token.lower in SHORT_PRONOUNS and following.lower in MIDDLE_ADVERBS and index and self.finite(tokens[index - 1]) and index > 1:
                options.append((token.start, following.end, f"{following.text} {token.text}", following.lower, f"{following.lower} before a short pronoun"))
            if token.lower in MIDDLE_ADVERBS and index >= 2 and self.subject(tokens[index - 2]) and self.finite(tokens[index - 1]) and index - 2 == 0:
                options.append((tokens[index - 1].start, token.end, f"{token.text} {tokens[index - 1].text}", token.lower, f"{token.lower} before the verb"))
            if token.lower == "ook" and index >= 2 and self.finite(tokens[index - 1]):
                rest = words_until(text, tokens, index + 1)
                if 2 <= len(rest) <= 4 and "prep" in self.lexicon.parts_of_speech.get(rest[0].lower, set()) and not any(self.lexicon.is_finite(word.lower) or word.lower in self.lexicon.verbs or word.lower in self.lexicon.participles for word in rest):
                    options.append((token.start, rest[-1].end, f"{joined(text, rest)} {token.text}", "ook", "ook at the end"))
        clause = ClauseFinder(self.lexicon, ("omdat", "dat", "als", "toen", "terwijl", "hoewel")).find(pair)
        if clause and len(clause.words) >= 3 and clause.words[-1] is clause.finite and clause.words[-2].lower in MIDDLE_ADVERBS:
            adverb, verb = clause.words[-2], clause.words[-1]
            options.append((adverb.start, verb.end, f"{verb.text} {adverb.text}", adverb.lower, f"verb before {adverb.lower} in a subordinate clause"))
        return mistake_of(self, pair, options)
