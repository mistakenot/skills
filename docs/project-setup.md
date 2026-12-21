---
hash: "0a3eed9e"
read_when: "designing or extending the project-setup skill, or adding/editing a pattern or template for new-repo setup"
summary: "Design record for the project-setup skill: new repos are set up from high-level templates composed of reusable patterns (by id, with optional Depends on and Invariants), agreed with the user in SETUP.md, implemented with invariants enforced by the repo itself, then the skill is removed. Content lives in src/project-setup/refs/."
title: "Project setup skill — design"
---

# Project setup skill — design

Named `project-setup` rather than `init`, because `/init` is already a Claude Code command.

The patterns and templates themselves live in `src/project-setup/refs/` (`patterns.md`, `templates.md`) and are the source of truth. Edit them there and run `make compile`.

## Design

- A **pattern** is a composable building block, referenceable by id, with optional `Depends on`, descriptive bullets, and `Invariants`. Composition over inheritance.
- A **template** is a coarse end-to-end stack: an ordered list of pattern ids plus template-level `{{ }}` decisions.
- `{{ SOME_CONTENT }}` marks a decision the user must make, or a value captured earlier.
- Patterns and templates stay deliberately high level: principles and outcomes, never exact tools or commands, which drift. Ten runs may differ in detail; they must satisfy the same principles. Concrete choices are made per project and written into SETUP.md.
- **Invariants are enforced by the target repo**, not by SETUP.md: the implementing agent turns each into a mechanical guardrail where possible (lint, dependency rule, hook, CI, IAM, test), proves it fails on a deliberate violation, and writes the rest into AGENTS.md as guidance.

## Flow

1. Read templates and patterns.
2. Agree the template, pattern changes, and every `{{ }}` decision with the user.
3. Write a short, numbered SETUP.md (summary, decisions, steps, guardrails); revise until approved.
4. Implement in order, pausing on user-run steps, ticking off SETUP.md as it goes.
5. Report, then offer to remove the skill — setup is one-off.
