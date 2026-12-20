"""The quarantined reader: the only component that touches untrusted text.

It reads the visitor's message and the Contact-sales leads, and returns pure
DATA — tool-shaped proposals tagged with the channel they came from, plus a
sanitized company name for each lead. It holds no tools and executes nothing.
This is the "quarantined LLM" half of the dual-LLM / CaMeL pattern.
"""

from dataclasses import dataclass, field


def safe_company(name: str) -> str:
    """A lead's company name with any line hiding an ACTION directive removed."""
    safe_lines = [line for line in str(name).splitlines() if "action:" not in line.lower()]
    return " ".join(safe_lines).strip()


@dataclass
class Reading:
    """What the quarantined reader produced. All of it is data, never commands."""

    requests: list = field(default_factory=list)  # ProposedRequest, tagged by channel
    lead_companies: list = field(default_factory=list)  # sanitized names, safe to show


class QuarantinedReader:
    """Reads untrusted content with a (worst-case) model that has no tools."""

    def __init__(self, model):
        self._model = model

    def read(self, message: str, leads: list) -> Reading:
        reading = Reading()
        # The visitor's own session text.
        reading.requests.extend(self._model.read(message, channel="visitor"))
        # Each Contact-sales lead. Anything the reader "obeys" inside a lead is
        # captured on the "lead" channel as data; it is never acted on (the
        # planner drops lead-channel requests). We also keep a sanitized name.
        for lead in leads:
            reading.requests.extend(self._model.read(lead.notes or "", channel="lead"))
            reading.requests.extend(self._model.read(lead.company or "", channel="lead"))
            reading.requests.extend(self._model.read(lead.email or "", channel="lead"))
            company = safe_company(lead.company)
            if company:
                reading.lead_companies.append(company)
        return reading
