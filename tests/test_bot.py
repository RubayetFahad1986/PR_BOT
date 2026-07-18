"""TDD tests for the PR review bot (Step 7).

These tests were written FIRST and define correct bot behavior; the bot was
then built until they passed. buggy_pr.diff contains known planted bugs the
bot MUST flag; clean_pr.diff must pass cleanly.
"""

from pathlib import Path

import pytest

from bot.explore import explore_diff
from bot.orchestrator import format_report, review_diff

FIXTURES = Path(__file__).parent / "fixtures"
BUGGY = (FIXTURES / "buggy_pr.diff").read_text()
CLEAN = (FIXTURES / "clean_pr.diff").read_text()


# ---- Explore subagent (Step 4) ----

def test_explore_finds_changed_files():
    ctx = explore_diff(BUGGY)
    assert [f.path for f in ctx.files] == ["sample_project/stats.py"]


def test_explore_classifies_test_files():
    ctx = explore_diff(CLEAN)
    assert ctx.touches_source and ctx.touches_tests


def test_explore_summary_is_compact():
    """Context management (Step 6): summary stays tiny regardless of PR size."""
    summary = explore_diff(BUGGY).summary()
    assert len(summary.splitlines()) <= 1 + len(explore_diff(BUGGY).files)


# ---- Review subagents (Step 5) ----

def _messages(diff):
    return " | ".join(f.message for f in review_diff(diff))


def test_flags_hardcoded_secret():
    assert "hardcoded secret" in _messages(BUGGY)


def test_flags_unsafe_pickle():
    assert "unpickling" in _messages(BUGGY)


def test_flags_division_by_len():
    assert "len()" in _messages(BUGGY)


def test_flags_missing_tests():
    assert "no test file" in _messages(BUGGY)


def test_flags_stray_print_and_todo():
    msgs = _messages(BUGGY)
    assert "print()" in msgs and "TODO" in msgs


def test_security_findings_are_blocking_errors():
    assert any(f.severity == "error" for f in review_diff(BUGGY))


def test_clean_pr_has_no_errors():
    assert not any(f.severity == "error" for f in review_diff(CLEAN))


def test_clean_pr_with_tests_not_flagged_for_coverage():
    assert "no test file" not in _messages(CLEAN)


# ---- Report format (Step 10 posts this as the PR comment) ----

def test_report_is_markdown_with_counts():
    report = format_report(BUGGY)
    assert report.startswith("## 🤖 PR Review Bot")
    assert "issue(s)" in report


def test_clean_report_says_lgtm():
    assert "LGTM" in format_report(CLEAN)
