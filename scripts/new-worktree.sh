#!/usr/bin/env bash
# Usage: scripts/new-worktree.sh <repo> <branch> [base]
#        scripts/new-worktree.sh --repair <worktree-path>
#        scripts/new-worktree.sh --remove <worktree-path>
# Creates worktrees/<repo>-<branch> and symlinks node_modules and local .env files from the main checkout.
# --repair replaces an existing worktree's real node_modules dirs with those symlinks and adds missing .env links.
# --remove removes the worktree and its symlinks (git refuses if it has uncommitted changes).
set -euo pipefail

root=$(pwd)  # worktrees/ lands under the dir you run from (wrapper root)

if [ "${1:-}" = "--repair" ] || [ "${1:-}" = "--remove" ]; then
  dest=$(cd "${2:?usage: $0 $1 <worktree-path>}" && pwd -P)
  src=$(cd "$(dirname "$(git -C "$dest" rev-parse --path-format=absolute --git-common-dir)")" && pwd -P)
  { [ "$src" != "$dest" ] && [ "$(git -C "$dest" rev-parse --show-toplevel)" = "$dest" ]; } ||
    { echo "not a linked worktree root: $dest" >&2; exit 1; }
  if [ "$1" = "--remove" ]; then
    # Links are excluded (below), so git treats the worktree as clean; it doesn't follow them.
    exclude="$(git -C "$src" rev-parse --path-format=absolute --git-common-dir)/info/exclude"
    grep -qx '.env\*' "$exclude" 2>/dev/null || echo '.env*' >> "$exclude"
    git -C "$src" worktree remove "$dest"
    echo "removed $dest"
    exit 0
  fi
else
  repo=${1:?usage: $0 <repo> <branch> [base]}
  branch=${2:?usage: $0 <repo> <branch> [base]}
  base=${3:-HEAD}
  src="$root/$repo"
  dest="$root/worktrees/$repo-${branch//\//-}"

  [ -d "$src/.git" ] || { echo "not a repo: $src" >&2; exit 1; }

  if git -C "$src" show-ref --verify --quiet "refs/heads/$branch"; then
    git -C "$src" worktree add "$dest" "$branch"
  else
    git -C "$src" worktree add -b "$branch" "$dest" "$base"
  fi
fi

# .gitignore's `node_modules/` only matches dirs, not symlinks.
exclude="$(git -C "$src" rev-parse --path-format=absolute --git-common-dir)/info/exclude"
mkdir -p "$(dirname "$exclude")"
grep -qx 'node_modules' "$exclude" 2>/dev/null || echo 'node_modules' >> "$exclude"
grep -qx '.env\*' "$exclude" 2>/dev/null || echo '.env*' >> "$exclude"

# Shared with the main checkout: installs in either place affect both.
(cd "$src" && find . -maxdepth 3 -type d -name node_modules -not -path '*/node_modules/*' -prune) |
  while read -r nm; do
    target="$dest/${nm#./}"
    [ -d "$dest/$(dirname "$nm")" ] || continue
    [ -d "$target" ] && [ ! -L "$target" ] && rm -rf "$target"
    ln -sfn "$src/${nm#./}" "$target" && echo "linked $nm"
  done

# Untracked env files (tracked ones like .env.example already exist in the worktree and are kept).
(cd "$src" && find . -maxdepth 3 -name node_modules -prune -o -type f -name '.env*' -print) |
  while read -r env; do
    target="$dest/${env#./}"
    [ -d "$(dirname "$target")" ] || continue
    [ -e "$target" ] && [ ! -L "$target" ] && continue
    ln -sfn "$src/${env#./}" "$target" && echo "linked $env"
  done

echo "$dest"
