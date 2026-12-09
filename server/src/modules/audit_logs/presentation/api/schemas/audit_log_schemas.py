"""Schemas of the audit log."""

from datetime import datetime

from pydantic import BaseModel

from src.modules.audit_logs.domain.entities.audit_log import AuditAction


class AuditPersonResponse(BaseModel):
    """Someone a line of the log names."""

    id: int
    display_name: str
    initials: str


class AuditUsageCaseResponse(BaseModel):
    """The use case a line of the log is about."""

    code: str
    name: str


class AuditLogEntryResponse(BaseModel):
    """One line of the log, as a screen reads it.

    The wording is left to the client: the API says what happened, in the
    vocabulary the domain already writes it in, and the interface says it in
    French.
    """

    id: int
    at: datetime
    action: AuditAction
    #: Absent once the account that acted has been removed. The line stays.
    actor: AuditPersonResponse | None
    #: Whose account, or which key's owner, the gesture was about.
    target_user: AuditPersonResponse | None
    #: The use case the gesture was about, for a `usage.*` line. Absent
    #: otherwise, and once the case is gone.
    usage_case: AuditUsageCaseResponse | None
    #: Which field moved, for the gestures that change a record field by field.
    field: str | None
    old_value: str | None
    new_value: str | None


class AuditLogPageResponse(BaseModel):
    """One page of the log, and how long the log is."""

    total: int
    entries: list[AuditLogEntryResponse]
