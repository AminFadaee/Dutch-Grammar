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


def voice_for(text: str) -> str:
    return VOICES[digest(text)[0] % len(VOICES)]


def file_name(text: str, voice: str) -> str:
    return f"nl-{digest(f'{voice}:{BITRATE}:{text}').hex()[:16]}.mp3"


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
        return {voice: self.engine.get_voice_style(voice_name=voice) for voice in VOICES}

    def speak(self, text: str, path: Path) -> None:
        import numpy as np
        import soundfile as sf

        np.random.seed(int.from_bytes(digest(text)[:4]))
        samples, _ = self.engine.synthesize(self.speakable(text), voice_style=self.styles[voice_for(text)], lang=LANGUAGE)
        partial = path.with_name(f"{path.name}.part")
        sf.write(
            partial, np.asarray(samples).reshape(-1), self.engine.sample_rate, format="MP3",
            bitrate_mode="CONSTANT", compression_level=COMPRESSION_LEVELS[BITRATE],
        )
        partial.replace(path)


@dataclass(frozen=True)
class Built:
    clips: dict[str, str]
    spoken: int


def build_audio(texts: list[str], directory: Path, speaker: Speaker) -> Built:
    directory.mkdir(parents=True, exist_ok=True)
    clips, spoken = {}, 0
    for text in dict.fromkeys(texts):
        clips[text] = file_name(text, voice_for(text))
        path = directory / clips[text]
        if not path.exists():
            speaker.speak(text, path)
            spoken += 1
    used = set(clips.values())
    for path in directory.glob("*.mp3"):
        if path.name not in used:
            path.unlink()
    return Built(dict(sorted(clips.items())), spoken)


def texts_to_speak(questions: dict, drills: dict) -> list[str]:
    texts = [item["sentence"]["text"] for types in questions.values() for items in types.values() for item in items]
    for built in drills.values():
        for group in ("simple-past", "participles"):
            for item in built.get(group, []):
                texts += [item["infinitive"], item["form"]]
                if item.get("example"):
                    texts.append(item["example"]["sentence"]["text"])
        for items in built.get("conjunctions", {}).values():
            texts += [item["sentence"]["text"] for item in items]
        for verb in built.get("conjugation", []):
            texts += [verb["infinitive"], table_text(verb["cells"])]
        for group in ("numbers", "calendar", "pronouns", "demonstratives", "question-words"):
            texts += [grid["spoken"] for grid in built.get(group, [])]
        texts += [item["sentence"]["text"] for item in built.get("clock", [])]
    return texts


def table_text(cells: list) -> str:
    return ", ".join(f"{person.split('/')[0]} {forms[0]}" for person, forms in cells) + "."
