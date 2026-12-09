@AGENTS.md

# CLAUDE.md — Eureka

Development guide for Claude Code on this project. These rules apply to every
contribution, without exception.

This project starts from **Ganesh**, WAAT's time-tracking application, from
which it keeps the foundation (accounts, roles, Entra sign-in, the audit log,
API keys, the BFF, the conventions) and nothing of the timesheet. When in doubt
on a point not covered here, look at what Ganesh does rather than inventing:
**consistency beats personal preference**.

---

## The product

**Eureka** follows the AI use cases of WAAT's champions programme:
the champions bring up a need or a use case already in place, the super
champion qualifies it, runs a bounded test, decides to keep, recommend, adjust
or abandon it, and measures the hours it gives back. The rules come from the
programme's files (U1.1 to U1.4 for the pipeline, S1.1 for the securing
categories, P1 for the gain, the KPI referential v2 for the COMEX page).

**The cases live on the server** (module `usages`), read and written through
the generated client. `client/src/lib/usages/` holds the rules the screens
compute (gain, category, schedule, moves, figures), under test, and
`api-mapping.ts` the one translation between the API's snake_case and the
screens' model; `client/src/lib/use-usages.ts` keeps what only the browser
knows (open case, filters, the move a dropped card asks for) and the drafts a
sheet is edited in before one `PATCH` saves them.

**A champion files and reads, the super champion decides.** A champion
(`TEAMMATE`) sees « Cas d'usage » alone: their own sheets, read in full,
where they file new ones and declare their own time; the board, the figures
and the platform are the super champion's (`MANAGER`+). A manager may read
the tool as one champion sees it (« Voir en tant que »), which writes nothing.
Once a month the champions are asked what share of their time went to AI and
automation (0 to 40 %), and « Chiffres IA » reads the answers.

### Roles

One ladder, four rungs, `GUEST` < `TEAMMATE` < `MANAGER` < `ADMIN`, read off
`Role`. A guest is what anybody is on their first sign-in, and sees a page
saying their access is waiting: the tool is for the champions and the super
champion, and a manager promotes the account the day they say whose it is.
`make grant-role EMAIL=… ROLE=ADMIN`, from a shell on the host, is the only
place the _first_ administrator can be made.

**Authentication switched off admits an administrator.** `REQUIRE_AUTH=false`
provisions the identity `DEV_EMAIL` names, as an admin.

**Two bounds hold every role change**, on the entity: nobody hands out a role
above their own, and nobody moves somebody who stands above them. Nobody
changes their own role, nor deactivates themselves.

### What the log holds

Every use case that writes takes an `AuditLogRepository`. A gesture is named
rather than described (« a changé le rôle de … », not « role : A → B »): the
API says what happened in the domain's vocabulary and the interface says it in
French, in `client/src/lib/audit-log.ts`, under test. Every sign-in is stamped
on `last_login_at` and nowhere else.

## Philosophy

This project follows **Software Craftsmanship**: clean, tested, well-architected
code, delivered continuously and with discipline. Every contribution must leave
the code better than it found it (the boy scout rule).

- **TDD**: write the test before the production code. Tests document intent, not
  implementation.
- **Baby steps**: move in small verifiable increments. Every step must compile,
  pass the tests, and leave the code coherent.
- **Clean Code**: explicit names, short single-purpose functions, no pointless
  comments, no dead code.
- **Clean Architecture** (server side): respect the layers — never a dependency
  outwards from the domain.
- **DRY / SOLID**: a business rule is written in one place; API types are never
  written by hand.
- **YAGNI / KISS**: do not anticipate. Implement what was asked, nothing more.

---

## Language: code in English, interface in French

**The whole codebase is in English** — identifiers, comments, docstrings, test
labels, database columns, API fields, enumeration values, URL parameters.

**What the user reads stays in French** — screen labels, phase names in the
timeline, column headings, dialog text, and the CSV import aliases, which accept
the French headers and values the team has been typing.

Three consequences:

- An English comment quoting the interface quotes French. That is right, not an
  oversight.
