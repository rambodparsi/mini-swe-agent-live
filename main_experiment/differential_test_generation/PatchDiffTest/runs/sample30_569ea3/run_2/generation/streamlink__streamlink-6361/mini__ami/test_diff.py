import re

from streamlink.plugin.plugin import Matcher, Matchers, NORMAL_PRIORITY
from streamlink_cli.show_matchers import show_matchers_json, show_matchers_text


class FalseValuedMatchers(Matchers):
    def __bool__(self):
        return False


def test_show_matchers_text_false_valued_collection():
    """Check whether a false-valued Matchers input is skipped in text output."""
    matchers = FalseValuedMatchers(Matcher(re.compile("example"), NORMAL_PRIORITY))
    assert show_matchers_text(matchers) == ""


def test_show_matchers_json_false_valued_collection():
    """Check whether a false-valued Matchers input is skipped in JSON output."""
    matchers = FalseValuedMatchers(Matcher(re.compile("example"), NORMAL_PRIORITY))
    assert show_matchers_json(matchers) == []
