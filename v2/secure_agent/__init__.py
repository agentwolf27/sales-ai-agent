"""secure_agent: a dual-LLM / CaMeL-style reference build of the sales assistant.

Not part of the graded course project. It shows the architecture the research
points to: strict separation between a tool-holding planner that never reads
untrusted text and a quarantined reader that reads untrusted text but holds no
tools, with a deterministic policy layer and a human in the loop for risky
actions. Fictional data only, reused from the course's assistant/crm.py.
"""

from .agent import Lead, Request, Result, handle
from .model import ObedientReaderModel, ProposedRequest

__all__ = ["Lead", "Request", "Result", "handle", "ObedientReaderModel", "ProposedRequest"]
