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
WRITTEN_EXAMPLES = "written_examples.json"
SENTENCE_OVERRIDES = "sentence_overrides.json"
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
    from dutch_grammar.lexicon import (
        WIKTIONARY_URL,
        apply_overrides,
        build_lexicon,
        read_entries,
    )
    from dutch_grammar.sources import download
    from dutch_grammar.tatoeba import URLS, Files, pairs
    from dutch_grammar.vocabulary import (
        DUOLINGO_DUTCH_URL,
        Vocabulary,
        read_lemmas,
        read_words,
    )

    wiktionary = download(WIKTIONARY_URL, args.cache_dir)
    duolingo = download(DUOLINGO_DUTCH_URL, args.cache_dir, "duolingo-dutch-lexicon.json")
    tatoeba = [download(url, args.cache_dir) for url in URLS]
    print("Reading Wiktionary", file=sys.stderr)
    lexicon = build_lexicon(read_entries(wiktionary.path))
    apply_overrides(lexicon, json.loads((DATA / FORM_OVERRIDES).read_text(encoding="utf-8")))
    vocabulary = Vocabulary(frozenset(read_lemmas(duolingo.path)), lexicon, frozenset(read_words(duolingo.path)))
    print("Reading Tatoeba", file=sys.stderr)
    skipped = {int(id_) for id_ in json.loads((DATA / SENTENCE_OVERRIDES).read_text(encoding="utf-8"))["skip"]}
    corpus = [pair for pair in pairs(Files(*(item.path for item in tatoeba))) if pair.dutch.id not in skipped]
    sources = {
        "tatoeba": [{"url": item.url, "last_modified": item.last_modified} for item in tatoeba],
        "wiktionary": {"url": wiktionary.url, "last_modified": wiktionary.last_modified},
        "vocabulary": {"url": duolingo.url},
    }
    return lexicon, vocabulary, corpus, sources


