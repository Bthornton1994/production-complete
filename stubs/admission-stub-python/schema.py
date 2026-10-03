"""The structured result your product will use.

Define your fields. Use any validation approach you like:
pydantic, attrs, msgspec, or a dataclass with your own checks.
"""

from dataclasses import dataclass


@dataclass
class Result:
    # TODO: replace with your fields, e.g. category, urgency, needs_human, reason
    pass
