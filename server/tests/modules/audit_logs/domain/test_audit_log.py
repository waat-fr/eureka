"""Traceability of the actions that matter."""

from datetime import datetime

from src.modules.audit_logs.domain.entities.audit_log import AuditAction, AuditLog


def test_a_gesture_on_somebody_else_is_visible_in_the_trace() -> None:
    log = AuditLog(
        action=AuditAction.USER_ROLE_CHANGE,
        actor_id=1,
        target_user_id=2,
        old_value="TEAMMATE",
        new_value="MANAGER",
    )

    assert log.is_on_behalf_of_someone_else is True


def test_a_gesture_on_oneself_is_not_flagged() -> None:
    log = AuditLog(action=AuditAction.USER_CREATE, actor_id=1, target_user_id=1)

    assert log.is_on_behalf_of_someone_else is False


def test_a_gesture_naming_nobody_is_not_flagged() -> None:
    log = AuditLog(action=AuditAction.API_KEY_CREATE, actor_id=1)

    assert log.is_on_behalf_of_someone_else is False


def test_a_line_keeps_the_moment_it_is_given() -> None:
    log = AuditLog(
        action=AuditAction.USER_DEACTIVATE, actor_id=2, at=datetime(2026, 10, 3)
    )

    assert log.at == datetime(2026, 10, 3)
