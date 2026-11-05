---
name: pr-draft
description: End the PR review discussion by turning every entry the user marked with `!` in pr_review/dev_review.md and pr_review/agent_review.md into polished, author-facing PR comments in pr_review/outgoing.md, applying the user's notes. Use only when the user explicitly invokes /pr-draft or asks for the pr-draft skill by name.
---

# PR draft

Produce `pr_review/outgoing.md`: the comments the user will post on the PR.

## Selecting entries

Read `pr_review/dev_review.md` and `pr_review/agent_review.md`. An entry is
selected when its body has a line that is exactly `!` or starts with `! `. Text
after the `!` is the user's instruction for that comment (tone, emphasis, what
to drop or add).

- **Merging:** selected entries about the same issue (a reply noting
  `Same issue as <file> <review-id>`, or overlapping ranges about the same
  concern) become one outgoing comment.
- **Orphaned:** skip entries marked `status: orphaned` and list them at the
  end so the user can re-anchor them with `/pr-drift`.

## Writing a comment

Use the original comment, the full `A:`/`D:` discussion below it, the user's `!`
note, and the code itself. Where the discussion changed the conclusion, the
conclusion wins over the original comment.

- Write as the user, a colleague talking to the PR author: first person, direct,
  friendly, no hedging filler.
- Say what the issue is, why it matters, and what you suggest. Keep it short;
  one paragraph plus an optional code suggestion is typical.
- Phrase genuine uncertainty as a question.
- Prefix minor style points with `nit:`.
- Never mention the review process, the agent, AI, severities or the
  discussion.
- The `!` note overrides these defaults.

## Output format

```markdown
# Outgoing

## <repo-relative path>:<line>            (or <path>:<start>-<end>)
<!-- review-id: <id> sha: <sha> from: <source>/<review-id>,... snippet: <snippet> -->

<comment exactly as it should be posted>
```

- Copy the header, `sha` and `snippet` from the source entry (for merged
  entries, the earliest-anchored one); `snippet` is the last field.
- `review-id`: 6 random lowercase hex characters, unique within the file.
- `from`: the source entries, e.g. `dev_review/1a2b3c,agent_review/4d5e6f`.
- Order entries by path, then line.
- Hard-wrap lines at 80 characters. Never wrap `#` headings or `<!-- ... -->`
  lines.

## Re-running

If `outgoing.md` exists, the user may have edited it. Keep existing entries
unchanged, add entries for newly marked source entries (match on `from`), and
list (but do not delete) outgoing entries whose sources are no longer marked.
Rewrite an existing entry only when the user asks.

Finish with the number of comments written and any skipped or stale entries.
