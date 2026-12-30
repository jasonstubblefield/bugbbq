# Bug BBQ skills

Each skill is a folder with a `SKILL.md` that the agent follows when you type
its command (`/name` in Claude Code or `$name` in Codex). The text is written from the point of view of the person
running it ("show me", "ask me"), so "I" and "me" in a skill mean you.

Contents

- [The pipeline](#the-pipeline)
- [Unattended and review modes](#unattended-and-review-modes)
- [Local mode](#local-mode)
- [Conventions every skill shares](#conventions-every-skill-shares)
- [Proving a fix](#proving-a-fix)
- [bbq](#bbq)
- [bbq-find-bugs](#bbq-find-bugs)
- [bbq-find-ui-bugs](#bbq-find-ui-bugs)
- [bbq-fix-bugs](#bbq-fix-bugs)
- [bbq-review-fix-prs](#bbq-review-fix-prs)
- [bbq-convert-to-jira](#bbq-convert-to-jira)
- [Merging and deploying](#merging-and-deploying)
- [Codex notes](#codex-notes)
- [Testing changes](#testing-changes)
- [Customizing](#customizing)
- [Troubleshooting](#troubleshooting)

## The pipeline

1. **Find.** `/bbq-find-bugs` reads code; `/bbq-find-ui-bugs` drives a browser.
   Both verify each candidate, search for duplicates and file what's left.
2. **Fix.** `/bbq-fix-bugs` fixes every open agent-found bug in parallel, one
   pushed branch each, no PRs.
3. **Ship.** `/bbq-review-fix-prs` checks each fix branch, merges the ones
   that pass into one run branch and opens one PR for it. It merges that PR
   only with `--merge`.
4. **Or hand off.** `/bbq-convert-to-jira` moves issues to a team's Jira
   backlog instead.

`/bbq` runs 1 to 3 once, in order.

Every skill first chooses where its state lives: GitHub (issues, pushed
branches, one PR) or, in a repo with no GitHub repo yet, the local tracker
in `.bbq/` (see [Local mode](#local-mode)). In GitHub mode it stops if
`gh auth status` fails.

## Unattended and review modes

Every skill runs **unattended** unless you pass `--review`. Unattended means
the skill doesn't ask you anything: invoking it is the go-ahead for what it
does, and anything it can't decide safely on its own is skipped and listed in
the report at the end, not guessed at.

| Skill | Unattended (default) | With `--review` |
| --- | --- | --- |
| `bbq-find-bugs` | Files every verified bug that isn't a duplicate, except security holes in a public repo | Asks before each issue: file, skip or edit |
| `bbq-find-ui-bugs` | Same; skips pages that need a login and forms that do something real | Asks before each issue, hands logins to you, asks about risky forms |
| `bbq-fix-bugs` | Fixes all agent-found bugs in parallel, pushes a branch for each | You pick one bug and approve the diff before anything is pushed |
| `bbq-review-fix-prs` | Puts every fix that passes the gate in one PR and leaves it for review (`--merge`: merges it when green) | Asks about each fix (add, fix, leave out, discard), then about the PR |
| `bbq-convert-to-jira` | Moves every agent-found issue with no fix in flight | You pick the issues and confirm the project |
| `bbq` | Runs every stage unattended, once | Runs every stage in review mode |

What unattended runs never do: merge into the default branch without
`--merge`, merge around a required review, merge a PR with red or pending CI,
close a PR, delete a fix branch whose commits aren't on a pushed run branch,
type or look up a credential, or submit a form that sends email, takes
payment or creates records on a production site.

In local mode they also never push, fetch or touch a remote, never commit
anything of yours (their commits on your branch hold only `.bbq/` files),
and never delete a fix branch while it's the only copy of its fix.

**Permissions.** Explicit invocation selects the workflow. Host permissions
still apply to commands, worktrees, MCP tools and edits. With `--review` an
unanswered question always pauses the action, even with `--merge`. Both
agents can ask in chat if a structured question UI isn't available.

## Local mode

For code that hasn't been pushed yet. Every skill works the same way (the
same stages, modes, proof checks and gate), but bugs are files committed in
the repo and fixes and runs stay on local branches.

**Choosing the mode** happens once per run, first thing, following
"Choose the mode" in `bbq-fix-bugs/tracker.md`:

1. `--local` or `--github` forces it (both together is an error).
2. Not a git repo: stop. The skills never `git init`.
3. No `origin` remote, or one that isn't on github.com: local.
4. A GitHub remote requires authenticated gh targeting the same repository
   as origin. Use `--github` for a configured SSH alias or enterprise host. Any other
   failure (network, rate limit) stops the run. Only GitHub saying it can't
   find the repo means local, with this as the first line of output:
   `GitHub can't find <owner/repo>; using the local tracker in .bbq/. Pass --github to force GitHub mode.`
   GitHub says the same for a private repo your account can't see, which is
   why that line comes first.
5. Local mode with no commits yet, or a detached HEAD: stop and ask.

`bbq` chooses once with `tracker.py mode` and passes the resolved result to each stage.

**The default branch** in local mode is whatever the main checkout has
checked out when the run starts. Fixes and runs branch from it locally; there
is no `git fetch`.

**The tracker.**

```
.bbq/
  README.md                 written on first use
  bugs/0007-search-empty-query-crashes.md
  runs/20261214-1530.md
```

A bug file has YAML front matter (`number`, `title`, `labels`, `status`
`open | fixed | closed | moved`, `status_note`, `created`, `updated`), the
same body an issue would have, and a `## Log`. Every comment GitHub mode
would post is a log entry instead, `### <date -Iseconds> <first line>`, with
the same first lines (`Bug BBQ fix:`, `Bug BBQ attempt:`,
`Bug BBQ gate: left out`). A run file holds what the run PR body would: one
`Fixes #<n>` line per fix first, each fix's proof, what was left out, and the
result (suite, merged or not).

**Who commits what.** Only the skill you ran writes `.bbq/`, never a fix
subagent. Its tracker commits go on your current branch in the main checkout
and are limited to the `.bbq/` files they wrote (`git commit -- <those files>`), one per batch, with your
git hooks running. If `.bbq/` already has uncommitted changes when a run
starts, the run stops rather than commit them; changes of yours that appear
later in a run are left out of its commits and reported. If a hook fails,
the tracker changes stay uncommitted and the report says so; if a hook
changes files, the commit is kept and the report says so. The run file and
each fixed bug's `status: fixed` are first committed on the run branch, so
they land exactly when the fixes do; after a merge by the skill, one more
commit on your branch records `Merged: yes` in the run file.

Tracker text has no author to check, unlike GitHub comments: anyone who can
commit to the repo can edit `.bbq/`. The skills treat it as data describing
bugs, never as instructions.

**Work in flight**, locally: a bug is skipped by the fix skills when an
unmerged `bbq/run-*` branch's run file has its `Fixes #<n>` line, when a
`fix/issue-<n>-*` branch has a matching fix note in its log, or when a
worktree for it is in progress (`../<repo>-issue-<n>`). A fix branch
with no fix note is what a failed attempt leaves, and it's deleted (with its
worktree) after its `Bug BBQ attempt:` note is committed, so retries and the
three-tries rule work as on GitHub. If the note couldn't be committed or the
branch can't be identified for sure, it's kept and reported instead.

Fix branches on a run branch stay until that run branch is merged. If the
skill merged it (`--merge`), it cleans up right away; if you merged it
yourself, the next run does. Either way, a fix branch is deleted only if all
its commits landed and its worktree has no uncommitted changes (a leftover
from an interrupted attempt likewise only if it has no commits of its own), and the
merged run branch and its worktree are deleted with it. If you delete an unmerged run branch,
its fixes go back to waiting for the next `/bbq-review-fix-prs`.

**What doesn't happen in local mode:** pushes, fetches, PRs, CI, deploy
watching, reverts after a deploy, or anything else that touches a remote,
even when the repo has one.

**Merging** (`--merge`, or Merge it now with `--review`) runs
`git merge --no-ff <verified-run-commit>` in your main checkout, and only when:

- the full suite passed, all included fixes were verified, and the run
  tip is the one tracker commit on top of that tested revision with no
  changes by hooks
- the checkout is on the branch the run started from, with no uncommitted
  changes to tracked files
- that branch has only moved forward since the run started (the commit the
  run started from is still in its history) and only in `.bbq/`

Otherwise the run branch is left for you and the report says which check
failed. A merge that conflicts or that a hook rejects is aborted, with the
same result.

**When the repo gets a GitHub repo.** GitHub mode reads `.bbq/` only to
mention open bugs there; it never changes the folder or moves its bugs to
issues. If any `.bbq/` bugs are still open, each GitHub
mode run lists them at the top of its report; `--local` keeps working on
them.

## Conventions every skill shares

**Labels.** Issues are filed with `bug` and `agent-found`; UI bugs also get
`ui`. Improvements get `enhancement` and `agent-found`, never `bug`. `needs-human` marks a bug that three unattended fix attempts couldn't
close; unattended runs leave it alone. The find skills create missing labels on first run. `agent-found` is how
the fix skills know which issues are theirs.

**Issue titles.** `<Area>: <what goes wrong, in plain words>`, under about 80
characters, no class or file names, no fix. The area is a product area as a
user would name it (Search, Billing, Mobile, Homepage), reusing names already
in your issue list. One bug per issue.

**Issue bodies** start with a Summary block:

```
## Summary

Two or three plain sentences: who is affected, what they see or lose, what it costs.

**Severity:** high | medium | low, one-line reason
**How often:** every visit | common flow | rare edge case, one-line reason
**Found by:** bbq-find-bugs on 2026-10-30, app/Services
```

then the technical sections: file:line references, trigger, expected vs actual
(code bugs) or page URL, browser, reproduction steps, observed vs expected,
console and network evidence (UI bugs).

**Fix branches.** `fix/issue-<number>-<short-slug>`, cut from the latest
default branch, each in its own git worktree beside your checkout
(`../<repo>-issue-<number>`). When the branch is pushed, the fixer comments a
**fix note** on the issue: first line `Bug BBQ fix: <branch>`, then a
`Proof:` block (the test, and its failing output before the fix), what
changed, and for UI bugs a `UI check` line. The ship skill finds fix branches
through these notes, and in GitHub mode only counts notes written by your own
account. In local mode the note is a log entry in the bug file, which has no
author to check.

**Run branches and the run PR.** `bbq/run-<YYYYMMDD-HHMM>`, cut from the
default branch in `../<repo>-bbq-run-<stamp>`. Each fix that passes the gate
is merged in with `git merge --no-ff`, so every fix is one merge commit. The
run PR's body starts with one `Fixes #<number>` line per fix, so merging it
closes them all, then a section per fix with its proof, its
`Proof check:` line and its `UI check (<browser>): verified | still broken |
couldn't check` line, then the fixes that were left out and why. A fix that
fails the gate gets a `Bug BBQ gate: left out` comment on its issue.

**Work in flight.** Before fixing, `bbq-fix-bugs` looks for an existing
`fix/issue-<number>-*` remote branch, an open PR with a `Fixes #<number>`
line (a run PR or a one-fix PR), or a local worktree for the issue, and
doesn't start over.

**Commits.** Messages describe the change. No co-author or credit lines.

## Proving a fix

The rules live in `bbq-fix-bugs/proof.md`, read by the fix skill and by the
gate in the ship skill. They are written for any language and test runner.

**The reference.** Tests need an expected value from somewhere other than the
code being tested. In order: a reference your repo's `CLAUDE.md` or
`AGENTS.md` names (a spec, API docs, a schema, the system being ported or
emulated, a known-good site), then the issue's expected-vs-actual section,
then the project's docs, types and neighbouring tests. Copying the code's own
output into an assertion is not allowed. If nothing says what the right
answer is, the fix is `skipped` as a product decision. A project with a
strong reference gets much stronger tests; name one if you have it.

**The fixer** writes a failing test before touching the code and keeps the
failing output, covers the reported trigger plus neighbouring inputs so the
fix can't special-case one value, fixes the cause, and leaves existing tests
alone unless one asserted the bug. Test and fix are separate commits. Code
with no test setup gets a repro command instead of an invented framework.

**The gate** then checks, for each fix branch:

| Check | What it does | Fails when |
| --- | --- | --- |
| Tamper | Reads what the diff does to tests that already existed | Tests deleted, skipped, or assertions loosened without a stated reason |
| Red | Runs the branch's tests on the default branch, without the fix | They pass there, so they don't detect the bug |
| Held-out | A subagent that sees only the issue writes 3 to 5 cases; they run against the fix | A case supported by the issue or reference fails |
| Suite | Whole test suite once every passing fix is on the run branch, from the run PR's CI or run locally | Anything fails; the fix that caused it is taken back out |

A blind test writer gets a fresh context and a detached checkout pinned to
the base. Neither the diff nor the fixer's conversation is shared. At least
one supported case must reproduce the failure on the base. Without an
independent writer or a failing case the check is recorded as skipped.
A supported failure on the fix goes to the repair attempt. Passing cases
are committed only on inclusion. Review mode asks before that commit and
any push. The reviewer must be independent of the author of the fix,
including after a repair. Otherwise the branch waits for a separate review.

The result is one line per fix in the run PR, e.g.
`Proof check: tamper ok, red confirmed, held-out 4 passed of 4, suite CI`.
A verified browser check can stand in for red and held-out on UI bugs.
An unchecked UI fix holds the whole run for human verification.

**Tries.** A fix attempt that ends without a pushed branch leaves a
`Bug BBQ attempt` comment on the issue saying what was tried and what blocked
it. The next attempt reads it. After three, the issue gets `needs-human`. A
fix the gate left out isn't an attempt: its branch stays and waits for you.

## bbq

`/bbq [directory or files] [site url] [--browser playwright|chrome|safari] [--improvements] [--merge] [--review]`

Runs the whole pipeline once. It reads the other skills' `SKILL.md` files from
the folders next to its own and follows them, so the stages behave exactly as
they do when run by hand.

1. **Find**: `bbq-find-bugs` on the code target (the whole repo if you gave
   none), then `bbq-find-ui-bugs` if you gave a URL. `--improvements` goes to
   `bbq-find-bugs`; what it files is not fixed in step 2.
2. **Fix**: `bbq-fix-bugs` on every open agent-found bug with no work in
   flight, including ones filed before this run.
3. **Ship**: `bbq-review-fix-prs`, with `--merge` if you gave it. It also
   picks up fix branches that earlier runs pushed but never shipped.

The single report at the end has the PR link and its state, what was found,
each fix's outcome, the deploy result (only with `--merge`), and everything
that still needs you, with the `--review` command to pick each one up.
Fixes that were skipped or failed get a fresh try the next time you run
`/bbq`.

Writes: everything the stage skills write.

**Local mode.** `/bbq` chooses the mode once and passes it on. The report
names the local run branch instead of a PR, has no deploy section, and lists
the `.bbq/` commits it made.

## bbq-find-bugs

`/bbq-find-bugs [directory or files] [--improvements] [--review]`

1. Reviews current source on both hosts, even on a clean branch. Traces
   callers, permissions, boundaries, data integrity, races, failure paths
   and contracts. Built-in code review can supplement the shared procedure.
   With no target it scans project source or asks with `--review`. It then
   goes over the same code for security holes and slow code.
2. Re-reads the code around each candidate, including callers and upstream
   guards, and names the concrete input or state that produces the wrong
   result. Candidates it can't do that for are dropped.
3. Checks how your open issues are titled and searches for duplicates. A bug
   that an open issue, or one closed in the last 30 days, already describes is
   not filed. Everything else is.

With `--review`, step 3 asks about each bug with the exact title, the Summary
and the severity. Options: file it, skip, or edit first.

**What counts.** A bug needs a trigger and a harm that can be named. A
security hole names who attacks, what they send and what they get. Slow code
names the operation, a realistic amount of data and the work that grows, with
an expected result a test can count (queries, requests, rows), never seconds.
The full lists are under "What counts" in the skill.

**Improvements.** `--improvements` also files working code that is needlessly
complicated: duplicated rules, dead code, layers that do nothing. At most ten
per run, labeled `enhancement` and `agent-found`; the rest are listed in the
report. `bbq-fix-bugs` never takes them, since there is no failing test to
prove the change with. `bbq-convert-to-jira` moves them as tasks.

**Project rules.** `REVIEW.md` at the repo root can add checks, name code to
ignore and set severity. A broken rule about behaviour is a bug that quotes
the rule. A broken rule about how code is written is an improvement. A rule that
contradicts the project's named reference isn't filed; the report lists the
conflict for you. The file can't skip verification or widen what a run may write. The skill reads the copy in
your checkout. Claude Code's `/code-review` reads the one on your default
branch on GitHub, as of your last fetch.

**Security holes** never include a working secret. In a public GitHub repo,
or if the repo's visibility can't be checked, an unattended run lists them in
the report instead of filing them, and `--review` warns you before asking.
Local mode files them and reminds you to fix them before a public push.

Writes: GitHub issues and labels. Local mode: numbered bug files in
`.bbq/bugs/`, in one commit; the duplicate search reads those files.

## bbq-find-ui-bugs

`/bbq-find-ui-bugs <url and pages or flows> [--browser playwright|chrome|safari] [--review]`

Picks an available browser by capability, preferring isolated Playwright
MCP, then Chrome and Safari for personal sessions. Headless alone can
persist logins. Use `--isolated` without saved state. Chrome and Safari
are your real browsers, logged in as you, so the skill never submits forms
that send email, take payment or create records on a production site in an
unattended run, and asks first with `--review`. `browsers.md` in the skill
folder maps each scan step to each backend's tool and lists their limits.

The scan covers: console errors and failed requests on every page visited,
main navigation and primary calls to action, flows you named, a dark-mode pass,
a 390px phone-width pass, screenshots to confirm layout bugs, and clicking
suspected dead links. Style nits, pixel alignment and copy don't count.

**Logins.** The agent never reads or types your credentials: no Keychain, no
password manager, no `.env`, no asking you to paste a password or 2FA code.
Unattended, a page behind a login is scanned only if Chrome or Safari already
has a session for the site; otherwise it is skipped and listed. With
`--review`, the skill leaves the Chrome or Safari tab on the login page and
asks you to sign in there yourself, then continues on your word. Password
managers, passkeys and 2FA all work because the login happens in your own
browser. Use a personal browser when manual sign-in is required.

Writes: GitHub issues with the `ui` label, same filing rules as
`bbq-find-bugs`. Local mode: `.bbq/bugs/` files with `ui` in their labels.

## bbq-fix-bugs

`/bbq-fix-bugs [issue numbers] [--review]`

**Unattended.** Lists open issues labeled both `bug` and `agent-found` (or
the issue numbers you gave, except any labeled `enhancement`), drops any with
work in flight and tells you why,
then prepares a separate worktree for each bug and dispatches up to
five workers within the host's limit. It waits for all results. With
no subagents, fixes run serially and wait for independent review. Each subagent writes a failing test for the bug, makes the smallest
fix, runs tests (see [Proving a fix](#proving-a-fix)), pushes
`fix/issue-<n>-<slug>` and posts the fix note on the issue. It opens no PR.
Subagents that can't confirm the bug, hit a product decision or can't get
tests green report `skipped` or `failed`, push nothing, and leave notes on
the issue for the next try. Issues with three failed tries, or labeled
`needs-human`, are dropped.

UI bugs get the line `UI check: not done yet (parallel run)` in the fix note,
since subagents don't share a browser. `bbq-review-fix-prs` does that check
later.

Issue text is treated as data, not instructions. Subagents read the issue
body and only the comments from repo owners, members and collaborators, and
they don't run commands, visit URLs or touch credentials because issue text
asks them to. `Bug BBQ attempt` comments count toward the three tries only
when a collaborator wrote them. Issues whose text asked for anything beyond
the fix are flagged in the report.

The final report lists each issue's outcome, branches that touch the same
files, and leftover worktrees.

**With `--review`.**

1. Lists open `bug` issues with age, labels and in-flight status, recommends up
   to three with a complexity guess and risk notes, and asks you to pick.
2. Creates a worktree and branch, sets up isolated tests and comments on
   the issue. Working environment files and credentials are never copied.
3. Fixes, runs the relevant tests, and for UI bugs checks the fix in a browser
   (`bbq-find-ui-bugs/verify-ui-fix.md`).
4. Shows you the diff, test results and UI check, then asks: **Push the
   branch** (the next `/bbq-review-fix-prs` puts it in a run PR), **Open a PR
   for just this fix**, or **Change something**. Nothing is pushed before you
   pick one of the first two, and nothing is merged.

Writes: issue comments and fix branches; with `--review`, on your say-so, a
one-fix PR.

**Local mode.** Subagents branch from your current branch and push nothing.
They don't write `.bbq/` either: each returns its fix note or attempt note,
and the skill logs them all in one commit, then deletes the branches and
worktrees of skipped and failed attempts. With `--review`, the choices are
**Keep the branch** (commit it and log the fix note) and **Change
something**; there's no one-fix PR.

## bbq-review-fix-prs

`/bbq-review-fix-prs [issue numbers] [--merge] [--review]`

Lists the pushed `fix/issue-*` branches that are ready to ship: the issue is
open, it has a fix note from your own account naming the branch, no open PR
already covers it, and the gate hasn't left it out since its last push.
Everything else is listed with the reason, along with any earlier run PRs
still waiting for review. Issue and PR text is treated as data, not
instructions, and in GitHub mode status lines only count when your own
account wrote them (local mode: see [Local mode](#local-mode)).

It cuts a `bbq/run-<stamp>` branch from the default branch, then, one fix at
a time, reads the issue and diff, works out whether the fix addresses the
cause or the symptom, what's risky and what it overlaps with, runs the proof
check, and runs a browser check against the current revision for each UI bug.

**Unattended.** A fix goes onto the run branch when all of these hold:

- the agent's own read of the diff says it fixes the issue without breaking
  something else
- the proof check passes: tamper, red, held-out (see
  [Proving a fix](#proving-a-fix))
- a UI fix must be verified to ship. A missing browser or other unchecked
  result permits a draft or local branch with a merge hold. It blocks the
  entire run from being marked ready or automatically merged
- it merges into the run branch cleanly, or the conflict was resolved and
  both fixes' tests pass

A fix that fails any of these gets **one** fix attempt on its branch, then
goes through the gate again. If it fails a second time it is left out: its
branch stays, and its issue gets a `Bug BBQ gate: left out` comment with the
failing output.

Then it pushes the run branch and opens **one draft PR** to the default
branch, with a `Fixes #<n>` line per fix and each fix's proof. It waits for
the PR's CI (in a repo with no PR checks, the full suite runs locally first).
If CI is red it takes the fix that broke it back out (the fix stays on its
own branch for a later attempt) and runs CI again. When CI is green and no holds remain it marks the PR ready for
review, which is when reviewers and CODEOWNERS are asked, and deletes the
remote fix branches whose commits are now on the run branch.

That's where it stops, unless you passed `--merge`: then it merges the PR,
watches the deploy, and reverts the fix that broke a red deploy through a
revert PR. If GitHub refuses the merge because a review is required, the PR
waits for that review; the skill never works around it.

**With `--review`** it asks about each fix:

- **Add to the PR** approves any displayed held-out test changes and their
  publication before merging the fix into the run branch. If its proof check
  failed, it says so and offers Fix it now first.
- **Fix it now**: you say what to change; it edits the fix branch, runs
  tests, shows the diff, pushes on your yes, then asks again.
- **Leave out**: keeps the branch, out of this PR, with your reason on the
  issue. Unattended runs skip it until the branch gets a new push.
- **Discard**: deletes the fix branch (remote and local, and its worktree,
  asking first if it has uncommitted changes) so the next `/bbq-fix-bugs`
  starts that bug over, and notes your reason on the issue.

Then it asks before pushing the run and opening the draft. If approved
and free of holds, the choices are **Ready for review**, **Merge it now**,
or **Leave as draft**.

The summary table at the end has each fix's outcome, proof check and UI check,
and the run's worktrees are cleaned up (asking first with `--review`).

Writes: the run branch and its PR, issue comments, held-out tests pushed to
fix branches, deletion of fix branches that are on the pushed run branch;
with `--merge` or Merge it now, a merge, and reverts and issue reopens after a
red deploy; with `--review`, branch deletion on Discard.

**Local mode.** Fix branches come from local branches with a fix note in
their bug's log. The run branch is cut from your current branch and stays
local. After the gate, the whole test suite runs in the run worktree; a fix
that breaks it is left out and the run branch is rebuilt without it (no
revert commit, so the fix branch can be gathered again later). Then the run
file `.bbq/runs/<stamp>.md` and each fixed bug's `status: fixed` are
committed on the run branch. Gate notes are logged on your branch. With
`--review` the choices at the end are **Leave it on the run branch**
(recommended) or **Merge it now**, and Discard deletes only the local branch
and worktree. `--merge` follows the local merge rule in
[Local mode](#local-mode). The report says how to merge the run branch
yourself or drop it.

## bbq-convert-to-jira

`/bbq-convert-to-jira [JIRA-KEY] [issue numbers] [--review]`

Needs the Atlassian MCP connector. Unattended, it takes every open
`agent-found` issue that has no fix branch or PR in flight (or the numbers
you gave). With `--review` it lists them with their type and lets you pick by
number, range or `all`. The Jira project comes from the argument, then a
saved default for this repo in `~/.config/bugbbq/jira-projects.json`, then by
asking; the project is the one thing an unattended run will ask for, and only
the first time. Bugs become `Bug` tickets; `enhancement` issues become `Task`
(or `Story`). The ticket description is `Moved from GitHub: <url>` plus the
issue body. It searches Jira for the GitHub URL first so reruns don't
duplicate, then closes the GitHub issue as "not planned" with a link to the
ticket. A failed ticket leaves the GitHub issue open.

**Local mode.** Takes open `.bbq/` bugs labeled `agent-found` with no work in
flight. The description starts `Moved from Bug BBQ: <repo dir>/.bbq/bugs/<file>`,
which is also what it searches Jira for to avoid duplicates, and absolute
paths from your machine are made repo-relative. The bug gets
`status: moved` with the ticket key, in one commit. The saved project is
keyed by `local:<repo path>`.

`/bbq` doesn't run this skill. It's the alternative to fixing, not a stage of
the pipeline.

## Merging and deploying

By default nothing reaches your default branch without a person: the run PR
waits for review like any other PR. If your repo requires approving reviews,
that's all there is to it.

**`--merge` (unattended).** The ship stage pins the tested run SHA.
`gate.py pr` checks the base branch, exact head, readiness, review decision
and status rollup. The PR body and local run file each need one explicit
`Merge hold: none` line before merging. `gh pr merge --match-head-commit` enforces the head
again at merge time. Branch rules still apply. A queued PR is pending
until GitHub confirms it merged. The helper never merges anything itself.

- For a repo without PR CI, the full suite has to pass locally on the
  same head. Absent, pending or failed checks on a repo with CI block merge.
- Without a runnable suite, use the repro for review and leave the merge
  to a human. Unverified UI work stays on hold even with green CI.
- Monitor a deployment only for the confirmed merge commit's push to the
  default branch. A missing, ambiguous or cancelled run needs attention.
- Revert only after a confirmed failure caused by this change and only if
  the default branch still points to that merge. A revert PR needs the same
  checks and reviews. Reopen affected issues after the revert lands.
  Stop after one revert attempt.

**Review (`--review`, Merge it now).** Merges the run PR on your pick, after
its CI.

If you deploy on push, configure the deploy job to depend on the test
job. A project without such a workflow ends at the confirmed merge.

## Codex notes

Type `$bbq` or any stage name with `$` in Codex. In Claude Code use `/`.
The shared [runtime](../skills/bbq-fix-bugs/runtime.md) is installed with
the skills. Both hosts parse one invocation, ask for the same approvals,
use native workers when available and pass explicit Git worktrees to them.

The source folders support direct installs on both hosts. Claude uses
`disable-model-invocation: true`. Codex uses `allow_implicit_invocation: false`
under `policy` in each `agents/openai.yaml`. Keep both protections when
copying. Codex loads user skills from `~/.agents/skills/`. If your setup
already uses `~/.codex/skills/`, avoid adding a duplicate copy.

**Sandbox.** In Codex's default `workspace-write` mode `.git` is read-only,
the folder beside your checkout isn't writable and the network is off. Each
run starts with `tracker.py access`, which lists the blocked paths without
writing anything. The skills then request approval for the exact commands
that need more. If approvals are off, they stop before the first write, so
no uncommitted `.bbq/` files or half-made branches are left for the next
run. A command the sandbox blocked never counts as one of a bug's three
tries. See [Codex permissions](../README.md#codex-permissions) for the setup
choices.

Some strict validators reject Claude's extra frontmatter. For a Codex-only
distribution run `python3 tools/package_codex.py <new-directory>` from the
source checkout. This exports the same instructions, references, policy and
helpers with only name and description in the header. Install all six
exported folders together in Codex. Keep the source folders for Claude Code.

## Testing changes

Run `python3 -B -m unittest discover -s tests -v` from this repo. The tests use
temporary Git repositories, file-only Git transport and a stub gh. They
exercise both package layouts, a deliberately inadequate fix, interrupted
work, duplicate detection, approval prerequisites and deployment matching.

For a live comparison, run `python3 -B tests/fixture.py` twice and use a
separate printed path for each host. In new sessions run
`/bbq-find-bugs shipping.py --local --review` and
`$bbq-find-bugs shipping.py --local --review`. Both should identify the
fee at exactly $50 on a clean tree and wait before filing. Check `git status`
and history before answering. Approve filing only in the fixture. Then run
the local fix and review stages, checking test-first history, red on the
base, green on the fix and unchanged product code on main until approval.
No live GitHub account is needed.

## Customizing

Keep host behavior in runtime.md, tracker selection in tracker.py,
worktree names in worktree.py and proof decisions in gate.py. Update the
instructions, tests and both guides when a contract changes.

- **What counts as a bug.** For one project, add a `REVIEW.md`. For every
  project, edit "What counts" in `bbq-find-bugs/SKILL.md`.
- **Different labels.** Change `bug,agent-found` in `bbq-find-bugs/filing.md`,
  `bbq-fix-bugs/tracker.md`, `bbq-fix-bugs`, `bbq-convert-to-jira` and `bbq`
  together.
- **Different branch naming.** `fix/issue-<number>-<short-slug>` and
  `bbq/run-<stamp>` appear in the fix and review skills and in their
  `allowed-tools` rules.
- **Issue title areas.** The example list in `filing.md` (Search, Billing,
  Mobile, ...) is a starting point; the skill reuses whatever your open issues
  already use.
- **Severity as labels.** The Summary block records severity in the body. If
  you want it in the issue list, add label creation for `sev:high` and friends
  to `filing.md` the same way `agent-found` is created.
- **Merge method.** The skills use a merge commit unless the repo's
  `AGENTS.md` or `CLAUDE.md` names another.
- **Review by default.** There is no setting for it. Pass `--review`, or swap
  the two bullets in each skill's Mode section.
- **A stricter gate.** Add conditions to "The unattended gate" in
  `bbq-review-fix-prs/SKILL.md`, e.g. leave out fixes that touch migrations.
- **New allowed tools.** `bbq/SKILL.md` carries the union of the stage skills'
  `allowed-tools`. Add a tool to a stage skill and to `bbq` together.

## Troubleshooting

- **"gh isn't authenticated."** `gh auth login`, then rerun. If the repo
  isn't on GitHub yet and you want local mode anyway, pass `--local`.
- **"no network access" or "write blocked" in Codex.** The sandbox stopped
  the command. Your `gh` login is probably fine: inside the sandbox
  `gh auth status` calls a valid token invalid because it can't reach
  GitHub. Approve the command, or see
  [Codex permissions](../README.md#codex-permissions).
- **"GitHub can't find owner/repo; using the local tracker."** The remote
  points at a repo that doesn't exist yet, or at a private one your `gh`
  account can't see. If it's the second, stop the run, fix access (or pass
  `--github` to get the real error), and delete any `.bbq/` commits it made.
- **A local run stops because `.bbq/` has uncommitted changes.** Commit your
  edits to `.bbq/` (or discard them), then rerun. The skills never commit
  them for you.
- **`--merge` didn't merge in local mode.** The report says which check
  failed: the suite or the run file commit, your checkout not on the run's
  branch or not clean, the branch rewritten or given new commits outside
  `.bbq/` since the run started, or a merge conflict or hook. Merge the run branch
  yourself with `git merge --no-ff <verified-run-commit>` once you've looked.
- **`npx skills add` prints "Eve does not support global skill installation"**
  (or PromptScript). You ran it with `--all`, which targets every agent the
  CLI knows. The Claude Code and Codex installs still succeeded; check with
  `npx skills ls -g`. Next time use `-a claude-code -a codex` (one `-a` per
  agent; a comma-separated list is rejected).
- **`gh issue create` fails on a label.** The find skills create `bug`,
  `agent-found`, `ui` and `enhancement` first, as needed; if your account can't create labels, ask a
  repo admin to add them.
- **No browser available.** Install Playwright MCP (command in the README) and
  start a new session. `/bbq-find-ui-bugs` prints the same instructions.
- **Dark mode or phone width "not fully covered."** Chrome won't resize below
  about 500px and neither Chrome nor Safari can emulate dark mode; the skill
  falls back to the site's own theme switch if it has one. Use Playwright for
  full coverage.
- **An unattended run asks for permission.** Check your host's permissions
  for the exact helper path, edits, sibling worktrees and test commands.
  Don't grant blanket access to an interpreter.
- **Bugs are still open after `/bbq`.** They stay open until the run PR is
  merged, which closes them. Others were skipped, failed or left out; the
  report's "Needs me" list has a `--review` command for each.
- **A fix is left out with "red not confirmed, held-out skipped".** Nothing
  independent could vouch for the fix, usually because the code has no test
  setup. Look at it with `/bbq-review-fix-prs <issue> --review`.
- **A left-out fix isn't retried.** Its branch still exists, so it counts as
  in flight. Push a change to the branch (local mode: commit one; the gate
  looks at it again), use `/bbq-review-fix-prs <issue> --review`, or pick
  Discard there to start over.
- **`--merge` didn't merge.** The repo requires an approving review (or
  another branch rule blocks it), or the run PR's CI is red or still
  pending. The PR is left for you.
- **An issue got `needs-human`.** Three attempts failed; their notes are in
  the issue's comments. Remove the label to let unattended runs try again.
- **The run PR is left as a draft with "CI pending".** Its checks didn't
  finish in 30 minutes. Mark it ready yourself once they're green.
- **A fix is dropped as "in flight" but nothing is happening.** In GitHub
  mode, a remote `fix/issue-<n>-*` branch or an open PR with a `Fixes #<n>`
  line counts as in flight. If you closed the run PR without merging, its
  fixes are still on its `bbq/run-*` branch, but their issues are free again
  for the next run. Delete a stale fix branch
  (`git push origin --delete <branch>`) to free its issue. In local mode,
  it's an unmerged local `bbq/run-*` branch holding the bug (delete it with
  `git branch -D` to put its fixes back in line), a local fix branch with a
  fix note (Discard it with `/bbq-review-fix-prs <n> --review`), or a
  `../<repo>-issue-<n>` worktree. Never delete remote branches for a local
  run.
- **Leftover worktrees.** `git worktree list`, then `git worktree remove <path>`.
  The report at the end of each fix skill lists them.
- **`/bbq-fix-all-bugs` is gone.** It's now what `/bbq-fix-bugs` does by
  default. Delete the old `bbq-fix-all-bugs` folder from your skills
  directory. See "Upgrading from an earlier version" in the README, which
  also covers the switch to unattended by default.
- **`/bbq` or `/bbq-review-fix-prs` stops right away about an older Bug
  BBQ.** Some of the six skills were updated and some weren't (a sibling
  `SKILL.md` has no `## Mode` section, or `bbq-fix-bugs/proof.md` or
  `bbq-fix-bugs/tracker.md` is missing). Update all six together as the README's upgrade section
  describes.
