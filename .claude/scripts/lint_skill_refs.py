#!/usr/bin/env python3
"""Fail when skills/docs reference a path or /skill that doesn't exist. Usage: lint_skill_refs.py [repo_root]"""
import os
import re
import subprocess
import sys

BRANCHES = {"main", "master", "staging", "develop", "development"}
# Built-in Claude Code commands and plugin skills referenced by name.
EXTERNAL = {
    "security-review", "simplify", "init", "review", "loop", "schedule", "compact", "clear",
    "config", "permissions", "hooks", "doctor", "mcp", "agents", "plugin", "commit",
}
# Slash words that are API endpoints in these docs, not skills.
NOT_SKILLS = {"health"}
IGNORE = "<!-- lint-ignore -->"
LINK = re.compile(r"\]\(([^)\s]+)\)")
CODE = re.compile(r"`([^`\n]+)`")
URL = re.compile(r"\w+://\S+")
SLASH = re.compile(r"(?:^|(?<=[\s(\"']))/([a-z][a-z0-9-]*)(?![\w/.-])")
PLACEHOLDER = re.compile(r"[<>{}*$]|\.\.\.|XXXX")
FENCE = re.compile(r"^\s*(```|~~~)")


def subrepos(root):
    """Sub-repo dirs listed under the '# Sub-repos' header in .gitignore."""
    names, on = set(), False
    try:
        with open(os.path.join(root, ".gitignore"), encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line.startswith("# Sub-repos"):
                    on = True
                elif on and line.endswith("/"):
                    names.add(line.rstrip("/"))
                elif on:
                    break
    except FileNotFoundError:
        pass
    return names


def tracked(root):
    out = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True, check=True).stdout
    return out.splitlines()


def scanned(files):
    for f in files:
        if f.endswith(".md") and (
            f.startswith((".claude/skills/", ".claude/commands/", "docs/")) or "/" not in f
        ):
            yield f


def skill_names(files):
    names = set(EXTERNAL)
    for f in files:
        parts = f.split("/")
        if f.startswith(".claude/skills/") and parts[-1] == "SKILL.md":
            names.add(parts[2])
        elif f.startswith(".claude/commands/") and f.endswith(".md"):
            names.add(parts[-1][:-3])
    return names


def check_path(root, rel, top_dirs, subs):
    """Return an error string, or None if the path is fine or can't be checked here."""
    if PLACEHOLDER.search(rel):
        return None
    first, _, rest = rel.partition("/")
    if first == os.path.basename(root):
        return check_path(root, rest, top_dirs, subs) if rest else None
    if first in subs:
        if not os.path.isdir(os.path.join(root, first)) or rest in BRANCHES or rest.startswith(".env"):
            return None  # not cloned (CI), a branch name, or a local-only env file
    elif first in top_dirs:
        pass
    else:
        return None
    return None if os.path.exists(os.path.join(root, rel.rstrip("/"))) else f"missing path '{rel}'"


def lint(root):
    files = tracked(root)
    names = skill_names(files)
    subs = subrepos(root)
    # .github/ paths in these docs usually mean a sub-repo's workflows, so they aren't checkable here.
    top_dirs = {f.split("/")[0] for f in files if "/" in f} - {".github"}
    errors = []
    for f in scanned(files):
        in_fence = False
        with open(os.path.join(root, f), encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                if FENCE.match(line):
                    in_fence = not in_fence
                    continue
                if IGNORE in line:
                    continue
                where = f"{f}:{n}"
                if in_fence:
                    # Code blocks are examples; only lines invoking a skill are checked.
                    cmd = re.match(r"\s*/([a-z][a-z0-9-]*)(?:\s|$)", line)
                    if cmd and cmd.group(1) not in names:
                        errors.append(f"{where}: unknown skill '/{cmd.group(1)}'")
                    continue
                for target in LINK.findall(line):
                    target = target.split("#")[0]
                    if not target or URL.match(target) or target.startswith("mailto:") or PLACEHOLDER.search(target):
                        continue
                    target = re.sub(r":\d+$", "", target)
                    abs_t = os.path.normpath(os.path.join(root, os.path.dirname(f), target))
                    rel = os.path.relpath(abs_t, root)
                    err = check_path(root, rel, top_dirs, subs) if not rel.startswith("..") else None
                    if err is None and rel.split("/")[0] not in subs and not os.path.exists(abs_t):
                        err = f"broken link '{target}'"
                    if err:
                        errors.append(f"{where}: {err}")
                for span in CODE.findall(line):
                    cmd = re.match(r"/([a-z][a-z0-9-]*)(?:\s|$)", span)
                    if cmd and cmd.group(1) not in names | NOT_SKILLS:
                        errors.append(f"{where}: unknown skill '/{cmd.group(1)}'")
                    if re.fullmatch(r"[\w.-]+/[^\s]*", span):
                        err = check_path(root, span, top_dirs, subs)
                        if err:
                            errors.append(f"{where}: {err}")
                text = URL.sub("", LINK.sub("]()", CODE.sub("``", line)))
                for name in SLASH.findall(text):
                    if name not in names:
                        errors.append(f"{where}: unknown skill '/{name}'")
    return errors


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    errors = lint(root)
    for e in errors:
        print(e)
    if errors:
        print(f"\n{len(errors)} broken reference(s)", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
