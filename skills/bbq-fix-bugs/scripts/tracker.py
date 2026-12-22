"""Read-only tracker operations. Run from the target repository."""

import argparse
from datetime import date, timedelta
import json
import re
import subprocess

from common import blocked, cli, failure, git, root, run, worktrees


def mode(forced):
    result = {"root": str(root())}
    if forced != "local":
        origin = git("remote", "get-url", "origin") if "origin" in git("remote").splitlines() else ""
        match = re.fullmatch(
            r"(?:git@github\.com:|(?:https://|ssh://git@)github\.com/)"
            r"([\w.-]+/[\w.-]+?)(?:\.git)?/?", origin, re.I)
        if match or forced == "github":
            # Explicit selection also supports SSH aliases and Enterprise hosts.
            repo = match.group(1) if match else None
            host = ["--hostname", "github.com"] if match else []
            run("gh", "auth", "status", *host)
            response = subprocess.run(
                ["gh", "repo", "view", "--json", "nameWithOwner,defaultBranchRef"],
                capture_output=True, text=True)
            if response.returncode == 0:
                data = json.loads(response.stdout)
                if repo and repo.casefold() != data["nameWithOwner"].casefold():
                    raise ValueError("gh targets a different repository than origin")
                default = data["defaultBranchRef"]["name"]
                return dict(result, mode="github", repo=data["nameWithOwner"],
                            default=default, base="origin/" + default)
            if forced or "Could not resolve to a Repository" not in response.stderr:
                raise failure(response)
            result["notice"] = (f"GitHub can't find {repo}; using the local tracker in .bbq/. "
                                "Pass --github to force GitHub mode.")
    default = git("branch", "--show-current")
    if not default:
        raise ValueError("local mode requires a checked-out branch")
    try:
        git("rev-parse", "--verify", "HEAD^{commit}")
    except RuntimeError as error:
        raise ValueError("local mode needs a first commit on the current branch") from error
    return dict(result, mode="local", default=default, base=default)


def bugs():
    folder = root() / ".bbq" / "bugs"
    if folder.parent.is_symlink() or folder.is_symlink():
        raise ValueError("refusing a symlinked tracker")
    seen = {}
    for path in sorted(folder.glob("*.md")):
        match = re.fullmatch(r"(\d{4,})-.+\.md", path.name)
        if path.is_symlink() or not match:
            raise ValueError(f"invalid bug file {path.name}")
        number = int(match[1])
        if number in seen:
            raise ValueError(f"duplicate local bug number {number}")
        seen[number] = path
    return seen


def local_candidates(queries, cutoff):
    for number, path in bugs().items():
        # Only read the two scalar fields in the documented local format.
        header, separator, body = path.read_text(encoding="utf-8").partition("\n---\n")
        fields = {key: value.strip(" '\"") for key, value in
                  re.findall(r"^(status|updated):[ \t]*(.*)$", header, re.M)}
        if not separator or fields["status"] not in {"open", "fixed", "closed", "moved"}:
            raise ValueError(f"invalid tracker entry {path.name}")
        if fields["status"] == "moved":
            continue
        if fields["status"] != "open" and date.fromisoformat(fields["updated"]) < cutoff:
            continue
        text = (header + body.partition("\n## Log")[0]).casefold()
        if any(all(word in text for word in query.casefold().split()) for query in queries):
            yield number


def github_list(kind, fields, *args):
    # gh paginates internally up to --limit. Don't silently miss older open PRs.
    limit = 100
    while True:
        items = json.loads(run("gh", kind, "list", "--json", fields, "--limit", str(limit), *args))
        if len(items) < limit:
            return items
        limit *= 2


def duplicates(source, queries):
    cutoff = date.today() - timedelta(days=30)
    if source == "local":
        return list(local_candidates(queries, cutoff))
    found = set()
    for query in queries:
        for item in github_list("issue", "number,state,closedAt", "--state", "all", "--search", query):
            if item["state"] == "OPEN" or date.fromisoformat(item["closedAt"][:10]) >= cutoff:
                found.add(item["number"])
    return sorted(found)


def covered(text):
    return {int(n) for n in re.findall(r"(?im)^Fixes #(\d+)[ \t]*\r?$", text)}


def flight(source):
    """Return reasons by issue. Callers select their own eligible subset."""
    result = {}

    def add(number, reason):
        result.setdefault(int(number), []).append(reason)

    checkout = root()
    for path, branch in worktrees():
        match = re.fullmatch(r"fix/issue-(\d+)-.+", branch)
        suffix = re.fullmatch(re.escape(checkout.name) + r"-issue-(\d+)", path.name)
        if match:
            add(match[1], f"worktree {path}")
        elif suffix:
            add(suffix[1], f"worktree {path}")
    if source == "github":
        for ref in git("ls-remote", "--heads", "origin", "fix/issue-*").splitlines():
            match = re.search(r"refs/heads/fix/issue-(\d+)-(.+)$", ref)
            if match:
                add(match[1], match[0].removeprefix("refs/heads/"))
        for pr in github_list("pr", "number,body,headRefName,isDraft", "--state", "open"):
            numbers = covered(pr["body"] or "")
            match = re.fullmatch(r"fix/issue-(\d+)-.+", pr["headRefName"])
            if match:
                numbers.add(int(match[1]))
            for number in numbers:
                label = "draft PR" if pr["isDraft"] else "PR"
                add(number, f"{label} #{pr['number']}")
        return result

    files = bugs()
    for branch in git("branch", "--format=%(refname:short)", "--list", "fix/issue-*").splitlines():
        match = re.fullmatch(r"fix/issue-(\d+)-.+", branch)
        if not match or int(match[1]) not in files:
            continue
        log = files[int(match[1])].read_text(encoding="utf-8").partition("\n## Log\n")[2]
        if re.search(r"^### \S+ Bug BBQ fix: " + re.escape(branch) + r"$", log, re.M):
            add(match[1], branch)
    for branch in git("branch", "--format=%(refname:short)", "--no-merged", "HEAD",
                      "--list", "bbq/run-*").splitlines():
        stamp = branch.removeprefix("bbq/run-")
        filename = f".bbq/runs/{stamp}.md"
        if not git("ls-tree", "--name-only", branch, "--", filename):
            # Interrupted runs have no manifest. Their fix refs and worktrees still count.
            continue
        for number in covered(git("show", f"{branch}:{filename}").split("###", 1)[0]):
            add(number, branch)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    flags = commands.add_parser("mode", allow_abbrev=False).add_mutually_exclusive_group()
    for source in ("local", "github"):
        flags.add_argument("--" + source, dest="force", action="store_const", const=source)
    commands.add_parser("access")
    commands.add_parser("next")
    for command in ("duplicates", "flight"):
        sub = commands.add_parser(command)
        sub.add_argument("source", choices=("local", "github"))
        if command == "duplicates":
            sub.add_argument("queries", nargs="+")
    args = parser.parse_args()
    if args.command == "mode":
        return mode(args.force)
    if args.command == "access":
        return {"blocked": blocked()}
    if args.command == "next":
        return max(bugs(), default=0) + 1
    if args.command == "duplicates":
        return duplicates(args.source, args.queries)
    return flight(args.source)


if __name__ == "__main__":
    cli(main)
