# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Bug BBQ is six agent skills (`skills/bbq-*/SKILL.md`) plus docs. There is no code, no build, no linter and no test suite: the product is the instruction text itself. Skills run in Claude Code (and Codex CLI with limits) and talk to GitHub through `gh`.

To try a change, the skill has to be where the agent loads it from: copy or symlink `skills/bbq*` into `~/.claude/skills/` (or `~/.codex/skills/`), start a new session, and invoke the slash command in a repo with a GitHub remote. Editing files here does nothing to an installed copy unless it is symlinked.

## Pipeline

```
bbq-find-bugs ─────┐
                   ├─> GitHub issues ─> bbq-fix-bugs ─> PRs ─> bbq-review-fix-prs ─> merge + deploy
bbq-find-ui-bugs ──┘   (bug, agent-found)                                        └─> or bbq-convert-to-jira

bbq: runs find once, then fix + ship in a loop until no agent-found bugs are left or a pass makes no progress
```

The stage skills never call each other. They hand off through GitHub state, so the conventions below are the real interface between them. `bbq` is the one orchestrator: it reads the sibling `SKILL.md` files by relative path and follows them (it can't use the Skill tool, since every skill has `disable-model-invocation: true`).

## Modes

Every skill runs unattended by default and takes `--review` to put a human back in the loop. Each `SKILL.md` has a `## Mode` section defining both, and the shared files (`filing.md`, `verify-ui-fix.md`, `browsers.md`) branch on "unattended run" vs "review run". When adding a step that needs a decision, write both branches: what the review run asks, and what the unattended run does instead (skip the item and list it in the report; never guess, never block).

Unattended invariants, promised in the README: never close a PR, never delete an unmerged branch, never merge with red or pending PR CI, never handle credentials, never submit forms with real side effects. The unattended merge gate lives in "The unattended gate" in `bbq-review-fix-prs/SKILL.md` (own read of the diff, proof check, UI check, green PR CI, one fix attempt). The design principle behind it: the agent that wrote a fix never judges its own test, so independence comes from the gate (and from Codex for held-out cases when available), not from adding more commands. Keep the user-facing flow at find, fix, ship. The review-mode "Merge and deploy" deliberately does not wait for PR CI.

## Shared contract (change these in every place at once)

A string that looks local to one skill is usually matched by another. When changing one, grep `skills/`, `docs/skills.md` and `README.md` for it.

- **Labels**: `bug` + `agent-found` (plus `ui` for UI bugs). Created in `bbq-find-bugs/filing.md`; filtered on in the `gh issue list` lines of the fix skills and `bbq-convert-to-jira`. Unattended `bbq-fix-bugs` and the `bbq` loop require both labels, `bbq-fix-bugs --review` lists all `bug` issues, `bbq-convert-to-jira` takes any `agent-found` (including `enhancement`).
- **Branch name**: `fix/issue-<number>-<short-slug>`. It appears in the skill bodies, in the "work in flight" detection (remote branch, open PR, local worktree), in how `bbq-review-fix-prs` selects PRs, and in the `allowed-tools` frontmatter patterns (`Bash(git push -u origin fix/issue-:*)` and similar). Renaming it without updating `allowed-tools` breaks permissions silently.
- **Worktree path**: `../<repo-dir>-issue-<number>`, also used for in-flight detection.
- **PR body**: starts with `Fixes #<number>`. This is how PRs are matched back to issues and how merging closes them.
- **Proof lines**: the PR body's `Proof:` block (written by the fixer) and the `Proof check: tamper .., red .., held-out .., suite ..` PR comment (written by the gate). Format defined in `proof.md`; the unattended gate in `bbq-review-fix-prs` keys on the words `failed`, `not confirmed` and `skipped`.
- **Attempt memory**: failed unattended fixes comment `Bug BBQ attempt: ...` on the issue; `bbq-fix-bugs` counts those comments and applies `needs-human` at three. `bbq`'s stop condition ignores `needs-human` issues.
- **UI check line**: `UI check (<browser>): verified | still broken | couldn't check`, or `UI check: not done yet (parallel run)` from unattended `bbq-fix-bugs`. `bbq-review-fix-prs` reads this to decide whether to run the browser check.
- **Version check**: `bbq` treats a stage `SKILL.md` without a `## Mode` heading as left over from the pre-unattended version and stops; `bbq-review-fix-prs` stops if `bbq-fix-bugs/proof.md` is missing. Renaming that heading or moving `proof.md` trips these checks. The README's "Upgrading from an earlier version" section is what they point users to.
- **Issue format**: title `<Area>: <plain-words symptom>`, body opening with the Summary block (Severity, How often, Found by). Defined once in `filing.md`.

## Shared files

Three files are read across skill folders by relative location, which is why the skills must be installed side by side:

- `skills/bbq-fix-bugs/proof.md`: what counts as evidence for a fix. Where expected values may come from (the target repo's named reference, then the issue, never the code's own output), the test-first rules for the fixer, and the four gate checks (tamper, red, held-out, suite). Used by `bbq-fix-bugs` (its subagent brief passes the absolute path) and `bbq-review-fix-prs`. It must stay language and framework neutral: the skills are used on any kind of project.

- `skills/bbq-find-bugs/filing.md`: label setup, title rules, Summary block, duplicate search and the file/skip/edit confirmation loop. Used by both find skills.
- `skills/bbq-find-ui-bugs/verify-ui-fix.md`: how to serve a worktree and re-run a UI repro. Used by `bbq-fix-bugs` and `bbq-review-fix-prs`.

`skills/bbq-find-ui-bugs/browsers.md` maps each scan step to the Playwright, Claude in Chrome and Safari MCP tool names. A new browser tool has to be added there and to the `allowed-tools` list in `bbq-find-ui-bugs/SKILL.md`.

`skills/bbq/SKILL.md` carries the union of the four stage skills' `allowed-tools` (find, find-ui, fix, review). Any tool added to a stage skill has to be added there too.

## Writing conventions for skill text

- Skills are written from the user's point of view: "I" and "me" mean the person running the skill, "you" is the agent.
- Every skill has `disable-model-invocation: true` (slash command only) and a tight `allowed-tools` allowlist. A new command in a skill body needs a matching `allowed-tools` entry.
- Every skill starts by stopping if `gh auth status` fails.
- Review-mode questions go through `AskUserQuestion`, one item per question, and the question text must stand on its own. Option descriptions say what happens in plain words, never just the command. Unattended mode asks nothing (the one exception: `bbq-convert-to-jira` asks for a Jira project when none is saved or given).
- Consent model, which the README promises to users: without `--review`, invoking a skill is the go-ahead for that skill's writes and nothing beyond them (find files issues, fix pushes branches and opens PRs, review merges gated PRs). With `--review`, filing, pushing, opening a PR, merging and closing each wait for an explicit pick.
- Merges use `gh pr merge --merge` without `--auto`, deferring to the target repo's CLAUDE.md for merge method and post-deploy checks.
- The agent never reads or types credentials. For logins, the UI skill in review mode leaves the tab on the login page and asks the user to sign in; unattended it uses an existing browser session or skips the page.
- Commit messages produced by the skills (and in this repo) describe the change only, with no co-author or credit lines.
- Claude Code specific pieces (`allowed-tools`, `AskUserQuestion`, the `Agent` tool with `isolation: "worktree"`, the `code-review` skill) have documented Codex fallbacks in the "Codex notes" section of `docs/skills.md`. Keep that section accurate when adding another one.

## Docs must track the skills

`docs/skills.md` describes each skill's steps, options and writes in detail, and `README.md` summarizes them (skill list, requirements, install and uninstall commands that name all six skills, the "What these skills do on their own" promises). Any behavior change in a `SKILL.md` needs the matching edit in both. Adding or renaming a skill also means updating the README uninstall command and the "six skills" counts.

The only state written outside the user's repos is `~/.config/bugbbq/jira-projects.json` (saved Jira project per GitHub repo).
