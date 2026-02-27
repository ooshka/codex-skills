# Planner Case Format Reference

Implementor should expect planner cases to follow this structure:

1. Frontmatter with:
- `case_id`
- `created`
2. `# CASE: <Title>`
3. `## Goal`
4. `## Why this next`
5. `## Definition of Done`
6. `## Scope` with `In` and `Out`
7. `## Proposed approach`
8. `## Steps (agent-executable)`
9. `## Risks / Tech debt / Refactor signals`
10. `## Notes / Open questions`

Source of truth for format:
- `planner/templates/CASE_TEMPLATE.md`

Interpretation guidance:
- `Definition of Done` is the acceptance contract.
- `Scope` is the boundary contract.
- `Steps` define execution order for the implementation pass.
