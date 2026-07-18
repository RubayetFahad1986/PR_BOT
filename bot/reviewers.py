"""Review subagents (Step 5).

Each reviewer is deliberately narrow (one concern each) so its findings stay
sharp and verifiable. Every reviewer takes the Explore subagent's PRContext
— never the raw repo — and returns structured Finding objects.
"""

import re
from dataclasses import dataclass

from bot.explore import PRContext


@dataclass
class Finding:
    reviewer: str
    severity: str  # "error" | "warning" | "info"
    file: str
    line: int
    message: str

    def format(self) -> str:
        return f"[{self.severity.upper()}] {self.file}:{self.line} ({self.reviewer}) {self.message}"


class LogicReviewer:
    """Flags likely logic errors in added lines."""

    name = "logic"

    PATTERNS = [
        (
            re.compile(r"if\s+.*=[^=]"),
            "assignment inside if condition (did you mean ==?)",
        ),
        (re.compile(r"/\s*len\(.*\)"), "division by len() — guard against empty input"),
        (
            re.compile(r"/\s*\w+\b(?!.*ZeroDivision)"),
            "division — verify the denominator can never be zero",
        ),
        (
            re.compile(r"except\s*:\s*$"),
            "bare except swallows all errors including KeyboardInterrupt",
        ),
        (re.compile(r"==\s*None|!=\s*None"), "compare to None with 'is' / 'is not'"),
    ]

    def review(self, ctx: PRContext) -> list[Finding]:
        findings = []
        for f in ctx.files:
            if f.is_test_file:
                continue
            for lineno, line in f.added_lines:
                for pattern, msg in self.PATTERNS:
                    if pattern.search(line):
                        findings.append(
                            Finding(self.name, "warning", f.path, lineno, msg)
                        )
                        break
        return findings


class SecurityReviewer:
    """Flags security problems: secrets, injection, dangerous calls."""

    name = "security"

    PATTERNS = [
        (
            re.compile(
                r"(api[_-]?key|password|secret|token)\s*=\s*['\"][^'\"]+['\"]", re.I
            ),
            "hardcoded secret — move to environment variables",
        ),
        (
            re.compile(r"\beval\s*\(|\bexec\s*\("),
            "eval/exec on dynamic input is dangerous",
        ),
        (
            re.compile(r"subprocess\..*shell\s*=\s*True"),
            "shell=True allows command injection",
        ),
        (
            re.compile(r"pickle\.loads?\("),
            "unpickling untrusted data allows code execution",
        ),
        (
            re.compile(
                r"(SELECT|INSERT|UPDATE|DELETE).*(%s|\+|\bformat\b|f['\"])", re.I
            ),
            "possible SQL injection — use parameterized queries",
        ),
    ]

    def review(self, ctx: PRContext) -> list[Finding]:
        findings = []
        for f in ctx.files:
            for lineno, line in f.added_lines:
                for pattern, msg in self.PATTERNS:
                    if pattern.search(line):
                        findings.append(
                            Finding(self.name, "error", f.path, lineno, msg)
                        )
        return findings


class TestCoverageReviewer:
    """Flags PRs that change source code without touching any tests."""

    name = "test-coverage"

    def review(self, ctx: PRContext) -> list[Finding]:
        if ctx.touches_source and not ctx.touches_tests:
            return [
                Finding(
                    self.name,
                    "warning",
                    ctx.files[0].path,
                    0,
                    "source changed but no test file was added or updated",
                )
            ]
        return []


class StyleReviewer:
    """Flags style problems: long lines, prints, TODOs left in."""

    name = "style"

    def review(self, ctx: PRContext) -> list[Finding]:
        findings = []
        for f in ctx.files:
            for lineno, line in f.added_lines:
                if len(line) > 100:
                    findings.append(
                        Finding(
                            self.name,
                            "info",
                            f.path,
                            lineno,
                            f"line is {len(line)} chars (limit 100)",
                        )
                    )
                if re.search(r"^\s*print\(", line) and not f.is_test_file:
                    findings.append(
                        Finding(
                            self.name,
                            "info",
                            f.path,
                            lineno,
                            "stray print() — use logging instead",
                        )
                    )
                if "TODO" in line or "FIXME" in line:
                    findings.append(
                        Finding(
                            self.name,
                            "info",
                            f.path,
                            lineno,
                            "unresolved TODO/FIXME in the diff",
                        )
                    )
        return findings


ALL_REVIEWERS = [
    LogicReviewer(),
    SecurityReviewer(),
    TestCoverageReviewer(),
    StyleReviewer(),
]
