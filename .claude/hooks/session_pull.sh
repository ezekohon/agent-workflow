#!/usr/bin/env bash
# SessionStart: fast-forward the wrapper to origin/main so skills/scripts are current.
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
export GIT_TERMINAL_PROMPT=0
git fetch -q origin main 2>/dev/null || exit 0
n=$(git rev-list --count HEAD..origin/main 2>/dev/null)
[ "${n:-0}" -gt 0 ] || exit 0

emit() { printf '{"systemMessage":"%s","hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}' "$1" "$2"; }

# git refuses the ff on its own if it would overwrite local changes.
if [ "$(git branch --show-current)" = main ] && git merge -q --ff-only origin/main >/dev/null 2>&1; then
  emit "agent-workflow: pulled $n commit(s) from origin/main." \
    "The agent-workflow checkout was fast-forwarded $n commit(s) to origin/main at session start; skills and scripts are current."
else
  emit "agent-workflow is $n commit(s) behind origin/main and could not fast-forward. Run git pull." \
    "The agent-workflow checkout is $n commit(s) behind origin/main and the auto fast-forward failed (not on main, diverged, or local changes conflict). Skills and scripts/ may be stale. Start your first reply by telling the user to run git pull."
fi
exit 0
