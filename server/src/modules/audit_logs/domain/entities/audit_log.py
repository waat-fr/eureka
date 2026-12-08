"""Log of the actions that matter.

Transparency is deliberate: every move made on an account or a key leaves a
readable trace, whoever made it — a person, or the machine a person answers
for.
"""

from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

from src.shared.utils import clock


class AuditAction(StrEnum):
    """What kind of gesture a line traces."""

    USER_CREATE = "user.create"
    USER_ROLE_CHANGE = "user.role_change"
    USER_IDENTITY_UPDATE = "user.identity_update"
    USER_DEACTIVATE = "user.deactivate"
    USER_ACTIVATE = "user.activate"
    API_KEY_CREATE = "api_key.create"
    API_KEY_UPDATE = "api_key.update"
    API_KEY_REVOKE = "api_key.revoke"
    USAGE_CREATE = "usage.create"
    USAGE_UPDATE = "usage.update"
    USAGE_STATUS_CHANGE = "usage.status_change"
    USAGE_TARGETS_UPDATE = "usage.targets_update"
    USAGE_TIME_DECLARE = "usage.time_declare"
    AUTOMATION_SHARE_ANSWER = "automation_share.answer"


@dataclass
class AuditLog:
    """One line of the audit log."""

    action: AuditAction
    actor_id: int
    at: datetime = field(default_factory=clock.now)
    target_user_id: int | None = None
    old_value: str | None = None
    new_value: str | None = None
    #: Whatever else the gesture wants kept — and, when a machine wrote the
    #: line, the key that did, under `api_key`.
    payload: dict[str, Any] | None = None
    #: The use case the gesture was about, so that a case keeps its own journal.
    usage_case_id: int | None = None
    id: int | None = None

    @property
    def is_on_behalf_of_someone_else(self) -> bool:
        """Flags an action taken on somebody else's account."""
        return self.target_user_id is not None and self.target_user_id != self.actor_id


@dataclass(frozen=True)
class AuditLogFilter:
    """What a reader narrowed the register down to.

    Every criterion left out widens rather than narrows: an empty filter is
    the whole register, which is what a screen opens on. They combine — a
    reader after « what did she revoke in March » states all three, and the
    register answers the three at once rather than one after the other.

    Both ends of the period are included, and they are moments rather than
    days: the caller turns « the 3rd » into the instants that open and close
    it, because only the caller knows which clock the reader is on.
    """

    since: datetime | None = None
    until: datetime | None = None
    #: The gestures being looked for. None is every gesture; an empty
    #: collection is none of them, and answers nothing — a reader who cleared
    #: every box asked for nothing, and is not handed the whole register back.
    actions: Collection[AuditAction] | None = None
    actor_id: int | None = None

    def holds(self, log: AuditLog) -> bool:
        """Whether one line falls inside it.

        The register itself narrows the read in SQL. This says the same thing
        over lines already in hand, and the two must not be able to disagree:
        it is what the in-memory register answers with, and what a caller
        holding a slice sifts it with.
        """
        if self.since is not None and log.at < self.since:
            return False
        if self.until is not None and log.at > self.until:
            return False
        if self.actions is not None and log.action not in self.actions:
            return False
        return not (self.actor_id is not None and log.actor_id != self.actor_id)
