"""From the module's views to what a screen reads, and back for what it sends."""

from src.modules.usages.application.dtos.usage_dtos import (
    RecordedExecution,
    UsageCasePatch,
    UsageCaseView,
    UsageTimeLine,
)
from src.modules.usages.domain.entities.usage_case import UsageTarget
from src.modules.usages.presentation.api.schemas import usage_schemas as schemas
from src.modules.users.domain.entities.user import User
from src.shared.utils.initials import initials
from src.shared.utils.months import month_key


def to_person(user: User | None) -> schemas.UsagePerson | None:
    if user is None or user.id is None:
        return None
    return schemas.UsagePerson(
        id=user.id, display_name=user.label, initials=initials(user.label)
    )


def to_target_response(
    target: UsageTarget, counter: int | None
) -> schemas.UsageTargetResponse:
    return schemas.UsageTargetResponse(
        name=target.name,
        people=target.people,
        frequency=target.frequency,
        period=target.period,
        per_person=target.per_person,
        minutes_before=target.minutes_before,
        minutes_after=target.minutes_after,
        completion_rate=target.completion_rate,
        confidence=target.confidence,
        expected_frequency=target.expected_frequency,
        expected_minutes_saved=target.expected_minutes_saved,
        counter=counter or None,
    )


def to_target(target: schemas.UsageTarget) -> UsageTarget:
    return UsageTarget(**target.model_dump())


def to_usage_case_response(view: UsageCaseView) -> schemas.UsageCaseResponse:
    case = view.case
    assert case.id is not None
    return schemas.UsageCaseResponse(
        id=case.id,
        code=case.code,
        name=case.name,
        kind=case.kind,
        pole=case.pole,
        status=case.status,
        level=case.level,
        champion_id=case.champion_id,
        champion=to_person(view.person(case.champion_id)),
        owner=case.owner,
        created_by_id=case.created_by_id,
        created_by=to_person(view.person(case.created_by_id)),
        created_at=case.created_at,
        entry=schemas.EntrySheet.model_validate(case.entry),
        qualification=schemas.Qualification.model_validate(case.qualification),
        checkpoint=schemas.Checkpoint.model_validate(case.checkpoint),
        test=schemas.TestRun.model_validate(case.test),
        targets=[
            to_target_response(target, view.counters.get(target.name))
            for target in case.targets
        ],
        next_review=case.next_review,
        possible_duplicate_of=view.possible_duplicate_of,
        merged_into=view.merged_into,
        interested=case.interested,
        history=[
            schemas.StatusHistoryLine(
                at=line.at,
                status=line.status,
                by=to_person(view.person(line.by_id)),
                reason=line.reason,
            )
            for line in case.history
        ],
        executions_by_month=view.executions_by_month,
        last_execution_on=view.last_execution_on,
        time_spent_hours=view.time_spent_hours,
        time_spent_by_month=view.time_spent_by_month,
    )


def to_patch(payload: schemas.UpdateUsageCaseRequest) -> UsageCasePatch:
    given = frozenset(payload.model_fields_set)
    sheets = {
        name: getattr(payload, name).model_dump(mode="json")
        for name in ("entry", "qualification", "checkpoint", "test")
        if getattr(payload, name) is not None
    }
    return UsageCasePatch(
        given=given,
        name=payload.name,
        owner=payload.owner,
        pole=payload.pole,
        level=payload.level,
        champion_id=payload.champion_id,
        next_review=payload.next_review,
        possible_duplicate_of=payload.possible_duplicate_of,
        **sheets,
    )


def to_time_entry_response(line: UsageTimeLine) -> schemas.UsageTimeEntryResponse:
    return schemas.UsageTimeEntryResponse(
        user=to_person(line.user),
        month=month_key(line.month),
        hours=line.hours,
        note=line.note,
    )


def to_execution_response(
    recorded: RecordedExecution,
) -> schemas.UsageExecutionResponse:
    return schemas.UsageExecutionResponse(
        code=recorded.code,
        occurred_on=recorded.occurred_on,
        count=recorded.count,
        target_name=recorded.target_name,
        source=recorded.source,
        month_total=recorded.month_total,
    )
