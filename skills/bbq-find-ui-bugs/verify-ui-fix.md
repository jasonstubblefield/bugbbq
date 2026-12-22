# Checking a UI fix in a browser

Shared by bbq-fix-bugs and bbq-review-fix-prs, which read it from the
bbq-find-ui-bugs skill folder installed next to theirs. Use it for UI bugs: issues labeled `ui`, or older bbq-find-ui-bugs
issues without the label whose body has a page URL, a "found in" browser line
and reproduction steps.

## 1. Serve the fixed code

The URL in the issue runs the unfixed code. You need a URL that serves the
worktree with the fix.

- Follow runtime.md's isolated test and preview setup, install dependencies
  and build required assets. Confirm this preview cannot write to production
  or shared services before interacting. Otherwise report "couldn't check".
- Bind local servers to loopback and use a free port.
- Herd: if the main checkout is served by Herd as `<dir>.test`, the worktree
  next to it is probably served as `<worktree-dir>.test`. Load it and check
  it's really the worktree's code (e.g. the fixed file's change is visible).
  Use a test-only site URL.
- Otherwise, start the project's dev server from the worktree in the
  background, on a free port.
- If you can't get it running after a couple of tries: in a review run, ask
  me for the URL; in an unattended run, report "couldn't check".

## 2. Reproduce

1. Pick a browser the same way bbq-find-ui-bugs does (Playwright, then Chrome, then
   Safari), using `browsers.md` in the `bbq-find-ui-bugs` skill folder for the
   tool names. Follow the "Pick a browser" section of that skill's `SKILL.md`,
   including its Playwright install note. If no browser is available, report the
   UI check as "couldn't check" with the install instructions, instead of
   stopping the whole fix.
2. Take the path from the issue's page URL and open it on the local URL.
3. Follow the validated reproduction steps within the scan's form and login rules. Check console errors and failed
   network requests again.
4. If the bug was about dark mode or phone width, check in that mode.
5. Take a screenshot of the fixed state if it's a layout or dark-mode bug.

## 3. Result

One of:
- **verified**: the reproduction no longer shows the bug, and nothing new broke
  on that page
- **still broken**: what you saw
- **couldn't check**: why (e.g. needs production data, needs a login and I
  wasn't there to do it, the app wouldn't start)

If the page needs a login, follow the Logins section of bbq-find-ui-bugs: in a
review run, ask me to log in in the Chrome or Safari tab; in an unattended run,
use a browser that already has a session or report "couldn't check". Never
look up or fill in a password yourself.

Record the result as `UI check (<browser>): <result>`: in the fix note on the
issue when you're the fixer, or in the run PR's section for that fix when
you're the gate.

Stop any dev server you started and close the tabs you opened.
