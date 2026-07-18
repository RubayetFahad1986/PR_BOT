# PR Review Bot — Assignment 2

A subagent-based pull-request review bot, deployed via GitHub Actions.
Full write-up: [SUBMISSION.md](SUBMISSION.md).

## Layout

```
sample_project/      target code the bot reviews (incl. legacy + refactored report)
bot/                 the bot: explore.py → reviewers.py → orchestrator.py
tests/               TDD tests + fixture PR diffs
.claude/agents/      Claude Code subagent definitions (explore, plan, 4 reviewers)
.github/workflows/   pr-review.yml, auto-fix.yml, issue-triage.yml
```

## Run locally

```bash
pip install pytest
python -m pytest tests -q                              # 18 tests
python -m bot.orchestrator tests/fixtures/buggy_pr.diff  # demo review (exits 1)
python -m bot.orchestrator tests/fixtures/clean_pr.diff  # LGTM (exits 0)
```

## Deploy & test on a live PR (Step 12)

```bash
git init && git add . && git commit -m "PR review bot"
gh repo create pr-review-bot-assignment --public --source=. --push

# open a buggy test PR:
git checkout -b test/buggy-pr
# (copy the new-file contents from tests/fixtures/buggy_pr.diff into sample_project/stats.py)
git add . && git commit -m "add stats module" && git push -u origin test/buggy-pr
gh pr create --fill
```

The **PR Review Bot** workflow runs automatically, posts its review as a
comment, and fails the check (security errors are blocking). Take the
screenshots listed at the end of SUBMISSION.md.
