---
name: bbq-convert-to-jira
description: Move open agent-found bugs (GitHub issues, or local .bbq/ bugs when the repo has no GitHub repo yet) into a team's Jira project backlog (bugs as Bug, enhancements as Task) and close them with a link. Runs unattended by default; --review lets me pick which bugs
argument-hint: "[optional Jira project key] [issue numbers] [--review] [--local|--github]"
disable-model-invocation: true
allowed-tools: >-
  Bash(python3 -B "${CLAUDE_SKILL_DIR}/../bbq-fix-bugs/scripts/tracker.py" *),
  Read, Edit(~/.config/bugbbq/jira-projects.json), Write(~/.config/bugbbq/jira-projects.json),
  Bash(gh auth status:*), Bash(gh repo view:*),
  Bash(gh issue list:*), Bash(gh issue view:*), Bash(gh issue close:*),
  Bash(gh pr list:*), Bash(git ls-remote:*),
  Write(./.bbq/**), Edit(./.bbq/**), Bash(git remote:*), Bash(git rev-parse:*),
  Bash(git status:*), Bash(git add:*), Bash(git commit:*), Bash(git show:*),
  Bash(git branch:*), Bash(git worktree list:*), Bash(date:*)
---

Read [runtime.md](../bbq-fix-bugs/runtime.md) first, relative to this skill.
Use its argument, approval, isolation and tool rules throughout. If it or
its helpers are missing, stop and update all six skills together.

Claude Code only, when the path is expanded, keep the exact quoted path
in `python3 -B "${CLAUDE_SKILL_DIR}/../bbq-fix-bugs/scripts/tracker.py" mode`
and append any tracker flag. Use that same directory for other helpers.

Arguments: `[optional Jira project key] [issue numbers] [--review] [--local|--github]`

Move AI-reported bugs into Jira. Uses the Atlassian MCP connector.

First, follow "Choose the mode" in `tracker.md` in the `bbq-fix-bugs` skill
folder (installed next to this one, `../bbq-fix-bugs/tracker.md`). It decides
whether the bugs are GitHub issues or local `.bbq/` files, and stops the run
if `gh` isn't logged in for a GitHub repo. Every step below that reads or
changes a bug names an operation from tracker.md; do its form for this run's
mode. In GitHub mode, also follow its "When GitHub mode finds a local
ledger". In local mode, check `.bbq/` has nothing uncommitted first
("Committing tracker changes"; stop if it has).

Discover the Atlassian tools by capability as in runtime.md. Names below
are examples. Stop if the required operations are unavailable. Local mode
still contacts Jira when this skill is explicitly run. Never contact GitHub
or a Git remote in local mode.

## Mode

- **Unattended (default)**: don't ask me which issues. Move every open
  `agent-found` issue that has no fix in flight, or just the issue numbers in
  the run arguments. Ask for the destination only if it's missing or ambiguous.
- **Review (`--review` in the run arguments)**: I pick the issues and confirm the
  project.

## 1. Pick the bugs

1. `List open bugs` (tracker.md) with the label `agent-found` only, so
   enhancements come too. In GitHub mode add `createdAt,url` to the `--json`
   fields; in local mode use `created` for the age.
2. Show a numbered table: number, title, type (`bug` or `enhancement` from its
   labels), age.
3. Choose which to convert.
   - **Unattended run**: all of them, or the bug numbers I gave, minus any
     with a fix in flight. Use `Work in flight` (tracker.md) in either mode.
     List those as skipped; they're about to be fixed anyway.
   - **Review run**: ask. In local mode, first leave out bugs held by an
     unmerged run branch (`Work in flight`) and list them: their
     `status: fixed` is waiting on that branch, and moving them would
     conflict with it. I'll answer with issue numbers, ranges or `all`
     (e.g. `12, 15-18`). If there are 4 or fewer, offer multiple selection instead.

## 2. Pick the team (Jira project)

Each team has its own Jira project. Saved choices are in
`~/.config/bugbbq/jira-projects.json` (create it if missing), keyed by GitHub repo
(`gh repo view --json nameWithOwner -q .nameWithOwner`), or in local mode by
`local:<absolute path of the repo root>` (`git rev-parse --show-toplevel`):
`{"owner/repo": {"cloudId": "...", "site": "acme.atlassian.net", "project": "WEB"}}`

1. If the run arguments name a project key, use it.
2. Otherwise, if this repo has a saved project: use it in an unattended run;
   in a review run ask using the runtime question method: use <project> (Recommended), or
   pick another.
3. Otherwise, or if I pick another:
   - Get the Atlassian site and cloudId (getAccessibleAtlassianResources). If
     there's more than one site, ask which.
   - List projects (getVisibleJiraProjects) and ask me which team. More than 4,
     show a numbered list and let me type.
   - Ask whether to save it as the default for this repo. On yes, update
     `~/.config/bugbbq/jira-projects.json`.
4. Check the project's issue types (getJiraProjectIssueTypesMetadata). Bugs
   go in as `Bug`; issues labeled `enhancement` go in as `Task` (or `Story` if
   there's no Task). If a type you need is missing: in a review run, show me
   the project's types and ask; in an unattended run, leave those bugs open and list them as failed with the reason.

Tickets go to the project backlog: don't set a sprint.

## 3. Convert, one issue at a time

For each selected bug:

1. `Read a bug` (tracker.md). In GitHub mode:
   `gh issue view <number> --json title,body,url,labels`.
2. Its source line, which ties the ticket to the bug: GitHub
   `Moved from GitHub: <issue url>`; local
   `Moved from Bug BBQ: <repo dir name>/.bbq/bugs/<file name>`.
3. Check for an existing ticket so a rerun doesn't duplicate:
   searchJiraIssuesUsingJql with `project = <KEY> AND text ~ "\"<issue url, or in local mode <repo dir name>/.bbq/bugs/<file name>>\""`.
   Reuse a ticket only if its description has exactly this bug's source
   line; a near match from another repo doesn't count. If one exists, skip
   creating, but still do step 5 with that ticket.
4. Create the ticket (createJiraIssue):
   - issue type: as decided in step 2.4 from the bug's labels
   - summary: the bug's title
   - description: the source line, a blank line, then the bug's body as-is
     (keeps file:line refs, repro steps and evidence). In local mode, leave
     out the front matter and the `## Log`, and make absolute paths on my
     machine repo-relative (or drop them) in the title and body, so no
     private path goes to Jira.
   - labels: `agent-found`
   - leave priority, assignee and sprint unset
5. `Close a bug` (tracker.md) with the ticket: in GitHub mode that closes the
   issue with a link; in local mode it sets `status: moved` and
   `status_note: <ticket key>` and logs the link. Commit local changes once
   at the end, in one batch (`Bug BBQ: moved #3, #5 to Jira`), following
   "Committing tracker changes".
6. If creating the ticket fails, don't close the bug. Note the error and
   continue with the next one.

## 4. Report

Table: bug (GitHub issue or local bug file), Jira key and link, status
(created / already existed / failed / skipped, fix in flight). In local mode,
also the tracker commit, or that the changes are uncommitted and why.
