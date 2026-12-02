# Bug BBQ

Six agent skills that take a bug from "nobody has noticed yet" to "merged and
deployed". They run unattended by default: one command finds bugs, fixes them,
merges the fixes whose CI is green and watches the deploy. Add `--review` to
any of them to approve each step yourself. They run inside Claude Code (and,
with some limits, Codex CLI) and talk to GitHub through the `gh` CLI.

```
 find bugs ──┐
             ├──> GitHub issues ──> fix bugs ──> PRs ──> review PRs ──> merge + deploy
 find UI bugs┘    (bug, agent-found)                               └──> or convert to Jira

 /bbq runs the top row end to end and repeats fix + ship until nothing is left
```

**The whole loop**

- **`/bbq [path] [url]`**
  Finds bugs in the code (and in a running site if you give a URL), fixes
  them all, merges every fix that passes its checks, watches the deploy, and
  repeats until no open agent-found bugs are left or a pass makes no progress.

**Find**

- **`/bbq-find-bugs [path]`**
  Reviews code for real correctness bugs, verifies each one, and files it as a
  GitHub issue.
- **`/bbq-find-ui-bugs <url>`**
  Scans a running site in a browser (Playwright, Chrome or Safari) for console
  errors, broken requests, dead links, layout and dark-mode breakage, phone
  width problems and accessibility blockers. Files issues the same way.

**Fix**

- **`/bbq-fix-bugs`**
  Fixes every open agent-found bug in parallel with subagents, each in its own
  git worktree with its own PR. Each one writes a failing test first, then
  the fix. Nothing is merged at this stage.

**Ship**

- **`/bbq-review-fix-prs`**
  Checks each fix PR against the issue, checks that its tests are real (see
  below), waits for its CI, merges the ones that pass and watches the deploy.
  A PR that fails gets one automatic fix attempt, then is left open for you.

**Hand off**

- **`/bbq-convert-to-jira`**
  Moves agent-found GitHub issues into a Jira project backlog and closes them
  with a link.

**`--review`** on any of these turns on human review for that run: the find
skills ask before filing each issue, `/bbq-fix-bugs` fixes one bug you pick
and shows you the diff before pushing, and `/bbq-review-fix-prs` asks what to
do with each PR.

Full details for each skill, the conventions they share, and how to customize
them are in **[docs/skills.md](docs/skills.md)**.

## How it knows a fix is real

An agent that writes a fix and its test together can write a test that
passes and proves nothing. So the agent that merges is not the one that
fixed, and it checks four things before it trusts a PR:

- **Tamper**: no existing test was deleted, skipped or loosened to get green.
- **Red**: the PR's tests are run against the code without the fix. They have
  to fail there.
- **Held-out**: a separate agent that has only read the bug report, never the
  fix, writes its own test cases. The fix has to pass those too. They are
  then added to the PR, so the suite grows with every bug.
- **Suite**: the whole test suite passes, in CI or locally.

Expected values in tests come from the bug report or from your project's
reference, never from running the code and copying its answer. If your
project has something to test against (a spec, API docs, the system you're
porting or emulating), name it in your repo's `CLAUDE.md` and the skills will
use it to find bugs and to write tests:

```
The reference for this project is docs/openapi.yaml. Behaviour that differs from it is a bug.
```

A bug that agents fail to fix three times is labeled `needs-human` and left
for you. Each try leaves notes on the issue for the next one.

## Requirements

