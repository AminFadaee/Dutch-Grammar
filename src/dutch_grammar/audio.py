import hashlib
from dataclasses import dataclass
from functools import cached_property
from importlib.metadata import version
from pathlib import Path

MODEL = "supertonic-3"
LANGUAGE = "nl"
VOICES = ("F1", "M1")
BITRATE = "40k"
COMPRESSION_LEVELS = {"40k": 0.96}


def digest(text: str) -> bytes:
    return hashlib.sha256(text.encode()).digest()


@dataclass(frozen=True)
class Style:
    name: str
    voice: str | None
    steps: int
    speed: float


NORMAL = Style("normal", None, 8, 1.05)
CAREFUL = Style("careful", "F1", 32, 0.9)


def voice_for(text: str, style: Style = NORMAL) -> str:
    return style.voice or VOICES[digest(text)[0] % len(VOICES)]


def file_name(text: str, voice: str, style: Style = NORMAL) -> str:
    if style == NORMAL:
        return f"nl-{digest(f'{voice}:{BITRATE}:{text}').hex()[:16]}.mp3"
    return f"nl-{style.name}-{digest(f'{voice}:{style.steps}:{style.speed}:{BITRATE}:{text}').hex()[:16]}.mp3"


class Speaker:
    @property
    def name(self) -> str:
        return f"supertonic {version('supertonic')} ({MODEL})"

    @cached_property
    def engine(self):
        from supertonic import TTS

        return TTS(model=MODEL)

    @cached_property
    def supported(self) -> set[str]:
        return self.engine.model.text_processor.supported_character_set

    def speakable(self, text: str) -> str:
        return "".join(character for character in text if character in self.supported or character.isspace())

    @cached_property
    def styles(self) -> dict:
        return {voice: self.engine.get_voice_style(voice_name=voice) for voice in {*VOICES, CAREFUL.voice}}

    def speak(self, text: str, path: Path, style: Style = NORMAL) -> None:
        import numpy as np
        import soundfile as sf

        np.random.seed(int.from_bytes(digest(text)[:4]))
        samples, _ = self.engine.synthesize(
            self.speakable(text), voice_style=self.styles[voice_for(text, style)], lang=LANGUAGE, total_steps=style.steps, speed=style.speed,
        )
        partial = path.with_name(f"{path.name}.part")
        sf.write(
            partial, np.asarray(samples).reshape(-1), self.engine.sample_rate, format="MP3",
            bitrate_mode="CONSTANT", compression_level=COMPRESSION_LEVELS[BITRATE],
        )
        partial.replace(path)


@dataclass(frozen=True)
class Built:
    clips: dict[str, dict[str, str]]
    spoken: int


def build_audio(texts: dict[Style, list[str]], directory: Path, speaker: Speaker) -> Built:
    directory.mkdir(parents=True, exist_ok=True)
    clips, spoken = {}, 0
    for style, items in texts.items():
        clips[style.name] = {}
        for text in dict.fromkeys(items):
            name = clips[style.name][text] = file_name(text, voice_for(text, style), style)
            if not (directory / name).exists():
                speaker.speak(text, directory / name, style)
                spoken += 1
    used = {name for named in clips.values() for name in named.values()}
    for path in directory.glob("*.mp3"):
        if path.name not in used:
            path.unlink()
    return Built({style: dict(sorted(named.items())) for style, named in clips.items()}, spoken)


def spoken(item: dict) -> str:
    return item.get("spoken") or item["sentence"]["text"]


def question_texts(item: dict) -> list[str]:
    return [spoken(item), *filter(None, [item.get("heard")])]


def texts_to_speak(questions: dict, drills: dict, careful_rules: set[str]) -> dict[Style, list[str]]:
    careful = [text for rule in careful_rules for items in questions.get(rule, {}).values() for item in items for text in question_texts(item)]
    texts = [
        text for rule, types in questions.items() if rule not in careful_rules for items in types.values() for item in items
        for text in question_texts(item)
    ]
    for built in drills.values():
        for item in built.get("separable", []):
            texts.append(item["infinitive"])
            if item.get("example"):
                texts.append(item["example"]["sentence"]["text"])
        for group in ("simple-past", "participles", "plurals"):
            for item in built.get(group, []):
                texts += [item["infinitive"], item["form"]]
                if item.get("example"):
                    texts.append(item["example"]["sentence"]["text"])
        for items in built.get("conjunctions", {}).values():
            texts += [item["sentence"]["text"] for item in items]
        for verb in built.get("conjugation", []):
            texts += [verb["infinitive"], table_text(verb["cells"])]
        for group in ("numbers", "calendar", "pronouns", "demonstratives", "question-words", "reflexives", "adjectives", "irregular-comparison"):
            texts += [grid["spoken"] for grid in built.get(group, [])]
        texts += [entry["spoken"] for grid in built.get("dt", []) for entry in grid["sets"]]
        texts += [item["sentence"]["text"] for item in built.get("clock", [])]
    return {NORMAL: texts, CAREFUL: careful}


def table_text(cells: list) -> str:
    return ", ".join(f"{person.split('/')[0]} {forms[0]}" for person, forms in cells) + "."
