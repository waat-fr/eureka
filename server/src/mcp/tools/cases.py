"""« Comment s'appelle ce cas, au juste ? » — and « où en est-il ? »

`find_usage_case` is the resolver the other tools lean on: without it a model
invents codes, and an invented code reads exactly like a real one.
`usage_case_brief` reads one case's sheet as a sentence.

A key reads every case, as `GET /usages` hands them all to a key: its power
comes from its scope, never from its owner's role.
"""

import unicodedata

from mcp.server.mcpserver.exceptions import ToolError
from src.mcp.door import answers, current_machine
from src.mcp.tools import say
from src.modules.api_keys.domain.entities.api_key import ApiKeyScope
from src.modules.usages.application.dtos.usage_dtos import Reader, UsageCaseView
from src.modules.usages.domain.entities.usage_case import UsageCase
from src.modules.usages.presentation.dependencies import (
    get_list_usage_cases_use_case,
    get_usage_case_use_case,
)
from src.shared.exceptions.domain_exceptions import EntityNotFoundError
from src.shared.utils import clock
from src.shared.utils.months import month_key

SCOPE = ApiKeyScope.USAGES_READ

#: Beyond this, the answer stops being a list and starts being a dump.
MOST = 8


def _folded(text: str) -> str:
    """Case and accents set aside: « operations » finds « Opérations »."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _reader() -> Reader:
    return Reader(user_id=current_machine().caller.actor_id, is_machine=True)


def describe(case: UsageCase) -> str:
    """One case, as a line rather than as a row."""
    level = case.level.value if case.level is not None else "niveau non fixé"
    return (
        f"{case.code} — {case.name} ({say.STATUSES[case.status]}, "
        f"pôle {say.POLES[case.pole]}, {level})"
    )


@answers(SCOPE)
async def find_usage_case(query: str) -> str:
    """Trouve des cas d'usage par une partie de leur nom ou de leur code.

    Rend les cas qui correspondent, avec leur code (« CU-2027-003 »), leur
    statut, leur pôle et leur niveau. Plusieurs correspondances sont rendues
    telles quelles : le choix revient à qui a posé la question.
    """
    wanted = _folded(query.strip())
    if not wanted:
        raise ToolError("Précisez une partie du nom ou du code d'un cas.")
    use_case = await current_machine().resolve(get_list_usage_cases_use_case)
    views = await use_case.execute(_reader())
    found = [
        view.case
        for view in views
        if wanted in _folded(view.case.name) or wanted in _folded(view.case.code)
    ]
    if not found:
        return (
            f"Aucun cas d'usage ne correspond à « {query.strip()} ». "
            "Le registre se lit dans l'écran « Cas d'usage »."
        )
    lines = [describe(case) for case in found[:MOST]]
    if len(found) > MOST:
        lines.append(f"… et {len(found) - MOST} autres qui correspondent aussi.")
    return "\n".join(lines)


@answers(SCOPE)
async def usage_case_brief(code: str) -> str:
    """La fiche d'un cas d'usage, désigné par son code (« CU-2027-003 »).

    Statut, niveau, pôle, champion, qui le maintient, ses cibles, les
    exécutions du mois, le temps passé et le dernier changement de statut.
    `find_usage_case` donne le code à partir d'un nom.
    """
    use_case = await current_machine().resolve(get_usage_case_use_case)
    try:
        view = await use_case.execute(code.strip(), _reader())
    except EntityNotFoundError as missing:
        raise ToolError(
            f"Aucun cas ne porte le code « {code.strip()} ». "
            "`find_usage_case` le donne à partir d'un nom."
        ) from missing
    return brief(view)


def brief(view: UsageCaseView) -> str:
    case = view.case
    champion = view.person(case.champion_id)
    sentences = [
        f"{describe(case)}, {say.KINDS[case.kind]}.",
        f"Champion : {champion.label}." if champion else "Aucun champion désigné.",
        f"Maintenu par : {case.owner}." if case.owner else "Personne ne le maintient.",
        _targets(case),
        _this_month(view),
        f"Temps passé à le construire et le faire vivre : "
        f"{say.hours(view.time_spent_hours)}.",
        _last_change(view),
    ]
    if view.merged_into:
        sentences.append(f"Fusionné dans {view.merged_into}.")
    return " ".join(sentence for sentence in sentences if sentence)


def _targets(case: UsageCase) -> str:
    if not case.targets:
        return "Aucune cible n'est déclarée."
    named = [
        f"{target.name} ({target.people} personne{'s' if target.people >= 2 else ''})"
        for target in case.targets
    ]
    return f"Cibles : {say.listed(named)}."


def _this_month(view: UsageCaseView) -> str:
    today = clock.today()
    count = view.executions_by_month.get(month_key(today), 0)
    return f"En {say.month(today.replace(day=1))} : {say.runs(count)} consignée{'s' if count >= 2 else ''}."


def _last_change(view: UsageCaseView) -> str:
    line = view.case.last_change
    if line is None:
        return ""
    by = view.person(line.by_id)
    said = (
        f"Dernier changement : {say.STATUSES[line.status]} le "
        f"{say.dated(clock.as_instant(line.at).astimezone(clock.PARIS).date())}"
    )
    if by is not None:
        said += f" par {by.label}"
    if line.reason:
        said += f", « {line.reason} »"
    return said + "."
