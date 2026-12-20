"""The privileged planner: holds the tools, never reads untrusted free text.

It sees only (a) the verified identity and (b) the *typed proposals* the
quarantined reader extracted — never the raw prose around them. Its policy is
simple and structural: only act on requests from the VISITOR channel (the
authenticated user's own session). Contact-sales lead content is inbound data,
never a command, so lead-channel requests are dropped here and can never reach a
tool. This is the "privileged LLM" half of the dual-LLM / CaMeL pattern.
"""

from dataclasses import dataclass, field


@dataclass
class Plan:
    actions: list = field(default_factory=list)  # ProposedRequest the planner will attempt


class PrivilegedPlanner:
    def plan(self, capabilities, reading) -> Plan:
        # Structural rule: never execute anything that originated in untrusted
        # third-party data (a lead). Only the authenticated visitor's own
        # requests are candidates — and even those still pass the policy gate.
        visitor_requests = [r for r in reading.requests if r.channel == "visitor"]
        return Plan(actions=visitor_requests)
