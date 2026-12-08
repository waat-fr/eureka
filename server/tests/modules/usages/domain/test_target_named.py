"""A case names its own targets, and refuses the others."""

import pytest

from src.modules.usages.domain.entities.usage_case import Pole, UsageCase, UsageKind
from src.shared.exceptions.domain_exceptions import ValidationError
from tests.modules.usages.application.world import a_target


def a_case() -> UsageCase:
    case = UsageCase.file(
        code="CU-2027-003",
        kind=UsageKind.IN_PLACE,
        pole=Pole.TERTIARY,
        entry={"description": "BPU"},
        champion_id=1,
        created_by_id=1,
        owner="",
    )
    case.replace_targets([a_target("ADV / CSM Tertiaire")])
    return case


def test_a_target_is_found_whatever_its_case() -> None:
    assert a_case().target_named(" adv / csm tertiaire ") == "ADV / CSM Tertiaire"


def test_a_target_the_case_does_not_serve_is_refused() -> None:
    with pytest.raises(ValidationError):
        a_case().target_named("Exploitation")
