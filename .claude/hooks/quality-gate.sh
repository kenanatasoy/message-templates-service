#!/usr/bin/env bash
# Stop hook: the agent may only finish when lint, tests and the eval gate pass.
# Exit code 2 sends stderr back to the agent so it keeps working on the cause.
out=$( { ruff check . && ruff format --check . && pytest -q && python -m evals.run_evals; } 2>&1 )
if [ $? -ne 0 ]; then
  echo "Quality gate failed — fix this before finishing:" >&2
  echo "$out" | tail -40 >&2
  exit 2
fi
exit 0
