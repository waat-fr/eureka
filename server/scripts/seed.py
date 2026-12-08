"""Seeds the database with the team.

The script is idempotent: it can be replayed without creating a duplicate, and
it is the reference for who makes up the team — replayed on a database that
already knows someone, it brings their civil name and their department back in
line with what is written here.

Users are created without an Entra id. On the first sign-in, provisioning finds
them by their email and attaches their `oid`, which preserves the role handed
out here.
"""

import asyncio
import json
import logging
import pathlib
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import select

from src.core.database import AsyncSessionLocal
from src.modules.users.domain.entities.user import Role
from src.modules.users.infrastructure.database.models.user_model import UserModel
from src.shared.enums.department import Department
from src.shared.enums.team import Team

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("seed")

#: Where the reference data lives.
#:
#: The repository carries the script, never what it seeds: who works here is
#: the company's business, not the code's. The directory is ignored by git, and
#: the file is optional — when it is not there, nothing is seeded.
DATA = pathlib.Path(__file__).parent / "data"
TEAM_FILE = DATA / "team.json"


@dataclass(frozen=True)
class Teammate:
    """One line of the team reference list."""

    email: str
    first_name: str
    last_name: str
    role: Role = Role.TEAMMATE
    #: The whole team works in the information systems department today. The
    #: field stays per person: the day someone sits elsewhere, only their line
    #: changes.
    department: Department = Department.INFORMATION_SYSTEMS
    #: The team inside that department, for a department cut into teams.
    team: Team | None = None
    #: Addresses this person was handed before: an account is found by its
    #: email, so a typo corrected in the list alone would create a second
    #: account beside the first rather than putting it right.
    previous_emails: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        # Said while reading the file rather than left to the database, which
        # would take the line without a word: the screen alone refuses it.
        if self.team is not None and self.team.department is not self.department:
            raise ValueError(
                f"{self.email} : l'équipe {self.team.value} n'est pas dans "
                f"le département {self.department.value}."
            )


def read_data(path: pathlib.Path, what: str) -> Any:
    """Reads one data file, or says plainly that it is not there.

    The file is optional: what is not there is simply not seeded, and the
    script stays usable on a fresh clone that carries none of it.
    """
    if not path.exists():
        logger.warning("%s est absent : rien n'est fait pour %s.", path.name, what)
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_team() -> list[Teammate]:
    """Reads the team from the data file, which the repository does not carry.

    Who works here is the company's business, not the code's: the file stays
    out of the repository, and the script says so plainly when it is missing
    rather than seeding an empty team without a word.
    """
    rows = read_data(TEAM_FILE, "l'equipe")
    if rows is None:
        return []
    return [
        Teammate(
            email=row["email"],
            first_name=row["first_name"],
            last_name=row["last_name"],
            role=Role(row.get("role", Role.TEAMMATE.value)),
            department=Department(
                row.get("department", Department.INFORMATION_SYSTEMS.value)
            ),
            team=Team(row["team"]) if row.get("team") else None,
            previous_emails=tuple(row.get("previous_emails", ())),
        )
        for row in rows
    ]


async def correct_emails(team: list[Teammate]) -> int:
    """Puts right the addresses handed out with a typo, before anything reads them."""
    corrected = 0
    async with AsyncSessionLocal() as session:
        for teammate in team:
            for wrong in teammate.previous_emails:
                right = teammate.email
                found = await session.execute(
                    select(UserModel).where(UserModel.email == wrong)
                )
                account = found.scalar_one_or_none()
                if account is None:
                    continue
                # Unless the right address already exists, in which case the
                # wrong one is a duplicate nobody should merge automatically.
                taken = await session.execute(
                    select(UserModel).where(UserModel.email == right)
                )
                if taken.scalar_one_or_none() is not None:
                    logger.warning(
                        "« %s » et « %s » coexistent : a traiter a la main.",
                        wrong,
                        right,
                    )
                    continue
                account.email = right
                corrected += 1
        await session.commit()
    return corrected


async def seed_users(team: list[Teammate]) -> tuple[int, int]:
    """Creates who is missing, and brings back in line who has drifted."""
    created = 0
    updated = 0
    async with AsyncSessionLocal() as session:
        for teammate in team:
            found = await session.execute(
                select(UserModel).where(UserModel.email == teammate.email)
            )
            account = found.scalar_one_or_none()

            if account is None:
                session.add(
                    UserModel(
                        entra_oid=None,
                        email=teammate.email,
                        # Entra will write its own on the first sign-in; until
                        # then the name read is the one given here.
                        display_name=f"{teammate.first_name} {teammate.last_name}",
                        role=teammate.role,
                        is_active=True,
                        first_name=teammate.first_name,
                        last_name=teammate.last_name,
                        department=teammate.department,
                        team=teammate.team,
                    )
                )
                created += 1
                continue

            # The role and the access are left alone: they are given out from
            # the screen, and this script has no business taking them back.
            # The team is only ever added: a list that says nothing about
            # which team someone is in does not say they have none. A team the
            # department has just left behind goes, though: it would put the
            # person in two places at once.
            kept_team = (
                account.team
                if account.team is not None
                and account.team.department is teammate.department
                else None
            )
            team = teammate.team or kept_team
            drifted = (
                account.first_name != teammate.first_name
                or account.last_name != teammate.last_name
                or account.department is not teammate.department
                or account.team is not team
            )
            if drifted:
                account.first_name = teammate.first_name
                account.last_name = teammate.last_name
                account.department = teammate.department
                account.team = team
                updated += 1

        await session.commit()
    return created, updated


async def main() -> None:
    team = load_team()
    corrected = await correct_emails(team)
    created, updated = await seed_users(team)

    logger.info("Adresses corrigees          : %s", corrected)
    logger.info("Collaborateurs crees        : %s", created)
    logger.info("Collaborateurs mis a jour   : %s", updated)
    logger.info("Seed termine (%s).", date.today())


if __name__ == "__main__":
    asyncio.run(main())
