import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

DATA = Path("data")
CACHE = Path(".cache")
BUILD = Path("build")
QUESTIONS_PER_RULE = 100
FORM_OVERRIDES = "form_overrides.json"
ZIJN_HEBBEN = frozenset({"zijn", "hebben"})
GAAN = frozenset({"gaan"})
IRREGULAR = frozenset({"gaan", "doen", "staan", "slaan", "komen", "willen", "kunnen", "zullen", "mogen"})


def write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def report(title: str, items: list) -> None:
    print(f"{title}: {len(items)}", file=sys.stderr)
    for item in items:
        print(f"  {item}", file=sys.stderr)


def run_rules(args: argparse.Namespace) -> None:
    from dutch_grammar.dutch_fluency import INDEX_URL, LICENSE, fetch_rules

    rules = fetch_rules(args.cache_dir)
    write_json(args.output, {"source": {"url": INDEX_URL, "license": LICENSE}, "rules": [asdict(rule) for rule in rules]})
    print(f"Wrote {len(rules)} rules to {args.output}", file=sys.stderr)


def load_sources(args: argparse.Namespace):
    from dutch_grammar.lexicon import WIKTIONARY_URL, apply_overrides, build_lexicon, read_entries
    from dutch_grammar.sources import download
    from dutch_grammar.tatoeba import URLS, Files, pairs
    from dutch_grammar.vocabulary import DUOLINGO_DUTCH_URL, Vocabulary, read_lemmas

    wiktionary = download(WIKTIONARY_URL, args.cache_dir)
    duolingo = download(DUOLINGO_DUTCH_URL, args.cache_dir, "duolingo-dutch-lexicon.json")
    tatoeba = [download(url, args.cache_dir) for url in URLS]
    print("Reading Wiktionary", file=sys.stderr)
    lexicon = build_lexicon(read_entries(wiktionary.path))
    apply_overrides(lexicon, json.loads((DATA / FORM_OVERRIDES).read_text(encoding="utf-8")))
    vocabulary = Vocabulary(frozenset(read_lemmas(duolingo.path)), lexicon)
    print("Reading Tatoeba", file=sys.stderr)
    corpus = pairs(Files(*(item.path for item in tatoeba)))
    sources = {
        "tatoeba": [{"url": item.url, "last_modified": item.last_modified} for item in tatoeba],
        "wiktionary": {"url": wiktionary.url, "last_modified": wiktionary.last_modified},
        "vocabulary": {"url": duolingo.url},
    }
    return lexicon, vocabulary, corpus, sources


