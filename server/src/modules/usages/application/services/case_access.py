"""Reaching a case, and saying it whole.

Every use case of the module reads a case through here: who may see it is
answered once, and a case is handed back with the same figures whichever
gesture produced it.
"""

from collections import defaultdict

from src.modules.usages.application.dtos.usage_dtos import Reader, UsageCaseView
from src.modules.usages.domain.entities.usage_case import UsageCase
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
    UsageExecutionRepository,
    UsageTimeRepository,
)
from src.modules.usages.domain.services.gain import counted_per_target
from src.modules.users.domain.entities.user import User
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.exceptions.domain_exceptions import (
    EntityNotFoundError,
    ForbiddenActionError,
)
from src.shared.utils import clock
from src.shared.utils.months import first_day, month_key


async def manager(users: UserRepository, actor_id: int) -> User:
    """The actor, provided they manage: qualifying a case is the super champion's."""
    actor = await users.get_by_id(actor_id)
    if actor is None or not actor.can_manage_teammates():
        raise ForbiddenActionError("This action is reserved for managers.")
    return actor


async def found(cases: UsageCaseRepository, code: str) -> UsageCase:
    case = await cases.get_by_code(code)
    if case is None:
        raise EntityNotFoundError(f"No use case « {code} ».")
    return case


def sees(case: UsageCase, reader: Reader, user: User | None) -> bool:
    if reader.is_machine:
        return True
    if user is None or user.id is None:
        return False
    return case.is_visible_to(user.id, user.is_manager)


async def visible(
    cases: UsageCaseRepository, users: UserRepository, code: str, reader: Reader
) -> UsageCase:
    """The case, when the reader may see it. Not found otherwise.

    A case one may not read answers exactly as a case that does not exist:
    telling them apart would hand out the codes of other people's sheets.
    """
    case = await found(cases, code)
    user = None if reader.is_machine else await users.get_by_id(reader.user_id)
    if not sees(case, reader, user):
        raise EntityNotFoundError(f"No use case « {code} ».")
    return case


class CaseViews:
    """Hands cases back with the people and the figures a screen reads."""

    def __init__(
        self,
        cases: UsageCaseRepository,
        executions: UsageExecutionRepository,
        times: UsageTimeRepository,
        users: UserRepository,
    ) -> None:
        self._cases = cases
        self._executions = executions
        self._times = times
        self._users = users

    async def one(self, case: UsageCase) -> UsageCaseView:
        return (await self.many([case]))[0]

    async def many(self, cases: list[UsageCase]) -> list[UsageCaseView]:
        ids = [case.id for case in cases if case.id is not None]
        runs: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        this_month: dict[int, dict[str | None, int]] = defaultdict(dict)
        current = first_day(clock.today())
        for tally in await self._executions.tally(ids):
            runs[tally.case_id][month_key(tally.month)] += tally.count
            if tally.month == current:
                this_month[tally.case_id][tally.target_name] = tally.count
        spent: dict[int, dict[str, float]] = defaultdict(lambda: defaultdict(float))
        for entry in await self._times.list_for_cases(ids):
            spent[entry.case_id][month_key(entry.month)] += entry.hours

        people = {
            user.id: user
            for user in await self._users.list_all(include_inactive=True)
            if user.id is not None
        }
        last_runs = await self._executions.last_runs(ids)
        codes = {case.id: case.code for case in cases if case.id is not None}
        for related in {
            other
            for case in cases
            for other in (case.possible_duplicate_of_id, case.merged_into_id)
            if other is not None and other not in codes
        }:
            other_case = await self._cases.get_by_id(related)
            if other_case is not None:
                codes[related] = other_case.code

        return [
            UsageCaseView(
                case=case,
                people=people,
                possible_duplicate_of=_code(codes, case.possible_duplicate_of_id),
                merged_into=_code(codes, case.merged_into_id),
                executions_by_month=dict(sorted(runs[case.id or 0].items())),
                time_spent_by_month=dict(sorted(spent[case.id or 0].items())),
                counters=counted_per_target(case, this_month[case.id or 0]),
                last_execution_on=last_runs.get(case.id or 0),
            )
            for case in cases
        ]


def _code(codes: dict[int, str], case_id: int | None) -> str | None:
    return None if case_id is None else codes.get(case_id)
