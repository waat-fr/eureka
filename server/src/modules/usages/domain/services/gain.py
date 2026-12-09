"""The hours a case gives back in a month — the P1 formula.

uses * minutes saved / 60 * completion rate * confidence weight. The uses are
the month's executions when the log holds any, the estimate otherwise: a
measured month weighs what it measured, an unmeasured one what was foreseen.

The same formula as `client/src/lib/usages/gain.ts`, which the screens read:
the two must not come to disagree about what a case is worth.
"""

from collections.abc import Mapping

from src.modules.usages.domain.entities.usage_case import Period, UsageCase, UsageTarget

#: Working days and weeks in a month, as the data dictionary counts them.
PER_MONTH = {Period.DAY: 21.0, Period.WEEK: 4.33, Period.MONTH: 1.0}


def estimated_uses(target: UsageTarget) -> float:
    """Uses in a month, as the frequency foresees them."""
    scale = PER_MONTH[target.period]
    return target.frequency * scale * (target.people if target.per_person else 1)


def monthly_uses(target: UsageTarget, counted: int | None) -> float:
    """The month's executions when there are any, the estimate otherwise."""
    return float(counted) if counted else estimated_uses(target)


def target_gain(target: UsageTarget, counted: int | None = None) -> float:
    saved = max(0.0, target.minutes_before - target.minutes_after)
    return (
        monthly_uses(target, counted)
        * saved
        * target.completion_rate
        * target.confidence.weight
        / 60
    )


def counted_per_target(
    case: UsageCase, by_target: Mapping[str | None, int]
) -> dict[str, int]:
    """Which runs of the month count for which target.

    A run naming a target counts for it. A run naming none counts for the
    case's only target when it has one, and for none of them otherwise: a
    skill shared by two teams that does not say which used it cannot be split
    by guessing.
    """
    counted = {target.name: by_target.get(target.name, 0) for target in case.targets}
    unnamed = by_target.get(None, 0)
    if unnamed and len(case.targets) == 1:
        counted[case.targets[0].name] += unnamed
    return counted


def case_gain(case: UsageCase, by_target: Mapping[str | None, int]) -> float:
    """Hours the case gives back in a month, given that month's runs."""
    counted = counted_per_target(case, by_target)
    return sum(target_gain(t, counted.get(t.name)) for t in case.targets)
