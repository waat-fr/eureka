"""Saying a figure the way somebody reads it out.

In French the plural starts at two: « 1,5 heure », « 2 heures ».
"""

from datetime import date

import pytest

from mcp.server.mcpserver.exceptions import ToolError
from src.mcp.tools import say
from src.modules.usages.domain.entities.usage_case import Pole


def test_no_hour_is_said_rather_than_written_as_a_zero() -> None:
    assert say.hours(0) == "aucune heure"


def test_one_and_a_half_hour_stays_singular() -> None:
    assert say.hours(1.5) == "1,5 heure"


def test_quarters_are_said_whole() -> None:
    assert say.hours(2.25) == "2,25 heures"


def test_runs_agree_with_their_count() -> None:
    assert [say.runs(n) for n in (0, 1, 3)] == [
        "aucune exécution",
        "une exécution",
        "3 exécutions",
    ]


def test_a_month_is_said_in_french() -> None:
    assert say.month(date(2027, 3, 1)) == "mars 2027"


def test_a_pole_is_heard_in_french_or_in_the_api_words() -> None:
    assert say.heard(say.POLES, "Service client", "le pôle") is Pole.CUSTOMER_SERVICE
    assert say.heard(say.POLES, "co_ownership", "le pôle") is Pole.CO_OWNERSHIP


def test_an_unknown_word_is_refused_with_the_ones_that_exist() -> None:
    with pytest.raises(ToolError, match="tertiaire"):
        say.heard(say.POLES, "marketing", "le pôle")


def test_a_list_is_read_aloud() -> None:
    assert say.listed(["a", "b", "c"]) == "a, b et c"
