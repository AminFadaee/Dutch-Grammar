import dataclasses
from enum import Enum
from functools import cache

from dutch_grammar.lexicon import Lexicon
from dutch_grammar.nt2lex import LEVELS
from dutch_grammar.questions import Question


class Given(Enum):
    INFINITIVE = "infinitive"
    SINGULAR = "singular"
    ADJECTIVE = "adjective"
    NOUN = "noun"
    ARTICLE = "article"


def given_for(kind: Given, question: Question, lexicon: Lexicon) -> tuple[str, str] | None:
    facts = question.facts
    if kind is Given.INFINITIVE:
        return ("Infinitive", infinitive(facts["verb"], question.accept[0], lexicon)) if facts.get("verb") else None
    if kind is Given.SINGULAR:
        return ("Singular", facts["noun"]) if facts.get("noun") else None
    if kind is Given.ADJECTIVE:
        return "Adjective", question.group
    if kind is Given.NOUN:
        return "Noun", question.group
    noun = facts.get("noun") or question.group
    if noun.lower() == question.accept[0].lower():
        return None
    article = "de" if noun in lexicon.plurals else lexicon.article(noun)
    return ("Noun", f"{article} {noun}") if article else None


def infinitive(verb: str, answer: str, lexicon: Lexicon) -> str:
    for found in lexicon.verbs.get(verb, ()):
        if found.particle and not answer.lower().startswith(found.particle):
            return found.base
    return verb


def prepared(question: Question, kind: Given | None, heard: bool, lexicon: Lexicon) -> Question:
    given = question.given or (given_for(kind, question, lexicon) if kind else None)
    return dataclasses.replace(question, given=given, heard=question.accept[0] if heard else None)


class Familiarity:
    def __init__(self, levels: dict[str, str], lexicon: Lexicon):
        self.levels = levels
        self.lexicon = lexicon

    def lemmas(self, word: str) -> set[str]:
        lexicon = self.lexicon
        found = {word, *lexicon.singulars.get(word, ())}
        found |= {reading.verb.infinitive for reading in lexicon.presents.get(word, []) + lexicon.pasts.get(word, [])}
        found |= {verb.infinitive for verb in lexicon.participles.get(word, [])}
        found |= {adjective.base for adjective in lexicon.adjectives.get(word, []) + lexicon.compared.get(word, [])}
        return found

    def word(self, question: Question) -> str:
        words = (question.given[1] if question.given else question.group).split()
        return words[-1].lower() if words else ""

    def known(self, question: Question, level: str) -> bool:
        return self.known_word(self.word(question), level)

    @cache
    def known_word(self, word: str, level: str) -> bool:
        return any(lemma in self.levels and LEVELS.index(self.levels[lemma]) <= LEVELS.index(level) for lemma in self.lemmas(word))
