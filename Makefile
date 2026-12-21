.PHONY: compile lint check install pd-components pd-dev pd-test test test-agent-cli-live test-review-stdin eval-assurance evals peval-harbor plan-review release

# Compiles skill source files from ./src/ into ./skills/ output.
# Run after editing any skill source in ./src/.
compile:
	uv run --no-dev python src/compile.py

# Compiles then renders all skills into .claude/skills/ and .agents/skills/.
# Run to publish updated skills to agents after making changes.
install: compile
	auto skill sync --text

# Builds the pd-components bundle + llms.txt consumed by the planning-doc skill.
# Run after editing pd-components/src/. See pd-components/README.md for the release/tag flow.
pd-components:
	cd pd-components && npm install && npm run build

# Releases pd-components: bump version, build, commit, tag, push, purge the CDN
# cache, and verify the tag serves the new bundle. Run `make pd-test` first.
# Usage: make release VERSION=0.5.0
release:
	@test -n "$(VERSION)" || { echo "usage: make release VERSION=x.y.z"; exit 1; }
	bash pd-components/release.sh $(VERSION)

# Starts the pd-components dev server with live reload + tailscale serve on port 8743.
# Open http://localhost:9173 locally or the tailscale URL printed on startup.
pd-dev:
	bash pd-components/dev.sh

# Runs browser regression tests for pd-components using agent-browser.
# Run after editing pd-components/src/ to verify nothing broke.
pd-test:
	bash pd-components/tests/run.sh

# Lints all skills for structural and content issues.
# Run before committing to catch problems early.
lint:
	auto skill lint

# Runs compile + lint as a pre-commit check.
# Run before pushing to ensure everything is valid.
check: compile lint

# Runs pytest: assurance compiler tests, evals harness tests, and the agent CLI
# contract (flags the delegate/review skills pass to claude/codex/grok/herdr,
# checked against the installed CLIs' --help). Needs all four CLIs on PATH.
test:
	uv run pytest src/assurance/tests/ src/evals/tests/ src/planning-workflow/tests/ src/consult-the-council/tests/ src/planning-eval-harbor/tests/ src/plan-review/tests/ src/review-eval/tests/

# Live smoke for the agent CLI contract: runs the canonical headless invocation
# of claude, codex and grok and expects a PONG. Bills tokens; needs auth.
test-agent-cli-live:
	AGENT_CLI_LIVE=1 uv run pytest src/planning-workflow/tests/ -k live -v

# Verifies request-codex-review / request-claude-review / request-grok-review
# don't hang on stdin when launched as background reviews. Needs codex + claude
# + grok installed and authed.
# Set SKIP_NEG=1 to skip the ~10s codex negative-control hang.
test-review-stdin: compile
	bash src/planning-workflow/tests/test-background-review-stdin.sh

# Runs the two-arm assurance eval harness.
# Run after compiling to produce a with-vs-without comparison report.
eval-assurance: compile
	bash src/assurance/evals/run.sh

# Runs the evals harness — one prompt, one arm, in an isolated clean room.
# Bills real tokens. The run recompiles skills/ itself (a stale tree would
# silently evaluate the last-compiled version); results accumulate under src/evals/runs/.
# Usage: make evals ARGS='run --skill rich-doc --arm WORKTREE --prompt "..."'
evals:
	PYTHONPATH=src uv run --no-dev python -m evals $(ARGS)

# Replays a planning-eval fixture as a Harbor job: Docker sandbox, the arm's
# skills injected, one step per operator turn, no verifier. Bills real tokens
# (`--dry-run` doesn't). The module has its own uv environment (it depends on
# harbor); results land under src/planning-eval-harbor/runs/.
# Usage: make peval-harbor ARGS='run src/planning-eval-harbor/fixtures/008-commit-session-link-short.json'
peval-harbor:
	uv run --project src/planning-eval-harbor --no-dev python src/planning-eval-harbor/run.py $(ARGS)

# The plan-quality improvement loop (see the plan-review skill): generate new-task-quick plans from
# src/plan-review/fixtures/ in Harbor (bills tokens), ingest them, and serve the
# review app, label failure modes, report per skills version. Evidence lands in src/plan-review/data/ (committed).
# Usage: make plan-review ARGS='generate --skills-ref HEAD' | serve | status | label ... | report
plan-review:
	uv run --no-dev python src/plan-review/review.py $(ARGS)
