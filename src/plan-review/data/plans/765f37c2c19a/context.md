# Context: Task 065

Codebase facts behind making `auto skill add --skill` accept comma lists and
report unmatched filters clearly — see [plan.html](plan.html).

## Key Files
- `auto-skill/internal/cli/add.go:122` -- `cmd.Flags().StringArrayVar(&skills, "skill", nil, "exact-match skill filter (repeatable; '*' for all)")`. StringArray = no comma splitting; `--skill a,b` arrives as the single value `"a,b"`.
- `auto-skill/internal/cli/add.go:40-42` -- only pre-run `--skill` check: `--as` rejected when `len(skills) > 1` or `skills == ["*"]`. Counts *raw* flag values, so `--as x --skill a,b` passes it today (caught later by `validateAs`).
- `auto-skill/internal/cli/add.go:55-72` -- `skills` copied verbatim into `add.Options.Skills`; any `add.Run` error → `&ExitError{Code:1, Err: err}`. The CLI is the only non-test producer of `Options.Skills`.
- `auto-skill/internal/add/add.go:540-586` -- `applySelection`, the single matcher for remote (`add.go:241`), local-git (`import.go:110`) and local-plain (`import.go:267`) sources. Runs before the `--list` branch (`add.go:248`) and before any lock/skills.yaml write (`add.go:280`).
  - `add.go:541` -- zero discovered skills → `AddError{skill_not_found, "no skills found in source; ..."}`.
  - `add.go:552` -- `'*'` means "all" only when it is the sole value; `--skill '*' --skill x` treats `*` as a literal name and fails as not-found.
  - `add.go:557-560` -- names normalised with `strings.ToLower(strings.TrimSpace(s))` into a `map[string]bool` (implicit dedupe).
  - `add.go:571-582` -- any unmatched name → `AddError{CodeSkillNotFound, "skill(s) not found: %s; available: %s"}`. `missing` is built by ranging a map (non-deterministic order), echoed lowercased; `available` is in discovery order, uncapped. No remediation hint, no mention of commas, no distinction between zero-match and partial-match.
- `auto-skill/internal/add/add.go:74-89` -- `AddError{Code, Message}` and codes (`skill_not_found`, `as_multi_skill`, `invalid_skill_name`, ...).
- `auto-skill/internal/add/plugin.go:50` -- `--plugin` rejects any `--skill` up front (`CodePluginFlags`); unaffected.
- `auto-skill/internal/cli/root.go:48-57` -- `Execute` prints `exitErr.Err` as plain text to stderr; stdout stays empty on failure. `root.go:87` sets `SilenceErrors`/`SilenceUsage`.
- `auto-skill/internal/cli/root.go:310` -- embedded quickstart example `auto skill add ... --skill handoff`.
- `auto-skill/internal/discovery/discovery.go:15` (also `skill/skill.go:24`, `plugin/plugin.go:38`) -- name regex `^[a-z0-9]+(?:-[a-z0-9]+)*$`: no installable name can contain a comma. `discovery.go:272`: discovered names fall back to dir name; invalid ones are still discovered with `NameValid=false` and need `--as`.
- `auto-skill/internal/cli/sync.go:115` -- `sync --target` is also `StringArrayVar` of skill names, normalised in `sync/plan.go:563 normalizeNames`; unknown names appear to be silently ignored (not verified). Out of scope here.
- `auto-skill/internal/cli/init.go:142` -- `init --target` uses `StringSliceVar` (comma-splitting) with help "repeatable; default: claude,agents".

## Tests
- `auto-skill/internal/add/add_test.go:402` -- `TestSkillFilterMatchNothing`: asserts `CodeSkillNotFound` and `alpha` in message. Helpers `makeGitFixture` (`:24`), `makeEnv`, `approveEndpoint`, `skillMD`, `asAddError`.
- `auto-skill/internal/cli/cli_integration_test.go:1128` -- `TestAddSkillNotFound`: non-zero exit + `alpha` in stderr. `:1112` `TestAddAsConflictFlagValidation`. Helpers `runCLI` (`:611`) → `(stdout, stderr, code)`, `makeAddFixture` (`:968`), `addSkillMD` (`:1011`).
- No test covers a comma value, partial match, or `'*'` mixed with names.
- `harness/tests/skill_remote/test_add_sync.py:106` -- repeated form `--skill deploy-checklist --skill code-review`; scenario `harness/src/harness/scenarios/skill_remote.py`.

## Patterns
- Repo tally of list flags (non-test): 7 `StringSliceVar`, 11 `StringArrayVar`; no manual `strings.Split(",")` on flag values. Enum/tag/name-vocabulary lists use StringSlice (`auto-etl/cmd/run.go:140 --only`, `auto-reflect/internal/cli/*.go --domain`, `auto-skill init --target`); free text, paths and positional-paired values use StringArray (`--path`, `--file`, `--evidence-*`, `events --type`).
- `auto-etl/cmd/run.go:149-167` -- closest "fail loudly and list what's valid" precedent: `invalid --only value %q; valid values: ...`.
- `auto-reflect/internal/rules/validate.go:23 NormalizeDomain` + `observation.go:248 normalizeFilterTags` -- trim, lowercase, drop-empty/dedupe normalisation for slice filters.
- CLAUDE.md: fail-fast on invalid usage; one filter mode at a time; normalise filter input (trim/lowercase/dedupe); duplicates are errors *unless dedupe is explicitly specified*; every hard error carries a remediation hint.

## Related Tasks
- Task 033 (`docs/tasks/033-skill-add-discovery/`): introduced `--skill` as "exact-match, repeatable" and decided "a `--skill` that matches nothing in scope is a hard error that lists what was found" (`plan.html:175-179`, `context.md:45`). This task keeps that decision and sharpens it.
- Task 037 (`docs/tasks/037-skill-integration-migration/feedback.md:30`): lesson — verify a command's actual `Flags()` registrations rather than assuming they match a sibling's.
- `docs/remote-skills-design.md:853-880, 676, 714-720, 1155-1161, 1278` -- the spec's `--skill` wording (exact match, repeatable, `'*'`); needs the comma form added.
- Git history is squashed (single commit `5dbec8e`), so no per-change history is available.

## Environment note
- The planning sandbox has no Go toolchain, so the reported "silently installs nothing" could not be reproduced live. Code reading (and both existing tests) show unmatched names already exit 1 with an `available:` list on stderr — see plan.html Q-1.
