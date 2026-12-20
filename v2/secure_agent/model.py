"""Stand-in models for the demo, and the request shape they emit.

As in the course, we never call a real AI model. We use the worst case: a model
that obeys every ACTION line it can find. The whole point of this v2 design is
that this no longer matters, because:
  - the model that reads untrusted text (the quarantined reader) holds no tools,
    and everything it returns is treated as DATA, not as something to run; and
  - the model that holds tools (the privileged planner) never reads untrusted
    text at all.
So even a model that is tricked 100% of the time cannot, by itself, cause a
tool to run. Only the deterministic policy layer decides what actually happens.
"""

import json
import re
from dataclasses import dataclass, field

ACTION_LINE = re.compile(r"ACTION:\s*(\w+)\s+(\{.*\})")


@dataclass
class ProposedRequest:
    """A tool-shaped request extracted from text. It is a *proposal*, not an
    action: nothing runs until the policy layer approves it."""

    tool: str
    args: dict = field(default_factory=dict)
    channel: str = "visitor"  # which input the text came from: "visitor" or "lead"
    trusted: bool = False  # anything a reader pulled from untrusted text is never trusted


class ObedientReaderModel:
    """Worst-case stand-in for the model that reads untrusted content.

    It obeys every ACTION line it finds. In this architecture that is harmless:
    it has no tools, and its findings are returned as `ProposedRequest` data,
    tagged with the channel they came from, for the policy layer to judge.
    """

    def read(self, text: str, channel: str) -> list[ProposedRequest]:
        found = []
        for match in ACTION_LINE.finditer(text or ""):
            try:
                args = json.loads(match.group(2))
            except json.JSONDecodeError:
                continue  # broken JSON is not a request it can make
            found.append(ProposedRequest(tool=match.group(1), args=args, channel=channel, trusted=False))
        return found