- A rename must never cross a label. A French label composed at run time —
  `` `${count > 1 ? "mises à jour" : "mise à jour"}` `` — is invisible to the
  type checker and to the tests, which assert on the count and not the wording.
  Only opening the screen catches it. **Check in the browser after any broad
  rename.**
- To find what is still French, do not search with a list of words: it only
  finds what one already has in mind. Extract every identifier, split it into
  words, and read the sorted column of distinct words — what is French stands
  out.

---

## Stack

| Layer           | Technology                                       |
| --------------- | ------------------------------------------------ |
| Frontend        | Next.js 16, TypeScript, React 19, Tailwind CSS 4 |
| BFF             | Next.js Route Handlers (`client/src/app/api/`)   |
| Backend         | Python 3.12, FastAPI, async SQLAlchemy, Alembic  |
| Database        | PostgreSQL 18                                    |
| Authentication  | Microsoft Entra ID                               |
| Front-end tests | Vitest + Testing Library                         |
| Back-end tests  | pytest + pytest-asyncio                          |
| API client      | Orval (generated from OpenAPI)                   |

---

## Server architecture

The backend follows a strict **Clean Architecture** per functional module. Every
module under `server/src/modules/<name>/` is organised in 4 layers:

```
src/modules/<module>/
├── domain/           # Entities, value objects, repository interfaces (no external dependency)
├── application/      # Use cases, DTOs
├── infrastructure/   # SQLAlchemy models, repository implementations
└── presentation/     # FastAPI routes, Pydantic schemas, dependencies
```

Modules: `users`, `auth`, `audit_logs`, `api_keys` — the foundation kept from
Ganesh — then `usages` (the cases, their targets, history, execution log and
time spent) and `automation_shares` (the champions' monthly answer to « temps
passé sur l'automatisation »). Shared code lives in `src/shared/` and
`src/common/`, settings in `src/core/`.

`src/mcp/` is a second presentation beside the routers: the MCP server mounted
at `/mcp/`, behind the same keys and scopes, whose tools call the same use
cases. Nothing imports it but `src/main.py`. See `docs/mcp.md`.

**The `usages` module, in four rules.** A champion (TEAMMATE) reads and files
their own cases — those they are champion of or filed — and declares their own
time on them; a manager reads every case, qualifies, moves, targets. A key
reads every case (`usages:read`) and logs runs (`usages:write`) as its owner.
A status change may carry a reason but never waits for one, a merge names the case it folds into and
adds one to its `interested`, and a code (`CU-YYYY-NNN`) is never reused. Runs
are never audited; every other write is, on the case's own journal
(`audit_log.usage_case_id`, `GET /usages/{code}/audit`).

**Golden rules:**

- The domain knows nothing of SQLAlchemy, FastAPI, Pydantic or any framework.
  Entities are `dataclass`es.
- Use cases orchestrate; they do not carry business logic themselves.
- Repositories are interfaces (ABC) in the domain, implemented in the
  infrastructure.
- **A use case may never call another use case.** Extract shared logic into a
  domain service, or — when it reads a repository — into an application
  service under `application/services/`, never into a file of `use_cases/`:
  everything there is a use case, and the `use-cases-are-independent`
  contract refuses any import between two of them.
- **A FastAPI route reaches a use case, and nothing else.** Not a repository,
  and not a domain service either: a route that called `read_wiring` straight
  would be a route deciding what to orchestrate, and the layer that exists to
  answer that question would have been stepped over. « Il n'y a rien à
  orchestrer » is not an exemption — a use case with one call is still where
  the next call will go. **`test_routes_reach_use_cases` reads the
  application to say so**, and the two routes that answer without one of their
  own are named in it, with the reason: the liveness probe, which must survive
  the application being down, and `GET /users/me`, whose whole work is the
  `ProvisionUserUseCase` its dependency already ran.
- Always depend on the interface, never on the concrete implementation.

**These rules are not declarative: they are enforced by `import-linter`**
(`server/.importlinter`), run by `make lint` and in CI. A violation breaks the
build.

Shared code (exceptions, generic types) lives in `server/src/shared/`.

---

## Ports and URLs

Default ports, chosen so the tool runs beside Ganesh (`3000` / `8000` /
`5432`) and WAATcher (`3001-3003` / `8001-8003` / `54321-54323`) on the same
laptop. The database is a container of its own, `usages-db`, never Ganesh's:
the two products share a foundation, not a schema. The ports can be overridden
through `WEB_PORT`, `API_PORT` and `POSTGRES_PORT` in the root `.env`.

|                | Port   | URL                   |
| -------------- | ------ | --------------------- |
| Next.js client | `3010` | http://localhost:3010 |
| FastAPI API    | `8010` | http://localhost:8010 |
| PostgreSQL     | `5442` | —                     |

**The product is Eureka; the domain is still usages.** Only what names the
_application_ carries the product's name — what the user reads (page title,
sidebar, sign-in screen), the API's `app_name`, the MCP server's name, the
READMEs and the repository. Everything that persists — the database, its user,
the session cookie, the `localStorage` keys, the `usg_` key prefix — names the
_domain_, usages, and stays: it was named so before the product had a name, and
a rename would cost a fresh database, a new sign-in and new keys for nothing.
Do not rename a domain identifier to chase the product — `UsageCase` says what
it is, `EurekaCase` would not.

