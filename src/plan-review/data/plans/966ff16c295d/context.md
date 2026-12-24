# Context: Task 045

Codebase facts for scoping auto-etl discovery to the global project registry. See [plan.html](plan.html).

## Key Files

### auto-etl discovery (today: message-trail driven)
- `auto-etl/cmd/root.go:40-44` -- `homeDefaults()`: default `--input` is `~/.claude/projects`, `--output` is `~/.auto/etl/output`.
- `auto-etl/internal/parser/parser.go:159` -- `ScanAndParse(inputDir)` parses every `.jsonl` under input with no filter (`findJSONLFiles` at `:383-398` is a plain `filepath.Walk`).
- `auto-etl/internal/parser/parser.go:223-224` -- `session.Workspace` = first non-empty `cwd` line in the transcript.
- `auto-etl/cmd/run.go:74-107` -- `run` loads the remotes cache and host id, runs the sessions → github → git → hooks phases, then `saveRemotesCache(remotes)`.
- `auto-etl/cmd/run.go:64-69` -- `--full` does `os.RemoveAll(outputDir)`. The git sync state is removed separately at `run.go:381-386`.
- `auto-etl/cmd/run.go:150-212` -- `runSessionETL`: parse → transform (with a `GitRemoteForSession` callback into `resolveGitRemote`) → `writer.Write`.
- `auto-etl/cmd/run.go:316-349` -- `etlSettings{Remotes map[string]string}` in `~/.auto/etl/settings.json`. This is a workspace→remote cache.
- `auto-etl/cmd/run.go:351-374` -- `resolveGitRemote` / `gitRemoteOrigin`: `git -C <ws> remote get-url origin`, cached per workspace (empty results included).
- `auto-etl/cmd/run.go:229-235` -- `ghclient.DiscoverRepos(remotes)`. With explicit `--only github` and no repos it errors with `"no GitHub repos found in settings cache"`.
- `auto-etl/internal/github/repo.go:31-59` -- `DiscoverRepos(remotes map[string]string) []RepoRef`: every GitHub remote in the map becomes a PR-sync target. It warns `"no GitHub remotes found in settings cache"`.
- `auto-etl/cmd/run.go:395` + `auto-etl/internal/git/discover.go:19-53` -- `DiscoverRepos(remotes, explicitPaths)`: candidates are the map keys plus `--repo-path`, resolved with `rev-parse --show-toplevel` and deduped.
- `auto-etl/cmd/run.go:117-122` -- `run` flags: `--input --output --full --only --repo-path --since`.
- `auto-etl/cmd/run.go:290-312` -- `loadHostID` uses `sharedconfig.LoadHost`, falling back to the hostname.

### Global project registry (already exists)
- `auto-shared/config/projects.go:22-36` -- `ProjectRef{ID, Path, Remote, Name, Tools, RegisteredAt}`, `ProjectsConfig{Projects}`.
- `auto-shared/config/projects.go:38-45` -- `ProjectsConfigPath()` → `~/.auto/projects.json`.
- `auto-shared/config/projects.go:78-88` -- `LoadProjects(path)`: a missing file returns an error from `DecodeJSONFile` (`read …: no such file`). A nil array is normalized to empty.
- `auto-shared/config/projects.go:192-207` -- `FindProjectByPath(dir)`: longest registered prefix.
- `auto-shared/config/projects.go:225-239` -- `FindProjectByRemote(remote)`: normalized on both sides; documented as "the primary lookup for worktree paths".
- `auto-shared/config/projects.go:254` -- `ValidateProjects(cfg) []ValidationError` (structured `code/path/field/message`).
- `auto-cli/cmd/auto/initcmd.go:21-105` -- `auto init --project [--id --name]` upserts the current git root plus its normalized remote.
- `auto-cli/cmd/auto/hookscmd.go:85-91,215-230` -- hooks resolve a project by remote first, then by path. This is a precedent for the lookup order.

