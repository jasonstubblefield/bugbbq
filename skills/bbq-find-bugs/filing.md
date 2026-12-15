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
   `agent-found`, and `ui` for bbq-find-ui-bugs.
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

## For each bug

1. Search for duplicates (`Find duplicates` in tracker.md). Try two or three
   keyword sets (the symptom, the file or page, the component).
2. Decide whether to file it.
   - **Unattended run**: don't ask. If a bug that `Find duplicates` counts
     already describes the same bug, don't file; note it as
     `duplicate of #<n>`. Otherwise file it.
   - **Review run**: ask with AskUserQuestion, one bug per question. Make the
     question stand on its own, since the dialog may be all I can see: the
     exact title it will be filed with, the Summary paragraph, severity, where
     it is, and any near-match bug numbers. Options:
     - **File it**: file as described
     - **Skip**: move on to the next bug
     - **Edit first**: ask me what to change, then ask again

     One at a time. Wait for my answer before each one. Do not batch.
3. To file, do `File a bug` (tracker.md) with labels `bug,agent-found`, plus
   any extra label the calling skill names (e.g. `bug,agent-found,ui`). In
   GitHub mode, show me the issue URL it prints; in local mode, the file
   path. Local bugs are committed together once every bug is decided.

At the end, list what was filed (number, severity and title) and what was
skipped, with the reason (duplicate of which issue, or my choice).
