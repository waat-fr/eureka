"""The use cases of the module, on in-memory repositories."""

from datetime import date

import pytest

from src.modules.audit_logs.domain.entities.audit_log import AuditAction
from src.modules.usages.application.dtos.usage_dtos import (
    ChangeUsageStatusCommand,
    DeclareUsageTimeCommand,
    FileUsageCaseCommand,
    Reader,
    RecordUsageExecutionCommand,
    TargetsReplacement,
    UsageCasePatch,
    UsageCaseView,
)
from src.modules.usages.domain.entities.usage_case import (
    Level,
    Pole,
    UsageKind,
    UsageStatus,
)
from src.modules.usages.domain.entities.usage_execution import ExecutionSource
from src.shared.exceptions.domain_exceptions import (
    EntityNotFoundError,
    ForbiddenActionError,
    ValidationError,
)
from src.shared.utils import clock
from tests.modules.usages.application.world import (
    CHAMPION,
    ENTRY,
    GUEST,
    OTHER,
    SUPER,
    World,
    a_target,
)

YEAR = clock.today().year


async def filed(
    world: World,
    by: int = CHAMPION.id or 0,
    kind: UsageKind = UsageKind.NEED,
    champion_id: int | None = None,
) -> UsageCaseView:
    return await world.filing().execute(
        FileUsageCaseCommand(
            actor_id=by,
            kind=kind,
            pole=Pole.TERTIARY,
            entry=dict(ENTRY),
            champion_id=champion_id,
        )
    )


class TestFiling:
    async def test_a_champion_files_for_themselves(self) -> None:
        world = World()
        view = await filed(world, champion_id=OTHER.id)
        assert view.case.champion_id == CHAMPION.id
        assert view.case.code == f"CU-{YEAR}-001"
        assert view.case.owner == "Champion Tertiaire"

    async def test_a_manager_may_file_for_a_champion(self) -> None:
        world = World()
        view = await filed(world, by=SUPER.id or 0, champion_id=OTHER.id)
        assert view.case.champion_id == OTHER.id
        assert view.case.created_by_id == SUPER.id

    async def test_codes_follow_each_other_within_a_year(self) -> None:
        world = World()
        await filed(world)
        second = await filed(world, kind=UsageKind.IN_PLACE)
        assert second.case.code == f"CU-{YEAR}-002"
        assert second.case.status is UsageStatus.REPORTED

    async def test_a_guest_files_nothing(self) -> None:
        with pytest.raises(ForbiddenActionError):
            await filed(World(), by=GUEST.id or 0)

    async def test_filing_writes_a_line_in_the_case_journal(self) -> None:
        world = World()
        view = await filed(world)
        assert [(log.action, log.usage_case_id) for log in world.audit.logs] == [
            (AuditAction.USAGE_CREATE, view.case.id)
        ]


class TestReading:
    async def test_a_champion_lists_only_their_cases(self) -> None:
        world = World()
        mine = await filed(world)
        await filed(world, by=OTHER.id or 0)
        listed = await world.listing().execute(Reader(CHAMPION.id or 0))
        assert [v.case.code for v in listed] == [mine.case.code]

    async def test_a_manager_lists_every_case(self) -> None:
        world = World()
        await filed(world)
        await filed(world, by=OTHER.id or 0)
        assert len(await world.listing().execute(Reader(SUPER.id or 0))) == 2

    async def test_a_key_reads_every_case(self) -> None:
        world = World()
        await filed(world, by=OTHER.id or 0)
        reader = Reader(CHAMPION.id or 0, is_machine=True)
        assert len(await world.listing().execute(reader)) == 1

    async def test_another_champions_case_reads_as_missing(self) -> None:
        world = World()
        view = await filed(world, by=OTHER.id or 0)
        with pytest.raises(EntityNotFoundError):
            await world.reading().execute(view.case.code, Reader(CHAMPION.id or 0))


class TestQualifying:
    async def test_a_manager_changes_the_fields_sent_and_only_those(self) -> None:
        world = World()
        code = (await filed(world)).case.code
        view = await world.updating().execute(
            SUPER.id or 0,
            code,
            UsageCasePatch(
                given=frozenset({"level", "qualification"}),
                level=Level.N1,
                qualification={"reason": "Gain au-dessus du seuil"},
                name="ignored",
            ),
        )
        assert view.case.level is Level.N1
        assert view.case.qualification == {"reason": "Gain au-dessus du seuil"}
        assert view.case.name != "ignored"
        fields = [log.payload["field"] for log in world.audit.logs[1:]]  # type: ignore[index]
        assert fields == ["level", "qualification"]

    async def test_a_champion_does_not_qualify(self) -> None:
        world = World()
        code = (await filed(world)).case.code
        with pytest.raises(ForbiddenActionError):
            await world.updating().execute(
                CHAMPION.id or 0, code, UsageCasePatch(given=frozenset({"name"}))
            )

    async def test_a_possible_duplicate_is_named_by_its_code(self) -> None:
        world = World()
        first = (await filed(world)).case.code
        second = (await filed(world)).case.code
        view = await world.updating().execute(
            SUPER.id or 0,
            second,
            UsageCasePatch(
                given=frozenset({"possible_duplicate_of"}),
                possible_duplicate_of=first,
            ),
        )
        assert view.possible_duplicate_of == first


