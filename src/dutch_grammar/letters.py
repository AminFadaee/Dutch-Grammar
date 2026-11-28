import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
COMMONS_AGENT = "dutch-grammar-anki/0.1 (Anki deck build script)"
TITLES_PER_QUERY = 50
LETTERS = (*"abcdefghijklmnopqrstuvwxyz", "ij")
OGG_MAGIC = b"OggS"
RATE_LIMITED = 429
WAIT_SECONDS = 60
PAUSE_SECONDS = 3
ATTEMPTS = 4
FRAME, PAD, FLOOR_DB = 0.01, 0.05, -40
LEVEL_DB, PEAK_DB = -24.5, -1
GAP_SECONDS = 0.3
SAMPLE_RATE = 44100
LETTER_DIR = "letters"


class RecordingError(Exception):
    pass


@dataclass(frozen=True)
class Recording:
    letter: str
    title: str
    url: str
    page: str
    license: str
    artist: str


def candidates(letter: str, overrides: dict[str, dict]) -> list[str]:
    if letter in overrides:
        return [overrides[letter]["file"]]
    return [f"Nl-{letter}.ogg", f"Nl-{letter.upper()}.ogg"]


def plain(html: str) -> str:
    return re.sub(r"<[^>]+>", "", html).strip()


def get(url: str) -> bytes:
    for _ in range(ATTEMPTS):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": COMMONS_AGENT}), timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code != RATE_LIMITED:
                raise
            print(f"Commons asks to slow down; waiting {WAIT_SECONDS}s", file=sys.stderr)
            time.sleep(WAIT_SECONDS)
    raise RecordingError(f"Commons kept refusing {url}")


def find_recordings(overrides: dict[str, dict]) -> dict[str, Recording]:
    titles = [f"File:{name}" for letter in LETTERS for name in candidates(letter, overrides)]
    pages = {}
    for start in range(0, len(titles), TITLES_PER_QUERY):
        params = {
            "action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|extmetadata",
            "titles": "|".join(titles[start:start + TITLES_PER_QUERY]),
        }
        found = json.loads(get(f"{COMMONS_API}?{urllib.parse.urlencode(params)}"))["query"]["pages"]
        pages |= {page["title"]: page for page in found.values()}
    found = {}
    for letter in LETTERS:
        for name in candidates(letter, overrides):
            page = pages.get(f"File:{name}".replace("_", " "))
            if page and page.get("imageinfo"):
                info = page["imageinfo"][0]
                meta = info["extmetadata"]
                found[letter] = Recording(
                    letter, name, info["url"].split("?")[0], info["descriptionurl"],
                    meta["LicenseShortName"]["value"], plain(meta.get("Artist", {}).get("value", "")),
                )
                break
        else:
            raise RecordingError(f"No Commons recording for the letter {letter}: tried {', '.join(candidates(letter, overrides))}")
    return found


def fetch(recording: Recording, cache_dir: Path) -> Path:
    path = cache_dir / "commons" / recording.title
    if path.exists() and path.read_bytes()[:4] == OGG_MAGIC:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    content = get(recording.url)
    if content[:4] != OGG_MAGIC:
        raise RecordingError(f"{recording.url} did not return an Ogg file")
    path.write_bytes(content)
    time.sleep(PAUSE_SECONDS)
    return path


def speech_frames(samples, rate: int):
    import numpy as np

    size = int(rate * FRAME)
    frames = samples[: len(samples) // size * size].reshape(-1, size)
    power = (frames ** 2).mean(axis=1)
    level = 10 * np.log10(power + 1e-12)
    return size, power, level > level.max() + FLOOR_DB


def prepared(path: Path):
    import numpy as np
    import soundfile as sf

    samples, rate = sf.read(path)
    if rate != SAMPLE_RATE:
        raise RecordingError(f"{path.name} is {rate} Hz, expected {SAMPLE_RATE}")
    samples = samples if samples.ndim == 1 else samples.mean(axis=1)
    size, _, loud = speech_frames(samples, rate)
    voiced = np.flatnonzero(loud)
    start = max(0, voiced[0] * size - int(PAD * rate))
    end = min(len(samples), (voiced[-1] + 1) * size + int(PAD * rate))
    samples = samples[start:end]
    _, power, loud = speech_frames(samples, rate)
    speech = 10 * np.log10(power[loud].mean())
    gain = min(LEVEL_DB - speech, PEAK_DB - 20 * np.log10(np.abs(samples).max()))
    return samples * 10 ** (gain / 20)


def write_mp3(samples, path: Path) -> None:
    import numpy as np
    import soundfile as sf

    from dutch_grammar.audio import BITRATE, COMPRESSION_LEVELS

    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f"{path.name}.part")
    sf.write(partial, np.asarray(samples), SAMPLE_RATE, format="MP3", bitrate_mode="CONSTANT", compression_level=COMPRESSION_LEVELS[BITRATE])
    partial.replace(path)


def digest(*parts: str) -> str:
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:16]


def spelled_sequences(drills: dict) -> list[tuple[str, ...]]:
    sequences = []
    for built in drills.values():
        for grid in [*built.get("alphabet", []), *built.get("spelling", [])]:
            sequences += [tuple(entry["letters"]) for entry in [grid, *grid.get("sets", [])] if entry.get("letters")]
    return sequences


@dataclass(frozen=True)
class Built:
    letters: dict[str, str]
    sequences: dict[str, str]
    sources: dict[str, dict]


def build_letters(sequences: list[tuple[str, ...]], overrides: dict[str, dict], cache_dir: Path, audio_dir: Path) -> Built:
    import numpy as np

    recordings = find_recordings(overrides)
    clips, letters = {}, {}
    for letter, recording in recordings.items():
        source = fetch(recording, cache_dir)
        name = f"{LETTER_DIR}/nl-letter-{digest(recording.title, hashlib.sha256(source.read_bytes()).hexdigest(), str(LEVEL_DB))}.mp3"
        clips[letter] = prepared(source)
        if not (audio_dir / name).exists():
            write_mp3(clips[letter], audio_dir / name)
        letters[letter] = name
    joined = {}
    gap = np.zeros(int(GAP_SECONDS * SAMPLE_RATE))
    for sequence in dict.fromkeys(sequences):
        name = f"{LETTER_DIR}/nl-spelled-{digest(*(letters[letter] for letter in sequence), str(GAP_SECONDS))}.mp3"
        if not (audio_dir / name).exists():
            parts = [part for letter in sequence for part in (clips[letter], gap)][:-1]
            write_mp3(np.concatenate(parts), audio_dir / name)
        joined[" ".join(sequence)] = name
    used = {*letters.values(), *joined.values()}
    for path in (audio_dir / LETTER_DIR).glob("*.mp3"):
        if f"{LETTER_DIR}/{path.name}" not in used:
            path.unlink()
    sources = {letter: {key: value for key, value in asdict(recording).items() if key != "letter"} for letter, recording in recordings.items()}
    return Built(letters, dict(sorted(joined.items())), sources)
