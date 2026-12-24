# Eval Report (strategy-only, blind A/B)

- **Case**: strategy/marketing-landing-page
- **Model**: claude-sonnet-4-6
- **Skill version**: 4309825
- **Timestamp**: 2026-07-02 23:36:48 UTC

## Verdict

- **Winner**: baseline

Strategy B is better calibrated to the actual risk profile of this specific project. The brief explicitly states the page 'has to look great and convert' — visual appearance is not a nice-to-have, it is a stated requirement. Strategy B's visual regression layer directly protects against layout regressions that unit and component tests are structurally blind to (a CTA that disappears on mobile, cards that collapse under a refactor). Its E2E layer tests the actual CTA → form → webhook flow in a real browser, catching the class of bugs — z-index issues, focus trapping, event wiring across component boundaries — that component tests cannot see. The Lighthouse CI performance budget is a genuine win given the brief's explicit mention that marketing will regularly swap hero images; unoptimized assets are a silent conversion killer that no unit test will catch. Strategy B also correctly handles the copy-churn problem in its visual layer by scoping screenshots to full-page-per-viewport (not per-component), expecting and normalizing intentional diffs, and requiring human sign-off on threshold crossings — this is a pragmatic workflow, not a maintenance trap. Strategy A's unit and component testing decisions are sound and more specific, but its choice to defer visual regression and E2E entirely to post-launch leaves real launch-day risks uncovered for a page where layout fidelity is part of the success criterion.

## Weakness diagnosis — weaker arm (withskill)

Strategy A's most significant weakness is that it under-tests the surfaces the brief explicitly names as critical. The brief says the page 'has to look great' — Strategy A has no mechanism to catch a layout regression (collapsed cards, missing CTA on mobile, shifted sections) before it goes live. Its light-rung render-without-crash tests will pass even when the page is visually broken. There is no E2E layer, which means the end-to-end CTA → form open → fill → submit → success flow is never exercised in a real browser; a z-index bug hiding the form behind the hero, or a focus-trap failure on the modal, would reach production. There is no performance gate, so marketing can silently ship a 4 MB unoptimized PNG that tanks LCP and conversion. Flagging visual regression and E2E as 'future upgrades' is pragmatic in a mature product context, but for a launch-day page where the whole company is sharing the link, those concerns are present-tense risks. The unit and component layers are well-specified and the kill-test evidence pattern is useful, but the overall strategy is too conservative for a page whose stated requirements include visual fidelity and conversion performance.

## Blinding leakage

- Judge's skill-arm guess: **withskill** (confidence: high) — **CORRECT** — house-style may have leaked; discount the win accordingly

## Human verdict

<!-- Write your assessment here after reviewing the run artifacts. -->