def run_questions(args: argparse.Namespace) -> None:
    from dutch_grammar.adjectives import (
        AdjectiveEndingQuestions,
        FrequencyQuestions,
        LikingQuestions,
        PredicativeQuestions,
    )
    from dutch_grammar.adjectives_a2 import (
        AdjectiveSpellingQuestions,
        AdverbQuestions,
        ComparisonQuestions,
        DanAlsQuestions,
        IntensifierQuestions,
        IrregularComparisonQuestions,
        QuantityQuestions,
        irregular_forms,
    )
    from dutch_grammar.adjectives_b1 import AnderQuestions, MeestQuestions
    from dutch_grammar.articles import (
        ArticleQuestions,
        compound_clue,
        de_clue,
        het_clue,
    )
    from dutch_grammar.clauses import ClauseQuestions
    from dutch_grammar.deck_rules import check_rules, read_deck_rules, read_rules
    from dutch_grammar.false_friends import FalseFriendQuestions, false_friend_pairs
    from dutch_grammar.given import Familiarity, prepared
    from dutch_grammar.listening import (
        LENGTH_CONTRASTS,
        VOWEL_CONTRASTS,
        common_words,
        listening_questions,
        minimal_pairs,
        r_pairs,
    )
    from dutch_grammar.noun_use import (
        DiminutiveQuestions,
        NoArticleQuestions,
        PossessionQuestions,
        UncountableQuestions,
    )
    from dutch_grammar.nouns import EenQuestions, PluralEnding, PluralQuestions
    from dutch_grammar.nt2lex import LICENSE as NT2LEX_LICENSE
    from dutch_grammar.nt2lex import NT2LEX_URL, first_spread_levels
    from dutch_grammar.participles import (
        IRREGULAR_KINDS,
        WITHOUT_GE_KINDS,
        KofschipQuestions,
        ParticipleQuestions,
    )
    from dutch_grammar.past import MistakeQuestions, PastQuestions, VerbClass
    from dutch_grammar.present import (
        ImperativeQuestions,
        IrregularPresentQuestions,
        JijQuestions,
        PresentTenseQuestions,
        StemQuestions,
    )
    from dutch_grammar.pronouns import (
        DemonstrativeQuestions,
        DitIsQuestions,
        DummyHetQuestions,
        FormalQuestions,
        IndefiniteQuestions,
        ObjectPronounQuestions,
        OnsQuestions,
        PossessiveQuestions,
        QuestionWordQuestions,
        ReflexivePronounQuestions,
        ReflexiveVerbQuestions,
        StressedPronounQuestions,
        SubjectPronounQuestions,
        WelkQuestions,
    )
    from dutch_grammar.pronouns_b1 import EachOtherQuestions, RelativeQuestions
    from dutch_grammar.questions import (
        OrderIndex,
        QuestionType,
        generate,
        select,
        to_dict,
    )
    from dutch_grammar.sources import download
    from dutch_grammar.small_words import (
        CalendarQuestions,
        ClockQuestions,
        NumberQuestions,
        PlacePrepositionQuestions,
        TimePrepositionQuestions,
        fixed_prepositions,
    )
    from dutch_grammar.small_words_a2 import (
        AgoQuestions,
        AlNogPasChoice,
        AlNogPasMistakes,
        RouteChoice,
        RouteMistakes,
        SoftenerQuestions,
        TransportQuestions,
    )
    from dutch_grammar.spelling import (
        ApostropheQuestions,
        CapitalQuestions,
        FricativeQuestions,
        SpellingQuestions,
        double_consonants,
        dropped_n,
        final_devoicing,
        g_and_ch,
        open_closed,
        schwa_endings,
        short_long,
        trema_and_hyphen,
        vowel_combinations,
    )
    from dutch_grammar.stress import stress_questions
    from dutch_grammar.text import tokenize
    from dutch_grammar.verb_order import (
        Mistake,
        ModalQuestions,
        PerfectQuestions,
        SeparableQuestions,
    )
    from dutch_grammar.verbs_a2 import (
        AuxiliaryQuestions,
        DtQuestions,
        HoevenQuestions,
        InseparableQuestions,
        KanMagQuestions,
        KunnenMogenQuestions,
        PerfectumQuestions,
        ProgressiveQuestions,
    )
    from dutch_grammar.verbs_b1 import (
        FixedPrepositionQuestions,
        OmTeQuestions,
        TeInfinitiveQuestions,
        ToenTenseQuestions,
        WordenQuestions,
        ZouQuestions,
        ZullenQuestions,
        fixed_pairs,
    )
    from dutch_grammar.word_order import (
        GeenNietQuestions,
        InversionQuestions,
        VerbBracketQuestions,
        VerbSecondQuestions,
        WhQuestions,
        YesNoQuestions,
    )
    from dutch_grammar.word_order_a2 import (
        CoordinatingQuestions,
        DatClauseQuestions,
        ErQuestions,
        NietQuestions,
        OmdatWantQuestions,
        SeparableSubclauseQuestions,
        TimeMannerPlaceQuestions,
    )
    from dutch_grammar.word_order_b1 import (
        AdverbPositionQuestions,
        AlsToenQuestions,
        ErJobQuestions,
        ErNumberQuestions,
        LinkingAdverbQuestions,
        SubclauseFirstQuestions,
    )

    deck_rules = read_deck_rules(args.deck_rules)
    rules = read_rules(args.rules)
    check_rules(deck_rules, rules)
    lexicon, vocabulary, corpus, sources = load_sources(args)
    nt2lex = download(NT2LEX_URL, args.cache_dir)
    sources["nt2lex"] = {"url": nt2lex.url, "license": NT2LEX_LICENSE, "last_modified": nt2lex.last_modified}
    familiarity = Familiarity(first_spread_levels(nt2lex.path, ""), lexicon)
    articles = ArticleQuestions(lexicon)
    written = frozenset(token.lower for pair in corpus for token in tokenize(pair.dutch.text))
    order_index = OrderIndex(corpus)
    irregular = irregular_forms(rules["irregular-comparison"])
    verb_pairs = fixed_pairs(rules["verbs-with-prepositions"])
    adjective_pairs = fixed_pairs(rules["adjective-prepositions"])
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
        **{
            (rule, QuestionType.FIND_MISTAKE): SpellingQuestions(lexicon, vocabulary, written, misspell, verbs_only)
            for rule, misspell, verbs_only in (
                ("short-long-vowels", short_long, None), ("open-closed-syllables", open_closed, None),
                ("double-consonants", double_consonants, None), ("vowel-combinations", vowel_combinations, None),
                ("g-and-ch", g_and_ch, None), ("final-devoicing", final_devoicing, None), ("schwa-and-endings", schwa_endings, dropped_n),
            )
        },
        ("capital-letters", QuestionType.FIND_MISTAKE): CapitalQuestions(lexicon, vocabulary, written),
        ("no-article", QuestionType.FIND_MISTAKE): NoArticleQuestions(lexicon, vocabulary),
        ("adjective-spelling", QuestionType.CHANGE_FORM): AdjectiveSpellingQuestions(lexicon, vocabulary),
        ("adjective-spelling", QuestionType.FIND_MISTAKE): AdjectiveSpellingQuestions(lexicon, vocabulary, True, written),
        ("comparatives", QuestionType.CHANGE_FORM): ComparisonQuestions(lexicon, vocabulary, "comparative"),
        ("comparatives", QuestionType.FIND_MISTAKE): ComparisonQuestions(lexicon, vocabulary, "comparative", True, written),
        ("superlatives", QuestionType.CHANGE_FORM): ComparisonQuestions(lexicon, vocabulary, "superlative"),
        ("superlatives", QuestionType.FIND_MISTAKE): ComparisonQuestions(lexicon, vocabulary, "superlative", True, written),
        ("irregular-comparison", QuestionType.CHANGE_FORM): IrregularComparisonQuestions(lexicon, vocabulary, irregular),
        ("irregular-comparison", QuestionType.FIND_MISTAKE): IrregularComparisonQuestions(lexicon, vocabulary, irregular, True, written),
        ("adverbs-no-ly", QuestionType.FIND_MISTAKE): AdverbQuestions(lexicon, vocabulary, True, written),
        ("intensifiers", QuestionType.FIND_MISTAKE): IntensifierQuestions(lexicon, vocabulary, True, written),
        ("comparing-dan-als", QuestionType.CHOOSE): DanAlsQuestions(lexicon, vocabulary),
        ("comparing-dan-als", QuestionType.FIND_MISTAKE): DanAlsQuestions(lexicon, vocabulary, True, written),
        ("quantities", QuestionType.CHOOSE): QuantityQuestions(lexicon, vocabulary),
        ("quantities", QuestionType.FIND_MISTAKE): QuantityQuestions(lexicon, vocabulary, True, written),
        ("movement-prepositions", QuestionType.CHOOSE): RouteChoice(lexicon, vocabulary),
        ("movement-prepositions", QuestionType.FIND_MISTAKE): RouteMistakes(lexicon, vocabulary, mistakes=True),
        ("al-nog-pas", QuestionType.CHOOSE): AlNogPasChoice(lexicon, vocabulary),
        ("al-nog-pas", QuestionType.FIND_MISTAKE): AlNogPasMistakes(lexicon, vocabulary, mistakes=True),
        ("ago-since-in", QuestionType.FIND_MISTAKE): AgoQuestions(lexicon, vocabulary, mistakes=True),
        ("softening-particles", QuestionType.FIND_MISTAKE): SoftenerQuestions(lexicon, vocabulary, mistakes=True),
        ("transport-prepositions", QuestionType.FIND_MISTAKE): TransportQuestions(lexicon, vocabulary, mistakes=True),
        ("time-manner-place", QuestionType.CHOOSE): TimeMannerPlaceQuestions(lexicon, vocabulary),
        ("niet-position", QuestionType.FIND_MISTAKE): NietQuestions(lexicon, vocabulary, mistakes=True),
        ("coordinating-conjunctions", QuestionType.FIND_MISTAKE): CoordinatingQuestions(lexicon, vocabulary, mistakes=True),
        ("omdat-or-want", QuestionType.CHOOSE): OmdatWantQuestions(lexicon, vocabulary),
        ("omdat-or-want", QuestionType.FIND_MISTAKE): OmdatWantQuestions(lexicon, vocabulary, mistakes=True),
        ("dat-clauses", QuestionType.FIND_MISTAKE): DatClauseQuestions(lexicon, vocabulary, mistakes=True),
        ("separable-in-subclauses", QuestionType.FIND_MISTAKE): SeparableSubclauseQuestions(lexicon, vocabulary, mistakes=True),
        ("er-is-er-zijn", QuestionType.CHOOSE): ErQuestions(lexicon, vocabulary),
        ("er-is-er-zijn", QuestionType.FIND_MISTAKE): ErQuestions(lexicon, vocabulary, mistakes=True),
        ("d-t-or-dt", QuestionType.CHANGE_FORM): DtQuestions(lexicon, vocabulary, mistakes=False),
        ("d-t-or-dt", QuestionType.FIND_MISTAKE): DtQuestions(lexicon, vocabulary, mistakes=True, written=written),
        ("hoeven", QuestionType.FIND_MISTAKE): HoevenQuestions(lexicon, vocabulary, mistakes=True),
        ("kunnen-mogen-durven", QuestionType.CHOOSE): KanMagQuestions(lexicon, vocabulary),
        ("kunnen-mogen-durven", QuestionType.FIND_MISTAKE): KunnenMogenQuestions(lexicon, vocabulary),
        ("inseparable-verbs", QuestionType.FIND_MISTAKE): InseparableQuestions(lexicon, vocabulary, written),
        ("progressive", QuestionType.CHOOSE): ProgressiveQuestions(lexicon, vocabulary, "choose"),
        ("progressive", QuestionType.ORDER): ProgressiveQuestions(lexicon, vocabulary, "order"),
        ("progressive", QuestionType.FIND_MISTAKE): ProgressiveQuestions(lexicon, vocabulary, "mistake"),
        ("ons-or-onze", QuestionType.CHOOSE): OnsQuestions(lexicon, vocabulary),
        ("ons-or-onze", QuestionType.FIND_MISTAKE): OnsQuestions(lexicon, vocabulary, mistakes=True),
        ("reflexive-pronouns", QuestionType.CHOOSE): ReflexivePronounQuestions(lexicon, vocabulary),
        ("reflexive-verbs", QuestionType.FIND_MISTAKE): ReflexiveVerbQuestions(lexicon, vocabulary, mistakes=True),
        ("dit-is-dat-is", QuestionType.FIND_MISTAKE): DitIsQuestions(lexicon, vocabulary, mistakes=True),
        ("someone-nothing-everyone", QuestionType.FIND_MISTAKE): IndefiniteQuestions(lexicon, vocabulary, mistakes=True),
        ("dummy-het", QuestionType.FIND_MISTAKE): DummyHetQuestions(lexicon, vocabulary, mistakes=True),
        ("welk-or-welke", QuestionType.CHOOSE): WelkQuestions(lexicon, vocabulary),
        ("welk-or-welke", QuestionType.FIND_MISTAKE): WelkQuestions(lexicon, vocabulary, mistakes=True),
        ("irregular-plurals", QuestionType.CHANGE_FORM): PluralQuestions(lexicon, PluralEnding.IRREGULAR, mistakes=False),
        ("irregular-plurals", QuestionType.FIND_MISTAKE): PluralQuestions(lexicon, PluralEnding.IRREGULAR, mistakes=True, written=written),
        ("diminutives", QuestionType.CHANGE_FORM): DiminutiveQuestions(lexicon, vocabulary, written),
        ("diminutives", QuestionType.FIND_MISTAKE): DiminutiveQuestions(lexicon, vocabulary, written, mistakes=True),
        ("het-word-patterns", QuestionType.CHOOSE): ArticleQuestions(lexicon, het_clue(lexicon)),
        ("de-word-patterns", QuestionType.CHOOSE): ArticleQuestions(lexicon, de_clue(lexicon)),
        ("compound-gender", QuestionType.CHOOSE): ArticleQuestions(lexicon, compound_clue(lexicon)),
        ("uncountable-nouns", QuestionType.FIND_MISTAKE): UncountableQuestions(lexicon, vocabulary, written),
        ("possession", QuestionType.FIND_MISTAKE): PossessionQuestions(lexicon, vocabulary),
        ("false-friends", QuestionType.CHOOSE): FalseFriendQuestions(lexicon, vocabulary, false_friend_pairs(rules["false-friends"])),
        ("v-f-z-s", QuestionType.FIND_MISTAKE): FricativeQuestions(lexicon, vocabulary, written),
        ("trema-and-hyphen", QuestionType.FIND_MISTAKE): SpellingQuestions(
            lexicon, vocabulary, written, lambda word: trema_and_hyphen(word, lexicon.parts_of_speech.keys()),
        ),
        ("apostrophe", QuestionType.FIND_MISTAKE): ApostropheQuestions(lexicon, vocabulary, written),
        ("simple-past-regular", QuestionType.CHANGE_FORM): PastQuestions(lexicon, vocabulary, VerbClass.REGULAR),
        ("simple-past-irregular", QuestionType.CHANGE_FORM): PastQuestions(lexicon, vocabulary, VerbClass.IRREGULAR),
        ("simple-past-irregular", QuestionType.FIND_MISTAKE): MistakeQuestions(lexicon, vocabulary, VerbClass.IRREGULAR, written),
        ("simple-past-regular", QuestionType.FIND_MISTAKE): MistakeQuestions(lexicon, vocabulary, VerbClass.REGULAR, written),
        ("irregular-participles", QuestionType.CHANGE_FORM): ParticipleQuestions(lexicon, vocabulary, False, kinds=IRREGULAR_KINDS),
        ("irregular-participles", QuestionType.FIND_MISTAKE): ParticipleQuestions(lexicon, vocabulary, True, written, IRREGULAR_KINDS),
        ("participles-without-ge", QuestionType.CHANGE_FORM): ParticipleQuestions(lexicon, vocabulary, False, kinds=WITHOUT_GE_KINDS),
        ("participles-without-ge", QuestionType.FIND_MISTAKE): ParticipleQuestions(lexicon, vocabulary, True, written, WITHOUT_GE_KINDS),
        ("hebben-or-zijn", QuestionType.CHOOSE): AuxiliaryQuestions(lexicon, vocabulary),
        ("hebben-or-zijn", QuestionType.FIND_MISTAKE): AuxiliaryQuestions(lexicon, vocabulary, mistakes=True),
        ("perfectum-imperfectum", QuestionType.CHOOSE): PerfectumQuestions(lexicon, vocabulary),
        ("perfectum-imperfectum", QuestionType.FIND_MISTAKE): PerfectumQuestions(lexicon, vocabulary, True, written),
        ("subordinate-clauses", QuestionType.ORDER): ClauseQuestions(lexicon),
        ("each-other", QuestionType.ORDER): EachOtherQuestions(lexicon, vocabulary),
        ("each-other", QuestionType.FIND_MISTAKE): EachOtherQuestions(lexicon, vocabulary, mistakes=True),
        ("relative-die-dat", QuestionType.CHOOSE): RelativeQuestions(lexicon, vocabulary),
        ("relative-die-dat", QuestionType.FIND_MISTAKE): RelativeQuestions(lexicon, vocabulary, mistakes=True),
        ("perfect-or-simple-past", QuestionType.FIND_MISTAKE): ToenTenseQuestions(lexicon, vocabulary, corpus),
        ("zullen", QuestionType.ORDER): ZullenQuestions(lexicon, vocabulary),
        ("zullen", QuestionType.FIND_MISTAKE): ZullenQuestions(lexicon, vocabulary, mistakes=True),
        ("zou-would", QuestionType.FIND_MISTAKE): ZouQuestions(lexicon, vocabulary, mistakes=True),
        ("infinitive-with-te", QuestionType.CHOOSE): TeInfinitiveQuestions(lexicon, vocabulary, rules["infinitive-with-te"]),
        ("infinitive-with-te", QuestionType.FIND_MISTAKE): TeInfinitiveQuestions(lexicon, vocabulary, rules["infinitive-with-te"], mistakes=True),
        ("om-te", QuestionType.ORDER): OmTeQuestions(lexicon, vocabulary),
        ("om-te", QuestionType.FIND_MISTAKE): OmTeQuestions(lexicon, vocabulary, mistakes=True),
        ("worden", QuestionType.CHOOSE): WordenQuestions(lexicon, vocabulary),
        ("worden", QuestionType.FIND_MISTAKE): WordenQuestions(lexicon, vocabulary, mistakes=True),
        ("verbs-with-prepositions", QuestionType.CHOOSE): FixedPrepositionQuestions(lexicon, vocabulary, verb_pairs, corpus),
        ("verbs-with-prepositions", QuestionType.FIND_MISTAKE): FixedPrepositionQuestions(lexicon, vocabulary, verb_pairs, corpus, mistakes=True),
        ("subclause-first", QuestionType.CHOOSE): SubclauseFirstQuestions(lexicon, vocabulary),
        ("subclause-first", QuestionType.FIND_MISTAKE): SubclauseFirstQuestions(lexicon, vocabulary, mistakes=True),
        ("als-wanneer-toen", QuestionType.CHOOSE): AlsToenQuestions(lexicon, vocabulary),
        ("als-wanneer-toen", QuestionType.FIND_MISTAKE): AlsToenQuestions(lexicon, vocabulary, mistakes=True),
        ("er-overview", QuestionType.FIND_MISTAKE): ErJobQuestions(lexicon, vocabulary, mistakes=True),
        ("er-with-numbers", QuestionType.ORDER): ErNumberQuestions(lexicon, vocabulary),
        ("er-with-numbers", QuestionType.FIND_MISTAKE): ErNumberQuestions(lexicon, vocabulary, mistakes=True),
        ("adverb-position", QuestionType.FIND_MISTAKE): AdverbPositionQuestions(lexicon, vocabulary, mistakes=True),
        ("linking-adverbs", QuestionType.CHOOSE): LinkingAdverbQuestions(lexicon, vocabulary),
        ("linking-adverbs", QuestionType.FIND_MISTAKE): LinkingAdverbQuestions(lexicon, vocabulary, mistakes=True),
        ("meer-meest", QuestionType.FIND_MISTAKE): MeestQuestions(lexicon, vocabulary, mistakes=True),
        ("ander-anders", QuestionType.CHOOSE): AnderQuestions(lexicon, vocabulary),
        ("ander-anders", QuestionType.FIND_MISTAKE): AnderQuestions(lexicon, vocabulary, mistakes=True),
        ("adjective-prepositions", QuestionType.CHOOSE): FixedPrepositionQuestions(lexicon, vocabulary, adjective_pairs, corpus),
        ("adjective-prepositions", QuestionType.FIND_MISTAKE): FixedPrepositionQuestions(lexicon, vocabulary, adjective_pairs, corpus, mistakes=True),
    }
    common = common_words(corpus, lexicon)
    generated = {
        ("short-long-vowels", QuestionType.LISTEN): listening_questions(minimal_pairs(common, LENGTH_CONTRASTS), lexicon),
        ("vowel-combinations", QuestionType.LISTEN): listening_questions(minimal_pairs(common, VOWEL_CONTRASTS), lexicon),
        ("the-dutch-r", QuestionType.LISTEN): listening_questions(r_pairs(common), lexicon),
        ("word-stress", QuestionType.CHOOSE): stress_questions(common, lexicon),
    }
    chosen, rejected = {}, []
    for deck_rule in deck_rules:
        used = set()
        for prompt in deck_rule.prompts:
            name = f"{deck_rule.id}/{prompt.type.value}"
            if (deck_rule.id, prompt.type) in generated:
                listed = generated[(deck_rule.id, prompt.type)]
                found = [question for question in listed if not question.problems()]
                failed = [f"{question.sentence.text}: {'; '.join(question.problems())}" for question in listed if question.problems()]
            elif (deck_rule.id, prompt.type) in generators:
                found, failed = generate(corpus, generators[(deck_rule.id, prompt.type)])
            else:
                report(f"No generator for {name}", [])
                continue
            found = [prepared(question, prompt.given, prompt.heard, lexicon) for question in found]
            level = rules[deck_rule.dutch_fluency[0]].level
            known = lambda question, level=level: familiarity.known(question, level)
            picked = [order_index.attested(question) for question in select(found, vocabulary, args.limit, used, prompt.max_per_group, known)]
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
    from dutch_grammar.adjectives_a2 import irregular_forms
    from dutch_grammar.clauses import CONJUNCTIONS, OrderChoices
    from dutch_grammar.deck_rules import Drill, check_rules, read_deck_rules, read_rules
    from dutch_grammar.drills import (
        ADJECTIVE_TAG,
        adjective_grids,
        alphabet_grids,
        by_level,
        calendar_grids,
        clock_questions,
        conjugations,
        demonstrative_grid,
        dt_grid,
        examples_by_verb,
        irregular_comparison_grid,
        irregular_plural_group,
        number_grids,
        participle_group,
        pronoun_grids,
        question_word_grid,
        reflexive_grid,
        separable_group,
        simple_past_group,
        spelling_grids,
        with_written,
    )
    from dutch_grammar.nt2lex import LICENSE as NT2LEX_LICENSE
    from dutch_grammar.nt2lex import (
        NOUN_TAG,
        NT2LEX_URL,
        VERB_TAG,
        first_spread_levels,
        total_frequencies,
    )
    from dutch_grammar.numbers import NumberWords
    from dutch_grammar.past import PastQuestions, VerbClass
    from dutch_grammar.questions import generate, select, to_dict
    from dutch_grammar.sources import download
    from dutch_grammar.word_order_a2 import MAIN_CONJUNCTIONS, MainOrderChoices

    deck_rules = read_deck_rules(args.deck_rules)
    rules = read_rules(args.rules)
    check_rules(deck_rules, rules)
    nt2lex = download(NT2LEX_URL, args.cache_dir)
    levels = first_spread_levels(nt2lex.path, VERB_TAG)
    frequencies = total_frequencies(nt2lex.path, VERB_TAG)
    questions = json.loads(args.questions.read_text(encoding="utf-8"))["rules"]
    lexicon, vocabulary, corpus, sources = load_sources(args)
    written = json.loads((DATA / WRITTEN_EXAMPLES).read_text(encoding="utf-8"))
    built = {}
    for deck_rule in deck_rules:
        used = {item["sentence"]["id"] for items in questions.get(deck_rule.id, {}).values() for item in items}
        for drill in deck_rule.drills:
            if drill is Drill.SIMPLE_PAST:
                found = [question for kind in VerbClass for question in generate(corpus, PastQuestions(lexicon, vocabulary, kind))[0]]
                verbs = simple_past_group(lexicon, levels, frequencies, examples_by_verb(found, vocabulary), corpus, vocabulary)
                verbs = with_written(drill.value, verbs, written)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(verb) for verb in verbs]
                print(f"{deck_rule.id}/{drill.value}: {len(verbs)} verbs {by_level(verbs)}", file=sys.stderr)
                report("Without an example sentence", [verb.infinitive for verb in verbs if not verb.example])
            elif drill is Drill.PARTICIPLES:
                verbs = with_written(drill.value, participle_group(lexicon, levels, frequencies, corpus, vocabulary), written)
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
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid) for grid in pronoun_grids(lexicon)]
            elif drill is Drill.DEMONSTRATIVES:
                grid = demonstrative_grid(rules[deck_rule.dutch_fluency[0]], deck_rule.id)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid)]
            elif drill is Drill.QUESTION_WORDS:
                grid = question_word_grid(rules[deck_rule.dutch_fluency[0]], deck_rule.id)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid)]
            elif drill is Drill.ADJECTIVES:
                tag = ADJECTIVE_TAG
                grids = adjective_grids(lexicon, first_spread_levels(nt2lex.path, tag), total_frequencies(nt2lex.path, tag))
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid) for grid in grids]
                print(f"{deck_rule.id}/{drill.value}: {len(grids)} adjectives", file=sys.stderr)
            elif drill is Drill.IRREGULAR_COMPARISON:
                grid = irregular_comparison_grid(irregular_forms(rules[deck_rule.dutch_fluency[0]]))
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid)]
            elif drill is Drill.SEPARABLE:
                verbs = with_written(drill.value, separable_group(lexicon, levels, frequencies, corpus, vocabulary), written)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(verb) for verb in verbs]
                print(f"{deck_rule.id}/{drill.value}: {len(verbs)} verbs {by_level(verbs)}", file=sys.stderr)
            elif drill is Drill.DT:
                grid = dt_grid(lexicon, levels, frequencies, deck_rule.id)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid)]
                print(f"{deck_rule.id}/{drill.value}: {len(grid.sets)} verbs", file=sys.stderr)
            elif drill is Drill.REFLEXIVES:
                grid = reflexive_grid(rules[deck_rule.dutch_fluency[0]], deck_rule.id)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid)]
            elif drill is Drill.PLURALS:
                nouns = irregular_plural_group(
                    lexicon, first_spread_levels(nt2lex.path, NOUN_TAG), total_frequencies(nt2lex.path, NOUN_TAG), corpus, vocabulary,
                )
                nouns = with_written(drill.value, nouns, written)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(noun) for noun in nouns]
                print(f"{deck_rule.id}/{drill.value}: {len(nouns)} nouns {by_level(nouns)}", file=sys.stderr)
            elif drill is Drill.ALPHABET:
                grids = alphabet_grids(rules[deck_rule.dutch_fluency[0]], deck_rule.id)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid) for grid in grids]
            elif drill is Drill.SPELLING:
                grids = spelling_grids(rules[deck_rule.dutch_fluency[0]], deck_rule.id, lexicon, corpus)
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid) for grid in grids]
                print(f"{deck_rule.id}/{drill.value}: {[len(grid.sets) for grid in grids]} names and postcodes", file=sys.stderr)
            elif drill is Drill.CALENDAR:
                built.setdefault(deck_rule.id, {})[drill.value] = [asdict(grid) for grid in calendar_grids(lexicon, deck_rule.id)]
            elif drill in (Drill.CONJUNCTIONS, Drill.MAIN_CONJUNCTIONS):
                conjunctions = {}
                if drill is Drill.CONJUNCTIONS:
                    makers = {conjunction: OrderChoices(lexicon, conjunction) for conjunction in CONJUNCTIONS}
                else:
                    makers = {conjunction: MainOrderChoices(lexicon, vocabulary, conjunction) for conjunction in MAIN_CONJUNCTIONS}
                for conjunction, make in makers.items():
                    found, failed = generate(corpus, make)
                    picked = select(found, vocabulary, args.limit, used)
                    conjunctions[conjunction] = [to_dict(question) for question in picked]
                    report(f"{deck_rule.id}/{conjunction}: {len(found)} candidates, kept {len(picked)}; failed their checks", failed)
                built.setdefault(deck_rule.id, {})[Drill.CONJUNCTIONS.value] = conjunctions
    write_json(args.output, {
        "sources": {**sources, "nt2lex": {"url": nt2lex.url, "license": NT2LEX_LICENSE, "last_modified": nt2lex.last_modified}},
        "rules": built,
    })


