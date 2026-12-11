"""The rules a use case holds, whoever moves it."""

from datetime import UTC, datetime

import pytest

from src.modules.usages.domain.entities.usage_case import (
    Confidence,
    Period,
    Pole,
    UsageCase,
    UsageKind,
    UsageStatus,
    UsageTarget,
    case_code,
    name_from,
)
from src.shared.exceptions.domain_exceptions import ConflictError, ValidationError

AT = datetime(2027, 3, 9, 9, 0, tzinfo=UTC)


def a_case(kind: UsageKind = UsageKind.NEED, code: str = "CU-2027-001") -> UsageCase:
    return UsageCase.file(
        code=code,
        kind=kind,
        pole=Pole.TERTIARY,
        entry={"description": "On recopie les prix à la main. Trois heures par BPU."},
        champion_id=2,
        created_by_id=2,
        owner="Champion Tertiaire",
        at=AT,
    )


def a_target(name: str = "Chargés d'affaires") -> UsageTarget:
    return UsageTarget(
        name=name,
        people=6,
        frequency=8,
        period=Period.MONTH,
        per_person=False,
        minutes_before=180,
        minutes_after=45,
        completion_rate=0.85,
        confidence=Confidence.ESTIMATED,
        expected_frequency=10,
        expected_minutes_saved=150,
    )


class TestFiling:
    def test_a_need_starts_as_a_need(self) -> None:
        assert a_case(UsageKind.NEED).status is UsageStatus.NEED

    def test_a_case_in_place_starts_reported(self) -> None:
        assert a_case(UsageKind.IN_PLACE).status is UsageStatus.REPORTED

    def test_the_first_history_line_is_the_filing(self) -> None:
        case = a_case()
        assert [(line.status, line.by_id) for line in case.history] == [
            (UsageStatus.NEED, 2)
        ]

    def test_the_name_is_the_first_sentence_of_the_description(self) -> None:
        assert a_case().name == "On recopie les prix à la main"

    def test_a_sheet_without_description_is_refused(self) -> None:
        with pytest.raises(ValidationError):
            UsageCase.file(
                code="CU-2027-001",
                kind=UsageKind.NEED,
                pole=Pole.SUPPORT,
                entry={"description": "  "},
                champion_id=1,
                created_by_id=1,
                owner="",
            )


class TestNaming:
    def test_a_long_sentence_is_cut_on_a_word_with_an_ellipsis(self) -> None:
        name = name_from(
            "Un skill pré-remplit le bordereau de prix unitaires à partir de la "
            "grille tarifaire de l'agence"
        )
        assert len(name) <= 60
        assert name.endswith("…")
        assert not name.removesuffix("…").endswith(" ")

    def test_a_dot_inside_a_word_does_not_end_the_sentence(self) -> None:
        assert (
            name_from("Lire v1.2 des photos. Puis classer.") == "Lire v1.2 des photos"
        )

    def test_the_code_carries_the_year_and_three_digits(self) -> None:
        assert case_code(2027, 3) == "CU-2027-003"


class TestStatusChange:
    def test_a_change_may_go_without_a_reason(self) -> None:
        case = a_case()
        case.change_status(UsageStatus.TESTING, "  ", by_id=1, at=AT)
        assert case.status is UsageStatus.TESTING
        assert case.history[-1].reason == ""

    def test_a_change_writes_a_line_and_hands_back_the_old_status(self) -> None:
        case = a_case()
        previous = case.change_status(UsageStatus.TESTING, "Critère écrit", 1, AT)
        assert previous is UsageStatus.NEED
        assert case.history[-1].reason == "Critère écrit"
        assert case.last_change is case.history[-1]

    def test_moving_to_the_same_status_is_refused(self) -> None:
        with pytest.raises(ConflictError):
            a_case().change_status(UsageStatus.NEED, "Encore", 1, AT)

    def test_a_merge_names_the_case_it_folds_into(self) -> None:
        with pytest.raises(ValidationError):
            a_case().change_status(UsageStatus.MERGED, "Même besoin", 1, AT)

    def test_a_case_cannot_merge_into_itself(self) -> None:
        case = a_case()
        case.id = 4
        with pytest.raises(ValidationError):
            case.change_status(UsageStatus.MERGED, "Même", 1, AT, merged_into=case)

    def test_a_merge_adds_one_to_the_interest_of_the_target(self) -> None:
        case, into = a_case(), a_case(code="CU-2027-002")
        case.id, into.id = 1, 2
        case.change_status(UsageStatus.MERGED, "Même besoin", 1, AT, merged_into=into)
        assert into.interested == 1
        assert case.merged_into_id == 2

    def test_only_a_merge_names_another_case(self) -> None:
        case, other = a_case(), a_case(code="CU-2027-002")
        case.id, other.id = 1, 2
        with pytest.raises(ValidationError):
            case.change_status(UsageStatus.KEPT, "Ok", 1, AT, merged_into=other)


class TestVisibility:
    def test_a_manager_sees_every_case(self) -> None:
        assert a_case().is_visible_to(99, is_manager=True)

    def test_a_champion_sees_their_own(self) -> None:
        assert a_case().is_visible_to(2, is_manager=False)

    def test_a_champion_does_not_see_another_ones(self) -> None:
        assert not a_case().is_visible_to(3, is_manager=False)


class TestTargets:
    def test_two_targets_cannot_share_a_name(self) -> None:
        with pytest.raises(ValidationError):
            a_case().replace_targets([a_target("ADV"), a_target("adv")])

    def test_a_completion_rate_above_one_is_refused(self) -> None:
        with pytest.raises(ValidationError):
            UsageTarget(
                name="ADV",
                people=1,
                frequency=1,
                period=Period.DAY,
                per_person=True,
                minutes_before=10,
                minutes_after=5,
                completion_rate=1.2,
                confidence=Confidence.MEASURED,
                expected_frequency=1,
                expected_minutes_saved=5,
            )
