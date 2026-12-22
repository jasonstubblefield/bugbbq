"""Manage explicit Bug BBQ worktrees from the main checkout."""

import argparse
import re

from common import blocked, check_sha, cli, git, root, worktrees


def location(task):
    repo = root()
    if match := re.fullmatch(r"fix/issue-([1-9]\d*)-[a-z0-9-]+", task):
        suffix = "issue-" + match[1]
    elif re.fullmatch(r"bbq/(run|revert)-\d{8}-\d{4}", task):
        suffix = task.replace("/", "-")
    elif re.fullmatch(r"(proof|blind)-[1-9]\d*", task):
        suffix = task
    else:
        raise ValueError("expected a fix, run, revert, proof or blind task")
    return repo.with_name(repo.name + "-" + suffix)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "remove"))
    parser.add_argument("task", help="branch name, proof-N or blind-N")
    parser.add_argument("commit", help="full base SHA for create, expected HEAD for remove")
    args = parser.parse_args()
    path = location(args.task)
    commit = check_sha(args.commit)
    branch = args.task if "/" in args.task else ""
    if path.is_symlink():
        raise ValueError("worktree path is a symlink")
    # Git would leave a new branch behind if only the worktree path is blocked.
    denied = blocked()
    if paths := denied.get("git", []) + denied.get("worktrees", []):
        raise ValueError(f"nothing changed, no write access to {', '.join(paths)}. "
                         "Request the host's approval for this command.")
    if args.action == "create":
        if path.exists():
            raise ValueError("worktree path already exists, inspect before resuming")
        options = ["-b", branch] if branch else ["--detach"]
        git("worktree", "add", *options, str(path), commit)
    else:
        if (path, branch) not in set(worktrees()):
            raise ValueError("worktree registration changed")
        if git("-C", str(path), "rev-parse", "HEAD") != commit:
            raise ValueError("worktree HEAD changed")
        # Git refuses locked or dirty worktrees. Never force or delete a branch.
        git("worktree", "remove", str(path))
    return {"path": str(path), "branch": branch, "commit": commit}


if __name__ == "__main__":
    cli(main)
