"""A line about a use case says which one, wherever the log is read."""

from collections.abc import Collection

from src.modules.audit_logs.application.use_cases.list_audit_log import (
    ListAuditLogUseCase,
)
from src.modules.audit_logs.domain.entities.audit_log import AuditAction, AuditLog
from src.modules.audit_logs.presentation.api.mappers.audit_log_mapper import (
    to_audit_log_page_response,
)
from src.shared.ports.usage_case_labels import UsageCaseLabel, UsageCaseLabels
from tests.helpers.in_memory_repositories import (
    InMemoryAuditLogRepository,
    InMemoryUserRepository,
)


class InMemoryUsageCaseLabels(UsageCaseLabels):
    def __init__(self, labels: dict[int, UsageCaseLabel]) -> None:
        self._labels = labels

    async def labels(self, case_ids: Collection[int]) -> dict[int, UsageCaseLabel]:
        return {i: self._labels[i] for i in case_ids if i in self._labels}


async def test_a_usage_line_names_its_case_and_another_line_names_none() -> None:
    audit = InMemoryAuditLogRepository()
    await audit.add(
        AuditLog(
            action=AuditAction.USAGE_STATUS_CHANGE,
            actor_id=1,
            old_value="need",
            new_value="testing",
            usage_case_id=7,
        )
    )
    await audit.add(AuditLog(action=AuditAction.API_KEY_CREATE, actor_id=1))
    labels = InMemoryUsageCaseLabels({7: UsageCaseLabel("CU-2027-003", "BPU")})

    page = await ListAuditLogUseCase(audit, InMemoryUserRepository(), labels).execute(
        50, 0
    )

    entries = to_audit_log_page_response(page).entries
    named = {entry.action: entry.usage_case for entry in entries}
    assert named[AuditAction.USAGE_STATUS_CHANGE] is not None
    assert named[AuditAction.USAGE_STATUS_CHANGE].code == "CU-2027-003"
    assert named[AuditAction.API_KEY_CREATE] is None


async def test_a_case_deleted_since_leaves_the_line_unnamed() -> None:
    audit = InMemoryAuditLogRepository()
    await audit.add(
        AuditLog(action=AuditAction.USAGE_UPDATE, actor_id=1, usage_case_id=9)
    )
    page = await ListAuditLogUseCase(
        audit, InMemoryUserRepository(), InMemoryUsageCaseLabels({})
    ).execute(50, 0)
    assert page.entries[0].usage_case is None
