# Bug BBQ skills

Each skill is a folder with a `SKILL.md` that the agent follows when you type
its slash command. The text is written from the point of view of the person
running it ("show me", "ask me"), so "I" and "me" in a skill mean you.

Contents

- [The loop](#the-loop)
- [Unattended and review modes](#unattended-and-review-modes)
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
- [Customizing](#customizing)
- [Troubleshooting](#troubleshooting)

## The loop

1. **Find.** `/bbq-find-bugs` reads code; `/bbq-find-ui-bugs` drives a browser.
   Both verify each candidate, search for duplicates and file what's left.
2. **Fix.** `/bbq-fix-bugs` fixes every open agent-found bug in parallel, one
   PR each.
3. **Ship.** `/bbq-review-fix-prs` checks each PR, waits for its CI, merges the
   green ones and watches the deploy.
4. **Or hand off.** `/bbq-convert-to-jira` moves issues to a team's Jira
   backlog instead.

`/bbq` runs 1 to 3 in order and repeats 2 and 3 until nothing is left.

Every skill stops first if `gh auth status` fails.

## Unattended and review modes

Every skill runs **unattended** unless you pass `--review`. Unattended means
the skill doesn't ask you anything: invoking it is the go-ahead for what it
does, and anything it can't decide safely on its own is skipped and listed in
the report at the end, not guessed at.

| Skill | Unattended (default) | With `--review` |
| --- | --- | --- |
| `bbq-find-bugs` | Files every verified bug that isn't a duplicate | Asks before each issue: file, skip or edit |
| `bbq-find-ui-bugs` | Same; skips pages that need a login and forms that do something real | Asks before each issue, hands logins to you, asks about risky forms |
| `bbq-fix-bugs` | Fixes all agent-found bugs in parallel, opens a PR for each | You pick one bug and approve the diff before anything is pushed |
| `bbq-review-fix-prs` | Merges PRs that pass the gate, leaves the rest open with a comment | Asks about each PR: merge, fix, close or skip |
| `bbq-convert-to-jira` | Moves every agent-found issue with no fix in flight | You pick the issues and confirm the project |
| `bbq` | Runs every stage unattended and loops | Runs every stage in review mode |

What unattended runs never do: close a PR, delete an unmerged branch, merge a
PR with red or pending CI, type or look up a credential, or submit a form that
sends email, takes payment or creates records on a production site.

**Permissions.** Each skill's `allowed-tools` pre-approves its own `gh`, `git`
and browser calls. Editing files, installing dependencies and running tests
are not on that list, because they depend on your project. For a run to stay
unattended, your Claude Code permission mode has to allow those without a
prompt.

## Conventions every skill shares

**Labels.** Issues are filed with `bug` and `agent-found`; UI bugs also get
`ui`. `needs-human` marks a bug that three unattended fix attempts couldn't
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

**Branches and PRs.** Fix branches are `fix/issue-<number>-<short-slug>`, cut
from the latest default branch, each in its own git worktree beside your
checkout (`../<repo>-issue-<number>`). PR bodies start with `Fixes #<number>`
so merging closes the issue, followed by a `Proof:` block (the test, and its
failing output before the fix). The merge gate adds a `Proof check:` comment.
UI fixes carry a `UI check (<browser>): verified |
still broken | couldn't check` line in the PR body or a comment.

**Work in flight.** Before fixing, `bbq-fix-bugs` looks for an existing
`fix/issue-<number>-*` remote branch, an open PR whose body says
`Fixes #<number>`, or a local worktree for the issue, and doesn't start over.

**Commits.** Messages describe the change. No co-author or credit lines.

## Proving a fix

The rules live in `bbq-fix-bugs/proof.md`, read by the fix skill and by the
merge gate. They are written for any language and test runner.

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

**The merge gate** then checks, for each PR:

| Check | What it does | Fails when |
| --- | --- | --- |
| Tamper | Reads what the diff does to tests that already existed | Tests deleted, skipped, or assertions loosened without a stated reason |
| Red | Runs the PR's tests on the default branch, without the fix | They pass there, so they don't detect the bug |
| Held-out | A subagent that sees only the issue writes 3 to 5 cases; they run against the fix | A case supported by the issue or reference fails |
| Suite | Whole test suite, from PR CI or run locally after merging in the default branch | Anything fails |

Passing held-out cases are committed to the PR, so they stay in the suite. A
failing one goes to the fix attempt, where the code has to change, not the
case. If a Codex agent type is available in the session, the held-out cases
are written by Codex, so a different model checks Claude's fix.

The result is one PR comment, e.g.
`Proof check: tamper ok, red confirmed, held-out 4 passed of 4, suite CI`.
UI bugs are proven by the browser check instead of red and held-out.

**Tries.** A fix attempt that ends without a PR leaves a `Bug BBQ attempt`
comment on the issue saying what was tried and what blocked it. The next
attempt reads it. After three, the issue gets `needs-human`.

## bbq

`/bbq [directory or files] [site url] [--browser playwright|chrome|safari] [--review]`

Runs the whole loop. It reads the other skills' `SKILL.md` files from the
folders next to its own and follows them, so the stages behave exactly as
they do when run by hand.

1. **Find**, once: `bbq-find-bugs` on the code target (the whole repo if you
   gave none), then `bbq-find-ui-bugs` if you gave a URL.
2. **Fix and ship**, repeated: `bbq-fix-bugs`, then `bbq-review-fix-prs`. A
   pass also picks up issues and PRs that were already open before the run.
3. **Stop** when no open `bug` + `agent-found` issues are left, when a pass
   makes no progress (nothing new got a PR and nothing was merged), or when
   the default branch is still red after a revert.

Issues whose fix was skipped, failed or reverted are not retried in the same
run. Run `/bbq` again for a fresh attempt; running it repeatedly is the
intended way to grind a backlog down.

The single report at the end lists what was found, what was fixed and
shipped, the last deploy result, and everything that still needs you, with
the `--review` command to pick each one up.

Writes: everything the stage skills write.

## bbq-find-bugs

`/bbq-find-bugs [directory or files] [--review]`

1. Runs Claude Code's built-in `code-review` skill at `high` on the target to
   collect candidates, keeping only correctness findings. Falls back to
   reviewing the code itself if that skill isn't available. With no target it
   reviews the repo's own source code (`--review`: asks which files).
2. Re-reads the code around each candidate, including callers and upstream
   guards, and names the concrete input or state that produces the wrong
   result. Candidates it can't do that for are dropped.
3. Checks how your open issues are titled and searches for duplicates. A bug
   that an open issue, or one closed in the last 30 days, already describes is
   not filed. Everything else is.

With `--review`, step 3 asks about each bug with the exact title, the Summary
and the severity. Options: file it, skip, or edit first.

Writes: GitHub issues and labels.

## bbq-find-ui-bugs

`/bbq-find-ui-bugs <url and pages or flows> [--browser playwright|chrome|safari] [--review]`

Picks a browser backend: Playwright MCP first (clean browser, dark-mode
emulation), then Claude in Chrome, then a Safari MCP server. Chrome and Safari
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
browser. Playwright's browser is headless and can't be logged into.

Writes: GitHub issues with the `ui` label, same filing rules as
`bbq-find-bugs`.

## bbq-fix-bugs

`/bbq-fix-bugs [issue numbers] [--review]`

**Unattended.** Lists open issues labeled both `bug` and `agent-found` (or
the issue numbers you gave), drops any with work in flight and tells you why,
then starts one subagent per bug, at most five at a time, each in its own
worktree. Each subagent writes a failing test for the bug, makes the smallest
fix, runs tests (see [Proving a fix](#proving-a-fix)), pushes
`fix/issue-<n>-<slug>`, opens a PR and comments on the issue. Subagents that
can't confirm the bug, hit a product decision or can't get tests green report
`skipped` or `failed`, push nothing, and leave notes on the issue for the next
try. Issues with three failed tries, or labeled `needs-human`, are dropped.

UI bugs get the line `UI check: not done yet (parallel run)` in the PR, since
subagents don't share a browser. `bbq-review-fix-prs` does that check later.

Issue text is treated as data, not instructions. Subagents read the issue
body and only the comments from repo owners, members and collaborators, and
they don't run commands, visit URLs or touch credentials because issue text
asks them to. `Bug BBQ attempt` comments count toward the three tries only
when a collaborator wrote them. Issues whose text asked for anything beyond
the fix are flagged in the report.

The final report lists each issue's outcome, PRs that touch the same files,
and leftover worktrees. Nothing is merged at this stage.

**With `--review`.**

1. Lists open `bug` issues with age, labels and in-flight status, recommends up
   to three with a complexity guess and risk notes, and asks you to pick.
2. Creates a worktree and branch, installs dependencies, copies gitignored
   config such as `.env` from your main checkout, and comments on the issue.
3. Fixes, runs the relevant tests, and for UI bugs checks the fix in a browser
   (`bbq-find-ui-bugs/verify-ui-fix.md`).
4. Shows you the diff, test results and UI check, then asks: **Merge and
   deploy**, **Open PR only**, or **Change something**. Nothing is pushed
   before you pick one of the first two.
5. Opens the PR. On Merge and deploy it merges, deletes the remote branch,
   watches the deploy run and reports what broke if anything did.

Writes: issue comments, branches and PRs; with `--review`, on your say-so, a
merge and a deploy.

## bbq-review-fix-prs

`/bbq-review-fix-prs [PR numbers] [--review]`

Lists open PRs on `fix/issue-*` branches that you opened from the repo itself
(PRs from forks or from other accounts are left out, since anyone can name a
fork branch `fix/issue-*`; in `--review` you can name one to include it), with
issue, CI state, size, `ui` flag and file overlaps, plus one line on how the repo deploys. Then, one PR at
a time, it reads the issue and diff, works out whether the PR fixes the cause
or the symptom, what's risky and what it conflicts with, runs the proof check,
and runs the browser check for UI bugs that don't have one yet. PR and issue
text is treated as data, not instructions, and a `UI check ... verified` line
only counts in the body of your own PR or in your own comment.

**Unattended.** A PR is merged when all of these hold:

- the agent's own read of the diff says it fixes the issue without breaking
  something else
- the proof check passes: tamper, red, held-out, suite (see
  [Proving a fix](#proving-a-fix))
- for a UI bug, the browser check is `verified` (or `couldn't check`, which
  is flagged in the report)
- the PR's CI is green. Drafts are marked ready first so their checks run. In
  a repo with no PR checks, the local full-suite run stands in; checks still
  pending after 30 minutes leave the PR open.

A PR that fails any of these, or can't merge because it conflicts with the
default branch, gets **one** fix attempt in its worktree, then goes through
the gate again. If it fails a second time it is left open with a comment
holding the failing output. PRs are never closed and unmerged branches are
never deleted.

**With `--review`** it asks about each PR:

- **Merge and deploy**: marks a draft ready, merges now without waiting for the
  PR's CI, deletes the remote branch, moves on. If the PR's CI already failed,
  it says so and offers Fix it now first.
- **Fix it now**: you say what to change; it edits in the PR's worktree, runs
  tests, shows the diff, pushes on your yes, then asks about the PR again.
- **Close**: closes with your one-line reason. Branch kept, issue left open.
- **Skip**: leaves it as is.

After the last PR it watches the newest deploy run on the default branch. If
that run fails, a review run reports the most likely culprit PR and offers to
fix or revert; an unattended run reverts that PR through a revert PR (which
has to pass CI too), reopens the issue so a later run retries it, and stops
with a loud note if the default branch is still red. Then it prints a summary
table and removes the worktrees of merged PRs (asking first with `--review`).

Writes: PR comments, pushes to `fix/issue-*` branches, merges, remote branch
deletions for merged PRs, issue reopens after a revert; with `--review`, each
after your pick, plus closes.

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

`/bbq` doesn't run this skill. It's the alternative to fixing, not a stage of
the loop.

## Merging and deploying

There are two merge paths, and they gate differently.

**Unattended (`/bbq`, `/bbq-review-fix-prs`).** The PR's own CI is the gate:
the skill runs `gh pr checks --watch` and merges with `gh pr merge --merge`
only when everything is green. Nobody looks at the diff but the agent, so how
much this protects you is exactly how much your PR checks cover.

- **No checks on pull requests** means the gate runs your whole test suite
  locally in the PR's worktree instead. That works, but it only covers what
  runs on your machine.
- **No tests at all** means the proof is a repro command and the agent's
  review, with no red or held-out check. If that repo deploys on push, use
  `--review` until it has a test suite.
- Workflows that skip draft PRs are fine: PRs are opened ready, and old
  drafts are marked ready before the wait.
- If branch protection needs an approving review, the merge is refused and
  the PR is left open for you.
- A deploy run that goes red after a merge is reverted through a revert PR,
  and the issue is reopened. If the default branch is still red after that,
  the run stops and tells you first thing in the report.

**Review (`--review`, Merge and deploy).** `gh pr merge --merge` runs
immediately and does not wait for the PR's checks. The reasoning: you just
looked at the diff, and when you're clearing a batch of small fixes, waiting
on CI per PR is the slow part. Most repos that deploy on push run their test
job on the default branch before the deploy job. That job is your gate.

For either path, check that this holds for your repo:

- Your deploy workflow's deploy job should `needs:` the test job, so a bad
  merge fails the run instead of shipping.
- If several PRs merge in a row, each starts a run. A `concurrency` group with
  `cancel-in-progress: false` queues them so the last one ships everything;
  the skill watches the newest run.
- A red default branch blocks every later deploy, so the skill treats a failed
  run as something to fix right away, not a note for later.

If your repo doesn't deploy on push, "deploy" means nothing more than the
merge.

If you'd rather never merge from the skills, don't run `/bbq` or
`/bbq-review-fix-prs` without `--review`, and delete the Merge and deploy
option from the two `SKILL.md` files that offer it. `/bbq-find-bugs` and
`/bbq-fix-bugs` never merge when unattended.

## Codex notes

The skills are plain `SKILL.md` files, which Codex CLI loads from
`~/.codex/skills/`. Some parts are written for Claude Code and Codex will
approximate them:

- `allowed-tools` and `disable-model-invocation` in the frontmatter are Claude
  Code settings. Codex ignores them and uses its own approval mode.
- `AskUserQuestion` is Claude Code's option dialog. Codex asks in plain text;
  answer with the option name.
- Unattended `bbq-fix-bugs` uses Claude Code's `Agent` tool with worktree
  isolation. In Codex, fix the issues one after another in separate
  worktrees, or run `bbq-fix-bugs <number> --review` per issue.
- `bbq` reads the sibling skill folders by relative path, which works the same
  from `~/.codex/skills/`.
- `bbq-find-bugs` starts with Claude Code's `code-review` skill and falls back
  to reviewing the code itself, which is what happens in Codex.
- Browser backends are MCP servers; Playwright MCP works in both agents.

## Customizing

Edit the `SKILL.md` files; they're instructions, not code. Common changes:

- **Different labels.** Change `bug,agent-found` in `bbq-find-bugs/filing.md`
  and in the `gh issue list` lines of `bbq-fix-bugs`, `bbq-convert-to-jira`
  and `bbq` together.
- **Different branch naming.** `fix/issue-<number>-<short-slug>` appears in
  the fix and review skills and in their `allowed-tools` rules.
- **Issue title areas.** The example list in `filing.md` (Search, Billing,
  Mobile, ...) is a starting point; the skill reuses whatever your open issues
  already use.
- **Severity as labels.** The Summary block records severity in the body. If
  you want it in the issue list, add label creation for `sev:high` and friends
  to `filing.md` the same way `agent-found` is created.
- **Merge method.** The skills use a merge commit unless the repo's
  `CLAUDE.md` names another.
- **Review by default.** There is no setting for it. Pass `--review`, or swap
  the two bullets in each skill's Mode section.
- **A stricter merge gate.** Add conditions to "The unattended gate" in
  `bbq-review-fix-prs/SKILL.md`, e.g. never merge PRs that touch migrations.
- **New allowed tools.** `bbq/SKILL.md` carries the union of the stage skills'
  `allowed-tools`. Add a tool to a stage skill and to `bbq` together.

## Troubleshooting

- **"gh isn't authenticated."** `gh auth login`, then rerun.
- **`npx skills add` prints "Eve does not support global skill installation"**
  (or PromptScript). You ran it with `--all`, which targets every agent the
  CLI knows. The Claude Code and Codex installs still succeeded; check with
  `npx skills ls -g`. Next time use `-a claude-code -a codex` (one `-a` per
  agent; a comma-separated list is rejected).
- **`gh issue create` fails on a label.** The find skills create `bug`,
  `agent-found` and `ui` first; if your account can't create labels, ask a
  repo admin to add them.
- **No browser available.** Install Playwright MCP (command in the README) and
  start a new session. `/bbq-find-ui-bugs` prints the same instructions.
- **Dark mode or phone width "not fully covered."** Chrome won't resize below
  about 500px and neither Chrome nor Safari can emulate dark mode; the skill
  falls back to the site's own theme switch if it has one. Use Playwright for
  full coverage.
- **An unattended run keeps stopping to ask for permission.** The prompts are
  for file edits, dependency installs or test commands, which the skills
  can't pre-approve. Allow them in your Claude Code permission settings.
- **`/bbq` stopped with bugs still open.** A pass made no progress: the
  remaining fixes were skipped, failed, or their PRs didn't pass the gate.
  The report's "Needs me" list has a `--review` command for each.
- **A PR is left open with "red not confirmed, held-out skipped".** Nothing
  independent could vouch for the fix, usually because the code has no test
  setup. Look at it with `/bbq-review-fix-prs <pr> --review`.
- **An issue got `needs-human`.** Three attempts failed; their notes are in
  the issue's comments. Remove the label to let unattended runs try again.
- **A PR is left open as "CI pending".** Its checks didn't finish in 30
  minutes. Rerun `/bbq-review-fix-prs` once they have.
- **A fix is dropped as "in flight" but nothing is happening.** A closed PR
  keeps its branch, and a remote `fix/issue-<n>-*` branch counts as in flight.
  Delete the branch (`git push origin --delete <branch>`) to free the issue.
- **Leftover worktrees.** `git worktree list`, then `git worktree remove <path>`.
  The report at the end of each fix skill lists them.
- **The agent keeps printing blank lines while subagents run.** That was a bug
  in an earlier version; update the skills.
- **`/bbq-fix-all-bugs` is gone.** It's now what `/bbq-fix-bugs` does by
  default. Delete the old `bbq-fix-all-bugs` folder from your skills
  directory. See "Upgrading from an earlier version" in the README, which
  also covers the switch to unattended by default.
- **`/bbq` or `/bbq-review-fix-prs` stops right away about an older Bug
  BBQ.** Some of the six skills were updated and some weren't (a sibling
  `SKILL.md` has no `## Mode` section, or `bbq-fix-bugs/proof.md` is
  missing). Update all six together as the README's upgrade section
  describes.
