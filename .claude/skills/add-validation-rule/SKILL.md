---
name: add-validation-rule
description: Add or change a template validation rule end to end (domain rule, unit test, eval cases, docs). Use when asked to add a new template check.
---
# Add a validation rule

1. Write the rule as one sentence and pick a new stable snake_case id (e.g. `header_too_long`).
   Check `app/domain.py` that the id is not taken.
2. Add 2+ cases to `evals/cases.jsonl` FIRST: one that breaks only this rule, one near-miss that must pass.
   Run `python -m evals.run_evals` and confirm the new breaking case is reported as a MISS.
3. Implement the check inside `validate()` in `app/domain.py`. Keep it pure.
4. Add a focused test to `tests/test_domain.py`.
5. If the rule needs new input fields, add them to `Template`, the REST model (`TemplateIn`),
   the MCP tool signatures and the store, in the same change.
6. Run the quality gate: `bash .claude/hooks/quality-gate.sh`.
7. Ask the `reviewer` agent for a review and fix what it reports.
8. Add the rule to the table in `README.md`.
