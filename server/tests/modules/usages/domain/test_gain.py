"""The P1 formula, as `client/src/lib/usages/gain.ts` computes it."""

from datetime import UTC, datetime

import pytest

from src.modules.usages.domain.entities.usage_case import (
    Confidence,
    Period,
    Pole,
    UsageCase,
    UsageKind,
    UsageTarget,
)
from src.modules.usages.domain.services.gain import (
    case_gain,
    counted_per_target,
    estimated_uses,
    target_gain,
)


def target(**fields: object) -> UsageTarget:
    values: dict[str, object] = {
        "name": "Exploitation",
        "people": 6,
        "frequency": 8,
        "period": Period.MONTH,
        "per_person": False,
        "minutes_before": 180,
        "minutes_after": 45,
        "completion_rate": 0.85,
        "confidence": Confidence.ESTIMATED,
        "expected_frequency": 10,
        "expected_minutes_saved": 150,
    }
    values.update(fields)
    return UsageTarget(**values)  # type: ignore[arg-type]


def a_case(*targets: UsageTarget) -> UsageCase:
    case = UsageCase.file(
        code="CU-2027-003",
        kind=UsageKind.IN_PLACE,
        pole=Pole.TERTIARY,
        entry={"description": "BPU"},
        champion_id=1,
        created_by_id=1,
        owner="",
        at=datetime(2027, 1, 12, tzinfo=UTC),
    )
    case.targets = list(targets)
    return case


def test_the_estimate_reads_the_frequency_on_the_period() -> None:
    assert estimated_uses(target(period=Period.DAY, frequency=2)) == 42


def test_a_frequency_per_person_is_multiplied_by_the_people() -> None:
    assert estimated_uses(target(per_person=True, people=3, frequency=2)) == 6


def test_the_gain_weighs_the_confidence() -> None:
    # 8 uses * 135 min / 60 * 0.85 * 0.75
    assert target_gain(target()) == pytest.approx(11.475)


def test_a_measured_month_reads_the_runs_rather_than_the_estimate() -> None:
    assert target_gain(target(), counted=4) == pytest.approx(11.475 / 2)


def test_a_target_saving_nothing_gives_back_nothing() -> None:
    assert target_gain(target(minutes_after=200)) == 0


def test_a_run_naming_no_target_counts_for_an_only_target() -> None:
    case = a_case(target())
    assert counted_per_target(case, {None: 5, "Exploitation": 2}) == {"Exploitation": 7}


def test_a_run_naming_no_target_counts_for_none_of_several() -> None:
    case = a_case(target(name="A"), target(name="B"))
    assert counted_per_target(case, {None: 5, "A": 1}) == {"A": 1, "B": 0}


def test_a_case_gives_back_the_sum_of_its_targets() -> None:
    case = a_case(target(name="A"), target(name="B", confidence=Confidence.MEASURED))
    assert case_gain(case, {}) == pytest.approx(11.475 + 15.3)
