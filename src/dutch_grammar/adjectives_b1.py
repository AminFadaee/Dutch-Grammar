import random

from dutch_grammar.lexicon import Clause, Person
from dutch_grammar.past import DETERMINERS, SUBJECTS
from dutch_grammar.questions import GAP, Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, replace, tokenize
from dutch_grammar.word_order import WordOrder
from dutch_grammar.word_order_a2 import mistake_of

COMPARATIVE_GROUP = "comparative"
ELSE_WORDS = {"iets", "niets", "iemand", "niemand", "ergens", "nergens"}
FORMS = ("ander", "andere", "anders")
EN_GEEN = {"een", "geen"}
LINKING_VERBS = {"zijn", "worden", "blijven", "lijken"}


class MeestQuestions(WordOrder):
    def participle_superlative(self, tokens: list[Token], index: int) -> Token | None:
        if tokens[index].lower != "meest" or index + 2 >= len(tokens):
            return None
        word, noun = tokens[index + 1], tokens[index + 2]
        stem = word.lower.removesuffix("e")
        if stem not in self.lexicon.participles or not self.lexicon.article(noun.lower) and noun.lower not in self.lexicon.plurals:
            return None
        return word

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        options = []
        for index, token in enumerate(tokens):
            participle = self.participle_superlative(tokens, index)
            if participle is not None:
                stem = participle.lower.removesuffix("e")
                if not any(adjective.superlative for adjective in self.lexicon.adjectives.get(stem, [])):
                    options.append((token.start, participle.end, f"{stem}ste", stem, "-ste on a participle"))
                if tokens[index + 2].lower not in self.lexicon.plurals:
                    options.append((token.start, token.end, "meeste", stem, "meeste before an adjective"))
                continue
            compared = [adjective for adjective in self.lexicon.compared.get(token.lower, []) if adjective.comparative == token.lower]
            if index and len(compared) == 1 and any(later.lower == "dan" for later in tokens[index + 1:index + 4]) and tokens[index - 1].lower != "meer":
                options.append((token.start, token.end, f"meer {token.text}", COMPARATIVE_GROUP, "meer and -er together"))
        return mistake_of(self, pair, options)


class AnderQuestions(WordOrder):
    def regular(self, verb: Token, subject: Token) -> str:
        if subject.lower in ("je", "jij"):
            forms = {
                reading.verb.present_form(Person.SECOND, Clause.MAIN)
                for reading in self.finite(verb) if reading.person is Person.SECOND_INVERTED
            }
            if len(forms) == 1 and None not in forms:
                return forms.pop()
        return verb.text

    def linking(self, token: Token) -> bool:
        return any(reading.verb.infinitive in LINKING_VERBS for reading in self.finite(token))

    def expected(self, tokens: list[Token], index: int) -> tuple[str, str] | None:
        token = tokens[index]
        before = tokens[index - 1].lower if index else ""
        following = tokens[index + 1] if index + 1 < len(tokens) else None
        if token.lower == "anders":
            if before in ELSE_WORDS:
                return "anders", f"{before} anders"
            if index and self.linking(tokens[index - 1]) and (following is None or following.lower == "dan"):
                return "anders", "anders after zijn"
            return None
        if before in ("of", "één") or before == "een" and following is not None and following.lower == "één":
            return None
        if following is None or following.text != following.lower or any(word.lower == "één" for word in tokens[index - 2:index]):
            return None
        plural = following.lower in self.lexicon.plurals and self.lexicon.article(following.lower) is None
        article = None if plural else self.lexicon.article(following.lower)
        if not plural and article is None or self.lexicon.parts_of_speech.get(following.lower, set()) - {"noun"}:
            return None
        if before in EN_GEEN and article == "het":
            return "ander", "een or geen with a het-word"
        if before in DETERMINERS | {"het"} or plural or article == "de":
            return "andere", "plural" if plural else "de-word" if article == "de" else "after de or het"
        if article == "het" and before not in DETERMINERS:
            return "ander", "het-word without an article"
        return None

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        for index, token in enumerate(tokens):
            if token.lower not in FORMS or index == 0:
                continue
            found = self.expected(tokens, index)
            if found is None or found[0] != token.lower:
                continue
            form, pattern = found
            facts = {"pattern": pattern}
            group = tokens[index + 1].lower if form != "anders" else tokens[index - 1].lower
            if not self.mistakes:
                options = [form, *(other for other in FORMS if other != form)]
                random.Random(pair.dutch.id).shuffle(options)
                question = replace(text, token.start, token.end, GAP)
                return Question(pair.dutch, pair.translation, question, (token.start, token.start + len(GAP)), (token.text,), group, options=tuple(options), facts=facts)
            wrong = {"ander": "andere", "andere": "ander", "anders": "ander" if pattern == "anders after zijn" else "andere"}[form]
            options = [(token.start, token.end, wrong, group, f"{wrong} for {form}")]
            return mistake_of(self, pair, options)
        if self.mistakes and len(tokens) > 3:
            for index, token in enumerate(tokens[:-2]):
                if token.lower == "anders" and index and text[tokens[index - 1].end:token.start].strip() == ",":
                    verb, subject = tokens[index + 1], tokens[index + 2]
                    if self.finite(verb) and subject.lower in SUBJECTS:
                        wrong = f"{subject.text} {self.regular(verb, subject)}"
                        return self.mistake(pair, verb.start, subject.end, wrong, "anders", {"pattern": "no inversion after anders"})
        return None
