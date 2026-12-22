"""Small shared building blocks. All commands use argv, never a shell."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys


OFFLINE = re.compile(r"could not resolve host|error connecting to|dial tcp|no such host"
                     r"|network is unreachable|connect to host .*not permitted", re.I)
# Only the primary diagnostic. Git and macOS also print harmless cache warnings,
# and "Permission denied (publickey)" is an SSH login, not a file.
BLOCKED = re.compile(r"^(?:fatal|error): .*(?:operation not permitted|read-only file system"
                     r"|permission denied(?! \())", re.I | re.M)


def failure(result):
    """Name the cause without echoing URLs, credentials, output or arguments."""
    message = f"{result.args[0]} {result.args[1]} failed (exit {result.returncode})"
    output = result.stdout + result.stderr
    if OFFLINE.search(output):
        # gh reports a valid login as invalid when it can't reach GitHub.
        message += (": no network access. The host's sandbox may be blocking it. "
                    "This says nothing about the login.")
    elif BLOCKED.search(output):
        message += ": write blocked. The host's sandbox may be protecting this path."
    return RuntimeError(message)


def run(*args):
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        raise failure(result)
    return result.stdout.rstrip("\n")


def git(*args):
    return run("git", *args)


def root():
    return Path(git("rev-parse", "--show-toplevel")).resolve()


def blocked():
    """Paths Bug BBQ writes to that this process can't. Tests access only."""
    checkout = root()
    common = Path(git("rev-parse", "--git-common-dir")).resolve()
    # A sandbox can protect part of .git, and a linked checkout has its own directory.
    inner = ("objects", "refs", "refs/heads", "refs/heads/fix", "refs/heads/bbq",
             "logs", "logs/refs/heads", "worktrees")
    git_dirs = [Path(git("rev-parse", "--absolute-git-dir")).resolve(), common,
                *(common / name for name in inner)]
    paths = {"checkout": [checkout], "git": git_dirs, "worktrees": [checkout.parent]}
    denied = {name: [str(path) for path in dict.fromkeys(group)
                     if path.exists() and not os.access(path, os.W_OK)]
              for name, group in paths.items()}
    return {name: group for name, group in denied.items() if group}


def worktrees():
    entries = git("worktree", "list", "--porcelain", "-z").split("\0\0")
    for entry in filter(None, entries):
        fields = dict(line.partition(" ")[::2] for line in entry.split("\0"))
        yield Path(fields["worktree"]).resolve(), fields.get("branch", "").removeprefix("refs/heads/")


def check_sha(value):
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", value):
        raise ValueError("expected a full commit ID")
    return value


def cli(main):
    try:
        print(json.dumps(main(), ensure_ascii=False))
    except (RuntimeError, ValueError, KeyError, OSError, TypeError) as error:
        sys.exit(f"Bug BBQ stopped: {error}")
