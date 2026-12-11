"""How the register says a thing in French: a figure, a day, a status, a pole.

A model handed `12.0`, a date and `testing` writes the sentence itself, and
writes it wrong about as often as not: « 12.0 heures », « 2027-03-09 », « en
testing ». What a tool hands over is already the sentence.

The vocabulary is a second copy of what the screens read in
`client/src/lib/usages/model.ts`, and the price of a second interface: each
says the domain's words in the language its reader speaks.
"""

from collections.abc import Mapping
from datetime import date
from enum import StrEnum
from typing import TypeVar

from mcp.server.mcpserver.exceptions import ToolError
from src.modules.usages.domain.entities.usage_case import Pole, UsageKind, UsageStatus

E = TypeVar("E", bound=StrEnum)

STATUSES = {
    UsageStatus.NEED: "besoin",
    UsageStatus.REPORTED: "signalé",
    UsageStatus.QUALIFYING: "en qualification",
    UsageStatus.IN_DEVELOPMENT: "en développement",
    UsageStatus.TESTING: "en test",
    UsageStatus.KEPT: "gardé",
    UsageStatus.RECOMMENDED: "recommandé",
    UsageStatus.PROJECT: "passé en projet",
    UsageStatus.ABANDONED: "abandonné",
    UsageStatus.MERGED: "fusionné",
    UsageStatus.WITHDRAWN: "retiré",
}

POLES = {
    Pole.OPERATIONS: "opérations",
    Pole.SUPPORT: "support",
    Pole.CUSTOMER_SERVICE: "service client",
    Pole.TERTIARY: "tertiaire",
    Pole.CO_OWNERSHIP: "copropriété",
    Pole.LANDLORDS: "bailleurs",
}

KINDS = {
    UsageKind.NEED: "besoin",
    UsageKind.IN_PLACE: "déjà en place",
}

MONTHS = {
    1: "janvier",
    2: "février",
    3: "mars",
    4: "avril",
    5: "mai",
    6: "juin",
    7: "juillet",
    8: "août",
    9: "septembre",
    10: "octobre",
    11: "novembre",
    12: "décembre",
}


def heard(vocabulary: Mapping[E, str], word: str, what: str) -> E:
    """The domain's word for one said in French: « tertiaire » → `TERTIARY`.

    The domain's own word is heard too — a client reading the API has it in
    hand. A word neither knows is refused with the ones that exist: a model
    told only « non » guesses another, and a model told the choices picks one.
    """
    wanted = word.strip().casefold()
    for member, said in vocabulary.items():
        if wanted in (said.casefold(), member.value.casefold()):
            return member
    raise ToolError(
        f"« {word} » n'est pas une valeur reconnue pour {what}. "
        f"Les valeurs possibles : {listed(list(vocabulary.values()))}."
    )


def number(count: float) -> str:
    """« 9 », « 1,5 », « 0,25 »: two decimals at most, trailing zeros dropped."""
    written = f"{count:.2f}".rstrip("0").rstrip(".")
    return written.replace(".", ",")


def agreeing(count: float, word: str) -> str:
    """« 1,5 heure », « 12 heures »: the plural starts at two, as in French."""
    written = number(count)
    return f"{written} {word}s" if count >= 2 else f"{written} {word}"


def hours(count: float) -> str:
    """« aucune heure », « 1,5 heure », « 12 heures »."""
    if count == 0:
        return "aucune heure"
    return agreeing(count, "heure")


def runs(count: int) -> str:
    """« aucune exécution », « une exécution », « 42 exécutions »."""
    if count == 0:
        return "aucune exécution"
    if count == 1:
        return "une exécution"
    return f"{count} exécutions"


def dated(moment: date) -> str:
    """« 09/03/2027 »."""
    return moment.strftime("%d/%m/%Y")


def month(first: date) -> str:
    """« mars 2027 »."""
    return f"{MONTHS[first.month]} {first.year}"


def listed(items: list[str]) -> str:
    """« a, b et c » — read aloud, not comma-separated to the end."""
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} et {items[-1]}"
