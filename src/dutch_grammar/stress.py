import random
import re

from dutch_grammar.lexicon import Lexicon
from dutch_grammar.listening import meaning
from dutch_grammar.questions import Question
from dutch_grammar.tatoeba import Sentence

IPA_VOWELS = "aeiouyɛɪɔʏœəɑøʌɐæɵ"
PRIMARY_STRESS = "ˈ"
NUCLEUS = re.compile(rf"[{IPA_VOWELS}][{IPA_VOWELS}ːˑ̯̃]*")
SYLLABLE_BREAKS = re.compile(r"[.ˌˈ]")
MIN_SYLLABLES = 2
MAX_SYLLABLES = 4
UNSTRESSED_PREFIXES = ("be", "ge", "ver", "ont", "her")
SEPARABLE_PREFIXES = {"aan", "af", "bij", "door", "in", "mee", "mis", "na", "neer", "om", "op", "over", "terug", "toe", "uit", "voor", "weg"}
STRESSED_ENDINGS = ("ij", "in", "es", "teit")
NUCLEUS_LETTERS = re.compile(r"[aeiouy]")


def nuclei(ipa: str) -> int:
    return sum(len(NUCLEUS.findall(part)) for part in SYLLABLE_BREAKS.split(ipa))


def stressed_syllable(ipa: str, syllables: int) -> int | None:
    ipa = ipa.strip("/[]").replace("(", "").replace(")", "")
    if ipa.count(PRIMARY_STRESS) != 1 or nuclei(ipa) != syllables:
        return None
    return nuclei(ipa.split(PRIMARY_STRESS)[0])


def is_verb(word: str, lexicon: Lexicon) -> bool:
    return word in lexicon.verbs or lexicon.is_finite(word) or word in lexicon.participles


def stressed_ending(part: str) -> bool:
    return any(part.endswith(ending) and not NUCLEUS_LETTERS.search(part[:-len(ending)]) for ending in STRESSED_ENDINGS)


def stress_pattern(word: str, parts: tuple[str, ...], stressed: int, lexicon: Lexicon) -> str | None:
    last = len(parts) - 1
    if stressed and parts[0] in UNSTRESSED_PREFIXES:
        return "unstressed prefix"
    if stressed == 0 and parts[0] in SEPARABLE_PREFIXES and is_verb(word, lexicon):
        return "separable prefix"
    if (stressed == last and stressed_ending(parts[-1])) or (len(parts) > 2 and stressed == last - 1 and word.endswith("eren")):
        return "stressed ending"
    if stressed == last and lexicon.lemmas.get(word, {word}) & lexicon.french_loans:
        return "French loanword"
    return "first syllable" if stressed == 0 else None


def written_with_stress(parts: tuple[str, ...], stressed: int) -> str:
    return "".join(part.upper() if index == stressed else part for index, part in enumerate(parts))


def stress_questions(words: set[str], lexicon: Lexicon) -> list[Question]:
    questions = []
    for word in sorted(words):
        if word not in lexicon.pronunciations:
            continue
        ipa, parts = lexicon.pronunciations[word]
        if "".join(parts) != word or not MIN_SYLLABLES <= len(parts) <= MAX_SYLLABLES:
            continue
        stressed = stressed_syllable(ipa, len(parts))
        if stressed is None or not (pattern := stress_pattern(word, parts, stressed, lexicon)):
            continue
        answer = written_with_stress(parts, stressed)
        options = [written_with_stress(parts, index) for index in range(len(parts))]
        random.Random(word).shuffle(options)
        questions.append(Question(
            Sentence(0, answer, ""), Sentence(0, meaning(word, lexicon), ""), word, (0, len(word)), (answer,), word,
            options=tuple(options), facts={"pattern": pattern}, spoken=word,
        ))
    return questions
