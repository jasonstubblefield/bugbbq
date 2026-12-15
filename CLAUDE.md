# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Bug BBQ is six agent skills (`skills/bbq-*/SKILL.md`) plus docs. There is no code, no build, no linter and no test suite: the product is the instruction text itself. Skills run in Claude Code (and Codex CLI with limits) and talk to GitHub through `gh`.

To try a change, the skill has to be where the agent loads it from: copy or symlink `skills/bbq*` into `~/.claude/skills/` (or `~/.codex/skills/`), start a new session, and invoke the slash command in a repo with a GitHub remote. Editing files here does nothing to an installed copy unless it is symlinked.

## Pipeline

```
bbq-find-bugs ─────┐
                   ├─> GitHub issues ─> bbq-fix-bugs ─> fix branches ─> bbq-review-fix-prs ─> one run PR ─> (--merge) merge + deploy
bbq-find-ui-bugs ──┘   (bug, agent-found)                + fix notes                                 └─> or bbq-convert-to-jira

bbq: runs find, fix and ship once each

Local mode (no GitHub repo yet, or --local): the same flow on .bbq/ files and local branches
  bugs: .bbq/bugs/<NNNN>-<slug>.md ─> local fix branches + fix notes in the bug's Log
        ─> local bbq/run-<stamp> branch with .bbq/runs/<stamp>.md ─> (--merge) local git merge
```

Every skill's first step is "Choose the mode" in `skills/bbq-fix-bugs/tracker.md`: GitHub mode (issues, pushed branches, one PR) or local mode (the `.bbq/` tracker committed in the repo). Skills name tracker operations from that file (`File a bug`, `Add a note`, `Work in flight`, ...) instead of calling `gh issue` directly, so both modes share one contract. Keep it that way: don't copy an operation's local form into a skill.

One run produces one PR. This is deliberate: on team repos every PR needs a human review, so a PR per fix multiplies review work, and an unattended merge per fix can't pass required reviews anyway. Don't reintroduce per-fix PRs in the unattended path.

The stage skills never call each other. They hand off through GitHub state, so the conventions below are the real interface between them. `bbq` is the one orchestrator: it reads the sibling `SKILL.md` files by relative path and follows them (it can't use the Skill tool, since every skill has `disable-model-invocation: true`).

## Modes

Every skill runs unattended by default and takes `--review` to put a human back in the loop. Each `SKILL.md` has a `## Mode` section defining both, and the shared files (`filing.md`, `verify-ui-fix.md`, `browsers.md`) branch on "unattended run" vs "review run". When adding a step that needs a decision, write both branches: what the review run asks, and what the unattended run does instead (skip the item and list it in the report; never guess, never block).

Local-mode invariants, also promised in the README: never push, fetch or touch a remote; a GitHub remote with `gh` logged out stops the run instead of falling back to local; tracker commits are limited to the `.bbq/` files the skill wrote (`git commit -- <those files>`, never a bare `-- .bbq/`) and never include the user's work; only the orchestrating skill writes `.bbq/`, never a fix subagent; `status: fixed` and new run files are committed on the run branch (after a local merge, only the run file's `Merged:` line is updated on `<default>`); the local merge needs `--merge` (or the review pick), a green suite, a clean main checkout on `<default>`, and no changes to `<default>` outside `.bbq/` since the run base.

Unattended invariants, promised in the README: never merge into the default branch without `--merge`, never merge around a required review (no `--admin`, no `--auto`), never merge with red or pending PR CI, never close a PR, never delete a fix branch whose commits aren't on a pushed run branch, never handle credentials, never submit forms with real side effects. The gate that decides which fixes go on the run branch lives in "The unattended gate" in `bbq-review-fix-prs/SKILL.md` (own read of the diff, proof check, UI check, clean merge, one fix attempt); the run PR's CI is checked once for the whole run. The design principle behind it: the agent that wrote a fix never judges its own test, so independence comes from the gate (and from Codex for held-out cases when available), not from adding more commands. Keep the user-facing flow at find, fix, ship.

## Shared contract (change these in every place at once)

A string that looks local to one skill is usually matched by another. When changing one, grep `skills/`, `docs/skills.md` and `README.md` for it.

