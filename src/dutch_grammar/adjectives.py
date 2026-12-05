from dutch_grammar.lexicon import Adjective
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import Token, tokenize
from dutch_grammar.verb_order import plain
from dutch_grammar.word_order import WordOrder

DEFINITE_HET = {"het", "dit", "dat", "mijn", "jouw", "zijn", "haar", "ons", "uw", "hun"}
INDEFINITE = {"een", "geen", "elk", "ieder", "veel", "zo'n", "welk"}
LINKING_VERBS = {"zijn", "worden", "blijven", "lijken"}
FREQUENCY = ("altijd", "meestal", "vaak", "soms", "zelden", "nooit")
SHORT_PRONOUNS = {"het", "hem", "me", "mij", "ze", "ons", "je"}
LIKING = {"graag", "liever"}
MAX_REST = 3


class AdjectiveReader(WordOrder):
    def adjective(self, token: Token) -> Adjective | None:
        adjectives = self.lexicon.adjectives.get(token.text, [])
        word_types = self.lexicon.parts_of_speech.get(token.lower, set())
        if len(adjectives) != 1 or token.text != token.lower or word_types & {"prep", "verb"} or token.lower in self.lexicon.participles:
            return None
        return adjectives[0]

    def ending(self, tokens: list[Token], index: int, text: str) -> tuple[str, str] | None:
        if index + 1 >= len(tokens) or index == 0:
            return None
        before, adjective_token, noun = tokens[index - 1], tokens[index], tokens[index + 1]
        if text[before.end:adjective_token.start] != " " or text[adjective_token.end:noun.start] != " " or noun.text != noun.lower:
            return None
        if self.lexicon.parts_of_speech.get(noun.text) != {"noun"}:
            return None
        adjective = self.adjective(adjective_token)
        if adjective is None:
            return None
        if noun.text in self.lexicon.plurals and self.lexicon.singulars.get(noun.text):
            return "plural", adjective.inflected
        article = self.lexicon.article(noun.text)
        if article == "de":
            return "de-word", adjective.inflected
        if article != "het":
            return None
        if before.lower in DEFINITE_HET:
            return "het-word after het, dit or mijn", adjective.inflected
        if before.lower in INDEFINITE:
            return "het-word after een or no article", adjective.base
        bare = self.finite(before) and "adv" not in self.lexicon.parts_of_speech.get(adjective_token.lower, set())
        return ("het-word after een or no article", adjective.base) if bare else None


class AdjectiveEndingQuestions(AdjectiveReader):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        for index, token in enumerate(tokens):
            found = self.ending(tokens, index, text)
            if found is None or found[1] != token.text:
                continue
            pattern, _ = found
            adjective = self.adjective(token)
            other = adjective.base if token.text == adjective.inflected else adjective.inflected
            facts = {"adjective": adjective.base, "noun": tokens[index + 1].lower, "pattern": pattern}
            if not self.mistakes:
                return self.choice(pair, token.start, token.end, other, adjective.base, facts)
            return self.mistake(pair, token.start, token.end, other, adjective.base, facts)
        return None


class PredicativeQuestions(AdjectiveReader):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        noun_subject = (
            len(tokens) > 2 and tokens[0].lower in DEFINITE_HET | INDEFINITE | {"de", "deze", "die"}
            and self.lexicon.article(tokens[1].lower) is not None and tokens[1].text == tokens[1].lower
        )
        position = 2 if noun_subject else 1
        if len(tokens) <= position or not {reading.verb.infinitive for reading in self.finite(tokens[position])} & LINKING_VERBS:
            return None
        linking = [position]
        makers = [self.after_verb, self.before_noun]
        if pair.dutch.id % 2:
            makers.reverse()
        return next((question for make in makers if (question := make(pair, tokens, linking[0]))), None)

    def after_verb(self, pair: Pair, tokens: list[Token], verb: int) -> Question | None:
        last = tokens[-1]
        adjective = self.adjective(last)
        if adjective is None or last.text != adjective.base or len(tokens) - 1 <= verb:
            return None
        if pair.dutch.text[last.end:].strip() not in (".", "!", "?", ""):
            return None
        return self.choice(pair, last.start, last.end, adjective.inflected, adjective.base, {"adjective": adjective.base, "pattern": "after the verb"})

    def before_noun(self, pair: Pair, tokens: list[Token], verb: int) -> Question | None:
        for index in range(verb + 1, len(tokens) - 1):
            token = tokens[index]
            found = self.ending(tokens, index, pair.dutch.text)
            if found is None or found[1] != token.text:
                continue
            adjective = self.adjective(token)
            other = adjective.base if token.text == adjective.inflected else adjective.inflected
            return self.choice(pair, token.start, token.end, other, adjective.base, {"adjective": adjective.base, "pattern": "before a noun"})
        return None


class LikingQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if len(tokens) < 3 or not plain(text, tokens):
            return None
        question = text.rstrip().endswith("?")
        verb_index, word_index = (0, 2) if question else (1, 2)
        if len(tokens) <= word_index or tokens[word_index].lower not in LIKING:
            return None
        subject = tokens[1] if question else tokens[0]
        verb, word = tokens[verb_index], tokens[word_index]
        if not self.subject(subject) or not self.finite(verb) or len(tokens) - word_index - 1 > MAX_REST:
            return None
        rest = tokens[word_index + 1:]
        facts = {"pattern": "question" if question else word.lower, "verb": verb.lower}
        if not self.mistakes:
            words = tokens if question else tokens[1:]
            return self.order(pair, words, word.lower, facts) if len(words) >= 3 else None
        if question:
            return None
        rest_text = " ".join(token.text for token in rest)
        wrongs = [
            f"{word.text} {verb.text}" + (f" {rest_text}" if rest_text else ""),
            f"{word.text} {rest_text}" if rest and self.lexicon.article(rest[-1].lower) else None,
            f"{verb.text} meer graag" + (f" {rest_text}" if rest_text else "") if word.lower == "liever" else None,
        ]
        usable = [wrong for wrong in wrongs if wrong]
        return self.mistake(pair, verb.start, tokens[-1].end, usable[pair.dutch.id // 2 % len(usable)], verb.lower, facts)


class FrequencyQuestions(WordOrder):
    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        if len(tokens) < 3 or text.rstrip().endswith("?") or not plain(text, tokens):
            return None
        subject, verb = tokens[0], tokens[1]
        if not self.subject(subject) or not self.finite(verb):
            return None
        pronoun = tokens[2].lower in SHORT_PRONOUNS and len(tokens) > 3
        adverb_index = 3 if pronoun else 2
        if adverb_index >= len(tokens) or tokens[adverb_index].lower not in FREQUENCY or len(tokens) - adverb_index - 1 > MAX_REST:
            return None
        adverb = tokens[adverb_index]
        facts = {"pattern": "with a pronoun" if pronoun else "without a pronoun", "adverb": adverb.lower}
        if not self.mistakes:
            return self.order(pair, tokens[1:], adverb.lower, facts)
        after = " ".join(token.text for token in tokens[adverb_index + 1:])
        tail = f" {after}" if after else ""
        wrongs = []
        if pronoun:
            wrongs.append(f"{verb.text} {adverb.text} {tokens[2].text}{tail}")
        if adverb.lower == "nooit":
            wrongs.append(" ".join(token.text for token in tokens[1:adverb_index + 1]) + " niet" + tail)
        if not pronoun:
            wrongs.append(f"{adverb.text} {verb.text}{tail}")
        return self.mistake(pair, verb.start, tokens[-1].end, wrongs[pair.dutch.id // 2 % len(wrongs)], adverb.lower, facts)
