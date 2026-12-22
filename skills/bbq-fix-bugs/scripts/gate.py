"""Produce proof records and check release conditions. Never merge or deploy."""

import argparse
import json
import re

from common import check_sha, cli, git, run


def proof(args):
    held = args.held_out
    if held not in {"skipped", "failed"}:
        match = re.fullmatch(r"([0-9]+)/([1-9][0-9]*)", held)
        if not match or int(match[1]) > int(match[2]):
            raise ValueError("held-out must be passed/total, skipped or failed")
        held = f"{match[1]} passed of {match[2]}" if match[1] == match[2] else "failed"
    line = (f"Proof check: tamper {args.tamper}, red {args.red}, "
            f"held-out {held}, suite {args.suite}")
    insufficient = args.ui == "none" and args.red == "not confirmed" and held == "skipped"
    if "failed" in (args.tamper, args.red, held, args.suite) or insufficient or args.ui == "broken":
        decision = "reject"
    elif args.ui == "unchecked":
        decision = "hold"
    else:
        decision = "include"
    return {"line": line, "decision": decision}


def require_clear_hold(text):
    # Require exactly one explicit decision. A copied issue or diagnostic
    # containing an additional marker must never clear the actual hold.
    markers = [line for line in text.splitlines() if line.startswith("Merge hold:")]
    if markers != ["Merge hold: none"]:
        raise ValueError("missing, ambiguous or unresolved merge hold")


def local(args):
    branch = "bbq/run-" + args.stamp
    if not re.fullmatch(r"\d{8}-\d{4}", args.stamp):
        raise ValueError("invalid run stamp")
    if git("branch", "--show-current") != args.default:
        raise ValueError("main checkout changed branch")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("main checkout has uncommitted tracked changes")
    if git("rev-parse", "refs/heads/" + branch) != args.head:
        raise ValueError("run advanced after verification")
    if git("rev-list", "--parents", "-1", args.head).split() != [args.head, args.tested]:
        raise ValueError("expected one tracker commit after the tested revision")
    git("merge-base", "--is-ancestor", args.base, "HEAD")
    git("merge-base", "--is-ancestor", args.base, args.tested)
    for start, end in ((args.base, "HEAD"), (args.tested, args.head)):
        paths = git("diff", "--no-renames", "--name-only", "-z", start, end).split("\0")
        if any(path and not path.startswith(".bbq/") for path in paths):
            raise ValueError("code changed outside .bbq/ since verification")
    manifest = git("show", f"{args.head}:.bbq/runs/{args.stamp}.md")
    if [line for line in manifest.splitlines() if line.startswith("Suite:")] != ["Suite: passed locally"]:
        raise ValueError("no passing suite recorded")
    if not re.search(r"^Fixes #[1-9]\d*$", manifest.split("###", 1)[0], re.M):
        raise ValueError("no fix in run")
    require_clear_hold(manifest)
    return {"eligible": True, "head": args.head}


def pr(args):
    data = json.loads(run("gh", "pr", "view", args.number, "--json",
                          "baseRefName,headRefOid,state,isDraft,body,reviewDecision,statusCheckRollup"))
    require_clear_hold(data["body"])
    if data["headRefOid"] != args.head or data["baseRefName"] != args.default:
        raise ValueError("PR head or base changed")
    if data["isDraft"] or data["state"] != "OPEN":
        raise ValueError("PR must be open and ready for review")
    if data["reviewDecision"] not in ("", None, "APPROVED"):
        raise ValueError("PR review is outstanding")
    checks = data["statusCheckRollup"]
    if not isinstance(checks, list) or (not checks and not args.no_ci_suite_passed):
        raise ValueError("no confirmed checks for this revision")
    for check in checks:
        if check.get("__typename") == "CheckRun":
            green = check["status"] == "COMPLETED" and check["conclusion"] == "SUCCESS"
        else:
            green = check.get("__typename") == "StatusContext" and check["state"] == "SUCCESS"
        if not green:
            raise ValueError("PR check is not green")
    return {"eligible": True, "head": args.head}


def deploy(args):
    runs = json.loads(run("gh", "run", "list", "--workflow", args.workflow, "--branch",
                          args.default, "--event", "push", "--commit", args.commit,
                          "--json", "databaseId,headSha,headBranch,event"))
    matches = [item["databaseId"] for item in runs if item["headSha"] == args.commit
               and item["headBranch"] == args.default and item["event"] == "push"]
    if len(matches) > 1:
        raise ValueError("ambiguous deploy runs, do not revert")
    return {"run": matches[0] if matches else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("proof")
    p.add_argument("--tamper", required=True, choices=("ok", "failed"))
    p.add_argument("--red", required=True, choices=("confirmed", "not confirmed", "failed"))
    p.add_argument("--held-out", required=True)
    p.add_argument("--suite", required=True, choices=("CI", "passed locally", "failed", "pending"))
    p.add_argument("--ui", required=True, choices=("none", "verified", "broken", "unchecked"))
    p = commands.add_parser("local")
    p.add_argument("stamp")
    p.add_argument("default")
    for name in ("base", "tested", "head"):
        p.add_argument(name, type=check_sha)
    p = commands.add_parser("pr")
    p.add_argument("number")
    p.add_argument("default")
    p.add_argument("head", type=check_sha)
    p.add_argument("--no-ci-suite-passed", action="store_true")
    p = commands.add_parser("deploy")
    p.add_argument("workflow")
    p.add_argument("default")
    p.add_argument("commit", type=check_sha)
    args = parser.parse_args()
    return {"proof": proof, "local": local, "pr": pr, "deploy": deploy}[args.command](args)


if __name__ == "__main__":
    cli(main)
