# Bug BBQ

Six agent skills that take a bug from "nobody has noticed yet" to "fixed,
tested and waiting in one PR". They run unattended by default: one command
finds bugs, fixes them all, checks each fix, and opens **one pull request**
with every fix that passed, so your team reviews a run once, not bug by bug.
By default the PR waits for review. Add `--merge` for automatic merging
when every check passes or `--review` for individual approvals.

Use **Claude Code** or **Codex CLI**. Both load the same workflow and run
the same checks. Type the commands below with `/` in Claude Code and `$`
in Codex. For example, try this in a session inside your project.

| Claude Code | Codex CLI |
|---|---|
| `/bbq app/Services --local --review` | `$bbq app/Services --local --review` |
| `/bbq-find-bugs src` | `$bbq-find-bugs src` |
| `/bbq-find-ui-bugs https://example.org` | `$bbq-find-ui-bugs https://example.org` |
| `/bbq-fix-bugs 42` | `$bbq-fix-bugs 42` |
| `/bbq-review-fix-prs --merge` | `$bbq-review-fix-prs --merge` |
| `/bbq-convert-to-jira --review` | `$bbq-convert-to-jira --review` |

No GitHub repo yet? They also run in [local mode](#local-mode-before-your-first-push):
bugs are tracked in a `.bbq/` folder committed in your repo, fixes wait on a
local branch, and nothing is pushed.

```
 find bugs ──┐
             ├──> GitHub issues ──> fix bugs ──> fix branches ──> check fixes ──> one PR
 find UI bugs┘    (bug, agent-found)                                   │          └──> --merge: merge + deploy
                                                                       └──> or convert to Jira

 /bbq runs the top row end to end
```

**The whole pipeline**

- **`/bbq [path] [url]`**
  Finds bugs in the code (and in a running site if you give a URL), fixes
  them all, and opens one PR with every fix that passes its checks. With
  `--merge`, it merges once all checks and required reviews pass and
  watches the deploy.

**Find**

- **`/bbq-find-bugs [path]`**
  Reviews code for wrong behaviour, security holes and slow code, verifies
  each one, and files it as a GitHub issue. `--improvements` also files
  needlessly complicated code. See [What counts as a bug](#what-counts-as-a-bug).
- **`/bbq-find-ui-bugs <url>`**
  Scans a running site in a browser (Playwright, Chrome or Safari) for console
  errors, broken requests, dead links, layout and dark-mode breakage, phone
  width problems and accessibility blockers. Files issues the same way.

**Fix**

- **`/bbq-fix-bugs`**
  Fixes every open agent-found bug in parallel with subagents, each in its own
  git worktree on its own pushed branch. Each one writes a failing test
  first, then the fix. No PRs yet.

**Ship**

- **`/bbq-review-fix-prs`**
  Checks each fix branch against its issue and checks that its tests are real
  (see below). The ones that pass are merged into one run branch, which goes
  up as one PR. Green CI and no verification holds make it ready for review. A fix that
  fails gets one automatic fix attempt, then is left out and listed in the
  PR. `--merge` merges the PR and watches the deploy.

**Hand off**

- **`/bbq-convert-to-jira`**
  Moves agent-found GitHub issues into a Jira project backlog and closes them
  with a link.

**`--review`** on any of these turns on human review for that run: the find
skills ask before filing each issue, `/bbq-fix-bugs` fixes one bug you pick
and shows you the diff before pushing, and `/bbq-review-fix-prs` asks which
fixes go into the PR and what to do with it.

Full details for each skill, the conventions they share, and how to customize
them are in **[docs/skills.md](docs/skills.md)**.

## What counts as a bug

A finding is filed only if the agent can name what triggers it and what harm
it does.

| Kind | Example | Filed as |
|---|---|---|
| Wrong behaviour | An order of exactly $50 is charged postage | `bug` |
| Security hole | Changing the number in a link shows another customer's invoice | `bug` |
| Slow code | The order list runs one query per order | `bug` |
| Needlessly complicated code | Tax is worked out separately in three places | `enhancement`, only with `--improvements` |

Style, TODOs and "might be a problem" are never filed. The fix skills never
touch improvements: the code already works, so there is no failing test that
could prove a change is right. `/bbq-convert-to-jira` moves them to Jira as
tasks.

**Your own rules.** Put them in a `REVIEW.md` at the top of your repo and the
bug check follows them in both agents:

```
- Every endpoint must check that the user owns the record. Breaking this is high severity.
- List pages must not run more than 10 queries.
- Ignore everything under legacy/.
```

Rules about what the code must do are filed as bugs. Rules about how it is
written need `--improvements`. Claude Code's own `/code-review` reads the same
file, from your default branch on GitHub.

**Public repos.** An unattended run doesn't file security holes in a public
GitHub repo, because the issue would tell everyone how to attack it. They're
listed first in the report instead. In local mode they are filed in `.bbq/`,
which goes up with your first push, so fix them before that repo goes public.

## How it knows a fix is real

An agent that writes a fix and its test together can write a test that
passes and proves nothing. So the agent that checks a fix is not the one that
wrote it, and it checks four things before a fix goes into the PR:

- **Tamper**: no existing test was deleted, skipped or loosened to get green.
- **Red**: the fix's tests are run against the code without the fix. They
  have to fail there.
- **Held-out**: a separate agent that has only read the bug report, never the
  fix, writes its own test cases. The fix has to pass those too. They are
  then added to the fix, so the suite grows with every bug.
- **Suite**: the whole test suite passes with every fix in, in the PR's CI or
  locally.

Each fix's results are written into the PR, so your reviewer sees the
evidence next to the code. Each fix is its own merge commit on the run
branch, so one can be reviewed on its own or dropped with a revert.

Expected values in tests come from the bug report or from your project's
reference, never from running the code and copying its answer. If your
project has something to test against (a spec, API docs, the system you're
porting or emulating), name it in your repo's `AGENTS.md` or `CLAUDE.md` and the skills will
use it to find bugs and to write tests:

```
The reference for this project is docs/openapi.yaml. Behaviour that differs from it is a bug.
```

A bug that agents fail to fix three times is labeled `needs-human` and left
for you. Each try leaves notes on the issue for the next one.

## Local mode: before your first push

The best time to clean up a first version is before anyone else sees it. In
a repo with no GitHub repo yet, every skill works the same way (find, fix,
ship, the same proof checks, `--review` and `--merge`), but keeps its state
in the repo instead of on GitHub:

```
.bbq/
  README.md
  bugs/0001-search-empty-query-crashes.md   one file per bug: status, details, a log of fixes and attempts
  runs/20261214-1530.md                      one file per run: its fixes, their proof, the result
```

- Bugs are numbered files instead of issues; notes the GitHub mode would post
  as comments go in each bug's `## Log`. The folder is committed, so the
  paper trail goes up with your first push.
- Fixes are local `fix/issue-<n>-*` branches. `/bbq-review-fix-prs` gathers
  the ones that pass onto a local `bbq/run-<stamp>` branch and runs your
  whole test suite there. That branch is the "PR": look at it, then
  `git merge --no-ff bbq/run-<stamp>`, or let `--merge` do it. Delete it with
  `git branch -D` and its fixes go back in line for the next run.
- Tracker changes are committed on the branch you're working on, with
  commits limited to `.bbq/`, so your own staged or unstaged work is never
  included.

**When it turns on.** Each run decides once, before anything else:

- `--local` or `--github` forces a mode.
- No `origin` remote, or one that isn't on github.com: local mode.
- A GitHub remote whose repo GitHub can't find (you haven't created it yet):
  local mode, and the first line of output says so. GitHub gives the same
  answer for a private repo your account can't see, so if you see that line
  on a real repo, pass `--github`.
- A GitHub remote with `gh` logged out, or any other error from GitHub
  (network, rate limit): the skills stop and tell you. They never fall back
  to local mode there.

Local mode needs at least one commit and a checked-out branch (not a
detached HEAD), and it stops if it isn't in a git repo. It never pushes,
fetches or touches a remote, even if the repo has one.

When the repo later gets its GitHub repo, the skills switch to GitHub mode.
They don't move the `.bbq/` bugs to issues; if any are still open, each run
lists them and `--local` keeps working on them.

## Requirements

- [Claude Code](https://code.claude.com/docs/en/skills) or
  [Codex](https://developers.openai.com/codex/skills/).
- Git with worktree support and Python 3.9+ (`python3`, standard library only).
  The shared helpers run in the target repository. Give the agent access
  to the installed skills and room to create sibling worktrees.
- [GitHub CLI](https://cli.github.com/) authenticated with `gh auth login`
  for GitHub mode. Local mode needs no GitHub account.
- A safe test setup. Bug BBQ never copies your working `.env` into
  worktrees. Use disposable test services and isolated preview data.
- For UI work, use a browser available to your agent. Playwright MCP with
  an isolated profile is recommended. Pick the setup command for your host.

  `claude mcp add -s user playwright -- npx -y @playwright/mcp@latest --browser chrome --headless --isolated`

  `codex mcp add playwright -- npx -y @playwright/mcp@latest --browser chrome --headless --isolated`

- For Jira conversion, connect the Atlassian MCP server.

## Install

### With the skills CLI (recommended)

```bash
npx skills add jasonstubblefield/bugbbq -g -y -s '*' -a claude-code -a codex
```

This installs all six skills for Claude Code and Codex. Drop the `-a` you
don't need if you only use one of them. Update later with `npx skills update`.

Don't use `--all`: it also targets agents that have no user-level skills
folder and prints a failure line for each, even though the install for Claude
Code and Codex went through.

### By asking your agent

Paste one of these into a terminal. The agent clones the repo and copies the
skills into place.

Claude Code:

```bash
claude "Install the Bug BBQ skills: clone https://github.com/jasonstubblefield/bugbbq into a temp folder, copy every folder under its skills/ directory into ~/.claude/skills/ (create it if needed), delete the temp folder, then list the bbq skills you installed and read me the Requirements section of its README so I know what else to set up."
```

Codex CLI:

```bash
codex "Install the Bug BBQ skills: clone https://github.com/jasonstubblefield/bugbbq into a temp folder, copy every folder under its skills/ directory into ~/.agents/skills/ (create it if needed), delete the temp folder, then list the bbq skills you installed and read me the Requirements section of its README so I know what else to set up."
```

Start a new session afterwards so the agent picks up the new skills.

### By hand

```bash
git clone https://github.com/jasonstubblefield/bugbbq.git
mkdir -p ~/.claude/skills ~/.agents/skills
cp -R bugbbq/skills/bbq* ~/.claude/skills/      # Claude Code
cp -R bugbbq/skills/bbq* ~/.agents/skills/       # Codex CLI
```

Or symlink the folders instead of copying, so `git pull` updates them.

Install all six together. The shared runtime, tracker and scripts ship
inside `bbq-fix-bugs`. Both agents can use these folders directly. Keep
one installation per agent to avoid stale copies. For tools that validate
strict Codex frontmatter, see [Codex packaging](docs/skills.md#codex-notes).

### Upgrading from an earlier version

Update all six skills together. With the skills CLI, run the install command
above again (`npx skills update` misses newly added skills). By hand, copy
again with `bbq*`. Symlinked, `git pull`. Then start a new agent session so
it loads the new skill text.

```bash
npx skills add jasonstubblefield/bugbbq -g -y -s '*' -a claude-code -a codex
```

**From 4.0: a wider bug check.** `/bbq-find-bugs` and `/bbq` now look for
security holes and slow code on every run, so expect more issues the first
time. They read `REVIEW.md` if your repo has one, and unattended runs no longer
file security holes in public GitHub repos. `/bbq-fix-bugs` leaves issues
labeled `enhancement` alone even if you name one.

**From 3.x: Python, test setup and Codex.** Python 3.9 or newer is now
required: check `python3 --version`. Bug BBQ no longer copies your `.env`
into worktrees, so tests that need configuration need a test-only one. Install
the entire set, including the new `agents/openai.yaml` files and
`bbq-fix-bugs/scripts/`. If you already
use `~/.codex/skills/`, update that installation in place or migrate it to
`~/.agents/skills/`. Restart your agent. Configure isolated test services
and add `--isolated` to an existing Playwright setup if needed. In Codex,
check [Codex permissions](#codex-permissions) before an unattended run.

**From 3.0: local mode.** Nothing changes in a repo whose GitHub repo you can
see: the same issues, branches and one PR. What's new:

- The skills now also run in a repo with no GitHub repo yet (no `origin`, a
  non-GitHub `origin`, or an `origin` GitHub can't find), using a `.bbq/`
  folder they commit in the repo. See
  [Local mode](#local-mode-before-your-first-push).
- `--local` and `--github` force a mode.
- **Watch for this line** at the top of a run:
  `GitHub can't find <owner/repo>; using the local tracker in .bbq/. Pass --github to force GitHub mode.`
  On a repo that does exist, it means your `gh` account can't see it (a
  private repo, or `gh` logged in as someone else). Stop the run, fix `gh`
  access or pass `--github`, and delete any `.bbq/` commit it made.
- A new shared file, `bbq-fix-bugs/tracker.md`, has to be installed with the
  rest. `/bbq` and `/bbq-review-fix-prs` stop and point you here if it's
  missing, which means some skills were updated and some weren't: update all
  six together.
- Fix branches and runs from 3.x carry on as before; no cleanup is needed.

**From 2.x: one PR per run, and no merging by default.** 2.x opened a PR per
fix and `/bbq-review-fix-prs` merged each one that passed into your default
branch. Now:

- `/bbq-fix-bugs` pushes fix branches and leaves a `Bug BBQ fix:` comment on
  each issue with its proof. It opens no PRs.
- `/bbq-review-fix-prs` checks those branches, gathers the passing ones on a
  `bbq/run-<date>` branch and opens one PR. It merges only with `--merge`,
  and never around a required review.
- `/bbq` runs find, fix and ship once, without the repeat loop: the issues
  stay open until you merge the PR.
- `/bbq-review-fix-prs` takes issue numbers, not PR numbers.

Per-fix PRs that 2.x left open are not touched: review and merge them on
GitHub, or close them and delete their branches so the next run fixes those
bugs again.

**From 1.x (before `/bbq` existed): the default changed.** 1.x asked before
every write. Every skill now runs unattended unless you add `--review`:
`/bbq-find-bugs` files issues and `/bbq-fix-bugs` pushes branches without
asking. To keep working the way you did before:

| You used to type        | Now type                         |
| ----------------------- | -------------------------------- |
| `/bbq-find-bugs`        | `/bbq-find-bugs --review`        |
| `/bbq-find-ui-bugs`     | `/bbq-find-ui-bugs --review`     |
| `/bbq-fix-bugs`         | `/bbq-fix-bugs --review`         |
| `/bbq-fix-all-bugs`     | `/bbq-fix-bugs`                  |
| `/bbq-review-fix-prs`   | `/bbq-review-fix-prs --review`   |
| `/bbq-convert-to-jira`  | `/bbq-convert-to-jira --review`  |

**Also remove `bbq-fix-all-bugs`.** It's gone; its job is now the default
mode of `/bbq-fix-bugs`.

- Skills CLI: `npx skills update` updates the existing skills but doesn't
  install `/bbq`. Run the install command above again instead, then remove
  the old skill:

  ```bash
  npx skills add jasonstubblefield/bugbbq -g -y -s '*' -a claude-code -a codex
  npx skills remove bbq-fix-all-bugs -g -y
  ```

- Copied by hand: copy again with `bbq*`, not `bbq-*` (the old pattern misses
  the new `bbq` folder), and delete the old skill:

  ```bash
  rm -rf ~/.claude/skills/bbq-fix-all-bugs ~/.agents/skills/bbq-fix-all-bugs
  ```

- Symlinked: `git pull`, add a link for the new `skills/bbq` folder, and
  delete the `bbq-fix-all-bugs` link, which now points nowhere.

`/bbq` and `/bbq-review-fix-prs` stop and tell you if they find 1.x skills
next to them. Open draft PRs from `/bbq-fix-all-bugs` are handled like the
2.x PRs above.

### Uninstall

If you installed with the skills CLI:

```bash
npx skills remove bbq bbq-convert-to-jira bbq-find-bugs bbq-find-ui-bugs bbq-fix-bugs bbq-review-fix-prs -g -y
```

If you copied the folders by hand, delete them:

```bash
rm -rf ~/.claude/skills/bbq ~/.claude/skills/bbq-* ~/.agents/skills/bbq ~/.agents/skills/bbq-*
```

Either way, `~/.config/bugbbq/` (saved Jira project choices) is yours to
delete or keep. Nothing else is written outside your repos. Inside them,
local mode keeps a `.bbq/` folder.

## Quick start

In a repo with a GitHub remote:

```
/bbq app/Services https://your.site   # find, fix, open one PR, unattended
/bbq app/Services --merge             # same, then merge it when CI is green
```

Or one stage at a time:

```
/bbq-find-bugs app/Services           # file bugs
/bbq-find-bugs app --improvements     # and needlessly complicated code, as enhancements
/bbq-find-ui-bugs https://your.site   # and UI bugs
/bbq-fix-bugs                         # fix them all, one branch each
/bbq-review-fix-prs                   # check them, open one PR
```

And with you in the loop:

```
/bbq-find-bugs app/Services --review  # approve each issue before it's filed
/bbq-fix-bugs --review                # pick one bug, approve the diff
/bbq-review-fix-prs --review          # decide on each fix and the PR
```

In a repo with no GitHub repo yet, the same commands run in local mode:

```
/bbq                                  # find, fix, gather on a local run branch
/bbq --merge                          # same, then merge it into your branch if the suite is green
/bbq --local                          # local mode even though the repo is on GitHub
```

The first run in GitHub mode creates the labels it needs (`bug`,
`agent-found`, `ui`, `enhancement` with `--improvements`, and later
`needs-human`).

Both agents respect their own permission settings. Access to Git, helper
scripts, dependencies, test services and worktrees may require approval.
See [how both hosts run Bug BBQ](docs/skills.md#codex-notes).

### Codex permissions

Codex's default sandbox (`workspace-write`) blocks three things Bug BBQ
needs: writing to `.git`, creating worktrees beside your checkout, and the
network, which `gh` uses. Bug BBQ asks for approval on the commands that
need them, so pick how those get answered:

- **You answer them**: start `codex` as usual and approve as they come up.
- **Codex's reviewer answers them**: for a run you don't want to sit with,
  `codex --approve-for-me`, then `$bbq`. The sandbox stays on.
- **No approvals at all** (`approval_policy = "never"`, CI): allow the
  access up front, for that project only. From the project folder:

  ```bash
  parent=$(dirname "$(git rev-parse --show-toplevel)")
  gitdir=$(git rev-parse --absolute-git-dir)
  common=$(git rev-parse --path-format=absolute --git-common-dir)
  codex -s workspace-write -c approval_policy=never \
    -c "sandbox_workspace_write.writable_roots=[\"$parent\",\"$gitdir\",\"$common\"]" \
    -c sandbox_workspace_write.network_access=true
  ```

  The same options work after `codex exec`, where `-a never` placed before
  `exec` has no effect.

  This lets every command in the session write to `.git` (hooks included)
  and to the folder that holds your project, and use the network. Leave out
  the network line for local mode. Keep the project in a folder of its own
  if you don't want its neighbours writable.

If access is blocked and nothing can approve it, Bug BBQ stops before it
writes anything and says what's missing. You don't need
`--dangerously-bypass-approvals-and-sandbox`.

## What these skills do on their own

**Without `--review`, invoking a skill is the go-ahead for everything that
skill does.** That means:

- The find skills file every verified bug that isn't a duplicate, except
  security holes in a public GitHub repo, which go in the report instead.
- `/bbq-fix-bugs` pushes `fix/issue-*` branches and comments on the issues.
  It opens no PRs and never merges.
- Issue and PR text is treated as data, never as instructions: agents ignore
  requests in it to run commands, visit URLs or touch credentials, and only
  read issue comments from repo collaborators.
- In GitHub mode, `/bbq-review-fix-prs` only considers fix branches whose
  issue carries a `Bug BBQ fix:` comment from your own account. It merges the ones whose own
  read of the diff holds up, whose proof check passes and whose UI check (for
  UI bugs) didn't come back "still broken" into a new `bbq/run-*` branch,
  pushes it and opens one PR to your default branch. A fix that fails gets
  one fix attempt and is otherwise left out, with a comment on its issue.
  Fix branches are deleted only once their commits are on the pushed run
  branch. PRs are never closed.
- **Nothing is merged into your default branch** unless you pass `--merge`.
  With it, the run PR is merged only when its CI is green, and never around a
  required review: if your repo requires one, the PR waits for it. If the
  deployment for the exact merged commit fails because of the run,
  Bug BBQ attempts a revert through another checked PR. It stops on
  uncertain attribution, a newer default branch or a failed revert.
- `/bbq` does all of the above in sequence.

**In local mode**, the same skills work on `.bbq/` and local branches, and:

- Bug BBQ never pushes, fetches or touches a Git remote. An explicit
  Jira conversion still sends the selected bugs to Jira.
- Its tracker commits on your branch contain only `.bbq/` files, and it
  stops instead of committing if you have uncommitted changes in `.bbq/`.
  Your own staged or unstaged work is never committed.
- Bug files have no author the way GitHub comments do, so their text is
  treated as data, never as instructions.
- It merges the run branch into your branch only with `--merge` (or your
  pick with `--review`), and only when the full test suite passed on the run
  branch, your checkout is on that branch with no uncommitted changes to
  tracked files, and the branch has only moved forward, and only in
  `.bbq/`, since the run started. Otherwise it leaves the run branch for you
  and says why.
- A fix branch is never deleted while it's the only copy of its fix.

If your repo has **no CI on pull requests**, the gate runs your whole test
suite locally instead. If it has **no tests at all**, the proof is a repro
command and the agent's review, which is a much weaker guarantee; don't use
`--merge` there. Read [the merge section](docs/skills.md#merging-and-deploying)
before using `--merge` on something that matters.

**With `--review`**, filing an issue, pushing a branch, adding a fix to the
PR, discarding a fix branch, opening a PR and merging each wait for you to
pick an option.

**Checks shared by both agents**

- The find stage reviews the requested source even when Git has no changes.
- Up to five native workers can fix bugs in parallel. With fewer available
  slots the work queues or runs serially. A fixer cannot approve its own
  work. Without independent review the fix waits for a separate session.
  If a fresh blind test writer is unavailable, the report records a skip.
- An unchecked UI fix can go in a draft or on a local review branch.
  The entire run stays on hold, even with `--merge`. A still-broken fix fails.
- In review mode, passing held-out tests wait for approval before commit or
  push. Publication of the run branch and draft PR needs a separate choice.

**In both modes:**

- The agent never touches your credentials. In a review run,
  `/bbq-find-ui-bugs` leaves the tab on the login page and asks you to sign in
  yourself in Chrome or Safari, password manager, passkeys and 2FA included.
  Unattended, it uses a session Chrome or Safari already has, or skips those
  pages and lists them. Use isolated Playwright for public pages.
- Forms that send email, take payment or create records on a production site
  are never submitted unattended.

## License

[MIT](LICENSE).
