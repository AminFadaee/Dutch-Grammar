import pytest

from dutch_grammar.clauses import OrderChoices
from dutch_grammar.drills import irregular_verbs, verb_drills
from dutch_grammar.lexicon import build_lexicon
from dutch_grammar.nt2lex import first_spread_levels, total_frequencies
from helpers import ENTRIES, pair, verb, vocabulary

HEADER = "word\ttag\t" + "\t".join(f"{column}@{level}" for level in ("A1", "A2", "B1", "B2", "C1", "TOTAL") for column in ("D", "F", "SFI", "U", "tf-idf"))


def row(word: str, tag: str, counts: dict[str, tuple[float, int]]) -> str:
    cells = []
    for level in ("A1", "A2", "B1", "B2", "C1", "TOTAL"):
        dispersion, frequency = counts.get(level, (None, None))
        cells += ["-"] * 5 if frequency is None else [str(dispersion), str(frequency), "1", "1", "1"]
    return "\t".join([word, tag, *cells])


@pytest.fixture
def nt2lex(tmp_path):
    path = tmp_path / "nt2lex.tsv"
    path.write_text("\n".join([
        HEADER,
        row("lopen", "WW()", {"A1": (0.6, 56), "TOTAL": (0.7, 700)}),
        row("begrijpen", "WW()", {"A1": (0.0, 1), "B1": (0.4, 12), "TOTAL": (0.5, 13)}),
        row("begrijpen", "WW(pv)", {"A2": (0.3, 4), "TOTAL": (0.3, 4)}),
        row("huis", "N(soort)", {"A1": (0.9, 80), "TOTAL": (0.9, 80)}),
    ]) + "\n")
    return path


def test_a_verb_is_levelled_where_more_than_one_textbook_uses_it(nt2lex):
    assert first_spread_levels(nt2lex, "WW") == {"lopen": "A1", "begrijpen": "A2"}
    assert total_frequencies(nt2lex, "WW") == {"lopen": 700, "begrijpen": 17}


def test_only_plain_irregular_verbs_are_drilled():
    entries = [
        *ENTRIES,
        verb("weglopen", "nl-conj-st", ["loop weg", "loopt weg", "loop weg", "loopt weg", "lopen weg"], ("liep weg", "liepen weg"), "weggelopen", particle="weg"),
        verb("vergeten", "nl-conj-st", ["vergeet", "vergeet", "vergeet", "vergeten"], ("vergat", "vergaten"), "vergeten"),
        verb("gelopen", "nl-conj-st", ["geloop", "geloopt", "geloop", "geloopt", "gelopen"], ("geliep", "geliepen"), "gelopen"),
        verb("zullen", "nl-conj-irr", ["zal", "zult", "zal", "zal", "zullen"], ("zou", "zouden"), "-"),
    ]
    words = build_lexicon(entries)
    levels = {word: "A1" for word in ("lopen", "werken", "weglopen", "vergeten", "gelopen", "zullen", "kunnen")}
    assert irregular_verbs(words, levels) == ["kunnen", "lopen", "vergeten"]


def test_a_drill_is_never_below_its_rule_and_shared_pasts_lose_the_reverse_card():
    entries = [*ENTRIES, verb("rieken", "nl-conj-st", ["riek", "riekt", "riek", "riekt", "rieken"], ("rook", "roken"), "geroken"),
               verb("ruiken", "nl-conj-st", ["ruik", "ruikt", "ruik", "ruikt", "ruiken"], ("rook", "roken"), "geroken")]
    words = build_lexicon(entries)
    drills = verb_drills(words, {"lopen": "A1", "rieken": "B2", "ruiken": "A2"}, {"lopen": 9}, "A2", {}, [pair("Hij liep naar huis.")], vocabulary(words))
    assert [(drill.infinitive, drill.level, drill.reverse) for drill in drills] == [
        ("lopen", "A2", True), ("ruiken", "A2", False), ("rieken", "B2", False),
    ]
    assert drills[0].example.span == (4, 8)


def test_the_wrong_order_puts_the_verb_second():
    question = OrderChoices(build_lexicon(ENTRIES), "omdat")(pair("Hij blijft thuis, omdat ik moe ben."))
    assert sorted(question.options) == ["ik ben moe", "ik moe ben"]
    assert question.accept[0] == "ik moe ben"
    assert question.problems() == []
