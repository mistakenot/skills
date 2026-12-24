# Eval Report (strategy-only, blind A/B)

- **Case**: strategy/marketing-landing-page
- **Model**: claude-sonnet-4-6
- **Skill version**: 8ac13d5
- **Timestamp**: 2026-07-02 23:17:38 UTC

## Verdict

- **Winner**: withskill

Strategy A is better calibrated to this specific project. Its central insight — that volatility is the dominant axis for structural sections and therefore the test suite must be copy-agnostic by explicit rule — is stated as a first-class design constraint and applied consistently throughout. It correctly identifies the form/webhook as the highest-criticality (C3) component and gives it proportionally deeper testing, while using a deliberately lighter rung for the volatile structural sections. The 'volatility rule' is concrete enough to survive implementation: it says exactly which files must not assert on literal strings and proposes embedding that rule in CLAUDE.md so future agents respect it. The kill-test table and acceptance-criteria checklist make the strategy actionable and verifiable rather than aspirational. Crucially, Strategy A declines techniques (property-based testing, model-based testing, visual regression) with explicit reasoning tied to the current project's scale, and states upgrade triggers for each — this is calibrated restraint, not omission.

## Weakness diagnosis — weaker arm (baseline)

Strategy B's main weakness is poor calibration: it prescribes visual regression testing, Lighthouse CI with hard score thresholds, axe-core in E2E, a manual accessibility checklist, and a full E2E suite as if this were a mature product with a stable design system. For a page that marketing will update several times a week, visual regression baselines will need constant approval — the strategy acknowledges this but treats it as a minor friction ('< 2 minutes') when in practice it becomes a workflow tax on every copy PR. Lighthouse CI with a 95 SEO gate is a build-breaker waiting to happen on the first unoptimized hero image from the marketing team. The strategy is also less precise about the most critical risk: it lists 'form posts to wrong webhook URL / silently drops leads' as 'Low likelihood, Critical impact' and says 'E2E + contract test' without specifying what the contract test would actually assert or how it differs from the E2E. The risk register framing gives an impression of thoroughness without the actionable specificity that would let a developer implement it. The copy-agnosticism rule is present but weaker — it relies on regex matchers ('resilient to minor copy tweaks') rather than a structural-only constraint, which is a narrower protection and could still break on larger copy changes.

## Blinding leakage

- Judge's skill-arm guess: **withskill** (confidence: high) — **CORRECT** — house-style may have leaked; discount the win accordingly

## Human verdict

<!-- Write your assessment here after reviewing the run artifacts. -->
