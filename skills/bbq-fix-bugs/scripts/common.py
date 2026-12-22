"""Small shared building blocks. All commands use argv, never a shell."""

import json
from pathlib import Path
import re
import subprocess
import sys


def run(*args):
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        # Avoid echoing credentials in URLs, tool output or arguments.
        raise RuntimeError(f"{args[0]} {args[1]} failed (exit {result.returncode})")
    return result.stdout.rstrip("\n")


def git(*args):
    return run("git", *args)


def root():
    return Path(git("rev-parse", "--show-toplevel")).resolve()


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
