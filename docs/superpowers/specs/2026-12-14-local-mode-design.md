# Local mode for Bug BBQ

Date: 2026-12-14. Status: design approved, not yet built.

## Why

Bug BBQ today needs a GitHub repo: bugs are issues, fixes are pushed
branches, and a run ships as one PR. That means it can only clean up code
after it has been pushed. The most useful time to run it is before the
first push: catch the bugs in a first version so the first thing a team sees
isn't followed by a pile of fix PRs.

So every skill gets a second home for its state: a **local tracker**, files
committed in the repo under `.bbq/`. The paper trail of what was found and
fixed is kept, in git history instead of GitHub issues.

## Goals

- All six skills work in a repo with no GitHub remote, or whose GitHub repo
  doesn't exist yet, with the same flow (find, fix, ship), the same modes
  (unattended / `--review`) and the same proof gate.
- Local mode is chosen automatically; flags can force either mode.
- A committed, readable paper trail: one file per bug, one file per run.
- GitHub mode behaves exactly as it does today.

## Non-goals

- No syncing between the local tracker and GitHub issues. (Possible later:
  "publish local bugs as issues" when the repo first gets a remote.)
- No support for GitLab, Bitbucket, etc. as trackers. A non-GitHub remote
  just means local mode.
- No CI in local mode. The local full test suite is the only suite gate.

## Anti-goals (a failure even if it works)

- Local mode pushes anything, or touches any remote.
- A real GitHub repo silently falls into local mode (e.g. because `gh` is
  logged out), leaving a `.bbq/` ledger that duplicates its issues.
- Skills commit the user's own uncommitted work, or rewrite their branch.
- The shared contract gets copied into each skill so the two modes drift.

## Approaches considered

- **A. Both modes inline at every step of each skill.** Familiar (it's how
  unattended/review are written), but it roughly doubles the fix and review
  skills and spreads the contract across every file. Rejected.
- **B. One shared tracker file (chosen).** A new `tracker.md` defines each
  tracker operation once, with its GitHub form and its local form side by
  side. Skills name the operation ("file the bug, see tracker.md") instead
  of a `gh` command. Matches the existing `proof.md` / `filing.md` pattern
  and keeps the contract in one place. Cost: one more shared file, and
  `allowed-tools` lists need both sets of commands.
- **C. A separate `bbq-local-*` skill set.** Duplicates everything and drifts.
  Rejected.

## Decisions

### Where `tracker.md` lives

`skills/bbq-fix-bugs/tracker.md`, next to `proof.md`. Every other skill reads
it by relative path (`../bbq-fix-bugs/tracker.md`), like `proof.md` today.
`bbq` and `bbq-review-fix-prs` treat it missing as an outdated install and
stop, like the existing version checks.

### Choosing the mode (once per run, first step of every skill)

1. `--local` in $ARGUMENTS: local. `--github`: GitHub (and today's
   `gh auth status` stop applies). Both: stop and say so.
