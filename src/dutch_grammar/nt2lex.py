from pathlib import Path

NT2LEX_URL = "https://cental.uclouvain.be/cefrlex/static/resources/nl/NT2Lex-CGN-v01.tsv"
LICENSE = "CC BY-NC-SA 4.0"
LEVELS = ("A1", "A2", "B1", "B2", "C1")
VERB_TAG = "WW"
NOUN_TAG = "N(soort"
ABSENT = "-"


def first_spread_levels(path: Path, tag: str) -> dict[str, str]:
    levels = {}
    with path.open(encoding="utf-8") as file:
        header = file.readline().rstrip("\n").split("\t")
        columns = [(level, header.index(f"D@{level}")) for level in LEVELS]
        for line in file:
            row = line.rstrip("\n").split("\t")
            if not row[1].startswith(tag):
                continue
            level = next((level for level, column in columns if row[column] != ABSENT and float(row[column]) > 0), None)
            if level and (row[0] not in levels or LEVELS.index(level) < LEVELS.index(levels[row[0]])):
                levels[row[0]] = level
    return levels


def total_frequencies(path: Path, tag: str) -> dict[str, int]:
    totals = {}
    with path.open(encoding="utf-8") as file:
        column = file.readline().rstrip("\n").split("\t").index("F@TOTAL")
        for line in file:
            row = line.rstrip("\n").split("\t")
            if row[1].startswith(tag) and row[column] != ABSENT:
                totals[row[0]] = totals.get(row[0], 0) + int(row[column])
    return totals
