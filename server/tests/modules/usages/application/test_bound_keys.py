"""An automation's own key: bound to one case, maybe one target, writing nowhere else."""

from datetime import date

import pytest

from src.modules.api_keys.domain.entities.api_key import ApiKeyScope
from src.modules.audit_logs.domain.entities.audit_log import AuditAction
from src.modules.usages.application.dtos.usage_dtos import (
    FileUsageCaseCommand,
    MintUsageCaseKeyCommand,
    Reader,
    RecordUsageExecutionCommand,
    TargetsReplacement,
)
from src.modules.usages.domain.entities.usage_case import Pole, UsageKind
from src.modules.usages.domain.entities.usage_execution import (
    ExecutionSource,
    KeyBoundElsewhereError,
    KeyBoundToTargetError,
)
from src.shared.exceptions.domain_exceptions import (
    ForbiddenActionError,
    ValidationError,
)
from src.shared.utils import clock
from tests.modules.usages.application.world import (
    CHAMPION,
    ENTRY,
    SUPER,
    World,
    a_target,
)


async def a_case(world: World, *targets: str) -> str:
    view = await world.filing().execute(
        FileUsageCaseCommand(
            actor_id=CHAMPION.id or 0,
            kind=UsageKind.IN_PLACE,
            pole=Pole.TERTIARY,
            entry=dict(ENTRY),
        )
    )
    if targets:
        await world.targeting().execute(
            TargetsReplacement(
                SUPER.id or 0, view.case.code, [a_target(name) for name in targets]
            )
        )
    return view.case.code


def runs(
    code: str,
    case_id: int | None,
    target: str | None = None,
    asked: str | None = None,
) -> RecordUsageExecutionCommand:
    return RecordUsageExecutionCommand(
        actor_id=CHAMPION.id or 0,
        code=code,
        source=ExecutionSource.API_KEY,
        count=2,
        occurred_on=date(2027, 3, 4),
        target_name=asked,
        api_key_id=5,
        key_case_id=case_id,
        key_target_name=target,
    )


class TestMinting:
    async def test_a_manager_mints_a_key_bound_to_the_case(self) -> None:
        world = World()
        code = await a_case(world, "ADV", "Chargés d'affaires")
        minted = await world.minting().execute(
            MintUsageCaseKeyCommand(
                actor_id=SUPER.id or 0,
                code=code,
                name="Skill BPU",
                target_name="adv",
                expires_on=date(2027, 6, 30),
            )
        )
        key = minted.key
        assert key.scopes == [ApiKeyScope.USAGES_WRITE]
        assert key.target_name == "ADV"
        assert key.owner_id == SUPER.id
        assert key.expires_at == clock.closes(date(2027, 6, 30))
        assert minted.token.startswith("usg_")
        assert [label.code for label in minted.cases.values()] == [code]

        log = world.audit.logs[-1]
        assert log.action is AuditAction.API_KEY_CREATE
        assert log.usage_case_id == key.usage_case_id

    async def test_a_target_the_case_does_not_have_is_refused(self) -> None:
        world = World()
        code = await a_case(world, "ADV")
        with pytest.raises(ValidationError):
            await world.minting().execute(
                MintUsageCaseKeyCommand(SUPER.id or 0, code, "Skill", "Inconnus")
            )

    async def test_a_champion_mints_nothing(self) -> None:
        world = World()
        code = await a_case(world)
        with pytest.raises(ForbiddenActionError):
            await world.minting().execute(
                MintUsageCaseKeyCommand(CHAMPION.id or 0, code, "Skill")
            )

    async def test_the_case_lists_its_own_keys_only(self) -> None:
        world = World()
        code = await a_case(world)
        other = await a_case(world)
        for on in (code, other):
            await world.minting().execute(
                MintUsageCaseKeyCommand(SUPER.id or 0, on, f"Skill {on}")
            )
        listing = await world.key_listing().execute(SUPER.id or 0, code)
        assert [key.name for key in listing.keys] == [f"Skill {code}"]


class TestBoundRuns:
    async def test_a_bound_key_writes_for_its_case(self) -> None:
        world = World()
        code = await a_case(world)
        case = await world.cases.get_by_code(code)
        assert case is not None
        recorded = await world.recording().execute(runs(code, case.id))
        assert recorded.month_total == 2

    async def test_a_bound_key_is_refused_on_another_case(self) -> None:
        world = World()
        mine = await a_case(world)
        other = await a_case(world)
        case = await world.cases.get_by_code(mine)
        assert case is not None
        with pytest.raises(KeyBoundElsewhereError):
            await world.recording().execute(runs(other, case.id))

    async def test_the_key_target_is_used_when_the_call_names_none(self) -> None:
        world = World()
        code = await a_case(world, "ADV", "BE")
        case = await world.cases.get_by_code(code)
        assert case is not None
        recorded = await world.recording().execute(runs(code, case.id, "ADV"))
        assert recorded.target_name == "ADV"

    async def test_another_target_than_the_key_one_is_refused(self) -> None:
        world = World()
        code = await a_case(world, "ADV", "BE")
        case = await world.cases.get_by_code(code)
        assert case is not None
        with pytest.raises(KeyBoundToTargetError):
            await world.recording().execute(runs(code, case.id, "ADV", asked="BE"))

    async def test_a_general_key_keeps_writing_anywhere(self) -> None:
        world = World()
        code = await a_case(world)
        assert (await world.recording().execute(runs(code, None))).count == 2

    async def test_the_case_says_its_last_run(self) -> None:
        world = World()
        code = await a_case(world)
        await world.recording().execute(runs(code, None))
        view = await world.reading().execute(code, Reader(SUPER.id or 0))
        assert view.last_execution_on == date(2027, 3, 4)