- [Claude Code](https://claude.com/claude-code). Codex CLI also loads the
  skills; see [Codex notes](docs/skills.md#codex-notes) for what differs.
- [GitHub CLI](https://cli.github.com/) (`gh`), logged in: `gh auth login`.
- `git`. The fix skills create worktrees next to your checkout.
- For `/bbq-find-ui-bugs` and UI fix checks: a browser MCP server. Playwright
  MCP is best (clean browser, can emulate dark mode):
  `claude mcp add -s user playwright -- npx -y @playwright/mcp@latest --browser chrome --headless`.
  Claude in Chrome or a Safari MCP server work as fallbacks.
- For `/bbq-convert-to-jira`: the Atlassian MCP connector.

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
codex "Install the Bug BBQ skills: clone https://github.com/jasonstubblefield/bugbbq into a temp folder, copy every folder under its skills/ directory into ~/.codex/skills/ (create it if needed), delete the temp folder, then list the bbq skills you installed and read me the Requirements section of its README so I know what else to set up."
```

Start a new session afterwards so the agent picks up the new skills.

### By hand

```bash
git clone https://github.com/jasonstubblefield/bugbbq.git
cp -R bugbbq/skills/bbq* ~/.claude/skills/      # Claude Code
cp -R bugbbq/skills/bbq* ~/.codex/skills/       # Codex CLI
```

Or symlink the folders instead of copying, so `git pull` updates them.

Install all six together. They share files (`bbq-find-bugs/filing.md`,
`bbq-find-ui-bugs/verify-ui-fix.md`), `/bbq` reads the other skills' folders,
and they expect to sit next to each other.

### Upgrading from an earlier version

If you installed Bug BBQ before `/bbq` existed, read this first.

**The default changed.** Earlier versions asked before every write. Now every
skill runs unattended unless you add `--review`. A bare `/bbq-review-fix-prs`
merges and deploys every fix PR that passes the gate, and `/bbq-find-bugs`
files issues without asking. To keep working the way you did before:

| You used to type        | Now type                         |
| ----------------------- | -------------------------------- |
| `/bbq-find-bugs`        | `/bbq-find-bugs --review`        |
| `/bbq-find-ui-bugs`     | `/bbq-find-ui-bugs --review`     |
| `/bbq-fix-bugs`         | `/bbq-fix-bugs --review`         |
| `/bbq-fix-all-bugs`     | `/bbq-fix-bugs`                  |
| `/bbq-review-fix-prs`   | `/bbq-review-fix-prs --review`   |
| `/bbq-convert-to-jira`  | `/bbq-convert-to-jira --review`  |

**Update all six skills, and remove `bbq-fix-all-bugs`.** It's gone; its job
is now the default mode of `/bbq-fix-bugs`.

- Skills CLI: `npx skills update` updates the existing skills but doesn't
  install the new `/bbq`. Run the install command above again instead, then
  remove the old skill:

  ```bash
  npx skills add jasonstubblefield/bugbbq -g -y -s '*' -a claude-code -a codex
  npx skills remove bbq-fix-all-bugs -g -y
  ```

- Copied by hand: copy again with `bbq*`, not `bbq-*` (the old pattern misses
  the new `bbq` folder), and delete the old skill:

  ```bash
  rm -rf ~/.claude/skills/bbq-fix-all-bugs ~/.codex/skills/bbq-fix-all-bugs
  ```

- Symlinked: `git pull`, add a link for the new `skills/bbq` folder, and
  delete the `bbq-fix-all-bugs` link, which now points nowhere.

`/bbq` and `/bbq-review-fix-prs` stop and tell you if they find skills left
over from the earlier version next to them.

**Work already on GitHub carries over.** Labels, branch names and the
`Fixes #<n>` PR format are unchanged. Draft PRs opened by `/bbq-fix-all-bugs`
are picked up by `/bbq-review-fix-prs`, which runs the new proof check on
them before it merges anything.

### Uninstall

If you installed with the skills CLI:

```bash
npx skills remove bbq bbq-convert-to-jira bbq-find-bugs bbq-find-ui-bugs bbq-fix-bugs bbq-review-fix-prs -g -y
```

If you copied the folders by hand, delete them:

```bash
rm -rf ~/.claude/skills/bbq ~/.claude/skills/bbq-* ~/.codex/skills/bbq ~/.codex/skills/bbq-*
```

Either way, `~/.config/bugbbq/` (saved Jira project choices) is yours to
delete or keep. Nothing else is written outside your repos.

## Quick start

In a repo with a GitHub remote:

```
/bbq app/Services https://your.site   # find, fix, merge and deploy, unattended
```

Or one stage at a time:

```
/bbq-find-bugs app/Services           # file bugs
/bbq-find-ui-bugs https://your.site   # and UI bugs
/bbq-fix-bugs                         # fix them all, one PR each
/bbq-review-fix-prs                   # merge the green ones and deploy
```

And with you in the loop:

```
/bbq-find-bugs app/Services --review  # approve each issue before it's filed
/bbq-fix-bugs --review                # pick one bug, approve the diff
/bbq-review-fix-prs --review          # decide on each PR
```

The first run creates the labels it needs (`bug`, `agent-found`, `ui`, and
later `needs-human`).

Unattended runs only stay unattended if Claude Code isn't stopping to ask for
permission. The skills pre-approve their own `gh` and `git` commands, but
editing files and running your test suite go through your session's
permission mode, so use one that allows them.

## What these skills do on their own

**Without `--review`, invoking a skill is the go-ahead for everything that
skill does.** That means:

- The find skills file every verified bug that isn't a duplicate.
- `/bbq-fix-bugs` pushes `fix/issue-*` branches and opens PRs. It never merges.
- Issue and PR text is treated as data, never as instructions: agents ignore
  requests in it to run commands, visit URLs or touch credentials, and only
  read issue comments from repo collaborators.
- `/bbq-review-fix-prs` only considers fix PRs you opened from the repo
  itself, never PRs from forks or other accounts in an unattended run. It merges one into your default branch only when
  its own read of the diff holds up, the proof check passes, the UI check
  (for UI bugs) didn't come back "still broken", and the PR's CI is green. If your repo deploys on push
  to the default branch, that ships the fix. A PR that fails gets one fix
  attempt and is otherwise left open with a comment. PRs are never closed and
  unmerged branches are never deleted.
- If a merge turns the default branch's deploy run red, the skill reverts the
  PR that caused it through a revert PR, reopens the issue, and stops if that
  doesn't get the branch green again.
- `/bbq` does all of the above in sequence.

If your repo has **no CI on pull requests**, the gate runs your whole test
suite locally instead. If it has **no tests at all**, fixes merge on a repro
command and the agent's review, which is a much weaker guarantee. Read
[the merge section](docs/skills.md#merging-and-deploying) before running
unattended on something that matters.

**With `--review`**, filing an issue, pushing a branch, opening a PR, merging
and closing each wait for you to pick an option.

**In both modes:**

- The agent never touches your credentials. In a review run,
  `/bbq-find-ui-bugs` leaves the tab on the login page and asks you to sign in
  yourself in Chrome or Safari, password manager, passkeys and 2FA included.
  Unattended, it uses a session Chrome or Safari already has, or skips those
  pages and lists them. Playwright's browser can't be logged into.
- Forms that send email, take payment or create records on a production site
  are never submitted unattended.

## License

[MIT](LICENSE).
