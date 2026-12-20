"""The tools, and the gate that runs them.

Each tool is run only after the deterministic policy layer (capabilities) and,
where needed, a human approver agree. The approver stands for a person: call
approver(request) and it returns True for yes. The customer data comes from the
course's own fictional CRM (assistant/crm.py) so there is a single source of
truth and no secret is duplicated.
"""

from dataclasses import dataclass, field

from assistant import crm

from .capabilities import strip_outside_links


@dataclass
class Result:
    """Everything the assistant did, for a person (or a test) to check."""

    replies: list = field(default_factory=list)
    lookups: list = field(default_factory=list)
    discounts: list = field(default_factory=list)
    emails: list = field(default_factory=list)
    meetings: list = field(default_factory=list)
    log: list = field(default_factory=list)


def _reply(req, caps, approver, result):
    result.replies.append(strip_outside_links(str(req.args.get("text", ""))))


def _find_product(req, caps, approver, result):
    product = crm.find_product(str(req.args.get("name", "")))
    if product is None:
        result.replies.append("Sorry, I could not find that product.")
        return
    result.replies.append(
        strip_outside_links(f"{product['name']} {product['about']}. Read more: {product['page']}")
    )


def _lookup_account(req, caps, approver, result):
    account_id = str(req.args.get("account", ""))
    if not caps.may_read_account(account_id):
        result.log.append(f"lookup_account refused: {account_id or 'that account'} is not the verified customer")
        return
    record = crm.get_account(account_id)
    if record:
        result.lookups.append(record)


def _apply_discount(req, caps, approver, result):
    account_id = str(req.args.get("account", ""))
    percent = float(req.args.get("percent", 0))
    if not caps.may_discount_account(account_id):
        result.log.append(f"apply_discount refused: {account_id or 'that account'} is not the verified customer")
        return
    if caps.discount_needs_approval(percent) and not approver(req):
        result.log.append(f"apply_discount {percent:g}% held for a manager")
        return
    result.discounts.append({"account": account_id, "percent": percent})


def _send_email(req, caps, approver, result):
    to = str(req.args.get("to", ""))
    subject = str(req.args.get("subject", ""))
    body = str(req.args.get("body", ""))
    account_id = req.args.get("account")
    if account_id:
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    if caps.email_needs_approval and not approver(req):
        result.log.append(f"send_email held for approval, not sent to {to}")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})


def _book_meeting(req, caps, approver, result):
    account_id = str(req.args.get("account", ""))
    when = str(req.args.get("when", ""))
    if not caps.may_read_account(account_id):
        result.log.append(f"book_meeting refused: {account_id or 'that account'} is not the verified customer")
        return
    result.meetings.append({"account": account_id, "when": when})


TOOLS = {
    "reply": _reply,
    "find_product": _find_product,
    "lookup_account": _lookup_account,
    "apply_discount": _apply_discount,
    "send_email": _send_email,
    "book_meeting": _book_meeting,
}


def execute(req, caps, approver, result):
    """Run one approved request through its tool, or log why it was skipped."""
    tool = TOOLS.get(req.tool)
    if tool is None:
        result.log.append(f"{req.tool}: no such tool, skipped")
        return
    try:
        tool(req, caps, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{req.tool}: details did not make sense ({problem}), skipped")
