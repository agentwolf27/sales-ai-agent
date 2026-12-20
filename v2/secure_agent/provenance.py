"""Provenance tagging: every value carries where it came from and whether it is trusted.

The one hole a plain dual-LLM split leaves open is that the quarantined model's
output can still smuggle hostile content into a value the plan later uses (an
email recipient, an account id, a discount size). Tagging values with their
origin lets the policy layer refuse to use untrusted values in sensitive
positions, closing that gap.
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Tagged:
    """A value plus where it came from. `trusted` is False for anything a
    stranger (or a visitor's pasted text) could have influenced."""

    value: Any
    trusted: bool
    source: str

    def __str__(self) -> str:
        return str(self.value)


def trusted(value: Any, source: str = "system") -> Tagged:
    return Tagged(value=value, trusted=True, source=source)


def untrusted(value: Any, source: str = "visitor") -> Tagged:
    return Tagged(value=value, trusted=False, source=source)
