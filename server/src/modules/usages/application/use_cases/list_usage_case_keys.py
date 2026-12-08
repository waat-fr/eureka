"""The keys bound to one use case: which automations report its runs."""

from src.modules.api_keys.application.dtos.api_key_dto import ApiKeyListing
from src.modules.api_keys.domain.repositories.api_key_repository import ApiKeyRepository
from src.modules.usages.application.services.case_access import found, manager
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.ports.usage_case_labels import UsageCaseLabel


class ListUsageCaseKeysUseCase:
    def __init__(
        self,
        cases: UsageCaseRepository,
        keys: ApiKeyRepository,
        users: UserRepository,
    ) -> None:
        self._cases = cases
        self._keys = keys
        self._users = users

    async def execute(self, actor_id: int, code: str) -> ApiKeyListing:
        """Revoked keys included: a cut key still says who sent the old runs."""
        await manager(self._users, actor_id)
        case = await found(self._cases, code)
        assert case.id is not None
        people = {
            user.id: user
            for user in await self._users.list_all(include_inactive=True)
            if user.id is not None
        }
        return ApiKeyListing(
            keys=await self._keys.list_for_usage_case(case.id),
            people=people,
            cases={case.id: UsageCaseLabel(code=case.code, name=case.name)},
        )
