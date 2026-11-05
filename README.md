# codex-skills

A single source-of-truth repo for agent skills, shared across **Codex CLI**
(`~/.codex/skills/`) and **Claude Code** (`~/.claude/skills/`).

Both harnesses discover a skill the same way: a directory containing a `SKILL.md`
with `name`/`description` frontmatter, placed under `<home>/skills/<name>/`. Both
follow symlinks, so this repo holds the real files and `install.sh` symlinks each
skill into the appropriate harness home(s).

## Layout

Skills are partitioned by audience — the folder a skill lives in *is* its routing
decision.

```
shared/   skills linked into BOTH ~/.codex/skills and ~/.claude/skills
codex/    skills linked into ~/.codex/skills only
claude/   skills linked into ~/.claude/skills only
```

Current skills:

- `claude/worktree` — Claude-only; depends on Claude's OS sandbox and writes
  `.claude/settings.local.json`, so it has no Codex equivalent.
- `claude/pr-review`, `claude/pr-discuss`, `claude/pr-drift`, `claude/pr-draft`
  — PR review workflow over `pr_review/*.md` files: independent agent review,
  `A:`/`D:` discussion inside the user's and agent's review files, line
  re-anchoring, and drafting author-facing comments from `!`-marked entries. The file format matches the review tooling in the
  user's Neovim config (`lua/user/review.lua`).

## Install

```sh
./install.sh
```

This creates per-skill symlinks into the harness skill dirs. It is **idempotent**
and safe to re-run: it only manages its own symlinks, and if a target name already
exists as a *real* directory (e.g. a hand-installed skill), it reports and skips it
rather than clobbering.

Env overrides:

- `CODEX_HOME` (default `~/.codex`)
- `CLAUDE_HOME` (default `~/.claude`)
- `DRY_RUN=1` — print intended links without making changes

```sh
DRY_RUN=1 ./install.sh        # preview
CODEX_HOME=/custom ./install.sh
```

## Adding a skill

1. Create `<tier>/<name>/SKILL.md` with `name` + `description` frontmatter, where
   `<tier>` is `shared`, `codex`, or `claude`.
2. Add optional `scripts/`, `references/`, `templates/`, `assets/`. The
   Codex-specific `agents/openai.yaml` (display name, invocation policy) is
   additive — Claude ignores it.
3. Run `./install.sh`.

Re-scope a skill later with `git mv shared/foo claude/foo` (then re-run the
installer; remove the stale symlink from the home it left).

### Rule for `shared/` skills: reference siblings relatively

A shared skill must not assume a harness-specific path (e.g. `$CODEX_HOME`,
`~/.claude`). Because the installer places every skill as a sibling under
`<home>/skills/`, a shared skill reaches another skill's files with a
sibling-relative path:

```
../planner/templates/CASE_TEMPLATE.md
```

This resolves identically under Codex and Claude regardless of which home it's
installed into.
