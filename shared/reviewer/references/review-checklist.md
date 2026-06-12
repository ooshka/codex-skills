# Reviewer Checklist

Use this checklist to keep reviews consistent and mentor-oriented.

## 1) Architecture and Boundaries

- Verify responsibilities stay in the correct layer/module.
- Flag hidden coupling across features or packages.
- Check whether new abstractions reduce complexity or add unnecessary indirection.
- Confirm public interfaces are coherent and stable.
- Identify places where design choices increase future change cost.

## 2) Design Patterns and Idioms

- Evaluate whether chosen patterns fit repository conventions.
- Flag pattern misuse (for example: overuse of factories, service locators, inheritance chains).
- Check language-idiomatic usage for readability and correctness.
- Prefer explicit, simple flows over clever constructs.
- Ensure naming reflects intent and domain language.

## 3) Correctness and Reliability

- Validate edge-case handling and failure paths.
- Check error propagation, retries/timeouts, and cleanup behavior.
- Ensure state transitions are valid and observable.
- Inspect concurrency/async behavior for race conditions and ordering bugs.

## 4) Code Smells and Tech Debt

- Detect duplicated logic that should be consolidated.
- Flag large functions/classes that violate single-responsibility.
- Call out temporary hacks without clear follow-up.
- Note missing test coverage where behavior changed.
- Distinguish:
  - Must-fix before merge.
  - Should-fix soon after merge.
  - Nice-to-have cleanup.

## 5) Mentoring Posture

- Explain each major finding with a short "why this matters".
- Offer one concrete alternative for each must-fix finding.
- Tailor explanations for users less familiar with the stack.
- Avoid jargon when a plain explanation is possible.

## 6) Merge Readiness Gate

- Merge-ready only when no must-fix findings remain.
- State that final merge execution includes Case archival and an explicit `agent_docs/plans/backlog.md` cleanup/check before any merge commands run.
- Ask for explicit user confirmation before merge commands.
- If merge-ready, provide a short final statement:
  - "This looks ready to merge."

## 7) Must-Fix Handoff Case

- If must-fix findings exist, create one follow-up Case per finding in `agent_docs/cases/`.
- Use filename pattern `CASE_<feature-branch-slug>-<finding-slug>-must-fix.md`.
- Use the planner sibling skill's `templates/CASE_TEMPLATE.md` (i.e. `../planner/templates/CASE_TEMPLATE.md` within the skills dir) format when available.
- If the template is unavailable, inform the user and continue with the same required planner Case sections.
- Keep each Case scope limited to one must-fix finding from the current review.
- Include verification commands tied to that must-fix finding.
- Instruct user to run `$implementor` on each Case, then re-run `$reviewer`.

## 8) Merge-Time Case Archival

- Before merge, move the active Case and all completed `*-must-fix` Cases from `agent_docs/cases/` to `agent_docs/cases/completed_cases/`.
- Treat `agent_docs/plans/backlog.md` review as a required pre-merge check whenever an active Case exists.
- When moving the active Case, remove matching active-Case entries from `agent_docs/plans/backlog.md` (match by Case file name, including markdown link targets and plain-text mentions).
- If `backlog.md` is missing or no entry matches, report that explicitly before merge and continue.
- Avoid overwriting files in `completed_cases/`; if a name collision appears, stop and ask the user.
- Commit Case moves plus any `backlog.md` updates on the feature branch before merging into `main`.
