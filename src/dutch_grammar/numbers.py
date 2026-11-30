import re
from dataclasses import dataclass

ENGLISH_UNITS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
ENGLISH_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
ENGLISH_ORDINALS = {
    "first": "one", "second": "two", "third": "three", "fifth": "five", "eighth": "eight", "ninth": "nine", "twelfth": "twelve",
}
ENGLISH_SCALES = {"hundred": 100, "thousand": 1000}
GLOSS = re.compile(r"^(?:the |a )?([a-z -]+?)$")
PARENTHESES = re.compile(r"\s*\([^)]*\)?")
GLOSS_PREFIXES = ("the month of ",)
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
HOUR_WORDS = ("twaalf", "een", "twee", "drie", "vier", "vijf", "zes", "zeven", "acht", "negen", "tien", "elf", "twaalf")
MINUTE_WORDS = {1: "een", 2: "twee", 3: "drie", 4: "vier", 5: "vijf", 6: "zes", 7: "zeven", 8: "acht", 9: "negen", 10: "tien",
                11: "elf", 12: "twaalf", 13: "dertien", 14: "veertien", 20: "twintig"}


def plain_gloss(gloss: str) -> str:
    gloss = PARENTHESES.sub("", gloss).split(",")[0].strip()
    for prefix in GLOSS_PREFIXES:
        gloss = gloss.removeprefix(prefix)
    return gloss


def english_number(gloss: str) -> tuple[int, bool] | None:
    match = GLOSS.match(plain_gloss(gloss).lower())
    if not match:
        return None
    words = match.group(1).replace("-", " ").split()
    ordinal = False
    if words:
        last = words[-1]
        if last in ENGLISH_ORDINALS:
            words[-1], ordinal = ENGLISH_ORDINALS[last], True
        elif last.endswith("ieth"):
            words[-1], ordinal = f"{last[:-4]}y", True
        elif last.endswith("th") and (last[:-2] in ENGLISH_UNITS or last[:-2] in ENGLISH_SCALES):
            words[-1], ordinal = last[:-2], True
    total, current = 0, 0
    for word in words:
        if word in ENGLISH_UNITS:
            current += ENGLISH_UNITS[word]
        elif word in ENGLISH_TENS:
            current += ENGLISH_TENS[word]
        elif word in ENGLISH_SCALES:
            total += max(current, 1) * ENGLISH_SCALES[word]
            current = 0
        else:
            return None
    value = total + current
    return (value, ordinal) if words else None


@dataclass(frozen=True)
class ClockTime:
    hour: int
    minute: int

    @property
    def digits(self) -> str:
        return f"{self.hour}:{self.minute:02d}"


def hour_word(hour: int) -> str:
    return HOUR_WORDS[hour % 12]


def dutch_times(time: ClockTime) -> tuple[str, ...]:
    readings = clock_readings(time)
    return tuple(dict.fromkeys(variant for reading in readings for variant in (reading, stressed_een(reading))))


def stressed_een(reading: str) -> str:
    return re.sub(r"\been$", "één", reading.removesuffix(" uur")) + (" uur" if reading.endswith(" uur") else "")


def clock_readings(time: ClockTime) -> tuple[str, ...]:
    hour, minute, next_hour = time.hour, time.minute, hour_word(time.hour + 1)
    if minute == 0:
        return (f"{hour_word(hour)} uur",)
    if minute == 15:
        return (f"kwart over {hour_word(hour)}",)
    if minute == 45:
        return (f"kwart voor {next_hour}",)
    if minute == 30:
        return (f"half {next_hour}",)
    if minute < 15:
        return (f"{MINUTE_WORDS[minute]} over {hour_word(hour)}",)
    if minute < 30:
        return (f"{MINUTE_WORDS[30 - minute]} voor half {next_hour}", *((f"twintig over {hour_word(hour)}",) if minute == 20 else ()))
    if minute < 45:
        return (f"{MINUTE_WORDS[minute - 30]} over half {next_hour}", *((f"twintig voor {next_hour}",) if minute == 40 else ()))
    return (f"{MINUTE_WORDS[60 - minute]} voor {next_hour}",)


CLOCK_PHRASE = re.compile(
    r"\b(?:(?P<minutes>een|twee|drie|vier|vijf|zes|zeven|acht|negen|tien|elf|twaalf|dertien|veertien|twintig|kwart) "
    r"(?P<direction>over|voor) )?(?P<half>half )?(?P<hour>één|een|twee|drie|vier|vijf|zes|zeven|acht|negen|tien|elf|twaalf)"
    r"(?P<uur> uur)?\b"
)


def parse_clock(phrase: re.Match) -> ClockTime | None:
    hour = HOUR_WORDS.index(phrase["hour"].replace("é", "e")) or 12
    half, minutes, direction = bool(phrase["half"]), phrase["minutes"], phrase["direction"]
    if not half and not minutes:
        return ClockTime(hour, 0) if phrase["uur"] else None
    if phrase["uur"]:
        return None
    count = 15 if minutes == "kwart" else next((value for value, word in MINUTE_WORDS.items() if word == minutes), 0)
    if half:
        offset = 30 + (count if direction == "over" else -count if direction == "voor" else 0)
        return ClockTime((hour - 2) % 12 + 1, offset)
    if direction == "over":
        return ClockTime(hour, count)
    return ClockTime((hour - 2) % 12 + 1, 60 - count)


CLOCK_SHAPES = (0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55)


def clock_drill_times() -> list[ClockTime]:
    return [ClockTime(index * 5 % 12 + 1, minute) for index, minute in enumerate(CLOCK_SHAPES)]


class NumberWords:
    def __init__(self, known: dict[tuple[int, bool], list[str]]):
        self.known = known
        self.conflicts: list[str] = []

    def cardinal(self, value: int) -> str | None:
        if value <= 20 or value % 10 == 0 and value <= 100 or value == 1000:
            words = self.known.get((value, False), [])
            return words[0] if len(words) == 1 else None
        if value < 100:
            unit, tens = self.cardinal(value % 10), self.cardinal(value - value % 10)
            if not unit or not tens:
                return None
            return self.checked(value, False, f"{unit}{'ën' if unit.endswith('e') else 'en'}{tens}")
        return None

    def ordinal(self, value: int) -> str | None:
        if value < 20:
            words = self.known.get((value, True), [])
            return words[0] if len(words) == 1 else None
        cardinal = self.cardinal(value)
        return self.checked(value, True, f"{cardinal}ste") if cardinal else None

    def checked(self, value: int, ordinal: bool, word: str) -> str | None:
        known = self.known.get((value, ordinal))
        if known and word not in known:
            self.conflicts.append(f"{value}{'th' if ordinal else ''}: rule gives {word}, Wiktionary has {', '.join(known)}")
            return None
        return word
