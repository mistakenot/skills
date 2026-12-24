# Eval Report (strategy-only, blind A/B)

- **Case**: strategy/marketing-landing-page
- **Model**: claude-sonnet-4-6
- **Skill version**: 4309825
- **Timestamp**: 2026-07-02 23:42:25 UTC

## Verdict

- **Winner**: baseline

Strategy A is better calibrated to the actual risks of this project. The critical failure mode — leads silently dropped — requires both unit-level tests of the form logic AND an integrated end-to-end test that exercises the form in a real browser against the production build. Strategy A provides both. Its inclusion of visual regression is directly justified by the project's stated requirement that the page 'has to look great' and by the fact that CSS/layout regressions are invisible to unit tests. Lighthouse CI is right-sized for a static CDN page where LCP and CLS directly affect conversion and SEO. The content schema validation layer is the most insightful addition — a cheap, fast safety net that specifically targets the 'marketing iterates several times a week' constraint and catches the class of error (deleted or mistyped structured content field) that unit tests would miss entirely. Strategy A's explicit CI pipeline ordering and its differentiated merge gate (visual diff blocks on component/style changes but not content-only PRs) show strong operational judgment about maintenance cost. The pre-launch checklist item requiring at least one real end-to-end submission to appear in the CRM is exactly the right human checkpoint to complement the mocked E2E tests.

## Weakness diagnosis — weaker arm (withskill)

The most significant gap is the complete absence of E2E testing. Strategy B unit-tests the form submission logic and the form component independently, but never exercises them integrated in a real browser against the production build. A wiring bug — the component calling the module with the wrong argument, or the module not being imported at all in the built output — would not be caught by any prescribed test, yet it is exactly the silent lead-drop failure mode the strategy identifies as C3 critical. The absence of visual regression is also a calibration error for a page that must 'look great' and where CSS/layout breaks are the highest-likelihood regression on a fast-moving marketing page. No performance budget is prescribed despite acknowledging that conversion is the page's sole job. Within its chosen techniques Strategy B is thorough and well-reasoned, but the techniques it chose leave a material gap between the risks it identifies and the coverage it prescribes.

## Blinding leakage

- Judge's skill-arm guess: **withskill** (confidence: high) — **CORRECT** — house-style may have leaked; discount the win accordingly

## Human verdict

<!-- Write your assessment here after reviewing the run artifacts. -->
