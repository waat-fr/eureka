.PHONY: install lint format test test-cov archi check-schema migration migrate seed seed-usages grant-role place-in-team dump run

# Taken from the root .env when entering through `make -C server`: the
# instance's ports stay described in a single place.
-include ../.env

POSTGRES_PORT ?= 5442
API_PORT ?= 8010
# The test database follows the working one: same container, other schema.
TEST_DATABASE_URL ?= postgresql+asyncpg://usages:usages@localhost:$(POSTGRES_PORT)/usages_test
# The working database, as pg_dump and psql spell it — no async driver.
PG_URL ?= postgresql://usages:usages@localhost:$(POSTGRES_PORT)/usages

VENV := .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

install:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements-dev.txt

lint:
	$(VENV)/bin/isort --check-only src/ tests/
	$(PY) -m black --check src/ tests/
	$(VENV)/bin/ruff check src/ tests/
	$(PY) -m flake8 src/ tests/
	$(PY) -m mypy src/
	$(MAKE) archi

format:
	$(VENV)/bin/isort src/ tests/
	$(PY) -m black src/ tests/
	$(VENV)/bin/ruff check --fix src/ tests/

archi:
	$(VENV)/bin/lint-imports --config .importlinter

# Checks that the database the migrations describe is the one the models do.
# Needs an up-to-date database: run `make migrate` first.
check-schema:
	$(VENV)/bin/alembic check

test:
	TEST_DATABASE_URL=$(TEST_DATABASE_URL) $(PY) -m pytest

test-cov:
	TEST_DATABASE_URL=$(TEST_DATABASE_URL) $(PY) -m pytest --cov-report=html

migration:
	@read -p "Message de migration : " msg; \
	$(VENV)/bin/alembic revision --autogenerate -m "$$msg"

migrate:
	$(VENV)/bin/alembic upgrade head

seed:
	$(PY) -m scripts.seed

# The demonstration cases, their champions and their answers. Replayable.
seed-usages:
	$(PY) -m scripts.seed_usages

# Hands a role out from a shell, which is the only place the first
# administrator can be made: inside the tool, an admin is made by an admin.
# make grant-role EMAIL=prenom.nom@waat.fr ROLE=ADMIN
ROLE ?= ADMIN
grant-role:
	$(PY) -m scripts.grant_role $(EMAIL) $(ROLE)

# make place-in-team TEAM=ENGINEERING EMAILS="a@waat.fr b@waat.fr"
place-in-team:
	$(PY) -m scripts.place_in_team $(TEAM) $(EMAILS)

# Writes the reference data — the team, never what people have done — ready to
# be loaded into staging or production.
DUMP ?= reference.sql
dump:
	./scripts/dump_reference.sh "$(PG_URL)" $(DUMP)

run:
	$(VENV)/bin/uvicorn src.main:app --reload --port $(API_PORT)
