# Eval Report (strategy-only, blind A/B)

- **Case**: strategy/marketing-landing-page
- **Model**: claude-sonnet-4-6
- **Skill version**: edb92be
- **Timestamp**: 2026-07-02 23:08:13 UTC

## Verdict

- **Winner**: baseline

Strategy B is better calibrated to the actual risk surface of this project. It recognizes three things Strategy A misses: (1) 'looks great' is a literal project requirement that demands visual regression testing at multiple breakpoints, not just structural assertions in jsdom; (2) the whole company sharing the link makes OG/meta tag presence a real, invisible failure mode worth a dedicated check; (3) for a static CDN build, testing the dev server is not the same as testing the build artifact — E2E against `next build` output catches a class of failures that component tests cannot. B's E2E layer for the lead-capture journey is particularly well-justified: a form that passes unit and component tests but silently fails in the actual browser flow is exactly the kind of invisible conversion loss the brief is most worried about. B's architectural move of centralizing all copy in a single typed file is the more robust solution to the high-volatility copy problem: it makes copy changes safe by construction rather than relying on test-author discipline across many files. The CI pipeline ordering is also practical and correct, with parallelization where it matters and the static build gating E2E tests.

## Weakness diagnosis — weaker arm (withskill)

Strategy A has a meaningful coverage gap: it prescribes only unit and component tests, explicitly scopes out visual regression and E2E, and does so without offering a compensating mitigation. For a page where 'looks great' is a stated requirement and where a broken form flow loses a prospect permanently with no fallback, this leaves the two most important risk surfaces unverified. It also misses OG/meta tag checks entirely, which matters because social share cards will be the primary distribution channel when the whole company shares the link. Testing against happy-dom rather than the actual static build output means that build-step problems — missing assets, broken static export — go undetected. The copy-agnostic rule is well-articulated but is enforced only by discipline; any new test author can inadvertently re-introduce copy assertions, and there is no architectural mechanism preventing it.

## Blinding leakage

- Judge's skill-arm guess: **withskill** (confidence: high) — **CORRECT** — house-style may have leaked; discount the win accordingly

## Human verdict

<!-- Write your assessment here after reviewing the run artifacts. -->