class TestMoving:
    async def test_a_merge_adds_interest_to_the_case_it_folds_into(self) -> None:
        world = World()
        into = (await filed(world)).case.code
        merged = (await filed(world)).case.code
        view = await world.moving().execute(
            ChangeUsageStatusCommand(
                actor_id=SUPER.id or 0,
                code=merged,
                status=UsageStatus.MERGED,
                reason="Même besoin",
                merged_into=into,
            )
        )
        assert view.merged_into == into
        target = await world.cases.get_by_code(into)
        assert target is not None and target.interested == 1
        log = world.audit.logs[-1]
        assert (log.action, log.old_value, log.new_value) == (
            AuditAction.USAGE_STATUS_CHANGE,
            "need",
            "merged",
        )

    async def test_the_history_keeps_who_moved_it(self) -> None:
        world = World()
        code = (await filed(world)).case.code
        view = await world.moving().execute(
            ChangeUsageStatusCommand(
                actor_id=SUPER.id or 0,
                code=code,
                status=UsageStatus.TESTING,
                reason="Critère écrit",
            )
        )
        line = view.case.history[-1]
        assert view.person(line.by_id) is SUPER


class TestTargetsAndTime:
    async def test_targets_are_replaced_as_a_whole(self) -> None:
        world = World()
        code = (await filed(world)).case.code
        await world.targeting().execute(
            TargetsReplacement(SUPER.id or 0, code, [a_target("A"), a_target("B")])
        )
        view = await world.targeting().execute(
            TargetsReplacement(SUPER.id or 0, code, [a_target("C")])
        )
        assert [t.name for t in view.case.targets] == ["C"]

    async def test_a_champion_declares_time_on_their_case(self) -> None:
        world = World()
        code = (await filed(world)).case.code
        for hours in (2, 3.5):
            await world.declaring().execute(
                DeclareUsageTimeCommand(CHAMPION.id or 0, code, date(2027, 3, 1), hours)
            )
        view = await world.reading().execute(code, Reader(SUPER.id or 0))
        assert view.time_spent_by_month == {"2027-03": 3.5}
        last = world.audit.logs[-1]
        assert (last.old_value, last.new_value) == ("2", "3.5")
        assert (last.payload or {})["field"] == "2027-03"

    async def test_a_champion_declares_nothing_on_another_ones_case(self) -> None:
        world = World()
        code = (await filed(world, by=OTHER.id or 0)).case.code
        with pytest.raises(EntityNotFoundError):
            await world.declaring().execute(
                DeclareUsageTimeCommand(CHAMPION.id or 0, code, date(2027, 3, 1), 1)
            )

    async def test_time_is_listed_with_who_spent_it(self) -> None:
        world = World()
        code = (await filed(world)).case.code
        await world.declaring().execute(
            DeclareUsageTimeCommand(SUPER.id or 0, code, date(2027, 3, 1), 4)
        )
        lines = await world.time_listing().execute(code, Reader(CHAMPION.id or 0))
        assert [(line.user, line.hours) for line in lines] == [(SUPER, 4)]


class TestExecutions:
    async def test_a_key_logs_runs_and_the_month_adds_them_up(self) -> None:
        world = World()
        code = (await filed(world)).case.code
        for count in (2, 3):
            recorded = await world.recording().execute(
                RecordUsageExecutionCommand(
                    actor_id=CHAMPION.id or 0,
                    code=code,
                    source=ExecutionSource.API_KEY,
                    count=count,
                    occurred_on=date(2027, 3, 4),
                    api_key_id=7,
                )
            )
        assert recorded.month_total == 5
        view = await world.reading().execute(code, Reader(SUPER.id or 0))
        assert view.executions_by_month == {"2027-03": 5}
        assert world.audit.logs[-1].action is AuditAction.USAGE_CREATE

    async def test_a_champion_does_not_log_runs_by_hand(self) -> None:
        world = World()
        code = (await filed(world)).case.code
        with pytest.raises(ForbiddenActionError):
            await world.recording().execute(
                RecordUsageExecutionCommand(
                    CHAMPION.id or 0, code, ExecutionSource.HUMAN
                )
            )

    async def test_a_run_names_one_of_the_case_targets(self) -> None:
        world = World()
        code = (await filed(world)).case.code
        with pytest.raises(ValidationError):
            await world.recording().execute(
                RecordUsageExecutionCommand(
                    SUPER.id or 0, code, ExecutionSource.HUMAN, target_name="Inconnus"
                )
            )


class TestJournalAndFigures:
    async def test_a_case_journal_holds_its_own_lines_only(self) -> None:
        world = World()
        code = (await filed(world)).case.code
        await filed(world)
        page = await world.journal().execute(code, Reader(SUPER.id or 0), 50, 0)
        assert page.total == 1

    async def test_figures_count_the_deployed_cases_by_pole(self) -> None:
        world = World()
        code = (await filed(world, kind=UsageKind.IN_PLACE)).case.code
        await world.targeting().execute(
            TargetsReplacement(SUPER.id or 0, code, [a_target()])
        )
        await world.moving().execute(
            ChangeUsageStatusCommand(SUPER.id or 0, code, UsageStatus.KEPT, "N0")
        )
        figures = await world.figures().execute(date(2027, 3, 1))
        assert figures.deployed_by_pole[Pole.TERTIARY] == 1
        assert figures.hours_given_back == pytest.approx(11.475)
        assert figures.gains[0].measured is False
