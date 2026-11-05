---
name: pr-review
description: Review the current branch's changes as an independent reviewer and write the findings to pr_review/agent_review.md in the review-entry format used by the user's Neovim review tooling. Use only when the user explicitly invokes /pr-review or asks for the pr-review skill by name.
---

# PR review

Write an independent code review of the current branch to
`pr_review/agent_review.md` for the user (see Voice below). The user writes
their own review separately and compares the two later, so the review must
stand on its own and the chat must not reveal its contents.

## Workflow

1. **Find the change set.**
   - Base: the ref the user names, otherwise `git rev-parse --abbrev-ref origin/HEAD`,
     falling back to `main`.
   - Diff: `git diff <base>...HEAD -- . ':(exclude)pr_review'`. The `pr_review/`
     directory holds review notes, never code under review.
   - Record `git rev-parse --short HEAD` for the entries' `sha` field.
   - If the working tree has uncommitted changes, review the committed branch only
     and mention that in the file's preamble.
2. **Stay independent.** Do not open any file in `pr_review/` other than the one
   you are writing.
3. **Check for an existing review.** If `pr_review/agent_review.md` exists, ask
   the user whether to replace it before writing anything.
4. **Review.** Read the diff and as much surrounding code as needed to judge it
   (callers, tests, related modules). Look for:
   - correctness: logic errors, edge cases, error handling, resource handling,
     concurrency, security;
   - design: misplaced responsibilities, leaky abstractions, duplication,
     surprising APIs;
   - tests: missing or weak coverage of the changed behaviour;
   - readability: naming, structure, comments that mislead.

   Prefer a few well-argued findings over many shallow ones. Report style
   preferences only when they hurt readability or break a pattern the codebase
   follows elsewhere.
5. **Write the file** in the format below, one entry per finding, ordered by
   path then line. Preamble:

   ```markdown
   # Agent review

   Base: `<base>` · Head: `<short sha>`
   ```

6. **Finish** with one line: the review is complete and written to
   `pr_review/agent_review.md`. Do not summarise, count or hint at the findings,
   even if asked in the same turn; the user reads the file after finishing their
   own review.

## Entry format

```markdown
## <repo-relative path>:<line>            (or <path>:<start>-<end>)
<!-- review-id: <id> sha: <short sha> severity: <severity> snippet: <anchor text> -->

<comment body in markdown>
```

- Anchor to line numbers in the file as it exists at HEAD (the new side of the
  diff). For removed code, anchor to the nearest surviving line and say what was
  removed.
- `review-id`: 6 random lowercase hex characters, unique within the file.
- `severity`: one of `blocker`, `major`, `minor`, `nit`.
- `snippet`: the first non-blank line of the anchored range, whitespace-trimmed,
  cut to 80 characters, with any `--` replaced by `- -`. It must be the last
  field on the line.
- Body: what the problem is, why it matters, and a concrete suggestion. Use
  further `path:line` references inline where helpful; never use `## ` headings
  inside a body, and never start a line with `A: `, `D: ` or `! ` (those mark
  the discussion that follows in `/pr-discuss`).
- Hard-wrap every line at 80 characters. Never wrap `#` headings or
  `<!-- ... -->` lines; tools parse those as single lines.

## Voice

The reader is the user, a senior engineer reviewing this PR alongside you, not
the PR author. Write the way two senior engineers talk while working through a
review together:

- Be direct and candid, including about uncertainty: "not sure this matters
  if X is always sorted, worth checking", "I think this is fine but ...".
- Share reasoning and evidence (what you traced, which callers you checked)
  so the user can verify or disagree quickly.
- Skip politeness padding, softening and praise; nothing here is sent to the
  author as written. `/pr-draft` produces author-facing wording later.
- Say what you would push back on, and what you would let slide.
