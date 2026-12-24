# Execute Task — Full Workflow

## Input

Task ID (numeric, e.g. `042`).

## Startup

1. Find task folder matching ID under `docs/tasks/` (glob `docs/tasks/$ID-*`)
2. Read ALL of it: `plan.html` — the whole file, all four tabs (Requirements,
   Verification, Solution, Plan) — and `context.md`
3. Verify prerequisites:
   - Both artifacts exist: `plan.html` and `context.md`
   - No unanswered Open Questions — every `<pd-question>` is `status="answered"`.
     pd-lint reports an open one as `open-question` with a non-zero exit; a clean
     lint is the gate
   - Every AC is covered by plan phases — each `<pd-ac>` in the Verification tab
     carries a non-empty `phases` attribute pointing at phases that exist
4. Create isolated worktree with branch `task/$ID-$NAME`
5. Parse the Plan tab for the execution phases: the `<pd-phase>` elements inside
   `<pd-stepper>`, each carrying `n`, `title`, `files`, `status`, and
   `depends-on`. `depends-on` is the dependency DAG — it is the structured data,
   not the mermaid diagram beside it
6. Find the first phase not yet `status="done"` (supports session resumption)

## Execute Phases

Work through the phases yourself, one at a time, in the worktree. Use the
`depends-on` DAG to pick the order — and as a hint for what each phase builds on —
but never run phases in parallel.

For each phase:

1. Set `status="active"` on its `<pd-phase n="N">` in the Plan tab, so an
   interrupted run leaves a trace of where it got to
2. Re-read the phase's steps, and the ACs it covers in the Verification tab
3. Identify and use relevant skills before coding
4. Implement the steps:
   - Only touch the files listed in the phase's `files` attribute -- don't "improve"
     adjacent code or refactor things that aren't broken
   - Match existing code style, even if you'd do it differently
   - Fix routine failures (test bugs, type errors, lint) yourself
5. Run the phase's verify checks (typecheck, tests, lint)
6. Set `status="done"` on the phase and commit the code and `plan.html` together:
   `feat($ID): phase N - description`

Keep a running list of problems encountered, for the PR body.

**Ambiguity** -- resolve it from the task docs where they settle it, and record the
choice. Ask the user only when the decision is load-bearing (schema, scope, anything
destructive): this run is usually unattended in a background worker, where a question
halts everything until a human answers it.

**Fundamental failure** (wrong architecture, missing prerequisites) -- stop, record
what happened, skip to Open PR.

## Compaction and Resumption

If the context is compacted mid-run, the summary must keep: the task ID, the absolute
task folder and worktree paths, the branch, which phases are done and which is in
progress, and the running problem list. That is everything needed to carry on.

If the session ends mid-execution, a new session reads `plan.html` -- phases with
`status="done"` are finished, resume from the first phase that isn't. A phase left
`status="active"` was interrupted mid-flight: check the worktree for uncommitted work
from it, then redo the phase. No additional state tracking needed.

## Open PR

After all phases complete (or after stopping on failure), open a PR.

Before opening the PR, advance the task to `complete` — this is the worker
marking the work done. See [task-status.md](task-status.md): set `status="complete"`
on `<pd-doc>` in `plan.html`, and include it in the final commit.

See [template-pr-body.md](template-pr-body.md) for the PR body template.

## Address CI Feedback

After opening the PR, wait 5 minutes for CI and automated reviewers to post feedback, then run `/address-feedback` to resolve any threads they created.
