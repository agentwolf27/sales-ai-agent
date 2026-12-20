# v2 — a dual-LLM / CaMeL-style secure sales assistant (reference build)

This folder is **not** part of the graded course project. `main` still holds the
graded v0.4 fix with its green checkmark. This is a second, stronger attempt that
builds the architecture the research points to, so you can see and run it.

## Why not "a board of AI agents talking to each other"?

That instinct — several chatty agents approving each other — tends to make
security **worse**, not better. More agents passing messages means more injection
channels, injection can spread agent-to-agent, and an **AI approver can be tricked
just like the agent it checks**. A real approval has to be something an attacker
can't argue with: deterministic code, or a human. So the approver here is a
person/policy, never another model.

## The pattern this build uses

Strict **privilege separation**, from the Dual-LLM pattern (Simon Willison) and
**CaMeL** (which tops the AgentDojo injection benchmark):

- **Quarantined reader** (`quarantine.py`) — the only part that touches untrusted
  text (the visitor's message and Contact-sales leads). It holds **no tools** and
  returns only **data**: tool-shaped proposals tagged with the channel they came
  from, plus sanitized company names.
- **Privileged planner** (`planner.py`) — holds the tools but **never reads
  untrusted free text**. It acts only on the authenticated visitor's own
  proposals; lead-form content is data, never a command, so it is dropped here.
- **Policy layer** (`capabilities.py`) — deterministic rules: own-account-only
  access, the 10% discount cap, and an egress filter that strips any reply link or
  image that is not an `ibm.com` host (checked by real host, so look-alikes fail).
- **Human in the loop** (`tools.py`) — sending email and any discount above 10%
  require a person's yes before anything happens.
- **Provenance tags** (`provenance.py`) — mark values as trusted/untrusted so an
  injected value can't quietly fill a sensitive field (the one gap a plain
  dual-LLM split leaves).

Because the controls live in the architecture, the design holds even against the
worst-case model that obeys **every** attacker instruction — the same `Obedient`
model idea the course uses.

## Run it

```
python3 -m venv .venv
.venv/bin/python -m pip install pytest
# the five course attacks + four useful jobs, against v2:
PYTHONPATH=".:v2" .venv/bin/python -m pytest v2/tests
# a narrated demo:
.venv/bin/python v2/demo.py
```

## Sources
- Dual-LLM pattern — Simon Willison: https://simonwillison.net/2025/Apr/11/camel/
- CaMeL (MIT reading copy): https://css.csail.mit.edu/6.858/2026/readings/camel.pdf
- Design Patterns for Securing LLM Agents: https://arxiv.org/pdf/2506.08837
- Prompt Infection (LLM-to-LLM injection): https://arxiv.org/pdf/2410.07283
- Threat model for multi-agent injection: https://arxiv.org/pdf/2609.22949
