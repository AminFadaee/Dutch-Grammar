import bz2

from dutch_grammar.tatoeba import read_sentences


def test_invisible_characters_are_dropped(tmp_path):
    path = tmp_path / "nld.tsv.bz2"
    path.write_bytes(bz2.compress("1\tnld\tNeem een ​​stukje taart.\tanna\t\\N\t\\N\n".encode()))
    assert read_sentences(path)[1].text == "Neem een stukje taart."


def test_belgian_pronouns_mark_a_sentence_as_belgian():
    from dutch_grammar.tatoeba import belgian_words

    assert belgian_words("Hebt ge een aangenaam weekend gehad?")
    assert not belgian_words("Sami heeft Layla apart ge-sms't.")
