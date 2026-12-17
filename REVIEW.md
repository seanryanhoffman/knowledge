# Review guide

For Claude's code review (`/code-review`, Code Review on GitHub). Keep it short.

## What failure means here
A visitor sees wrong or broken data, a section fails to load, or the site states something its sources don't support. Probabilities, sources and dates are content: a wrong one is a bug.

## Always Important
- Hand edits to a file that a script writes (CLAUDE.md lists them).
- Anything about Sean's own life in this public repo.
- Any key in config.js other than the Supabase publishable (`sb_publishable_`) key.
- Anything that loosens the guardrails: `.claude/`, `scripts/check.sh`, `.github/workflows/`.

## How to report
- Back every claim about behavior with a file and line.
- When a bug is a pattern, say so and list every place it occurs, so all of them get fixed.
- Skip lockfiles, files that build.py or a tools/ script writes, data/live/, and anything `scripts/check.sh` already checks.
- At most five nits.
