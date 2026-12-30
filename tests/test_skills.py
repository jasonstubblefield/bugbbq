"""Offline contract tests against both installed skill layouts."""

from datetime import date, timedelta
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from fixture import create, git_env

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
STAMP = "20261221-1730"
RUN = "bbq/run-" + STAMP


class Sandbox(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="bbq test ")
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name).resolve()
        self.repo = create(self.tmp / "store")
        self.env = git_env()
        self.tools = SKILLS / "bbq-fix-bugs/scripts"
        self.log = self.tmp / "calls"
        self.env.update(PATH=str(self.tmp) + os.pathsep + self.env["PATH"],
                        CALLS=str(self.log))
        # Never run a real gh, even if an assertion fails.
        gh = self.tmp / "gh"
        gh.write_text("""#!/usr/bin/env python3
import json, os, sys
with open(os.environ["CALLS"], "a") as stream:
    print(json.dumps(sys.argv[1:]), file=stream)
out, status = json.loads(os.environ.get("GH_FIXTURE", "{}")).get(" ".join(sys.argv[1:3]), ["unexpected", 2])
print(out if isinstance(out, str) else json.dumps(out), file=sys.stderr if status else sys.stdout)
sys.exit(status)
""")
        gh.chmod(0o755)

    def command(self, *args, cwd=None, fail=False):
        result = subprocess.run(args, cwd=cwd or self.repo, env=self.env,
                                capture_output=True, text=True)
        if fail:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def git(self, *args, **kwargs):
        return self.command("git", *args, **kwargs)

    def helper(self, name, *args, fail=False):
        output = self.command(sys.executable, "-B", self.tools / (name + ".py"), *args, fail=fail)
        if fail:
            self.assertIn("Bug BBQ stopped", output)
            return output
        return json.loads(output)

    def commit(self, path, text, cwd=None):
        path = (cwd or self.repo) / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        self.git("add", "--", path, cwd=cwd)
        self.git("commit", "-qm", "Fixture change", "--", path, cwd=cwd)
        return self.git("rev-parse", "HEAD", cwd=cwd)

    def test_install_and_regression_probe(self):
        source = self.tmp / ".claude/skills"
        shutil.copytree(SKILLS, source)
        codex = self.tmp / ".agents/skills"
        self.command(sys.executable, ROOT / "tools/package_codex.py", codex)
        self.assertEqual(len(list(source.glob("*/SKILL.md"))), 6)
        for path in source.glob("*/SKILL.md"):
            folder = path.parent.name
            claude_header, body = path.read_text().split("\n---\n")
            codex_header, codex_body = (codex / folder / "SKILL.md").read_text().split("\n---\n")
            self.assertEqual(body, codex_body)
            self.assertIn("disable-model-invocation: true", claude_header)
            self.assertNotIn("disable-model-invocation", codex_header)
            self.assertNotIn("argument-hint", codex_header)
            self.assertIn("allow_implicit_invocation: false",
                          (codex / folder / "agents/openai.yaml").read_text())
            link = body.split("[runtime.md](")[1].split(")")[0]
            for installation in (source, codex):
                self.assertTrue((installation / folder / link).is_file())

        # An inadequate fix passes the original suite. Both variants must
        # reject its held-out failure before the correct implementation passes.
        self.command(sys.executable, "-B", "-m", "unittest")
        base = self.git("rev-parse", "HEAD")
        for index, installation in enumerate((source, codex), start=1):
            self.tools = installation / "bbq-fix-bugs/scripts"
            self.assertEqual(self.helper("tracker", "mode")["mode"], "local")
            task = f"fix/issue-{index}-postage"
            work = Path(self.helper("worktree", "create", task, base)["path"])
            probe = ("from shipping import postage\n"
                     "for value in (49, 50, 51, 100):\n"
                     "    assert postage(value) == (0 if value >= 50 else 5), value\n")
            test = (sys.executable, "-B", "-c", probe)
            self.assertIn("AssertionError: 50", self.command(*test, cwd=work, fail=True))
            self.commit("shipping.py", "def postage(subtotal): return 0 if subtotal == 50 else 5\n", work)
            self.command(sys.executable, "-B", "-m", "unittest", cwd=work)
            self.assertIn("AssertionError: 51", self.command(*test, cwd=work, fail=True))
            self.assertEqual(self.proof(held="2/4"), "reject")
            self.commit("shipping.py", "def postage(subtotal): return 0 if subtotal >= 50 else 5\n", work)
            self.command(*test, cwd=work)
            self.assertEqual(self.proof(), "include")
            self.assertIn("subtotal > 50", (self.repo / "shipping.py").read_text())
        self.assertFalse(self.log.exists())

    def test_flags_and_improvement_labels_agree(self):
        flags = {}
        for path in SKILLS.glob("*/SKILL.md"):
            text = path.read_text()
            hint = re.search(r'^argument-hint: "(.*)"$', text, re.M)[1]
            # Codex never sees the hint, so the body has to list the same flags.
            self.assertIn(f"\nArguments: `{hint}`\n", text)
            flags[path.parent.name] = "[--improvements]" in hint
        self.assertEqual({name for name, has in flags.items() if has}, {"bbq", "bbq-find-bugs"})
        # Without the bug label, the fix skills never pick an improvement up.
        self.assertIn("`enhancement,agent-found`, never `bug`",
                      (SKILLS / "bbq-find-bugs/SKILL.md").read_text())
        self.assertIn("exactly `enhancement,agent-found`, without `bug`",
                      " ".join((SKILLS / "bbq-find-bugs/filing.md").read_text().split()))
        self.assertIn("gh label create enhancement ",
                      (SKILLS / "bbq-fix-bugs/tracker.md").read_text())

    def test_local_ignores_remote_and_rejects_detached_head(self):
        self.git("remote", "add", "origin", "git@github.com:example/store.git")
        self.assertEqual(self.helper("tracker", "mode", "--local")["base"], "main")
        self.assertEqual(self.helper("tracker", "flight", "local"), {})
        self.git("switch", "--detach")
        self.helper("tracker", "mode", "--local", fail=True)
        self.assertFalse(self.log.exists())

    def test_unborn_branch_and_non_repository(self):
        self.repo = self.tmp / "empty"
        self.repo.mkdir()
        self.helper("tracker", "mode", fail=True)
        self.assertFalse((self.repo / ".git").exists())
        self.git("init", "-b", "main")
        self.assertIn("first commit", self.helper("tracker", "mode", fail=True))
        self.assertFalse((self.repo / ".bbq").exists())

    def test_forced_github_with_alias(self):
        self.git("remote", "add", "origin", "git@corp:example/store.git")
        self.assertEqual(self.helper("tracker", "mode")["mode"], "local")
        self.assertFalse(self.log.exists())
        data = {"nameWithOwner": "example/store", "defaultBranchRef": {"name": "main"}}
        self.env["GH_FIXTURE"] = json.dumps({"auth status": ["", 0], "repo view": [data, 0]})
        self.assertEqual(self.helper("tracker", "mode", "--github")["mode"], "github")

    def test_duplicate_search_and_failure(self):
        issues = [{"number": 4, "state": "OPEN", "closedAt": None},
                  {"number": 8, "state": "CLOSED", "closedAt": "2000-02-01T00:00:00Z"}]
        self.env["GH_FIXTURE"] = json.dumps({"issue list": [issues, 0]})
        self.assertEqual(self.helper("tracker", "duplicates", "github", "shipping", "fee"), [4])
        self.env["GH_FIXTURE"] = json.dumps({"issue list": ["offline", 1]})
        self.helper("tracker", "duplicates", "github", "fee", fail=True)

    def test_github_detection(self):
        self.git("remote", "add", "origin", "https://github.com/example/store.git")
        self.helper("tracker", "mode", fail=True)
        self.assertNotIn("repo", self.log.read_text())
        for error in ("timeout", "API rate limit exceeded", "Could not resolve to a Repository"):
            self.env["GH_FIXTURE"] = json.dumps({"auth status": ["", 0], "repo view": [error, 1]})
            self.helper("tracker", "mode", "--github", fail=True)
            if error.startswith("Could"):
                result = self.helper("tracker", "mode")
                self.assertEqual(result["mode"], "local")
                self.assertIn("example/store;", result["notice"])
            else:
                self.helper("tracker", "mode", fail=True)
        data = {"nameWithOwner": "example/store", "defaultBranchRef": {"name": "primary"}}
        self.env["GH_FIXTURE"] = json.dumps({"auth status": ["", 0], "repo view": [data, 0]})
        self.assertEqual(self.helper("tracker", "mode")["base"], "origin/primary")
        data["nameWithOwner"] = "other/repo"
        self.env["GH_FIXTURE"] = json.dumps({"auth status": ["", 0], "repo view": [data, 0]})
        self.helper("tracker", "mode", fail=True)

    def test_tracker_and_interrupted_work(self):
        self.assertEqual(self.helper("tracker", "next"), 1)
        branch = "fix/issue-7-postage"
        (self.repo / "mine").write_text("staged work")
        self.git("add", "mine")
        for number, status, days in [(7, "open", 75), (12, "closed", 30), (13, "fixed", 31)]:
            updated = date.today() - timedelta(days=days)
            self.commit(f".bbq/bugs/{number:04d}-fee.md",
                        f"---\nstatus: {status}\nupdated: {updated}\n---\nShipping fee\n## Log\n"
                        f"### {updated} Bug BBQ fix: {branch}\n")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "mine")
        self.assertEqual(self.helper("tracker", "next"), 14)
        self.assertEqual(self.helper("tracker", "duplicates", "local", "Fee shipping", "postage"), [7, 12])
        base = self.git("rev-parse", "HEAD")
        path = Path(self.helper("worktree", "create", branch, base)["path"])
        self.assertIn("7", self.helper("tracker", "flight", "local"))
        self.helper("worktree", "create", branch, base, fail=True)
        dirty = path / "untracked"
        dirty.write_text("do not lose")
        self.helper("worktree", "remove", branch, base, fail=True)
        self.assertEqual(dirty.read_text(), "do not lose")
        dirty.unlink()
        self.helper("worktree", "remove", branch, base)
        self.assertEqual(self.helper("tracker", "flight", "local"), {"7": [branch]})
        work = Path(self.helper("worktree", "create", RUN, base)["path"])
        self.commit(f".bbq/runs/{STAMP}.md", "Fixes #70\n### Left out\nFixes #1\n", work)
        self.assertEqual(self.helper("tracker", "flight", "local"), {"7": [branch], "70": [RUN]})
        self.assertFalse(self.log.exists())

    def test_github_flight_with_file_remote(self):
        self.git("remote", "add", "origin", str(self.repo))
        self.git("branch", "fix/issue-5-branch")
        prs = [{"number": 1, "body": "Fixes #51\r\nFixes #3\nFixes #4 extra",
                "headRefName": RUN, "isDraft": True},
               {"number": 2, "body": "", "headRefName": "fix/issue-6-branch", "isDraft": False}]
        self.env["GH_FIXTURE"] = json.dumps({"pr list": [prs, 0]})
        result = self.helper("tracker", "flight", "github")
        self.assertEqual(set(result), {"5", "51", "3", "6"})
        self.assertEqual(result["51"], ["draft PR #1"])
        self.assertEqual(result["6"], ["PR #2"])

    def test_guarded_cleanup(self):
        base = self.git("rev-parse", "HEAD")
        for task in ("proof-9", "blind-9"):
            path = Path(self.helper("worktree", "create", task, base)["path"])
            self.assertEqual(self.git("branch", "--show-current", cwd=path), "")
            self.helper("worktree", "remove", task, "a" * 40, fail=True)
            self.assertTrue(path.exists())
            self.helper("worktree", "remove", task, base)
            self.assertFalse(path.exists())
        self.helper("worktree", "create", "../store", base, fail=True)

    @unittest.skipIf(os.geteuid() == 0, "root ignores file modes")
    def test_blocked_paths_change_nothing(self):
        base = self.git("rev-parse", "HEAD")
        self.assertEqual(self.helper("tracker", "access"), {"blocked": {}})
        branch = "fix/issue-3-fee"
        # A read-only parent alone would make Git leave the new branch behind.
        # So would part of .git, which some sandboxes protect on its own.
        self.helper("worktree", "create", "proof-3", base)
        for name, path in (("worktrees", self.tmp), ("git", self.repo / ".git"),
                           ("git", self.repo / ".git/worktrees"),
                           ("git", self.repo / ".git/objects")):
            mode = path.stat().st_mode
            path.chmod(0o555)
            try:
                self.assertEqual(self.helper("tracker", "access"), {"blocked": {name: [str(path)]}})
                self.assertIn("no write access", self.helper("worktree", "create", branch, base, fail=True))
            finally:
                path.chmod(mode)
            self.assertEqual(self.git("branch", "--list", branch), "")
        work = Path(self.helper("worktree", "create", branch, base)["path"])
        self.assertTrue(work.is_dir())

    @unittest.skipIf(os.geteuid() == 0, "root ignores file modes")
    def test_linked_checkout_reports_both_git_directories(self):
        base = self.git("rev-parse", "HEAD")
        main_git = self.repo / ".git"
        self.repo = Path(self.helper("worktree", "create", "proof-4", base)["path"])
        own = main_git / "worktrees" / self.repo.name
        for path in (own, main_git):
            path.chmod(0o555)
        try:
            self.assertEqual(self.helper("tracker", "access"),
                             {"blocked": {"git": [str(own), str(main_git)]}})
        finally:
            for path in (main_git, own):
                path.chmod(0o755)

    def test_failure_names_the_primary_cause(self):
        sys.path.insert(0, str(self.tools))
        self.addCleanup(sys.path.remove, str(self.tools))
        from common import failure
        for output, expected in [
                ("ssh: connect to host github.com port 22: Operation not permitted\n"
                 "fatal: Could not read from remote repository.", "no network access"),
                ("fatal: Unable to create '/r/.git/index.lock': Permission denied", "write blocked"),
                ("error: could not lock config: Read-only file system", "write blocked"),
                ("warning: couldn't create cache file (errno=Operation not permitted)\n"
                 "fatal: Needed a single revision", None),
                ("git@github.com: Permission denied (publickey).", None)]:
            message = str(failure(subprocess.CompletedProcess(["git", "fetch"], 128, "", output)))
            if expected:
                self.assertIn(expected, message)
            else:
                self.assertEqual(message, "git fetch failed (exit 128)")

    def test_offline_is_not_a_login_problem(self):
        self.git("remote", "add", "origin", "https://github.com/example/store.git")
        # What gh prints for a valid login when the sandbox has no network.
        offline = ("X Failed to log in to github.com\n- The token in default is invalid.\n"
                   'Error: Get "https://api.github.com/": dial tcp: lookup api.github.com: no such host')
        for fixture in ({"auth status": [offline, 1]},
                        {"auth status": ["", 0], "repo view": ["error connecting to api.github.com", 1]}):
            self.env["GH_FIXTURE"] = json.dumps(fixture)
            message = self.helper("tracker", "mode", fail=True)
            self.assertIn("no network access", message)
            self.assertNotIn("api.github.com", message)
        self.env["GH_FIXTURE"] = json.dumps({"auth status": ["not logged in", 1]})
        self.assertNotIn("network", self.helper("tracker", "mode", fail=True))

    def proof(self, red="confirmed", held="4/4", suite="pending", ui="none", tamper="ok"):
        return self.helper("gate", "proof", "--tamper", tamper, "--red", red,
                           "--held-out", held, "--ui", ui, "--suite", suite)["decision"]

    def test_evidence(self):
        self.assertEqual(self.proof(tamper="failed"), "reject")
        self.assertEqual(self.proof(red="failed"), "reject")
        self.assertEqual(self.proof(held="failed"), "reject")
        self.assertEqual(self.proof(suite="failed"), "reject")
        self.assertEqual(self.proof(red="not confirmed", held="skipped"), "reject")
        self.assertEqual(self.proof(red="not confirmed", held="skipped", ui="verified"), "include")
        self.assertEqual(self.proof(ui="unchecked", suite="CI"), "hold")
        self.assertEqual(self.proof(ui="broken"), "reject")

    def test_local_merge(self):
        base = self.git("rev-parse", "HEAD")
        work = Path(self.helper("worktree", "create", RUN, base)["path"])
        tested = self.commit("fixed", "tested code", work)
        manifest = f".bbq/runs/{STAMP}.md"
        contents = "Fixes #1\n### Result\nSuite: passed locally\nMerge hold: "
        head = self.commit(manifest, contents + "UI unchecked\n", work)
        args = ("gate", "local", STAMP, "main", base)
        self.helper(*args, tested, head, fail=True)
        tested = self.commit("fixed", "verified code", work)
        head = self.commit(manifest, contents + "none\n", work)
        self.assertTrue(self.helper(*args, tested, head)["eligible"])
        self.commit(".bbq/notes", "tracker only")
        self.assertTrue(self.helper(*args, tested, head)["eligible"])
        dirty = self.repo / "shipping.py"
        dirty.write_text("my changes")
        self.helper(*args, tested, head, fail=True)
        self.commit("shipping.py", "unrelated change")
        self.helper(*args, tested, head, fail=True)

    def test_cleanup_after_merging_a_run_by_hand(self):
        base = self.git("rev-parse", "HEAD")
        work = Path(self.helper("worktree", "create", RUN, base)["path"])
        head = self.commit("fixed", "verified code", work)
        self.git("merge", "--no-ff", "-m", "Merge run", RUN)
        # Git refuses to delete a branch that a worktree still has checked out.
        self.git("branch", "-d", RUN, fail=True)
        mine = work / "mine"
        mine.write_text("do not lose")
        self.helper("worktree", "remove", RUN, head, fail=True)
        self.assertEqual(mine.read_text(), "do not lose")
        self.assertTrue(self.git("branch", "--list", RUN))
        mine.unlink()
        self.helper("worktree", "remove", RUN, head)
        self.git("branch", "-d", RUN)
        steps = (SKILLS / "bbq-fix-bugs/tracker.md").read_text()
        self.assertLess(steps.index("remove bbq/run-<stamp>"),
                        steps.index("git branch -d bbq/run-<stamp>"))

    def test_local_revision_drift(self):
        base = self.git("rev-parse", "HEAD")
        work = Path(self.helper("worktree", "create", RUN, base)["path"])
        tested = self.commit("fixed", "tested", work)
        manifest = f".bbq/runs/{STAMP}.md"
        contents = "Fixes #1\n### Result\nSuite: passed locally\nMerge hold: none\n"
        head = self.commit(manifest, contents, work)
        args = ("gate", "local", STAMP, "main", base)
        self.assertTrue(self.helper(*args, tested, head)["eligible"])
        changed = self.commit("fixed", "untested", work)
        self.helper(*args, tested, head, fail=True)
        self.helper(*args, tested, changed, fail=True)
        self.helper(*args, head, changed, fail=True)

    def test_github_merge(self):
        head = "a" * 40
        data = dict(headRefOid=head, baseRefName="main", state="OPEN", isDraft=False,
                    body="Fixes #7\r\nMerge hold: none\r\n",
                    reviewDecision="APPROVED", statusCheckRollup=[
                        {"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "SUCCESS"},
                        {"__typename": "StatusContext", "state": "SUCCESS"}])
        args = ("gate", "pr", "12", "main", head)
        self.env["GH_FIXTURE"] = json.dumps({"pr view": [data, 0]})
        self.assertTrue(self.helper(*args)["eligible"])
        for change in [dict(headRefOid="b" * 40), dict(baseRefName="other"), dict(isDraft=True),
                       dict(body=""), dict(body="Merge hold: UI unchecked"),
                       dict(body="Merge hold: none\nMerge hold: verification required"),
                       dict(reviewDecision="REVIEW_REQUIRED"), dict(statusCheckRollup=[]),
                       dict(statusCheckRollup=[{"__typename": "StatusContext", "state": "PENDING"}])]:
            self.env["GH_FIXTURE"] = json.dumps({"pr view": [{**data, **change}, 0]})
            self.helper(*args, fail=True)
        self.env["GH_FIXTURE"] = json.dumps({"pr view": [dict(data, statusCheckRollup=[]), 0]})
        self.assertTrue(self.helper(*args, "--no-ci-suite-passed")["eligible"])

    def test_deploy_correlates_push_to_merge(self):
        head = "a" * 40
        right = dict(databaseId=8, headSha=head, event="push", headBranch="main")
        rows = [dict(right, databaseId=10, headSha="b" * 40),
                dict(right, databaseId=9, event="pull_request")]
        args = ("gate", "deploy", "deploy.yml", "main", head)
        for expected in [None, 8]:
            self.env["GH_FIXTURE"] = json.dumps({"run list": [rows, 0]})
            self.assertEqual(self.helper(*args)["run"], expected)
            rows.append(right)
        self.env["GH_FIXTURE"] = json.dumps({"run list": [rows, 0]})
        self.helper(*args, fail=True)
        self.assertIn('"--commit", "' + head + '"', self.log.read_text())
