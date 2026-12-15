---
name: bbq
description: Run the whole Bug BBQ pipeline unattended. Find bugs in the code (and in a running site if I give a URL), fix them all, and open one PR with every fix that passes its checks, or keep them on one local branch when the repo has no GitHub repo yet. --merge also merges it when it's green; --review runs each stage with my approval
argument-hint: "[directory or files] [site url] [--browser playwright|chrome|safari] [--merge] [--review] [--local|--github]"
disable-model-invocation: true
allowed-tools: >-
  Skill(code-review), Bash(gh auth status:*), Bash(gh api user:*), Bash(gh label list:*),
  Bash(gh label create:*), Bash(gh issue list:*), Bash(gh issue view:*),
  Bash(gh issue create:*), mcp__playwright__browser_navigate,
  mcp__playwright__browser_navigate_back, mcp__playwright__browser_snapshot,
  mcp__playwright__browser_take_screenshot, mcp__playwright__browser_console_messages,
  mcp__playwright__browser_network_requests, mcp__playwright__browser_network_request,
  mcp__playwright__browser_click, mcp__playwright__browser_hover,
  mcp__playwright__browser_type, mcp__playwright__browser_fill_form,
  mcp__playwright__browser_select_option, mcp__playwright__browser_press_key,
  mcp__playwright__browser_find, mcp__playwright__browser_wait_for,
  mcp__playwright__browser_resize, mcp__playwright__browser_emulate_media,
  mcp__playwright__browser_evaluate, mcp__playwright__browser_handle_dialog,
  mcp__playwright__browser_tabs, mcp__playwright__browser_close,
  mcp__claude-in-chrome__tabs_context_mcp, mcp__claude-in-chrome__tabs_create_mcp,
  mcp__claude-in-chrome__tabs_close_mcp, mcp__claude-in-chrome__navigate,
  mcp__claude-in-chrome__read_page, mcp__claude-in-chrome__find,
  mcp__claude-in-chrome__get_page_text, mcp__claude-in-chrome__computer,
  mcp__claude-in-chrome__form_input, mcp__claude-in-chrome__javascript_tool,
  mcp__claude-in-chrome__read_console_messages,
  mcp__claude-in-chrome__read_network_requests, mcp__claude-in-chrome__resize_window,
  mcp__safari-mcp__create_tab, mcp__safari-mcp__close_tab, mcp__safari-mcp__list_tabs,
  mcp__safari-mcp__switch_tab, mcp__safari-mcp__navigate_to_url,
  mcp__safari-mcp__wait_for_navigation, mcp__safari-mcp__page_info,
  mcp__safari-mcp__get_page_content, mcp__safari-mcp__page_interactions,
  mcp__safari-mcp__screenshot, mcp__safari-mcp__evaluate_javascript,
  mcp__safari-mcp__browser_console_messages, mcp__safari-mcp__list_network_requests,
  mcp__safari-mcp__get_network_request, mcp__safari-mcp__set_viewport_size, Agent,
  Bash(gh issue comment:*), Bash(gh issue edit:*), Bash(gh repo view:*),
  Bash(gh pr list:*), Bash(git status:*), Bash(git fetch:*), Bash(git ls-remote:*),
  Bash(git rev-parse:*), Bash(git worktree add:*), Bash(git worktree list:*),
  Bash(git worktree remove:*), Bash(git branch:*), Bash(git diff:*), Bash(git log:*),
  Bash(git add:*), Bash(git commit:*), Bash(git push -u origin fix/issue-:*),
  Bash(git push origin --delete fix/issue-:*), Bash(gh pr create:*),
  Bash(gh pr merge:*), Bash(gh pr checks:*), Bash(gh run list:*), Bash(gh run view:*),
  Bash(gh run watch:*), Bash(gh pr view:*), Bash(gh pr diff:*), Bash(gh pr ready:*),
  Bash(gh pr edit:*), Bash(gh pr comment:*), Bash(gh pr update-branch:*),
  Bash(gh issue reopen:*), Bash(git push origin fix/issue-:*),
  Bash(git push origin bbq/:*), Bash(git push -u origin bbq/:*),
  Bash(git branch -D fix/issue-:*), Bash(git branch -D bbq/:*), Bash(git merge:*),
  Bash(git revert:*), Bash(git restore:*), Bash(date:*),
  Read, Write(./.bbq/**), Edit(./.bbq/**), Write(../*-bbq-run-*/.bbq/**),
  Edit(../*-bbq-run-*/.bbq/**), Bash(git remote:*), Bash(git show:*),
  Bash(git merge-base:*), Bash(git checkout -b fix/issue-:*)
---

Run every Bug BBQ stage in order: find, fix, then gather every fix that
passes its checks into one PR (GitHub mode) or one local run branch (local
mode). Invoking this skill is my go-ahead for everything the stage skills do
in their unattended mode: in GitHub mode filing issues, pushing branches,
commenting on issues and opening that one PR; in local mode filing bugs and
notes in `.bbq/` and committing fix and run branches locally, with nothing
pushed. It merges the run only if I pass `--merge`.

## How the stages run

The stage skills are installed next to this one. For each stage, read that
skill's `SKILL.md` (e.g. `../bbq-find-bugs/SKILL.md`) and follow it in full,
including the files it points to. Don't work from memory of what a stage does.

Before starting, check that the four stage skills (`bbq-find-bugs`,
`bbq-find-ui-bugs`, `bbq-fix-bugs`, `bbq-review-fix-prs`) are all there and
each `SKILL.md` has a `## Mode` section. If one is missing or has no `## Mode`
section, it's from an older Bug BBQ that asks before every step and doesn't
know this pipeline. Also check that `../bbq-fix-bugs/tracker.md` exists; if
it doesn't, the stage skills are from before local mode. Either way, stop
before doing anything and tell me which ones, and that all six skills need
updating together (the README's "Upgrading from an earlier version" says
how).

Then follow "Choose the mode" in `../bbq-fix-bugs/tracker.md`, once for the
whole run. It stops the run if `gh` isn't logged in for a GitHub repo, and
in GitHub mode tells you to mention any open bugs in a local ledger. Pass
the mode to every stage as `--github` or `--local`, so the stages don't
choose again. If it printed the "GitHub can't find" line, that stays the
first line of your output.

- **Unattended (default)**: run every stage in its unattended mode. Don't ask
  me anything between stages. When a stage's instructions say to stop (no
  browser, nothing to fix), that ends the stage, not the run: note it and go
  on to the next one.
- **Review (`--review` in $ARGUMENTS)**: run every stage in its review mode,
  so I approve each issue, each fix and what happens to the PR.

From $ARGUMENTS: anything that starts with `http://` or `https://` is the site
URL, `--browser <name>` goes to the UI scan, `--merge` goes to the ship stage,
`--local` and `--github` are used by "Choose the mode" above, and the rest is
the code target.

Skip each stage's own final report and worktree cleanup questions; keep its
results for the one report at the end.

## 1. Find

1. Code: follow `bbq-find-bugs` on the code target (the whole repo if none was
   given).
2. UI: only if I gave a site URL, follow `bbq-find-ui-bugs` on it.

Bugs filed here are picked up below along with any that were already open.

## 2. Fix

Follow `bbq-fix-bugs`. It takes every open `bug` + `agent-found` bug with no
work in flight and tries left, and pushes (GitHub) or keeps (local) a fix
branch for each one it fixes.

## 3. Ship

Follow `bbq-review-fix-prs`, with `--merge` if I gave it. It checks the fix
branches from step 2, plus any from earlier runs that haven't been shipped,
and opens one PR for the whole run (GitHub) or leaves one local run branch
(local).

Each stage runs once. Bugs whose fix was skipped or failed get another try
the next time /bbq runs; fixes the gate left out keep their branch and wait
for me (`/bbq-review-fix-prs <number> --review`).

## 4. Report

One report for the whole run:

- **Found**: issues filed (number, severity, title), duplicates skipped, pages
  or forms the UI scan skipped and why
- **The PR** (GitHub) or **the run branch** (local): its link or name and
  state (ready for review, draft with CI pending or red, waiting for me,
  merged), then a table of bug, outcome (in the run / left out and why /
  skipped / failed / reverted), proof check, UI check result
- **Deploy**: only with `--merge` in GitHub mode, the result of the deploy
  run
- **Tracker** (local mode): the `.bbq/` commits made, and any tracker
  changes left uncommitted and why
- **Needs me**: the PR or run branch to review, then everything still open,
  `needs-human` bugs first, with the command to pick it up
  (`/bbq-fix-bugs <number> --review`, `/bbq-review-fix-prs <number> --review`)
- leftover worktrees from `git worktree list`
