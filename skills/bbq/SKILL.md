---
name: bbq
description: Run the whole Bug BBQ loop unattended. Find bugs in the code (and in a running site if I give a URL), fix them all, merge the fixes whose CI is green, watch the deploy, and repeat until no open agent-found bugs are left. --review runs each stage with my approval
argument-hint: "[directory or files] [site url] [--browser playwright|chrome|safari] [--review]"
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
  Bash(gh pr close:*), Bash(gh pr comment:*), Bash(gh pr update-branch:*),
  Bash(gh issue reopen:*), Bash(git push origin fix/issue-:*),
  Bash(git branch -D fix/issue-:*), Bash(git merge:*), Bash(git revert:*),
  Bash(git restore:*)
---

Run every Bug BBQ stage in order, then keep fixing and shipping until the work
is done. Invoking this skill is my go-ahead for everything the stage skills do
in their unattended mode: filing issues, pushing branches, opening PRs, and
merging and deploying the fixes that pass the gate.

If `gh` isn't authenticated (`gh auth status` fails), stop and tell me.

## How the stages run

The stage skills are installed next to this one. For each stage, read that
skill's `SKILL.md` (e.g. `../bbq-find-bugs/SKILL.md`) and follow it in full,
including the files it points to. Don't work from memory of what a stage does.

Before starting, check that the four stage skills (`bbq-find-bugs`,
`bbq-find-ui-bugs`, `bbq-fix-bugs`, `bbq-review-fix-prs`) are all there and
each `SKILL.md` has a `## Mode` section. If one is missing or has no `## Mode`
section, it's from an older Bug BBQ that asks before every step and doesn't
know this loop. Stop before doing anything and tell me which ones, and that
all six skills need updating together (the README's "Upgrading from an
earlier version" says how).

- **Unattended (default)**: run every stage in its unattended mode. Don't ask
  me anything between stages. When a stage's instructions say to stop (no
  browser, nothing to fix), that ends the stage, not the run: note it and go
  on to the next one.
- **Review (`--review` in $ARGUMENTS)**: run every stage in its review mode,
  so I approve each issue, fix and merge.

From $ARGUMENTS: anything that starts with `http://` or `https://` is the site
URL, `--browser <name>` goes to the UI scan, and the rest is the code target.

Skip each stage's own final report and worktree cleanup questions; keep its
results for the one report at the end.

## 1. Find

1. Code: follow `bbq-find-bugs` on the code target (the whole repo if none was
   given).
2. UI: only if I gave a site URL, follow `bbq-find-ui-bugs` on it.

This runs once per invocation. Bugs filed here are picked up below along with
any that were already open.

## 2. Fix and ship, until nothing is left

Repeat:

1. Follow `bbq-fix-bugs`. It takes every open `bug` + `agent-found` issue with
   no work in flight and tries left.
2. Follow `bbq-review-fix-prs`. It also picks up fix PRs left open by earlier
   runs.
3. Count what this pass did: issues that got a PR, and PRs that were merged.

Stop repeating when either is true:

- no open `bug` + `agent-found` issues are left, other than ones labeled
  `needs-human`, or
- the pass made no progress: nothing new got a PR and nothing was merged.
  What's left needs me.

Also stop at once if the ship stage reports that the default branch is still
red after its revert. Don't start another pass on a broken default branch.

Don't retry an issue whose fix subagent already reported `skipped` or `failed`
in this run, or whose fix was reverted in this run. Running /bbq again later
gives them a fresh try.

## 3. Report

One report for the whole run:

- **Found**: issues filed (number, severity, title), duplicates skipped, pages
  or forms the UI scan skipped and why
- **Fixed and shipped**: a table of issue, PR, outcome (merged / left open and
  why / reverted / skipped / failed), proof check, UI check result
- **Deploy**: the result of the last deploy run on the default branch
- **Needs me**: everything still open, `needs-human` issues first, with the
  command to pick it up
  (`/bbq-fix-bugs <number> --review`, `/bbq-review-fix-prs <pr> --review`)
- how many passes ran and why the loop stopped
- leftover worktrees from `git worktree list`