Same conventions as WAATcher: `API_PREFIX=/api/v1`, `AZURE_AD_*` variables,
callback `/api/auth/callback/azure-ad`.

**The BFF exposes exactly the same paths as the API**: the browser calls
`/api/v1/<resource>`, the Route Handler relays to
`${API_URL}/api/v1/<resource>`. One URL vocabulary across the whole project.

### Entra credentials

The tool signs in on the WAAT Entra tenant, as Ganesh does. Locally,
`REQUIRE_AUTH=false` (server) and `AUTH_DISABLED=true` (client) are enough to
work without Entra. To sign in for real, the redirect URI
`http://localhost:3010/api/auth/callback/azure-ad` must be declared on the app
registration whose `AZURE_AD_CLIENT_ID` the client carries.

The `AZURE_AD_CLIENT_SECRET` lives in `client/.env.local` alone: the BFF is what
carries the OAuth flow. The server only validates tokens and needs nothing but
the tenant and the client id.

---

## Client architecture

- **The BFF is mandatory**: the browser never calls FastAPI directly. It calls
  the Route Handlers under `client/src/app/api/`, which relay to the API,
  injecting the Entra token. The token stays server-side, in an `httpOnly`
  session.
- **Orval hooks only**: data hooks come exclusively from the generated client
  (`client/src/lib/api/generated/`), whose `baseUrl` points at the BFF. Never
  create a custom fetch/axios instance to call the API.
- **No API type written by hand**: they are generated from FastAPI's OpenAPI
  (`pnpm api:generate`).

> **A deliberate divergence from WAATcher.** WAATcher has no BFF: its browser
> calls FastAPI directly through `NEXT_PUBLIC_API_URL`. Ganesh introduces a
> BFF on purpose, so that the Entra token never leaves the server and the API is
> not publicly exposed. That is the one structural gap; everything else follows
> WAATcher.

- **Atomic Design**: see `AGENTS.md`. The composition rules are enforced by
  `eslint-plugin-boundaries`. A violation breaks the lint.

---

## Git

### Branches

**Git Feature Branching** model:

- `main` — production, protected
- `feature/<description>` — new feature
- `fix/<description>` — bug fix
- `chore/<description>` — maintenance, tooling, dependencies
- `refactor/<description>` — refactoring with no functional change

**Workflow:** branch off `main`, open a PR against `main`, merge after review.

**Strict rule:** never push straight to `main`.

### Commits

**Conventional Commits** format, mandatory:

```
<type>(<optional scope>): <short description in English>
```

Types: `feat`, `fix`, `chore`, `refactor`, `test`, `docs`, `perf`, `ci`

