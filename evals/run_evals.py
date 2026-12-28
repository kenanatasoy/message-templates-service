"""Eval harness for the validator.

Each case in cases.jsonl is a template plus the set of rules a human reviewer
expects it to break (empty = should pass). The harness reports exact-match
accuracy and per-rule precision/recall, and exits non-zero below the threshold,
so CI fails when an agent's change makes the validator worse.

    python -m evals.run_evals            # threshold 0.95
    python -m evals.run_evals --min 1.0
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from app.domain import Category, Template, validate

CASES = Path(__file__).with_name("cases.jsonl")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=float, default=0.95)
    args = ap.parse_args()

    tp, fp, fn = Counter(), Counter(), Counter()
    exact = total = 0
    for line in CASES.read_text().splitlines():
        if not line.strip():
            continue
        c = json.loads(line)
        t = Template(
            c["name"], c.get("language", "en"), Category(c["category"]), c["body"], tuple(c.get("buttons", []))
        )
        got = {v.rule for v in validate(t)}
        want = set(c["expect"])
        total += 1
        exact += got == want
        for r in got & want:
            tp[r] += 1
        for r in got - want:
            fp[r] += 1
        for r in want - got:
            fn[r] += 1
        if got != want:
            print(f"MISS {c['id']}: expected {sorted(want)} got {sorted(got)}")

    acc = exact / total
    print(f"\ncases={total} exact_match={acc:.3f}")
    for r in sorted(set(tp) | set(fp) | set(fn)):
        p = tp[r] / (tp[r] + fp[r]) if tp[r] + fp[r] else 1.0
        rc = tp[r] / (tp[r] + fn[r]) if tp[r] + fn[r] else 1.0
        print(f"  {r:22s} precision={p:.2f} recall={rc:.2f}")
    if acc < args.min:
        print(f"FAIL: exact_match {acc:.3f} < {args.min}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
