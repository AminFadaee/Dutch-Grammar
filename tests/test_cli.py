import pytest

from dutch_grammar.cli import parser


def test_a_step_is_required():
    with pytest.raises(SystemExit):
        parser().parse_args([])
