# Eureka

> The product is Eureka; the domain is « usages ». What persists — database,
> cookie, API key prefix (`usg_`) — names the domain and does not move with the
> product's name.

The register of the AI use cases of WAAT's champions programme. A champion
brings up a need or a use case already in place; the super champion qualifies
it, runs a bounded test, decides to keep, recommend, adjust or abandon it, and
measures the hours it gives back. Once a month the champions say what share of
their time went to AI and automation, and « Chiffres IA » reads the answers.

The tool is built on **[Ganesh](https://github.com/waat-fr/ganesh)**'s
foundation — accounts and roles, Entra sign-in, the audit log, API keys, the
BFF, the MCP server — and follows its conventions to the letter. Ganesh is the
reference: when something is not covered here, do what Ganesh does.

## Getting started

Prerequisites: Docker, Python 3.12, Node 22 with pnpm, GNU make.

```bash
cp .env.example .env                      # ports and the Docker project name
cp server/.env.example server/.env
cp client/.env.example client/.env.local

make install     # Python venv + pnpm dependencies
make db-up       # PostgreSQL in its own container, usages-db
make migrate     # alembic upgrade head
make -C server seed-usages   # optional: the demonstration cases

make dev-server  # FastAPI on http://localhost:8010
make dev-client  # Next.js on http://localhost:3010
```

Without Entra, set `REQUIRE_AUTH=false` in `server/.env` and
`AUTH_DISABLED=true` in `client/.env.local`: you come in as the administrator
`DEV_EMAIL` names.

The default ports (`3010` / `8010` / `5442`) let the tool run beside Ganesh
(`3000` / `8000` / `5432`) on the same laptop. They are read from the root
`.env` and passed on by the `make` targets; run the client through
`make dev-client`, never `pnpm dev` from `client/`, which ignores that file.

## Architecture

```
server/   FastAPI — Clean Architecture per module, enforced by import-linter
  src/modules/
    users, auth, audit_logs, api_keys   the foundation, from Ganesh
    usages                              the cases, targets, history, runs, time
    automation_shares                   the monthly share of time spent on AI
  src/mcp/                              MCP server, a second presentation
client/   Next.js — BFF (Route Handlers), Orval-generated client,
          Atomic Design enforced by eslint-plugin-boundaries
```

The browser never calls FastAPI: it calls the BFF under `/api/v1/…`, which
relays with the token held server-side. API types are never written by hand —
`pnpm api:generate` regenerates them from the OpenAPI.

## Quality

```bash
make check       # lint + architecture + types + tests, server and client
```

The same checks run in CI on every pull request, plus `alembic check` (schema
in step with the models), the production image build and `actionlint`.

## Production

Not deployed yet. It will follow Ganesh's shape (Amplify, one EC2 host behind
Caddy, RDS, deployed by GitHub Actions through OIDC and SSM) on resources of
its own — see « Production » in `CLAUDE.md`.

## Documentation

- `CLAUDE.md` — development charter (product rules, architecture, git, tests)
- `AGENTS.md` — UI conventions and Atomic Design
- `docs/mcp.md` — the MCP server and its tools
- `docs/dev-server-hydration.md` — a known issue of `next dev`
