"""Naming the people a line of the log speaks of.

Two reads of the register — one person's, the whole of it — and one way of
signing what they hand back: a line named in one of them must be named the
same in the other.
"""

from collections.abc import Iterable

from src.modules.audit_logs.application.dtos.audit_log_dto import SignedAuditLog
from src.modules.audit_logs.domain.entities.audit_log import AuditLog
from src.modules.users.domain.entities.user import User
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.ports.usage_case_labels import UsageCaseLabels


async def sign(
    logs: Iterable[AuditLog],
    users: UserRepository,
    cases: UsageCaseLabels | None = None,
) -> list[SignedAuditLog]:
    """Puts a name on the people a log names.

    Deactivated people keep signing what they did while they were there, so
    they are read with the inactive ones on purpose. A line whose account has
    since been deleted is signed to nobody rather than dropped, which would be
    rewriting history.
    """
    logs = list(logs)
    case_ids = {log.usage_case_id for log in logs if log.usage_case_id is not None}
    labels = await cases.labels(case_ids) if cases is not None and case_ids else {}
    people: dict[int, User] = {
        person.id: person
        for person in await users.list_all(include_inactive=True)
        if person.id is not None
    }
    return [
        SignedAuditLog(
            log=log,
            actor=people.get(log.actor_id),
            target_user=(
                None if log.target_user_id is None else people.get(log.target_user_id)
            ),
            usage_case=(
                None if log.usage_case_id is None else labels.get(log.usage_case_id)
            ),
        )
        for log in logs
    ]
