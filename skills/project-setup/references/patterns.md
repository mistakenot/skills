# Patterns

A pattern is a composable building block that can be mixed with other patterns to create a full template. Composition over inheritance.

Patterns are deliberately high level. They state principles and outcomes, not exact tools, files or commands — those drift over time. Ten runs of the same pattern may differ in small details; they must all satisfy the same principles.

## Pattern format

Each pattern is a `##` heading with a backtick id, then optional sections in this order:

```markdown
## `pattern-id` — Human name

**Always used.**                           ← optional; included in every setup, whatever the template.

**Depends on:** `other-pattern-id`, ...   ← optional; only patterns that must also be installed. Mostly omitted.

- Descriptive text / bullets: what the pattern is and the intent behind it.

**Invariants:**                            ← optional; rules that must hold in the finished repo.
- Stated as outcomes ("X cannot Y"), never as a specific tool or config.
```

- **id** is kebab-case, unique, and stable — templates and `Depends on` reference patterns by id.
- **Invariants** are what the implementing agent turns into real guardrails in the target repo. For each one it enforces it mechanically where the stack allows (lint rule, dependency rule, hook, CI check, IAM policy, test), proves the guardrail fails on a deliberate violation, and records any invariant it cannot enforce as guidance in AGENTS.md. The pattern never names the mechanism; SETUP.md does.

## `git-commit-trailers` — Agent provenance commit trailers

**Always used.**

- A commit-msg git hook appends trailers that link each commit to the agent session that made it, e.g.:

  ```
  Agent-Session: c1e97eea-a688-40fa-8093-e97a374a8c4a
  Herdr-Workspace: w8
  Herdr-Pane: w8:pH
  ```

- Values come from the running environment (the agent's session id, the herdr workspace / pane it runs in), not from config.
- Lets a commit be traced back to the session transcript and the worker that produced it.

**Invariants:**
- Every commit made from an agent session carries the trailers whose values are available.
- A trailer whose value isn't available (e.g. not running under herdr, or a human commit) is omitted, never written empty or guessed.
- Trailers are never duplicated (amends, rebases and re-runs of the hook stay idempotent).
- The hook never blocks a commit.

## `gcp-terraform` — GCP managed via Terraform

- Terraform using Infrastructure Manager to deploy to GCP.
- Typically created in a fresh GCP project dedicated to this task.
- Bootstrapped via bash gcloud commands run by user.
- `developer` role used in local coding environment.

**Invariants:**
- All cloud infrastructure is created and changed through Terraform; the only manual steps are the user-run bootstrap.
- The coding environment authenticates as `developer`, never as an owner/admin identity.

## `sops-secrets` — SOPS > CI secrets

- Canonical secrets file stored in repo, like `secrets.yaml` if one env, or `secrets.$ENV.yaml` if multi-environment.
- Master encryption key, one per environment:
  - On GCP / another cloud: use its native KMS. Create the key in Terraform if the project has it, otherwise guide the user through creating it with the cloud's CLI (e.g. `gcloud`, from the cloud console's shell).
  - Not on a cloud: {{ ASK USER }} whether to use `age`, and where the private keys will be kept.
- CI pipeline uses a script that reads from the file and selectively sets the deployed values in the server environment.

**Invariants:**
- The encrypted secrets file in the repo is the single source of truth for secrets.
- Plaintext secrets, and `age` private keys, are never committed.
- The development environment can decrypt development secrets, but not production secrets.
- Deployed environments receive only explicitly opted-in values, never the whole file.

## `iam-3x2` — IAM 3x2 role pattern

**Depends on:** `gcp-terraform`

- 2x {{ GCP Projects | AWS Accounts }}, Dev / Prod.
- 3x iam roles per project (managed with terraform). roles are:
  - developer: used by ai coding tools in the repository.
  - deployer: used by build pipelines to deploy everything.
  - runner: used by the cloud run app to serve traffic, access dbs, etc.

**Invariants:**
- developer can CRUD all data in the development project.
- developer can read GCP infra, but can't create it (terraform does this).
- developer can CRUD (and decrypt) secrets in the development repo / project, but can never decrypt production secrets.
- developer {{ CAN/CANNOT }} read data from the production db, and can never write to it.
- deployer can CRUD cloud infrastructure, secrets, servers, etc.
- deployer cannot read from data stores, blob storage, etc.

## `neon-postgres` — Neon Postgres

- Set up postgres in neon.tech
- Set up MCP in development environment for monitoring
- Use postgres in docker for local development

**Invariants:**
- Development and production use separate databases (1x dev, 1x prod).
- Connection strings live only in secrets.

## `auto-env-worktrees` — auto env worktrees

- PREREQUISITES: We are using worktrees.
- Use `auto env` to spinup / spindown worktree dev environments

## `cpu-throttle` — Throttle CPU-heavy commands across agents

- For machines where several coding agents work at once. Without it, simultaneous builds, lints, compiles and typechecks starve each other and everything gets slower.
- CPU-heavy commands acquire a slot from a small machine-wide pool before running, and release it when they finish. If every slot is taken, callers wait / poll until one is free.
- Throttling is built into the project's normal commands, so agents get it without having to remember it. Also expose a generic wrapper for one-off heavy commands.
- Prefer a lock the OS frees when its holder dies, even on a hard kill (e.g. `flock`), so there are no stale locks to clean up. If the lock can outlive its holder, give it a timeout comfortably longer than the slowest throttled command, after which it is ignored and reclaimed.
- Waiting is bounded and visible. Callers periodically print that they are queued and who holds the slots (command, checkout, pid). They give up before the agent's own command timeout would kill them, so the agent sees the reason instead of an unexplained hang.
- Holder details are for messages only; they never decide who owns a slot.
- Only throttle short-lived, heavy commands. Long-running ones (dev servers, watch modes) would hold a slot forever.
- It is a courtesy, not a safety mechanism: skip it in CI, provide an explicit opt-out, and if the locking tool is missing, warn and run anyway.
- Accepted limits, unless they cause real problems: slots needn't be first come, first served, and processes orphaned by a killed command may keep using CPU after its slot is freed.
- {{ ASK USER }} How many slots, based on the machine's cores / memory and how many agents usually run.

