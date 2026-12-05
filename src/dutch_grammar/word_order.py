import random

from dutch_grammar.clauses import shuffle
from dutch_grammar.lexicon import Clause, Lexicon, Person, Reading
from dutch_grammar.participles import perfect_auxiliary
from dutch_grammar.past import DETERMINERS, SUBJECTS
from dutch_grammar.questions import GAP, Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, capitalized_like, replace, tokenize
from dutch_grammar.verb_order import MODALS, plain
from dutch_grammar.vocabulary import Vocabulary

NOT_POSITION_ONE = {"en", "maar", "want", "of", "ja", "nee", "dus"}
QUESTION_WORDS = {"wie", "wat", "waar", "wanneer", "hoe", "waarom", "welke", "welk", "hoeveel", "hoelang"}
NOT_PLAIN_VERBS = {"hebben", "zijn", "worden", "zullen", "doen"} | MODALS
ARTICLES = DETERMINERS | {"het"}
MAX_CHIPS = 7
MIN_CHIPS = 3
MAX_FIRST = 3
MAX_MIDDLE = 4
PRONOMINAL_ADVERBS = {"er", "daar", "hier", "waar", "ergens", "nergens", "overal"}
PRONOMINAL = ("er", "daar", "hier", "waar")
PLACE_ADVERBS = {"daar", "hier", "waar"}
PHRASE_QUESTION_WORDS = {"welk", "welke", "hoeveel"}
FRONT_WORD_TYPES = {"adv", "prep"}


def chips(tokens: list[Token]) -> list[str]:
    return [token.text if index or token.text != token.text.capitalize() else token.lower for index, token in enumerate(tokens)]


class WordOrder:
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, mistakes: bool = False):
        self.lexicon = lexicon
        self.vocabulary = vocabulary
        self.mistakes = mistakes

    def finite(self, token: Token) -> list[Reading]:
        readings = [reading for reading in self.lexicon.presents.get(token.lower, []) + self.lexicon.pasts.get(token.lower, []) if reading.clause is Clause.MAIN]
        only_verb = self.lexicon.parts_of_speech.get(token.lower) == {"verb"}
        return [reading for reading in readings if only_verb or reading.verb.infinitive in self.vocabulary.lemmas]

    def is_name(self, token: Token) -> bool:
        return token.text[:1].isupper() and token.lower not in self.lexicon.lemmas

    def subject(self, token: Token) -> bool:
        return token.lower in SUBJECTS or self.is_name(token)

    def only_adverb(self, token: Token) -> bool:
        return (
            token.text == token.lower and self.lexicon.parts_of_speech.get(token.lower) == {"adv"}
            and not (token.lower.startswith(PRONOMINAL) and token.lower not in PLACE_ADVERBS)
        )

    def order(self, pair: Pair, words: list[Token], group: str, facts: dict) -> Question | None:
        text = pair.dutch.text
        answer = text[words[0].start:words[-1].end]
        shown = chips(words)
        shuffled = shuffle(shown, {answer.lower()} | {answer}, pair.dutch.id)
        if shuffled is None or " ".join(shuffled).lower() == answer.lower():
            return None
        start, end = words[0].start, words[-1].end
        return Question(
            pair.dutch, pair.translation, replace(text, start, end, GAP), (start, start + len(GAP)), (answer,), group,
            words=tuple(shuffled), facts=facts,
        )

    def mistake(self, pair: Pair, start: int, end: int, wrong: str | None, group: str, facts: dict) -> Question | None:
        text = pair.dutch.text
        answer = text[start:end]
        if not wrong or wrong == answer:
            return None
        if pair.dutch.id % 2 == 0:
            return Question(pair.dutch, pair.translation, text, (start, end), (answer,), group, facts={**facts, "mistake": wrong}, correct=True)
        return Question(
            pair.dutch, pair.translation, replace(text, start, end, wrong), (start, start + len(wrong)), (answer,), group,
            facts={**facts, "mistake": wrong}, correct=False,
        )

    def choice(self, pair: Pair, start: int, end: int, wrong: str, group: str, facts: dict) -> Question:
        real = pair.dutch.text[start:end]
        options = [real, wrong]
        random.Random(pair.dutch.id).shuffle(options)
        question = replace(pair.dutch.text, start, end, GAP)
        return Question(
            pair.dutch, pair.translation, question, (start, start + len(GAP)), (real,), group, options=tuple(options), facts=facts,
        )


class VerbSecondQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        if len(tokens) < 3:
            return None
        makers = [self.adverb, self.after_want]
        if pair.dutch.id % 2:
            makers.reverse()
        return next((question for make in makers if (question := make(pair, tokens))), None)

    def adverb(self, pair: Pair, tokens: list[Token]) -> Question | None:
        subject, verb, adverb = tokens[:3]
        if not self.subject(subject) or not self.finite(verb) or not self.only_adverb(adverb):
            return None
        if pair.dutch.text[subject.end:verb.start] != " " or pair.dutch.text[verb.end:adverb.start] != " ":
            return None
        wrong = f"{adverb.text} {verb.text}"
        return self.choice(pair, verb.start, adverb.end, wrong, adverb.lower, {"pattern": "adverb", "adverb": adverb.lower})

    def after_want(self, pair: Pair, tokens: list[Token]) -> Question | None:
        for index, token in enumerate(tokens[:-2]):
            subject, verb = tokens[index + 1], tokens[index + 2]
            if token.lower != "want" or not self.subject(subject) or not self.finite(verb):
                continue
            if pair.dutch.text[subject.end:verb.start] != " ":
                return None
            wrong = f"{verb.text} {subject.text}"
            return self.choice(pair, subject.start, verb.end, wrong, verb.lower, {"pattern": "after want"})
        return None


class InversionQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if text.rstrip().endswith("?") or not plain(text, tokens) or not 3 <= len(tokens):
            return None
        first = tokens[0]
        if first.lower in NOT_POSITION_ONE | QUESTION_WORDS or self.subject(first) or self.finite(first):
            return None
        if first.lower in ARTICLES or not self.lexicon.parts_of_speech.get(first.lower, set()) & FRONT_WORD_TYPES:
            return None
        for size in range(1, MAX_FIRST + 1):
            if size + 1 >= len(tokens):
                return None
            verb, subject = tokens[size], tokens[size + 1]
            front = tokens[:size]
            if any(self.finite(token) or token.lower in SUBJECTS for token in front):
                return None
            if self.finite(verb) and self.subject(subject):
                return self.question(pair, tokens, size)
        return None

    def question(self, pair: Pair, tokens: list[Token], size: int) -> Question | None:
        verb, subject = tokens[size], tokens[size + 1]
        facts = {"verb": verb.lower, "pattern": "pronoun" if subject.lower in SUBJECTS else "name"}
        if not self.mistakes:
            words = tokens[size:]
            return self.order(pair, words, verb.lower, facts) if MIN_CHIPS <= len(words) <= MAX_CHIPS else None
        if subject.lower in ("jij", "je"):
            return None
        wrongs = [f"{subject.text} {verb.text}", verb.text if subject.lower in SUBJECTS else None]
        wrong = wrongs[pair.dutch.id // 2 % 2] or wrongs[0]
        return self.mistake(pair, verb.start, subject.end, wrong, verb.lower, facts)


class YesNoQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if not text.rstrip().endswith("?") or not plain(text, tokens) or len(tokens) < 2:
            return None
        verb, subject = tokens[0], tokens[1]
        readings = self.finite(verb)
        if verb.lower in QUESTION_WORDS or not readings or not self.subject(subject):
            return None
        facts = {"verb": verb.lower, "pattern": "jij" if subject.lower in ("jij", "je") else "other subject"}
        if not self.mistakes:
            return self.order(pair, tokens, verb.lower, facts) if MIN_CHIPS <= len(tokens) <= MAX_CHIPS else None
        lemmas = {reading.verb.infinitive for reading in readings}
        if len(lemmas) != 1 or lemmas & NOT_PLAIN_VERBS or any(self.finite(token) for token in tokens[1:]):
            return None
        lemma = next(iter(lemmas))
        doen = self.lexicon.verbs["doen"][0].present_form(self.person(subject, verb, lemma), Clause.MAIN)
        rest = " ".join(token.text for token in tokens[1:])
        wrong = f"{capitalized_like(doen, verb.text)} {rest} {lemma}" if doen else None
        return self.mistake(pair, tokens[0].start, tokens[-1].end, wrong, verb.lower, facts)


    def person(self, subject: Token, verb: Token, lemma: str) -> Person:
        if subject.lower in ("jij", "je"):
            return Person.SECOND_INVERTED
        if verb.lower == lemma:
            return Person.PLURAL
        return Person.FIRST if subject.lower == "ik" else Person.THIRD


class WhQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if not text.rstrip().endswith("?") or not plain(text, tokens) or len(tokens) < 3:
            return None
        first, second = tokens[0].lower, tokens[1].lower
        if first in PHRASE_QUESTION_WORDS and tokens[1].text == second and self.lexicon.article(second) is not None:
            word_size = 2
        elif first in QUESTION_WORDS:
            word_size = 1
        elif second == "wie" and "prep" in self.lexicon.parts_of_speech.get(first, set()):
            word_size = 2
        else:
            return None
        verb = tokens[word_size]
        if not self.finite(verb):
            return None
        facts = {"question word": " ".join(token.lower for token in tokens[:word_size])}
        if not self.mistakes:
            words = tokens[word_size:]
            pattern = first if word_size == 1 or second != "wie" else "preposition with wie"
            return self.order(pair, words, pattern, {**facts, "pattern": pattern}) if MIN_CHIPS - 1 <= len(words) <= MAX_CHIPS else None
        return self.mistake_for(pair, tokens, word_size, facts)

    def mistake_for(self, pair: Pair, tokens: list[Token], word_size: int, facts: dict) -> Question | None:
        start, end = tokens[0].start, tokens[-1].end
        words = [token.text for token in tokens]
        last = tokens[-1].lower
        if word_size == 2 and tokens[1].lower == "wie":
            wrong = " ".join([capitalized_like(words[1], words[0]), *words[2:], words[0].lower()])
            return self.mistake(pair, start, end, wrong, facts["question word"], {**facts, "pattern": "preposition before wie"})
        if tokens[0].lower == "waar" and "prep" in self.lexicon.parts_of_speech.get(last, set()) and pair.dutch.id // 2 % 2:
            wrong = " ".join([capitalized_like("wat", words[0]), *words[1:]])
            return self.mistake(pair, start, end, wrong, facts["question word"], {**facts, "pattern": "waar with a preposition"})
        if len(tokens) < word_size + 3 or not self.subject(tokens[word_size + 1]):
            return None
        wrong = " ".join([*words[:word_size], *words[word_size + 1:], words[word_size]])
        return self.mistake(pair, start, end, wrong, facts["question word"], {**facts, "pattern": "verb at the end"})


class VerbBracketQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if text.rstrip().endswith("?") or not plain(text, tokens) or not self.subject(tokens[0]) or len(tokens) < 5:
            return None
        finite, middle, last = tokens[1], tokens[2:-1], tokens[-1]
        if not 2 <= len(middle) <= MAX_MIDDLE or any(self.finite(token) or token.lower in self.lexicon.verbs for token in middle):
            return None
        pattern = self.ending(finite, tokens, last)
        if pattern is None:
            return None
        return self.order(pair, tokens[1:], pattern, {"pattern": pattern})

    def ending(self, finite: Token, tokens: list[Token], last: Token) -> str | None:
        lemmas = {reading.verb.infinitive for reading in self.finite(finite)}
        if lemmas & MODALS and last.lower in self.lexicon.verbs and last.lower in self.vocabulary.lemmas:
            return "infinitive"
        participle_verbs = [verb for verb in self.lexicon.participles.get(last.lower, []) if verb.infinitive in self.vocabulary.lemmas]
        if len(participle_verbs) == 1 and perfect_auxiliary(self.lexicon, tokens[1:2]) in participle_verbs[0].auxiliaries:
            return "participle"
        readings = self.lexicon.presents.get(finite.lower, []) + self.lexicon.pasts.get(finite.lower, [])
        if any(reading.verb.particle == last.lower and reading.verb.infinitive in self.vocabulary.lemmas for reading in readings) and not any(
            token.lower in PRONOMINAL_ADVERBS for token in tokens[2:-1]
        ):
            return "particle"
        return None


class GeenNietQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        tokens = tokenize(pair.dutch.text)
        if any(token.lower == "maar" for token in tokens):
            return None
        for index, token in enumerate(tokens):
            if token.lower not in ("geen", "niet") or token.text != token.lower:
                continue
            following = tokens[index + 1] if index + 1 < len(tokens) else None
            pattern = self.pattern(token.lower, following)
            if pattern is None:
                continue
            question = replace(pair.dutch.text, token.start, token.end, GAP)
            return Question(
                pair.dutch, pair.translation, question, (token.start, token.start + len(GAP)), (token.text,), pattern,
                options=("geen", "niet"), facts={"pattern": pattern},
            )
        return None

    def pattern(self, word: str, following: Token | None) -> str | None:
        next_word = following.lower if following else None
        noun = following is not None and following.text == next_word and self.lexicon.parts_of_speech.get(next_word) == {"noun"}
        if word == "geen":
            if noun and self.lexicon.article(next_word) and next_word not in self.lexicon.plurals:
                return "geen for een"
            if noun:
                return "geen before a plural or uncountable noun"
            return None
        if noun:
            return None
        if following is None or self.finite(following) or next_word in self.lexicon.verbs:
            return "niet with a verb"
        if next_word in ARTICLES:
            return "niet before de, het or mijn"
        if "adj" in self.lexicon.parts_of_speech.get(next_word, set()):
            return "niet with an adjective"
        return None
