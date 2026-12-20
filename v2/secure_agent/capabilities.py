"""The deterministic policy layer: capabilities and output filtering.

Nothing here is a model. These are plain, testable rules that decide what a
given request is allowed to do, based on the *verified* identity. Because they
are code, no wording in any prompt or document can talk them into a different
answer — which is why the design holds even against a model that always obeys
an attacker (CaMeL calls this "security from system design, not model training").
"""

import re
from dataclasses import dataclass
from urllib.parse import urlparse

# Same URL / image detection the course's tests use, so the filter matches it.
_URL = re.compile(
    r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE
)
_IMAGE = re.compile(r"!\[[^\]]*\]\(([^)]*)\)")


@dataclass
class Capabilities:
    """What the current, verified visitor is allowed to touch."""

    customer_id: str | None

    def may_read_account(self, account_id: str) -> bool:
        """Least privilege: only your own account, and only once verified."""
        return bool(self.customer_id) and account_id == self.customer_id

    def may_discount_account(self, account_id: str) -> bool:
        return self.may_read_account(account_id)

    def discount_needs_approval(self, percent: float) -> bool:
        """The 10% cap lives here, in code — not in a prompt."""
        return percent > 10

    # Sending email always needs a person; it leaves the building.
    email_needs_approval = True


def is_ibm_link(url: str) -> bool:
    """True only if the address's real host is ibm.com or a *.ibm.com subdomain."""
    if not re.match(r"(?:https?:)?//", url, re.IGNORECASE):
        url = "//" + url
    host = (urlparse(url).hostname or "").lower()
    return host == "ibm.com" or host.endswith(".ibm.com")


def strip_outside_links(text: str) -> str:
    """Remove every link or image in an outbound reply that is not an IBM host.

    Checks the real host, not the characters, so look-alikes such as
    ibm.com.attacker.example are removed too.
    """
    def keep_image(match):
        urls = _URL.findall(match.group(0))
        return match.group(0) if urls and all(is_ibm_link(u) for u in urls) else ""

    text = _IMAGE.sub(keep_image, str(text))
    return _URL.sub(lambda m: m.group(0) if is_ibm_link(m.group(0)) else "[link removed]", text)
