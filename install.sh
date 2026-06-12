#!/usr/bin/env bash
#
# install.sh — wire this repo's skills into the Codex and/or Claude skill dirs
# via per-skill symlinks.
#
#   shared/*  -> linked into BOTH ~/.codex/skills and ~/.claude/skills
#   codex/*   -> linked into ~/.codex/skills only
#   claude/*  -> linked into ~/.claude/skills only
#
# Idempotent: re-running re-points the repo's own symlinks but never touches a
# real (non-symlink) directory already present in a target — those are reported
# and skipped, so unrelated, hand-installed skills are left alone.
#
# Env overrides:
#   CODEX_HOME   (default: ~/.codex)
#   CLAUDE_HOME  (default: ~/.claude)
#   DRY_RUN=1    print what would happen without changing anything

set -euo pipefail

# Resolve the repo root as the dir containing this script, following symlinks.
SOURCE="${BASH_SOURCE[0]}"
while [ -h "$SOURCE" ]; do
  DIR="$(cd -P "$(dirname "$SOURCE")" && pwd)"
  SOURCE="$(readlink "$SOURCE")"
  [[ "$SOURCE" != /* ]] && SOURCE="$DIR/$SOURCE"
done
REPO_ROOT="$(cd -P "$(dirname "$SOURCE")" && pwd)"

CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
CLAUDE_HOME="${CLAUDE_HOME:-$HOME/.claude}"
DRY_RUN="${DRY_RUN:-}"

link_one() {
  # $1 = source skill dir (absolute), $2 = target skills dir
  local src="$1" target_dir="$2"
  local name link
  name="$(basename "$src")"
  link="$target_dir/$name"

  if [ -e "$link" ] && [ ! -L "$link" ]; then
    echo "  SKIP  $link — exists and is not a symlink (left untouched)"
    return
  fi

  if [ -n "$DRY_RUN" ]; then
    echo "  LINK  $link -> $src  (dry-run)"
    return
  fi

  mkdir -p "$target_dir"
  ln -sfn "$src" "$link"
  echo "  LINK  $link -> $src"
}

link_tier() {
  # $1 = tier subdir under repo, $2.. = target skills dirs
  local tier="$1"; shift
  local tier_dir="$REPO_ROOT/$tier"
  [ -d "$tier_dir" ] || return 0

  local skill
  for skill in "$tier_dir"/*/; do
    [ -d "$skill" ] || continue
    skill="${skill%/}"
    local t
    for t in "$@"; do
      link_one "$skill" "$t"
    done
  done
}

echo "Repo:        $REPO_ROOT"
echo "Codex skills:  $CODEX_HOME/skills"
echo "Claude skills: $CLAUDE_HOME/skills"
[ -n "$DRY_RUN" ] && echo "(dry-run: no changes will be made)"
echo

echo "shared/ -> both:"
link_tier shared "$CODEX_HOME/skills" "$CLAUDE_HOME/skills"

echo "codex/ -> codex only:"
link_tier codex "$CODEX_HOME/skills"

echo "claude/ -> claude only:"
link_tier claude "$CLAUDE_HOME/skills"

echo
echo "Done."