def run_questions(args: argparse.Namespace) -> None:
    from dutch_grammar.adjectives import AdjectiveEndingQuestions, FrequencyQuestions, LikingQuestions, PredicativeQuestions
    from dutch_grammar.articles import ArticleQuestions
    from dutch_grammar.pronouns import (
        DemonstrativeQuestions, FormalQuestions, ObjectPronounQuestions, PossessiveQuestions, QuestionWordQuestions,
        StressedPronounQuestions, SubjectPronounQuestions,
    )
    from dutch_grammar.small_words import (
        CalendarQuestions, ClockQuestions, NumberQuestions, PlacePrepositionQuestions, TimePrepositionQuestions, fixed_prepositions,
    )
    from dutch_grammar.clauses import ClauseQuestions
    from dutch_grammar.deck_rules import check_rules, read_deck_rules, read_rules
    from dutch_grammar.nouns import EenQuestions, PluralEnding, PluralQuestions
    from dutch_grammar.past import MistakeQuestions, PastQuestions, VerbClass
    from dutch_grammar.present import (
        ImperativeQuestions, IrregularPresentQuestions, JijQuestions, PresentTenseQuestions, StemQuestions,
    )
    from dutch_grammar.questions import OrderIndex, QuestionType, generate, select, to_dict
    from dutch_grammar.participles import KofschipQuestions, ParticipleQuestions
    from dutch_grammar.verb_order import Mistake, ModalQuestions, PerfectQuestions, SeparableQuestions
    from dutch_grammar.word_order import (
        GeenNietQuestions, InversionQuestions, VerbBracketQuestions, VerbSecondQuestions, WhQuestions, YesNoQuestions,
    )
    from dutch_grammar.text import tokenize

    deck_rules = read_deck_rules(args.deck_rules)
    check_rules(deck_rules, read_rules(args.rules))
    lexicon, vocabulary, corpus, sources = load_sources(args)
    articles = ArticleQuestions(lexicon)
    written = frozenset(token.lower for pair in corpus for token in tokenize(pair.dutch.text))
    order_index = OrderIndex(corpus)
    generators = {
        ("de-or-het", QuestionType.CHOOSE): articles,
        ("een", QuestionType.FIND_MISTAKE): EenQuestions(lexicon, vocabulary),
        ("plurals-en", QuestionType.CHANGE_FORM): PluralQuestions(lexicon, PluralEnding.EN, mistakes=False),
        ("plurals-en", QuestionType.FIND_MISTAKE): PluralQuestions(lexicon, PluralEnding.EN, mistakes=True, written=written),
        ("plurals-s", QuestionType.CHANGE_FORM): PluralQuestions(lexicon, PluralEnding.S, mistakes=False),
        ("plurals-s", QuestionType.FIND_MISTAKE): PluralQuestions(lexicon, PluralEnding.S, mistakes=True, written=written),
        ("verb-stem", QuestionType.CHANGE_FORM): StemQuestions(lexicon, vocabulary, mistakes=False),
        ("verb-stem", QuestionType.FIND_MISTAKE): StemQuestions(lexicon, vocabulary, mistakes=True, written=written),
        ("present-tense", QuestionType.CHANGE_FORM): PresentTenseQuestions(lexicon, vocabulary, mistakes=False),
        ("present-tense", QuestionType.FIND_MISTAKE): PresentTenseQuestions(lexicon, vocabulary, mistakes=True),
        ("jij-inversion", QuestionType.CHOOSE): JijQuestions(lexicon, vocabulary),
        ("zijn-and-hebben", QuestionType.CHANGE_FORM): IrregularPresentQuestions(lexicon, vocabulary, ZIJN_HEBBEN, mistakes=False),
        ("zijn-and-hebben", QuestionType.FIND_MISTAKE): IrregularPresentQuestions(lexicon, vocabulary, ZIJN_HEBBEN, mistakes=True, written=written),
        ("irregular-present", QuestionType.CHANGE_FORM): IrregularPresentQuestions(lexicon, vocabulary, IRREGULAR, mistakes=False),
        ("irregular-present", QuestionType.FIND_MISTAKE): IrregularPresentQuestions(lexicon, vocabulary, IRREGULAR, mistakes=True, written=written),
        ("modal-verbs", QuestionType.ORDER): ModalQuestions(lexicon, vocabulary, mistakes=False),
        ("modal-verbs", QuestionType.FIND_MISTAKE): ModalQuestions(lexicon, vocabulary, mistakes=True),
        ("separable-verbs", QuestionType.ORDER): SeparableQuestions(lexicon, vocabulary, mistakes=False),
        ("separable-verbs", QuestionType.FIND_MISTAKE): SeparableQuestions(lexicon, vocabulary, mistakes=True),
        ("imperative", QuestionType.CHANGE_FORM): ImperativeQuestions(lexicon, vocabulary, mistakes=False),
        ("imperative", QuestionType.FIND_MISTAKE): ImperativeQuestions(lexicon, vocabulary, mistakes=True),
        ("perfect-tense", QuestionType.ORDER): PerfectQuestions(lexicon, vocabulary, mistakes=False),
        ("perfect-tense", QuestionType.FIND_MISTAKE): PerfectQuestions(lexicon, vocabulary, mistakes=True),
        ("regular-participles", QuestionType.CHANGE_FORM): ParticipleQuestions(lexicon, vocabulary, mistakes=False),
        ("regular-participles", QuestionType.FIND_MISTAKE): ParticipleQuestions(lexicon, vocabulary, mistakes=True, written=written),
        ("t-kofschip", QuestionType.CHOOSE): KofschipQuestions(lexicon, vocabulary),
        ("future-gaan", QuestionType.ORDER): ModalQuestions(lexicon, vocabulary, mistakes=False, verbs=GAAN),
        ("future-gaan", QuestionType.FIND_MISTAKE): ModalQuestions(lexicon, vocabulary, mistakes=True, verbs=GAAN, kinds=(Mistake.TE, Mistake.BEFORE_OBJECT)),
        ("verb-second", QuestionType.CHOOSE): VerbSecondQuestions(lexicon, vocabulary),
        ("inversion", QuestionType.ORDER): InversionQuestions(lexicon, vocabulary),
        ("inversion", QuestionType.FIND_MISTAKE): InversionQuestions(lexicon, vocabulary, mistakes=True),
        ("yes-no-questions", QuestionType.ORDER): YesNoQuestions(lexicon, vocabulary),
        ("yes-no-questions", QuestionType.FIND_MISTAKE): YesNoQuestions(lexicon, vocabulary, mistakes=True),
        ("wh-questions", QuestionType.ORDER): WhQuestions(lexicon, vocabulary),
        ("wh-questions", QuestionType.FIND_MISTAKE): WhQuestions(lexicon, vocabulary, mistakes=True),
        ("verb-bracket", QuestionType.ORDER): VerbBracketQuestions(lexicon, vocabulary),
        ("geen-or-niet", QuestionType.CHOOSE): GeenNietQuestions(lexicon, vocabulary),
        ("adjective-endings", QuestionType.CHOOSE): AdjectiveEndingQuestions(lexicon, vocabulary),
        ("adjective-endings", QuestionType.FIND_MISTAKE): AdjectiveEndingQuestions(lexicon, vocabulary, mistakes=True),
        ("adjective-after-verb", QuestionType.CHOOSE): PredicativeQuestions(lexicon, vocabulary),
        ("graag", QuestionType.ORDER): LikingQuestions(lexicon, vocabulary),
        ("graag", QuestionType.FIND_MISTAKE): LikingQuestions(lexicon, vocabulary, mistakes=True),
        ("frequency-adverbs", QuestionType.ORDER): FrequencyQuestions(lexicon, vocabulary),
        ("frequency-adverbs", QuestionType.FIND_MISTAKE): FrequencyQuestions(lexicon, vocabulary, mistakes=True),
        ("place-prepositions", QuestionType.CHOOSE): PlacePrepositionQuestions(lexicon, vocabulary, fixed_prepositions(corpus, lexicon)),
        ("time-prepositions", QuestionType.CHOOSE): TimePrepositionQuestions(lexicon, vocabulary),
        ("time-prepositions", QuestionType.FIND_MISTAKE): TimePrepositionQuestions(lexicon, vocabulary, mistakes=True),
        ("telling-time", QuestionType.CHANGE_FORM): ClockQuestions(lexicon, vocabulary),
        ("numbers", QuestionType.CHANGE_FORM): NumberQuestions(lexicon, vocabulary),
        ("days-months-dates", QuestionType.FIND_MISTAKE): CalendarQuestions(lexicon, vocabulary),
        ("subject-pronouns", QuestionType.FIND_MISTAKE): SubjectPronounQuestions(lexicon, vocabulary),
        ("stressed-unstressed", QuestionType.FIND_MISTAKE): StressedPronounQuestions(lexicon, vocabulary),
        ("u-or-jij", QuestionType.FIND_MISTAKE): FormalQuestions(lexicon, vocabulary),
        ("object-pronouns", QuestionType.CHOOSE): ObjectPronounQuestions(lexicon, vocabulary),
        ("possessive-pronouns", QuestionType.CHOOSE): PossessiveQuestions(lexicon, vocabulary),
        ("demonstratives", QuestionType.CHOOSE): DemonstrativeQuestions(lexicon, vocabulary),
        ("demonstratives", QuestionType.FIND_MISTAKE): DemonstrativeQuestions(lexicon, vocabulary, mistakes=True),
        ("question-words", QuestionType.FIND_MISTAKE): QuestionWordQuestions(lexicon, vocabulary),
        ("simple-past-regular", QuestionType.CHANGE_FORM): PastQuestions(lexicon, vocabulary, VerbClass.REGULAR),
        ("simple-past-irregular", QuestionType.CHANGE_FORM): PastQuestions(lexicon, vocabulary, VerbClass.IRREGULAR),
        ("simple-past-irregular", QuestionType.FIND_MISTAKE): MistakeQuestions(lexicon, vocabulary),
        ("subordinate-clauses", QuestionType.ORDER): ClauseQuestions(lexicon),
    }
    chosen, rejected = {}, []
    for deck_rule in deck_rules:
        used = set()
        for prompt in deck_rule.prompts:
            name = f"{deck_rule.id}/{prompt.type.value}"
            if (deck_rule.id, prompt.type) not in generators:
                report(f"No generator for {name}", [])
                continue
            found, failed = generate(corpus, generators[(deck_rule.id, prompt.type)])
            picked = [order_index.attested(question) for question in select(found, vocabulary, args.limit, used)]
            used |= {question.sentence.id for question in picked}
            chosen.setdefault(deck_rule.id, {})[prompt.type.value] = picked
            rejected += [f"{name}: {item}" for item in failed]
            print(f"{name}: {len(found)} candidates, kept {len(chosen[deck_rule.id][prompt.type.value])}", file=sys.stderr)
    write_json(args.output, {
        "sources": sources,
        "rules": {
            id_: {type_: [to_dict(question) for question in questions] for type_, questions in types.items()}
            for id_, types in chosen.items()
        },
    })
    report("Failed their checks", rejected)
    report("Article differs between Tatoeba and Wiktionary", articles.disagreements)


