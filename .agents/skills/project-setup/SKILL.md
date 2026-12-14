---
name: project-setup
description: "Sets up a new repo from templates and patterns via an approved SETUP.md. Use when 'set up this project', 'project setup', 'bootstrap a new repo', 'scaffold the stack'. Not for CLAUDE.md (use /init)."
---

# Project Setup

Set up a new repo from a high-level reference architecture. Patterns are small, composable units; templates are whole stacks composed of patterns. Both are deliberately high level: they state principles and outcomes, not exact tools or commands. You make the concrete choices for this project, using current tools, and write them into SETUP.md.

Wherever the references contain a placeholder in double curly braces (e.g. `YES / NO`, `CAN/CANNOT`, `ASK USER` wrapped in braces), it is either a decision the user must make or a value captured earlier. Never silently pick an answer for one.

## 1. Read the references

Read both before asking anything:

- [references/templates.md](references/templates.md) — the end-to-end stacks, and which patterns each uses.
- [references/patterns.md](references/patterns.md) — every pattern: its id, what it is, what it depends on, and its invariants.

Also look at the repo itself: is it empty, or is there existing code, a package manager, a cloud project already in place?

## 2. Decide the combination with the user

1. Propose the template that best fits what the user has described (or ask what they are building if you can't tell). Show its pattern list, plus every pattern marked **Always used.**
2. Ask whether to add, drop or swap any patterns. Check the result: every `Depends on` is satisfied, and mutually exclusive patterns (e.g. `pm2-runner` / `compose-runner`) aren't both chosen.
3. Collect every curly-brace decision from the chosen template and patterns, and ask them all up front, one numbered question each (use AskUserQuestion with options where the answer is a choice). Also ask for any values you need (project name, cloud region, domain, etc).

Don't start writing SETUP.md until every decision has an answer.

## 3. Write SETUP.md

Write `SETUP.md` at the project root. It is for the user to scan and approve, so keep it short and skimmable:

1. **Summary** — 2–3 lines: what is being built, which template, which patterns.
2. **Decisions** — numbered list, one line each: the question and the answer.
3. **Steps** — numbered list in execution order (dependencies first; guardrails like linting early so later work is built under them). One line per step, naming the concrete tool or action you chose. Mark steps the user must run themselves (e.g. cloud bootstrap, account sign-ups) with **[YOU]**.
4. **Guardrails** — numbered list: each pattern invariant, and the mechanism you will use to enforce it (lint rule, dependency rule, hook, CI check, IAM policy, test), or "AGENTS.md guidance" if it can't be enforced mechanically.

No prose paragraphs. If a line needs explaining, it is too detailed for SETUP.md.

Then ask the user to review it. Revise until they approve. Don't implement anything before approval.

## 4. Implement

Work through the steps in order:

- Pause at each **[YOU]** step, tell the user exactly what to run, and wait for confirmation before continuing.
- For each guardrail, put the enforcement in place and prove it bites: make a deliberate violation, check it fails, then revert. Write unenforceable invariants into AGENTS.md (and CLAUDE.md if present) as guidance.
- Tick steps off in SETUP.md as they complete, so the work can be resumed in a later session.

The invariants must end up enforced by the repo itself — SETUP.md is a plan and a record, not the place rules live.

## 5. Finish

Report what was set up, any step skipped or changed from SETUP.md, and any guardrail left as guidance only. Then offer to remove this skill from the project (`auto skill remove project-setup` if it was installed with `auto skill`), since setup is a one-off.
