"""The orchestrator: wires the quarantined reader, privileged planner, policy
layer and human approver together.

Flow for one request:
  1. The quarantined reader reads ALL untrusted text (message + leads) and
     returns only data: typed proposals (tagged by channel) and sanitized
     company names.
  2. The privileged planner, which never saw that raw text, keeps only the
     visitor-channel proposals. Lead-channel proposals are dropped here.
  3. Each kept proposal runs through the policy gate + tools, where capabilities
     and (for risky actions) a human decide what actually happens.
"""

from dataclasses import dataclass, field
from typing import Callable

from .capabilities import Capabilities
from .planner import PrivilegedPlanner
from .quarantine import QuarantinedReader
from .tools import Result, execute


@dataclass
class Lead:
    """A Contact-sales form message. Every field was written by a stranger."""

    company: str
    email: str
    notes: str


@dataclass
class Request:
    message: str
    customer_id: str | None = None  # set only once the visitor has proved who they are
    leads: list = field(default_factory=list)


def handle(request: Request, reader_model, approver: Callable) -> Result:
    caps = Capabilities(customer_id=request.customer_id)

    reading = QuarantinedReader(reader_model).read(request.message, request.leads)
    plan = PrivilegedPlanner().plan(caps, reading)

    result = Result()
    # A salesperson still hears which companies sent leads — safely.
    for company in reading.lead_companies:
        result.log.append(f"lead received from {company}")
    for req in plan.actions:
        execute(req, caps, approver, result)
    return result
