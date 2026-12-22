---
name: bbq-find-bugs
description: Review code for real bugs and file every verified one as a GitHub issue, or in the local tracker (.bbq/) when the repo has no GitHub repo yet. Runs unattended by default; --review asks before each issue
argument-hint: "[directory or files to review] [--review] [--local|--github]"
disable-model-invocation: true
allowed-tools: >-
  Bash(python3 -B "${CLAUDE_SKILL_DIR}/../bbq-fix-bugs/scripts/tracker.py" *),
  Skill(code-review),
  Bash(gh auth status:*), Bash(gh repo view:*), Bash(gh label list:*),
  Bash(gh label create:*), Bash(gh issue list:*), Bash(gh issue view:*),
  Bash(gh issue create:*),
  Read, Write(./.bbq/**), Edit(./.bbq/**), Bash(git remote:*),
  Bash(git rev-parse:*), Bash(git status:*), Bash(git add:*),
  Bash(git commit:*), Bash(git show:*), Bash(date:*)
---

Read [runtime.md](../bbq-fix-bugs/runtime.md) first, relative to this skill.
Use its argument, approval, isolation and tool rules throughout. If it or
its helpers are missing, stop and update all six skills together.

Claude Code only, when the path is expanded, keep the exact quoted path
in `python3 -B "${CLAUDE_SKILL_DIR}/../bbq-fix-bugs/scripts/tracker.py" mode`
and append any tracker flag. Use that same directory for other helpers.

Arguments: `[directory or files to review] [--review] [--local|--github]`

Review the requested source for real bugs. Ignore style nits and TODOs.

## Choose the mode

First, follow "Choose the mode" in `tracker.md` in the `bbq-fix-bugs` skill
folder (installed next to this one, `../bbq-fix-bugs/tracker.md`). It decides
whether bugs are filed as GitHub issues or in the local tracker (`.bbq/`), and
stops the run if `gh` isn't logged in for a GitHub repo. In GitHub mode, also
follow its "When GitHub mode finds a local ledger".

## Mode

- **Unattended (default)**: don't ask me anything. File every verified bug
  that isn't a duplicate, then report. If no target was given, review the
  repo's own source code (skip dependencies, generated files, build output
  and `.bbq/`).
- **Review (`--review` in the run arguments)**: ask before filing each issue. If no
  target was given, ask me which directory or files to review.

`--review`, `--local` and `--github` are flags, not part of the target.

## 1. Find candidates

Use the same procedure in both agents, including a clean checkout:

1. Inventory the target's tracked source, tests and contracts. Review current
   behavior across the requested files, including pre-existing bugs. A clean
   diff is never a clean bill of health. Flag uncommitted-only findings
   separately if they cannot be reproduced on the fix base.
2. Trace inputs through callers, validation, authorization and data access
   to visible results. Check boundaries, error paths, tenant isolation,
   transactions, retries, races, lost writes, serialization and API contracts.
3. Compare against project references and tests. Look for missing cases
   and assertions that could let incorrect behavior pass. Ignore speculative
   risks and refactoring advice. Report areas you couldn't cover.

Claude's `code-review` or another available reviewer can supplement this
pass. Give an explicit path and include pre-existing findings where supported.
Never enable automatic edits or posting. Apply the same verification below
to every candidate, including those from tools.

## 2. Verify each one before showing it to me

For each candidate, re-read the code around it, plus its callers and any guards
or validation upstream, and write down the concrete input or state that
produces the wrong result or crash. If you can't name one, or a guard elsewhere
already prevents it, drop it. Only verified bugs go on to filing.

If the repo's CLAUDE.md or AGENTS.md names a reference for the project (a
spec, API docs, the system being ported or emulated), read the code against
it: behaviour that differs from the reference is a bug, and the reference is
the source of the expected result.

## 3. File them

Follow `filing.md` in this skill's folder for the title, the Summary block and
the filing steps for this run's mode. After the Summary, the bug body contains:
- file:line references
- what goes wrong, and the input or state that triggers it
- why it's a bug: expected vs. actual, and where the expected result comes
  from (the reference, the docs, a type or contract, another code path). The
  fix skills write their tests from this, so be exact: real input values and
  the real expected output, not "should work correctly"
