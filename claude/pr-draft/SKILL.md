---
name: pr-draft
description: Turn the triage entries the user marked with `!` in pr_review/triage.md into polished, author-facing PR comments in pr_review/outgoing.md, applying the user's notes. Use only when the user explicitly invokes /pr-draft or asks for the pr-draft skill by name.
---

# PR draft

Produce `pr_review/outgoing.md`: the comments the user will post on the PR, one
entry per triage entry marked for sending.

## Selecting entries

An entry in `pr_review/triage.md` is selected when its body has a line that is
exactly `!` or starts with `! `. Text after the `!` is the user's instruction for
that comment (tone, emphasis, what to drop or add). Skip entries marked
`status: orphaned` and list them at the end so the user can re-anchor them with
`/pr-drift`.

## Writing a comment

Use the entry's `**Dev:**`, `**Agent:**` and `**Assessment:**` blocks, the
discussion below them, the user's `!` note, and the code itself.

- Write as the user, a colleague talking to the PR author: first person, direct,
  friendly, no hedging filler.
- Say what the issue is, why it matters, and what you suggest. Keep it short;
  one paragraph plus an optional code suggestion is typical.
- Phrase genuine uncertainty as a question.
- Prefix minor style points with `nit:`.
- Never mention the triage process, the agent, AI, severities, categories or
  internal discussion.
- The `!` note overrides these defaults.

## Output format

```markdown
# Outgoing

## <repo-relative path>:<line>            (or <path>:<start>-<end>)
<!-- review-id: <triage entry id> sha: <sha> snippet: <snippet> -->

<comment exactly as it should be posted>
```

Copy the header and the `sha`/`snippet` values from the triage entry, and use the
triage entry's `review-id` so outgoing entries can be matched back to triage.
Order entries by path, then line.

## Re-running

If `outgoing.md` exists, the user may have edited it. Keep existing entries
unchanged, add entries for newly marked triage items, and list (but do not
delete) outgoing entries whose triage entry is no longer marked. Rewrite an
existing entry only when the user asks.

Finish with the number of comments written and any skipped or stale entries.
