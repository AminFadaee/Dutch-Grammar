from dutch_grammar.lexicon import Lexicon
from dutch_grammar.questions import GAP, Question
from dutch_grammar.tatoeba import Pair
from dutch_grammar.text import replace, tokenize

ARTICLES = ("de", "het")
NOUN_ONLY = {"noun"}


class ArticleQuestions:
    def __init__(self, lexicon: Lexicon):
        self.lexicon = lexicon
        self.disagreements: list[str] = []

    def __call__(self, pair: Pair) -> Question | None:
        text = pair.dutch.text
        tokens = tokenize(text)
        for article, noun in zip(tokens, tokens[1:]):
            if article.lower not in ARTICLES or noun.text != noun.lower or text[article.end:noun.start] != " ":
                continue
            if self.lexicon.parts_of_speech.get(noun.text) != NOUN_ONLY or noun.text in self.lexicon.plurals:
                continue
            expected = self.lexicon.article(noun.text)
            if expected is None:
                continue
            if expected != article.lower:
                if article.lower == "de":
                    self.disagreements.append(f"{pair.dutch.id} {text}: Wiktionary has {expected} {noun.text}")
                continue
            question = replace(text, article.start, article.end, GAP)
            return Question(
                pair.dutch, pair.translation, question, (article.start, article.start + len(GAP)), (article.text,),
                group=noun.text, options=ARTICLES, facts={"noun": noun.text, "article": expected},
            )
        return None
