---
name: research
description: Run a long, read-only research or audit task across any repositories under ~/projects (e.g. "audit for tech debt", "how is X used across our repos"), reading only each repo's default branch, and write a prioritized, evidence-based report to the central reports repo (~/projects/reports). Sends a Windows toast when the report finishes. Use when the user invokes /research or asks for a background research report or audit.
hooks:
  Stop:
    - hooks:
        - type: command
          command: python3 ~/.claude/skills/research/research.py notify
---

# Research

A read-only investigation that ends in a report on disk. The user is usually doing
other work while this runs, so work autonomously: make reasonable scoping calls
yourself and record them in the report instead of asking.

Helper: `python3 ~/.claude/skills/research/research.py <cmd>` (referred to below as
`research.py`). Reports live in `$RESEARCH_REPORTS` (default `~/projects/reports`),
a local git repo, one directory per report.

## Hard rules

- **Never modify anything under `~/projects`** except the report directory and git
  metadata created by `research.py checkout`. No edits, commits, branch switches,
  stashes, or checkouts in the user's repos; they may have work in progress.
- **Read code only from the default branch** via `research.py checkout`, never from
  the user's working checkout. Record the commit of every repo you read.
- **Every finding needs evidence**: `repo:path:line` references, command output, or
  counts that someone else can reproduce. A finding without evidence is dropped.
- Report content stays local. Do not publish it to external services unless the
  user asks.

## Steps

1. **Start the report.** Pick a short slug from the question.
   ```bash
   research.py start <slug> --question "<the user's question, verbatim>"
   ```
   It prints the report dir. Everything you produce goes there.

2. **Scope.** Decide which repos under `~/projects` are relevant (skip
   `~/projects/worktrees` and `~/projects/reports`). For each one, check out its
   default branch into the session scratchpad:
   ```bash
   research.py checkout ~/projects/<repo> <scratchpad>/main
   ```
   It prints `path  ref  sha`. Read from that path only.

3. **Investigate.** Split the question into independent areas and delegate them to
   parallel read-only agents (Explore or general-purpose) or, when the user asked
   for a workflow, a Workflow with a review phase and a verify phase. Each worker
   gets: its area, the checkout paths, the evidence rule, and instructions to save
   raw notes to `<report-dir>/evidence/<area>.md`. Keep workers to about 10 unless
   the user asked for more.

4. **Verify.** Before writing, check each candidate finding against the code
   yourself or with an independent verifier that is given the claim and the
   evidence, not your conclusion. Drop what does not hold up, and say how many
   were dropped.

5. **Write `REPORT.md`.** Replace the body under the frontmatter, leaving the
   frontmatter alone:
   - **Summary**: the answer in a few sentences, plus the top 3 actions.
   - **Scope**: repos and commits read, what was deliberately excluded, and any
     scoping assumptions you made.
   - **Findings**, in priority order. For each: title, impact, effort (S/M/L),
     risk, evidence, and a recommended next step.
   - **Method and limits**: how the investigation was split, what was verified,
     and what was not checked.

6. **Finish.** This must be the last step, whether the run succeeded or failed:
   ```bash
   research.py cleanup <scratchpad>/main
   research.py finish <report-dir> --status done --summary "<one line>"
   git -C ~/projects/reports add -A && git -C ~/projects/reports commit -qm "<slug>"
   ```
   Use `--status failed` with the reason as the summary if you could not
   complete it. The Stop hook sends the toast when it sees the finished status.
   Then tell the user the report path.

## Checking on runs

`research.py list` shows every report and its status (`running`, `done`, `failed`).
