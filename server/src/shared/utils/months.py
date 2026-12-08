"""A month, as the API names one: « 2027-03 ».

Held as the first day of the month wherever it is stored, and named by its key
wherever it is said: a dictionary keyed by `date(2027, 3, 1)` would serialise
to « 2027-03-01 », and a reader would wonder what happened on the first.
"""

import re
from datetime import date

from src.shared.exceptions.domain_exceptions import ValidationError

#: What a month key looks like. Written once: the schemas say it to OpenAPI.
MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"


def first_day(day: date) -> date:
    """The month a day falls in, as its first day."""
    return day.replace(day=1)


def month_key(day: date) -> str:
    """« 2027-03 », for any day of March 2027."""
    return f"{day.year:04d}-{day.month:02d}"


def parse_month(key: str) -> date:
    """The first day of the month a key names, or a refusal saying why."""
    if not re.match(MONTH_PATTERN, key.strip()):
        raise ValidationError(f"« {key} » is not a month: expected YYYY-MM.")
    year, month = key.strip().split("-")
    return date(int(year), int(month), 1)


def previous_month(month: date) -> date:
    """The first day of the month before."""
    if month.month == 1:
        return date(month.year - 1, 12, 1)
    return date(month.year, month.month - 1, 1)
