import html
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Pending:
    rule: str
    kind: str
    text: str
    clip: str


def pending_clips(questions: dict, careful_rules: list[str], clips: dict[str, str], reviewed: set[str]) -> list[Pending]:
    found = {}
    for rule in careful_rules:
        for kind, items in sorted(questions.get(rule, {}).items(), key=lambda item: item[0] != "listen"):
            for item in items:
                text = item["sentence"]["text"]
                clip = clips.get(text)
                if clip and clip not in reviewed and clip not in found:
                    found[clip] = Pending(rule, kind, text, clip)
    return sorted(found.values(), key=lambda pending: pending.kind != "listen")


def review_page(pending: list[Pending], audio_dir: Path, page: Path) -> str:
    rows = []
    for number, item in enumerate(pending, 1):
        source = os.path.relpath(audio_dir / item.clip, page.parent)
        rows.append(
            f'<tr><td>{number}</td><td>{html.escape(item.rule)} · {item.kind}</td><td class="text">{html.escape(item.text)}</td>'
            f'<td><audio controls preload="none" src="{html.escape(source)}"></audio></td></tr>'
        )
    return (
        "<!doctype html><meta charset=utf-8><title>Audio review</title>"
        "<style>body{font:15px sans-serif;margin:16px}td{padding:4px 8px;border-bottom:1px solid #ddd}"
        ".text{font-size:18px}audio{height:32px}</style>"
        f"<h1>{len(pending)} clips to review</h1>"
        "<p>Listen to each clip. Note the ones that are wrong in any way; everything else will be approved.</p>"
        "<table>" + "".join(rows) + "</table>"
    )
