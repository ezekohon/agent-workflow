#!/usr/bin/env python3
"""PreToolUse(Bash) hook: block commits/pushes on base branches, commits off the branch pinned at /implement Step 0, AI attribution, and .env file access. Exit 2 = block."""
import glob
import json
import os
import re
import shlex
import subprocess
import sys

BASE = {"main", "master", "staging", "develop"}
ATTRIBUTION = re.compile(r"co-authored-by:\s*claude|generated with", re.I)
HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n.*?\n\s*\1\b", re.S)
STEP = re.compile(
    r"(?:^|&&|\|\||[;|\n(])\s*(?:cd\s+(?P<cd>\"[^\"]*\"|'[^']*'|[^\s;&|)]+)"
    r"|git(?P<opts>(?:\s+-C\s+\S+)*)\s+(?P<sub>commit|push)\b(?P<args>[^\n;&|)]*))"
)
MSG_FILE = re.compile(r"(?:^|\s)(?:-F|--file|--body-file)[=\s]+(\"[^\"]*\"|'[^']*'|\S+)")


def unquote(s):
    return shlex.split(s)[0] if s.strip() else s


def resolve(base, path):
    return os.path.normpath(os.path.join(base, os.path.expanduser(unquote(path))))


def branch_of(path):
    r = subprocess.run(["git", "-C", path, "symbolic-ref", "--short", "-q", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip()


def recorded_branch(repo, session):
    """Branch this session pinned for this worktree via `artifacts.py record-branch` (latest wins)."""
    # Any failure here disables only the pin; a crash would fail the whole hook open.
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
        from artifacts import read_header
        r = subprocess.run(["git", "-C", repo, "rev-parse", "--path-format=absolute", "--git-common-dir", "--show-toplevel"],
                           capture_output=True, text=True)
        if r.returncode or not session:
            return None
        common, top = r.stdout.splitlines()
        recs = [p for p in glob.glob(os.path.join(glob.escape(common), "agent", "*", "branch"))
                if (h := read_header(p)).get("session") == session and h.get("worktree") == top]
        return read_header(max(recs, key=os.path.getmtime))["branch"] if recs else None
    except Exception:
        return None


def block(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def check_attribution(cmd, cwd):
    if not re.search(r"\bgit\s+(?:-C\s+\S+\s+)*commit\b|\bgh\s+pr\s+(?:create|edit)\b", cmd):
        return
    texts = [cmd]
    for m in MSG_FILE.finditer(cmd):
        p = resolve(cwd, m.group(1))
        if os.path.isfile(p):
            with open(p, errors="replace") as f:
                texts.append(f.read())
    if any(ATTRIBUTION.search(t) for t in texts):
        block("AI attribution is not allowed (no 'Co-Authored-By: Claude', no 'Generated with ...'). Remove it and retry.")


def check_branches(cmd, cwd, session=None):
    here = cwd
    for m in STEP.finditer(HEREDOC.sub("", cmd)):
        if m.group("cd"):
            here = resolve(here, m.group("cd"))
            continue
        repo = here
        for c in re.findall(r"-C\s+(\S+)", m.group("opts")):
            repo = resolve(repo, c)
        if not os.path.isdir(repo):
            continue
        branch = branch_of(repo)
        if branch in BASE:
            block(f"git {m.group('sub')} on base branch '{branch}' in {repo} is not allowed. Create a feature branch first (git checkout -b feat/PROJ-XXXX-name).")
        pinned = m.group("sub") == "commit" and recorded_branch(repo, session)
        if pinned and pinned != branch:
            block(f"git commit on '{branch}' in {repo}, but this session recorded '{pinned}' at /implement Step 0. "
                  "Another session likely switched this checkout; check `git reflog`, don't commit here.")
        if m.group("sub") == "push":
            for arg in m.group("args").split():
                if arg.rsplit(":", 1)[-1].removeprefix("refs/heads/") in BASE:
                    block(f"Pushing to base branch via '{arg}' is not allowed. Push your feature branch and open a PR; branch first if needed.")


def check_env(cmd):
    stripped = HEREDOC.sub("", cmd)
    try:
        lex = shlex.shlex(stripped, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError:
        tokens = stripped.split()
    for tok in tokens:
        name = os.path.basename(tok.rsplit("=", 1)[-1])
        if name.startswith(".env") and not name.endswith(".example"):
            block(f"Access to '{tok}' is not allowed: .env files hold secrets. Look up variable names in the sub-repo's env.example.")


def main():
    data = json.load(sys.stdin)
    cmd = data.get("tool_input", {}).get("command", "")
    cwd = data.get("cwd") or os.getcwd()
    check_env(cmd)
    check_attribution(cmd, cwd)
    check_branches(cmd, cwd, data.get("session_id"))


if __name__ == "__main__":
    main()
