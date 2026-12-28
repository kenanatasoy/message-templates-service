# Project rules for coding agents

This repo is built agent-first. These rules are loaded into every agent session.

## What this is
A business-messaging template service: validation rules (`app/domain.py`), persistence
(`app/store.py`, SQLAlchemy 2 on PostgreSQL), a REST API (`app/api.py`, FastAPI) and an
MCP server (`app/mcp_server.py`) exposing the same operations as LLM-callable tools.

## Rules
- `app/domain.py` stays pure: no I/O, no framework imports. Every rule returns a `Violation`
  with a stable snake_case `rule` id. Never rename an existing rule id (clients match on it).
- A new or changed rule needs, in the same change: a unit test in `tests/test_domain.py`
  AND at least two eval cases in `evals/cases.jsonl` (one that breaks it, one near-miss that passes).
- REST and MCP must expose the same behaviour. If you add an operation to one, add it to the other
  and to `tests/test_api_and_mcp.py`.
- No new dependency without a one-line reason in the PR description.
- Don't weaken a test or an eval case to make it pass. If an expectation looks wrong, stop and say why.

## Definition of done
`ruff check .`, `ruff format --check .`, `pytest -q` and `python -m evals.run_evals` all pass.
The Stop hook runs these; if it blocks you, fix the cause instead of working around it.
Before finishing, ask the `reviewer` agent to review the diff and address what it finds.