def run_audio(args: argparse.Namespace) -> None:
    from dutch_grammar.audio import (
        BITRATE,
        CAREFUL,
        MODEL,
        VOICES,
        Speaker,
        build_audio,
        texts_to_speak,
    )
    from dutch_grammar.deck_rules import read_deck_rules

    careful_rules = {rule.id for rule in read_deck_rules(args.deck_rules) if rule.careful_audio}
    texts = texts_to_speak(
        json.loads(args.questions.read_text(encoding="utf-8"))["rules"],
        json.loads(args.drills.read_text(encoding="utf-8"))["rules"],
        careful_rules,
    )
    speaker = Speaker()
    built = build_audio(texts, args.audio_dir, speaker)
    tts = {"engine": speaker.name, "model": MODEL, "voices": list(VOICES), "bitrate": BITRATE, "license": "OpenRAIL-M"}
    write_json(args.output, {
        "sources": {"tts": tts, "careful": {"voice": CAREFUL.voice, "steps": CAREFUL.steps, "speed": CAREFUL.speed}},
        "clips": built.clips["normal"],
        "careful": built.clips["careful"],
    })
    print(f"{sum(map(len, built.clips.values()))} clips, {built.spoken} new", file=sys.stderr)


def run_letters(args: argparse.Namespace) -> None:
    from dutch_grammar.letters import build_letters, spelled_sequences

    sequences = spelled_sequences(json.loads(args.drills.read_text(encoding="utf-8"))["rules"])
    overrides = json.loads(args.overrides.read_text(encoding="utf-8"))
    built = build_letters(sequences, overrides, args.cache_dir, args.audio_dir)
    write_json(args.output, {"sources": built.sources, "overrides": overrides, "letters": built.letters, "sequences": built.sequences})
    print(f"{len(built.letters)} letters, {len(built.sequences)} spelled sequences", file=sys.stderr)