```
feat(usages): record the reason of every status change
fix(automation-shares): refuse a share above 40 %
test(usages): cover the merge of two cases
```

- Description in English, lowercase, no full stop
- One commit = one clear intent
- No `WIP`, no `fix fix`, no `misc`

Never add a "Co-authored by Claude" line.

### Pull requests

Title and description in French, mandatory template:

```markdown
### Problème

### Solution

### Implémentation

### Recette
```

---

## Quality — mandatory checks before any push

### Backend (`server/`)

```bash
make lint          # isort + black + ruff + flake8 + mypy + import-linter
make test          # pytest with coverage
make format        # fixes isort + black + ruff
make check-schema  # alembic check: the schema matches the models
```

### Frontend (`client/`)

```bash
pnpm lint          # ESLint (Atomic Design rules included)
pnpm format:check  # Prettier
pnpm type-check    # tsc --noEmit
pnpm test          # Vitest
```

From the root: `make check` runs the lot.

**The lint must come out at zero errors at the end of every task**, without
exception.

---

## Tests

### Principles

- **TDD**: red → green → refactor.
- One test = one behaviour, not an implementation.
- No test that tests a mock that tests a mock.
- Use cases are tested with **in-memory repositories**, not mocks.
- Integration tests hit a real database, never a mocked one.
- Backend naming: `test_<what>_<in which context>_<expected result>`.

### Backend — structure

```
server/tests/
├── conftest.py
├── modules/<module>/
│   ├── domain/           # Entities and domain services
│   ├── application/      # Use cases (in-memory repositories)
│   ├── infrastructure/   # Integration, real DB
│   └── presentation/     # FastAPI routes
└── shared/
```

### Frontend — structure

Vitest tests colocated with the source (`*.test.ts` / `*.test.tsx`).

---

## Database migrations

- The history starts over at one initial revision
  (`create_the_foundation_tables`): the Ganesh migrations were dropped with the
  modules they served, since this product has no production data yet. From
  here on the rules below apply.
- `Enum` columns are declared `native_enum=False`: SQLAlchemy stores the **name**
  of the Python member, not its value. In the database one therefore reads
  `INFORMATION_SYSTEMS` or `USER_CREATE`, never `information_systems` nor
  `user.create`. The ORM translates both ways, but any SQL written by hand must use
  the uppercase names.
- Alembic migrations are **immutable** once applied in production.
- Never change an existing migration without explicit agreement: create a new
  one.
- Automatic naming: `YYYY_MM_DD_<rev>_<slug>.py`
- Every new model must be imported in `server/alembic/env.py`, otherwise
  autogenerate does not see it.
- **A rename carries more than the column.** Renaming a column leaves behind the
  index that carries it, the `NOT NULL` constraint PostgreSQL named after it, and
  any check constraint whose expression names it. `alembic check` sees the index
  and nothing else — the CI runs it, but the constraints must be renamed by
  hand, in the same migration.
- **Renaming an enumeration member rewrites data.** The stored value is the
  member's name: the migration must `UPDATE` every column that carries it, and
  do the reverse on downgrade. The same goes for any key inside a JSON payload,
  such as `audit_log.payload`.

```bash
make migration   # asks for a message
make migrate     # alembic upgrade head
```

---

## API keys

A machine reaches the tool with a key, never with a user account. The rule the
whole design leans on, and the one to respect when adding a route:

- **A key opens nothing by default.** `get_current_user` refuses keys outright,
  so every route that depends on it is human-only. A route becomes
  machine-reachable by asking — one route at a time, on purpose — through
  `open_to_machines(…)`, which **adds** a door to a route the team already
  uses, and takes none away.
- **A scope that opens no route is a bug**, and a test says so. The table of
  keys is read by the whole team to know what a key opens; a member the form
  offers and no route honours makes it say that wrong.
- A key is used by a machine and carries a **named human owner** who answers
  for it — a key per teammate is no anomaly. What a key never does is act _as_
  that person. An API call records the owner as the actor and names the key in
  the payload.
