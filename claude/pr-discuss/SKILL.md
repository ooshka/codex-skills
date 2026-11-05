---
name: pr-discuss
description: Continue the PR review discussion inside pr_review/dev_review.md and pr_review/agent_review.md by replying with `A:` lines to the user's comments and to the user's `D:` replies. Use only when the user explicitly invokes /pr-discuss or asks for the pr-discuss skill by name.
---

# PR discuss

The user and the agent review a PR separately, then discuss each comment where
it was written:

- `pr_review/dev_review.md`: the user's comments.
- `pr_review/agent_review.md`: the agent's comments (from `/pr-review`).

Each run is one turn of call and response: reply wherever the user is waiting
on you, then stop. `/pr-draft` ends the discussion.

## Entry format

```markdown
## <repo-relative path>:<line>            (or <path>:<start>-<end>)
<!-- review-id: <id> sha: <short sha> ... snippet: <anchor text> -->

<original comment>

A: agent reply
D: developer reply
! optional note: the user wants this sent to the PR author
```

- `A: ` lines are yours, `D: ` lines are the user's. A reply that spans several
  lines continues on lines indented by three spaces.
- A line that is `!` or starts with `! ` marks the entry for `/pr-draft`; the
  text after it is the user's note on the outgoing wording. It is not addressed
  to you, but take it into account.

## Who is waiting on you

Take the turns in an entry as: the original comment (the user's in
`dev_review.md`, yours in `agent_review.md`), then each `A:`/`D:` reply in
order. Reply when the last turn is the user's:

- in `dev_review.md`, an entry with no `A:` reply yet, or whose last reply is
  `D:`;
- in `agent_review.md`, an entry whose last reply is `D:`.

Leave every other entry alone, including entries with a `!` whose last turn is
yours.

## Replying

- Read the code the entry points at, and any other code needed, before
  replying. Agree, push back, or answer; do not just restate the comment.
- Write as a senior engineer talking to another: direct, candid about
  uncertainty, with the reasoning and evidence (callers checked, paths traced)
  that lets the user verify you quickly. No politeness padding.
- Append your reply as the entry's last discussion line(s). If the entry ends
  with `!` lines, insert the reply above them.
- **Overlaps:** when an entry covers the same issue as an entry in the other
  file, say so in your first reply to it (`A: Same issue as agent_review
  <review-id>.`) so the discussion can continue in one place and `/pr-draft`
  can merge them.

## What you may change

Only add `A:` lines. Never edit, move, re-wrap or delete any existing line,
including your own earlier replies, and never touch headers or metadata
(`/pr-drift` owns those).

Hard-wrap every line you write at 80 characters; continuation lines of a reply
are indented by three spaces. Never wrap `#` headings or `<!-- ... -->` lines;
tools parse those as single lines.

## Finish

List the entries you replied to, one line each (`file path:line`), and nothing
else.
