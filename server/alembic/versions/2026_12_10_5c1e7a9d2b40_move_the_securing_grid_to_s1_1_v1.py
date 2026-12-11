"""move the securing grid to S1.1 v1

The securing grid (S1.1 v1) asks two gates and four questions where the old
one asked six questions. The answers live inside the `checkpoint` document of
each case, so they are rewritten here:

- the colour of the data becomes the first gate: red data were the ones not
  allowed in the tool, green and orange are allowed;
- « a judgement on a person » becomes the second gate;
- « a commitment » becomes the most exposed place a result goes;
- « internal » becomes « team », tens and hundreds of results become « many »;
- « can it be corrected easily » goes, the grid no longer asks it;
- the three answers the qualification presumed join the checkpoint's where
  it had none, and the qualification's risk gate goes with them: the grid is
  asked once.

The way down is lossy: an allowed datum comes back orange, and the question on
outside content has no old counterpart.

Revision ID: 5c1e7a9d2b40
Revises: ad2591fd7c0c
Create Date: 2026-12-10 11:00:00.000000

"""

import json
from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa

from alembic import op

revision: str = "5c1e7a9d2b40"
down_revision: str | None = "ad2591fd7c0c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DESTINATIONS = {
    "user": "user",
    "internal": "team",
    "system": "system",
    "client": "client",
}


def to_v1(old: dict[str, Any]) -> dict[str, Any]:
    """The six old answers, said as the two gates and four questions of v1."""
    data = old.get("data")
    commitment = old.get("commitment")
    destination = DESTINATIONS.get(old.get("destination") or "")
    if commitment == "commitment":
        destination = "commitment"
    volume = old.get("volume")
    return {
        "data_allowed": None if data is None else ("no" if data == "red" else "yes"),
        "person": (
            None if commitment is None else ("yes" if commitment == "person" else "no")
        ),
        "destination": destination,
        "review": old.get("review"),
        "volume": None if volume is None else ("few" if volume == "one" else "many"),
        "external_content": None,
    }


def to_old(new: dict[str, Any]) -> dict[str, Any]:
    allowed = new.get("data_allowed")
    destination = new.get("destination")
    person = new.get("person")
    volume = new.get("volume")
    return {
        "destination": {"team": "internal", "commitment": "client"}.get(
            destination or "", destination
        ),
        "review": new.get("review"),
        "correction": None,
        "volume": None if volume is None else ("one" if volume == "few" else "tens"),
        "data": None if allowed is None else ("red" if allowed == "no" else "orange"),
        "commitment": (
            "person"
            if person == "yes"
            else (
                "commitment"
                if destination == "commitment"
                else None if person is None else "none"
            )
        ),
    }


def upgrade() -> None:
    connection = op.get_bind()
    rows = connection.execute(
        sa.text("SELECT id, qualification, checkpoint FROM usage_cases")
    ).mappings()
    for row in list(rows):
        qualification = dict(row["qualification"] or {})
        checkpoint = dict(row["checkpoint"] or {})
        old = dict(checkpoint.get("answers") or {})
        for key, value in (qualification.pop("presumed", None) or {}).items():
            if old.get(key) is None:
                old[key] = value
        qualification.pop("risk", None)
        checkpoint["answers"] = to_v1(old)
        connection.execute(
            sa.text(
                "UPDATE usage_cases SET qualification = CAST(:q AS JSONB),"
                " checkpoint = CAST(:c AS JSONB) WHERE id = :id"
            ),
            {
                "q": json.dumps(qualification),
                "c": json.dumps(checkpoint),
                "id": row["id"],
            },
        )


def downgrade() -> None:
    connection = op.get_bind()
    rows = connection.execute(
        sa.text("SELECT id, checkpoint FROM usage_cases")
    ).mappings()
    for row in list(rows):
        checkpoint = dict(row["checkpoint"] or {})
        checkpoint["answers"] = to_old(dict(checkpoint.get("answers") or {}))
        connection.execute(
            sa.text(
                "UPDATE usage_cases SET checkpoint = CAST(:c AS JSONB) WHERE id = :id"
            ),
            {"c": json.dumps(checkpoint), "id": row["id"]},
        )
