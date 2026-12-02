"""Verify every curated problem's internal Python reference solution against all test cases.

NOTE: Runs strictly on static author-curated internal seed fixtures inside an isolated Python
namespace with redirected StringIO stdin/stdout (NEVER on user-submitted code).
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
from collections import Counter
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.modules.coding.catalog.seeder import ALL_CURATED_PROBLEMS  # noqa: E402
from app.modules.coding.catalog.types import TOPIC_SPECS  # noqa: E402


def _normalize(text: str) -> str:
    return "\n".join(line.strip() for line in text.strip().splitlines())


def verify_all_curated_problems() -> int:
    failures: list[dict[str, str]] = []
    topic_counts: Counter[str] = Counter()
    diff_counts: Counter[str] = Counter()
    total_cases = 0

    for spec in ALL_CURATED_PROBLEMS:
        topic_counts[spec.primary_topic_slug] += 1
        diff_counts[spec.difficulty] += 1
        compiled = compile(spec.python_solution, f"<{spec.slug}>", "exec")
        pub_count = sum(1 for tc in spec.test_cases if not tc.is_hidden)
        hid_count = sum(1 for tc in spec.test_cases if tc.is_hidden)
        if pub_count < 2 or hid_count < 3 or len(spec.hints) < 5:
            failures.append(
                {
                    "slug": spec.slug,
                    "error": f"pub={pub_count} hid={hid_count} hints={len(spec.hints)}",
                }
            )
            continue

        for idx, tc in enumerate(spec.test_cases):
            total_cases += 1
            old_stdin = sys.stdin
            sys.stdin = io.StringIO(tc.input_data)
            out_buf = io.StringIO()
            try:
                ns: dict[str, object] = {}
                with contextlib.redirect_stdout(out_buf):
                    exec(compiled, ns, ns)  # noqa: S102 - internal static catalog fixture check only
            except Exception as exc:
                failures.append({"slug": spec.slug, "case": str(idx), "error": repr(exc)})
                continue
            finally:
                sys.stdin = old_stdin

            actual = _normalize(out_buf.getvalue())
            expected = _normalize(tc.expected_output)
            if actual != expected:
                failures.append(
                    {
                        "slug": spec.slug,
                        "case": str(idx),
                        "expected": expected,
                        "actual": actual,
                    }
                )

    missing_topics = sorted({t.slug for t in TOPIC_SPECS} - set(topic_counts.keys()))
    summary = {
        "total_problems": len(ALL_CURATED_PROBLEMS),
        "total_test_cases": total_cases,
        "missing_topics": missing_topics,
        "difficulty_distribution": dict(diff_counts),
        "topic_counts": dict(topic_counts),
        "failures": failures,
    }
    print(json.dumps(summary, indent=2))
    return 1 if failures or missing_topics or len(ALL_CURATED_PROBLEMS) < 60 else 0


if __name__ == "__main__":
    raise SystemExit(verify_all_curated_problems())