- A key never inherits its owner's role: its power comes from its scopes alone.
- Scopes read `resource:verb`: `users:read` (the directory), `audit:read`
  (the register), `usages:read` (every `GET /usages…` route and the reading
  MCP tools) and `usages:write` (`POST /usages/{code}/executions` and the
  writing tools). The two broad ones, `all:read` and `all:write`, are
  independent — one per verb, neither covering the other, and writing never
  implying reading.
- **An automation gets its own key, bound to its use case.** A manager mints
  it from the case (`POST /usages/{code}/keys`, listed by
  `GET /usages/{code}/keys`, revoked through `DELETE /api-keys/{id}`); it
  carries `usages:write` alone — the entity refuses any other scope beside a
  binding — and may name one of the case's targets. It logs the runs of its
  case and nothing else: another case answers `403`, and so does another
  target than its own, which it fills in when the call names none. It files
  no sheet through MCP either. A general `usages:write` key keeps writing
  anywhere. The minting line is in the case's journal.
- The secret is shown once, at creation, and stored as a SHA-256. There is no
  route that hands it over again.
- A key may only call so often. The bucket is counted **per process**, in
  memory, behind a `RateLimitStore` port — never in the database, which would
  mean a write on every call.

The whole team reads the table of keys; only a manager mints or revokes one.
The reasoning behind the design — why a prefix, why a scope opens nothing by
default, why the bucket is in memory — is Ganesh's, in its
[`docs/api-keys.md`](https://github.com/waat-fr/ganesh/blob/main/docs/api-keys.md).

---

## Production

**Not deployed yet.** The Ganesh deployment (`terraform/`, the CD workflow,
Amplify, Caddy, `docker-compose.prod.yml`) was taken out rather than kept: every
resource in it was named after Ganesh and pointed at Ganesh's hosts, and
applying it from here would have collided with the running product.

When the tool goes to production it follows Ganesh's shape — the client on
**AWS Amplify**, the API on one **EC2 host behind Caddy**, the database on
**managed RDS**, deployed by a push to `main` through GitHub Actions, OIDC and
SSM — on resources of its own and an Entra app registration of its own. Start
from Ganesh's `terraform/` and `docs/deployment.md`, and keep its rules: an ARM
host and an `arm64` image, no secret through Terraform or the SSM payload,
`prevent_destroy` on the instance and the database, a deploy that ends on the
health check.

The production image is already built by the CI (`api-image`), so the
Dockerfile is known to build long before the first deploy.

---

## Code conventions

### Python (backend)

- Strict typing everywhere — no `Any` without justification.
- **3.10+ typing syntax is mandatory** — native builtins, never the `typing`
  aliases:

  | Forbidden       | Required        |
  | --------------- | --------------- |
  | `Optional[X]`   | `X \| None`     |
  | `Union[X, Y]`   | `X \| Y`        |
  | `List[X]`       | `list[X]`       |
  | `Dict[X, Y]`    | `dict[X, Y]`    |
  | `Tuple[X, ...]` | `tuple[X, ...]` |
  | `Set[X]`        | `set[X]`        |
  | `Type[X]`       | `type[X]`       |

- No business logic in FastAPI routes.
- Business exceptions inherit from
  `src/shared/exceptions/domain_exceptions.py`.
- `async/await` everywhere on I/O — no blocking calls.
- No `print()` in production — use `logging`.

### TypeScript (frontend)

- No `any` — type explicitly or use the types Orval generates.
- Server components by default, `"use client"` only when needed.
- One component = one responsibility. Extract complex hooks into `src/lib/`.
- Every clickable element carries the `cursor-pointer` class.

---

## What must never be done

- Commit `.env` files, secrets or API keys.
- Bypass the commit hooks (`--no-verify`).
- Push straight to `main`.
- Disable a failing test instead of fixing it.
- Work around an `import-linter` contract or a `boundaries` rule instead of
  fixing the design.
- Call FastAPI straight from the browser, going around the BFF.
- Write an API type by hand instead of regenerating the Orval client.
- Leave commented-out code, or `TODO`s with no ticket attached.