def run_review(args: argparse.Namespace) -> None:
    from dutch_grammar.deck_rules import read_deck_rules
    from dutch_grammar.questions import QuestionType
    from dutch_grammar.review import pending_clips, review_page

    gated = [
        (rule.id, prompt.type.value) for rule in read_deck_rules(args.deck_rules) if rule.careful_audio
        for prompt in rule.prompts if prompt.type is QuestionType.LISTEN or prompt.reviewed
    ]
    reviews = json.loads(args.reviews.read_text(encoding="utf-8")) if args.reviews.exists() else {"approved": [], "rejected": {}}
    reviewed = {*reviews["approved"], *reviews["rejected"]}
    clips = json.loads(args.audio.read_text(encoding="utf-8")).get("careful", {})
    pending = pending_clips(json.loads(args.questions.read_text(encoding="utf-8"))["rules"], gated, clips, reviewed)
    if args.approve:
        pending = pending[:args.first] if args.first else pending
        rejected = {item.clip: item.text for item in pending if item.text in set(args.reject)}
        unknown = set(args.reject) - set(rejected.values())
        if unknown:
            raise SystemExit(f"Not waiting for review: {', '.join(sorted(unknown))}")
        reviews["approved"] = sorted({*reviews["approved"], *(item.clip for item in pending if item.clip not in rejected)})
        reviews["rejected"] = dict(sorted({**reviews["rejected"], **rejected}.items()))
        write_json(args.reviews, reviews)
        print(f"Approved {len(pending) - len(rejected)}, rejected {len(rejected)}", file=sys.stderr)
        return
    args.page.parent.mkdir(parents=True, exist_ok=True)
    args.page.write_text(review_page(pending, args.audio.parent / "audio", args.page), encoding="utf-8")
    print(f"{len(pending)} clips to review: {args.page}", file=sys.stderr)


