#!/usr/bin/env python3
"""Per-ticket workflow artifacts in <sub-repo>/.git/agent/<TICKET>/ and the /ship-it verify gate.

  artifacts.py dir         [--repo P] [--ticket ID]   print (and create) the artifact dir
  artifacts.py record-verify --verdict PASS|BLOCKERS [--repo P] [--ticket ID] < report
  artifacts.py gate        [--repo P] [--ticket ID]   exit 0 if verify passed for the current tree
  artifacts.py record-branch [--repo P] [--ticket ID]  pin this session's branch; guard_git.py blocks commits off it
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

TICKET = re.compile(r"\b([A-Za-z][A-Za-z0-9]+-\d+)\b")


def git(repo, *args, env=None):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True, env=env).stdout.strip()


def ticket_key(repo, ticket):
    if ticket:
        return ticket.upper()
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    m = TICKET.search(branch)
    return m.group(1).upper() if m else re.sub(r"[^\w.-]", "_", branch)


def artifact_dir(repo, ticket):
    common = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    path = os.path.join(common, "agent", ticket_key(repo, ticket))
    os.makedirs(path, exist_ok=True)
    return path


def fingerprint(repo):
    """Tree id of the working tree with every change staged; equals the tree /ship-it will commit."""
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
        git(repo, "read-tree", "HEAD", env=env)
        git(repo, "add", "-A", env=env)
        return git(repo, "write-tree", env=env)


def read_header(path):
    fields = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"(\w+): (\S+)$", line.strip())
            if not m:
                break
            fields[m.group(1)] = m.group(2)
    return fields


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["dir", "record-verify", "gate", "record-branch"])
    p.add_argument("--repo", default=".")
    p.add_argument("--ticket")
    p.add_argument("--verdict", choices=["PASS", "BLOCKERS"])
    a = p.parse_args(argv)
    d = artifact_dir(a.repo, a.ticket)
    verify = os.path.join(d, "verify.md")

    if a.cmd == "dir":
        print(d)
        return 0

    if a.cmd == "record-branch":
        if not os.environ.get("CLAUDE_CODE_SESSION_ID"):
            p.error("record-branch needs CLAUDE_CODE_SESSION_ID (run it from a Claude Code Bash call)")
        path = os.path.join(d, "branch")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"branch: {git(a.repo, 'symbolic-ref', '--short', 'HEAD')}\n"
                    f"worktree: {git(a.repo, 'rev-parse', '--show-toplevel')}\n"
                    f"session: {os.environ['CLAUDE_CODE_SESSION_ID']}\n")
        print(path)
        return 0

    if a.cmd == "record-verify":
        if not a.verdict:
            p.error("record-verify needs --verdict")
        with open(verify, "w", encoding="utf-8") as f:
            f.write(f"verdict: {a.verdict}\ntree: {fingerprint(a.repo)}\nhead: {git(a.repo, 'rev-parse', 'HEAD')}\n")
            f.write(f"date: {datetime.now(timezone.utc).isoformat(timespec='seconds')}\n\n{sys.stdin.read()}")
        print(verify)
        return 0

    # Exit 1 = no result for this tree (run /verify); exit 2 = this tree already failed (fix first).
    if not os.path.exists(verify):
        print(f"NEEDS VERIFY: no verify result at {verify}", file=sys.stderr)
        return 1
    h = read_header(verify)
    if h.get("tree") != fingerprint(a.repo):
        print("NEEDS VERIFY: code changed since the last /verify", file=sys.stderr)
        return 1
    if h.get("verdict") != "PASS":
        print(f"BLOCKED: /verify found blockers in this exact code — see {verify}", file=sys.stderr)
        return 2
    print(f"OK: /verify passed for this exact tree ({h.get('date')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
