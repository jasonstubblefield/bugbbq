---
name: bbq
description: Run the whole Bug BBQ pipeline unattended. Find bugs in the code (and in a running site if I give a URL), fix them all, and open one PR with every fix that passes its checks, or keep them on one local branch when the repo has no GitHub repo yet. --merge also merges it when it's green; --review runs each stage with my approval
argument-hint: "[directory or files] [site url] [--browser playwright|chrome|safari] [--improvements] [--merge] [--review] [--local|--github]"
disable-model-invocation: true
allowed-tools: >-
  Bash(python3 -B "${CLAUDE_SKILL_DIR}/../bbq-fix-bugs/scripts/tracker.py" *),
  Bash(python3 -B "${CLAUDE_SKILL_DIR}/../bbq-fix-bugs/scripts/worktree.py" *),
  Bash(python3 -B "${CLAUDE_SKILL_DIR}/../bbq-fix-bugs/scripts/gate.py" *),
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
  Bash(git add:*), Bash(git commit:*), Bash(git push -u origin fix/issue-*),
  Bash(git push origin --delete fix/issue-*), Bash(gh pr create:*),
  Bash(gh pr merge:*), Bash(gh pr checks:*), Bash(gh run list:*), Bash(gh run view:*),
  Bash(gh run watch:*), Bash(gh pr view:*), Bash(gh pr diff:*), Bash(gh pr ready:*),
  Bash(gh pr edit:*), Bash(gh pr comment:*), Bash(gh pr update-branch:*),
  Bash(gh issue reopen:*), Bash(git push origin fix/issue-*),
  Bash(git push origin bbq/*), Bash(git push -u origin bbq/*),
  Bash(git branch -D fix/issue-*), Bash(git branch -D bbq/*), Bash(git merge:*),
  Bash(git revert:*), Bash(git restore:*), Bash(date:*),
  Read, Write(./.bbq/**), Edit(./.bbq/**), Write(../*-bbq-run-*/.bbq/**),
  Edit(../*-bbq-run-*/.bbq/**), Bash(git remote:*), Bash(git show:*),
  Bash(git merge-base:*), Bash(git checkout -b fix/issue-*)
---

Read [runtime.md](../bbq-fix-bugs/runtime.md) first, relative to this skill.
Use its argument, approval, isolation and tool rules throughout. If it or
its helpers are missing, stop and update all six skills together.

Claude Code only, when the path is expanded, keep the exact quoted path
in `python3 -B "${CLAUDE_SKILL_DIR}/../bbq-fix-bugs/scripts/tracker.py" mode`
and append any tracker flag. Use that same directory for other helpers.

Arguments: `[directory or files] [site url] [--browser playwright|chrome|safari] [--improvements] [--merge] [--review] [--local|--github]`

Run every Bug BBQ stage in order: find, fix, then gather every fix that
passes its checks into one PR (GitHub mode) or one local run branch (local
mode). Invoking this skill is my go-ahead for everything the stage skills do
in their unattended mode: in GitHub mode filing issues, pushing branches,
commenting on issues and opening that one PR; in local mode filing bugs and
notes in `.bbq/` and committing fix and run branches locally, with nothing
pushed. In unattended mode, merging requires `--merge`. In review mode,
wait for my explicit merge choice even if I supplied that flag.

## How the stages run

The stage skills are installed next to this one. For each stage, read that
skill's `SKILL.md` (e.g. `../bbq-find-bugs/SKILL.md`) and follow it in full,
including the files it points to. Don't work from memory of what a stage does.

Before any writes, check all four stages (find, find UI, fix and review)
for their `## Mode` sections and runtime.md links. Verify tracker.md,
proof.md, filing.md, browsers.md, verify-ui-fix.md and the shared scripts
exist in the installed folders. On a missing or stale dependency, stop
and identify it. Update all six skills together using the README.

Do runtime.md's "Sandbox access" check once, for everything the whole
pipeline needs, and stop here if that access can't be had. A run that can
file bugs but not commit or branch leaves half its work behind.

Then follow "Choose the mode" in `../bbq-fix-bugs/tracker.md`, once for the
whole run. It stops the run if `gh` isn't logged in for a GitHub repo, and
in GitHub mode tells you to mention any open bugs in a local ledger. Pass
the resolved tracker result, access result and review choice to every
stage. If it printed the "GitHub can't find" line, that stays the
first line of your output.

- **Unattended (default)**: run every stage in its unattended mode. Don't ask
  me anything between stages. An empty stage or unavailable browser ends that stage only.
  Tracker, authorization or installation failures stop the run.
- **Review (`--review` in the run arguments)**: run every stage in its review mode,
  so I approve each issue, each fix and what happens to the PR.

Remove `--improvements`, `--review`, `--local`, `--github` and `--merge` from
the code target. Pass `--improvements` only to `bbq-find-bugs`.
Pass a supplied HTTP(S) URL to the UI scan and `--browser <name>` to both
UI scanning and fix verification. Pass merge intent only to shipping.
Treat remaining paths as the code target. Use explicit stage inputs when
reading sibling files. Don't reinterpret the original arguments per stage.

Consolidate stage reports. Keep every approval, including cleanup choices,
and all warnings. Never advance past a pending decision.

## 1. Find

1. Code: follow `bbq-find-bugs` on the code target (the whole repo if none was
   given).
2. UI: only if I gave a site URL, follow `bbq-find-ui-bugs` on it.

Bugs filed here are picked up below along with any that were already open.

## 2. Fix

Follow `bbq-fix-bugs`. In review mode I select one bug and approve its
fix. In unattended mode it takes every open `bug` + `agent-found` bug with no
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

- **Found**: issues filed (number, severity, title), improvements filed
  separately, duplicates skipped, pages or forms the UI scan skipped and why
- **The PR** (GitHub) or **the run branch** (local): its link or name and
  state (ready for review, draft with CI pending or red, waiting for me,
  merged), then a table of bug, outcome (in the run / left out and why /
  skipped / failed / reverted), proof check, UI check result
- **Deploy**: after any confirmed GitHub merge, the matching deploy result
- **Tracker** (local mode): the `.bbq/` commits made, and any tracker
  changes left uncommitted and why
- **Needs me**: security holes held back from a public repo first, then the
  PR or run branch to review, then everything still open,
  `needs-human` bugs first, with the command to pick it up
  (`/bbq-fix-bugs <number> --review`, `/bbq-review-fix-prs <number> --review`)
- leftover worktrees from `git worktree list`