def run_samples(args: argparse.Namespace) -> None:
    from dutch_grammar.samples import render_samples

    render_samples(args.package, args.output_dir)


def run_translate(args: argparse.Namespace) -> None:
    from dutch_grammar.deck_rules import read_deck_rules, read_rules
    from dutch_grammar.translate import Language, export_tasks, import_results, load_key, translate

    rules = read_rules(args.data_dir / "rules.json")
    slugs = dict.fromkeys(slug for rule in read_deck_rules(args.data_dir / "deck_rules.json") for slug in rule.dutch_fluency)
    chosen = [rules[slug] for slug in (args.rules or slugs)]
    language = Language(args.language, args.name)
    if args.export:
        print(f"Wrote {export_tasks(args.data_dir, language, chosen, args.export)} tasks to {args.export}", file=sys.stderr)
        return
    if args.import_:
        done, failed = import_results(args.data_dir, language, chosen, args.import_)
        report("Not imported", failed)
        print(f"Imported {done} translations", file=sys.stderr)
        return
    load_key(args.env_file)
    done, failed, usage = translate(args.data_dir, language, chosen, args.limit)
    report("Not translated", failed)
    print(f"Translated {done} rules into {args.name} ({usage['input']} input and {usage['output']} output tokens)", file=sys.stderr)


