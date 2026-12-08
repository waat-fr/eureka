"""An automation gets its own key, bound to the one use case it reports runs of.

The key carries `usages:write` and nothing else, writes for its case alone —
and for one of its targets, when it is minted for one — so a script handed it
cannot log runs anywhere else, and the log says which automation sent what.

The manager who mints it owns it: they answer for the automation, as for any
key. The line it writes is in the case's journal.
"""

from src.modules.api_keys.application.dtos.api_key_dto import MintedApiKey
from src.modules.api_keys.domain.entities.api_key import ApiKey, ApiKeyScope
from src.modules.api_keys.domain.repositories.api_key_repository import ApiKeyRepository
from src.modules.api_keys.domain.services import key_material
from src.modules.audit_logs.domain.entities.audit_log import AuditAction, AuditLog
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.usages.application.dtos.usage_dtos import MintUsageCaseKeyCommand
from src.modules.usages.application.services.case_access import found, manager
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.ports.usage_case_labels import UsageCaseLabel
from src.shared.utils import clock


class MintUsageCaseKeyUseCase:
    def __init__(
        self,
        cases: UsageCaseRepository,
        keys: ApiKeyRepository,
        users: UserRepository,
        audit_logs: AuditLogRepository,
    ) -> None:
        self._cases = cases
        self._keys = keys
        self._users = users
        self._audit_logs = audit_logs

    async def execute(self, command: MintUsageCaseKeyCommand) -> MintedApiKey:
        owner = await manager(self._users, command.actor_id)
        case = await found(self._cases, command.code)
        assert case.id is not None and owner.id is not None
        target_name = (
            None
            if not (command.target_name or "").strip()
            else case.target_named(command.target_name or "")
        )

        public_id, secret, token = key_material.generate()
        key = await self._keys.add(
            ApiKey(
                id=None,
                name=command.name,
                public_id=public_id,
                secret_hash=key_material.hash_secret(secret),
                owner_id=owner.id,
                created_by=owner.id,
                scopes=[ApiKeyScope.USAGES_WRITE],
                expires_at=(
                    None
                    if command.expires_on is None
                    else clock.closes(command.expires_on)
                ),
                usage_case_id=case.id,
                target_name=target_name,
            )
        )
        await self._audit_logs.add(
            AuditLog(
                action=AuditAction.API_KEY_CREATE,
                actor_id=owner.id,
                target_user_id=owner.id,
                new_value=key_material.masked(public_id),
                payload={
                    "name": key.name,
                    "scopes": [ApiKeyScope.USAGES_WRITE.value],
                    "code": case.code,
                    **({"target_name": target_name} if target_name else {}),
                },
                usage_case_id=case.id,
            )
        )
        return MintedApiKey(
            key=key,
            token=token,
            people={owner.id: owner},
            cases={case.id: UsageCaseLabel(code=case.code, name=case.name)},
        )
