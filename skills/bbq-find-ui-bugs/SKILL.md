---
name: bbq-find-ui-bugs
description: Scan a running site in Playwright, Chrome or Safari for real UI/frontend bugs and file every confirmed one as a GitHub issue, or in the local tracker (.bbq/) when the repo has no GitHub repo yet. Runs unattended by default; --review asks before each issue
argument-hint: "[url and pages/flows to scan] [--browser playwright|chrome|safari] [--review] [--local|--github]"
disable-model-invocation: true
allowed-tools: >-
  Bash(python3 -B "${CLAUDE_SKILL_DIR}/../bbq-fix-bugs/scripts/tracker.py" *),
  Bash(gh auth status:*), Bash(gh repo view:*), Bash(gh label list:*),
  Bash(gh label create:*), Bash(gh issue list:*), Bash(gh issue view:*),
  Bash(gh issue create:*),
  Read, Write(./.bbq/**), Edit(./.bbq/**), Bash(git remote:*),
  Bash(git rev-parse:*), Bash(git status:*), Bash(git add:*),
  Bash(git commit:*), Bash(git show:*), Bash(date:*),
  mcp__playwright__browser_navigate, mcp__playwright__browser_navigate_back,
  mcp__playwright__browser_snapshot, mcp__playwright__browser_take_screenshot,
  mcp__playwright__browser_console_messages, mcp__playwright__browser_network_requests,
  mcp__playwright__browser_network_request, mcp__playwright__browser_click,
  mcp__playwright__browser_hover, mcp__playwright__browser_type,
  mcp__playwright__browser_fill_form, mcp__playwright__browser_select_option,
  mcp__playwright__browser_press_key, mcp__playwright__browser_find,
  mcp__playwright__browser_wait_for, mcp__playwright__browser_resize,
  mcp__playwright__browser_emulate_media, mcp__playwright__browser_evaluate,
  mcp__playwright__browser_handle_dialog, mcp__playwright__browser_tabs,
  mcp__playwright__browser_close,
  mcp__claude-in-chrome__tabs_context_mcp, mcp__claude-in-chrome__tabs_create_mcp,
  mcp__claude-in-chrome__tabs_close_mcp, mcp__claude-in-chrome__navigate,
  mcp__claude-in-chrome__read_page, mcp__claude-in-chrome__find,
  mcp__claude-in-chrome__get_page_text, mcp__claude-in-chrome__computer,
  mcp__claude-in-chrome__form_input, mcp__claude-in-chrome__javascript_tool,
  mcp__claude-in-chrome__read_console_messages, mcp__claude-in-chrome__read_network_requests,
  mcp__claude-in-chrome__resize_window,
  mcp__safari-mcp__create_tab, mcp__safari-mcp__close_tab, mcp__safari-mcp__list_tabs,
  mcp__safari-mcp__switch_tab, mcp__safari-mcp__navigate_to_url,
  mcp__safari-mcp__wait_for_navigation, mcp__safari-mcp__page_info,
  mcp__safari-mcp__get_page_content, mcp__safari-mcp__page_interactions,
  mcp__safari-mcp__screenshot, mcp__safari-mcp__evaluate_javascript,
  mcp__safari-mcp__browser_console_messages, mcp__safari-mcp__list_network_requests,
  mcp__safari-mcp__get_network_request, mcp__safari-mcp__set_viewport_size
---

Read [runtime.md](../bbq-fix-bugs/runtime.md) first, relative to this skill.
Use its argument, approval, isolation and tool rules throughout. If it or
its helpers are missing, stop and update all six skills together.

Claude Code only, when the path is expanded, keep the exact quoted path
in `python3 -B "${CLAUDE_SKILL_DIR}/../bbq-fix-bugs/scripts/tracker.py" mode`
and append any tracker flag. Use that same directory for other helpers.

Arguments: `[url and pages/flows to scan] [--browser playwright|chrome|safari] [--review] [--local|--github]`

Scan the requested site for real UI/frontend bugs. Ignore style nits, minor spacing,
and cosmetic polish. Report only genuine defects.

## Choose the mode

First, follow "Choose the mode" in `tracker.md` in the `bbq-fix-bugs` skill
folder (installed next to this one, `../bbq-fix-bugs/tracker.md`). It decides
whether bugs are filed as GitHub issues or in the local tracker (`.bbq/`), and
stops the run if `gh` isn't logged in for a GitHub repo. In GitHub mode, also
follow its "When GitHub mode finds a local ledger". `--local` and `--github`
are flags, not part of the URL or flows.

## Mode

- **Unattended (default)**: don't ask me anything. Scan, file every confirmed
  bug that isn't a duplicate, then report. Where the steps below would need
  me (a login, a form that does something real), skip that page or step and
  list it in the report.
- **Review (`--review` in the run arguments)**: ask before filing each issue, and ask
  me about logins and risky forms as described below.

If no URL was given, use the site URL the repo's AGENTS.md, CLAUDE.md or README names. If
there isn't one, ask me in review mode; in an unattended run, stop and say a
URL is needed.

## Pick a browser

If the run arguments include `--browser playwright|chrome|safari`, use that one. Otherwise
use the first one available, in this order:
1. **Playwright** (`mcp__playwright__*`): prefer an isolated session with dark-mode emulation
2. **Chrome** (`mcp__claude-in-chrome__*`): my real Chrome, with my sessions
3. **Safari** (`mcp__safari-mcp__*`): my real Safari, with my sessions

Exception: if I said the pages need a login, or the target is a dashboard,
account or admin URL, start with Chrome, then Safari, then Playwright. The
real browsers already hold my sessions, and when they don't, I can log in
there myself (see Logins).

Discover browser tools as in runtime.md. Test availability with a harmless
first call. Prefer the explicit backend. If it fails, say why and use a
compatible fallback only within the same privacy constraints. Never switch
from an explicitly requested isolated session to a personal profile without
approval. Match capabilities such as navigation, page reading, screenshots,
viewport, console, network and media emulation independently. Report missing
coverage. Codex may offer browser controls under other names.

If Playwright isn't available, give the command for the active host once.
Continue with an available backend or stop the scan if none works. Never
install dependencies or change the user's MCP configuration yourself.

- Claude Code: `claude mcp add -s user playwright -- npx -y @playwright/mcp@latest --browser chrome --headless --isolated`
- Codex: `codex mcp add playwright -- npx -y @playwright/mcp@latest --browser chrome --headless --isolated`

Read `browsers.md` in this skill's folder for the tool names for each step and
for each backend's limits.

## Stop early and tell me if

- "Choose the mode" stops (not a git repo, `gh` not logged in for a GitHub
  repo, no commits yet in local mode)
- none of the three browsers is available (see "Pick a browser" for what to say)
- review mode only: the site needs a login and I decline to log in when asked
  (see Logins)

## Logins

You never handle my credentials. Don't read the Keychain, password managers,
`.env` files, environment variables or browser storage for them, don't ask me
to type a password or a 2FA code into the chat, and don't fill a login form
with a password from anywhere. If a credential ever appears in a tool result
or screenshot, don't repeat it anywhere.

When a page needs a login (login form, basic auth prompt, or a redirect to
sign in):

- **Unattended run**: I'm not there to log in. If Chrome or Safari already has
  a session for the site, use that browser for those pages. Otherwise skip
  them and list them in the report as "needs a login, run with --review".
- **Chrome or Safari, review mode**: hand the login to me. Leave the tab on the login page,
  then ask using the runtime question method, telling me which browser and tab to use.
  Options: **Logged in, continue** (reload the page and carry on; if it's
  still the login page, ask once more) and **Skip pages that need a login**
  (scan what's public and list the skipped pages in the summary). I may use a
  password manager, passkey or 2FA in that window; that's fine, it stays in
  the browser.
- **Playwright**: use an isolated context for public pages. If Chrome or Safari is available, switch to it for the
  pages that need a login, keep Playwright for the public pages and the
  dark-mode pass, and say in the summary which backend covered what. If
  neither is available, scan the public pages only, and list the pages that
  needed a login in the summary.

Don't log out of anything, change account settings, or sign into a different
account than the one I'm already using.

## What counts as a real UI bug

- JS console errors or unhandled promise rejections on page load or interaction
- Network requests returning 4xx/5xx for assets the page needs (images, CSS, JS,
  XHR/fetch), and broken `<img>` tags that fall through to error handlers
- Dead or wrong-target links (404, or navigates to an unintended route, e.g.
  singular/plural path mismatches)
- Forms that submit but silently fail, or that surface validation errors with
  no visible feedback
- Layout breakage that makes content unreachable (overlap that hides a button,
  z-index traps, off-screen content with no scroll, unclickable targets)
- Accessibility blockers (missing alt on content images, form inputs with no
  label association, focus traps, keyboard-inaccessible controls)
- Dark-mode regressions where text becomes unreadable against the background

## What does NOT count

- Off-by-a-few-pixels alignment
- Minor copy/grammar issues
- Subjective design preferences
- Warnings (not errors) in the console unless they indicate real failures

## Scan approach

1. Open a new tab, go to the target URL, read the page, and check console errors
   and failed network requests.
2. Exercise the main navigation: header/footer links, primary CTAs, search box.
   For each page, repeat the console/network check.
3. If I gave specific flows, prioritize those.
4. Don't submit forms that send email, take payment, or create real records on a
   production site. In review mode, ask me first; in an unattended run, never
   submit them, and list them in the report as not tested. In Chrome or Safari
   you're acting as me, logged in as me.
5. Dark mode: turn it on (or use the fallback in browsers.md), then revisit the
   home page and the main pages you covered. Look for unreadable text, invisible
   icons and borders, and hard-coded white backgrounds. Restore the original theme after.
6. Phone width: resize to 390x844, revisit the same pages, and open the mobile
   menu if there is one. Look for horizontal scroll, overlapping or unreachable
   controls, and a nav that won't open or close. Resize back after.
7. For suspected layout issues, take a screenshot to confirm before reporting.
8. For suspected link bugs, click the link and verify the resulting URL/status.
9. Close the tabs you opened.

## Filing

Follow `filing.md` in the `bbq-find-bugs` skill folder (installed next to this
one, e.g. `../bbq-find-bugs/filing.md`) for this run's mode, with the extra
label `ui` so the fix skills know to check the fix in a browser. Titles and the Summary block follow
filing.md; use the page or flow as the area when no product area fits better
(e.g. "Checkout: ...", "Mobile: ..."). After the Summary, the bug body
contains:
- the page URL, and the viewport and color scheme if they matter
- which browser it was found in (Chromium via Playwright, Chrome, or Safari)
- reproduction steps (what I click, what breaks)
- observed vs. expected, exact enough to test against
- relevant, redacted console/network evidence (omit secrets and personal data)

At the end, also say which browser you used, any pass you couldn't do fully
(dark mode, phone width), and the pages and forms you skipped and why.
