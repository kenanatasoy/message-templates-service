# message-templates-service

A small Python service for business-messaging templates: it validates templates against
platform-style rules, stores them in PostgreSQL, renders them with parameters, and exposes
the same operations both as a **REST API** (FastAPI) and as an **MCP server**, so an LLM agent
can create and fix templates through tool calls.

It is also a working example of **how I build with agents**: the repo carries the agent setup
it was built with — project rules, hooks, a review agent, a skill and an eval gate.

## How it is built (agent setup)

| Piece | File | What it does |
|---|---|---|
| Project rules | [`CLAUDE.md`](CLAUDE.md) | Architecture boundaries, "rule change = test + eval cases", REST/MCP parity, definition of done |
| Hooks | [`.claude/settings.json`](.claude/settings.json) | After every edit: ruff fix + format. On stop: the quality gate below must pass, or the agent is sent back to fix the cause |
| Quality gate | [`.claude/hooks/quality-gate.sh`](.claude/hooks/quality-gate.sh) | lint, format check, tests, eval threshold |
| Review agent | [`.claude/agents/reviewer.md`](.claude/agents/reviewer.md) | Reviews each diff like a senior engineer, flags tests that only pass, ends with `ship` / `fix first` |
| Skill | [`.claude/skills/add-validation-rule`](.claude/skills/add-validation-rule/SKILL.md) | The repeatable path for adding a rule: eval cases first, then code, test, review |
| Eval harness | [`evals/`](evals) | Labelled template cases; reports exact match and per-rule precision/recall; CI fails below 0.95 |
| Permissions | `.claude/settings.json` | Agent may run tests and read diffs; `git push` is denied — a human pushes |

The loop: write the rule in one sentence → agent adds eval cases first → implements → hooks
lint and test → reviewer agent checks the diff → I review and push.

## Rules checked

`name_format`, `language_format`, `body_empty`, `body_too_long` (1024), `placeholder_sequence`
({{1}}, {{2}}… without gaps), `placeholder_edge`, `placeholder_adjacent`, `placeholder_density`,
`too_many_buttons` (3), `button_text` (1–25 chars), `duplicate_buttons`,
`auth_no_urls`, `auth_one_code` (authentication templates carry exactly one code).

## API

| Method | Path | |
|---|---|---|
| POST | `/templates/validate` | validate without storing |
| POST | `/templates` | validate + store (422 with violations, 409 on duplicate) |
| GET | `/templates?category=` | list |
| GET | `/templates/{name}?language=` | get one |
| POST | `/templates/{name}/render` | fill placeholders |

MCP tools (Streamable HTTP): `validate_template`, `create_template`, `list_templates`, `render_template`.

## Run

```bash
docker compose up --build          # PostgreSQL + API on :8000 + MCP server on :8001/mcp
# or locally
pip install ".[dev]"
uvicorn app.api:app --reload
python -m app.mcp_server
```

## Test

```bash
pytest -q
python -m evals.run_evals
```

CI runs lint, the tests on SQLite and on PostgreSQL, the eval gate and a Docker build.

Stack: Python 3.12 · FastAPI · Pydantic 2 · SQLAlchemy 2 · PostgreSQL · MCP Python SDK · pytest · ruff · Docker · GitHub Actions
