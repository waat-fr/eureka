# MCP server

The register of use cases, reachable from a terminal client (Claude Code,
Claude Desktop) that speaks MCP. The framework is Ganesh's, carried over whole;
the tools are this product's.

## Where it lives

`server/src/mcp/`, a top-level package beside `src/modules/`: a **second
presentation**, parallel to the routers — the same use cases, another way in.

Two `import-linter` contracts hold it in place:

- **nothing imports `src.mcp`** but `src.main` (`mcp-is-a-leaf`);
- **a tool names no repository** (`mcp-calls-use-cases`): it reaches a use case
  through the module's `presentation/dependencies.py`, exactly as a route does.

## The socle

- **Transport.** Streamable HTTP, mounted at `/mcp` inside the API
  (`ToolServer.attach`). The address is `/mcp/`; `/mcp` redirects to it with a
  `307`. `stateless_http` and `json_response` are on; DNS-rebinding protection
  is off, the host being checked by Caddy.
- **The lifespan does not cross a mount.** `src.main` hands
  `ToolServer.lifespan` to `FastAPI(...)`. The session manager runs once per
  instance, which is why a test stands up its own `ToolServer`.
- **The door** (`door.py`) is an ASGI wrapper: `Depends` does not cross a mount.
  It reads the bearer, runs `AuthenticateApiKeyUseCase.identify` and the same
  rate-limit bucket as the routes, and puts the caller in a context variable.
  No key, no tool — not even the list of them. There is no human door.
- **`@answers(scope)`** above each tool registers the scope in
  `OPENED_SCOPES` (so « a scope that opens no route is a bug » keeps holding)
  and checks it per call; a key never writes further than its owner may — a
  guest's key writes nothing. A `DomainError` raised underneath reaches the
  client as a sentence rather than « Error executing tool ».
- **The wiring** (`wiring.py`) walks the `Depends` tree the routes declare, so
  a tool honours `dependency_overrides` exactly as a route does, and hands the
  `Authorization` header to `get_audit_log_repository`: a line a tool writes
  names the key.
- **A key's owner is the actor.** A tool writes for that person and nobody
  else: there is no user parameter anywhere.

## The tools

They answer in French sentences, built through `src/mcp/tools/say.py`
(« 11,5 heures », « mars 2027 », « en test »). A refusal is raised, never
returned.

| Tool | Scope | What it says |
|---|---|---|
| `find_usage_case(query)` | `usages:read` | the cases whose name or code holds the words, accents and case aside, with code, status, pole, level |
| `usage_case_brief(code)` | `usages:read` | status, level, pole, champion, owner, targets, this month's runs, time spent, last status change |
| `usage_figures(month?)` | `usages:read` | hours given back that month by the kept and recommended cases (P1 formula, each said measured or estimated), deployed cases per pole, cases in test |
| `record_execution(code, count=1, target_name?)` | `usages:write` | logs runs today, as the key's owner, naming the key; a key bound to a case is refused out loud on any other case, and on another target than its own |
| `submit_usage_sheet(kind, pole, description, frequency, duration, who, sensitive_data, …)` | `usages:write` | files an entry sheet whose champion is the key's owner; refused to a key bound to a case |

A key reads every case: its power comes from its scopes, never from its
owner's role — as `GET /usages` hands every case to a key.

The P1 formula lives in `modules/usages/domain/services/gain.py`, a port of
`client/src/lib/usages/gain.ts`: uses × minutes saved ÷ 60 × completion rate
× confidence weight (1, 0,75, 0,5). The uses are the month's runs when the log
holds any, the estimate otherwise. A run naming no target counts for a case's
only target, and for none of several.

## Pointing a client at it

```json
{
  "mcpServers": {
    "usages-ia": {
      "type": "http",
      "url": "http://localhost:8010/mcp/",
      "headers": { "Authorization": "Bearer usg_…" }
    }
  }
}
```

The key is minted by a manager in « Clés d'API ». `usages:read` covers the
reads; add `usages:write` to log runs and file sheets.

An automation that only reports the runs of one case gets a key of its own,
minted from that case (`POST /usages/{code}/keys`): it carries `usages:write`
alone, writes for that case — and that target, when it names one — and
nowhere else, and the log says which automation sent what.
