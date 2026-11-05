---
name: pr-drift
description: Re-anchor the line references in every pr_review/*.md review file after the code has changed (new commits, rebase), using each entry's snippet and sha, and mark entries whose code is gone as orphaned. Use only when the user explicitly invokes /pr-drift or asks for the pr-drift skill by name.
---

# PR drift

Review entries point at `path:line` ranges. When the branch changes, those
numbers go stale. This skill updates them in every `pr_review/*.md` file
(`dev_review.md`, `agent_review.md`, `triage.md`, `outgoing.md`).

## Entry format

```markdown
## <repo-relative path>:<line>            (or <path>:<start>-<end>)
<!-- review-id: <id> sha: <short sha> ... snippet: <anchor text> -->
```

`sha` is the commit the range was last verified against. `snippet` is the
first non-blank line of the range, whitespace-trimmed, cut to 80 characters,
with `--` written as `- -`; it is always the last field. Other fields may appear
between them and must be preserved.

## What may change

Only an entry's `## ` header line and the `sha`, `status` and `snippet` fields of
its metadata line. Never touch any other line, field or ordering.

## Procedure for each entry

1. **Still valid?** If the file at `path` exists and the first non-blank line of
   the range matches `snippet` (compare with the same normalisation), the entry
   is current. Set `sha` to the current short HEAD and stop.
2. **Renamed file?** If `path` no longer exists, check
   `git diff -M --name-status <sha> HEAD` (if `sha` is reachable:
   `git cat-file -e <sha>^{commit}`) or `git log --follow` for a rename and
   continue with the new path.
3. **Find the snippet.** Search the file for lines matching `snippet`. With one
   match, move the range there, keeping its length. With several, choose the one
   nearest the old start line, using the diff from `sha` (when reachable) to
   predict where the old line went.
4. **No snippet match, sha reachable:** map the old start line through
   `git diff <sha> HEAD -- <path>` hunks. Accept the mapped line only if that
   code survived (it is context, not a removed line) and the surrounding code
   still matches the entry's concern.
5. **Missing snippet field:** recover it from `git show <sha>:<path>` at the old
   range when possible, otherwise from the current file at the old range, then
   apply step 1.
6. **Cannot place it:** leave the header unchanged and add `status: orphaned`
   before `snippet`. If an orphaned entry is placed again later, remove its
   `status: orphaned` field.

When an entry moves, update the header, set `sha` to the current short HEAD and
refresh `snippet` from the new range.

## Finish

Report a short table per file: moved (old → new), orphaned, and unchanged count.
Call out orphaned entries explicitly so the user can decide what to do with them.
