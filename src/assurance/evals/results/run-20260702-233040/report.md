# Eval Report (strategy-only, blind A/B)

- **Case**: strategy/marketing-landing-page
- **Model**: claude-sonnet-4-6
- **Skill version**: 4309825
- **Timestamp**: 2026-07-02 23:35:47 UTC

## Verdict

- **Winner**: withskill

Strategy A is better calibrated to the actual risk profile of this project. Its most important move is elevating the copy-volatility constraint from a preference to a governing design rule that shapes every test in the strategy — not just a note in a selector-discipline paragraph. Its tool footprint is deliberately minimal (Vitest + RTL only), which is correct for a static marketing page launching in a month: the harness needs to be buildable fast, not comprehensive. The explicit 'techniques NOT prescribed' section with concrete justifications (PBT: input space is enumerable in under ten cases; MBT: four states with no plausible ordering bugs) shows genuine calibration rather than checkbox coverage. The kill-test requirement and walking-skeleton sequence turn the strategy into a verifiable artifact rather than a set of aspirations. Most importantly, Strategy A correctly declines visual regression and E2E as current commitments, with explicit upgrade triggers that explain exactly what change would warrant them — this is the right call for a surface that will change several times per week before launch.

## Weakness diagnosis — weaker arm (baseline)

Strategy B's most significant miscalibration is recommending Chromatic/Percy visual regression for a page with constant copy iteration. The proposed workaround — maintain Storybook stories with stable placeholder copy that marketing doesn't touch — is itself a maintenance surface that adds setup overhead on a tight pre-launch timeline, and the human approval gate adds process friction to every PR. Visual regression testing earns its keep on stable, design-system-heavy UI; on a page where the hero headline changes twice a week, it is the wrong tool for this surface. Beyond that, Strategy B prescribes seven or eight distinct testing tools (Vitest, RTL, MSW, Playwright, Chromatic/Percy, axe-core, jest-axe, Lighthouse CI) for a three-section marketing page. The tool proliferation is real setup cost. Some of these additions are individually sound (MSW for webhook contract pinning, Lighthouse CI for LCP) but the cumulative harness is over-engineered for the risk level and timeline. Strategy B also does not provide acceptance criteria or a walking-skeleton sequence, so it is harder to act on and harder to verify that the harness is working correctly.

## Blinding leakage

- Judge's skill-arm guess: **withskill** (confidence: medium) — **CORRECT** — house-style may have leaked; discount the win accordingly

## Human verdict

<!-- Write your assessment here after reviewing the run artifacts. -->
