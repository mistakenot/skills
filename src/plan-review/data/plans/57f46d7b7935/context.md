# Context: Task 004

Codebase facts for fixing TypeScript path-alias and re-export edges in `autograph code graph`. See [plan.html](plan.html).

## Key Files
- `auto-graph/internal/scanner/typescript.go:72-80` -- ast-grep pattern list. Re-export patterns are `export { $$$ } from "$_"`, `export * from "$_"`, `export type { $$$ } from "$_"` -- the `"$_"` is a literal double-quoted string, so single-quoted specifiers never match (confirmed with ast-grep 0.45.3: zero matches on `export { Widget } from './Widget'`, one match after rewriting to double quotes).
- `auto-graph/internal/scanner/typescript.go:140-188` -- `runPattern` shells out as `ast-grep run --lang <ts|tsx> -p <pattern> --json=stream --globs ...`; exit code 1 = no matches.
- `auto-graph/internal/scanner/typescript.go:38-43` -- regexes `reFromClause`, `reQuotedString` accept both quote styles; extraction is already quote-agnostic, only matching is not.
- `auto-graph/internal/scanner/typescript.go:106-110` -- dedupe by (file, importPath); first pattern wins the `kind`.
- `auto-graph/internal/resolver/typescript.go:316-359` -- `loadTSConfig` reads only `<root>/tsconfig.json` with `encoding/json`; any parse error `return`s silently (comments / trailing commas => zero aliases, no warning). `extends` and `references` are ignored.
- `auto-graph/internal/resolver/typescript.go:332-355` -- paths parsed as prefix-only (text before `*`); suffix after `*` dropped; non-wildcard keys treated as prefixes (so `"jquery"` would also match `jquery-ui`).
- `auto-graph/internal/resolver/typescript.go:400-413` -- `classifyImport`: anything not `./`/`../` and not matching a mapping prefix is `importBare` => external. No `baseUrl`-only resolution.
- `auto-graph/internal/resolver/typescript.go:416-449` -- `resolveAlias`: targets joined onto `<root>/<baseUrl>` (or root); TS resolves them relative to the declaring config when `baseUrl` is absent.
- `auto-graph/internal/resolver/typescript.go:380-386` -- alias that fails to probe returns an empty `ResolveResult` (not external) -- dropped silently downstream.
- `auto-graph/internal/cli/code_graph.go:258-266` -- `buildGraph` skips `IsExternal || ResolvedPath == ""` with no diagnostic.
- `auto-graph/internal/cli/code_graph.go:85-86` -- `resolver.NewTypeScriptResolver(projectRoot)` construction site; stderr available via `cmd.ErrOrStderr()` (root sets it at `internal/cli/root.go:52`).
- `auto-graph/internal/resolver/go.go` -- Go resolver never returns an empty non-external result, so an "unresolved" diagnostic is effectively TS-only.
- `auto-graph/internal/resolver/typescript_test.go:36-53` -- `TestAliasResolve` covers `@/*` -> `src/*` with `baseUrl: "."` (minified JSON fixture `testdata/fixtures/path-aliases/tsconfig.json`).
- `auto-graph/internal/scanner/typescript_test.go:179-206` -- `TestReexport` uses double-quoted fixture `testdata/fixtures/all-import-styles/reexport_source.ts`.
- `auto-graph/e2e/testdata/golden/sample-project.json` -- golden includes alias edges (`@utils/format`) and reexport edges, all double-quoted sources; must stay byte-identical.

## Patterns
- Every TS fixture in `auto-graph/testdata/fixtures/` and `e2e/testdata/sample-project` uses double quotes -- why Bug 2 was never caught.
- Scanner tests call `requireAstGrep(t)` and skip when ast-grep is absent.
- ast-grep inline rules work quote-agnostically: `ast-grep scan --inline-rules '<yaml>' --json=stream <dir>` with `rule: {kind: export_statement, has: {field: source, kind: string}}` matched `export {..} from`, `export type {..} from`, `export * from` (single quotes) in ts; language must be `TypeScript` / `Tsx` (separate runs, as today).
- Patterns like `export * from $S` fail to parse ("Multiple AST nodes"), so a pattern-only fix is not available for `export *`.
- Diagnostics go to stderr; stdout stays pure JSON (repo CLAUDE.md CLI conventions).
- Go module has no JSONC dependency today (`auto-graph/go.mod`).

## Related Tasks
- Task 001 (`docs/tasks/001-ts-import-graph/`): built the TS scanner/resolver; explicitly scoped out "Monorepo multi-tsconfig resolution (single tsconfig.json at root for now)" (`solution.md:184`). AC-3 there tested `@/*` -> `src/*` with plain JSON only.
- Task 003 (`docs/tasks/003-go-import-graph/`): added Go scanner/resolver and the shared `buildGraph`; Go path must not regress.
- Environment note: this planning session had no Go toolchain, so the exact bug-report repro was not run through the binary; the scanner half was verified directly with ast-grep 0.45.3 (the `import $$$` pattern does match `'@/utils/format'` and `import('@/utils/format')` in .tsx).
