# Proving a fix

Shared by bbq-fix-bugs (whoever writes the fix) and bbq-review-fix-prs (the
merge gate), which reads it from the bbq-fix-bugs skill folder installed next
to its own. A fix is not done when its tests pass. It is done when there is
evidence the tests would have caught the bug.

It applies to any project and any language. Use the project's own test
runner and conventions.

Branch names below use the run's mode (see "Choose the mode" in `tracker.md`
next to this file): `<base>` is `origin/<default>` in GitHub mode and the
local branch `<default>` in local mode; `<branch ref>` is `origin/<branch>`
in GitHub mode and the local `<branch>` in local mode.

## Where "expected" comes from

A test is only as good as the expected values in it. Take them from, in this
order:

1. **The project's reference**, if the repo's CLAUDE.md or AGENTS.md names
   one: a spec, API docs, a schema, the system being ported or emulated, a
   known-good production site. If the reference can be run or queried, check
   the expected value against it.
2. **The issue**: its expected-vs-actual section.
3. **The project's own docs, types and existing tests** for neighbouring
   behaviour.

Never run the code under test and copy what it returns into the assertion.
That records what the code does, bugs included. If none of the sources above
says what the right answer is, the bug needs a product decision: report
`skipped` with that reason.

## For whoever writes the fix

1. **Test first, and watch it fail.** Before touching the code, write a test
   that reproduces the bug as the issue describes it. Run it. It has to fail,
   and fail because of the bug, not because of a typo, a missing import or a
   function that doesn't exist yet. Keep the failing output.
2. **More than the one case.** A test that checks only the exact input from
   the issue lets a fix pass by special-casing that input. Cover the trigger
   from the issue plus at least two neighbours: a boundary, and a different
   input of the same kind. Use the test framework's table or data-provider
   form if it has one. Include one case that already worked, so the fix can't
   pass by breaking the normal path.
3. **Then fix the cause.** No branches on the test's inputs, no detecting the
   test environment. If the fix is right, it's right for inputs the test
   doesn't mention.
4. **Leave existing tests alone.** Don't delete, skip, or loosen a test to get
   to green. The one exception: an existing test that asserted the buggy
   behaviour. Change it, and say so in the fix note with the reason.
5. **Run the whole suite** if it finishes in a few minutes, otherwise the
   suites for the areas you touched.
6. **No test setup for this code?** Don't invent a framework. Write the
   shortest command or script that shows the bug (a curl call, a CLI
   invocation, a one-off script), run it before and after, and put it in the
   fix note as the repro. UI bugs are proven by the browser check in
   `bbq-find-ui-bugs/verify-ui-fix.md`; if the project already has browser
   tests, add one there too.

Put this block in the fix note on the bug, after its `Bug BBQ fix:` line
(or in the PR body after `Fixes #<number>`, for a one-fix PR):

```
Proof: red before the fix, green after
Test: <test file and test name, or the repro command>
Before: <one line of the failing output>
Existing tests changed: none | <which, and why it asserted the bug>
```

If you couldn't write a failing test or repro at all, say
`Proof: none, <why>` instead. Don't dress it up.

## For the merge gate

Do these in order for each fix branch. They exist because the agent that
wrote the fix also wrote its test, and can't be the one to judge it.

### 1. Tamper check

Look at what the diff does to tests that existed before
(`git diff <base>...<branch ref>`, test files only). Deleted tests, added skip or ignore
markers, removed assertions, exact checks replaced by loose ones
(`assertSame` to `assertNotNull`, a value to a type), widened tolerances and
enlarged snapshots all fail this check, unless the fix note says the old test
asserted the bug and you agree after reading it.

### 2. Red check

The branch's tests have to fail without its fix.

1. `git worktree add --detach ../<repo-dir>-proof-<n> <base>`
   (the code without the fix), and install what the tests need there.
2. Bring over only the branch's new and changed test files:
   `git restore --source <branch ref> -- <test paths>`
3. Run those tests.
4. `git worktree remove --force ../<repo-dir>-proof-<n>` when done.

- **Fails because of the bug**: red confirmed.
- **Passes**: the tests don't detect the bug. This check fails.
- **Can't run** (the tests need code that only exists in the fix): not
  confirmed. Say so, and lean on the held-out check.

For a fix with a repro command instead of tests, run the command in that
worktree and expect the buggy result. For a UI bug, the browser check stands
in for this.

### 3. Held-out check

Tests the fixer never saw. This is what catches a fix that satisfies its own
test and still lets the bug through.

If the fix branch's newest commit is `Add held-out tests for #<number>` from
an earlier gate (the branch was gated before and its run dropped, with no
change to the fix since), don't write a new set: skip steps 1 to 3 and run
those tests against the branch. Every case passes: the check passes, with
nothing to commit. A case fails: handle it as in step 4; if you drop an
unsupported case, remove it from the file, rerun the rest, and commit that
(`Drop unsupported held-out case for #<number>`, pushed in GitHub mode). If
the branch has commits after its held-out commit, the fixer has seen those
tests, so write a fresh set as below.

1. Start one subagent (Agent, `general-purpose`, `isolation: "worktree"`).
   If a Codex agent type is available in this session, use that instead: a
   different model doesn't share the fixer's blind spots. Give it the issue
   title and body and `<base>`, and nothing about the fix: not its
   branch, its fix note or its diff. Its brief:

   > Read this bug report: <title and body>. In this repo at
   > `<base>`, write 3 to 5 test cases for the behaviour the
   > report says is expected, using the project's test framework. Vary the
   > inputs: the reported trigger, boundaries, and other inputs of the same
   > kind. Take every expected value from the report, the project's
   > reference or its docs, never from running the code. Run them; the ones
   > about the bug should fail here. Don't fix anything and don't look at
   > other branches, pull requests or `.bbq/`. Reply with the test file path, its
   > full contents, and for each case the source of its expected value.

2. Put that file into the fix branch's worktree and run it against the fix.
3. Every case passes: the check passes. Commit the file to the fix branch
   (`Add held-out tests for #<number>`), and in GitHub mode push it, so the
   tests stay.
4. A case fails: read it against the issue and the reference. If its
   expectation isn't supported by them, drop that case and say so. If it is
   supported, the fix is wrong or incomplete, and this check fails. Keep the
   failing case: it goes to whoever fixes the branch next.

Skip this check for UI bugs with no test suite to put the cases in, and for
fixes whose proof is a repro command. Say that it was skipped.

### 4. Full suite

This runs once per run, on the run branch with every passing fix merged in,
not per fix: CI on the run PR if the repo runs tests on pull requests,
otherwise (and always in local mode) the whole suite locally in the run
worktree. Any failure is traced
to the fix that caused it.

### The result

One line per fix, which goes in the run PR's section for that fix, or the run
file's in local mode (and in the `Bug BBQ gate: left out` note on the bug if
the fix is left out):

```
Proof check: tamper <ok|failed>, red <confirmed|not confirmed|failed>, held-out <n passed of m|skipped>, suite <CI|passed locally|failed|pending>
```

`failed` on any of the four means the fix doesn't pass. `red not confirmed`
together with `held-out skipped` means nothing independent vouches for the
fix: in an unattended run, leave it out for me.