def run_drills(args: argparse.Namespace) -> None:
    from dutch_grammar.clauses import CONJUNCTIONS, OrderChoices
    from dutch_grammar.deck_rules import Drill, check_rules, read_deck_rules, read_rules
    from dutch_grammar.drills import (
        by_level, calendar_grids, clock_questions, conjugations, demonstrative_grid, examples_by_verb, number_grids, participle_group,
        pronoun_grids, question_word_grid, simple_past_group,
    )
    from dutch_grammar.numbers import NumberWords
    from dutch_grammar.nt2lex import LICENSE as NT2LEX_LICENSE
    from dutch_grammar.nt2lex import NT2LEX_URL, VERB_TAG, first_spread_levels, total_frequencies
    from dutch_grammar.past import PastQuestions, VerbClass
    from dutch_grammar.questions import generate, select, to_dict
    from dutch_grammar.sources import download

    deck_rules = read_deck_rules(args.deck_rules)
    rules = read_rules(args.rules)
    check_rules(deck_rules, rules)
    nt2lex = download(NT2LEX_URL, args.cache_dir)
    levels = first_spread_levels(nt2lex.path, VERB_TAG)
    frequencies = total_frequencies(nt2lex.path, VERB_TAG)
    questions = json.loads(args.questions.read_text(encoding="utf-8"))["rules"]
    lexicon, vocabulary, corpus, sources = load_sources(args)
    built = {}
    for deck_rule in deck_rules:
        used = {item["sentence"]["id"] for items in questions.get(deck_rule.id, {}).values() for item in items}
        for drill in deck_rule.drills:
            if drill is Drill.SIMPLE_PAST:
                found = [question for kind in VerbClass for question in generate(corpus, PastQuestions(lexicon, vocabulary, kind))[0]]
                verbs = simple_past_group(lexicon, levels, frequencies, examples_by_verb(found, vocabulary), corpus, vocabulary)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(verb) for verb in verbs]
                print(f"{deck_rule.id}/{drill.value}: {len(verbs)} verbs {by_level(verbs)}", file=sys.stderr)
                report("Without an example sentence", [verb.infinitive for verb in verbs if not verb.example])
            elif drill is Drill.PARTICIPLES:
                verbs = participle_group(lexicon, levels, frequencies, corpus, vocabulary)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(verb) for verb in verbs]
                print(f"{deck_rule.id}/{drill.value}: {len(verbs)} verbs {by_level(verbs)}", file=sys.stderr)
                report("Without an example sentence", [verb.infinitive for verb in verbs if not verb.example])
            elif drill is Drill.CONJUGATION:
                verbs = conjugations(lexicon, levels, frequencies, deck_rule.id)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(verb) for verb in verbs]
                print(f"{deck_rule.id}/{drill.value}: {len(verbs)} verbs {by_level(verbs)}", file=sys.stderr)
            elif drill is Drill.CLOCK:
                built.setdefault(deck_rule.id, {})[drill.value] = [to_dict(question) for question in clock_questions()]
            elif drill is Drill.NUMBERS:
                words = NumberWords(lexicon.numbers)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid) for grid in number_grids(words, deck_rule.id)]
                report("Numbers where the rule and Wiktionary disagree", words.conflicts)
            elif drill is Drill.PRONOUNS:
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid) for grid in pronoun_grids(lexicon, deck_rule.id)]
            elif drill is Drill.DEMONSTRATIVES:
                grid = demonstrative_grid(rules[deck_rule.dutch_fluency[0]], deck_rule.id)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid)]
            elif drill is Drill.QUESTION_WORDS:
                grid = question_word_grid(rules[deck_rule.dutch_fluency[0]], deck_rule.id)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid)]
            elif drill is Drill.CALENDAR:
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid) for grid in calendar_grids(lexicon, deck_rule.id)]
            elif drill is Drill.CONJUNCTIONS:
                conjunctions = {}
                for conjunction in CONJUNCTIONS:
                    found, failed = generate(corpus, OrderChoices(lexicon, conjunction))
                    picked = select(found, vocabulary, args.limit, used)
                    conjunctions[conjunction] = [to_dict(question) for question in picked]
                    report(f"{deck_rule.id}/{conjunction}: {len(found)} candidates, kept {len(picked)}; failed their checks", failed)
                built.setdefault(deck_rule.id, {})[drill.value] = conjunctions
    write_json(args.output, {
        "sources": {**sources, "nt2lex": {"url": nt2lex.url, "license": NT2LEX_LICENSE, "last_modified": nt2lex.last_modified}},
        "rules": built,
    })


