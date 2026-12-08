#!/usr/bin/env bash
#
# Writes the reference data, and only it, ready to be loaded into staging or
# production.
#
# What goes: who the team is. What stays: what people have done — the audit
# log — and anything holding a secret, such as the API keys. A fresh
# environment gets a referential, not a history that did not happen there.
set -euo pipefail

DATABASE="${1:?usage: dump_reference.sh <database url> [output]}"
OUT="${2:-reference.sql}"

# pg_dump refuses a server newer than itself. Where the client on the PATH is
# behind — a database in Docker, typically — point this at one that is not:
#   PG_DUMP="docker exec usages-db pg_dump" make dump
read -ra DUMPER <<< "${PG_DUMP:-pg_dump}"

TABLES=(
  users
)

ARGS=()
for table in "${TABLES[@]}"; do
  ARGS+=(--table="public.${table}")
done

# --data-only: the target already has its schema, put there by the migrations,
# and its own alembic_version — which must not be overwritten by ours.
"${DUMPER[@]}" "$DATABASE" \
  --data-only \
  --no-owner \
  --no-privileges \
  "${ARGS[@]}" \
  > "$OUT"

echo "Ecrit : $OUT ($(wc -l < "$OUT") lignes)"
echo
echo "Pour le charger, sur une base deja migree (alembic upgrade head) :"
echo "  psql <url> --single-transaction -v ON_ERROR_STOP=1 < $OUT"
echo
echo "En une transaction : ou tout entre, ou rien."
