"""What the tools say, on a world of in-memory repositories.

A tool answers the person who asked, not a parser: these tests read the
sentence.
"""

from collections.abc import Iterator
from contextlib import AbstractContextManager

import pytest
from fastapi import FastAPI

from mcp.server.mcpserver.exceptions import ToolError
from src.mcp.door import Machine, standing
from src.mcp.server import ToolServer
from src.mcp.tools.cases import find_usage_case, usage_case_brief
from src.mcp.tools.executions import record_execution
from src.mcp.tools.figures import usage_figures
from src.mcp.tools.sheets import submit_usage_sheet
from src.mcp.wiring import Wiring
from src.modules.api_keys.application.use_cases.authenticate_api_key import (
    MachineCaller,
)
from src.modules.api_keys.domain.entities.api_key import ApiKey, ApiKeyScope
from src.modules.usages.application.dtos.usage_dtos import (
    ChangeUsageStatusCommand,
    FileUsageCaseCommand,
    TargetsReplacement,
)
from src.modules.usages.domain.entities.usage_case import Pole, UsageKind, UsageStatus
from src.modules.usages.presentation import dependencies as wiring
from src.modules.users.domain.entities.user import User
from src.shared.utils import clock
from tests.modules.usages.application.world import (
    CHAMPION,
    ENTRY,
    GUEST,
    SUPER,
    World,
    a_target,
)


class NoCommitSession:
    async def commit(self) -> None: ...


def a_key(*scopes: ApiKeyScope) -> ApiKey:
    return ApiKey(
        id=9,
        name="Claude Code",
        public_id="abcdefghijkl",
        secret_hash="x",
        owner_id=1,
        created_by=3,
        scopes=list(scopes or [ApiKeyScope.ALL_READ, ApiKeyScope.ALL_WRITE]),
    )


@pytest.fixture
def world() -> Iterator[World]:
    yield World()


def at_the_door(
    world: World, owner: User = CHAMPION, key: ApiKey | None = None
) -> AbstractContextManager[None]:
    app = FastAPI()
    ToolServer().attach(app)
    providers = {
        wiring.get_list_usage_cases_use_case: world.listing,
        wiring.get_usage_case_use_case: world.reading,
        wiring.get_file_usage_case_use_case: world.filing,
        wiring.get_record_usage_execution_use_case: world.recording,
        wiring.get_usage_figures_use_case: world.figures,
    }
    for provider, build in providers.items():
        app.dependency_overrides[provider] = build
    return standing(
        Machine(
            caller=MachineCaller(key=key or a_key(), owner=owner),
            wiring=Wiring(
                session=NoCommitSession(),  # type: ignore[arg-type]
                overrides=app.dependency_overrides,
            ),
        )
    )


async def a_kept_case(world: World) -> str:
    view = await world.filing().execute(
        FileUsageCaseCommand(
            actor_id=CHAMPION.id or 0,
            kind=UsageKind.IN_PLACE,
            pole=Pole.TERTIARY,
            entry=dict(ENTRY),
            name="Pré-remplissage de BPU",
        )
    )
    code = view.case.code
    await world.targeting().execute(
        TargetsReplacement(SUPER.id or 0, code, [a_target()])
    )
    await world.moving().execute(
        ChangeUsageStatusCommand(SUPER.id or 0, code, UsageStatus.KEPT, "N0 gardé")
    )
    return code


class TestFinding:
    async def test_a_case_is_found_by_a_part_of_its_name_accents_aside(
        self, world: World
    ) -> None:
        code = await a_kept_case(world)
        with at_the_door(world):
            said = await find_usage_case("pre-rempl")
        assert (
            said
            == f"{code} — Pré-remplissage de BPU (gardé, pôle tertiaire, niveau non fixé)"
        )

    async def test_nothing_found_is_said(self, world: World) -> None:
        with at_the_door(world):
            said = await find_usage_case("disjoncteur")
        assert said.startswith("Aucun cas d'usage ne correspond")


class TestBrief:
    async def test_the_brief_says_the_case_in_sentences(self, world: World) -> None:
        code = await a_kept_case(world)
        with at_the_door(world):
            said = await usage_case_brief(code)
        assert "Champion : Champion Tertiaire." in said
        assert "Cibles : Chargés d'affaires (6 personnes)." in said
        assert "aucune exécution consignée" in said
        assert "Temps passé à le construire et le faire vivre : aucune heure." in said
        assert "Dernier changement : gardé le" in said
        assert "par Super Champion, « N0 gardé »." in said

    async def test_an_unknown_code_is_refused_in_words(self, world: World) -> None:
        with at_the_door(world), pytest.raises(ToolError, match="find_usage_case"):
            await usage_case_brief("CU-1999-001")


