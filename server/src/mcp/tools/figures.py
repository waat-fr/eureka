"""« Combien d'heures les cas d'usage ont-ils rendues ce mois-ci ? »

The COMEX figures of a month, read through the P1 formula: the runs the log
holds where it holds any, the estimate elsewhere — and which is which is said,
since a measured hour and a foreseen one are not the same news.
"""

from datetime import date

from mcp.server.mcpserver.exceptions import ToolError
from src.mcp.door import answers, current_machine
from src.mcp.tools import say
from src.modules.api_keys.domain.entities.api_key import ApiKeyScope
from src.modules.usages.application.dtos.usage_dtos import UsageFigures
from src.modules.usages.presentation.dependencies import get_usage_figures_use_case
from src.shared.exceptions.domain_exceptions import ValidationError
from src.shared.utils import clock
from src.shared.utils.months import first_day, parse_month

SCOPE = ApiKeyScope.USAGES_READ

#: The cases named one by one; the rest are counted.
MOST = 6


@answers(SCOPE)
async def usage_figures(month: str | None = None) -> str:
    """Les chiffres d'un mois : heures rendues, cas déployés par pôle, cas en test.

    Le mois se donne au format AAAA-MM ; sans lui, le mois en cours. Les
    heures rendues suivent la formule P1 sur les cas gardés ou recommandés :
    les exécutions du mois quand le journal en tient, l'estimation sinon.
    """
    read = _month(month)
    use_case = await current_machine().resolve(get_usage_figures_use_case)
    return said(await use_case.execute(read))


def _month(given: str | None) -> date:
    if given is None or not given.strip():
        return first_day(clock.today())
    try:
        return parse_month(given)
    except ValidationError as refused:
        raise ToolError(
            f"« {given} » ne se lit pas comme un mois. "
            "Le format est AAAA-MM, « 2027-03 » par exemple."
        ) from refused


def said(figures: UsageFigures) -> str:
    when = say.month(figures.month)
    if not figures.gains:
        opening = (
            f"En {when}, aucun cas n'est gardé ni recommandé : aucune heure rendue."
        )
    else:
        named = [
            f"{gain.code} {gain.name} {say.hours(round(gain.hours, 1))} "
            f"({'mesuré' if gain.measured else 'estimé'})"
            for gain in figures.gains[:MOST]
        ]
        if len(figures.gains) > MOST:
            named.append(f"{len(figures.gains) - MOST} autres")
        opening = (
            f"En {when}, les cas gardés ou recommandés ont rendu "
            f"{say.hours(round(figures.hours_given_back, 1))} : {say.listed(named)}."
        )

    poles = [
        f"{say.POLES[pole]} {count}"
        for pole, count in figures.deployed_by_pole.items()
        if count
    ]
    deployed = (
        f"Cas déployés par pôle : {say.listed(poles)} ; aucun ailleurs."
        if poles
        else "Aucun cas déployé, dans aucun pôle."
    )

    if figures.in_test:
        testing = (
            f"{len(figures.in_test)} cas en test : "
            f"{say.listed([f'{c.code} {c.name}' for c in figures.in_test])}."
        )
    else:
        testing = "Aucun cas en test."
    return " ".join((opening, deployed, testing))
