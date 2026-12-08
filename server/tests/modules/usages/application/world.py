"""The module wired on in-memory repositories, with a small team."""

from dataclasses import dataclass, field
from typing import Any

from src.modules.usages.application.services.case_access import CaseViews
from src.modules.usages.application.use_cases.change_usage_status import (
    ChangeUsageStatusUseCase,
)
from src.modules.usages.application.use_cases.declare_usage_time import (
    DeclareUsageTimeUseCase,
)
from src.modules.usages.application.use_cases.file_usage_case import (
    FileUsageCaseUseCase,
)
from src.modules.usages.application.use_cases.get_usage_case import GetUsageCaseUseCase
from src.modules.usages.application.use_cases.get_usage_figures import (
    GetUsageFiguresUseCase,
)
from src.modules.usages.application.use_cases.list_usage_case_audit_log import (
    ListUsageCaseAuditLogUseCase,
)
from src.modules.usages.application.use_cases.list_usage_case_keys import (
    ListUsageCaseKeysUseCase,
)
from src.modules.usages.application.use_cases.list_usage_cases import (
    ListUsageCasesUseCase,
)
from src.modules.usages.application.use_cases.list_usage_time import (
    ListUsageTimeUseCase,
)
from src.modules.usages.application.use_cases.mint_usage_case_key import (
    MintUsageCaseKeyUseCase,
)
from src.modules.usages.application.use_cases.record_usage_execution import (
    RecordUsageExecutionUseCase,
)
from src.modules.usages.application.use_cases.replace_usage_targets import (
    ReplaceUsageTargetsUseCase,
)
from src.modules.usages.application.use_cases.update_usage_case import (
    UpdateUsageCaseUseCase,
)
from src.modules.usages.domain.entities.usage_case import (
    Confidence,
    Period,
    UsageTarget,
)
from src.modules.users.domain.entities.user import Role, User
from tests.helpers.in_memory_repositories import (
    InMemoryApiKeyRepository,
    InMemoryAuditLogRepository,
    InMemoryUsageCaseRepository,
    InMemoryUsageExecutionRepository,
    InMemoryUsageTimeRepository,
    InMemoryUserRepository,
)

CHAMPION = User(
    id=1,
    entra_oid="oid-1",
    email="champion.tertiaire@waat.fr",
    display_name="Champion Tertiaire",
    role=Role.TEAMMATE,
)
OTHER = User(
    id=2,
    entra_oid="oid-2",
    email="champion.support@waat.fr",
    display_name="Champion Support",
    role=Role.TEAMMATE,
)
SUPER = User(
    id=3,
    entra_oid="oid-3",
    email="super@waat.fr",
    display_name="Super Champion",
    role=Role.MANAGER,
)
GUEST = User(
    id=4, entra_oid="oid-4", email="g@waat.fr", display_name="G. Uest", role=Role.GUEST
)

ENTRY: dict[str, Any] = {
    "description": "On recopie les prix à la main dans chaque BPU. Trois heures.",
    "frequency": 2,
    "duration": 3,
    "who": 1,
    "sensitive_data": "yes",
}


def a_target(name: str = "Chargés d'affaires") -> UsageTarget:
    return UsageTarget(
        name=name,
        people=6,
        frequency=8,
        period=Period.MONTH,
        per_person=False,
        minutes_before=180,
        minutes_after=45,
        completion_rate=0.85,
        confidence=Confidence.ESTIMATED,
        expected_frequency=10,
        expected_minutes_saved=150,
    )


@dataclass
class World:
    users: InMemoryUserRepository = field(
        default_factory=lambda: InMemoryUserRepository([CHAMPION, OTHER, SUPER, GUEST])
    )
    cases: InMemoryUsageCaseRepository = field(
        default_factory=InMemoryUsageCaseRepository
    )
    executions: InMemoryUsageExecutionRepository = field(
        default_factory=InMemoryUsageExecutionRepository
    )
    times: InMemoryUsageTimeRepository = field(
        default_factory=InMemoryUsageTimeRepository
    )
    audit: InMemoryAuditLogRepository = field(
        default_factory=InMemoryAuditLogRepository
    )
    keys: InMemoryApiKeyRepository = field(default_factory=InMemoryApiKeyRepository)

    @property
    def views(self) -> CaseViews:
        return CaseViews(self.cases, self.executions, self.times, self.users)

    def filing(self) -> FileUsageCaseUseCase:
        return FileUsageCaseUseCase(self.cases, self.users, self.audit, self.views)

    def listing(self) -> ListUsageCasesUseCase:
        return ListUsageCasesUseCase(self.cases, self.users, self.views)

    def reading(self) -> GetUsageCaseUseCase:
        return GetUsageCaseUseCase(self.cases, self.users, self.views)

    def updating(self) -> UpdateUsageCaseUseCase:
        return UpdateUsageCaseUseCase(self.cases, self.users, self.audit, self.views)

    def moving(self) -> ChangeUsageStatusUseCase:
        return ChangeUsageStatusUseCase(self.cases, self.users, self.audit, self.views)

    def targeting(self) -> ReplaceUsageTargetsUseCase:
        return ReplaceUsageTargetsUseCase(
            self.cases, self.users, self.audit, self.views
        )

    def declaring(self) -> DeclareUsageTimeUseCase:
        return DeclareUsageTimeUseCase(self.cases, self.times, self.users, self.audit)

    def time_listing(self) -> ListUsageTimeUseCase:
        return ListUsageTimeUseCase(self.cases, self.times, self.users)

    def recording(self) -> RecordUsageExecutionUseCase:
        return RecordUsageExecutionUseCase(self.cases, self.executions, self.users)

    def journal(self) -> ListUsageCaseAuditLogUseCase:
        return ListUsageCaseAuditLogUseCase(self.cases, self.audit, self.users)

    def figures(self) -> GetUsageFiguresUseCase:
        return GetUsageFiguresUseCase(self.cases, self.executions)

    def minting(self) -> MintUsageCaseKeyUseCase:
        return MintUsageCaseKeyUseCase(self.cases, self.keys, self.users, self.audit)

    def key_listing(self) -> ListUsageCaseKeysUseCase:
        return ListUsageCaseKeysUseCase(self.cases, self.keys, self.users)
