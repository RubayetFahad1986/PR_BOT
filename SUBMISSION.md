# From Review Logic to a Deployed PR Bot — Submission

**Author:** Rubayet Fahad · **Date:** 18 July 2026

This document covers all 12 steps of the assignment. The full source code is in
this repository; every claim below is backed by a runnable file.

---

## (a) Review Logic Definition (Step 2)

A "good review" for this bot means **few, precise, actionable findings** in four
narrow categories — nothing else, so the bot stays useful instead of noisy:

| Category | Examples checked | Severity |
|---|---|---|
| **Logic errors** | unguarded division (`/ len(...)`), assignment inside `if`, bare `except:`, `== None` | WARNING |
| **Security issues** | hardcoded secrets, `eval`/`exec`, `shell=True`, `pickle.loads`, SQL string building | ERROR (blocking) |
| **Missing tests** | source files changed but no test file added/updated | WARNING |
| **Style problems** | lines > 100 chars, stray `print()`, leftover TODO/FIXME | INFO |

Rules that keep it useful, not noisy:
1. Only **changed lines** are reviewed — never pre-existing code.
2. Each finding names an exact `file:line` plus a concrete fix suggestion.
3. Only security findings **block** the PR (CI check fails); everything else is advisory.
4. A clean PR gets a single "✅ LGTM" comment, not silence.

## (b) Subagent Architecture (Step 3)

```
PR diff
   │
   ▼
┌─────────────┐   compact summary    ┌──────────────┐
│ explore-pr  │ ───────────────────▶ │ plan-review  │
└─────────────┘   (≤30 lines)        └──────┬───────┘
                                            │ review plan
                    ┌───────────────┬───────┴───────┬────────────────┐
                    ▼               ▼               ▼                ▼
             logic-reviewer  security-reviewer  test-coverage  style-reviewer
                    └───────────────┴───────┬───────┴────────────────┘
                                            ▼
                                merged, severity-sorted report
                                     → posted as PR comment
```

**Why each subagent exists:**
- **explore-pr** (Read/Grep/Glob, haiku): gathers context about the changed files *without flooding the main session* — it returns a ≤30-line summary that becomes the only context downstream. Cheap model because it's mechanical work.
- **plan-review** (haiku): decides which reviewers run on which files — a docs-only PR skips security review entirely, saving tokens and noise.
- **Four narrow reviewers**: one concern each. A single "review everything" agent produces vague, mixed feedback; narrow agents produce sharp findings that are easy to verify and easy to test. Logic/security get a stronger model (sonnet) because they need real reasoning; coverage/style are pattern work (haiku).

Definitions live in [`.claude/agents/`](.claude/agents/). The same architecture is mirrored as a deterministic Python pipeline in [`bot/`](bot/) (`explore.py` → `reviewers.py` → `orchestrator.py`) so it runs in CI without an API key and is fully unit-testable.

## (c) Context Management Strategy (Step 6)

Context is treated as a budgeted resource with hard limits:

1. **Diff, not repo** — the pipeline's input is `git diff base...HEAD`, never the whole codebase.
2. **Explore is the funnel** — only the Explore subagent touches files; everything downstream sees its summary only. `MAX_SNIPPET_LINES = 40` in `bot/explore.py` caps per-file context, so a 5,000-line PR can't blow the window.
3. **Summaries, not transcripts, cross boundaries** — Explore returns ≤30 lines; Plan returns ≤15; each reviewer returns one line per finding. The main session only ever accumulates these small artifacts.
4. **Plan prunes work** — reviewers that aren't relevant to the diff never run, so their context is never spent.
5. **Structured outputs** — findings are fixed-format (`[SEV] file:line (agent) msg`), so merging needs no re-reading of anything.

Test `test_explore_summary_is_compact` enforces the summary budget mechanically.

## (d) TDD Tests (Step 7)