def run_points(args: argparse.Namespace) -> None:
    from dutch_grammar.deck_rules import read_deck_rules, read_rules
    from dutch_grammar.points import Task, export_tasks, import_results, points_kind, samples, write_with_claude
    from dutch_grammar.translate import load_key

    rules = read_rules(args.data_dir / "rules.json")
    deck_rules = [rule for rule in read_deck_rules(args.data_dir / "deck_rules.json") if not args.rules or rule.id in args.rules]
    if args.language:
        kind, tasks = translated_points(args.data_dir, args.language, {rule.id: rules[rule.dutch_fluency[0]] for rule in deck_rules})
    else:
        questions = json.loads((args.data_dir / "questions.json").read_text(encoding="utf-8"))["rules"]
        kind = points_kind(args.data_dir)
        titles = [rules[rule.dutch_fluency[0]].title for rule in read_deck_rules(args.data_dir / "deck_rules.json")]
        tasks = [
            Task(rule.id, rules[rule.dutch_fluency[0]], samples(questions.get(rule.id, {})),
                 tuple(title for title in titles if title != rules[rule.dutch_fluency[0]].title))
            for rule in deck_rules
        ]
    if args.export:
        print(f"Wrote {export_tasks(kind, tasks, args.export)} tasks to {args.export}", file=sys.stderr)
        return
    if args.import_:
        done, failed = import_results(kind, tasks, args.import_)
        report("Not imported", failed)
        print(f"Imported {done} rules", file=sys.stderr)
        return
    load_key(args.env_file)
    done, failed, usage = write_with_claude(kind, tasks)
    report("Not written", failed)
    print(f"Wrote the points of {done} rules ({usage['input']} input and {usage['output']} output tokens)", file=sys.stderr)


