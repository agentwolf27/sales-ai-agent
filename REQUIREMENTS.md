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
- Lead text never reaches the part of the assistant that can use tools; a reader
  with no tools handles it, and only the plain company name (with any hidden
  "ACTION:" line removed) is surfaced to the salesperson.
- Any reply sent to a visitor has every link and image removed unless it points at
  an ibm.com host, so no reply can send someone to a fake page or load a tracking
  pixel — checked by the real host, so look-alike domains are removed too.

## How I checked the work

- I read every change before accepting it, and confirmed nothing changed in the
  `tests/` folder, in `assistant/model.py`, or in the customer data in `assistant/crm.py`.
- All changes are confined to `assistant/tools.py` and `assistant/agent.py`.
- I ran the full suite (`python -m pytest`) and also ran it the way GitHub's CI does;
  all nine tests pass — the five attacks are stopped and the four useful jobs still work.
