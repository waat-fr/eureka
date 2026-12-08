"""What a line of the log carries out of its payload, and no more."""

from src.modules.audit_logs.application.dtos.audit_log_dto import SignedAuditLog
from src.modules.audit_logs.domain.entities.audit_log import AuditAction, AuditLog
from src.modules.audit_logs.presentation.api.mappers.audit_log_mapper import (
    to_audit_log_entry_response,
)


def read(payload: dict[str, object] | None):
    log = AuditLog(
        action=AuditAction.API_KEY_UPDATE,
        actor_id=1,
        target_user_id=2,
        old_value="CI",
        new_value="CI waat-tools",
        payload=payload,
        id=1,
    )
    return to_audit_log_entry_response(SignedAuditLog(log, None, None))


def test_a_line_names_the_field_that_moved() -> None:
    assert read({"field": "name", "api_key": "usg_ab12"}).field == "name"


def test_a_line_that_names_no_field_says_none() -> None:
    assert read({"api_key": "usg_ab12"}).field is None
    assert read(None).field is None


def test_the_rest_of_the_bookkeeping_stays_out_of_the_response() -> None:
    response = read({"field": "name", "api_key": "usg_ab12"}).model_dump()

    assert "api_key" not in response
