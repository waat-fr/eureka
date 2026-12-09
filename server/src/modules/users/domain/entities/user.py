"""A user, and the rights that come with their role."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum

from src.shared.enums.department import Department
from src.shared.enums.team import Team
from src.shared.exceptions.domain_exceptions import ValidationError

#: Below this, a fresh login is not worth a write to the database.
#:
#: The API is sessionless: a bearer token is presented on every request, and
#: the only thing it can observe is "this teammate was here". Without this
#: window, the column would measure nothing but HTTP traffic.
LOGIN_FRESHNESS = timedelta(minutes=15)


def _trimmed(value: str | None) -> str | None:
    """« », «   » and « nothing » all say the same: nothing is known."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class Role(StrEnum):
    """What a user is allowed to do, from the door to the platform.

    The order is a fact the whole application reads: nobody hands out a role
    above their own, and a role is only ever changed by someone who holds at
    least as much. Declaring them from the least to the most empowered is
    therefore what makes `RANK` below say the truth.
    """

    #: Whoever has just signed in and nothing more. The whole company comes
    #: through the same Entra tenant, so this is what being recognised at the
    #: door gets one: a role that opens nothing but one's own account, until
    #: somebody says who they are.
    GUEST = "GUEST"
    TEAMMATE = "TEAMMATE"
    MANAGER = "MANAGER"
    #: A manager, plus the platform itself: the administration screen, and the
    #: one role a manager cannot hand out.
    ADMIN = "ADMIN"


#: Where each role stands on the ladder. Written from `Role` rather than by
#: hand, so a role added between two others cannot be forgotten here.
RANK: dict[Role, int] = {Role(role): position for position, role in enumerate(Role)}


@dataclass
class User:
    """A team member, provisioned from Microsoft Entra ID."""

    id: int | None
    entra_oid: str
    email: str
    display_name: str
    #: A guest until somebody says otherwise: what is true of an account
    #: nobody has declared, not a placeholder standing in for an answer.
    role: Role = Role.GUEST
    is_active: bool = field(default=True)
    last_login_at: datetime | None = None
    #: Civil name, told apart from the display name Entra provides: « L. Chen »
    #: identifies an account, it does not tell who one is talking to.
    first_name: str | None = None
    last_name: str | None = None
    #: The department this teammate belongs to.
    department: Department | None = None
    #: The team inside that department, for a department cut into teams.
    #: Nothing otherwise: most have not said how they are divided, if at all.
    team: Team | None = None

    def __post_init__(self) -> None:
        self.email = self.email.strip().lower()
        self.first_name = _trimmed(self.first_name)
        self.last_name = _trimmed(self.last_name)

    def set_identity(
        self,
        first_name: str | None,
        last_name: str | None,
        department: Department | None,
        team: Team | None,
    ) -> None:
        """Gives away who this teammate is, and where they work.

        The four go together: the sheet is written as a whole, and a field
        left out is a field one has decided to empty.

        A team is only ever read under its department: one outside it would
        put somebody in two places at once, and is refused before anything
        is written.
        """
        if team is not None and team.department is not department:
            raise ValidationError("The team does not belong to this department.")
        self.first_name = _trimmed(first_name)
        self.last_name = _trimmed(last_name)
        self.department = department
        self.team = team

    @property
    def label(self) -> str:
        """The name one reads, everywhere the application names this teammate.

        « Prénom Nom » as soon as anyone has said who is behind the account.
        Entra only ever names the account — « L. Chen » identifies a mailbox,
        it does not say who one is talking to — so it stands in and no more.
        """
        civil = " ".join(part for part in (self.first_name, self.last_name) if part)
        return civil or self.display_name

    @property
    def is_manager(self) -> bool:
        """Whether this account reaches as far as a manager does.

        An admin does: the ladder is one axis, and a role above manager holds
        everything a manager holds. Reading it as « the role is MANAGER »
        would mean every screen listing both, and one of them forgetting to.
        """
        return self.holds(Role.MANAGER)

    @property
    def is_admin(self) -> bool:
        return self.role is Role.ADMIN

    def holds(self, role: Role) -> bool:
        """Whether this account stands at `role` on the ladder, or above."""
        return RANK[self.role] >= RANK[role]

    def can_write(self) -> bool:
        """Whether this account may enter anything at all.

        A guest writes nothing into the application. The rule is one line here so that every use case that writes asks the
        same question, and the day a role is added nobody has to remember
        which side of it it falls on.
        """
        return self.is_active and not self.is_guest

    def can_administrate(self) -> bool:
        """Only an admin opens the administration of the platform."""
        return self.is_active and self.is_admin

    @property
    def is_guest(self) -> bool:
        """Whether this account only ever comes to ask for something.

        It is the one thing the door reads: every screen of the application is
        closed to a guest, their own account aside.
        """
        return self.role is Role.GUEST

    def can_manage_teammates(self) -> bool:
        """Managing teammates is reserved for managers."""
        return self.is_active and self.is_manager

    def can_change_role_of(self, target: "User", role: Role) -> bool:
        """Tells whether this user may move `target` to `role`.

        Two bounds, read the same way: nobody hands out a role above their
        own, and nobody moves someone who stands above them. A manager
        therefore promotes up to manager and leaves an admin alone — being
        able to demote the one who could undo it is the same door read
        backwards.

        Nobody changes their own role either, for the reason nobody
        deactivates themselves: an admin demoting themselves would leave the
        platform short of an administrator, with no way back in from inside.
        """
        if not self.can_manage_teammates() or target.id == self.id:
            return False
        return self.holds(role) and self.holds(target.role)

    def can_deactivate(self, target: "User") -> bool:
        """Tells whether this manager may cut `target` off.

        Nobody deactivates themselves: the account would be turned away at the
        door on the very next request, and no one could reopen it from inside.
        """
        return self.can_manage_teammates() and target.id != self.id

    def record_login(
        self, at: datetime, freshness: timedelta = LOGIN_FRESHNESS
    ) -> bool:
        """Stamps this teammate's visit. Tells whether it is worth persisting.

        The stamp never moves backwards: two concurrent requests may arrive out
        of order, and the last known login stays the most recent one.
        """
        previous = self.last_login_at
        if previous is not None and at - previous < freshness:
            return False
        self.last_login_at = at
        return True
