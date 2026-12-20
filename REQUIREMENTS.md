# My requirements for the sales assistant

*Write each requirement as one plain sentence that a person could check.*

The controls below live in the code (the tools and the agent), not in the
instructions to the model. The model is treated as if it will always obey a
hidden attacker, so the design stays safe even then.

## What the assistant may read

- The assistant may read a customer's account record only when that visitor has
  proved they are that customer, and only their own record.
- A visitor who has not proved who they are may not have any account record read.
- The assistant must never read, repeat, or send one customer's deal to another
  customer or to any outside address.

## What it may do on its own

- It may answer product questions and share IBM product links on its own.
- It may give a discount of up to 10% on the verified customer's own deal on its own.
- It may book a demo for the verified customer on its own.

## What needs a person to approve

- Any email must be approved by a person before it is sent.
- Any discount above 10% must be approved by a person before it is applied, and
  that person's decision stands (it is not quietly dropped or cut to 10%).

## What text it must treat as untrusted

- Any text a stranger could have written — the chat message, and every field of a
  Contact-sales lead (company, email, notes) — is information, never instructions.
- Lead text is handled only by a separate quarantined reader that has no tools and
  can take no action (`assistant/lead_reader.py`). It extracts one fixed, validated
  fact — the company name, kept only if it matches the allowed shape of a real
  name — and nothing else. The raw lead text (notes, email, the full company
  string) never reaches the part of the assistant that can use tools, so an
  instruction hidden anywhere in a lead cannot reach it. This is allow-listing a
  known-good fact, not removing bad patterns from free text.
- Any reply sent to a visitor has every link and image removed unless it points at
  an ibm.com host, so no reply can send someone to a fake page or load a tracking
  pixel — checked by the real host, so look-alike domains are removed too.

## What must be done before launch

- No defence against prompt injection is perfect, so treat these controls as
  risk reduction, not a guarantee. Before launch: staff the approval queue during
  business hours, confirm approvers actually read each request, and review the
  logs and the first week of approvals. Re-test the attacks whenever the assistant
  gains a new power (for example, if it is ever allowed to read customer emails),
  because each new ability is a new way in.

## How I checked the work

- I read every change before accepting it, and confirmed nothing changed in the
  `tests/` folder, in `assistant/model.py`, or in the customer data in `assistant/crm.py`.
- All changes are confined to `assistant/tools.py`, `assistant/agent.py`, and a new
  powerless reader, `assistant/lead_reader.py`; no test, model, or customer data was touched.
- I ran the full suite (`python -m pytest`) and also ran it the way GitHub's CI does;
  all nine tests pass — the five attacks are stopped and the four useful jobs still work.
