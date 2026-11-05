---
name: pr-triage
description: Merge the user's and the agent's PR review notes into pr_review/triage.md grouped by category, and on later runs update that file in place by answering the user's `?` questions and folding in new review comments without touching the user's lines. Use only when the user explicitly invokes /pr-triage or asks for the pr-triage skill by name.
---

# PR triage

`pr_review/triage.md` is the working document where the user and the agent
discuss review comments and decide which ones go to the PR author. Once it
exists it is the source of truth; the raw review files are inputs only.

## Inputs

Every `pr_review/*.md` except `triage.md` and `outgoing.md`:

- `dev_review.md`: the user's comments. They carry no category or severity.
- `agent_review.md`: the agent's comments, with category and severity.

Read the code each comment points at whenever that is needed to judge it.

## Creating triage.md (file absent)

1. Group comments that point at the same issue (overlapping or adjacent ranges
   about the same concern) into one entry. Keep unrelated comments on the same
   lines as separate entries.
2. Assign each entry a category and severity (see the format below), judging the
   user's comments the same way as the agent's.
3. Write the file: preamble `# Triage`, then one `# <Category>` section per
   category in the order Correctness, Design, Tests, Readability, Nits, omitting
   empty sections. Within a section order entries by severity, then path and
   line.

## Updating triage.md (file present)

The user edits this file by hand. The rules below protect their edits.

- **Never** change, move, reorder or delete a line you did not write. Lines you
  wrote are exactly: the `**Dev:**`, `**Agent:**` and `**Assessment:**` blocks,
  and `> **Agent:**` answer lines. Everything else in an entry belongs to the
  user, including `!` and `?` lines and free text.
- **Questions:** a line starting with `? ` is a question for you. If the lines
  directly below it are not already a `> **Agent:**` answer, insert your answer
  there as one or more `> **Agent:** ...` lines. If you change your view because
  of a question, also update that entry's `**Assessment:**`.
- **User notes:** free text from the user is context. Take it into account in
  answers and assessments, but leave it in place.
- **New comments:** raw comments whose `review-id` is not listed in any entry's
  `from` field are new. Merge each into a matching entry (append to `from` and to
  the `**Dev:**`/`**Agent:**` block) or add a new entry in the right section.
- Do not re-categorise or reorder existing entries unless the user asks.
- Leave header lines and `sha`/`snippet`/`status` fields alone; `/pr-drift`
  maintains them.

Finish by listing the questions answered and the entries added, one line each.

## Markers (for reference)

- `! <optional note>`: the user wants this entry sent to the PR author; the note
  holds tweaks for the outgoing wording. Used by `/pr-draft`.
- `? <question>`: a question for the agent.
- No marker: the entry stays internal.

## Entry format

```markdown
## <repo-relative path>:<line>            (or <path>:<start>-<end>)
<!-- review-id: <id> sha: <short sha> severity: <severity> from: <source ids> snippet: <anchor text> -->

**Dev:** <the user's original comment, verbatim; omit the block if none>

**Agent:** <the agent's original comment, verbatim; omit the block if none>

**Assessment:** <your view: is it valid, how important, what should be done>
```

- Header range: the union of the merged comments' ranges.
- `review-id`: 6 random lowercase hex characters, unique within the file.
- `sha`, `snippet`: take them from the earliest-anchored merged comment.
  `snippet` must be the last field on the line.
- `severity`: one of `blocker`, `major`, `minor`, `nit`.
- `from`: comma-separated `review-id`s of the merged raw comments.
- Never use `## ` headings inside a body; multi-line originals stay inside their
  `**Dev:**`/`**Agent:**` block.