def run_audio(args: argparse.Namespace) -> None:
    from dutch_grammar.audio import BITRATE, MODEL, VOICES, Speaker, build_audio, texts_to_speak

    texts = texts_to_speak(
        json.loads(args.questions.read_text(encoding="utf-8"))["rules"],
        json.loads(args.drills.read_text(encoding="utf-8"))["rules"],
    )
    speaker = Speaker()
    built = build_audio(texts, args.audio_dir, speaker)
    write_json(args.output, {
        "sources": {"tts": {"engine": speaker.name, "model": MODEL, "voices": list(VOICES), "bitrate": BITRATE, "license": "OpenRAIL-M"}},
        "clips": built.clips,
    })
    print(f"{len(built.clips)} clips, {built.spoken} new", file=sys.stderr)


def run_deck(args: argparse.Namespace) -> None:
    from dutch_grammar.deck import build_deck

    built = build_deck(args.data_dir, args.build_dir, args.output)
    report("Removed since the last build", built.removed)
    if built.silent:
        print(f"Without audio: {built.silent} texts; run the audio step", file=sys.stderr)
    print(f"Wrote {built.notes} notes to {args.output}", file=sys.stderr)


def parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dutch-grammar")
    commands = parser.add_subparsers(required=True, title="steps", dest="step")

    rules_parser = commands.add_parser("rules", help="fetch the rule list and levels from Dutch Fluency")
    rules_parser.add_argument("--output", type=Path, default=DATA / "rules.json")
    rules_parser.add_argument("--cache-dir", type=Path, default=CACHE)
    rules_parser.set_defaults(run=run_rules)

    questions_parser = commands.add_parser("questions", help="turn Tatoeba sentences into checked questions")
    questions_parser.add_argument("--deck-rules", type=Path, default=DATA / "deck_rules.json")
    questions_parser.add_argument("--rules", type=Path, default=DATA / "rules.json")
    questions_parser.add_argument("--output", type=Path, default=DATA / "questions.json")
    questions_parser.add_argument("--limit", type=int, default=QUESTIONS_PER_RULE)
    questions_parser.add_argument("--cache-dir", type=Path, default=CACHE)
    questions_parser.set_defaults(run=run_questions)

    drills_parser = commands.add_parser("drills", help="build the supplementary drills: verb forms and word-order choices")
    drills_parser.add_argument("--deck-rules", type=Path, default=DATA / "deck_rules.json")
    drills_parser.add_argument("--rules", type=Path, default=DATA / "rules.json")
    drills_parser.add_argument("--questions", type=Path, default=DATA / "questions.json")
    drills_parser.add_argument("--output", type=Path, default=DATA / "drills.json")
    drills_parser.add_argument("--limit", type=int, default=QUESTIONS_PER_RULE)
    drills_parser.add_argument("--cache-dir", type=Path, default=CACHE)
    drills_parser.set_defaults(run=run_drills)

    audio_parser = commands.add_parser("audio", help="speak every sentence and drilled word with Supertonic")
    audio_parser.add_argument("--questions", type=Path, default=DATA / "questions.json")
    audio_parser.add_argument("--drills", type=Path, default=DATA / "drills.json")
    audio_parser.add_argument("--output", type=Path, default=DATA / "audio.json")
    audio_parser.add_argument("--audio-dir", type=Path, default=DATA / "audio")
    audio_parser.set_defaults(run=run_audio)

    deck_parser = commands.add_parser("deck", help="build the Anki package from the committed data")
    deck_parser.add_argument("--data-dir", type=Path, default=DATA)
    deck_parser.add_argument("--build-dir", type=Path, default=BUILD)
    deck_parser.add_argument("--output", type=Path, default=BUILD / "dutch_grammar.apkg")
    deck_parser.set_defaults(run=run_deck)
    return parser


def main() -> None:
    args = parser().parse_args()
    args.run(args)
