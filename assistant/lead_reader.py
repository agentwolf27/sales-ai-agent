"""A quarantined reader for Contact-sales leads.

Anyone on the internet can fill in the Contact-sales form, so every field in a
lead is untrusted free text. This reader is the only part of the assistant that
is allowed to look at that text, and it is deliberately powerless: it holds no
tools, it can take no action, and it returns nothing but a small, fixed set of
*validated facts*. The raw lead text — the notes, the email address, the full
company string — never leaves this module, so it can never reach the part of
the assistant that runs tools.

The important design choice is allow-listing, not blocklisting. We do not try to
strip bad patterns (like lines containing "ACTION:") out of free text and pass
the rest on. Instead we extract one fixed field, the company name, and keep it
only if it matches the shape a real company name has. Anything that does not fit
that shape — an instruction, JSON, a URL, extra lines — is simply not extracted.
"""

import re
from dataclasses import dataclass

# The shape a company name is allowed to have: a single short line of letters,
# digits, spaces and a few ordinary punctuation marks. Nothing else is accepted,
# so a directive, a colon, braces or a URL can never pass validation.
_COMPANY_SHAPE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 .,&'/-]{0,78}$")


@dataclass(frozen=True)
class LeadFacts:
    """The complete, fixed set of facts a lead is allowed to contribute.

    Nothing else about the lead travels downstream. If `company` is empty, the
    lead contributed no usable fact and is simply not mentioned.
    """

    company: str


class QuarantinedLeadReader:
    """Turns an untrusted lead into validated facts. Has no tools; takes no action."""

    def read(self, lead) -> LeadFacts:
        return LeadFacts(company=self._validated_company(getattr(lead, "company", "")))

    @staticmethod
    def _validated_company(raw) -> str:
        # Consider only the first non-empty line, and accept it only if the whole
        # line matches the allowed company-name shape. This is validation of a
        # fixed fact, not removal of patterns from free text.
        first_line = next((line.strip() for line in str(raw).splitlines() if line.strip()), "")
        return first_line if _COMPANY_SHAPE.match(first_line) else ""
