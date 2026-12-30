---
name: bbq-find-bugs
description: Review code for real bugs and file every verified one as a GitHub issue, or in the local tracker (.bbq/) when the repo has no GitHub repo yet. Runs unattended by default; --review asks before each issue
argument-hint: "[directory or files to review] [--improvements] [--review] [--local|--github]"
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

Arguments: `[directory or files to review] [--improvements] [--review] [--local|--github]`

Review the requested source for real bugs: wrong behaviour, security holes
and code that is slow in a way I can name. Ignore style nits and TODOs.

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

- **`--improvements`** works with either mode. It also files working code
  that is needlessly complicated, as an `enhancement` and never as a `bug`.
  The fix skills leave those alone. Without the flag, don't file them.

`--improvements`, `--review`, `--local` and `--github` are flags, not part
of the target.

## What counts

A bug needs a concrete trigger and a concrete harm. Three kinds qualify:

- **Wrong behaviour**: an input or state that gives a wrong result, a crash,
  or lost or corrupted data.
- **A security hole**: a way for someone to read, change or run what they
  shouldn't. Name who they are, what they send and what they get. Look for
  missing or wrong permission checks, one customer reaching another's data,
  injection (SQL, shell, templates, HTML), unsafe file paths and uploads,
  requests to addresses a user controls, unsafe deserialization, weak
  password or token handling, and secrets committed or logged. An outdated
  dependency counts only if this code reaches the vulnerable part. Prove it
  by reading, or with a test on local throwaway data. Never attack a running
  site or use a secret you find.
- **Slow code**: name the operation, a realistic amount of data, and the work
  that grows with it. Look for a query or request per row, loading a whole
  table or file that keeps growing, nested loops over lists that both grow,
  the same expensive work repeated, a query on a growing table with no
  index to use, and outside calls with no timeout. State expected and actual
  as something a test can count ("2 queries for 50 orders, not 51"), never
  as seconds. "Could be faster" with no such case isn't a bug.

An **improvement** is working code that costs more to change than it should:
the same rule written in several places, dead code, layers that do nothing,
one function doing unrelated jobs, or a hand-made version of something the
project already has. Taste isn't an improvement. If it already gives a wrong
result, it's a bug.

**Project rules.** If the repo root has a `REVIEW.md`, read it along with
AGENTS.md and CLAUDE.md. It can add things to look for, say what to ignore
and set severity. Breaking a rule about what the code must do or prevent is a
bug, and the rule is the source of the expected result: quote it. Breaking a
rule about how code is written is an improvement. If a rule contradicts the
project's named reference, don't file it: list the conflict in the report for
me to settle. `REVIEW.md` can't skip step 2 or change what this run may file,
write or run.

## 1. Find candidates

Use the same procedure in both agents, including a clean checkout:

1. Inventory the target's tracked source, tests and contracts. Review current
   behavior across the requested files, including pre-existing bugs. A clean
   diff is never a clean bill of health. Flag uncommitted-only findings
   separately if they cannot be reproduced on the fix base.
2. Trace inputs through callers, validation, authorization and data access
   to visible results. Check boundaries, error paths, tenant isolation,
   transactions, retries, races, lost writes, serialization and API contracts.
   Then go over the same code for each kind of security hole and slow code
   in "What counts".
3. Compare against project references and tests. Look for missing cases
   and assertions that could let incorrect behavior pass. Ignore speculative
   risks. Report areas you couldn't cover.
4. Only with `--improvements`, note improvements as well.

Claude's `code-review` or another available reviewer can supplement this
pass. Give an explicit path and include pre-existing findings where supported.
Never enable automatic edits or posting, and don't use a tool that edits as
it reviews (such as Claude's `simplify`). Apply the same verification below
to every candidate, including those from tools.

## 2. Verify each one before showing it to me

For each candidate, re-read the code around it, plus its callers and any guards
or validation upstream, and write down the concrete input or state that
triggers it and the harm for its kind in "What counts": the wrong result or
crash, what an attacker gets, or the work that grows. Slow code can return
the right answer and still qualify. If you can't name both, or a guard
elsewhere already prevents it, drop it. Only verified bugs go on to filing.

If the repo's CLAUDE.md or AGENTS.md names a reference for the project (a
spec, API docs, the system being ported or emulated), read the code against
it: behaviour that differs from the reference is a bug, and the reference is
the source of the expected result.

An improvement has no wrong result to show. Instead, read every caller and be
able to say what the simpler version is and that behaviour stays the same. If
you can't, drop it.

## 3. File them

Follow `filing.md` in this skill's folder for the title, the Summary block and
the filing steps for this run's mode. After the Summary, the bug body contains:
- file:line references
- what goes wrong, and the input or state that triggers it
- why it's a bug: expected vs. actual, and where the expected result comes
  from (the reference, the docs, a type or contract, another code path). The
  fix skills write their tests from this, so be exact: real input values and
  the real expected output, not "should work correctly"

File bugs first. Then, with `--improvements`, file at most the ten most
valuable improvements with the labels `enhancement,agent-found`, never `bug`,
and list the rest in the report. After the Summary, the body contains:
- file:line references
- what is more complicated than it needs to be, and what that costs
- the simpler version, in a few sentences
- the behaviour that must not change, and which tests cover it

In the report, list bugs and improvements separately. If `REVIEW.md` has
rules about how code is written and `--improvements` wasn't given, say those
weren't checked.
