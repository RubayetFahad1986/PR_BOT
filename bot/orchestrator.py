"""Orchestrator: Explore -> parallel review subagents -> merged report.

Step 9: reviewers are independent, so they run in a thread pool — the same
idea as running parallel Claude Code sessions for long checks.

Usage:
    python -m bot.orchestrator pr.diff          # review a saved diff
    git diff main...HEAD | python -m bot.orchestrator -
"""

import sys
from concurrent.futures import ThreadPoolExecutor

from bot.explore import explore_diff
from bot.reviewers import ALL_REVIEWERS, Finding

SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


def review_diff(diff_text: str) -> list[Finding]:
    ctx = explore_diff(diff_text)
    with ThreadPoolExecutor(max_workers=len(ALL_REVIEWERS)) as pool:
        results = pool.map(lambda r: r.review(ctx), ALL_REVIEWERS)
    findings = [f for batch in results for f in batch]
    findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.file, f.line))
    return findings


def format_report(diff_text: str) -> str:
    ctx = explore_diff(diff_text)
    findings = review_diff(diff_text)
    lines = ["## 🤖 PR Review Bot", "", ctx.summary(), ""]
    if not findings:
        lines.append("✅ No issues found. LGTM!")
    else:
        errors = sum(1 for f in findings if f.severity == "error")
        lines.append(f"Found **{len(findings)}** issue(s), {errors} blocking:")
        lines += ["", *(f"- {f.format()}" for f in findings)]
    return "\n".join(lines)


def main() -> int:
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    source = sys.argv[1] if len(sys.argv) > 1 else "-"
    diff = sys.stdin.read() if source == "-" else open(source, encoding="utf-8").read()
    print(format_report(diff))
    has_errors = any(f.severity == "error" for f in review_diff(diff))
    return 1 if has_errors else 0


if __name__ == "__main__":
    sys.exit(main())