**Invariants:**
- No more than the configured number of throttled commands run at once across the whole machine, including across worktrees.
- A slot is released when its command ends, whether it succeeds, fails or is killed; an abandoned slot never blocks other callers indefinitely.
- A caller that gives up waiting does not run the command, and exits with a distinct code and message that can't be mistaken for the command itself failing.
- A throttled command that calls another throttled command uses one slot, and never deadlocks waiting on itself.
- The wrapped command's output and exit code are passed through unchanged.

## `trigger-control-plane` — Trigger Control Plane / Web API Data plane

- PREREQUISITES: Deploying web app with api
- Trigger.dev is the control plane for schedules, crons and work queues
- But trigger.dev is just co-ordination, work happens in web api
- Ideally same surface that other users use (e.g. MCP, ORPC, OPENAPI)
- This way trigger can manage what it is good at (concurrency, recovery, durable queue, etc)
- But leave the actual valuable domain logic in the web app
- Web app may need the trigger SDK installing and API key added to secrets.

Example: Every day, scrape all posts for active users.
1. Trigger cron triggered every day
2. Trigger task calls `listActiveUsers()` on API
3. Trigger task then creates task queue jobs for each active user
4. For each user: sub-task calls `scrapeUserPosts(userId)` on the api, with limit on concurrency.

Example: User action triggers long running task.
1. In web app, user presses button to run long running task
2. The web app uses trigger sdk to queue the task, and returns quickly
3. The task then follows the same pattern as the daily-scrape cron

**Invariants:**
- Trigger tasks contain no domain logic; they only orchestrate calls to the web api.
- Trigger tasks pull / write to the web api using API key / appropriate auth.
- Retryable API failures (HTTP 503, 429, etc) are retried by trigger, with a max number of attempts and backoff.
- It is a medium-hard task to rip out trigger and replace it with another control plane. A bit time consuming, but not impossible.

## `ts-lint-stack` — Typescript Premium Lint Stack

- Oxlint for basic linting. Oxfmt for code formatting.
- Dependency cruiser for protecting the dependency tree structure.
- knip for tidying up imports / etc.
- husky for git hooks
- In all cases, use a sensible, widely supported set of defaults, with light customisation to suit the project.
- Expect that custom rules will be added over time as our coding agents encounter problems.
- Consider using tsgo for fast, frequent typechecks (e.g. commit hooks) and full regular typescript for the full build check.
- {{ ASK USER FIRST }} Consider creating a baseline set of custom oxlint rules from https://github.com/dmmulroy/anti-slop/tree/main.

**Invariants:**
- Custom lint rules MUST be supported by at least basic automated tests.
- The commit hook runs quick checks only (< 10s).
- CI on main + PR branches runs the full stack.

## `ts-scripting` — Typescript Scripting

- for multi-line scripts, use bash for simpler things (just a series of commands). Use zx mjs script for more complex scripts that have logic, conditionals, loops, etc. leave good comments in both cases.

**Invariants:**
- Single line scripts are inlined in package.json.
- Multi line scripts live under ./scripts as either a bash or zx mjs script.

## `pnpm` — PNPM

- Should be default choice for setting up packages.

## `pm2-runner` — PM2 Dev Environment Runner

- This is for simpler projects. Alternative to `compose-runner`.
- Create a `ecosystem.config.js` file, which is then run from `dev` command in `package.json`

## `compose-runner` — Docker-Compose environment runner

- For more complex projects that might require postgres + redis + emulators, etc. Alternative to `pm2-runner`.

## `ddd-lite` — DDD-lite

**Depends on:** `ontology`

- Use some of the basic ideas of DDD to structure our backend domain code.
- Prefer functional code.
- Hexagonal architecture: Ports/Adapters, inbound/outbound.
- Organise code by domain folder.
- Prefer integration tests that stub out true external dependencies / services. Use real DB as long as it runs locally.
- Unit tests can be used, but dont write tests that are coupled to implementation details.
- Aggregate roots can be used if the logic is complex enough.
- For inputs / actions, {{ ASK USER }} whether to use:
  - Use case functions, or
  - Command pattern.

**Invariants:**
- The domain core is pure and can run entirely in memory.
- Domain never references adapters.
- Structural rules are enforced by lint tools.
- Cross domain communication is done only with Events (notify X that Y happened) or Query interfaces (following ports/adapters).
- If using RBAC, permission declaration is part of the domain code.

## `ontology` — Ontology

- Yaml file, `./docs/ontology.yaml`, that is `@` imported into AGENTS and CLAUDE.
- Tracks the ubiquitous language
- Should be concise. Most detail is held in code files, this is just an outline per entity, using progressive disclosure principles, like:

```yaml
entities:
  Tenant:
    description: "The per-customer boundary. One tenant per customer. Acts as container for per-client configuration and data security separation."
    globs: [".tenant.ts", ".tenant.tsx", "./src/domain/tenants/**/*", "docs/tenants.md"] # useGlobs: to learn more try some of these glob patterns to find related files
    greps: ["Tenant"] # Use these grep patterns to find related functionality
```

**Invariants:**
- The ontology is always loaded into agent context (imported from AGENTS and CLAUDE).
- Whole file should be no more than a few hundred lines. Other details live in code, comments, docs, etc.
