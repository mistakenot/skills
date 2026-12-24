# Context: Task 001

Codebase facts for per-model compaction settings (GitHub issue #8133). See [plan.html](plan.html).

## Key Files
- `packages/coding-agent/src/core/settings-manager.ts:13-17` -- `CompactionSettings { enabled?, reserveTokens?, keepRecentTokens? }`; no per-model field today.
- `packages/coding-agent/src/core/settings-manager.ts:100` -- `modelThinkingLevels?: Record<string, ThinkingLevel>` keyed by `"provider/modelId"`: the existing per-model settings convention.
- `packages/coding-agent/src/core/settings-manager.ts:793-795` -- `getModelThinkingLevel(provider, modelId)` reads `this.settings.modelThinkingLevels?.[\`${provider}/${modelId}\`]`.
- `packages/coding-agent/src/core/settings-manager.ts:843-857` -- `getCompactionReserveTokens()` (default 16384), `getCompactionKeepRecentTokens()` (default 20000), `getCompactionSettings()` returns `{ enabled, reserveTokens, keepRecentTokens }`.
- `packages/coding-agent/src/core/settings-manager.ts:153-175` -- `deepMergeObjects` merges global + project settings recursively, so a `compaction.profiles` map merges per key and per field.
- `packages/coding-agent/src/core/agent-session.ts:538-550` -- `_compactBeforeNextAssistantResponse`: `getCompactionSettings()` then `shouldCompact(tokens, model.contextWindow, settings)`.
- `packages/coding-agent/src/core/agent-session.ts:1981-1983` -- manual `compact()`: `getCompactionSettings()` then `prepareCompaction(pathEntries, settings)`.
- `packages/coding-agent/src/core/agent-session.ts:2154` -- `_checkCompaction`: reads settings for `enabled` and the threshold check.
- `packages/coding-agent/src/core/agent-session.ts:2270` -- `_runAutoCompaction`: reads settings for preparation.
- `packages/coding-agent/src/core/compaction/compaction.ts:236-237` -- `shouldCompact`: `contextTokens > contextWindow - settings.reserveTokens`.
- `packages/coding-agent/src/core/compaction/compaction.ts:670-673` -- summary `maxTokens = min(0.8 * reserveTokens, model.maxTokens)`; turn-prefix uses 0.5 (line 983-986).
- `packages/coding-agent/test/agent-session-auto-compaction-queue.test.ts:252` -- only non-source caller of `getCompactionSettings()`.

## Patterns
- Per-model settings key format is `"provider/modelId"` (`modelThinkingLevels`, docs/settings.md:33).
- Settings getters apply defaults with `??`; compaction fields are not otherwise validated.
- `packages/coding-agent/test/suite/harness.ts` builds sessions with a faux provider and `SettingsManager.inMemory(options.settings)`; `test/suite/agent-session-compaction.test.ts` drives `_checkCompaction` / `_runAutoCompaction` via a cast to internals.
- Docs: `packages/coding-agent/docs/settings.md:118-126` (compaction table), `packages/coding-agent/docs/compaction.md:398-416` (Settings section).

## Related Tasks
- None. `docs/tasks/` did not exist before this task. Git history of `settings-manager.ts` is a single squashed commit (700b0b2), so no prior related change to reference. Issues #4471 and #5722 requested the same feature and were closed without review.
