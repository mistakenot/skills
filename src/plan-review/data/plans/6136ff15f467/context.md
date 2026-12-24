# Context: Task 001

Codebase facts behind the time-flag ergonomics task. See [plan.html](plan.html).

## Key Files
- `cmd/root.go:95-97` -- flag definitions: `--since` "Relative time filter (e.g. 10m, 2h, 60s)"; `--after`/`--before` "Absolute start/end time (RFC 3339)".
- `cmd/root.go:46-86` -- the cobra `Example:` block. It uses `--since 30m` / `--since 1h` and the full-RFC 3339 `--after … --before …` window.
- `cmd/root.go:111-124` -- `buildTimeFilter()`. It returns `NewTimeFilterSince` as soon as `sinceFlag != ""`, so `--after`/`--before` are silently dropped. It builds the missing-filter error inline, including its own examples.
- `cmd/root.go:146` -- `run()` calls `buildTimeFilter()` once. The resulting `TimeFilter` feeds stdin mode, `scanner.SelectFiles`, `stats.GatherStats` and `readFileEntries`.
- `cmd/root.go:358-370` -- `printNoLogsInTimeRange` already formats both-bounds / after-only / before-only, so it needs no change.
- `internal/filter/filter.go:10-14` -- `TimeFilter{After, Before time.Time}`. A zero value means unbounded, so it can already hold a since-derived lower bound plus a `--before` upper bound.
- `internal/filter/filter.go:38-46` -- `MatchTime`: both bounds are inclusive.
- `internal/filter/filter.go:48-56` -- `ParseSince` wraps `time.ParseDuration`, so there is no `d`/`w` and no sign check.
- `internal/filter/filter.go:58-64` -- `NewTimeFilterSince(d)` reads `time.Now()` directly, so it can't be tested with a fixed clock.
- `internal/filter/filter.go:66-87` -- `NewTimeFilterAbsolute(after, before)` only accepts `time.RFC3339`. Its errors are "parsing 'after' time: …".
- `internal/filter/filter_test.go` -- table-driven `TestParseSince`, `TestMatchTime`, and `TestNewTimeFilterAbsolute` (with subtests).
- `internal/scanner/scanner.go:239-248` -- `timeRangeOverlaps` honours both bounds, so file selection works for a combined window as-is.
- `internal/parser/parser.go:57-63` -- PM2 timestamps are parsed as RFC 3339 (with zone), so log times are absolute instants.
- `e2e/e2e_test.go:19-39` -- `TestMain` builds the binary. `runJlogs` (51) runs it. `TestStdinMode` (372) pipes data via `cmd.Stdin`.
- `e2e/e2e_test.go:132` -- `TestMissingTimeFilter` asserts that stderr contains "time filter is required".
- `e2e/e2e_test.go:431` -- `TestHelpOutput` asserts that help contains `--since`, `Examples:`, and similar strings.
- `README.md:168-183` -- the Flags table (`--since`/`--after`/`--before` rows) plus "A time filter … is always required".
- `README.md:191-212` -- the "Time filtering" section: `--since` units `s`/`m`/`h`; `--after`/`--before` RFC 3339.
- `usage.md:89-132` -- the "Time filtering" section, including the missing-filter error transcript.
- `usage.md:405-417` -- the flag reference table. `usage.md:419-486` is a verbatim copy of `--help` output.
- `cmd/init.go:36-39` -- the AGENTS.md snippet uses only `--since 30m`/`1h`, so it is unaffected.

## Patterns
- Parsing and validation live in `internal/filter`. `cmd` wraps errors with the flag name (`invalid --since value %q: %w`).
- Tests are table-driven with `t.Run`. E2E tests shell out to the built binary and check stdout, stderr, and exit code.
- Stdin mode is used when stdin is piped and `--dir` is not set. This lets an e2e test feed synthetic PM2 lines without fixtures.
- A PM2 JSON line needs `message`, `timestamp`, `type`, `process_id`, and `app_name` (`internal/parser/parser.go:40-46`).
- Stdlib only, plus Cobra (CLAUDE.md).

## Environment notes
- `testdata/` is gitignored (`.gitignore`) and absent in this checkout. Most existing e2e tests read `../testdata` and fail without it, so new e2e tests must generate their own input.
- `go` was not on PATH in the planning sandbox. The executor needs a Go toolchain.

## Related Tasks
- None: this is the first task under `docs/tasks/`. Git history is one commit (`47d7153`, install-docs revert) and contains nothing time-filter related.
