import json
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

CHROMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")
WINDOW_SIZE = (960, 1400)
SCALE = 2
MARGIN_PX = 12
QUALITY = 85
SCRIPT_BUDGET_MS = 5000
FIELD_SEPARATOR = "\x1f"
SECTION = re.compile(r"\{\{([#^])([^}]+)\}\}(.*?)\{\{/\2\}\}", re.DOTALL)
FIELD = re.compile(r"\{\{([^#^/}][^}]*)\}\}")
SOUND = re.compile(r"\[sound:[^\]]+\]")
PLAY_BUTTON = '<div><button class="play">▶</button></div>'
PAGE_BACKGROUND = (20, 20, 22)
PAGE_CSS = """
html, body { margin: 0; background: rgb(20, 20, 22); }
.pair { display: flex; gap: 16px; align-items: stretch; padding: 16px; }
.face { width: 420px; border: 1px solid #3a3a3f; border-radius: 14px; overflow: hidden; background: #1e1e20; }
.side { font: 11px/1 -apple-system, "Segoe UI", Roboto, sans-serif; letter-spacing: .08em; text-transform: uppercase;
  color: #8a8a90; padding: 10px 12px 0; }
iframe { display: block; width: 100%; border: 0; }
"""
FACE_CSS = "html, body { margin: 0; background: #1e1e20; }"
ANSWER_SCRIPT = """
function show(html) {
  var qa = document.getElementById("qa");
  qa.innerHTML = html;
  Array.prototype.forEach.call(qa.querySelectorAll("script:not([type])"), function (old) {
    var script = document.createElement("script");
    script.textContent = old.textContent;
    old.parentNode.replaceChild(script, old);
  });
}
function button(selector, text) {
  return Array.prototype.find.call(document.querySelectorAll(selector), function (item) { return item.textContent === text; });
}
function type(id, text) {
  var input = document.getElementById(id);
  input.value = text;
  input.dispatchEvent(new Event("input"));
}
show(FRONT);
if (BACK) {
  if (KIND === "grid") {
    Array.prototype.forEach.call(document.querySelectorAll(".conj-input"), function (input, index) {
      input.value = ANSWER[index];
      input.dispatchEvent(new Event("input"));
    });
  } else if (KIND === "change-form") {
    type("typeans", ANSWER);
  } else if (KIND === "choose" || KIND === "listen") {
    button("button.option", ANSWER).click();
  } else if (KIND === "order") {
    ANSWER.split(" ").forEach(function (word) { button(".pool button.chip", word).click(); });
  } else if (KIND === "find-mistake") {
    button("button.option", ANSWER === null ? "Right" : "Wrong").click();
    if (ANSWER !== null) type("typeans", ANSWER);
  }
  show(BACK);
}
"""


class SampleError(LookupError):
    pass


@dataclass(frozen=True)
class Sample:
    file: str
    key: str
    card: str
    shown: str
    answer: str | list[str] | None


SAMPLES = (
    Sample("choose.webp", "de-or-het", "Choose", "Pas op ___ hond!", "de"),
    Sample("change-form.webp", "simple-past-irregular", "Change the form", "Ze roept om hulp.", "riep"),
    Sample("order.webp", "modal-verbs", "Put in order", "Ik mag niet roken.", "mag niet roken"),
    Sample("find-mistake.webp", "adjective-endings", "Find the mistake", "Ik heb een oud auto.", "oude"),
    Sample("listen.webp", "short-long-vowels", "Listen", "maan", "maan"),
    Sample("conjugation.webp", "conjugation/zijn", "Grid", "zijn", ["ben", "bent", "bent", "is", "zijn"]),
    Sample("spelling.webp", "alphabet/names", "Grid", "Lodewijk", ["el", "oo", "dee", "ee", "wee", "lange ij", "kaa"]),
)


@dataclass(frozen=True)
class NoteType:
    fields: list[str]
    templates: dict[str, tuple[str, str]]
    css: str


class Package:
    def __init__(self, path: Path):
        with zipfile.ZipFile(path) as archive, tempfile.TemporaryDirectory() as unpacked:
            archive.extract("collection.anki2", unpacked)
            database = sqlite3.connect(Path(unpacked) / "collection.anki2")
            try:
                models = json.loads(database.execute("SELECT models FROM col").fetchone()[0])
                rows = database.execute("SELECT mid, flds FROM notes").fetchall()
            finally:
                database.close()
        self.note_types = {
            model_id: NoteType(
                [field["name"] for field in model["flds"]],
                {template["name"]: (template["qfmt"], template["afmt"]) for template in model["tmpls"]},
                model["css"],
            )
            for model_id, model in models.items()
        }
        self.notes = [(str(model_id), fields.split(FIELD_SEPARATOR)) for model_id, fields in rows]

    def note(self, key: str) -> tuple[NoteType, dict[str, str]]:
        for model_id, values in self.notes:
            kind = self.note_types[model_id]
            fields = dict(zip(kind.fields, values, strict=True))
            if fields.get("Key") == key:
                return kind, fields
        raise SampleError(f"No note with the key {key}")


