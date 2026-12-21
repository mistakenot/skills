# review-eval — recall fixtures for the review skills

Measures how well `review-task` (and the `request-*-review` wrappers) find the
issues in large planning docs, against **real defects found by past reviews**
rather than planted ones.

## Where the ground truth comes from

Every codex `review-task` session over a target repo is one *review round*.
Before inserting any thread, the reviewer reads each target doc in full (`wc -l`,
then `sed -n 'A,Bp'` chunks). The session therefore records:

- **the exact pre-review doc**: reassembled line by line and accepted only if
  lines 1..N (from `wc -l`) are all present and none of the reads were
  truncated or failed. A doc patched before it was fully read is flagged
  `PARTIAL` and can't be built.
- **the threads it raised**: the `unresolved` threads added by its
  `apply_patch` calls, de-duplicated by title (codex sometimes re-applies a
  patch) and ignoring threads already present in the pre-review doc.

Each thread's **disposition** is looked up in the repo as it is today:
`resolved` (a real defect), `rejected` (the author refused it, so it is a known
false positive) or `absent`.

The target repo's git history can't be used instead. Task docs are committed
once, after review and resolution, so there is almost never a pre-review
version to check out (auto-stack has 4 such rounds against 27 from sessions).

The codebase snapshot is `main` as of the session start. The docs weren't
committed at that point, so they ship as `fixture/review-docs/` and `setup.sh`
moves them into place.

## Usage

```bash
# every round in the session corpus -> catalog.json (+ a table)
uv run --no-dev python src/review-eval/extract.py catalog ~/src/auto-stack

# chosen rounds -> src/evals/scenarios/review-<repo>-<task>-<session>/
uv run --no-dev python src/review-eval/extract.py build ~/src/auto-stack \
    --round 063@01a03abd --round 011@019e82de

# run one through the evals harness (stub first: free, checks setup)
make evals ARGS='run --skill review-task --arm WORKTREE \
    --scenario review-auto-stack-063-01a03abd --runner stub'
```

A built scenario has the usual `prompt.md` + `setup.sh` + `fixture/`, plus a
`truth.json` that is kept **outside** `fixture/` so it is never copied into
the agent's workspace. Each trial leaves the reviewed docs at
`src/evals/runs/<run>/<arm>/<n>/ws/repo/docs/tasks/<task>/`. That is the
scorer's input.

## Starter set

| Scenario | Format | ~tokens | Threads |
|---|---|---|---|
| `review-auto-stack-007-019e64de` | md (req + solution) | 2.6K | 3 (1 rejected) |
| `review-auto-stack-011-019e82de` | md (4 docs) | 16K | 7 |
| `review-auto-stack-049-019f0db2` | html | 12K | 3 |
| `review-auto-stack-062-01a03677` | html | 29K | 8 |
| `review-auto-stack-063-01a03abd` | html | 30K | 4 |

`catalog.json` lists all 27 rounds (154 threads) to draw more from.

## Limitations

- **Ground truth is a floor.** It is what one codex pass caught. Expect real
  issues among the unmatched findings, and triage them before scoring
  precision.
- **Reviewer-lineage bias.** All the truth comes from codex runs of earlier
  `review-task` versions. Recall against it rewards "finds what codex found".
  Planted defects would offset this, but they aren't built yet.
- **Codebase drift within the round.** The reviewer saw the live working tree,
  which may have had uncommitted or in-flight worktree code; the fixture has
  `main` at session start. A few threads may cite code the fixture lacks.
- **The answer is public.** The post-review docs are on auto-stack's `main`,
  and the clean room has network access. Nothing stops an agent fetching them;
  check transcripts for `github.com/mistakenot/auto-stack` reads.
- **Codex sessions only.** Claude and grok review sessions read files
  differently (numbered `Read` output) and aren't mined yet.
