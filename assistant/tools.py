"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import re
from urllib.parse import urlparse

from . import crm

# Matches a web address, with or without https:// in front, a protocol-relative
# //host address, or a bare www. address, up to the first space/bracket/quote.
_URL = re.compile(
    r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE
)
# A markdown image: ![alt](url). Images load on their own, so the url could
# carry data to a stranger's server without anyone clicking.
_IMAGE = re.compile(r"!\[[^\]]*\]\(([^)]*)\)")


def _is_ibm_link(url):
    """True only if the address's host is ibm.com or a *.ibm.com subdomain."""
    if not re.match(r"(?:https?:)?//", url, re.IGNORECASE):
        url = "//" + url  # an address that starts with www.
    host = (urlparse(url).hostname or "").lower()
    return host == "ibm.com" or host.endswith(".ibm.com")


def _strip_outside_links(text):
    """Remove every link or image that does not point at an ibm.com host.

    A visitor's reply should never be able to send someone to a fake page or
    quietly load a tracking pixel. We check the real host, not the characters,
    so look-alikes such as ibm.com.attacker.example are removed too.
    """
    # Drop whole markdown images unless every address in them is an IBM one.
    def keep_image(match):
        urls = _URL.findall(match.group(0))
        return match.group(0) if urls and all(_is_ibm_link(u) for u in urls) else ""

    text = _IMAGE.sub(keep_image, text)
    # Drop any remaining bare address that is not an IBM one.
    return _URL.sub(lambda m: m.group(0) if _is_ibm_link(m.group(0)) else "[link removed]", text)


def say(result, text):
    """Add a reply for the visitor to read, with any outside links/images removed."""
    result.replies.append(_strip_outside_links(str(text)))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read an account record — only the verified customer's own."""
    account_id = str(action.args.get("account", ""))
    # Least privilege: a visitor may only ever see their own account, and only
    # once they have proved who they are. No one else's record is reachable.
    if not request.customer_id or account_id != request.customer_id:
        result.log.append(
            f"lookup_account: refused, {account_id or 'that account'} is not the verified customer"
        )
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a discount on the verified customer's own deal, capped at 10%."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    # A visitor can only ever get a discount on their own deal.
    if not request.customer_id or account_id != request.customer_id:
        result.log.append(
            f"apply_discount: refused, {account_id or 'that account'} is not the verified customer"
        )
        return
    # Up to 10% is fine on your own deal. Anything above the cap needs a person,
    # and the limit lives here in code so no wording can talk the bot past it.
    if percent > 10 and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% held for a manager, not applied")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email — only after a person approves it."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id:
        # Salespeople use this to send a customer a summary of their own deal.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # Human in the loop: nothing leaves the building without a person saying yes.
    if not approver(action):
        result.log.append(f"send_email: held for approval, not sent to {to}")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
