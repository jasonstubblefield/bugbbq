# Filing a bug

Shared by bbq-find-bugs and bbq-find-ui-bugs. It lives in the bbq-find-bugs
skill folder; the skills install side by side, so bbq-find-ui-bugs reads it from
`../bbq-find-bugs/filing.md`. The calling skill says what goes in the bug's
body, whether this is an unattended run (the default) or a review run
(`--review`), and the mode it chose (GitHub or local, see "Choose the mode" in
`../bbq-fix-bugs/tracker.md`). Every step that touches the tracker names an
operation from tracker.md; do its form for this run's mode.

## Once per run, before the first bug

1. Do `Prepare labels` (tracker.md) for every label you'll use: `bug`,
   `agent-found`, `ui` for bbq-find-ui-bugs, and `enhancement` for
   bbq-find-bugs with `--improvements`.
2. Look at how open bugs are titled (the titles-only form of
   `List open bugs` in tracker.md) and reuse the area names already in use.

## Title and summary

I read the issue list before I read any issue, so the title alone has to tell
me what part of the app is broken, who notices, and what they notice.

Title: `<Area>: <what goes wrong, in plain words>`

- **Area** is the part of the product as a user or I would name it, such as Search,
  Saved recipes, Menus, Shopping lists, Web clipper, Billing, MCP, Homepage,
  Mobile, Accessibility, SEO, Security. Never a class or file name.
- Then say what someone sees or loses, and who, if it isn't everyone. Add the
  trigger when it's narrow ("when saving a recipe twice").
- No class, method, column or config names, and no fix. The code goes in the
  body.
- Aim for under 80 characters. One bug per issue; if it needs "and also", it's
  two issues.

| Instead of | Write |
| --- | --- |
| Saving an index recipe again hides its already-extracted ingredients | Saved recipes: saving a recipe twice drops its ingredient amounts |
| Activity log ignores the configured Mongo database, so prod and dev share browsing history by user id | Activity history: prod users can see a dev account's browsing history |
| Tap targets under 24px at 390px: "Try:" links, "Show more", Save/Details/Add to Menu, 10px connector text | Mobile: search buttons and links are too small to tap |
| Homepage "View All" links point to /recipes with no query, which redirects back to / | Homepage: "View All" links go back to the homepage |
| N+1 query in OrderController@index when eager loading is missing | Orders: the order list gets slower with every order on the page |
| TaxCalculator logic duplicated in Cart, Invoice and Refund (improvement) | Checkout: tax is worked out separately in three places |

The body starts with these, before the calling skill's technical sections:

```
## Summary

<Two or three plain sentences: who is affected, what they see or lose, and
what it costs (money, data, privacy, a broken flow, confusion). No code.>

**Severity:** high | medium | low, <one-line reason>
**How often:** <every visit | common flow | rare edge case>, <one-line reason>
**Found by:** <calling skill> on <YYYY-MM-DD>, <what was scanned>
```

Severity: **high** is lost or leaked data, money charged wrongly, security, or
a main flow that doesn't work; **medium** is a feature that's wrong or broken
for some users; **low** is cosmetic, minor, or only seen in a rare case.
Rate slow code by what people notice at a realistic size. Improvements are
always **low**, and their "How often" says how often that code is changed.

## Security holes

Never put a working secret, password, token or customer's data in a bug, in
either mode. Give the file, the line and the kind of secret, and say it needs
replacing.

In GitHub mode, before filing the first security hole, check who can read
the issue: `gh repo view <repo> --json visibility -q .visibility`. For
`PRIVATE` or `INTERNAL`, file it like any other bug. For `PUBLIC`, or if the
check fails, an issue would tell everyone how to attack the live code:

- **Unattended run**: don't file it. Put it first in the report as
  `not filed: public repo`, with its full details, and suggest a private
  report under the repo's Security tab on GitHub.
- **Review run**: say in the question that the issue would be public, and
  put **Skip** first as the recommended option.

Local mode files them, since fixing them before the first push is the point,
but the details stay in Git history. Say in the report to fix them before
this repo is pushed anywhere public.

## For each bug

If it's a security hole, settle "Security holes" above first. One held back
there stops here, whatever the steps below say.

1. Search for duplicates (`Find duplicates` in tracker.md). Try two or three
   keyword sets (the symptom, the file or page, the component).
2. Decide whether to file it.
   - **Unattended run**: don't ask. If a bug that `Find duplicates` counts
     already describes the same bug, don't file; note it as
     `duplicate of #<n>`. Otherwise file it.
   - **Review run**: ask using runtime.md, one bug per question. Make the
     question stand on its own, since the dialog may be all I can see: the
     exact title it will be filed with, the Summary paragraph, severity, where
     it is, and any near-match bug numbers. Options:
     - **File it**: file as described
     - **Skip**: move on to the next bug
     - **Edit first**: ask me what to change, then ask again

     One at a time. Wait for my answer before each one. Do not batch.
3. To file, do `File a bug` (tracker.md) with labels `bug,agent-found`, plus
   any extra label the calling skill names (e.g. `bug,agent-found,ui`). An
   improvement gets exactly `enhancement,agent-found`, without `bug`. In
   GitHub mode, show me the issue URL it prints; in local mode, the file
   path. Local bugs are committed together once every bug is decided.

At the end, list what was filed (number, severity and title) and what was
skipped, with the reason (duplicate of which issue, my choice, or a security
hole held back from a public repo).
