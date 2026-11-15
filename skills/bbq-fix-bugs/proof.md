# Proving a fix

Shared by bbq-fix-bugs (whoever writes the fix) and bbq-review-fix-prs (the
merge gate), which reads it from the bbq-fix-bugs skill folder installed next
to its own. A fix is not done when its tests pass. It is done when there is
evidence the tests would have caught the bug.

It applies to any project and any language. Use the project's own test
runner and conventions.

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
   behaviour. Change it, and say so in the PR body with the reason.
5. **Run the whole suite** if it finishes in a few minutes, otherwise the
   suites for the areas you touched.
6. **No test setup for this code?** Don't invent a framework. Write the
   shortest command or script that shows the bug (a curl call, a CLI
   invocation, a one-off script), run it before and after, and put it in the
   PR as the repro. UI bugs are proven by the browser check in
   `bbq-find-ui-bugs/verify-ui-fix.md`; if the project already has browser
   tests, add one there too.

Put this block in the PR body, after `Fixes #<number>`:

```
Proof: red before the fix, green after
Test: <test file and test name, or the repro command>
Before: <one line of the failing output>
Existing tests changed: none | <which, and why it asserted the bug>
```

If you couldn't write a failing test or repro at all, say
`Proof: none, <why>` instead. Don't dress it up.

## For the merge gate

Do these in order for each PR. They exist because the agent that wrote the fix
also wrote its test, and can't be the one to judge it.

### 1. Tamper check

Look at what the diff does to tests that existed before
(`gh pr diff <pr>`, test files only). Deleted tests, added skip or ignore
markers, removed assertions, exact checks replaced by loose ones
(`assertSame` to `assertNotNull`, a value to a type), widened tolerances and
enlarged snapshots all fail this check, unless the PR says the old test
asserted the bug and you agree after reading it.

### 2. Red check

The PR's tests have to fail without the PR's fix.

1. `git worktree add --detach ../<repo-dir>-proof-<pr> origin/<default>`
   (the code without the fix), and install what the tests need there.
2. Bring over only the PR's new and changed test files:
   `git restore --source origin/<branch> -- <test paths>`
3. Run those tests.
4. `git worktree remove --force ../<repo-dir>-proof-<pr>` when done.

- **Fails because of the bug**: red confirmed.
- **Passes**: the tests don't detect the bug. This check fails.
- **Can't run** (the tests need code that only exists in the fix): not
  confirmed. Say so, and lean on the held-out check.

For a PR with a repro command instead of tests, run the command in that
worktree and expect the buggy result. For a UI bug, the browser check stands
in for this.

### 3. Held-out check

Tests the fixer never saw. This is what catches a fix that satisfies its own
test and still lets the bug through.

1. Start one subagent (Agent, `general-purpose`, `isolation: "worktree"`).
   If a Codex agent type is available in this session, use that instead: a
   different model doesn't share the fixer's blind spots. Give it the issue
   title and body and the default branch, and nothing about the PR: not its
   number, its branch or its diff. Its brief:

   > Read this bug report: <title and body>. In this repo at
   > `origin/<default>`, write 3 to 5 test cases for the behaviour the
   > report says is expected, using the project's test framework. Vary the
   > inputs: the reported trigger, boundaries, and other inputs of the same
   > kind. Take every expected value from the report, the project's
   > reference or its docs, never from running the code. Run them; the ones
   > about the bug should fail here. Don't fix anything and don't look at
   > other branches or pull requests. Reply with the test file path, its
   > full contents, and for each case the source of its expected value.

2. Put that file into the PR's worktree and run it against the fix.
3. Every case passes: the check passes. Commit the file to the PR branch
   (`Add held-out tests for #<number>`) and push, so the tests stay.
4. A case fails: read it against the issue and the reference. If its
   expectation isn't supported by them, drop that case and say so. If it is
   supported, the fix is wrong or incomplete, and this check fails. Keep the
   failing case: it goes to whoever fixes the PR next.

Skip this check for UI bugs with no test suite to put the cases in, and for
PRs whose proof is a repro command. Say that it was skipped.

### 4. Full suite

If the repo runs its tests on pull requests, CI covers this. If it doesn't,
run the project's whole test suite in the PR's worktree after
`git merge origin/<default>`. Any failure fails the gate.

### The result

Post one comment on the PR:

```
Proof check: tamper <ok|failed>, red <confirmed|not confirmed|failed>, held-out <n passed of m|skipped>, suite <CI|passed locally|failed>
```

`failed` on any of the four means the PR doesn't pass. `red not confirmed`
together with `held-out skipped` means nothing independent vouches for the
fix: in an unattended run, leave the PR open for me.
