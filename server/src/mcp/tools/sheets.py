"""« J'ai un besoin à remonter. »

A champion hands in an entry sheet from the terminal, as the owner of their
key — and for nobody else: there is no champion parameter, which is the
guarantee rather than an omission. A key whose owner is a guest is turned
away before anything is written.
"""

from pydantic import ValidationError as SchemaError

from mcp.server.mcpserver.exceptions import ToolError
from src.mcp.door import answers, current_machine
from src.mcp.tools import say
from src.modules.api_keys.domain.entities.api_key import ApiKeyScope
from src.modules.usages.application.dtos.usage_dtos import FileUsageCaseCommand
from src.modules.usages.presentation.api.schemas.usage_schemas import EntrySheet
from src.modules.usages.presentation.dependencies import get_file_usage_case_use_case
from src.shared.exceptions.domain_exceptions import ForbiddenActionError

SCOPE = ApiKeyScope.USAGES_WRITE

SENSITIVE = {"yes": "oui", "no": "non", "unknown": "je ne sais pas"}


@answers(SCOPE)
async def submit_usage_sheet(
    kind: str,
    pole: str,
    description: str,
    frequency: float,
    duration: float,
    who: int,
    sensitive_data: str,
    origin: str = "",
    tools: list[str] | None = None,
    today: str | None = None,
    built_with: str | None = None,
    users: int | None = None,
    duration_with: float | None = None,
    reusable: str | None = None,
    name: str | None = None,
) -> str:
    """Dépose une fiche d'entrée, au nom du porteur de la clé, qui en est le champion.

    - `kind` : « besoin » ou « déjà en place ».
    - `pole` : opérations, support, service client, tertiaire, copropriété
      ou bailleurs.
    - `description` : ce que fait ou ferait l'usage ; sa première phrase
      devient le nom, sauf si `name` est donné.
    - `frequency`, `duration`, `who` : les réponses de la fiche, telles que
      l'écran les pose.
    - `sensitive_data` : oui, non ou je ne sais pas.
    - Pour un cas déjà en place : `built_with`, `users`, `duration_with`,
      `reusable`. Pour un besoin : `today`, ce qui se fait aujourd'hui.
    """
    heard_kind = say.heard(say.KINDS, kind, "la nature")
    heard_pole = say.heard(say.POLES, pole, "le pôle")
    heard_sensitive = _sensitive(sensitive_data)
    try:
        entry = EntrySheet(
            origin=origin,
            description=description,
            frequency=frequency,
            duration=duration,
            who=who,
            tools=tools or [],
            sensitive_data=heard_sensitive,
            today=today,
            built_with=built_with,
            users=users,
            duration_with=duration_with,
            reusable=reusable,
        )
    except SchemaError as refused:
        fields = say.listed(sorted({str(e["loc"][0]) for e in refused.errors()}))
        raise ToolError(f"La fiche ne se lit pas : à revoir, {fields}.") from refused

    machine = current_machine()
    if machine.caller.key.is_bound:
        raise ToolError(
            "Cette clé est réservée aux exécutions d'un seul cas d'usage : "
            "elle ne dépose pas de fiche."
        )
    use_case = await machine.resolve(get_file_usage_case_use_case)
    try:
        view = await use_case.execute(
            FileUsageCaseCommand(
                actor_id=machine.caller.actor_id,
                kind=heard_kind,
                pole=heard_pole,
                entry=entry.model_dump(mode="json"),
                name=name,
            )
        )
    except ForbiddenActionError as refused:
        raise ToolError(
            "Le compte qui répond de cette clé n'est pas champion : "
            "il ne dépose pas de fiche."
        ) from refused
    await machine.wiring.session.commit()

    case = view.case
    return (
        f"Fiche déposée : {case.code} — {case.name} ({say.KINDS[case.kind]}, "
        f"pôle {say.POLES[case.pole]}), statut {say.STATUSES[case.status]}. "
        "Elle attend la qualification du super champion."
    )


def _sensitive(word: str) -> str:
    wanted = word.strip().casefold()
    for value, said in SENSITIVE.items():
        if wanted in (value, said):
            return value
    raise ToolError(
        f"« {word} » n'est pas une réponse pour les données sensibles. "
        f"Les réponses possibles : {say.listed(list(SENSITIVE.values()))}."
    )
