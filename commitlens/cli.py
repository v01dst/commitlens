"""commitlens CLI."""

import argparse
import json
import os
import subprocess
import sys

from . import core
from .core import analyze

VERSION = "0.1.0"

TYPE_COLORS = {
    "feat": "\x1b[38;5;114m",
    "fix": "\x1b[38;5;203m",
    "docs": "\x1b[38;5;75m",
    "test": "\x1b[38;5;220m",
    "refactor": "\x1b[38;5;176m",
    "perf": "\x1b[38;5;209m",
    "chore": "\x1b[38;5;245m",
}


def use_color(mode: str) -> bool:
    if os.environ.get("NO_COLOR") or mode == "never":
        return False
    if mode == "always" or os.environ.get("FORCE_COLOR") == "1":
        return True
    return sys.stdout.isatty()


def get_diff(staged=True, repo="."):
    cmd = ["git", "-C", repo, "diff", "--staged" if staged else "", "--no-color", "--no-renames"]
    cmd = [c for c in cmd if c]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except subprocess.CalledProcessError as e:
        sys.stderr.write(f"commitlens: git failed: {e.stderr}")
        sys.exit(3)
    except FileNotFoundError:
        sys.stderr.write("commitlens: git not found\n")
        sys.exit(3)
    return res.stdout


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)

    # prepare-commit-msg hook mode: commitlens --hook <commit-msg-file>
    if argv and argv[0] == "--hook":
        if len(argv) < 2:
            sys.stderr.write("commitlens --hook requires the commit message path\n")
            return 1
        msg = analyze(get_diff(staged=True)).message
        with open(argv[1], "a") as f:
            f.write("\n" + msg + "\n")
        return 0

    p = argparse.ArgumentParser(
        prog="commitlens",
        description="conventional-commit suggestions from your staged diff — pure heuristics, zero AI",
    )
    p.add_argument("--all", action="store_true", help="use the full unstaged diff instead of --staged")
    p.add_argument("--repo", default=".", help="path to the git repository")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--copy", action="store_true", help="print only the message (no colors/extra)")
    p.add_argument("--color", default="auto", choices=["always", "auto", "never"])
    p.add_argument("-V", "--version", action="store_true")
    args = p.parse_args(argv)

    if args.version:
        print(f"commitlens version {VERSION}")
        return 0

    diff = get_diff(staged=not args.all, repo=args.repo)
    if not diff.strip():
        if not args.json:
            print("nothing staged — stage some changes or pass --all")
        return 1

    a = analyze(diff)

    if args.json:
        print(json.dumps({
            "type": a.type,
            "scope": a.scope,
            "subject": a.subject,
            "message": a.message,
            "files": [
                {"path": f.path, "added": f.added, "removed": f.removed,
                 "new": f.is_new, "deleted": f.is_deleted}
                for f in a.files
            ],
            "stats": {"added": a.stats_added, "removed": a.stats_removed},
        }, indent=2))
        return 0

    if args.copy:
        print(a.message)
        return 0

    colored = use_color(args.color)
    tc = TYPE_COLORS.get(a.type, "") if colored else ""
    dim = "\x1b[2m" if colored else ""
    reset = "\x1b[0m" if colored else ""

    print(f"{dim}suggested commit{reset}")
    print(f"{tc}{a.type}{reset}{f'{dim}({a.scope}){reset}' if a.scope else ''}: {a.subject}")
    for b in a.body:
        print(f"  {dim}-{reset} {b}")
    print(f"\n{dim}+{a.stats_added} -{a.stats_removed} across {len(a.files)} file(s){reset}")
    print(f"{dim}copy it:{reset} git commit -m \"$(commitlens --copy)\"")
    return 0


if __name__ == "__main__":
    sys.exit(main())
