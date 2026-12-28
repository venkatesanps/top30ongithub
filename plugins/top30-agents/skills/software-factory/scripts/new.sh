#!/usr/bin/env bash
# new.sh - give one job its own copy of the repo (a git worktree) on its own branch, started
# from the latest main, with test keys only.
#
#   bash new.sh fix-cart-total        # makes ../fix-cart-total on branch fix-cart-total
#
# Settings (environment):
#   FACTORY_BASE   branch to start from (default: the remote's default branch, else main)
#
# Copies .env.test and .env.example if they exist, never .env: agents get test keys, not live
# ones. Claude Code users can run `claude --worktree NAME` instead, with a .worktreeinclude
# file that lists .env.test.
set -euo pipefail

name=${1:-}
[ -n "$name" ] || { echo "usage: new.sh JOB_NAME" >&2; exit 2; }
if [[ ! "$name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || [[ "$name" == *..* ]]; then
  echo "job name must be letters, digits, dot, dash or underscore, with no slash or '..': $name" >&2
  exit 2
fi
top=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "not inside a git repo" >&2; exit 2; }
cd "$top"
dest="$(dirname "$top")/$name"

if git rev-parse -q --verify "refs/heads/$name" >/dev/null; then
  echo "a job named $name already exists. Pick another name, or remove the old one:" >&2
  echo "  git worktree remove ../$name && git branch -D $name" >&2
  exit 1
fi
[ -e "$dest" ] && { echo "$dest already exists; pick another name" >&2; exit 1; }

branch=${FACTORY_BASE:-}
if git remote get-url origin >/dev/null 2>&1; then
  git fetch -q origin || echo "warning: couldn't fetch origin; using what's already here" >&2
  if [ -z "$branch" ]; then
    branch=$(git symbolic-ref -q --short refs/remotes/origin/HEAD 2>/dev/null | sed 's#^origin/##' || true)
  fi
fi
branch=${branch:-main}
if git rev-parse -q --verify "refs/remotes/origin/$branch" >/dev/null; then
  start="origin/$branch"
elif git rev-parse -q --verify "refs/heads/$branch" >/dev/null; then
  start=$branch
  echo "warning: no origin/$branch; starting from your local $branch, which may be behind" >&2
else
  echo "can't find a branch named $branch to start from (set FACTORY_BASE)" >&2
  exit 2
fi

git worktree add -q --no-track -b "$name" "$dest" "$start"
copied=""
for f in .env.test .env.example; do
  if [ -f "$f" ]; then cp "$f" "$dest/$f"; copied="$copied $f"; fi
done
[ -f .env ] && echo "not copied: .env (agents get test keys only; put them in .env.test)"
[ -n "$copied" ] && echo "copied:$copied"
echo "station ready: $dest (branch $name from $start @ $(git rev-parse --short "$start"))"