- **Labels**: `bug` + `agent-found` (plus `ui` for UI bugs). Created by `Prepare labels` in `tracker.md` (GitHub) or written in bug front matter (local); filtered on by `List open bugs` in the fix skills and `bbq-convert-to-jira`. Unattended `bbq-fix-bugs` and `bbq` require both labels, `bbq-fix-bugs --review` lists all `bug` issues, `bbq-convert-to-jira` takes any `agent-found` (including `enhancement`).
- **Branch names**: fix branches `fix/issue-<number>-<short-slug>`, run branches `bbq/run-<YYYYMMDD-HHMM>`, revert branches `bbq/revert-<stamp>`. They appear in the skill bodies, in the "work in flight" detection (remote branch, open PR, local worktree), in how `bbq-review-fix-prs` selects fix branches, and in the `allowed-tools` frontmatter patterns (`Bash(git push -u origin fix/issue-:*)`, `Bash(git push -u origin bbq/:*)` and similar). Renaming one without updating `allowed-tools` breaks permissions silently.
- **Worktree paths**: `../<repo-dir>-issue-<number>` (also used for in-flight detection) and `../<repo-dir>-bbq-run-<stamp>`.
- **Fix note**: an issue comment (local: a log entry) whose first line is `Bug BBQ fix: <branch>`, followed by the `Proof:` block, what changed and (UI bugs) the UI check line. Written by `bbq-fix-bugs` when it pushes (local: when the orchestrator logs the subagent's reply); it's how `bbq-review-fix-prs` finds fix branches and their proof, and in GitHub mode only notes by the running account count.
- **Run PR body**: one `Fixes #<number>` line per fix, first. This is how in-flight detection (`bbq-fix-bugs`, `bbq-convert-to-jira`, `bbq-review-fix-prs`) matches issues to an open PR, and how merging closes them. A one-fix PR from `bbq-fix-bugs --review` has the same single line. The local run file `.bbq/runs/<stamp>.md` starts the same way, and local in-flight detection reads it with `git show bbq/run-<stamp>:.bbq/runs/<stamp>.md`.
- **Local tracker**: `.bbq/README.md`, `.bbq/bugs/<NNNN>-<slug>.md` (4-digit number = the issue number everywhere, YAML front matter `number`, `title`, `labels`, `status` `open|fixed|closed|moved`, `status_note`, `created`, `updated`, then the filing.md body, then `## Log`), `.bbq/runs/<YYYYMMDD-HHMM>.md`. Log entries are `### <date -Iseconds> <first line of the GitHub comment>`; attempt counting, fix-note lookup and the gate's "newer than the branch" check read those headings. While a run is unmerged, the run branch changes only its bugs' front matter and `<default>` only appends log entries to them (other bugs' labels and statuses may change), so merging a run doesn't conflict unless the user edited those bugs' front matter by hand. All defined in `tracker.md` "Local layout".
- **Mode flags and notice**: `--local` / `--github` in every skill's `argument-hint`; `bbq` passes one to each stage. The 404 fallback prints `GitHub can't find <owner/repo>; using the local tracker in .bbq/. Pass --github to force GitHub mode.` as the first line.
- **Proof lines**: the fix note's `Proof:` block (written by the fixer) and the `Proof check: tamper .., red .., held-out .., suite ..` line (written by the gate into the run PR, or into the `Bug BBQ gate: left out` issue comment). Format defined in `proof.md`; the unattended gate keys on the words `failed`, `not confirmed` and `skipped`.
- **Attempt memory**: failed unattended fixes comment `Bug BBQ attempt: ...` on the issue (local: log it, then delete the attempt's branch and worktree); `bbq-fix-bugs` counts those comments and applies `needs-human` at three. Gate rejections comment `Bug BBQ gate: left out ...` instead; they keep the branch and aren't attempts, and `bbq-review-fix-prs` skips a branch whose newest commit is older than that comment.
- **UI check line**: `UI check (<browser>): verified | still broken | couldn't check`, or `UI check: not done yet (parallel run)` from unattended `bbq-fix-bugs`. `bbq-review-fix-prs` reads it from the fix note to decide whether to run the browser check.
- **Version check**: `bbq` treats a stage `SKILL.md` without a `## Mode` heading as left over from the pre-unattended version and stops; `bbq` and `bbq-review-fix-prs` stop if `bbq-fix-bugs/tracker.md` is missing, and `bbq-review-fix-prs` if `bbq-fix-bugs/proof.md` is. Renaming that heading or moving `proof.md` or `tracker.md` trips these checks. The README's "Upgrading from an earlier version" section is what they point users to.
- **Issue format**: title `<Area>: <plain-words symptom>`, body opening with the Summary block (Severity, How often, Found by). Defined once in `filing.md`.

## Shared files

Four files are read across skill folders by relative location, which is why the skills must be installed side by side:

- `skills/bbq-fix-bugs/tracker.md`: "Choose the mode" (GitHub or local, the first step of every skill), the `.bbq/` layout, how tracker changes are committed, and every tracker operation with its GitHub form and its local form side by side. Read by all six skills (the fix subagents too, from the absolute path in their brief). A `gh issue` or `gh label` command belongs here, not in a skill body.

- `skills/bbq-fix-bugs/proof.md`: what counts as evidence for a fix. Where expected values may come from (the target repo's named reference, then the issue, never the code's own output), the test-first rules for the fixer, and the four gate checks (tamper, red, held-out, suite). Used by `bbq-fix-bugs` (its subagent brief passes the absolute path) and `bbq-review-fix-prs`. It must stay language and framework neutral: the skills are used on any kind of project.

- `skills/bbq-find-bugs/filing.md`: label setup, title rules, Summary block, duplicate search and the file/skip/edit confirmation loop. Used by both find skills.
- `skills/bbq-find-ui-bugs/verify-ui-fix.md`: how to serve a worktree and re-run a UI repro. Used by `bbq-fix-bugs` and `bbq-review-fix-prs`.

`skills/bbq-find-ui-bugs/browsers.md` maps each scan step to the Playwright, Claude in Chrome and Safari MCP tool names. A new browser tool has to be added there and to the `allowed-tools` list in `bbq-find-ui-bugs/SKILL.md`.

`skills/bbq/SKILL.md` carries the union of the four stage skills' `allowed-tools` (find, find-ui, fix, review). Any tool added to a stage skill has to be added there too.

## Writing conventions for skill text

- Skills are written from the user's point of view: "I" and "me" mean the person running the skill, "you" is the agent.
- Every skill has `disable-model-invocation: true` (slash command only) and a tight `allowed-tools` allowlist. A new command in a skill body needs a matching `allowed-tools` entry.
- Every skill starts with "Choose the mode" from `tracker.md`; in GitHub mode it stops if `gh auth status` fails. Local mode never needs `gh`.
- Review-mode questions go through `AskUserQuestion`, one item per question, and the question text must stand on its own. Option descriptions say what happens in plain words, never just the command. Unattended mode asks nothing (the one exception: `bbq-convert-to-jira` asks for a Jira project when none is saved or given).
- Consent model, which the README promises to users: without `--review`, invoking a skill is the go-ahead for that skill's writes and nothing beyond them (find files bugs, fix pushes or keeps fix branches, review gathers the passing fixes into one run PR or one local run branch; merging needs `--merge`). With `--review`, filing, pushing or keeping a branch, opening a PR, merging and closing each wait for an explicit pick.
- Merges use `gh pr merge --merge` without `--auto`, deferring to the target repo's CLAUDE.md for merge method and post-deploy checks.
- The agent never reads or types credentials. For logins, the UI skill in review mode leaves the tab on the login page and asks the user to sign in; unattended it uses an existing browser session or skips the page.
- Commit messages produced by the skills (and in this repo) describe the change only, with no co-author or credit lines.
- Claude Code specific pieces (`allowed-tools`, `AskUserQuestion`, the `Agent` tool with `isolation: "worktree"`, the `code-review` skill) have documented Codex fallbacks in the "Codex notes" section of `docs/skills.md`. Keep that section accurate when adding another one.

## Docs must track the skills

`docs/skills.md` describes each skill's steps, options and writes in detail, and `README.md` summarizes them (skill list, requirements, install and uninstall commands that name all six skills, the "What these skills do on their own" promises). Any behavior change in a `SKILL.md` needs the matching edit in both. Adding or renaming a skill also means updating the README uninstall command and the "six skills" counts.

The only state written outside the user's repos is `~/.config/bugbbq/jira-projects.json` (saved Jira project per GitHub repo, or per `local:<repo path>` in local mode). Inside them, local mode keeps `.bbq/`.
