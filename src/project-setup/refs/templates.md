# Templates

A template is a coarse, end to end description of a stack, built by combining patterns from [patterns.md](patterns.md) by id. Show it to the user and ask if they want any changes before writing SETUP.md.

Hosting providers:

- Typically GCP. Can include firebase stack, but most common is cloud run for hosting web apps.
- Hetzner is sometimes used

## Advanced Typescript Web App

A production TypeScript web app + API on Cloud Run, with a real domain, background work, separate dev / prod environments, and a repo built for AI coding agents to work in safely and in parallel.

Patterns used (roughly in setup order):
- `pnpm` — package manager.
- `ts-scripting` — repo scripts.
- `ts-lint-stack` — guardrails go in early so everything after is built under them.
- `ontology` — ubiquitous language, loaded into agent context.
- `ddd-lite` — backend domain structure.
- `gcp-terraform` — fresh dev / prod GCP projects, Cloud Run hosting.
- `iam-3x2` — developer / deployer / runner roles per project.
- `sops-secrets` — encrypted secrets in repo, opt-in deploy to Cloud Run.
- `neon-postgres` — dev / prod databases, docker postgres locally.
- `compose-runner` — local postgres (+ anything else) alongside the app.
- `auto-env-worktrees` — isolated per-worktree dev environments for parallel agents.
- `cpu-throttle` — caps how many heavy commands (build, lint, typecheck, test) run at once across agents.
- `trigger-control-plane` — crons / queues / long running tasks.

Template-level decisions:
- {{ YES / NO }} Include `trigger-control-plane` now, or add it when the first background job appears.
- {{ API SURFACE }} Which API surface the web app exposes (ORPC, OPENAPI, MCP); trigger and other clients use the same one.
