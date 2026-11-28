from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.tatoeba import Pair, Sentence
from dutch_grammar.vocabulary import Vocabulary


def verb(word: str, template: str, present: list[str], past: tuple[str, str], participle: str, particle: str | None = None) -> dict:
    first, second, *rest = present
    forms = [{"form": template, "tags": ["inflection-template"]}]
    forms += [{"form": first, "tags": ["first-person", "present", "singular"]}]
    forms += [{"form": form, "tags": ["present", "second-person", "singular"]} for form in [second, *rest[:-2]]]
    forms += [{"form": second, "tags": ["formal", "present", "second-person", "singular"]}]
    forms += [
        {"form": rest[-2], "tags": ["present", "singular", "third-person"]},
        {"form": rest[-1], "tags": ["plural", "present"]},
        {"form": past[0], "tags": ["first-person", "past", "singular"]},
        {"form": past[1], "tags": ["past", "plural"]},
        {"form": participle, "tags": ["participle", "past"]},
    ]
    args = {"sep": particle} if particle else {}
    return {"word": word, "pos": "verb", "senses": [{"glosses": [word]}], "forms": forms, "inflection_templates": [{"name": template, "args": args}]}


def plural_of(plural: str, singular: str) -> dict:
    return {"word": plural, "pos": "noun", "senses": [{"form_of": [{"word": singular}], "glosses": [f"plural of {singular}"]}]}


def noun(word: str, gender: str, plural: str) -> dict:
    return {
        "word": word, "pos": "noun", "senses": [{"glosses": [word]}],
        "head_templates": [{"name": "nl-noun", "args": {"1": gender}}], "forms": [{"form": plural, "tags": ["plural"]}],
    }


ENTRIES = [
    verb("werken", "nl-conj-wk", ["werk", "werkt", "werk", "werkt", "werken"], ("werkte", "werkten"), "gewerkt"),
    verb("leven", "nl-conj-wk", ["leef", "leeft", "leef", "leeft", "leven"], ("leefde", "leefden"), "geleefd"),
    verb("lopen", "nl-conj-st", ["loop", "loopt", "loop", "loopt", "lopen"], ("liep", "liepen"), "gelopen"),
    verb("kunnen", "nl-conj-irr", ["kan", "kunt", "kan", "kun", "kan", "kunnen"], ("kon", "konden"), "gekund"),
    verb("zijn", "nl-conj-irr", ["ben", "bent", "ben", "is", "zijn"], ("was", "waren"), "geweest"),
    verb("hebben", "nl-conj-irr", ["heb", "hebt", "heb", "heeft", "hebben"], ("had", "hadden"), "gehad"),
    verb("begrijpen", "nl-conj-st", ["begrijp", "begrijpt", "begrijp", "begrijpt", "begrijpen"], ("begreep", "begrepen"), "begrepen"),
    noun("huis", "n", "huizen"),
    noun("hond", "m", "honden"),
    noun("boek", "n", "boeken"),
]


def lexicon():
    return build_lexicon(ENTRIES)


def vocabulary(lexicon_=None):
    lexicon_ = lexicon_ or lexicon()
    return Vocabulary(frozenset({"werken", "leven", "lopen", "kunnen", "zijn", "hebben", "begrijpen", "huis", "hond", "boek"}), lexicon_)


def pair(text: str, id_: int = 1) -> Pair:
    return Pair(Sentence(id_, text, "author"), Sentence(id_ + 1000, "translation", "translator"))