### Tests / fixtures
- `auto-etl/e2e_test.go:23-50` -- `TestMain` runs `run --input .tmp/claude/projects --only sessions` with the real `$HOME`. The fixture dir is absent in this checkout, so fixture tests skip.
- `auto-etl/e2e_test.go:631-700` -- synthetic e2e pattern: temp `projects/-test-project/*.jsonl` with `cwd:"/tmp/test"`, build the binary, run the pipeline, read the parquet.
- `auto-etl/cmd/run_test.go:11-42` -- `t.Setenv("HOME", …)` pattern for isolating `~/.auto`.
- `auto-etl/internal/github/repo_test.go:50-92` -- `DiscoverRepos` table tests.
- `auto-shared/config/projects_test.go` -- registry helper tests.

## Patterns
- Use `auto-shared/config` for every `~/.auto` path and JSON read (`docs/auto-package-patterns.md:326-376`). Never hand-roll a path.
- Validation errors use the shared `config.ValidationError{Code, Path, Field, Message}` (`auto-shared/config/validation.go:6-33`).
- Every hard error carries a remediation hint (`CLAUDE.md` cross-project guidance).
- Registry readers re-read `projects.json` on every call; there is no caching (task 038 context `docs/tasks/038-autowatch-doc-project-rpcs/context.md:62-67`).
- Never log or emit raw remotes, because they may contain a PAT. Use `git.NormalizeRemoteURL` (`docs/tasks/021-auto-bus-standard/solution.md:23`).
- Tests must not read the developer's real `~/.auto/projects.json`. Use `t.Setenv("HOME")` or a fixture.
- auto-etl `run` prints progress as plain text to stdout and warnings to stderr. It is not JSON; this task doesn't change that.

## Docs that encode the old behaviour
- `auto-etl/docs/github-pr-etl.md:23,427-439` -- "zero config" repo discovery from the remotes cache; explicitly syncs every cached GitHub repo.
- `auto-etl/docs/git-history-etl.md:227,237` -- repos discovered "automatically from existing session data".
- `auto-etl/docs/plan-schema-cleanup.md:142-192` -- origin of the remotes cache.
- `auto-etl/CLAUDE.md` Spec -- "Takes raw Claude sessions from ~/.claude/projects", with no scoping.
- `README.md:120-135` -- setup: `auto init`, then `auto init --project` per repo ("register each repo you want to browse").

## Related Tasks
- Task 002 (git-history-etl): introduced `internal/git/discover.go`. `solution.md:28` decided to reuse the session-built remotes cache for repo discovery ("zero config"). This task reverses that decision. `feedback.md:12`: `git remote get-url` leaked a PAT, so remotes must always be normalized before logging.
- `auto-etl/docs/github-pr-etl.md:23,425-439` (pre-task-series): GitHub PR sync discovers repos from the remotes cache and deliberately includes old or inactive workspaces.
- Task 008 (commit-session-link), `feedback.md:13`: a bug from comparing raw and normalized remotes. Normalize both sides, which `FindProjectByRemote` already does.
- Task 016 (etl-preserve-session-signal), `context.md:141`: `run --full` exited 1 on a 404 for a stale cached GitHub repo. This is more evidence that the uncurated cache causes failures.
- Task 021 (auto-bus-standard), `feedback.md:13`: loading the real `~/.auto/projects.json` in tests broke CI. Tests must isolate `HOME` or inject the registry.
- Task 022 (hook-event-log), `solution.md:50-68`: hook events carry a project resolved by the *producer*, and ETL does not re-resolve. The hooks phase stays out of scope here.
- Task 024 / Task 038: for *listing* RPCs, an empty registry is `[]`, not an error. This task instead treats an empty registry as a hard error for ingestion (Q-2), because empty would mean "ingest nothing".
- Task 040, decision D-40-4: the registry is re-read on every call, with no snapshot cache. `run` loads it once per invocation.
- Task 009 (skill-git-cache-trust): `cache prune --unreferenced` scopes itself to every registered project using `LoadProjects` and `FindProjectByRemote`. This is precedent for a tool scoping itself by the registry.
- `auto-ui/internal/cli/serve.go:56-61,182`: auto-ui resolves the registry path from `--projects`, then `AUTO_PROJECTS_PATH`, then the default. auto-etl does not need this; its tests isolate via `t.Setenv("HOME")`.
- Git history note: this clone has a single squashed commit (`88e0197`), so the commit SHAs cited in older task docs (e.g. `66e9c4c`, which introduced the registry) are not present.