class TestFigures:
    async def test_the_month_says_hours_poles_and_tests(self, world: World) -> None:
        await a_kept_case(world)
        with at_the_door(world):
            said = await usage_figures()
        assert "ont rendu 11,5 heures" in said
        assert "(estimé)" in said
        assert "Cas déployés par pôle : tertiaire 1 ; aucun ailleurs." in said
        assert said.endswith("Aucun cas en test.")

    async def test_a_month_that_does_not_read_is_refused(self, world: World) -> None:
        with at_the_door(world), pytest.raises(ToolError, match="AAAA-MM"):
            await usage_figures("mars")


class TestRecording:
    async def test_runs_are_logged_as_the_key_owner_and_named(
        self, world: World
    ) -> None:
        code = await a_kept_case(world)
        with at_the_door(world):
            said = await record_execution(code, count=3)
        assert said.startswith(f"3 exécutions sur {code} le ")
        run = world.executions.executions[0]
        assert (run.recorded_by_id, run.api_key_id) == (CHAMPION.id, 9)
        with at_the_door(world):
            brief = await usage_case_brief(code)
        assert "3 exécutions consignées" in brief
        assert run.occurred_on == clock.today()

    async def test_an_unknown_target_is_refused_in_words(self, world: World) -> None:
        code = await a_kept_case(world)
        with at_the_door(world), pytest.raises(ToolError, match="usage_case_brief"):
            await record_execution(code, target_name="Inconnus")


class TestSubmitting:
    async def test_a_sheet_is_filed_for_the_key_owner(self, world: World) -> None:
        with at_the_door(world):
            said = await submit_usage_sheet(
                kind="besoin",
                pole="copropriété",
                description="On recopie nos prix dans chaque BPU. Trois heures.",
                frequency=3,
                duration=3,
                who=1,
                sensitive_data="oui",
            )
        assert said.startswith(f"Fiche déposée : CU-{clock.today().year}-001")
        assert "statut besoin" in said
        listed = await world.cases.list_all()
        assert listed[0].champion_id == CHAMPION.id

    async def test_a_guest_owner_files_nothing(self, world: World) -> None:
        with at_the_door(world, owner=GUEST), pytest.raises(ToolError):
            await submit_usage_sheet(
                kind="besoin",
                pole="support",
                description="Trier les tickets.",
                frequency=1,
                duration=1,
                who=1,
                sensitive_data="non",
            )

    async def test_an_unknown_pole_is_refused_with_the_ones_that_exist(
        self, world: World
    ) -> None:
        with at_the_door(world), pytest.raises(ToolError, match="bailleurs"):
            await submit_usage_sheet(
                kind="besoin",
                pole="marketing",
                description="x",
                frequency=1,
                duration=1,
                who=1,
                sensitive_data="non",
            )


def a_bound_key(case_id: int, target: str | None = None) -> ApiKey:
    return ApiKey(
        id=11,
        name="Skill BPU",
        public_id="bcdefghijklm",
        secret_hash="x",
        owner_id=1,
        created_by=3,
        scopes=[ApiKeyScope.USAGES_WRITE],
        usage_case_id=case_id,
        target_name=target,
    )


class TestBoundKeys:
    async def test_a_bound_key_logs_runs_of_its_case(self, world: World) -> None:
        code = await a_kept_case(world)
        case = await world.cases.get_by_code(code)
        assert case is not None and case.id is not None
        with at_the_door(world, key=a_bound_key(case.id)):
            said = await record_execution(code)
        assert said.startswith("Une exécution sur")

    async def test_a_bound_key_is_refused_out_loud_elsewhere(
        self, world: World
    ) -> None:
        code = await a_kept_case(world)
        other = await a_kept_case(world)
        case = await world.cases.get_by_code(code)
        assert case is not None and case.id is not None
        with (
            at_the_door(world, key=a_bound_key(case.id)),
            pytest.raises(ToolError, match="réservée à un autre cas"),
        ):
            await record_execution(other)

    async def test_a_key_bound_to_a_target_refuses_another(self, world: World) -> None:
        code = await a_kept_case(world)
        case = await world.cases.get_by_code(code)
        assert case is not None and case.id is not None
        key = a_bound_key(case.id, target="Chargés d'affaires")
        with (
            at_the_door(world, key=key),
            pytest.raises(ToolError, match="Chargés d'affaires"),
        ):
            await record_execution(code, target_name="ADV")

    async def test_a_bound_key_files_no_sheet(self, world: World) -> None:
        with (
            at_the_door(world, key=a_bound_key(1)),
            pytest.raises(ToolError, match="ne dépose pas de fiche"),
        ):
            await submit_usage_sheet(
                kind="besoin",
                pole="support",
                description="Trier les tickets.",
                frequency=1,
                duration=1,
                who=1,
                sensitive_data="non",
            )