def render_template(template: str, fields: dict[str, str]) -> str:
    def section(match: re.Match) -> str:
        shown = bool(fields.get(match.group(2).strip(), "").strip())
        return match.group(3) if shown == (match.group(1) == "#") else ""

    previous = None
    while previous != template:
        previous, template = template, SECTION.sub(section, template)
    return FIELD.sub(lambda match: fields.get(match.group(1).strip(), ""), template)


def only(field: str, sample: Sample) -> str:
    data = json.loads(field)
    if "sets" in data:
        data["sets"] = [entry for entry in data["sets"] if entry["t"] == sample.shown]
        found = data["sets"]
    elif "q" in data:
        data["q"] = [item for item in data["q"] if sample.shown in (item["q"], item["t"])]
        found = data["q"]
    else:
        return field
    if not found:
        raise SampleError(f"{sample.key} has no question {sample.shown!r}")
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def face(front: str, back: str | None, kind: str, answer, css: str) -> str:
    script = (
        f"var FRONT = {json.dumps(front)}, BACK = {json.dumps(back)}, KIND = {json.dumps(kind)}, ANSWER = {json.dumps(answer)};"
    ).replace("</", "<\\/")
    return (
        f'<!doctype html><html><head><meta charset="utf-8"><style>{css}{FACE_CSS}</style></head>'
        f'<body><div class="card nightMode" id="qa"></div><script>{script}{ANSWER_SCRIPT}</script></body></html>'
    )


def sample_page(sample: Sample, package: Package) -> str:
    note_type, fields = package.note(sample.key)
    card_field = next((name for name in note_type.fields if f"{{{{#{name}}}}}" in note_type.templates[sample.card][0]), "Cells")
    fields = {**fields, card_field: only(fields[card_field], sample)}
    front, back = (SOUND.sub(PLAY_BUTTON, render_template(side, fields)) for side in note_type.templates[sample.card])
    kind = "grid" if sample.card == "Grid" else re.search(r'data-type="([\w-]+)"', front)[1]
    faces = "".join(
        f'<div class="face"><div class="side">{side}</div>'
        f'<iframe srcdoc="{face(front, shown_back, kind, sample.answer, note_type.css).replace("&", "&amp;").replace(chr(34), "&quot;")}">'
        "</iframe></div>"
        for side, shown_back in (("Front", None), ("Back", back))
    )
    fit = (
        "<script>window.addEventListener('load', function () { var frames = document.querySelectorAll('iframe');"
        "var tallest = 0; frames.forEach(function (f) { tallest = Math.max(tallest, f.contentDocument.body.scrollHeight); });"
        "frames.forEach(function (f) { f.style.height = tallest + 'px'; }); });</script>"
    )
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{PAGE_CSS}</style></head><body><div class="pair">{faces}</div>{fit}</body></html>'


def find_chrome() -> str:
    for name in CHROMES:
        if path := shutil.which(name):
            return path
    raise SampleError("Chrome or Chromium is needed to render samples")


def screenshot(chrome: str, page: Path, output: Path, profile: Path) -> None:
    from PIL import Image, ImageChops

    raw = page.with_suffix(".png")
    width, height = WINDOW_SIZE
    subprocess.run(
        [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profile}",
         f"--window-size={width},{height}", f"--force-device-scale-factor={SCALE}", f"--virtual-time-budget={SCRIPT_BUDGET_MS}",
         f"--screenshot={raw}", page.as_uri()],
        check=True, capture_output=True,
    )
    image = Image.open(raw).convert("RGB")
    left, top, right, bottom = ImageChops.difference(image, Image.new("RGB", image.size, PAGE_BACKGROUND)).getbbox()
    margin = MARGIN_PX * SCALE
    image = image.crop((max(left - margin, 0), max(top - margin, 0), right + margin, bottom + margin))
    image.save(output, quality=QUALITY)


def render_samples(package_path: Path, output_dir: Path) -> None:
    chrome = find_chrome()
    package = Package(package_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as workspace:
        root = Path(workspace)
        for sample in SAMPLES:
            page = root / f"{Path(sample.file).stem}.html"
            page.write_text(sample_page(sample, package), encoding="utf-8")
            screenshot(chrome, page, output_dir / sample.file, root / "profile")
            print(f"Rendered {output_dir / sample.file}", file=sys.stderr)
