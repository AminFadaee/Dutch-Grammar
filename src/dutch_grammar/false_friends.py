import re

from dutch_grammar.dutch_fluency import Rule
from dutch_grammar.lexicon import Lexicon
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import capitalized_like, tokenize
from dutch_grammar.vocabulary import Vocabulary
from dutch_grammar.word_order import WordOrder

PAIR_LINE = re.compile(r"^- _(?:de |het )?([^_]+)_ = [^(\n]*\(([^)\n]*)\)", re.MULTILINE)
ITALIC = re.compile(r"_(?:de |het )?([^_]+)_")


def false_friend_pairs(rule: Rule) -> list[tuple[str, str]]:
    pattern = rule.details.split("## Examples")[0]
    return [(false, true) for match in PAIR_LINE.finditer(pattern) for false in [match[1]] for true in ITALIC.findall(match[2])]


def matching_forms(first: str, second: str, lexicon: Lexicon) -> dict[str, str]:
    forms = {first: second}
    if lexicon.verbs.get(first) and lexicon.verbs.get(second):
        one, other = lexicon.verbs[first][0], lexicon.verbs[second][0]
        for table in ("present", "past"):
            for key, form in getattr(one, table).items():
                if key in getattr(other, table):
                    forms.setdefault(form, getattr(other, table)[key])
        if one.participle and other.participle:
            forms[one.participle] = other.participle
    for adjective in lexicon.adjectives.get(first, []):
        for partner in lexicon.adjectives.get(second, []):
            if adjective.base == first and partner.base == second:
                forms[adjective.inflected] = partner.inflected
    return forms


class FalseFriendQuestions(WordOrder):
    def __init__(self, lexicon: Lexicon, vocabulary: Vocabulary, pairs: list[tuple[str, str]]):
        super().__init__(lexicon, vocabulary)
        self.partners = {}
        for false, true in pairs:
            for first, second in ((false, true), (true, false)):
                for form, partner in matching_forms(first, second, lexicon).items():
                    self.partners.setdefault(form, (partner, f"{false}/{true}"))

    def __call__(self, pair: Pair) -> Question | None:
        for token in tokenize(pair.dutch.text):
            if token.lower not in self.partners:
                continue
            partner, friends = self.partners[token.lower]
            wrong = capitalized_like(partner, token.text)
            return self.choice(pair, token.start, token.end, wrong, friends, {"pattern": friends})
        return None