The tests in [`tests/test_bot.py`](tests/test_bot.py) were written **first**, against two fixture PRs:
- [`tests/fixtures/buggy_pr.diff`](tests/fixtures/buggy_pr.diff) — a planted-bug PR (hardcoded API key, `pickle.loads`, division by `len()`, stray print, TODO, no tests). The bot **must** flag every planted bug and fail the check.
- [`tests/fixtures/clean_pr.diff`](tests/fixtures/clean_pr.diff) — a well-formed PR with tests. The bot **must** say LGTM with zero errors.

The bot was then implemented until all tests passed. Final result: **18/18 passed** (13 bot tests + 5 target-repo tests). Run with `python -m pytest tests -q`.

## (e) Refactoring Notes (Step 8)

**Target:** `sample_project/legacy_report.py` — a deliberately messy report generator (single-letter names, magic numbers `0.15`/`1000.0`/`0.10` inline, mutated accumulator, dict built line by line).

**Refactor:** [`sample_project/report.py`](sample_project/report.py)
- introduced a `LineItem` dataclass with a `total` property
- named the magic numbers (`TAX_RATE`, `DISCOUNT_THRESHOLD`, `DISCOUNT_RATE`)
- split parsing / subtotal / report assembly into small functions
- comprehensions instead of manual accumulation

**Behavior preserved — proven by test:** `test_refactor_matches_legacy_behavior` runs both implementations on empty, small and discount-triggering inputs and asserts identical output. The legacy module is kept only as the comparison oracle.

## (f) GitHub Actions Workflow (Step 10)

[`.github/workflows/pr-review.yml`](.github/workflows/pr-review.yml) — on every `pull_request`: checkout with full history → run the test suite → run `python -m bot.orchestrator` on the PR diff → post the markdown report as a PR comment → fail the check if any ERROR-severity finding exists.

**Secrets & permissions:** the workflow uses only the built-in `GITHUB_TOKEN` with least-privilege scopes (`contents: read`, `pull-requests: write`). No custom secrets are stored; nothing is echoed to logs.

Supporting workflows (Step 11):
- [`.github/workflows/auto-fix.yml`](.github/workflows/auto-fix.yml) — **automatic:** on a failed review run, applies only *safe* fixes (ruff auto-fix + format, never logic changes), re-runs the tests, and opens a fix PR. **Human approval:** that PR must be reviewed and merged by a person; the bot never pushes to main.
- [`.github/workflows/issue-triage.yml`](.github/workflows/issue-triage.yml) — **automatic:** labels new issues (bug/enhancement/security/documentation) and marks security issues `priority:high`. **Human approval:** the bot never closes issues; a maintainer confirms every label.

## Parallel / Background Sessions (Step 9)

The four reviewers are fully independent, so the orchestrator runs them concurrently via a `ThreadPoolExecutor` (`bot/orchestrator.py`), mirroring parallel Claude Code sessions. During development, the long-running checks (full test suite, multi-file reviews) ran as background tasks while bot code was being edited in the main session — review latency is bounded by the slowest single reviewer instead of the sum of all four, roughly a 4× speedup on multi-file PRs.

## (g) Live PR Run (Step 12)

Sample bot output on the planted-bug PR (exit code 1 = check fails):

```
## 🤖 PR Review Bot

PR touches 1 file(s):
- sample_project/stats.py: +12/-0 (source)

Found **6** issue(s), 2 blocking:

- [ERROR] sample_project/stats.py:3 (security) hardcoded secret — move to environment variables
- [ERROR] sample_project/stats.py:9 (security) unpickling untrusted data allows code execution
- [WARNING] sample_project/stats.py:0 (test-coverage) source changed but no test file was added or updated
- [WARNING] sample_project/stats.py:6 (logic) division by len() — guard against empty input
- [INFO] sample_project/stats.py:12 (style) stray print() — use logging instead
- [INFO] sample_project/stats.py:12 (style) unresolved TODO/FIXME in the diff
```

**Screenshots to attach after pushing to GitHub** (see README for the exact commands):
1. The bot's review comment on the live PR — *[screenshot here]*
2. The failed check on the buggy PR / green check on the clean PR — *[screenshot here]*
3. The auto-fix PR opened by the bot — *[screenshot here]*
4. An auto-triaged issue with labels — *[screenshot here]*
