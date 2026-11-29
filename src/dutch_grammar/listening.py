import random
import re
from collections import Counter
from collections.abc import Iterable

from dutch_grammar.lexicon import Lexicon
from dutch_grammar.questions import GAP, Question
from dutch_grammar.tatoeba import Pair, Sentence
from dutch_grammar.text import tokenize

LENGTH_CONTRASTS = (("a", "aa"), ("e", "ee"), ("o", "oo"), ("u", "uu"), ("i", "ie"))
VOWEL_CONTRASTS = (
    ("ui", "ou"), ("ui", "oe"), ("ui", "uu"), ("eu", "u"), ("eu", "ee"), ("eu", "oo"), ("oe", "o"), ("oe", "oo"),
    ("ou", "oe"), ("ie", "ee"), ("ij", "ee"), ("ei", "ee"), ("au", "aa"),
)
VOWEL_GROUP = re.compile(r"ij|[aeiouy]+")
MIN_SEEN = 20
WORD = re.compile(r"[a-zë]{2,}")


def common_words(pairs: Iterable[Pair], lexicon: Lexicon) -> set[str]:
    seen = Counter(token.lower for pair in pairs for token in tokenize(pair.dutch.text) if token.text == token.lower)
    return {
        word for word, count in seen.items() if count >= MIN_SEEN and WORD.fullmatch(word) and (word in lexicon.glosses or verb_readings(word, lexicon))
    }


def minimal_pairs(words: set[str], contrasts: tuple[tuple[str, str], ...]) -> list[tuple[str, str, str]]:
    found = []
    for word in sorted(words):
        for match in VOWEL_GROUP.finditer(word):
            for first, second in contrasts:
                if match.group() != first or (first == "e" and match.end() == len(word)):
                    continue
                other = word[:match.start()] + second + word[match.end():]
                if other in words:
                    found.append((word, other, f"{first}/{second}"))
    return found


def verb_readings(word: str, lexicon: Lexicon) -> list:
    return lexicon.presents.get(word, []) + lexicon.pasts.get(word, [])


def meaning(word: str, lexicon: Lexicon) -> str:
    if word in lexicon.glosses:
        return lexicon.glosses[word]
    readings = sorted(verb_readings(word, lexicon), key=lambda reading: (reading.verb.particle is not None, reading.verb.infinitive))
    return f"a form of {readings[0].verb.infinitive}"


def r_pairs(words: set[str]) -> list[tuple[str, str, str]]:
    found = []
    for word in sorted(words):
        for index, letter in enumerate(word):
            other = word[:index] + word[index + 1:]
            if letter == "r" and other in words:
                place = "at the start" if index == 0 else "after a vowel" if word[index - 1] in "aeiouy" else "after a consonant"
                found.append((word, other, f"r {place}"))
    return found


def listening_questions(pairs: list[tuple[str, str, str]], lexicon: Lexicon) -> list[Question]:
    questions = []
    for first, second, contrast in pairs:
        for heard, other in ((first, second), (second, first)):
            options = [heard, other]
            random.Random(heard).shuffle(options)
            questions.append(Question(
                Sentence(0, heard, ""), Sentence(0, meaning(heard, lexicon), ""), GAP, (0, len(GAP)), (heard,), f"{first}/{second}",
                options=tuple(options), facts={"pattern": contrast},
            ))
    return questions