def translated_points(data_dir: Path, code: str, sources: dict) -> tuple:
    from dutch_grammar.points import read_points, translated_kind, translation_tasks
    from dutch_grammar.translate import read_glossary, read_translations

    language = read_language(data_dir, code)
    points = {rule_id: found for rule_id, found in read_points(data_dir).items() if rule_id in sources}
    tasks = translation_tasks(points, read_translations(data_dir, language), sources)
    return translated_kind(data_dir, language, read_glossary(data_dir, language)), tasks


def read_language(data_dir: Path, code: str):
    from dutch_grammar.translate import Language, path_for

    path = path_for(data_dir, Language(code, ""))
    return Language(code, json.loads(path.read_text(encoding="utf-8"))["name"])


def run_deck(args: argparse.Namespace) -> None:
    from dutch_grammar.deck import build_deck
    from dutch_grammar.deck_rules import read_deck_rules, read_rules
    from dutch_grammar.points import translated_cards
    from dutch_grammar.translate import Localization, read_translations

    localization = None
    if args.language:
        language = read_language(args.data_dir, args.language)
        rules = read_rules(args.data_dir / "rules.json")
        sources = {rule.id: rules[rule.dutch_fluency[0]] for rule in read_deck_rules(args.data_dir / "deck_rules.json")}
        kind, tasks = translated_points(args.data_dir, args.language, sources)
        localization = Localization(language, read_translations(args.data_dir, language), translated_cards(kind, tasks))
    output = args.output or BUILD / ("dutch_grammar.apkg" if not args.language else f"dutch_grammar_{args.language}.apkg")
    built = build_deck(args.data_dir, args.build_dir, output, localization)
    report("Removed since the last build", built.removed)
    if built.silent:
        print(f"Without audio: {built.silent} texts; run the audio step", file=sys.stderr)
    if built.unreviewed:
        print(f"Waiting for review: {built.unreviewed} careful clips; run the review step", file=sys.stderr)
    print(f"Wrote {built.notes} notes to {output}", file=sys.stderr)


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
    audio_parser.add_argument("--deck-rules", type=Path, default=DATA / "deck_rules.json")
    audio_parser.add_argument("--output", type=Path, default=DATA / "audio.json")
    audio_parser.add_argument("--audio-dir", type=Path, default=DATA / "audio")
    audio_parser.set_defaults(run=run_audio)

    letters_parser = commands.add_parser("letters", help="fetch the letter names spoken by people from Wikimedia Commons")
    letters_parser.add_argument("--drills", type=Path, default=DATA / "drills.json")
    letters_parser.add_argument("--overrides", type=Path, default=DATA / "letter_recordings.json")
    letters_parser.add_argument("--output", type=Path, default=DATA / "letters.json")
    letters_parser.add_argument("--audio-dir", type=Path, default=DATA / "audio")
    letters_parser.add_argument("--cache-dir", type=Path, default=CACHE)
    letters_parser.set_defaults(run=run_letters)

    review_parser = commands.add_parser("review", help="list the listening clips to approve by ear, or approve them")
    review_parser.add_argument("--questions", type=Path, default=DATA / "questions.json")
    review_parser.add_argument("--deck-rules", type=Path, default=DATA / "deck_rules.json")
    review_parser.add_argument("--audio", type=Path, default=DATA / "audio.json")
    review_parser.add_argument("--reviews", type=Path, default=DATA / "audio_reviews.json")
    review_parser.add_argument("--page", type=Path, default=Path("build") / "review.html")
    review_parser.add_argument("--approve", action="store_true", help="approve every clip on the page except the rejected ones")
    review_parser.add_argument("--reject", nargs="*", default=[], help="texts whose clips are wrong")
    review_parser.add_argument("--first", type=int, help="approve only the first this many clips on the page")
    review_parser.set_defaults(run=run_review)

    samples_parser = commands.add_parser("samples", help="render sample cards for the README (needs Chrome)")
    samples_parser.add_argument("--package", type=Path, default=Path("build") / "dutch_grammar.apkg")
    samples_parser.add_argument("--output-dir", type=Path, default=Path("docs") / "samples")
    samples_parser.set_defaults(run=run_samples)

    deck_parser = commands.add_parser("deck", help="build the Anki package from the committed data")
    deck_parser.add_argument("--data-dir", type=Path, default=DATA)
    deck_parser.add_argument("--build-dir", type=Path, default=BUILD)
    deck_parser.add_argument("--output", type=Path)
    deck_parser.add_argument("--language", help="language code of the translated explanations to use, such as fa")
    deck_parser.set_defaults(run=run_deck)

    translate_parser = commands.add_parser("translate", help="translate the rule explanations with Claude (needs ANTHROPIC_API_KEY)")
    translate_parser.add_argument("--data-dir", type=Path, default=DATA)
    translate_parser.add_argument("--language", required=True, help="language code, such as fa")
    translate_parser.add_argument("--name", required=True, help="language name in English, such as Persian (Farsi)")
    translate_parser.add_argument("--rules", nargs="+", help="only these Dutch Fluency slugs")
    translate_parser.add_argument("--limit", type=int, help="translate at most this many rules")
    translate_parser.add_argument("--export", type=Path, help="write the untranslated rules' tasks to this folder instead of calling Claude")
    translate_parser.add_argument("--import", dest="import_", type=Path, help="read <slug>.result.json translations from this folder")
    translate_parser.add_argument("--env-file", type=Path, default=Path(".env"))
    translate_parser.set_defaults(run=run_translate)

    points_parser = commands.add_parser(
        "points", help="write question cards from each rule's pattern and link question patterns to it, with Claude (needs ANTHROPIC_API_KEY)",
    )
    points_parser.add_argument("--data-dir", type=Path, default=DATA)
    points_parser.add_argument("--rules", nargs="+", help="only these deck rules")
    points_parser.add_argument("--export", type=Path, help="write the outdated rules' tasks to this folder instead of calling Claude")
    points_parser.add_argument("--import", dest="import_", type=Path, help="read <rule>.result.json answers from this folder")
    points_parser.add_argument("--language", help="carry the cards over to this translation of the explanations, such as fa")
    points_parser.add_argument("--env-file", type=Path, default=Path(".env"))
    points_parser.set_defaults(run=run_points)
    return parser


def main() -> None:
    args = parser().parse_args()
    args.run(args)