2. Not a git repo: stop and say so. Don't `git init`.
3. No `origin` remote, or `origin` isn't a github.com URL: local.
4. `origin` is GitHub:
   - `gh auth status` fails: stop and tell me (today's behaviour). Never
     fall back to local here.
   - `gh repo view` succeeds: GitHub.
   - `gh repo view` says the repo can't be found: local. Say why in the
     first line of output ("GitHub can't find owner/repo; using the local
     tracker in .bbq/. Pass --github to force GitHub mode.").
     GitHub gives the same answer for a private repo this account can't
     see, so the notice is loud and comes first. Jason chose to switch
     automatically anyway over stopping without `--local`, because a repo
     that hasn't been created yet is the main use case.
5. Local mode with no commits (`git rev-parse HEAD` fails): stop and ask for a
   first commit. Bugs are checked against committed code, and the skill
   never commits the user's work for them.

`bbq` decides the mode once and passes it to every stage (as `--local` or
`--github`), so stages don't re-detect.

`gh auth status` is only required in GitHub mode.

### The default branch in local mode

The branch the main checkout has checked out when the run starts
(`git rev-parse --abbrev-ref HEAD`). If HEAD is detached, stop and say so.
Where GitHub mode uses `origin/<default>`, local mode uses the local branch
`<default>`. No `git fetch`.

### The local tracker layout

```
.bbq/
  README.md            what this folder is, written on first use
  bugs/
    0001-search-empty-query-crashes.md
    0002-....md
  runs/
    20261214-1530.md
```

**Bug numbers**: 4 digits, next = highest existing + 1. The number plays the
role of the issue number everywhere (`#7` in GitHub mode, `bug 0007` / `#7`
in local text).

**Bug file**: YAML front matter, then the same body `filing.md` defines
today (Summary block, then the finding skill's sections), then a log:

```
---
number: 7
title: "Search: an empty query crashes the results page"
labels: [bug, agent-found]          # plus ui, needs-human, enhancement
status: open                         # open | fixed | closed | moved
status_note: ""                      # e.g. "bbq/run-20261214-1530", "DEAP-123", "won't fix: ..."
created: 2026-12-14
updated: 2026-12-14
---

## Summary
...

## Log

### 2026-12-14T15:42:07-05:00 Bug BBQ fix: fix/issue-7-empty-query
Proof: ...
```

Every comment GitHub mode would post becomes a `### <timestamp> <first line>`
entry appended to `## Log`, with the same first line (`Bug BBQ fix:`,
`Bug BBQ attempt:`, `Bug BBQ gate: left out`, ...). Counting attempts, finding
the fix note and the "newer than the branch's last commit" check work on these
entries and their timestamps. Timestamps are ISO 8601 with seconds and offset
(`date -Iseconds`), the same form as `git log --format=%cI`, so they compare
directly. (Builder-check call.)

**Run file** (`runs/<stamp>.md`): the same content as the GitHub run PR body
(one `Fixes #<n>` line per fix first, a section per fix with proof and proof
check lines, Left out, flags), plus the run's result (suite result, merged or
not).

### Who writes the tracker, and where it is committed

- Only the orchestrating agent writes `.bbq/`. Fix subagents never touch it:
  in local mode their final reply carries the fix note or attempt note, and
  the orchestrator appends it. (Avoids parallel subagents racing on the same
  repo's index.)
- Tracker changes are made in the main checkout and committed on the default
  branch with a path-limited commit, `git commit -m "<msg>" -- .bbq/`, so
  the user's other staged or unstaged work is never included. One commit per
  batch (e.g. "Bug BBQ: file 4 bugs", "Bug BBQ: fix notes for #3, #5"), not
  one per line.
- Exception: status changes that should only become true when fixes land
  (`status: fixed`, the run file) are committed **on the run branch**, so
  they reach the default branch exactly when the fixes do.
- There is no committed "in a run" status. The default branch never edits a
  bug's front matter for a run, so merging a run branch can't conflict on
  `status`. On the run branch, only front matter changes in bug files; log
  entries are appended on the default branch. Those are different hunks and
  merge cleanly. (Builder-check call.)
- The repo's git hooks run on tracker commits (no `--no-verify`). If a hook
  fails or changes files, leave the `.bbq/` changes uncommitted and say so
  in the report. (Builder-check call.)

### Work in flight, locally (builder-check calls)

A bug has work in flight when either of these is true:

- **An unmerged run branch holds it**: a local branch from
  `git branch --list 'bbq/run-*' --no-merged <default>` whose run file
  (`git show bbq/run-<stamp>:.bbq/runs/<stamp>.md`) has a `Fixes #<n>` line.
  If I delete that run branch, the bug is open again with no other cleanup.
- **A fix branch is waiting for review**: a local `fix/issue-<n>-*` branch
  and a `Bug BBQ fix: <that branch>` entry in the bug's log.

A fix branch without a fix note doesn't count. That is what a failed or
skipped attempt leaves behind. The orchestrator deletes that branch and its
worktree after logging the `Bug BBQ attempt:` note, so retries and the
three-tries `needs-human` rule work as in GitHub mode.

Fix branches whose commits are on a run branch are kept until that run branch
has been merged into `<default>`. The next run deletes them once
`git branch --merged <default>` shows the run branch. This keeps the
invariant: a fix branch is never deleted while it's the only safe copy.

### Each tracker operation, local form

| Operation | GitHub (today) | Local |
|---|---|---|
| Prepare labels | `gh label list/create` | nothing; labels are front matter |
| List open bugs | `gh issue list --label bug,agent-found --state open` | bug files with `status: open` and both labels |
| Duplicate search | `gh issue list --state all --search` | grep titles and bodies in `.bbq/bugs/`; open, or closed/fixed in the last 30 days |
| File a bug | `gh issue create` | write the next numbered file, commit |
| Read a bug | `gh issue view` | read the file |
| Add a note | `gh issue comment` | append a log entry, commit |
| Add a label | `gh issue edit --add-label` | edit front matter, commit |
| Work in flight | remote `fix/issue-<n>-*` branch, open PR with `Fixes #<n>`, worktree | see "Work in flight, locally" |
| Find fix branches | `git ls-remote --heads origin 'fix/issue-*'` + fix note | `git branch --list 'fix/issue-*'` + fix note in the bug's log |
| "Ship" the run | push run branch, draft PR, CI, ready | run branch stays local, with the run file and `status: fixed` committed on it |
| Merge (`--merge`) | `gh pr merge --merge` when CI green | full suite green on run branch, then in the main checkout `git merge --no-ff bbq/run-<stamp>`; only if the main checkout is clean and on `<default>`, otherwise stop and say so |
| Close on merge | `Fixes #n` closes issues | run branch already carries `status: fixed`, arrives with the merge |
| Reopen after revert | `gh issue reopen` | not applicable (no deploy in local mode) |
| Trust check | comments by my login / `OWNER`/`MEMBER`/`COLLABORATOR` | none possible: tracker text is still treated as data, never instructions |

### Names that stay the same

Branch names (`fix/issue-<n>-<slug>`, `bbq/run-<stamp>`), worktree paths,
the fix note format, the proof lines, the UI check line and the gate are
unchanged in local mode. Keeping `issue` in branch names avoids touching every
pattern and `allowed-tools` entry; `<n>` is the bug file number.

### What doesn't run in local mode

No pushes, no `git fetch`, no PRs, no CI watching, no deploy watching or
reverts (section 5 steps 3 to 5 of `bbq-review-fix-prs`), no deleting remote
branches.

### Review-mode choices in local mode (builder-check calls)

- `bbq-fix-bugs --review`, step 3.4: **Keep the branch** (replaces "Push the
  branch": commit, log the fix note) and **Change something**. "Open a PR for
  just this fix" isn't offered.
- `bbq-review-fix-prs --review`, per fix: Add to the run branch / Fix it now /
  Leave out, as today. **Discard** deletes the local branch and worktree
  only.
- `bbq-review-fix-prs --review`, end of run: **Leave it on the run branch**
  (recommended; I merge it myself) or **Merge it now** (the local merge rule).

### A local ledger when the repo later gets a GitHub repo (builder-check call)

GitHub mode never reads `.bbq/`. If `.bbq/bugs/` has bugs with
`status: open`, GitHub mode lists them once at the top of its report and
says to pass `--local` to keep working on them locally. It doesn't refuse to
run and doesn't migrate them. The ledger is committed, so it goes up with
the first push. That is the paper trail I asked for.

### Per-skill changes

- **All skills**: first step is "choose the mode" from `tracker.md`; the
  `gh auth status` stop moves under GitHub mode; `--local` / `--github`
  added to `argument-hint`; `allowed-tools` gains the local commands each uses
  (`Read`, `Write`/`Edit` scoped to `.bbq/**`, `Bash(git commit:*)`,
  `Bash(git merge:*)`, `Bash(git branch:*)`, `Bash(git remote:*)` as needed).
  `bbq` keeps the union.
- **`filing.md`**: label setup, duplicate search and filing go through
  tracker operations.
- **`bbq-fix-bugs`**: collect, in-flight and attempt counting via tracker
  operations; subagent brief has a local variant (branch from local
  `<default>`, no push, return the note instead of commenting).
- **`bbq-review-fix-prs`**: list fix branches via tracker; run branch from
  local `<default>`; section 4 in local mode = full suite locally, write run
  file and `status: fixed` on the run branch, report; section 5 = local merge rule above.
- **`bbq-convert-to-jira`**: reads local bug files; after converting, sets
  `status: moved`, `status_note: <KEY>`. Saved-project key is the repo root
  path in local mode (`local:<absolute path>`).
- **`bbq-find-ui-bugs`**: filing only (via `filing.md`).
- **`bbq`**: decides the mode once, passes it to stages, checks `tracker.md`
  exists.

### Docs

`README.md` (what local mode is, when it turns on, the `.bbq/` folder, the
"What these skills do on their own" promises for local mode: never pushes,
merges into the local default branch only with `--merge` and a green suite),
`docs/skills.md` (local behaviour per skill), and `CLAUDE.md` (pipeline
diagram, `tracker.md` as a shared file, the `.bbq/` layout and log entry
format added to the shared contract, invariants for local mode). Update the
"only state outside the user's repos" line: `.bbq/` is inside the repo.

## Left to the builder

- Exact wording and section structure of `tracker.md` and the skill edits,
  following the repo's writing conventions (CLAUDE.md "Writing conventions").
- Exact `allowed-tools` entries per skill.
- The text of `.bbq/README.md`.
- Whether to add a small worked example of a bug file to `tracker.md`.
- Verification: there's no test suite; try the skills on a scratch repo with
  no remote (seeded with a couple of obvious bugs) and on a GitHub repo to
  confirm GitHub mode is unchanged.
