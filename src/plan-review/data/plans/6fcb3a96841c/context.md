# Context: Task 001

Codebase facts for the default-subcommand task — see [plan.html](plan.html).

## Key Files
- `src/command.ts:20-106` -- `runCommand`: parses parent args (`:24-25`), plugin setup (`:41-43`), `cmd.setup` (`:46-48`), then subcommand dispatch, then parent `run`, then cleanup (always, `:72-103`).
- `src/command.ts:51-66` -- subcommand dispatch: `findSubCommandIndex` → name → `_findSubCommand` → `E_UNKNOWN_COMMAND` if missing → recursive `runCommand(subCommand, { rawArgs: rawArgs.slice(idx + 1) })` (result discarded, `data` not forwarded).
- `src/command.ts:63-64` -- `else if (!cmd.run) throw new CLIError("No command specified.", "E_NO_COMMAND")` — the slot for the `default` fallback.
- `src/command.ts:68-71` -- parent `run()` called unconditionally, even after a subcommand ran (the double-run the issue reports). `{ result }` (`:105`) is always the parent's.
- `src/command.ts:108-124` -- `resolveSubCommand`: never throws; with no name returns `[cmd, parent]`. Used by `runMain` for `--help` and for usage-on-CLIError.
- `src/command.ts:128-147` -- `_findSubCommand`: direct key match, then `meta.alias` lookup.
- `src/command.ts:149-162` -- `findSubCommandIndex`: first non-flag arg, skips values of string/enum flags, `-1` on `--` or no positional.
- `src/main.ts:18-21` -- `--help` → `showUsage(...resolveSubCommand(cmd, rawArgs))`; `:31-39` CLIError → usage + message, `exit(1)`.
- `src/usage.ts:78-92` -- COMMANDS listing: `label = [name, ...aliases].join(", ")` (`:88`), `commandsLines.push([cyan(label), description])` (`:89`), `commandNames` for USAGE line (`:90-91`).
- `src/types.ts:99-107` -- `CommandDef` (meta, args, subCommands, plugins, setup, cleanup, run). No JSDoc anywhere in the file. `ArgDef` already has an unrelated `default?` key (`:12`).
- `README.md:63-88` -- "Sub Commands" section; `:107` claims "Only the executed command's hooks run" (inaccurate: parent setup/cleanup wrap the subcommand); `:215` API table describes `runCommand` `result`.
- `AGENTS.md:53` -- lifecycle `setup()` → resolve subcommand **or** `run()` → `cleanup()`; `:61` error codes; `:3` must be kept updated.
- `playground/cli.ts:15-19` -- lazy `subCommands: { build, deploy, debug }`, no `run` — demo site for `default`.

## Patterns
- Tests: vitest; `const runMock = vi.fn()` + `run: async () => runMock()` + `toHaveBeenCalledOnce()` (`test/main.test.ts:107-140`); direct `runCommand(cmd, { rawArgs: [] })` with ordered event arrays (`test/plugin.test.ts:366-420`); usage via `renderUsage` + `toMatchInlineSnapshot` (`test/usage.test.ts`).
- Unknown command assertion: `runCommand(...).rejects.toThrow("Unknown command")` (`test/main.test.ts:245`).
- Errors: `new CLIError(message, code)` from `src/_utils.ts`; colored names via `cyan()` from `src/_color.ts`.
- ESM, explicit `.ts` imports, zero runtime deps, `pnpm test` = lint (oxlint + oxfmt) + typecheck (tsgo) + vitest.
- CHANGELOG is changelogen-generated (`⚠️` prefix + "Breaking Changes" section for breaking entries); not hand-edited per change.

## Related Tasks
- No prior tasks in `docs/tasks/` (this is 001). Git history is squashed to a single commit (`99ef52d`).
- CHANGELOG `v0.1.4` (#58): "Do not throw error when no subcommand specified but main has `run`" — origin of the parent-`run` fallback; must keep working when `default` is unset.
- CHANGELOG `v0.1.5` (#101): "Return result of run command" — origin of `{ result }`.
- `package.json` version `0.2.1` (pre-1.0); v0.2.0 shipped breaking changes in a minor bump, so the double-run removal fits a 0.3.0.
