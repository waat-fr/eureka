"""A key bound to one use case: what it may carry."""

import pytest

from src.modules.api_keys.domain.entities.api_key import ApiKey, ApiKeyScope
from src.shared.exceptions.domain_exceptions import ValidationError


def a_key(
    *scopes: ApiKeyScope, case_id: int | None = 4, target: str | None = None
) -> ApiKey:
    return ApiKey(
        id=None,
        name="Skill BPU",
        public_id="abcdefghijkl",
        secret_hash="x",
        owner_id=1,
        created_by=1,
        scopes=list(scopes or [ApiKeyScope.USAGES_WRITE]),
        usage_case_id=case_id,
        target_name=target,
    )


def test_a_bound_key_carries_the_write_scope_alone() -> None:
    key = a_key(target=" ADV ")
    assert key.is_bound
    assert key.target_name == "ADV"


@pytest.mark.parametrize(
    "scopes",
    [
        (ApiKeyScope.USAGES_READ,),
        (ApiKeyScope.USAGES_WRITE, ApiKeyScope.USAGES_READ),
        (ApiKeyScope.ALL_WRITE,),
    ],
)
def test_a_bound_key_with_any_other_scope_is_refused(
    scopes: tuple[ApiKeyScope, ...],
) -> None:
    with pytest.raises(ValidationError):
        a_key(*scopes)


def test_a_target_without_a_case_is_refused() -> None:
    with pytest.raises(ValidationError):
        a_key(case_id=None, target="ADV")


def test_a_bound_key_cannot_be_widened_afterwards() -> None:
    key = a_key()
    with pytest.raises(ValidationError):
        key.set_scopes([ApiKeyScope.USAGES_WRITE, ApiKeyScope.USERS_READ])


def test_an_unbound_key_is_free_of_all_this() -> None:
    assert not a_key(ApiKeyScope.USERS_READ, case_id=None).is_bound
