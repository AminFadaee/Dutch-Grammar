import json

import pytest

from dutch_grammar.samples import Sample, SampleError, only, render_template


def test_templates_fill_fields_and_drop_empty_sections():
    template = "{{#Meaning}}<i>{{Meaning}}</i>{{/Meaning}}{{^Audio}}silent{{/Audio}}<b>{{Title}}</b>"
    assert render_template(template, {"Meaning": "", "Audio": "", "Title": "zijn"}) == "silent<b>zijn</b>"


def test_a_sample_shows_only_its_own_question():
    field = json.dumps({"i": "Choose.", "q": [{"q": "A ___.", "t": "A b."}, {"q": "C ___.", "t": "C d."}]})
    assert json.loads(only(field, Sample("x.webp", "rule", "Choose", "C ___.", "d")))["q"] == [{"q": "C ___.", "t": "C d."}]
    with pytest.raises(SampleError):
        only(field, Sample("x.webp", "rule", "Choose", "missing", "d"))


def test_a_rotating_grid_shows_only_its_own_set():
    field = json.dumps({"sets": [{"t": "Gijs", "c": []}, {"t": "Vera", "c": []}]})
    assert json.loads(only(field, Sample("x.webp", "alphabet/names", "Grid", "Vera", [])))["sets"] == [{"t": "Vera", "c": []}]
