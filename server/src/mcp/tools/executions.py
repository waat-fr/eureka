"""« Le skill vient de tourner trois fois. »

A skill or an automation logs its runs, as the owner of its key. This is what
turns an estimated gain into a measured one. Never audited: the log is its own
trace, and the run carries the key that reported it.

A refusal is raised, never returned: a write that did not happen must not read
like one that did.
"""

from mcp.server.mcpserver.exceptions import ToolError
from src.mcp.door import answers, current_machine
from src.mcp.tools import say
from src.modules.api_keys.domain.entities.api_key import ApiKeyScope
from src.modules.usages.application.dtos.usage_dtos import RecordUsageExecutionCommand
from src.modules.usages.domain.entities.usage_execution import (
    ExecutionSource,
    KeyBoundElsewhereError,
    KeyBoundToTargetError,
)
from src.modules.usages.presentation.dependencies import (
    get_record_usage_execution_use_case,
)
from src.shared.exceptions.domain_exceptions import EntityNotFoundError, ValidationError
from src.shared.utils.months import first_day

SCOPE = ApiKeyScope.USAGES_WRITE


@answers(SCOPE)
async def record_execution(
    code: str, count: int = 1, target_name: str | None = None
) -> str:
    """Consigne des exécutions d'un cas d'usage, aujourd'hui, au nom du porteur de la clé.

    `code` désigne le cas (« CU-2027-005 »), que `find_usage_case` donne à
    partir d'un nom. `count` vaut 1 par défaut. `target_name` nomme l'équipe
    servie quand le cas en sert plusieurs — une des cibles du cas.
    """
    if count < 1:
        raise ToolError("Une exécution se compte à partir de 1.")
    machine = current_machine()
    use_case = await machine.resolve(get_record_usage_execution_use_case)
    try:
        recorded = await use_case.execute(
            RecordUsageExecutionCommand(
                actor_id=machine.caller.actor_id,
                code=code.strip(),
                source=ExecutionSource.API_KEY,
                count=count,
                target_name=target_name,
                api_key_id=machine.caller.key.id,
                key_case_id=machine.caller.key.usage_case_id,
                key_target_name=machine.caller.key.target_name,
            )
        )
    except KeyBoundElsewhereError as refused:
        raise ToolError(
            f"Cette clé est réservée à un autre cas d'usage que {code.strip()} : "
            "elle n'écrit nulle part ailleurs."
        ) from refused
    except KeyBoundToTargetError as refused:
        raise ToolError(
            "Cette clé ne consigne que les exécutions de la cible "
            f"« {machine.caller.key.target_name} »."
        ) from refused
    except EntityNotFoundError as missing:
        raise ToolError(
            f"Aucun cas ne porte le code « {code.strip()} ». "
            "`find_usage_case` le donne à partir d'un nom."
        ) from missing
    except ValidationError as refused:
        raise ToolError(
            f"« {target_name} » n'est pas une cible de {code.strip()}. "
            "`usage_case_brief` nomme ses cibles."
        ) from refused
    await machine.wiring.session.commit()

    month = say.month(first_day(recorded.occurred_on))
    return (
        f"{say.runs(recorded.count).capitalize()} sur {recorded.code} le "
        f"{say.dated(recorded.occurred_on)}. En {month} : "
        f"{say.runs(recorded.month_total)} au total."
    )
